# -*- coding: utf-8 -*-
"""小红书评论翻页在空页响应下的行为测试。

风控降级时接口会返回 has_more=True + 空 comments + 不变的 cursor。
若此时 continue 跳过退避，就会变成不带间隔的紧密循环疯狂请求接口。
"""

import asyncio
from types import SimpleNamespace

import config
from media_platform.xhs.processors import comment_processor as comment_processor_module
from media_platform.xhs.processors.comment_processor import CommentProcessor


class StalledCommentClient:
    """始终返回 has_more=True、空评论、游标不变——风控降级的典型响应。"""

    def __init__(self):
        self.call_count = 0

    async def get_note_comments(self, note_id, cursor, xsec_token):
        self.call_count += 1
        if self.call_count > 200:
            raise AssertionError(
                "评论翻页进入死循环：接口已被请求 200 次仍未退出"
            )
        return [], {"has_more": True, "cursor": "same-cursor"}


class StalledSubCommentClient:
    def __init__(self):
        self.sub_call_count = 0

    async def get_note_comments(self, note_id, cursor, xsec_token):
        return [SimpleNamespace(comment_id="root-1")], {
            "has_more": False,
            "cursor": "next-page",
            "comments": [
                {
                    "sub_comment_has_more": True,
                    "sub_comment_cursor": "same-sub-cursor",
                }
            ],
        }

    async def get_note_sub_comments(self, *args):
        self.sub_call_count += 1
        return [], {"has_more": True, "cursor": "same-sub-cursor"}


class StubCheckpointManager:
    async def get_note_info_from_checkpont(self, checkpoint_id, note_id):
        return SimpleNamespace(saved_comment_count=0)

    def __init__(self):
        self.updates = []

    async def update_note_comment_cursor(self, **kwargs):
        self.updates.append(kwargs)
        return True

    async def get_note_comment_cursor(self, checkpoint_id, note_id):
        return ""


def test_stalled_cursor_breaks_instead_of_looping_forever(monkeypatch):
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(config, "PER_NOTE_MAX_COMMENTS_COUNT", 0)
    monkeypatch.setattr(config, "ENABLE_GET_SUB_COMMENTS", False)

    client = StalledCommentClient()
    checkpoint_manager = StubCheckpointManager()
    processor = CommentProcessor(client, checkpoint_manager, asyncio.Semaphore(1))

    async def run():
        return await asyncio.wait_for(
            processor.get_note_all_comments(
                note_id="note-1",
                xsec_token="token",
                checkpoint_id="cp-1",
            ),
            timeout=10,
        )

    result = asyncio.run(run())

    assert result == []
    # 游标没有推进就应立刻停止，不该反复请求
    assert client.call_count <= 3, (
        f"游标停滞时应尽快退出，实际请求了 {client.call_count} 次"
    )
    assert checkpoint_manager.updates[-1]["is_success_crawled_comments"] is False
    assert checkpoint_manager.updates[-1]["comment_cursor"] == ""


def test_stalled_sub_comments_keep_parent_page_retryable(monkeypatch):
    """二级评论停滞时不能提交父级下一页游标或标记整篇完成。"""
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(config, "ENABLE_GET_SUB_COMMENTS", True)

    async def ignore_store(_comments):
        return None

    monkeypatch.setattr(
        comment_processor_module.xhs_store,
        "batch_update_xhs_note_comments",
        ignore_store,
    )

    client = StalledSubCommentClient()
    checkpoint_manager = StubCheckpointManager()
    processor = CommentProcessor(client, checkpoint_manager, asyncio.Semaphore(1))

    asyncio.run(
        processor.get_note_all_comments(
            note_id="note-1",
            xsec_token="token",
            checkpoint_id="cp-1",
        )
    )

    assert client.sub_call_count == 1
    assert checkpoint_manager.updates[-1]["is_success_crawled_comments"] is False
    assert checkpoint_manager.updates[-1]["comment_cursor"] == ""
