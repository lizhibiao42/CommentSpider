# -*- coding: utf-8 -*-
from typing import ClassVar

from pydantic import BaseModel, Field

from pkg.tools.user_privacy import PrivacyBaseModel


class NoteUrlInfo(BaseModel):
    note_id: str = Field(title="note id")
    xsec_token: str = Field(title="xsec token")
    xsec_source: str = Field(title="xsec source")


class CreatorUrlInfo(BaseModel):
    creator_id: str = Field(title="creator id")
    xsec_token: str = Field(title="xsec token")
    xsec_source: str = Field(title="xsec source")


class XhsNote(PrivacyBaseModel):
    """
    小红书笔记
    """

    note_id: str = Field(default="", description="笔记ID")
    type: str = Field(default="", description="笔记类型(normal | video)")
    title: str = Field(default="", description="笔记标题")
    desc: str = Field(default="", description="笔记描述")
    video_url: str = Field(default="", description="视频链接")
    time: str = Field(default="", description="发布时间戳")
    last_update_time: str = Field(default="", description="最后更新时间戳")
    image_list: str = Field(default="", description="图片链接列表，逗号分隔")
    tag_list: str = Field(default="", description="标签列表，逗号分隔")
    note_url: str = Field(default="", description="笔记链接")
    source_keyword: str = Field(default="", description="来源关键词")
    user_id: str = Field(default="", description="用户ID")
    creator_avatar: str = Field(default="", description="用户头像URL")
    ip_location: str = Field(default="", description="IP属地")

    liked_count: str = Field(default="", description="点赞数")
    collected_count: str = Field(default="", description="收藏数")
    comment_count: str = Field(default="", description="评论数")
    share_count: str = Field(default="", description="分享数")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="用户昵称")

    privacy_preserve_fields: ClassVar[frozenset[str]] = frozenset(
        {"user_id", "ip_location", "nickname", "creator_avatar"}
    )


class XhsComment(PrivacyBaseModel):
    """
    小红书评论
    """

    comment_id: str = Field(default="", description="评论ID")
    parent_comment_id: str = Field(default="", description="父评论ID")
    target_comment_id: str = Field(default="", description="目标评论ID（回复某条评论）")
    note_id: str = Field(default="", description="笔记ID")
    content: str = Field(default="", description="评论内容")
    create_time: str = Field(default="", description="创建时间戳")
    sub_comment_count: str = Field(default="0", description="子评论数")
    like_count: str = Field(default="", description="点赞数")
    pictures: str = Field(default="", description="图片链接列表，逗号分隔")
    note_url: str = Field(default="", description="笔记链接")
    user_id: str = Field(default="", description="评论者用户ID")
    creator_avatar: str = Field(default="", description="评论者头像URL")
    ip_location: str = Field(default="", description="IP属地")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="用户昵称")

    privacy_preserve_fields: ClassVar[frozenset[str]] = frozenset(
        {"user_id", "ip_location", "nickname", "creator_avatar"}
    )


class XhsCreator(PrivacyBaseModel):
    """
    小红书创作者
    """

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    follows: str = Field(default="", description="关注数")
    fans: str = Field(default="", description="粉丝数")
    interaction: str = Field(default="", description="互动数")
    tag_list: str = Field(default="", description="标签列表，JSON字符串")
