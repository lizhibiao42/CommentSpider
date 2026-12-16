"""Managed acquisition commits source rows and observations together."""
import asyncio
import json
from unittest.mock import AsyncMock

import pytest

import acquisition_protocol as protocol
from async_db import AsyncSQLiteDB
from model.m_checkpoint import Checkpoint
from repo.checkpoint.checkpoint_store import CheckpointJsonFileRepo, CheckpointRepoManager


def test_atomic_observations_survive_replay_and_preserve_old_acquisitions(tmp_path, monkeypatch):
    monkeypatch.setenv("VOX_ACQUISITION_ID", "study_one_bili_comments")
    async def scenario():
        db = AsyncSQLiteDB(str(tmp_path / "source.sqlite"))
        await db.connect()
        try:
            await db.execute("CREATE TABLE bilibili_video_comment (comment_id TEXT PRIMARY KEY, video_id TEXT, content TEXT)")
            await protocol.initialize(db)
            original = protocol.record_sqlite
            monkeypatch.setattr(protocol, "record_sqlite", AsyncMock(side_effect=RuntimeError("disk failed")))
            with pytest.raises(RuntimeError, match="disk failed"):
                await db.item_to_table("bilibili_video_comment", {"comment_id": "c1", "video_id": "v1", "content": "first"})
            assert await db.query("SELECT * FROM bilibili_video_comment") == []
            monkeypatch.setattr(protocol, "record_sqlite", original)
            await db.item_to_table("bilibili_video_comment", {"comment_id": "c1", "video_id": "v1", "content": "first"})
            await db.update_table("bilibili_video_comment", {"content": "first"}, "comment_id", "c1")
            rows = await db.query("SELECT * FROM vox_crawl_observation")
            assert len(rows) == 1 and json.loads(rows[0]["payload"])["content"] == "first"
            monkeypatch.setenv("VOX_ACQUISITION_ID", "study_two_bili_comments")
            await db.update_table("bilibili_video_comment", {"content": "changed"}, "comment_id", "c1")
            rows = await db.query("SELECT * FROM vox_crawl_observation ORDER BY operation_id")
            assert len(rows) == 2
            assert [json.loads(r["payload"])["content"] for r in rows] == ["first", "changed"]
        finally:
            await db.close()
    asyncio.run(scenario())


def test_managed_checkpoint_never_loads_another_study(tmp_path, monkeypatch):
    async def scenario():
        repo = CheckpointJsonFileRepo(str(tmp_path))
        await repo.save_checkpoint(Checkpoint(id="bili_detail_legacy", platform="bili", mode="detail"))
        manager = CheckpointRepoManager(repo)
        monkeypatch.setenv("VOX_ACQUISITION_ID", "owned_operation")
        assert await manager.load_checkpoint(platform="bili", mode="detail") is None
        saved = await manager.save_checkpoint(Checkpoint(platform="bili", mode="detail"))
        assert saved.id == "owned_operation"
        with pytest.raises(ValueError, match="another acquisition"):
            await manager.load_checkpoint(checkpoint_id="bili_detail_legacy")
    asyncio.run(scenario())


@pytest.mark.parametrize("fail_at", ["page", "reply"])
def test_bili_cursor_does_not_advance_before_page_and_replies_commit(tmp_path, monkeypatch, fail_at):
    from media_platform.bilibili.processors.comment_processor import CommentProcessor
    import config
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    async def scenario():
        manager = CheckpointRepoManager(CheckpointJsonFileRepo(str(tmp_path)))
        checkpoint = await manager.save_checkpoint(Checkpoint(platform="bili", mode="detail"))
        await manager.add_note_to_checkpoint(checkpoint.id, "BV1", is_success_crawled=True)
        processor = object.__new__(CommentProcessor)
        processor.checkpoint_manager = manager
        processor.bili_client = type("Client", (), {"get_video_comments": AsyncMock(return_value=(["comment"], {"cursor": {"next": 2, "is_end": True}}))})()
        processor.get_comments_all_sub_comments = AsyncMock(side_effect=RuntimeError("reply failed") if fail_at == "reply" else None, return_value=[])
        callback = AsyncMock(side_effect=RuntimeError("page failed") if fail_at == "page" else None)
        with pytest.raises(RuntimeError):
            await processor.get_video_all_comments("1", "BV1", callback, checkpoint.id)
        note = await manager.get_note_info_from_checkpont(checkpoint.id, "BV1")
        assert not note.current_note_comment_cursor
        assert not note.is_success_crawled_comments
        assert note.saved_comment_count == 0
    asyncio.run(scenario())


def test_bili_resume_keeps_committed_comment_budget(tmp_path, monkeypatch):
    from media_platform.bilibili.processors import comment_processor as module
    import config
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(module, "PER_NOTE_MAX_COMMENTS_COUNT", 2)
    async def scenario():
        manager = CheckpointRepoManager(CheckpointJsonFileRepo(str(tmp_path)))
        cp = await manager.save_checkpoint(Checkpoint(platform="bili", mode="detail"))
        await manager.add_note_to_checkpoint(cp.id, "BV1", is_success_crawled=True)
        await manager.update_note_comment_cursor(cp.id, "BV1", "1", saved_comment_count=1)
        processor = object.__new__(module.CommentProcessor)
        processor.checkpoint_manager = manager
        get = AsyncMock(return_value=(["second"], {"cursor": {"next": 2, "is_end": False}}))
        processor.bili_client = type("Client", (), {"get_video_comments": get})()
        processor.get_comments_all_sub_comments = AsyncMock(return_value=[])
        await processor.get_video_all_comments("1", "BV1", AsyncMock(), cp.id)
        assert get.await_count == 1
        note = await manager.get_note_info_from_checkpont(cp.id, "BV1")
        assert note.saved_comment_count == 2 and note.is_success_crawled_comments
    asyncio.run(scenario())


def test_parent_probe_preserves_live_process_and_detects_exit():
    import subprocess
    import sys
    # Keep the probe in a child so an unsafe Windows signal cannot kill pytest.
    result = subprocess.run([sys.executable, "-c", """
import os
import subprocess
import sys
import acquisition_protocol as protocol
assert protocol._parent_is_alive(os.getpid())
child = subprocess.Popen([sys.executable, '-c', 'pass'])
child.wait(timeout=10)
assert not protocol._parent_is_alive(child.pid)
"""], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr


def test_windows_cleanup_targets_only_crawler_tree(monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setattr(protocol.sys, "platform", "win32")
    monkeypatch.setattr(protocol.os, "getpid", lambda: 12345)
    run = Mock(side_effect=OSError("taskkill unavailable"))
    monkeypatch.setattr(protocol.subprocess, "run", run)
    exit_process = Mock(side_effect=SystemExit(1))
    monkeypatch.setattr(protocol.os, "_exit", exit_process)
    with pytest.raises(SystemExit):
        protocol._stop_crawler()
    assert run.call_args.args[0] == ["taskkill", "/PID", "12345", "/T", "/F"]
    exit_process.assert_called_once_with(1)


def test_watchdog_waits_until_parent_exits(monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setattr(protocol, "_parent_is_alive", Mock(side_effect=[True, True, False]))
    sleep = Mock()
    stop = Mock()
    monkeypatch.setattr(protocol.time, "sleep", sleep)
    monkeypatch.setattr(protocol, "_stop_crawler", stop)
    protocol._watch_parent(123)
    assert sleep.call_count == 2
    stop.assert_called_once_with()
