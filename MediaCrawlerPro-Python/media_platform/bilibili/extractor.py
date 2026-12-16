import json
import re
import urllib.parse
from typing import Dict, List, Optional

from model.m_bilibili import BilibiliVideo, BilibiliComment, BilibiliUpInfo
from pkg.tools.user_privacy import anonymize_user_id, mask_nickname
from var import source_keyword_var


class BilibiliExtractor:
    """Bilibili数据提取器"""

    def __init__(self):
        pass

    def extract_video_from_dict(self, video_data: Dict) -> Optional[BilibiliVideo]:
        """
        从API响应字典中提取视频信息

        Args:
            video_data: API响应的视频数据

        Returns:
            BilibiliVideo: 视频模型对象
        """
        if not video_data:
            return None

        # 提取统计信息
        stat = video_data.get("stat", {})
        owner = video_data.get("owner", {})

        return BilibiliVideo(
            video_id=str(video_data.get("aid", "")),
            bvid=video_data.get("bvid", ""),
            video_type=video_data.get("tname", ""),
            title=video_data.get("title", ""),
            desc=video_data.get("desc", ""),
            create_time=str(video_data.get("pubdate", "")),
            duration=str(video_data.get("duration", "")),

            # 统计信息
            liked_count=str(stat.get("like", "")),
            video_play_count=str(stat.get("view", "")),
            video_danmaku=str(stat.get("danmaku", "")),
            video_comment=str(stat.get("reply", "")),

            # 视频链接
            video_url=f"https://www.bilibili.com/video/{video_data.get('bvid', '')}",
            video_cover_url=video_data.get("pic", ""),

            creator_hash=anonymize_user_id(owner.get("mid", "")),
            nickname=mask_nickname(owner.get("name", "")),

            # 其他信息
            source_keyword=source_keyword_var.get()
        )

    def extract_comments_from_dict(self, video_id: str, comments_data: List[Dict]) -> List[BilibiliComment]:
        """
        从API响应中提取评论列表

        Args:
            video_id: 视频ID
            comments_data: 评论数据列表

        Returns:
            List[BilibiliComment]: 评论模型对象列表
        """
        if not comments_data:
            return []

        result = []
        for comment_item in comments_data:
            comment = self._extract_comment_from_dict(video_id, comment_item)
            if comment:
                result.append(comment)
        return result

    @staticmethod
    def _extract_comment_image_list(comment_item: Dict) -> List[str]:
        """提取评论附图：content.pictures[].img_src，接口返回 http，统一升级为 https"""
        pictures = (comment_item.get("content") or {}).get("pictures") or []
        images_res: List[str] = []
        for picture in pictures:
            img_src = str((picture or {}).get("img_src") or "").strip()
            if not img_src:
                continue
            if img_src.startswith("http://"):
                img_src = "https://" + img_src[len("http://"):]
            images_res.append(img_src)
        return images_res

    def _extract_comment_from_dict(self, video_id: str, comment_item: Dict) -> Optional[BilibiliComment]:
        """内部方法：从字典提取评论信息"""
        if not comment_item:
            return None

        member = comment_item.get("member", {})

        return BilibiliComment(
            comment_id=str(comment_item.get("rpid", "")),
            video_id=str(video_id),
            content=(comment_item.get("content") or {}).get("message", ""),
            create_time=str(comment_item.get("ctime", "")),

            # 统计信息
            sub_comment_count=str(comment_item.get("rcount", "")),
            like_count=str(comment_item.get("like", "")),

            # 评论关系
            parent_comment_id=str(comment_item.get("parent", "") or ""),

            # 评论附图
            pictures=",".join(self._extract_comment_image_list(comment_item)),

            creator_hash=anonymize_user_id(member.get("mid", "")),
            nickname=mask_nickname(member.get("uname", ""))
        )

    def extract_up_info_from_dict(self, user_data: Dict) -> Optional[BilibiliUpInfo]:
        """
        从API响应中提取UP主信息

        Args:
            user_data: 用户数据

        Returns:
            BilibiliUpInfo: UP主信息模型对象
        """
        if not user_data:
            return None

        return BilibiliUpInfo(
            creator_hash=anonymize_user_id(user_data.get("mid", "")),
            nickname=mask_nickname(user_data.get("name", "")),

            # 统计信息
            follower_count=str(user_data.get("follower", "0")),
            following_count=str(user_data.get("following", "0")),
            content_count=str(user_data.get("archive_count", "0"))
        )

    def extract_w_webid(self, html: str) -> str:
        """
        提取w_webid

        Args:
            html (str): B站主页HTML

        Returns:
            str: w_webid
        """
        __RENDER_DATA__ = re.search(
            r"<script id=\"__RENDER_DATA__\" type=\"application/json\">(.*?)</script>",
            html,
            re.S,
        ).group(1)
        w_webid = json.loads(urllib.parse.unquote(__RENDER_DATA__))["access_id"]
        return w_webid
