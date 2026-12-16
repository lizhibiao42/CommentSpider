# -*- coding: utf-8 -*-
from typing import Optional, List

from pydantic import Field

from pkg.tools.user_privacy import PrivacyBaseModel


class WeiboNote(PrivacyBaseModel):
    """微博笔记模型"""

    # 笔记基本信息
    note_id: str = Field(default="", description="笔记ID")
    content: str = Field(default="", description="笔记内容")
    create_time: str = Field(default="", description="创建时间戳")
    create_date_time: str = Field(default="", description="创建日期时间")
    liked_count: str = Field(default="", description="点赞数")
    comments_count: str = Field(default="", description="评论数")
    shared_count: str = Field(default="", description="转发数")
    note_url: str = Field(default="", description="笔记URL")

    # 媒体信息
    image_list: str = Field(default="", description="图片列表")
    video_url: str = Field(default="", description="视频URL")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # 其他信息
    source_keyword: str = Field(default="", description="搜索来源关键字")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")


class WeiboComment(PrivacyBaseModel):
    """微博评论模型"""

    # 评论基本信息
    comment_id: str = Field(default="", description="评论ID")
    note_id: str = Field(default="", description="笔记ID")
    content: str = Field(default="", description="评论内容")
    create_time: str = Field(default="", description="创建时间戳")
    create_date_time: str = Field(default="", description="创建日期时间")
    sub_comment_count: str = Field(default="", description="子评论数")
    like_count: str = Field(default="0", description="点赞数")
    parent_comment_id: str = Field(default="", description="父评论ID")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # 子评论列表（仅用于内存中传递，不写入数据库）
    sub_comments: Optional[List['WeiboComment']] = Field(default=None, description="子评论列表")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")


class WeiboCreator(PrivacyBaseModel):
    """微博创作者模型"""

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # 统计信息
    follows: str = Field(default="", description="关注数")
    fans: str = Field(default="", description="粉丝数")
    tag_list: str = Field(default="", description="标签列表")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")
