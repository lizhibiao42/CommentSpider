import asyncio
from typing import List

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils

from ..parser import parse_post_id


class DetailHandler:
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
    def _post_ids() -> List[str]:
        result: List[str] = []
        for value in config.REDDIT_SPECIFIED_POST_LIST:
            post_id = parse_post_id(value)
            if post_id not in result:
                result.append(post_id)
        if not result:
            raise ValueError(
                "Reddit detail 模式需要通过 --urls 指定帖子 ID 或 URL"
            )
        return result

    async def _load_or_create_checkpoint(self) -> Checkpoint:
        checkpoint = None
        if config.ENABLE_CHECKPOINT:
            latest = await self.checkpoint_manager.load_checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_DETAIL,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if latest and not latest.is_completed:
                checkpoint = latest
                utils.logger.info(
                    f"[RedditDetailHandler] resume checkpoint={latest.id}"
                )
        if checkpoint is None:
            checkpoint = Checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_DETAIL,
            )
            checkpoint = await self.checkpoint_manager.save_checkpoint(checkpoint)
        return checkpoint

    async def handle(self) -> None:
        post_ids = self._post_ids()
        checkpoint = await self._load_or_create_checkpoint()

        for index, post_id in enumerate(post_ids):
            note_info = await self.checkpoint_manager.get_note_info_from_checkpont(
                checkpoint.id, post_id
            )
            if not note_info or not note_info.is_success_crawled:
                post = await self.reddit_client.get_post(post_id)
                await self.post_processor.batch_save_posts(
                    [post],
                    checkpoint.id,
                    source_keyword="",
                    extra_params_info={"source_mode": constant.CRALER_TYPE_DETAIL},
                )

            await self.comment_processor.batch_get_post_comments(
                [post_id], checkpoint.id
            )
            if index + 1 < len(post_ids):
                await asyncio.sleep(config.CRAWLER_TIME_SLEEP)

        checkpoint = await self.checkpoint_manager.load_checkpoint_by_id(checkpoint.id)
        if checkpoint is None:
            raise RuntimeError("Reddit detail checkpoint 丢失")
        checkpoint.is_completed = True
        await self.checkpoint_manager.update_checkpoint(checkpoint)
        utils.logger.info("[RedditDetailHandler] Reddit detail crawl finished")
