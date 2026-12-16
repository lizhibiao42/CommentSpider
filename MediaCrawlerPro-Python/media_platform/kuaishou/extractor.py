# -*- coding: utf-8 -*-
from typing import Dict, List, Optional

from model.m_kuaishou import KuaishouVideo, KuaishouVideoComment, KuaishouCreator
from pkg.tools.user_privacy import anonymize_user_id, mask_nickname
from var import source_keyword_var


class KuaishouExtractor:
    """快手数据提取器"""

    def __init__(self):
        pass

    def extract_video_from_dict(self, video_data: Dict) -> Optional[KuaishouVideo]:
        """
        从API响应字典中提取视频信息

        Args:
            video_data: API响应的视频数据

        Returns:
            KuaishouVideo: 视频模型对象
        """
        if not video_data:
            return None

        # 快手对不可用视频（已删除/私密/不存在）返回的是 photo/author 为 null：
        # .get("photo", {}) 只在 key **缺失** 时给默认值，key 存在且为 null 时拿到的
        # 仍是 None，紧接着 .get("id") 会抛 AttributeError
        photo_info = video_data.get("photo") or {}
        video_id = photo_info.get("id")
        if not video_id:
            return None

        user_info = video_data.get("author") or {}

        return KuaishouVideo(
            video_id=video_id,
            video_type=str(video_data.get("type", "")),
            title=photo_info.get("caption", "")[:500],
            desc=photo_info.get("caption", "")[:500],
            create_time=str(photo_info.get("timestamp", "")),
            liked_count=str(photo_info.get("realLikeCount", "")),
            viewd_count=str(photo_info.get("viewCount", "")),
            video_url=f"https://www.kuaishou.com/short-video/{video_id}",
            video_cover_url=photo_info.get("coverUrl", ""),
            video_play_url=photo_info.get("photoUrl", ""),
            source_keyword=source_keyword_var.get(),
            creator_hash=anonymize_user_id(user_info.get("id", "")),
            nickname=mask_nickname(user_info.get("name", "")),
        )

    def extract_comment_from_dict(
        self,
        video_id: str,
        comment_data: Dict
    ) -> Optional[KuaishouVideoComment]:
        """
        从API响应字典中提取评论信息

        Args:
            video_id: 视频ID
            comment_data: API响应的评论数据

        Returns:
            KuaishouVideoComment: 评论模型对象
        """
        if not comment_data:
            return None

        comment_id = comment_data.get("commentId")
        if not comment_id:
            return None

        return KuaishouVideoComment(
            comment_id=comment_id,
            video_id=video_id,
            content=comment_data.get("content", ""),
            create_time=str(comment_data.get("timestamp", "")),
            sub_comment_count=str(comment_data.get("subCommentCount", 0)),
            like_count=str(
                comment_data.get("realLikedCount", 0)
                if comment_data.get("realLikedCount")
                else 0
            ),
            creator_hash=anonymize_user_id(comment_data.get("authorId", "")),
            nickname=mask_nickname(comment_data.get("authorName", "")),
        )

    def extract_comments_from_list(
        self,
        video_id: str,
        comments_data: List[Dict]
    ) -> List[KuaishouVideoComment]:
        """
        从API响应中提取评论列表

        Args:
            video_id: 视频ID
            comments_data: 评论数据列表

        Returns:
            List[KuaishouVideoComment]: 评论模型对象列表
        """
        if not comments_data:
            return []

        result = []
        for comment_item in comments_data:
            comment = self.extract_comment_from_dict(video_id, comment_item)
            if comment:
                result.append(comment)
        return result

    def extract_comment_from_dict_v2(
        self,
        video_id: str,
        comment_data: Dict
    ) -> Optional[KuaishouVideoComment]:
        """
        从V2 API响应字典中提取评论信息

        V2 API字段映射:
        - comment_id (number) -> comment_id (string)
        - author_id -> creator_hash
        - author_name -> nickname
        - likeCount -> like_count
        - commentCount -> sub_comment_count

        Args:
            video_id: 视频ID
            comment_data: V2 API响应的评论数据

        Returns:
            KuaishouVideoComment: 评论模型对象
        """
        if not comment_data:
            return None

        # V2 API的comment_id是number类型
        comment_id = comment_data.get("comment_id")
        if not comment_id:
            return None

        return KuaishouVideoComment(
            comment_id=str(comment_id),  # 转换为string保持一致
            video_id=video_id,
            content=comment_data.get("content", ""),
            create_time=str(comment_data.get("timestamp", "")),
            sub_comment_count=str(comment_data.get("commentCount", 0)),  # V2使用commentCount
            like_count=str(comment_data.get("likeCount", 0)),  # V2使用likeCount
            creator_hash=anonymize_user_id(comment_data.get("author_id", "")),
            nickname=mask_nickname(comment_data.get("author_name", "")),
        )

    def extract_comments_from_list_v2(
        self,
        video_id: str,
        comments_data: List[Dict]
    ) -> List[KuaishouVideoComment]:
        """
        从V2 API响应中提取评论列表

        Args:
            video_id: 视频ID
            comments_data: V2版本评论数据列表

        Returns:
            List[KuaishouVideoComment]: 评论模型对象列表
        """
        if not comments_data:
            return []

        result = []
        for comment_item in comments_data:
            comment = self.extract_comment_from_dict_v2(video_id, comment_item)
            if comment:
                result.append(comment)
        return result

    def extract_creator_from_dict(self, user_id: str, creator_data: Dict) -> Optional[KuaishouCreator]:
        """
        从API响应中提取创作者信息

        Args:
            user_id: 用户ID
            creator_data: 创作者数据

        Returns:
            KuaishouCreator: 创作者模型对象
        """
        if not creator_data:
            return None

        owner_count = creator_data.get("ownerCount", {})
        profile = creator_data.get("profile", {})

        return KuaishouCreator(
            creator_hash=anonymize_user_id(user_id),
            nickname=mask_nickname(profile.get("user_name", "")),
            follows=str(owner_count.get("follow", "")),
            fans=str(owner_count.get("fan", "")),
            videos_count=str(owner_count.get("photo_public", "")),
        )
