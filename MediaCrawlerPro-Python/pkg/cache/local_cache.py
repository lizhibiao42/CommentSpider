# -*- coding: utf-8 -*-
import asyncio
import time
from typing import Any, Dict, List, Optional, Tuple

from pkg.cache.abs_cache import AbstractCache


class ExpiringLocalCache(AbstractCache):

    def __init__(self, cron_interval: int = 10):
        """
        初始化本地缓存
        :param cron_interval: 定时清楚cache的时间间隔
        :return:
        """
        self._cron_interval = cron_interval
        self._cache_container: Dict[str, Tuple[Any, float]] = {}
        self._cron_task: Optional[asyncio.Task] = None
        # 不在构造期绑定事件循环：构造时可能还没有运行中的循环（会直接抛
        # RuntimeError），或者拿到的循环与后来 asyncio.run() 创建的不是同一个，
        # 那样 create_task 出来的清理协程根本不会被执行。改为惰性调度。
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._schedule_clear()

    def __del__(self):
        """
        析构函数，清理定时任务
        :return:
        """
        self.stop()
        # if self._cron_task is not None:
        #     self._cron_task.cancel()

    def stop(self):
        """
        停止定时清理任务
        """
        if self._cron_task is None:
            return
        self._cron_task.cancel()
        # 没有绑定过循环，或循环已在运行/已关闭时，取消信号已经发出即可，
        # 不能再 run_until_complete（会抛 RuntimeError 打断调用方）
        if self._loop is None or self._loop.is_closed() or self._loop.is_running():
            self._cron_task = None
            return
        try:
            self._loop.run_until_complete(self._cron_task)
        except (asyncio.CancelledError, RuntimeError):
            pass
        finally:
            self._cron_task = None
            self._cron_task = None

    def get(self, key: str) -> Optional[Any]:
        """
        从缓存中获取键的值
        :param key:
        :return:
        """
        value, expire_time = self._cache_container.get(key, (None, 0))
        if value is None:
            return None

        # 如果键已过期，则删除键并返回None
        if expire_time < time.time():
            del self._cache_container[key]
            return None

        return value

    def ttl(self, key: str) -> int:
        """
        获取键的过期时间, 返回-2表示键已经不存在了
        :param key:
        :return:
        """
        value, expire_time = self._cache_container.get(key, (None, 0))
        if value is None:
            return -2

        # 如果键已过期，则删除键并返回None
        if expire_time < time.time():
            del self._cache_container[key]
            return -2

        return int(expire_time - time.time())


    def set(self, key: str, value: Any, expire_time: int) -> None:
        """
        将键的值设置到缓存中
        :param key:
        :param value:
        :param expire_time:
        :return:
        """
        self._cache_container[key] = (value, time.time() + expire_time)
        # 构造时可能没有运行中的循环，旧清理任务也可能已随上一个
        # 事件循环结束。_schedule_clear() 会保留仍在运行的任务，并在
        # 当前循环中重启已结束的任务。
        self._schedule_clear()

    def delete(self, key: str) -> None:
        """
        删除键
        :param key:
        :return:
        """
        if key in self._cache_container:
            del self._cache_container[key]

    def keys(self, pattern: str) -> List[str]:
        """
        获取所有符合pattern的key
        :param pattern: 匹配模式
        :return:
        """
        if pattern == '*':
            return list(self._cache_container.keys())

        # 本地缓存通配符暂时将*替换为空
        if '*' in pattern:
            pattern = pattern.replace('*', '')

        return [key for key in self._cache_container.keys() if pattern in key]

    def _schedule_clear(self):
        """开启定时清理任务。

        只在已有运行中的事件循环时才挂后台任务；没有就跳过——get() 本身带惰性
        过期判断，功能不受影响，下一次在协程上下文里的操作会补上调度。
        """
        if self._cron_task is not None and not self._cron_task.done():
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._cron_task = None
            return

        self._loop = loop
        self._cron_task = loop.create_task(self._start_clear_cron())

    def _clear(self):
        """
        根据过期时间清理缓存
        :return:
        """
        # 先收集再删除：边遍历边 del 会抛 RuntimeError，
        # 而它跑在 while True 的清理协程里，一旦抛出清理任务就静默死亡且无日志
        now = time.time()
        expired_keys = [
            key
            for key, (_, expire_time) in self._cache_container.items()
            if expire_time < now
        ]
        for key in expired_keys:
            self._cache_container.pop(key, None)

    async def _start_clear_cron(self):
        """
        开启定时清理任务
        :return:
        """
        while True:
            self._clear()
            await asyncio.sleep(self._cron_interval)


if __name__ == '__main__':
    cache = ExpiringLocalCache(cron_interval=2)
    cache.set('name', '程序员阿江-Relakkes', 3)
    print(cache.get('key'))
    print(cache.keys("*"))
    time.sleep(4)
    print(cache.get('key'))
    del cache
    time.sleep(1)
    print("done")
