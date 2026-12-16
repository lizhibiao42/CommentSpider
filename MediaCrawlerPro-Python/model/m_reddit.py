# -*- coding: utf-8 -*-
from typing import Optional

from pydantic import Field

from pkg.tools.user_privacy import PrivacyBaseModel


class RedditPost(PrivacyBaseModel):
    """Reddit 帖子模型。"""

    post_id: str = Field(default="", description="帖子 ID")
    title: str = Field(default="", description="标题")
    self_text: str = Field(default="", description="正文")
    subreddit: str = Field(default="", description="Subreddit 名称")
    created_utc: str = Field(default="", description="创建时间戳")
    created_date_time: str = Field(default="", description="创建日期时间")
    score: str = Field(default="0", description="帖子得分")
    upvote_ratio: str = Field(default="", description="赞踩比例")
    comment_count: str = Field(default="0", description="评论数")
    post_url: str = Field(default="", description="Reddit 帖子 URL")
    external_url: str = Field(default="", description="外链 URL")
    post_type: str = Field(default="", description="帖子类型")
    over_18: bool = Field(default=False, description="是否 NSFW")
    spoiler: bool = Field(default=False, description="是否剧透")
    locked: bool = Field(default=False, description="是否锁帖")
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    source_keyword: str = Field(default="", description="搜索来源关键词")
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录更新时间戳")


class RedditComment(PrivacyBaseModel):
    """Reddit 一级评论模型。"""

    comment_id: str = Field(default="", description="评论 ID")
    post_id: str = Field(default="", description="帖子 ID")
    content: str = Field(default="", description="评论正文")
    created_utc: str = Field(default="", description="创建时间戳")
    created_date_time: str = Field(default="", description="创建日期时间")
    score: str = Field(default="0", description="评论得分")
    parent_comment_id: str = Field(default="", description="父级 fullname")
    controversiality: str = Field(default="0", description="争议度")
    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录更新时间戳")


class RedditCreator(PrivacyBaseModel):
    """隐私安全的 Reddit 创作者主页统计。"""

    creator_hash: str = Field(default="", description="匿名创作者哈希")
    nickname: str = Field(default="", description="脱敏用户昵称")
    created_utc: str = Field(default="", description="账号创建时间戳")
    created_date_time: str = Field(default="", description="账号创建日期时间")
    total_karma: str = Field(default="0", description="总 Karma")
    link_karma: str = Field(default="0", description="帖子 Karma")
    comment_karma: str = Field(default="0", description="评论 Karma")
    awarder_karma: str = Field(default="0", description="送出奖励 Karma")
    awardee_karma: str = Field(default="0", description="收到奖励 Karma")
    is_gold: bool = Field(default=False, description="是否 Reddit Premium")
    is_mod: bool = Field(default=False, description="是否版主")
    is_employee: bool = Field(default=False, description="是否 Reddit 员工")
    is_suspended: bool = Field(default=False, description="账号是否停用")
    over_18: bool = Field(default=False, description="是否标记为成人内容账号")
    add_ts: Optional[int] = Field(default=None, description="记录添加时间戳")
    last_modify_ts: Optional[int] = Field(default=None, description="记录更新时间戳")
