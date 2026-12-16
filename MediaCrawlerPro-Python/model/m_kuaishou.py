# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field

from pkg.tools.user_privacy import PrivacyBaseModel


class VideoUrlInfo(BaseModel):
    """快手视频 URL 信息

    url_type:
        - normal: 纯 ID 或 /short-video/<id>，video_id 即可直接使用
        - short:  分享短链 /f/<share_token>，路径里是 token 不是视频 ID，
                  需要先跟随 302 重定向再解析
    """

    video_id: str = Field(title="video id (photo id)")
    url_type: str = Field(default="normal", title="url type: normal | short")


class KuaishouVideo(PrivacyBaseModel):
    """
    快手视频
    """

    video_id: str = Field(default="", description="视频ID")
    video_type: str = Field(default="", description="视频类型")
    title: str = Field(default="", description="视频标题")
    desc: str = Field(default="", description="视频描述")
    create_time: str = Field(default="", description="创建时间戳")
    liked_count: str = Field(default="", description="点赞数")
    viewd_count: str = Field(default="", description="观看数")
    video_url: str = Field(default="", description="视频详情页URL")
    video_cover_url: str = Field(default="", description="视频封面图URL")
    video_play_url: str = Field(default="", description="视频播放URL")
    source_keyword: str = Field(default="", description="搜索来源关键字")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")


class KuaishouVideoComment(PrivacyBaseModel):
    """
    快手视频评论
    """

    comment_id: str = Field(default="", description="评论ID")
    parent_comment_id: str = Field(default="", description="父评论ID")
    video_id: str = Field(default="", description="视频ID")
    content: str = Field(default="", description="评论内容")
    create_time: str = Field(default="", description="评论时间戳")
    sub_comment_count: str = Field(default="", description="子评论数")
    like_count: str = Field(default="", description="点赞数")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")


class KuaishouCreator(PrivacyBaseModel):
    """
    快手创作者
    """

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    follows: str = Field(default="", description="关注数")
    fans: str = Field(default="", description="粉丝数")
    videos_count: str = Field(default="", description="作品数")
