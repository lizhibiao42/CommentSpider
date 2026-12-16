# -*- coding: utf-8 -*-
"""B站评论附图（content.pictures）的提取与存量库补列测试。

接口样本取自 /x/v2/reply 的真实响应结构，已去除与断言无关的字段。
"""

import asyncio

import pytest

import config
import db as db_module
from async_db import AsyncSQLiteDB
from media_platform.bilibili.extractor import BilibiliExtractor
from var import media_crawler_db_var


def _reply(pictures=None, message="见图"):
    content = {"message": message, "max_line": 6}
    if pictures is not None:
        content["pictures"] = pictures
    return {
        "rpid": 320339571152,
        "parent": 0,
        "ctime": 1760000000,
        "rcount": 0,
        "like": 3,
        "member": {"mid": "12345", "uname": "测试用户"},
        "content": content,
    }


def test_comment_pictures_extracted_and_upgraded_to_https():
    reply = _reply(
        pictures=[
            {
                "img_src": "http://i0.hdslb.com/bfs/new_dyn/aaa.jpg",
                "img_width": 2276,
                "img_height": 1280,
                "img_size": 423,
                "top_right_icon": "https://i0.hdslb.com/bfs/activity-plat/icon.png",
            },
            {"img_src": "https://i0.hdslb.com/bfs/new_dyn/bbb.png"},
        ]
    )

    comments = BilibiliExtractor().extract_comments_from_dict("100", [reply])

    assert len(comments) == 1
    assert comments[0].pictures == (
        "https://i0.hdslb.com/bfs/new_dyn/aaa.jpg,"
        "https://i0.hdslb.com/bfs/new_dyn/bbb.png"
    )
    # 图标等非评论附图 URL 不应混入
    assert "icon.png" not in comments[0].pictures


@pytest.mark.parametrize(
    "pictures",
    [None, [], [{}], [{"img_src": ""}], [None], [{"img_src": None}]],
)
def test_comment_without_valid_pictures_gets_empty_string(pictures):
    comments = BilibiliExtractor().extract_comments_from_dict("100", [_reply(pictures=pictures)])

    assert comments[0].pictures == ""


def test_comment_with_null_content_does_not_break():
    reply = _reply()
    reply["content"] = None

    comments = BilibiliExtractor().extract_comments_from_dict("100", [reply])

    assert comments[0].pictures == ""


def test_ensure_pictures_column_added_to_legacy_sqlite_table(tmp_path, monkeypatch):
    """老库的 bilibili_video_comment 没有 pictures 列，启动补列后才能写入新字段。"""

    async def scenario():
        monkeypatch.setattr(config, "DB_TYPE", "sqlite")
        legacy = AsyncSQLiteDB(str(tmp_path / "legacy.db"))
        await legacy.connect()
        media_crawler_db_var.set(legacy)
        try:
            await legacy.execute(
                "CREATE TABLE bilibili_video_comment (comment_id TEXT PRIMARY KEY, content TEXT)"
            )
            await legacy.execute(
                "INSERT INTO bilibili_video_comment (comment_id, content) VALUES ('old', 'x')"
            )

            await db_module.ensure_bilibili_comment_pictures_compatibility()
            # 幂等：重复执行不应报错
            await db_module.ensure_bilibili_comment_pictures_compatibility()

            await legacy.item_to_table(
                "bilibili_video_comment",
                {"comment_id": "new", "content": "y", "pictures": "https://i0.hdslb.com/a.jpg"},
            )
            rows = {r["comment_id"]: r for r in await legacy.query("SELECT * FROM bilibili_video_comment")}
            assert rows["old"]["pictures"] is None
            assert rows["new"]["pictures"] == "https://i0.hdslb.com/a.jpg"
        finally:
            await legacy.close()

    asyncio.run(scenario())


def test_ensure_pictures_column_skips_missing_table(tmp_path, monkeypatch):
    async def scenario():
        monkeypatch.setattr(config, "DB_TYPE", "sqlite")
        empty = AsyncSQLiteDB(str(tmp_path / "empty.db"))
        await empty.connect()
        media_crawler_db_var.set(empty)
        try:
            await db_module.ensure_bilibili_comment_pictures_compatibility()
            assert await empty.query("SELECT name FROM sqlite_master WHERE type='table'") == []
        finally:
            await empty.close()

    asyncio.run(scenario())
