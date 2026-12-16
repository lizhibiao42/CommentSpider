# -*- coding: utf-8 -*-
import asyncio
from typing import List, TYPE_CHECKING

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from repo.keywords import (
    get_keyword_config,
    get_search_filters,
    resolve_keyword_status,
    search_filter_is_database,
    update_keyword_status,
)
from var import source_keyword_var
from ..field import SearchSortType
from .base_handler import BaseHandler

if TYPE_CHECKING:
    from ..client import XiaoHongShuClient
    from repo.checkpoint.checkpoint_store import CheckpointRepoManager
    from ..processors.note_processor import NoteProcessor
    from ..processors.comment_processor import CommentProcessor


class SearchHandler(BaseHandler):
    """Handles search-based crawling operations"""

    def __init__(
        self,
        xhs_client: "XiaoHongShuClient",
        checkpoint_manager: "CheckpointRepoManager",
        note_processor: "NoteProcessor",
        comment_processor: "CommentProcessor",
    ):
        """
        Initialize search handler

        Args:
            xhs_client: XiaoHongShu API client
            checkpoint_manager: Checkpoint manager for resume functionality
            note_processor: Note processing component
            comment_processor: Comment processing component
        """
        super().__init__(
            xhs_client, checkpoint_manager, note_processor, comment_processor
        )

    async def handle(self) -> None:
        """
        Handle search-based crawling

        Returns:
            None
        """
        await self.search()

    @staticmethod
    def _get_search_keyword_list() -> List[str]:
        """
        Get search keyword list

        Returns:
            List[str]: search keyword list
        """
        return config.KEYWORDS.split(",")

    def _find_keyword_index_in_keyword_list(self, keyword: str) -> int:
        """
        Find keyword index in keyword list

        Args:
            keyword: keyword

        Returns:
            int: keyword index
        """
        keyword_list = self._get_search_keyword_list()
        for index, keyword_item in enumerate(keyword_list):
            if keyword_item == keyword:
                return index
        return -1

    async def search(self) -> None:
        """
        Search for notes and retrieve their comment information.
        Returns:
            None
        """
        utils.logger.info("[SearchHandler.search] Begin search xiaohongshu keywords")
        keyword_list = self._get_search_keyword_list()
        configured_keyword_list = keyword_list.copy()
        checkpoint = Checkpoint(
            platform=constant.XHS_PLATFORM_NAME,
            mode=constant.CRALER_TYPE_SEARCH,
            current_search_page=1,
        )

        # 如果开启了断点续爬，则加载检查点
        if config.ENABLE_CHECKPOINT:
            lastest_checkpoint = await self.checkpoint_manager.load_checkpoint(
                platform=constant.XHS_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_SEARCH,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if lastest_checkpoint:
                keyword_index = self._find_keyword_index_in_keyword_list(
                    lastest_checkpoint.current_search_keyword
                )
                if keyword_index == -1:
                    # 没有搜索到，则从第一个关键词开始爬取
                    utils.logger.warning(
                        f"[SearchHandler.search] Keyword {lastest_checkpoint.current_search_keyword} not found in keyword list"
                    )
                    keyword_index = 0
                else:
                    # 如果搜索到了，则从检查点中保存的当前关键词开始爬取
                    checkpoint = lastest_checkpoint
                    utils.logger.info(
                        f"[SearchHandler.search] Load lastest checkpoint: {lastest_checkpoint.id}"
                    )
                    keyword_list = keyword_list[keyword_index:]

                # 之前跳过的失败页优先补抓，并保留正常断点之后的关键词。
                failed_page_map = {
                    item.get("keyword"): item.get("page", 1)
                    for item in checkpoint.failed_search_pages
                    if item.get("keyword") in configured_keyword_list
                }
                resume_page_map = failed_page_map.copy()
                if checkpoint.current_search_keyword in configured_keyword_list:
                    resume_page_map.setdefault(
                        checkpoint.current_search_keyword,
                        checkpoint.current_search_page or 1,
                    )
                failed_keywords = list(failed_page_map)
                keyword_list = failed_keywords + [
                    keyword
                    for keyword in keyword_list
                    if keyword not in failed_page_map
                ]
            else:
                failed_page_map = {}
                resume_page_map = {}
        else:
            failed_page_map = {}
            resume_page_map = {}

        for keyword in keyword_list:
            source_keyword_var.set(keyword)
            page = resume_page_map.get(keyword, checkpoint.current_search_page or 1)

            # bugfix: https://github.com/MediaCrawlerPro/MediaCrawlerPro-Python/issues/311
            if keyword not in resume_page_map and checkpoint.current_search_keyword != keyword:
                page = 1

            # 按关键字保存检查点，后面的业务行为都是基于这个检查点来更新page信息，所以需要先保存检查点
            checkpoint.current_search_keyword = keyword
            checkpoint = await self.checkpoint_manager.save_checkpoint(checkpoint)

            utils.logger.info(
                f"[SearchHandler.search] Current search keyword: {keyword}"
            )

            saved_note_count = (page - 1) * 20
            keyword_completed = False
            keyword_error = False
            failed_page = None

            search_filters = get_search_filters(
                constant.XHS_PLATFORM_NAME, keyword
            )
            db_keyword_config = get_keyword_config(
                constant.XHS_PLATFORM_NAME, keyword
            )
            if search_filter_is_database() and db_keyword_config is not None:
                # 数据库模式下，顶层 sort 也跟随关键词配置（仅支持三种枚举值）。
                if search_filters.sort_type_xhs in (
                    "general",
                    "time_descending",
                    "popularity_descending",
                ):
                    search_sort = SearchSortType(search_filters.sort_type_xhs)
                else:
                    search_sort = SearchSortType.GENERAL
            else:
                search_sort = (
                    SearchSortType(config.SORT_TYPE)
                    if config.SORT_TYPE != ""
                    else SearchSortType.GENERAL
                )

            while saved_note_count <= config.CRAWLER_MAX_NOTES_COUNT:
                try:
                    utils.logger.info(
                        f"[SearchHandler.search] search xhs keyword: {keyword}, page: {page}"
                    )
                    notes_res = await self.xhs_client.get_note_by_keyword(
                        keyword=keyword,
                        page=page,
                        sort=search_sort,
                        filter_sort_type=search_filters.sort_type_xhs,
                        filter_note_time=search_filters.filter_note_time_xhs,
                    )
                    utils.logger.info(
                        f"[SearchHandler.search] Search notes res count:{len(notes_res.get('items', []))}"
                    )
                    if not notes_res:
                        utils.logger.info("No more content!")
                        keyword_completed = True
                        break

                    # has_more=False 的那一页仍然带着结果，必须先处理再退出，
                    # 否则每个关键词的最后一页数据都会被丢掉
                    has_more = notes_res.get("has_more", False)

                    # 过滤掉推荐和热门的查询
                    note_list = []
                    for post_item in notes_res.get("items", []):
                        if post_item.get("model_type") in ("rec_query", "hot_query"):
                            continue
                        # 适配 batch_get_note_list
                        post_item["note_id"] = post_item.get("id")
                        note_list.append(post_item)

                    # 限制爬取数量，避免超过 CRAWLER_MAX_NOTES_COUNT
                    remaining_notes = config.CRAWLER_MAX_NOTES_COUNT - saved_note_count
                    if remaining_notes <= 0:
                        utils.logger.info(
                            f"[SearchHandler.search] Reached max notes count: {config.CRAWLER_MAX_NOTES_COUNT}"
                        )
                        keyword_completed = True
                        break
                    note_list = note_list[:remaining_notes]

                    note_id_list, xsec_tokens = (
                        await self.note_processor.batch_get_note_list(
                            note_list=note_list, checkpoint_id=checkpoint.id
                        )
                    )
                    await self.comment_processor.batch_get_note_comments(
                        note_id_list, xsec_tokens, checkpoint_id=checkpoint.id
                    )

                    page += 1
                    saved_note_count += len(note_id_list)

                    # 爬虫请求间隔时间
                    await asyncio.sleep(config.CRAWLER_TIME_SLEEP)

                    if not has_more:
                        utils.logger.info("No more content!")
                        keyword_completed = True
                        break

                except Exception as ex:
                    keyword_error = True
                    utils.logger.error(
                        f"[SearchHandler.search] Search notes error: {ex}"
                    )
                    # 发生异常了，则打印当前爬取的关键词和页码，用于后续继续爬取
                    utils.logger.info(
                        "------------------------------------------记录当前爬取的关键词和页码------------------------------------------"
                    )
                    for i in range(3):
                        utils.logger.error(
                            f"[SearchHandler.search] Current keyword: {keyword}, page: {page}"
                        )
                    utils.logger.info(
                        "------------------------------------------记录当前爬取的关键词和页码---------------------------------------------------"
                    )

                    utils.logger.info(
                        "[SearchHandler.search] 已记录失败关键词和页码，"
                        "下次断点续爬会优先重试"
                    )
                    failed_page = page
                    break

                finally:
                    lastest_checkpoint = (
                        await self.checkpoint_manager.load_checkpoint_by_id(
                            checkpoint.id
                        )
                    )
                    if lastest_checkpoint:
                        lastest_checkpoint.current_search_page = page
                        if failed_page is not None:
                            lastest_checkpoint.failed_search_pages = [
                                item
                                for item in lastest_checkpoint.failed_search_pages
                                if item.get("keyword") != keyword
                            ]
                            lastest_checkpoint.failed_search_pages.append(
                                {"keyword": keyword, "page": failed_page}
                            )
                        checkpoint = await self.checkpoint_manager.update_checkpoint(
                            lastest_checkpoint
                        )

            if keyword_completed:
                lastest_checkpoint = (
                    await self.checkpoint_manager.load_checkpoint_by_id(checkpoint.id)
                )
                if lastest_checkpoint:
                    lastest_checkpoint.failed_search_pages = [
                        item
                        for item in lastest_checkpoint.failed_search_pages
                        if item.get("keyword") != keyword
                    ]
                    checkpoint = await self.checkpoint_manager.update_checkpoint(
                        lastest_checkpoint
                    )

            keyword_status = resolve_keyword_status(
                has_data=saved_note_count > 0,
                has_error=keyword_error,
            )
            await update_keyword_status(
                constant.XHS_PLATFORM_NAME, keyword, keyword_status
            )
            utils.logger.info(
                f"[SearchHandler.search] keyword={keyword} finished, "
                f"data_found={saved_note_count > 0}, error={keyword_error}, "
                f"status={keyword_status}"
            )
