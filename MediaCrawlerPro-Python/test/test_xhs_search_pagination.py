# -*- coding: utf-8 -*-
"""小红书搜索翻页的边界行为测试。

覆盖两个问题：
1. has_more=False 的那一页仍然带着结果，不能在处理之前就 break
2. 单个关键词翻页出错时，不应放弃剩余所有关键词
"""

import asyncio

import config
from media_platform.xhs.handlers.search_handler import SearchHandler


class StubXhsClient:
    """第一页 has_more=True，第二页 has_more=False 但仍有 20 条数据。"""

    def __init__(self, fail_on_keyword: str = ""):
        self.fail_on_keyword = fail_on_keyword
        self.requested = []

    async def get_note_by_keyword(self, keyword, page, sort, **kwargs):
        self.requested.append((keyword, page))
        if keyword == self.fail_on_keyword:
            raise RuntimeError("模拟接口异常")
        if page == 1:
            return {
                "has_more": True,
                "items": [
                    {"id": f"{keyword}-p1-{i}", "model_type": "note"} for i in range(20)
                ],
            }
        # 最后一页：has_more 为 False，但 items 非空
        return {
            "has_more": False,
            "items": [
                {"id": f"{keyword}-p2-{i}", "model_type": "note"} for i in range(20)
            ],
        }


class StubCheckpointManager:
    def __init__(self):
        self.checkpoint = None

    async def load_checkpoint(self, **kwargs):
        return self.checkpoint

    async def save_checkpoint(self, checkpoint):
        checkpoint.id = checkpoint.id or "xhs_search_test"
        self.checkpoint = checkpoint
        return checkpoint

    async def update_checkpoint(self, checkpoint):
        self.checkpoint = checkpoint
        return checkpoint

    async def load_checkpoint_by_id(self, checkpoint_id):
        return self.checkpoint


class StubNoteProcessor:
    def __init__(self):
        self.saved = []

    async def batch_get_note_list(self, note_list, checkpoint_id=""):
        ids = [item["note_id"] for item in note_list]
        self.saved.extend(ids)
        return ids, ["token"] * len(ids)


class StubCommentProcessor:
    async def batch_get_note_comments(self, note_ids, xsec_tokens, checkpoint_id=""):
        return None


def _handler(client, note_processor):
    return SearchHandler(
        client, StubCheckpointManager(), note_processor, StubCommentProcessor()
    )


def test_last_page_is_not_discarded(monkeypatch):
    """has_more=False 的那一页有 20 条数据，不能整页丢掉。"""
    monkeypatch.setattr(config, "KEYWORDS", "测试词")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 100)
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", False)
    monkeypatch.setattr(config, "START_PAGE", 1)
    monkeypatch.setattr(config, "SORT_TYPE", "")

    note_processor = StubNoteProcessor()
    asyncio.run(_handler(StubXhsClient(), note_processor).search())

    assert len(note_processor.saved) == 40, (
        f"应拿到两页共 40 条，实际 {len(note_processor.saved)} 条——"
        "最后一页被丢弃说明 has_more 判断位置有误"
    )


def test_one_keyword_failure_does_not_abort_remaining_keywords(monkeypatch):
    """第一个关键词报错，后面的关键词仍应继续爬取。"""
    monkeypatch.setattr(config, "KEYWORDS", "坏词,好词")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 100)
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", False)
    monkeypatch.setattr(config, "START_PAGE", 1)
    monkeypatch.setattr(config, "SORT_TYPE", "")

    client = StubXhsClient(fail_on_keyword="坏词")
    checkpoint_manager = StubCheckpointManager()
    note_processor = StubNoteProcessor()
    asyncio.run(
        SearchHandler(
            client,
            checkpoint_manager,
            note_processor,
            StubCommentProcessor(),
        ).search()
    )

    requested_keywords = {keyword for keyword, _ in client.requested}
    assert "好词" in requested_keywords, "第一个关键词失败不应放弃剩余关键词"
    assert len(note_processor.saved) == 40
    assert checkpoint_manager.checkpoint.failed_search_pages == [
        {"keyword": "坏词", "page": 1}
    ]


def test_failed_keyword_is_retried_from_checkpoint(monkeypatch):
    """失败关键词应在下次断点恢复时优先补抓，成功后清除失败记录。"""
    monkeypatch.setattr(config, "KEYWORDS", "坏词,好词")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 100)
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", False)
    monkeypatch.setattr(config, "START_PAGE", 1)
    monkeypatch.setattr(config, "SORT_TYPE", "")

    checkpoint_manager = StubCheckpointManager()
    first_client = StubXhsClient(fail_on_keyword="坏词")
    asyncio.run(
        SearchHandler(
            first_client,
            checkpoint_manager,
            StubNoteProcessor(),
            StubCommentProcessor(),
        ).search()
    )

    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", True)
    resumed_client = StubXhsClient()
    asyncio.run(
        SearchHandler(
            resumed_client,
            checkpoint_manager,
            StubNoteProcessor(),
            StubCommentProcessor(),
        ).search()
    )

    assert resumed_client.requested[0] == ("坏词", 1)
    assert ("好词", 3) in resumed_client.requested
    assert checkpoint_manager.checkpoint.failed_search_pages == []
