import asyncio
import random
from typing import Dict, List, TYPE_CHECKING

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from repo.platform_save_data import kuaishou as kuaishou_store
from .base_handler import BaseHandler

if TYPE_CHECKING:
    from ..client import KuaiShouApiClient
    from repo.checkpoint.checkpoint_store import CheckpointRepoManager
    from ..processors.video_processor import VideoProcessor
    from ..processors.comment_processor import CommentProcessor


class HomefeedHandler(BaseHandler):
    """Handles homefeed-based crawling operations"""

    def __init__(
            self,
            ks_client: "KuaiShouApiClient",
            checkpoint_manager: "CheckpointRepoManager",
            video_processor: "VideoProcessor",
            comment_processor: "CommentProcessor"
    ):
        """
        Initialize homefeed handler

        Args:
            ks_client: Kuaishou API client
            checkpoint_manager: Checkpoint manager for resume functionality
            video_processor: Video processing component
            comment_processor: Comment processing component
        """
        super().__init__(ks_client, checkpoint_manager, video_processor, comment_processor)

    async def handle(self) -> None:
        """
        Handle homefeed-based crawling

        Returns:
            None
        """
        await self.get_homefeed_videos()

    async def get_homefeed_videos(self) -> None:
        """
        Get homefeed videos and comments with checkpoint support
        Returns:
            None
        """
        utils.logger.info(
            "[HomefeedHandler.get_homefeed_videos] Begin get kuaishou homefeed videos"
        )

        checkpoint = Checkpoint(
            platform=constant.KUAISHOU_PLATFORM_NAME,
            mode=constant.CRALER_TYPE_HOMEFEED,
            current_homefeed_cursor="",
        )

        # 如果开启了断点续爬，则加载检查点
        if config.ENABLE_CHECKPOINT:
            lastest_checkpoint = await self.checkpoint_manager.load_checkpoint(
                platform=constant.KUAISHOU_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_HOMEFEED,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if lastest_checkpoint:
                checkpoint = lastest_checkpoint
                utils.logger.info(
                    f"[HomefeedHandler.get_homefeed_videos] Load lastest checkpoint: {lastest_checkpoint.id}"
                )
        await self.checkpoint_manager.save_checkpoint(checkpoint)

        # 从checkpoint恢复游标和计数
        pcursor = checkpoint.current_homefeed_cursor or ""
        saved_video_count = 0

        utils.logger.info(
            f"[HomefeedHandler.get_homefeed_videos] Resume from cursor: {pcursor}, saved_count: {saved_video_count}"
        )

        while saved_video_count <= config.CRAWLER_MAX_NOTES_COUNT:
            try:
                homefeed_videos_res = await self.ks_client.get_homefeed_videos(pcursor)
                if not homefeed_videos_res:
                    utils.logger.info(
                        "[HomefeedHandler.get_homefeed_videos] No more content!"
                    )
                    break

                brilliant_type_data: Dict = homefeed_videos_res.get("brilliantTypeData")
                videos_list: List[Dict] = brilliant_type_data.get("feeds", [])

                if not videos_list:
                    utils.logger.info(
                        "[HomefeedHandler.get_homefeed_videos] No more content!"
                    )
                    break

                video_id_list = []
                for video_detail in videos_list:
                    # 限制爬取数量，避免超过 CRAWLER_MAX_NOTES_COUNT
                    if saved_video_count >= config.CRAWLER_MAX_NOTES_COUNT:
                        utils.logger.info(
                            f"[HomefeedHandler.get_homefeed_videos] Reached max videos count: {config.CRAWLER_MAX_NOTES_COUNT}"
                        )
                        break

                    # photo 可能是 null（视频已删除/私密），.get 的默认值兜不住 null
                    video_id = (video_detail.get("photo") or {}).get("id")
                    if not video_id:
                        continue

                    video_id_list.append(video_id)

                    # 检查是否已经爬取过
                    if await self.checkpoint_manager.check_note_is_crawled_in_checkpoint(
                            checkpoint_id=checkpoint.id, note_id=video_id
                    ):
                        utils.logger.info(
                            f"[HomefeedHandler.get_homefeed_videos] video {video_id} is already crawled, skip"
                        )
                        saved_video_count += 1
                        continue

                    await self.checkpoint_manager.add_note_to_checkpoint(
                        checkpoint_id=checkpoint.id,
                        note_id=video_id,
                        extra_params_info={},
                        is_success_crawled=True,
                    )

                    video_item = self.ks_client._extractor.extract_video_from_dict(video_detail)
                    if video_item:
                        await kuaishou_store.update_kuaishou_video(video_item=video_item)
                    saved_video_count += 1

                # 批量获取视频评论
                await self.comment_processor.batch_get_video_comments(video_id_list, checkpoint.id)

                pcursor = brilliant_type_data.get("pcursor", "")

                if pcursor == "no_more":
                    utils.logger.info(
                        "[HomefeedHandler.get_homefeed_videos] No more content!"
                    )
                    break

                if saved_video_count >= config.CRAWLER_MAX_NOTES_COUNT:
                    utils.logger.info(
                        f"[HomefeedHandler.get_homefeed_videos] Reached max videos count: {config.CRAWLER_MAX_NOTES_COUNT}"
                    )
                    break

                # 爬虫请求间隔时间，固定延时基础上加 1-3 秒随机抖动，降低服务端限流概率
                await asyncio.sleep(config.CRAWLER_TIME_SLEEP + random.uniform(1, 3))

                utils.logger.info(
                    f"[HomefeedHandler.get_homefeed_videos] Get homefeed videos, saved_video_count: {saved_video_count}"
                )

            except Exception as ex:
                utils.logger.error(
                    f"[HomefeedHandler.get_homefeed_videos] Get homefeed videos error: {ex}"
                )
                # 发生异常了，则打印当前爬取的游标和计数，用于后续继续爬取
                utils.logger.info(
                    "------------------------------------------记录当前爬取的游标和计数------------------------------------------"
                )
                for i in range(3):
                    utils.logger.error(
                        f"[HomefeedHandler.get_homefeed_videos] Current cursor: {pcursor}, saved_video_count: {saved_video_count}"
                    )
                utils.logger.info(
                    "------------------------------------------记录当前爬取的游标和计数---------------------------------------------------"
                )

                utils.logger.info(
                    f"[HomefeedHandler.get_homefeed_videos] 可以在配置文件中开启断点续爬功能，继续爬取当前位置的信息"
                )
                return

            finally:
                # 更新检查点状态
                lastest_checkpoint = (
                    await self.checkpoint_manager.load_checkpoint_by_id(checkpoint.id)
                )
                lastest_checkpoint.current_homefeed_cursor = pcursor
                await self.checkpoint_manager.update_checkpoint(lastest_checkpoint)

        utils.logger.info(
            "[HomefeedHandler.get_homefeed_videos] Kuaishou homefeed videos crawler finished ..."
        )
