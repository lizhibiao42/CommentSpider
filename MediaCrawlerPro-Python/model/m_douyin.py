# -*- coding: utf-8 -*-
from typing import ClassVar

from pydantic import Field

from pkg.tools.user_privacy import PrivacyBaseModel


class DouyinAweme(PrivacyBaseModel):
    """
    抖音视频
    """
    aweme_id: str = Field(default="", description="视频ID")
    aweme_type: str = Field(default="", description="视频类型")
    title: str = Field(default="", description="视频标题")
    desc: str = Field(default="", description="视频描述")
    create_time: str = Field(default="", description="视频发布时间戳")
    liked_count: str = Field(default="", description="视频点赞数")
    comment_count: str = Field(default="", description="视频评论数")
    share_count: str = Field(default="", description="视频分享数")
    collected_count: str = Field(default="", description="视频收藏数")
    aweme_url: str = Field(default="", description="视频详情页URL")
    cover_url: str = Field(default="", description="视频封面图URL")
    video_download_url: str = Field(default="", description="视频下载地址")
    source_keyword: str = Field(default="", description="搜索来源关键字")
    ip_label: str = Field(default="", description="视频IP属地")
    is_ai_generated: int = Field(default=0, description="作者是否声明视频为AI生成")
    sec_uid: str = Field(default="", description="作者sec_uid")
    creator_uid: str = Field(default="", description="作者UID")
    creator_unique_id: str = Field(default="", description="作者抖音号")
    creator_avatar: str = Field(default="", description="作者头像URL")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="用户昵称")

    privacy_preserve_fields: ClassVar[frozenset[str]] = frozenset(
        {"sec_uid", "nickname", "creator_uid", "creator_unique_id", "creator_avatar"}
    )


class DouyinAwemeComment(PrivacyBaseModel):
    """
    抖音视频评论
    """
    comment_id: str = Field(default="", description="评论ID")
    aweme_id: str = Field(default="", description="视频ID")
    content: str = Field(default="", description="评论内容")
    create_time: str = Field(default="", description="评论时间戳")
    sub_comment_count: str = Field(default="", description="评论回复数")
    parent_comment_id: str = Field(default="", description="父评论ID")
    reply_to_reply_id: str = Field(default="", description="目标评论ID")
    like_count: str = Field(default="", description="点赞数")
    pictures: str = Field(default="", description="评论图片列表")
    ip_label: str = Field(default="", description="评论IP属地")
    sec_uid: str = Field(default="", description="评论者sec_uid")
    creator_uid: str = Field(default="", description="评论者UID")
    creator_unique_id: str = Field(default="", description="评论者抖音号")
    creator_avatar: str = Field(default="", description="评论者头像URL")
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="用户昵称")

    privacy_preserve_fields: ClassVar[frozenset[str]] = frozenset(
        {"sec_uid", "nickname", "creator_uid", "creator_unique_id", "creator_avatar"}
    )


class DouyinCreator(PrivacyBaseModel):
    """
    抖音创作者
    """
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    follows: str = Field(default="", description="关注数")
    fans: str = Field(default="", description="粉丝数")
    interaction: str = Field(default="", description="获赞数")
    videos_count: str = Field(default="", description="作品数")
