from typing import Dict, List, Optional

from model.m_douyin import DouyinAweme, DouyinAwemeComment, DouyinCreator
from pkg.tools.user_privacy import anonymize_user_id, mask_nickname
from var import source_keyword_var


class DouyinExtractor:
    def __init__(self):
        pass

    def _extract_video_download_url(self, aweme_detail: Dict) -> str:
        """提取视频下载地址

        Args:
            aweme_detail: 视频详情

        Returns:
            str: 视频下载地址
        """
        video_item = aweme_detail.get("video", {})
        url_h264_list = video_item.get("play_addr_h264", {}).get("url_list", [])
        url_256_list = video_item.get("play_addr_256", {}).get("url_list", [])
        url_list = video_item.get("play_addr", {}).get("url_list", [])
        actual_url_list = url_h264_list or url_256_list or url_list
        if not actual_url_list or len(actual_url_list) < 2:
            return ""
        return actual_url_list[-1]

    def _extract_content_cover_url(self, aweme_detail: Dict) -> str:
        """提取视频封面地址

        Args:
            aweme_detail: 视频详情

        Returns:
            str: 视频封面地址
        """
        video_item = aweme_detail.get("video", {})
        raw_cover_url_list = (
            video_item.get("raw_cover", {}) or video_item.get("origin_cover", {})
        ).get("url_list", [])
        if raw_cover_url_list and len(raw_cover_url_list) > 1:
            return raw_cover_url_list[1]
        return ""

    def _extract_avatar_url(self, user_info: Dict) -> str:
        """提取用户头像地址（avatar_thumb 的第一个 URL）。"""
        avatar_url_list = (
            (user_info.get("avatar_thumb") or {}).get("url_list") or []
        )
        if not avatar_url_list:
            return ""
        return str(avatar_url_list[0] or "")

    def extract_aweme_from_dict(self, aweme_data: Dict) -> Optional[DouyinAweme]:
        """
        从API响应字典中提取视频信息

        Args:
            aweme_data: API响应的视频数据

        Returns:
            DouyinAweme: 视频模型对象
        """
        if not aweme_data:
            return None
        return self._extract_aweme_from_dict(aweme_data)

    def _extract_aweme_from_dict(self, aweme_item: Dict) -> DouyinAweme:
        """内部方法：从字典提取视频信息

        Args:
            aweme_item: 视频详情

        Returns:
            DouyinAweme: 视频模型对象
        """
        aweme_info = aweme_item.get("aweme_info", aweme_item)
        statistics = aweme_info.get("statistics", {})
        author_info = aweme_info.get("author", {})

        # 使用辅助方法提取视频和封面URL
        video_download_url = self._extract_video_download_url(aweme_info)
        cover_url = self._extract_content_cover_url(aweme_info)

        return DouyinAweme(
            aweme_id=str(aweme_info.get("aweme_id", "")),
            aweme_type=str(aweme_info.get("aweme_type", "")),
            title=aweme_info.get("preview_title", "") or aweme_info.get("desc", ""),
            desc=aweme_info.get("desc", ""),
            create_time=str(aweme_info.get("create_time", "")),
            liked_count=str(statistics.get("digg_count", "")),
            comment_count=str(statistics.get("comment_count", "")),
            share_count=str(statistics.get("share_count", "")),
            collected_count=str(statistics.get("collect_count", "")),
            aweme_url=f"https://www.douyin.com/video/{aweme_info.get('aweme_id', '')}",
            cover_url=cover_url,
            video_download_url=video_download_url,
            source_keyword=source_keyword_var.get(),
            ip_label=str(
                aweme_info.get("ip_label", "")
                or author_info.get("ip_label", "")
                or ""
            ),
            is_ai_generated=aweme_info.get("aigc_info", {}).get("aigc_label_type", 0),
            sec_uid=str(author_info.get("sec_uid", "") or ""),
            creator_uid=str(author_info.get("uid", "") or ""),
            creator_unique_id=str(author_info.get("unique_id", "") or ""),
            creator_avatar=self._extract_avatar_url(author_info),
            creator_hash=anonymize_user_id(author_info.get("uid", "")),
            nickname=str(author_info.get("nickname", "") or ""),
        )

    def extract_comments_from_dict(
        self, aweme_id: str, comments_data: List[Dict]
    ) -> List[DouyinAwemeComment]:
        """
        从API响应中提取评论列表

        Args:
            aweme_id: 视频ID
            comments_data: 评论数据列表

        Returns:
            List[DouyinAwemeComment]: 评论模型对象列表
        """
        if not comments_data:
            return []

        result = []
        for comment_item in comments_data:
            comment = self._extract_comment_from_dict(aweme_id, comment_item)
            result.append(comment)
        return result

    def _extract_comment_image_list(self, comment_item: Dict) -> List[str]:
        """提取评论图片列表"""
        images_res = []
        image_list = comment_item.get("image_list", [])

        if not image_list:
            return []

        for image in image_list:
            image_url_list = image.get("origin_url", {}).get("url_list", [])
            if image_url_list and len(image_url_list) > 1:
                images_res.append(image_url_list[1])

        return images_res

    def _extract_comment_from_dict(
        self, aweme_id: str, comment_item: Dict
    ) -> DouyinAwemeComment:
        """内部方法：从字典提取评论信息

        Args:
            aweme_id: 视频ID
            comment_item: 评论详情

        Returns:
            DouyinAwemeComment: 评论模型对象
        """

        user_info = comment_item.get("user", {})

        return DouyinAwemeComment(
            comment_id=str(comment_item.get("cid", "")),
            aweme_id=str(aweme_id),
            content=comment_item.get("text", ""),
            create_time=str(comment_item.get("create_time", "")),
            sub_comment_count=str(comment_item.get("reply_comment_total", "")),
            parent_comment_id=str(comment_item.get("reply_id", "") or ""),
            reply_to_reply_id=str(comment_item.get("reply_to_reply_id", "") or ""),
            like_count=str(comment_item.get("digg_count", "")),
            pictures=",".join(self._extract_comment_image_list(comment_item)),
            ip_label=str(comment_item.get("ip_label", "") or ""),
            sec_uid=str(user_info.get("sec_uid", "") or ""),
            creator_uid=str(user_info.get("uid", "") or ""),
            creator_unique_id=str(user_info.get("unique_id", "") or ""),
            creator_avatar=self._extract_avatar_url(user_info),
            creator_hash=anonymize_user_id(user_info.get("uid", "")),
            nickname=str(user_info.get("nickname", "") or ""),
        )

    def extract_creator_from_dict(self, user_data: Dict) -> Optional[DouyinCreator]:
        """
        从API响应中提取创作者信息

        Args:
            user_data: 创作者数据

        Returns:
            DouyinCreator: 创作者模型对象
        """
        if not user_data:
            return None

        user_info = user_data.get("user", {}) or user_data
        statistics = user_info.get("statistics", {})

        return DouyinCreator(
            creator_hash=anonymize_user_id(user_info.get("uid", "")),
            nickname=mask_nickname(user_info.get("nickname", "")),
            follows=str(statistics.get("following_count", "")),
            fans=str(statistics.get("follower_count", "")),
            interaction=str(statistics.get("total_favorited", "")),
            videos_count=str(statistics.get("aweme_count", "")),
        )
