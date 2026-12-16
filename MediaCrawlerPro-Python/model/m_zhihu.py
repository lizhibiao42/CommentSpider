# -*- coding: utf-8 -*-
from typing import Optional

from pydantic import Field

from pkg.tools.user_privacy import PrivacyBaseModel


class ZhihuContent(PrivacyBaseModel):
    """
    知乎内容（回答、文章、视频）
    """
    content_id: str = Field(default="", description="内容ID")
    content_type: str = Field(default="", description="内容类型(article | answer | zvideo)")
    content_text: str = Field(default="", description="内容文本, 如果是视频类型这里为空")
    content_url: str = Field(default="", description="内容落地链接")
    question_id: str = Field(default="", description="问题ID, type为answer时有值")
    title: str = Field(default="", description="内容标题")
    desc: str = Field(default="", description="内容描述")
    created_time: int = Field(default=0, description="创建时间")
    updated_time: int = Field(default=0, description="更新时间")
    voteup_count: int = Field(default=0, description="赞同人数")
    comment_count: int = Field(default=0, description="评论数量")
    source_keyword: str = Field(default="", description="来源关键词")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    user_nickname: str = Field(default="", description="脱敏用户昵称")


class ZhihuComment(PrivacyBaseModel):
    """
    知乎评论
    """

    comment_id: str = Field(default="", description="评论ID")
    parent_comment_id: str = Field(default="", description="父评论ID")
    content: str = Field(default="", description="评论内容")
    publish_time: int = Field(default=0, description="发布时间")
    sub_comment_count: int = Field(default=0, description="子评论数")
    like_count: int = Field(default=0, description="点赞数")
    dislike_count: int = Field(default=0, description="踩数")
    content_id: str = Field(default="", description="内容ID")
    content_type: str = Field(default="", description="内容类型(article | answer | zvideo)")

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    user_nickname: str = Field(default="", description="脱敏用户昵称")


class ZhihuCreator(PrivacyBaseModel):
    """
    知乎创作者
    """
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    user_nickname: str = Field(default="", description="脱敏用户昵称")
    url_token: str = Field(default="", description="运行态用户url_token，不写入持久化结果")
    follows: int = Field(default=0, description="关注数")
    fans: int = Field(default=0, description="粉丝数")
    anwser_count: int = Field(default=0, description="回答数")
    video_count: int = Field(default=0, description="视频数")
    question_count: int = Field(default=0, description="提问数")
    article_count: int = Field(default=0, description="文章数")
    column_count: int = Field(default=0, description="专栏数")
    get_voteup_count: int = Field(default=0, description="获得的赞同数")
