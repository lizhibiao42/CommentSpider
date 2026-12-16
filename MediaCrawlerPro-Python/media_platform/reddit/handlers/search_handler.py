import asyncio
from typing import List

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from var import source_keyword_var


class SearchHandler:
    def __init__(
        self,
        reddit_client,
        checkpoint_manager,
        post_processor,
        comment_processor,
    ) -> None:
        self.reddit_client = reddit_client
        self.checkpoint_manager = checkpoint_manager
        self.post_processor = post_processor
        self.comment_processor = comment_processor

    @staticmethod
    def _keywords() -> List[str]:
        return [item.strip() for item in config.KEYWORDS.split(",") if item.strip()]

    @staticmethod
    def _count_keyword_posts(checkpoint: Checkpoint, keyword: str) -> int:
        count = 0
        for item in checkpoint.crawled_note_list or []:
            extra = item.extra_params_info or {}
            if item.is_success_crawled and keyword in (
                extra.get("source_keywords") or []
            ):
                count += 1
        return count

    async def _load_or_create_checkpoint(
        self, keywords: List[str]
    ) -> tuple[Checkpoint, List[str]]:
        checkpoint = None
        if config.ENABLE_CHECKPOINT:
            latest = await self.checkpoint_manager.load_checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_SEARCH,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if (
                latest
                and not latest.is_completed
                and latest.current_search_keyword in keywords
            ):
                checkpoint = latest
                keyword_index = keywords.index(latest.current_search_keyword)
                keywords = keywords[keyword_index:]
                utils.logger.info(
                    f"[RedditSearchHandler] resume checkpoint={latest.id}, "
                    f"keyword={latest.current_search_keyword}, after={latest.current_search_id or ''}"
                )

        if checkpoint is None:
            checkpoint = Checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_SEARCH,
                current_search_page=1,
            )
            checkpoint = await self.checkpoint_manager.save_checkpoint(checkpoint)
        return checkpoint, keywords

    async def handle(self) -> None:
        keywords = self._keywords()
        if not keywords:
            raise ValueError("Reddit 搜索关键词不能为空")

        checkpoint, keywords = await self._load_or_create_checkpoint(keywords)
        for keyword in keywords:
            source_keyword_var.set(keyword)
            is_resume_keyword = checkpoint.current_search_keyword == keyword
            after = checkpoint.current_search_id if is_resume_keyword else None
            page = checkpoint.current_search_page if is_resume_keyword else 1
            checkpoint.current_search_keyword = keyword
            checkpoint.current_search_id = after
            checkpoint.current_search_page = page or 1
            checkpoint = await self.checkpoint_manager.update_checkpoint(checkpoint)

            saved_count = self._count_keyword_posts(checkpoint, keyword)
            while saved_count < config.CRAWLER_MAX_NOTES_COUNT:
                remaining = config.CRAWLER_MAX_NOTES_COUNT - saved_count
                utils.logger.info(
                    f"[RedditSearchHandler] keyword={keyword}, page={page}, "
                    f"saved={saved_count}, remaining={remaining}"
                )
                posts, next_after = await self.reddit_client.search_posts(
                    keyword, after=after, limit=remaining
                )
                if not posts:
                    break

                post_ids = await self.post_processor.batch_save_posts(
                    posts, checkpoint.id, keyword
                )
                await self.comment_processor.batch_get_post_comments(
                    post_ids, checkpoint.id
                )

                checkpoint = await self.checkpoint_manager.load_checkpoint_by_id(
                    checkpoint.id
                )
                if checkpoint is None:
                    raise RuntimeError("Reddit checkpoint 丢失")
                saved_count = self._count_keyword_posts(checkpoint, keyword)
                page = (page or 1) + 1
                checkpoint.current_search_keyword = keyword
                checkpoint.current_search_id = next_after
                checkpoint.current_search_page = page
                checkpoint = await self.checkpoint_manager.update_checkpoint(checkpoint)

                if saved_count >= config.CRAWLER_MAX_NOTES_COUNT or not next_after:
                    break
                after = next_after
                await asyncio.sleep(config.CRAWLER_TIME_SLEEP)

            checkpoint.current_search_id = None
            checkpoint.current_search_page = 1
            checkpoint = await self.checkpoint_manager.update_checkpoint(checkpoint)

        checkpoint.is_completed = True
        await self.checkpoint_manager.update_checkpoint(checkpoint)
        utils.logger.info("[RedditSearchHandler] Reddit keyword crawl finished")
