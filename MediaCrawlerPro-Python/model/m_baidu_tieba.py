# -*- coding: utf-8 -*-
from typing import Optional

from pydantic import Field

from pkg.tools.user_privacy import PrivacyBaseModel


class TiebaNote(PrivacyBaseModel):
    """
    百度贴吧帖子
    """
    note_id: str = Field(..., description="帖子ID")
    title: str = Field(..., description="帖子标题")
    desc: str = Field(default="", description="帖子描述")
    note_url: str = Field(..., description="帖子链接")
    publish_time: str = Field(default="", description="发布时间")
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    user_nickname: str = Field(default="", description="脱敏用户昵称")
    tieba_name: str = Field(..., description="贴吧名称")
    tieba_link: str = Field(..., description="贴吧链接")
    total_replay_num: int = Field(default=0, description="回复总数")
    total_replay_page: int = Field(default=0, description="回复总页数")
    source_keyword: str = Field(default="", description="来源关键词")


class TiebaComment(PrivacyBaseModel):
    """
    百度贴吧评论
    """

    comment_id: str = Field(..., description="评论ID")
    parent_comment_id: str = Field(default="", description="父评论ID")
    content: str = Field(..., description="评论内容")
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    user_nickname: str = Field(default="", description="脱敏用户昵称")
    publish_time: str = Field(default="", description="发布时间")
    sub_comment_count: int = Field(default=0, description="子评论数")
    note_id: str = Field(..., description="帖子ID")
    note_url: str = Field(..., description="帖子链接")
    tieba_id: str = Field(..., description="所属的贴吧ID")
    tieba_name: str = Field(..., description="所属的贴吧名称")
    tieba_link: str = Field(..., description="贴吧链接")




class TiebaCreator(PrivacyBaseModel):
    """
    百度贴吧创作者
    """
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    follows: int = Field(default=0, description="关注数")
    fans: int = Field(default=0, description="粉丝数")
    registration_duration: str = Field(default="", description="注册时长")
