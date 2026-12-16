# -*- coding: utf-8 -*-
"""ExpiringLocalCache 的两个回归测试。

1. _clear() 边遍历边删字典会抛 RuntimeError，把清理协程静默打死
2. 构造函数里 asyncio.get_event_loop() 在无运行循环时直接抛异常
"""

import asyncio
import time

import pytest

from pkg.cache.local_cache import ExpiringLocalCache


def test_clear_removes_expired_without_raising():
    """_clear 必须能删掉多个过期项而不抛 RuntimeError。

    原实现在 items() 迭代过程中 del，只要有过期项就会抛
    'dictionary changed size during iteration'。它跑在 while True 的
    清理协程里，抛出后任务静默死亡且无任何日志，缓存从此只增不减。
    """
    cache = ExpiringLocalCache(cron_interval=3600)
    for i in range(5):
        cache._cache_container[f"expired-{i}"] = ("v", time.time() - 10)
    cache._cache_container["alive"] = ("v", time.time() + 3600)

    cache._clear()  # 原实现在这里抛 RuntimeError

    assert "alive" in cache._cache_container
    assert not any(k.startswith("expired-") for k in cache._cache_container)


def test_constructible_outside_event_loop():
    """在没有运行中事件循环的同步上下文里构造不应抛异常。

    原实现在 __init__ 里调 asyncio.get_event_loop()，Python 3.10+
    在无当前循环时会抛 RuntimeError('There is no current event loop')。
    """
    cache = ExpiringLocalCache(cron_interval=10)
    cache.set("k", "v", 60)
    assert cache.get("k") == "v"


def test_cron_task_bound_to_running_loop():
    """在协程上下文里构造时，清理任务应挂到当前正在运行的循环上。

    原实现拿到的可能是另一个（未运行的）循环，create_task 出来的
    协程根本不会被执行，定时清理形同虚设。
    """

    async def main():
        cache = ExpiringLocalCache(cron_interval=1)
        assert cache._cron_task is not None
        assert cache._loop is asyncio.get_running_loop()
        cache._cache_container["expired"] = ("v", time.time() - 10)
        # 等一个清理周期，确认协程确实在跑
        await asyncio.sleep(1.5)
        assert "expired" not in cache._cache_container

    asyncio.run(main())


def test_stop_is_safe_without_loop():
    """未绑定循环时 stop() 不应抛异常（__del__ 会调用它）。"""
    cache = ExpiringLocalCache(cron_interval=10)
    cache.stop()
    cache.stop()  # 幂等


def test_set_reschedules_finished_cron_task_on_new_loop():
    """缓存跨事件循环使用时，set 应在新循环重启已结束的清理任务。"""

    async def create_cache():
        cache = ExpiringLocalCache(cron_interval=0.01)
        await asyncio.sleep(0)
        return cache, cache._cron_task

    cache, old_task = asyncio.run(create_cache())
    assert old_task is not None
    assert old_task.done()

    async def reuse_cache():
        cache.set("expired", "v", 0)
        assert cache._cron_task is not old_task
        assert cache._loop is asyncio.get_running_loop()

        await asyncio.sleep(0.05)
        assert "expired" not in cache._cache_container
        cache.stop()

    asyncio.run(reuse_cache())
