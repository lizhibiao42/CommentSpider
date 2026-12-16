# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys
import contextlib
import acquisition_protocol as acquisition

# Capability negotiation must not initialize databases, accounts or browsers.
if __name__ == "__main__" and "--acquisition-capabilities" in sys.argv:
    print(json.dumps({"schema_version": acquisition.PROTOCOL_VERSION,
                      "platforms": ["bili", "xhs", "dy", "reddit"]}))
    sys.exit(0)
from typing import Dict, Optional, Type

import cmd_arg
import config
import constant
import db
from base.base_crawler import AbstractCrawler
from media_platform.bilibili import BilibiliCrawler
from media_platform.douyin import DouYinCrawler
from media_platform.kuaishou import KuaiShouCrawler
from media_platform.reddit import RedditCrawler
from media_platform.tieba import TieBaCrawler
from media_platform.weibo import WeiboCrawler
from media_platform.xhs import XiaoHongShuCrawler
from media_platform.zhihu import ZhihuCrawler
from constant import MYSQL_ACCOUNT_SAVE
from pkg.tools import utils
from pkg.tools.utils import init_logging_config
from repo.keywords import (
    get_keyword_source,
    get_search_filter_source,
    load_keywords_into_config,
)


class CrawlerFactory:
    CRAWLERS: Dict[str, AbstractCrawler] = {
        constant.XHS_PLATFORM_NAME: XiaoHongShuCrawler,
        constant.WEIBO_PLATFORM_NAME: WeiboCrawler,
        constant.TIEBA_PLATFORM_NAME: TieBaCrawler,
        constant.BILIBILI_PLATFORM_NAME: BilibiliCrawler,
        constant.DOUYIN_PLATFORM_NAME: DouYinCrawler,
        constant.KUAISHOU_PLATFORM_NAME: KuaiShouCrawler,
        constant.ZHIHU_PLATFORM_NAME: ZhihuCrawler,
        constant.REDDIT_PLATFORM_NAME: RedditCrawler,
    }

    @staticmethod
    def create_crawler(platform: str) -> AbstractCrawler:
        """
        Create a crawler instance by platform
        Args:
            platform:

        Returns:

        """
        crawler_class: Optional[Type[AbstractCrawler]] = CrawlerFactory.CRAWLERS.get(
            platform
        )
        if not crawler_class:
            raise ValueError(
                "Invalid Media Platform Currently only supported xhs or dy or ks or bili ..."
            )
        return crawler_class()


async def main():
    print("========== 爬虫已启动 ==========")

    # parse cmd
    cmd_arg.parse_cmd()

    # init logging config
    init_logging_config()

    keyword_source = get_keyword_source()
    search_filter_source = get_search_filter_source()
    if search_filter_source == "DATABASE" and keyword_source != "DATABASE":
        utils.logger.warning(
            "[main] SEARCH_FILTER=DATABASE 需要 KEYWORD_SOURCE=DATABASE；"
            "本次将使用程序默认过滤方式"
        )

    # store or read using database, init db
    if (
        config.SAVE_DATA_OPTION == "db"
        or config.ACCOUNT_POOL_SAVE_TYPE in [MYSQL_ACCOUNT_SAVE]
        or keyword_source == "DATABASE"
    ):
        await db.init_db()

    if keyword_source == "DATABASE" and config.CRAWLER_TYPE == constant.CRALER_TYPE_SEARCH:
        utils.logger.info("[main] KEYWORD_SOURCE=DATABASE，使用 keywords 表作为关键词来源")
        utils.logger.info(f"[main] SEARCH_FILTER={search_filter_source}")
        keywords = await load_keywords_into_config()
        if not keywords:
            raise ValueError(
                "KEYWORD_SOURCE=DATABASE，但 keywords 表中没有 "
                f"platform={config.PLATFORM} 且 enable=1 的关键词"
            )
        utils.logger.info(
            f"[main] 已从数据库加载 {len(keywords)} 个关键词: {keywords}"
        )

    telemetry = None
    if acquisition.operation_id():
        from var import media_crawler_db_var
        from repo.checkpoint import create_checkpoint_manager
        database = media_crawler_db_var.get()
        await acquisition.initialize(database)
        if os.getenv("VOX_ACQUISITION_RESUME") == "1":
            saved = await create_checkpoint_manager().load_checkpoint_by_id(acquisition.operation_id())
            if not saved:
                raise ValueError("原采集断点缺失或损坏，无法继续")
            if saved.platform != config.PLATFORM or saved.mode != config.CRAWLER_TYPE:
                raise ValueError("原采集断点与平台或采集类型不匹配")
        telemetry = asyncio.create_task(acquisition.heartbeat(database))
    crawler = CrawlerFactory.create_crawler(platform=config.PLATFORM)
    await crawler.async_initialize()

    # run crawler and output minimal summary for Agent consumption
    summary = {
        "platform": config.PLATFORM,
        "crawler_type": config.CRAWLER_TYPE,
    }
    if config.SAVE_DATA_OPTION == "db":
        db_path = getattr(config, "SQLITE_DB_PATH", "./media_crawler.db")
        summary["db_path"] = os.path.abspath(db_path)
    try:
        await crawler.start()
        if acquisition.operation_id():
            checkpoint = await create_checkpoint_manager().load_checkpoint_by_id(acquisition.operation_id())
            if not checkpoint:
                raise ValueError("采集未保存有效断点")
            notes = checkpoint.crawled_note_list or []
            if checkpoint.failed_search_pages or any(not n.is_success_crawled for n in notes):
                raise ValueError("部分内容未采集成功，已保留断点")
            if config.ENABLE_GET_COMMENTS and any(not n.is_success_crawled_comments for n in notes):
                raise ValueError("部分评论未采集成功，已保留断点")
            checkpoint.is_completed = True
            checkpoint.acquisition_committed = True
            await create_checkpoint_manager().update_checkpoint(checkpoint)
        summary["status"] = "completed"
    except Exception as e:
        summary["status"] = "failed"
        summary["error"] = str(e)
    finally:
        if telemetry:
            telemetry.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await telemetry
    if acquisition.operation_id():
        await acquisition.publish(database, summary["status"])
        summary["operation_id"] = acquisition.operation_id()
        summary["checkpoint_id"] = acquisition.operation_id()
    print(f"---CRAWL_SUMMARY: {json.dumps(summary, ensure_ascii=False)}---")

    # store or read using database, close db
    if (
        config.SAVE_DATA_OPTION == "db"
        or config.ACCOUNT_POOL_SAVE_TYPE in [MYSQL_ACCOUNT_SAVE]
        or keyword_source == "DATABASE"
    ):
        await db.close()


if __name__ == "__main__":
    try:
        # asyncio.run(main())
        asyncio.get_event_loop().run_until_complete(main())
    except KeyboardInterrupt:
        sys.exit()
