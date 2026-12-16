# -*- coding: utf-8 -*-
from typing import Optional

from pydantic import BaseModel, Field

from pkg.tools.user_privacy import PrivacyBaseModel


class BilibiliVideo(PrivacyBaseModel):
    """B站视频模型"""

    # 视频基本信息
    video_id: str = Field(default="", description="视频ID (aid)")
    bvid: str = Field(default="", description="视频ID (bvid)")
    video_type: str = Field(default="", description="视频类型")
    title: str = Field(default="", description="视频标题")
    desc: str = Field(default="", description="视频描述")
    create_time: str = Field(default="", description="视频发布时间戳")
    duration: str = Field(default="", description="视频时长")

    # 视频统计信息
    liked_count: str = Field(default="", description="视频点赞数")
    video_play_count: str = Field(default="", description="视频播放数量")
    video_danmaku: str = Field(default="", description="视频弹幕数量")
    video_comment: str = Field(default="", description="视频评论数量")

    # 视频链接
    video_url: str = Field(default="", description="视频详情URL")
    video_cover_url: str = Field(default="", description="视频封面图URL")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # 其他信息
    source_keyword: str = Field(default="", description="搜索来源关键字")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")


class BilibiliComment(PrivacyBaseModel):
    """B站视频评论模型"""

    # 评论基本信息
    comment_id: str = Field(default="", description="评论ID")
    video_id: str = Field(default="", description="视频ID")
    content: str = Field(default="", description="评论内容")
    create_time: str = Field(default="", description="评论时间戳")

    # 评论统计信息
    sub_comment_count: str = Field(default="", description="评论回复数")
    like_count: str = Field(default="0", description="点赞数")

    # 评论关系
    parent_comment_id: str = Field(default="", description="父评论ID")

    # 评论附图
    pictures: str = Field(default="", description="评论图片链接列表，逗号分隔")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")


class BilibiliUpInfo(PrivacyBaseModel):
    """B站UP主信息模型"""

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")

    # UP主统计信息
    follower_count: str = Field(default="", description="粉丝数")
    following_count: str = Field(default="", description="关注数")
    content_count: str = Field(default="", description="作品数")

    # 时间戳字段（仅在写入数据库时使用）
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录最后修改时间戳")


# 保留原有的模型以确保兼容性
class CreatorQueryResponse(PrivacyBaseModel):
    """
    查询创作者主页响应
    """
    creator_hash: str = Field(default="", title="匿名创作者哈希", description="匿名创作者哈希")
    nickname: str = Field(..., title="昵称", description="脱敏昵称")
    follower_count: str = Field(default="", title="粉丝数", description="粉丝数")
    following_count: str = Field(default="", title="关注数", description="关注数")
    content_count: str = Field(default="", title="作品数", description="作品数")


class VideoIdInfo(BaseModel):
    """
    批量获取视频评论的请求参数
    """
    aid: str = Field(..., title="B站的视频ID,用户不可见的，通常在一些列表接口中返回的，爬取评论需要这个ID")
    bvid: str = Field(..., title="B站的视频ID，用户可见的")
