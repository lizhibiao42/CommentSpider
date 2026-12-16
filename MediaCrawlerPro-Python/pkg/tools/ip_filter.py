# -*- coding: utf-8 -*-
"""评论 IP 属地过滤工具。

配置项位于 config/base_config.py：

    IP_FILTER = ""                       # 空字符串 = 不过滤
    IP_FILTER = "北京,上海,广东"          # 只保留这些 IP 属地的评论

同时兼容中文逗号（，）、前后空格、列表/元组写法。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import config


def _normalize(value: Any) -> str:
    return str(value or "").strip().casefold()


def _raw_ip_filter() -> str:
    value = getattr(config, "IP_FILTER", "")
    if isinstance(value, (list, tuple, set, frozenset)):
        return ",".join(str(item) for item in value)
    return str(value or "")


@lru_cache(maxsize=16)
def _parse_ip_filter(raw: str) -> frozenset[str]:
    values = []
    for item in raw.replace("，", ",").split(","):
        normalized = _normalize(item)
        if normalized:
            values.append(normalized)
    return frozenset(values)


def parse_ip_filter() -> frozenset[str]:
    """返回当前配置解析后的 IP 属地集合；空集合表示不过滤。"""
    return _parse_ip_filter(_raw_ip_filter())


def is_comment_ip_allowed(ip_location: Any) -> bool:
    """判断一条评论的 IP 属地是否允许入库。

    * IP_FILTER 为空：全部允许；
    * IP_FILTER 非空：仅允许完全匹配（忽略大小写和首尾空格）的属地。
    """
    allowed = parse_ip_filter()
    if not allowed:
        return True
    return _normalize(ip_location) in allowed
