import asyncio
import random
from typing import TYPE_CHECKING

import config
import constant
from model.m_checkpoint import Checkpoint
from media_platform.kuaishou.help import parse_video_info_from_url
from pkg.tools import utils
from .base_handler import BaseHandler

if TYPE_CHECKING:
    from ..client import KuaiShouApiClient
    from repo.checkpoint.checkpoint_store import CheckpointRepoManager
    from ..processors.video_processor import VideoProcessor
    from ..processors.comment_processor import CommentProcessor


class DetailHandler(BaseHandler):
    """Handles detail-based crawling operations for specified videos"""

    def __init__(
        self,
        ks_client: "KuaiShouApiClient",
        checkpoint_manager: "CheckpointRepoManager",
        video_processor: "VideoProcessor",
        comment_processor: "CommentProcessor"
    ):
        """
        Initialize detail handler

        Args:
            ks_client: Kuaishou API client
            checkpoint_manager: Checkpoint manager for resume functionality
            video_processor: Video processing component
            comment_processor: Comment processing component
        """
        super().__init__(ks_client, checkpoint_manager, video_processor, comment_processor)

    async def handle(self) -> None:
        """
        Handle detail-based crawling

        Returns:
            None
        """
        await self.get_specified_videos()

    async def get_specified_videos(self) -> None:
        """
        Get the information and comments of the specified videos with checkpoint support
        Returns:
            None
        """
        utils.logger.info("[DetailHandler.get_specified_videos] Begin get specified videos")
        checkpoint = Checkpoint(platform=constant.KUAISHOU_PLATFORM_NAME, mode=constant.CRALER_TYPE_DETAIL)

        # 如果开启了断点续爬，则加载检查点
        if config.ENABLE_CHECKPOINT:
            lastest_checkpoint = await self.checkpoint_manager.load_checkpoint(
                platform=constant.KUAISHOU_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_DETAIL,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if lastest_checkpoint:
                checkpoint = lastest_checkpoint
                utils.logger.info(
                    f"[DetailHandler.get_specified_videos] Load lastest checkpoint: {lastest_checkpoint.id}"
                )
        await self.checkpoint_manager.save_checkpoint(checkpoint)

        # 配置里允许写纯 ID / /short-video/<id> / 分享短链 /f/<token>。
        # 分享短链要先跟随 302 重定向拿到真实视频 ID，否则整串 token 会被当成
        # photoId 发出去。
        video_ids = []
        for raw in config.KS_SPECIFIED_ID_LIST:
            try:
                video_info = parse_video_info_from_url(raw)

                if video_info.url_type == "short":
                    utils.logger.info(
                        f"[DetailHandler.get_specified_videos] Resolving short link: {raw}"
                    )
                    resolved_url = await self.ks_client.resolve_short_url(raw)
                    if not resolved_url:
                        utils.logger.error(
                            f"[DetailHandler.get_specified_videos] 短链解析失败，跳过: {raw}"
                        )
                        continue
                    video_info = parse_video_info_from_url(resolved_url)
                    utils.logger.info(
                        f"[DetailHandler.get_specified_videos] Short link resolved to video ID: {video_info.video_id}"
                    )

                video_ids.append(video_info.video_id)
                utils.logger.info(
                    f"[DetailHandler.get_specified_videos] Parsed video ID: {video_info.video_id} from {raw}"
                )
            except ValueError as ex:
                utils.logger.error(
                    f"[DetailHandler.get_specified_videos] 解析视频链接失败: {raw}, err: {ex}"
                )
                continue

        # 使用video processor批量处理指定的视频
        processed_video_ids = await self.video_processor.batch_get_video_list(
            video_ids, checkpoint.id
        )

        # 批量获取视频评论
        await self.comment_processor.batch_get_video_comments(processed_video_ids, checkpoint.id)

        # 爬虫请求间隔时间，固定延时基础上加 1-3 秒随机抖动，降低服务端限流概率
        await asyncio.sleep(config.CRAWLER_TIME_SLEEP + random.uniform(1, 3))

        utils.logger.info("[DetailHandler.get_specified_videos] Completed processing specified videos")
