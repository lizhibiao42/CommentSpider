# -*- coding: utf-8 -*-
"""检查点落盘的持久性测试。

原实现直接以 "w" 打开目标文件（立即截断）后写入，写到一半被 Ctrl+C 打断，
留下的半截 JSON 恰好是 mtime 最新的那个，加载时解析失败，续爬能力彻底丢失。
"""

import asyncio
import os
import time
from pathlib import Path
from typing import Coroutine, TypeVar

import pytest

from model.m_checkpoint import Checkpoint
from repo.checkpoint.checkpoint_store import CheckpointJsonFileRepo

T = TypeVar("T")


def _run(coroutine: Coroutine[object, object, T]) -> T:
    """运行协程，同时保留测试进程原有的 current event loop。"""
    try:
        previous_loop = asyncio.get_event_loop()
    except RuntimeError:
        previous_loop = None

    try:
        return asyncio.run(coroutine)
    finally:
        asyncio.set_event_loop(previous_loop)


def _store(cache_dir: Path) -> CheckpointJsonFileRepo:
    return CheckpointJsonFileRepo(cache_dir=str(cache_dir))


def test_save_and_load_roundtrip(tmp_path: Path):
    store = _store(tmp_path)
    checkpoint = Checkpoint(platform="dy", mode="search", current_search_page=7)
    saved = _run(store.save_checkpoint(checkpoint))

    loaded = _run(store.load_checkpoint(platform="dy", mode="search"))
    assert loaded is not None
    assert loaded.id == saved.id
    assert loaded.current_search_page == 7


def test_save_leaves_no_temp_file_behind(tmp_path: Path):
    store = _store(tmp_path)
    _run(store.save_checkpoint(Checkpoint(platform="dy", mode="search")))
    leftovers = list(store.cache_dir.glob("*.tmp"))
    assert leftovers == [], f"临时文件未清理: {leftovers}"


def test_save_cleans_temp_file_when_replace_fails(tmp_path: Path, monkeypatch):
    store = _store(tmp_path)

    def fail_replace(*_args):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", fail_replace)

    with pytest.raises(OSError, match="simulated replace failure"):
        _run(store.save_checkpoint(Checkpoint(platform="dy", mode="search")))

    assert list(store.cache_dir.glob("*.tmp")) == []


def test_concurrent_saves_use_independent_temp_files(tmp_path: Path):
    """并发保存同一 ID 时不应争用临时文件或产生损坏的 JSON。"""
    store = _store(tmp_path)
    checkpoint = Checkpoint(
        id="dy_search_concurrent",
        platform="dy",
        mode="search",
        current_search_keyword="x" * 200_000,
    )

    async def save_concurrently():
        return await asyncio.gather(
            *(store.save_checkpoint(checkpoint) for _ in range(20))
        )

    saved = _run(save_concurrently())
    loaded = _run(store.load_checkpoint(checkpoint_id=checkpoint.id))

    assert len(saved) == 20
    assert loaded is not None
    assert loaded.current_search_keyword == checkpoint.current_search_keyword
    assert list(store.cache_dir.glob("*.tmp")) == []


def test_corrupted_newest_checkpoint_falls_back_to_previous(tmp_path: Path):
    """最新的检查点损坏时，应回退到上一个完好的，而不是整体失败。"""
    store = _store(tmp_path)
    good = _run(
        store.save_checkpoint(
            Checkpoint(platform="dy", mode="search", current_search_page=3)
        )
    )

    # 模拟写入过程中被打断留下的半截 JSON，且 mtime 更新
    time.sleep(0.01)
    broken = store.cache_dir / "dy_search_broken.json"
    broken.write_text('{"platform": "dy", "mode": "sea', encoding="utf-8")
    os.utime(broken, (time.time() + 10, time.time() + 10))

    loaded = _run(store.load_checkpoint(platform="dy", mode="search"))
    assert loaded is not None, "损坏文件不应让续爬彻底失败"
    assert loaded.id == good.id
    assert loaded.current_search_page == 3


def test_all_corrupted_returns_none_instead_of_raising(tmp_path: Path):
    store = _store(tmp_path)
    broken = store.cache_dir / "dy_search_broken.json"
    broken.write_text("not json at all", encoding="utf-8")

    loaded = _run(store.load_checkpoint(platform="dy", mode="search"))
    assert loaded is None


def test_load_by_id_tolerates_corruption(tmp_path: Path):
    store = _store(tmp_path)
    broken = store.cache_dir / "dy_search_x.json"
    broken.write_text("{oops", encoding="utf-8")

    loaded = _run(store.load_checkpoint(checkpoint_id="dy_search_x"))
    assert loaded is None
