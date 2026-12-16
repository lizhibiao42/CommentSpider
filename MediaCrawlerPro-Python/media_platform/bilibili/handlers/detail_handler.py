from typing import TYPE_CHECKING, List

import config
import constant
from model.m_bilibili import VideoIdInfo
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from .base_handler import BaseHandler

if TYPE_CHECKING:
    from ..client import BilibiliClient
    from repo.checkpoint.checkpoint_store import CheckpointRepoManager
    from ..processors.video_processor import VideoProcessor
    from ..processors.comment_processor import CommentProcessor


class DetailHandler(BaseHandler):
    """Handles detail-based crawling operations for specified videos"""

    def __init__(
        self,
        bili_client: "BilibiliClient",
        checkpoint_manager: "CheckpointRepoManager",
        video_processor: "VideoProcessor",
        comment_processor: "CommentProcessor",
    ):
        """
        Initialize detail handler

        Args:
            bili_client: Bilibili API client
            checkpoint_manager: Checkpoint manager for resume functionality
            video_processor: Video processing component
            comment_processor: Comment processing component
        """
        super().__init__(
            bili_client, checkpoint_manager, video_processor, comment_processor
        )

    async def handle(self) -> None:
        """
        Handle detail-based crawling

        Returns:
            None
        """
        await self.get_specified_videos()

    async def get_specified_videos(self):
        """
        Get the information and comments of the specified videos
        Returns:
            None
        """
        utils.logger.info(
            "[DetailHandler.get_specified_videos] Begin get bilibili specified videos"
        )

        checkpoint = Checkpoint(
            platform=constant.BILIBILI_PLATFORM_NAME, mode=constant.CRALER_TYPE_DETAIL
        )

        # 如果开启了断点续爬，则加载检查点
        if config.ENABLE_CHECKPOINT:
            lastest_checkpoint = await self.checkpoint_manager.load_checkpoint(
                platform=constant.BILIBILI_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_DETAIL,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if lastest_checkpoint:
                checkpoint = lastest_checkpoint
                utils.logger.info(
                    f"[DetailHandler.get_specified_videos] Load lastest checkpoint: {lastest_checkpoint.id}"
                )
        await self.checkpoint_manager.save_checkpoint(checkpoint)

        # 使用指定的视频ID列表
        bvids_list = config.BILI_SPECIFIED_ID_LIST
        video_infos: List[VideoIdInfo] = await self.video_processor.batch_get_video_list_from_bvids(
            bvids_list, checkpoint_id=checkpoint.id
        )
        await self.comment_processor.batch_get_video_comments(
            video_infos, checkpoint_id=checkpoint.id
        )
