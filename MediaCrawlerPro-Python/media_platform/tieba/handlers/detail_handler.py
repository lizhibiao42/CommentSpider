import asyncio
from typing import List, TYPE_CHECKING

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from .base_handler import BaseHandler

if TYPE_CHECKING:
    from ..client import BaiduTieBaClient
    from repo.checkpoint.checkpoint_store import CheckpointRepoManager
    from ..processors.note_processor import NoteProcessor
    from ..processors.comment_processor import CommentProcessor


class DetailHandler(BaseHandler):
    """Handles detail-based crawling operations for specified notes"""

    def __init__(
        self,
        tieba_client: "BaiduTieBaClient",
        checkpoint_manager: "CheckpointRepoManager",
        note_processor: "NoteProcessor",
        comment_processor: "CommentProcessor"
    ):
        """
        Initialize detail handler

        Args:
            tieba_client: Tieba API client
            checkpoint_manager: Checkpoint manager for resume functionality
            note_processor: Note processing component
            comment_processor: Comment processing component
        """
        super().__init__(tieba_client, checkpoint_manager, note_processor, comment_processor)

    async def handle(self) -> None:
        """
        Handle detail-based crawling

        Returns:
            None
        """
        await self.get_specified_notes()

    async def get_specified_notes(
        self, note_id_list: List[str] = None
    ):
        """
        Get the information and comments of the specified post
        Args:
            note_id_list: List of note IDs to crawl, defaults to config.TIEBA_SPECIFIED_ID_LIST

        Returns:
            None
        """
        utils.logger.info(
            "[DetailHandler.get_specified_notes] Begin get tieba specified notes"
        )

        if note_id_list is None:
            note_id_list = config.TIEBA_SPECIFIED_ID_LIST

        checkpoint = Checkpoint(platform=constant.TIEBA_PLATFORM_NAME, mode=constant.CRALER_TYPE_DETAIL)

        # 如果开启了断点续爬，则加载检查点
        if config.ENABLE_CHECKPOINT:
            lastest_checkpoint = await self.checkpoint_manager.load_checkpoint(
                platform=constant.TIEBA_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_DETAIL,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if lastest_checkpoint:
                checkpoint = lastest_checkpoint
                utils.logger.info(
                    f"[DetailHandler.get_specified_notes] Load lastest checkpoint: {lastest_checkpoint.id}"
                )
        await self.checkpoint_manager.save_checkpoint(checkpoint)

        note_details = await self.note_processor.batch_get_note_list(
            note_id_list=note_id_list, checkpoint_id=checkpoint.id
        )
        await self.comment_processor.batch_get_note_comments(
            note_details, checkpoint_id=checkpoint.id
        )

        # 爬虫请求间隔时间
        await asyncio.sleep(config.CRAWLER_TIME_SLEEP)
