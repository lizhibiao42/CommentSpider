# -*- coding: utf-8 -*-
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field

from pkg.tools.user_privacy import sanitize_raw_payload


class CheckpointNote(BaseModel):
    saved_comment_count: int = Field(0, description="已提交完整评论页及回复的数量")
    note_id: str = Field(..., description="帖子ID")
    extra_params_info: Optional[Dict[str, Any]] = Field(
        None, description="额外参数信息"
    )
    is_success_crawled: bool = Field(False, description="是否成功爬取")
    is_success_crawled_comments: bool = Field(False, description="是否成功爬取评论")
    current_note_comment_cursor: Optional[str] = Field(
        "", description="当前帖子评论游标"
    )

    def model_dump(self, *args, **kwargs) -> Dict[str, Any]:
        data = super().model_dump(*args, **kwargs)
        if data.get("extra_params_info"):
            data["extra_params_info"] = sanitize_raw_payload(data["extra_params_info"])
        return data


class Checkpoint(BaseModel):
    """
    检查点
    """

    # 主键
    acquisition_committed: bool = Field(False, description="托管采集已完成并通过完整性检查")
    id: Optional[str] = Field(None, description="检查点ID")

    # 基础字段
    platform: str = Field(
        ..., description="平台名称，如 xhs、dy、ks、bili、wb、tieba、zhihu"
    )
    mode: str = Field(..., description="模式：search/detail/creator/homefeed")

    # 搜索模式相关字段
    current_search_keyword: Optional[str] = Field(None, description="当前搜索关键词")
    current_search_page: Optional[int] = Field(None, description="当前搜索页码")
    current_search_id: Optional[str] = Field(None, description="当前搜索ID")
    failed_search_pages: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="搜索失败后等待断点续爬的关键词和页码",
    )

    # 创作者模式相关字段
    current_creator_id: Optional[str] = Field(None, description="当前创作者ID")
    current_creator_page: Optional[str] = Field(None, description="当前创作者页码")

    # 首页推荐流相关字段
    current_homefeed_cursor: Optional[str] = Field(
        None, description="当前首页推荐流游标"
    )
    current_homefeed_note_index: Optional[int] = Field(
        None, description="当前首页推荐流笔记索引"
    )

    # 热搜模式相关字段：热搜榜变化很快，恢复时必须使用同一次快照而不是重新读取当前榜单
    current_hot_search_snapshot_ts: Optional[int] = Field(
        None, description="当前热搜榜单快照采集时间戳"
    )
    current_hot_search_snapshot_items: Optional[List[Dict[str, Any]]] = Field(
        [], description="当前热搜榜单原始快照列表"
    )
    current_hot_search_content_ids: Optional[Dict[str, List[str]]] = Field(
        {}, description="每个热搜榜单项对应的内容ID快照"
    )
    is_completed: bool = Field(False, description="检查点是否已完成")

    # 帖子相关字段（搜索模式、详情模式、创作者模式、首页推荐流能用到）
    crawled_note_list: Optional[List[CheckpointNote]] = Field(
        [], description="已爬取的帖子列表"
    )

    def model_dump(self, *args, **kwargs) -> Dict[str, Any]:
        data = super().model_dump(*args, **kwargs)
        data.pop("current_creator_id", None)
        if data.get("current_hot_search_snapshot_items"):
            data["current_hot_search_snapshot_items"] = sanitize_raw_payload(
                data["current_hot_search_snapshot_items"]
            )
        if data.get("crawled_note_list"):
            data["crawled_note_list"] = [
                item.model_dump() if isinstance(item, CheckpointNote) else item
                for item in self.crawled_note_list or []
            ]
        return data
