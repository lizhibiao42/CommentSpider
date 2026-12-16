# -*- coding: utf-8 -*-
"""关键词来源、搜索过滤配置与状态管理。

KEYWORD_SOURCE:
    CONFIG_FILE -> config.KEYWORDS
    DATABASE    -> keywords 表（platform=当前平台, enable=1）

SEARCH_FILTER:
    DEFAULT  -> 程序内置默认过滤
    DATABASE -> keywords 表中每个关键词对应行的过滤字段
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

import config
from pkg.tools import utils
from var import media_crawler_db_var

KEYWORD_STATUS_PENDING = 0
KEYWORD_STATUS_SUCCESS = 1
KEYWORD_STATUS_ERROR = -1
KEYWORD_STATUS_NO_DATA = -2

VALID_KEYWORD_SOURCES = ("CONFIG_FILE", "DATABASE")
VALID_SEARCH_FILTERS = ("DEFAULT", "DATABASE")

DY_SORT_TYPES = (0, 1, 2)
DY_PUBLISH_TIMES = (0, 1, 7, 180)
XHS_SORT_TYPES = (
    "general",
    "time_descending",
    "popularity_descending",
    "comment_descending",
    "collect_descending",
)
XHS_NOTE_TIME_FILTERS = ("不限", "一天内", "一周内", "半年内")

DEFAULT_DY_SORT_TYPE = 0
DEFAULT_XHS_SORT_TYPE = "general"
DEFAULT_XHS_NOTE_TIME = "一周内"


@dataclass(frozen=True)
class KeywordConfig:
    """一个关键词对应的搜索过滤配置。"""

    keyword: str
    sort_type_dy: int = DEFAULT_DY_SORT_TYPE
    publish_time_dy: int = 0
    sort_type_xhs: str = DEFAULT_XHS_SORT_TYPE
    filter_note_time_xhs: str = DEFAULT_XHS_NOTE_TIME


# platform + keyword -> KeywordConfig，进程启动加载一次，供搜索处理器查询。
_KEYWORD_CONFIGS: Dict[str, KeywordConfig] = {}


def _config_key(platform: str, keyword: str) -> str:
    return f"{platform}\x00{keyword}"


def get_keyword_source() -> str:
    """返回规范化后的 KEYWORD_SOURCE，并校验取值。"""
    source = str(getattr(config, "KEYWORD_SOURCE", "CONFIG_FILE")).strip().upper()
    if source not in VALID_KEYWORD_SOURCES:
        raise ValueError(
            f"不支持的 KEYWORD_SOURCE={source!r}，应为 CONFIG_FILE 或 DATABASE"
        )
    return source


def keyword_source_is_database() -> bool:
    return get_keyword_source() == "DATABASE"


def get_search_filter_source() -> str:
    """返回规范化后的 SEARCH_FILTER，并校验取值。"""
    source = str(getattr(config, "SEARCH_FILTER", "DEFAULT")).strip().upper()
    if source not in VALID_SEARCH_FILTERS:
        raise ValueError(
            f"不支持的 SEARCH_FILTER={source!r}，应为 DEFAULT 或 DATABASE"
        )
    return source


def search_filter_is_database() -> bool:
    return get_search_filter_source() == "DATABASE"


def _normalize_dy_sort_type(value) -> int:
    try:
        normalized = int(value)
    except (TypeError, ValueError):
        normalized = DEFAULT_DY_SORT_TYPE
    return normalized if normalized in DY_SORT_TYPES else DEFAULT_DY_SORT_TYPE


def _normalize_dy_publish_time(value) -> int:
    try:
        normalized = int(value)
    except (TypeError, ValueError):
        normalized = 0
    if normalized not in DY_PUBLISH_TIMES:
        try:
            fallback = int(getattr(config, "PUBLISH_TIME_TYPE", 0))
        except (TypeError, ValueError):
            fallback = 0
        normalized = fallback if fallback in DY_PUBLISH_TIMES else 0
    return normalized


def _normalize_xhs_sort_type(value) -> str:
    normalized = str(value or "").strip()
    return normalized if normalized in XHS_SORT_TYPES else DEFAULT_XHS_SORT_TYPE


def _normalize_xhs_note_time(value) -> str:
    normalized = str(value or "").strip()
    return normalized if normalized in XHS_NOTE_TIME_FILTERS else DEFAULT_XHS_NOTE_TIME


def build_default_keyword_config(keyword: str) -> KeywordConfig:
    """程序内置默认过滤配置，保持改动前的搜索行为。"""
    return KeywordConfig(
        keyword=keyword,
        sort_type_dy=DEFAULT_DY_SORT_TYPE,
        publish_time_dy=_normalize_dy_publish_time(
            getattr(config, "PUBLISH_TIME_TYPE", 0)
        ),
        sort_type_xhs=DEFAULT_XHS_SORT_TYPE,
        filter_note_time_xhs=DEFAULT_XHS_NOTE_TIME,
    )


def split_config_keywords() -> List[str]:
    raw = str(getattr(config, "KEYWORDS", ""))
    return [item.strip() for item in raw.split(",") if item.strip()]


async def get_enabled_keyword_configs(platform: str) -> List[KeywordConfig]:
    """从 keywords 表读取指定平台启用关键词及其过滤配置。"""
    db = media_crawler_db_var.get(None)
    if db is None:
        raise RuntimeError("KEYWORD_SOURCE=DATABASE 需要先初始化数据库")

    rows = await db.query(
        "SELECT `keyword`, `sort_type_dy`, `publish_time_dy`, "
        "`sort_type_xhs`, `filter_note_time_xhs` "
        "FROM `keywords` WHERE `platform`=%s AND `enable`=1 ORDER BY `id`",
        platform,
    )

    result: List[KeywordConfig] = []
    seen = set()
    for row in rows:
        keyword = str(row.get("keyword", "")).strip()
        if not keyword or keyword in seen:
            continue
        seen.add(keyword)
        result.append(
            KeywordConfig(
                keyword=keyword,
                sort_type_dy=_normalize_dy_sort_type(row.get("sort_type_dy")),
                publish_time_dy=_normalize_dy_publish_time(row.get("publish_time_dy")),
                sort_type_xhs=_normalize_xhs_sort_type(row.get("sort_type_xhs")),
                filter_note_time_xhs=_normalize_xhs_note_time(
                    row.get("filter_note_time_xhs")
                ),
            )
        )
    return result


async def get_enabled_keywords(platform: str) -> List[str]:
    return [cfg.keyword for cfg in await get_enabled_keyword_configs(platform)]


def _clear_platform_configs(platform: str) -> None:
    prefix = f"{platform}\x00"
    for key in [k for k in _KEYWORD_CONFIGS if k.startswith(prefix)]:
        del _KEYWORD_CONFIGS[key]


async def load_keywords_into_config() -> List[str]:
    """按 KEYWORD_SOURCE 加载关键词及过滤配置，并写回 config.KEYWORDS。"""
    source = get_keyword_source()
    _clear_platform_configs(config.PLATFORM)

    if source == "CONFIG_FILE":
        configs = [build_default_keyword_config(k) for k in split_config_keywords()]
    else:
        configs = await get_enabled_keyword_configs(config.PLATFORM)

    for cfg in configs:
        _KEYWORD_CONFIGS[_config_key(config.PLATFORM, cfg.keyword)] = cfg

    config.KEYWORDS = ",".join(cfg.keyword for cfg in configs)
    return [cfg.keyword for cfg in configs]


def get_keyword_config(platform: str, keyword: str) -> Optional[KeywordConfig]:
    """返回启动时从数据库加载的关键词配置；没有则返回 None。"""
    return _KEYWORD_CONFIGS.get(_config_key(platform, keyword))


def get_search_filters(platform: str, keyword: str) -> KeywordConfig:
    """获取某个关键词本次搜索应使用的过滤配置。

    SEARCH_FILTER=DATABASE 且该关键词有数据库配置时使用数据库值；
    否则回退到程序内置默认配置。
    """
    if search_filter_is_database():
        config_value = _KEYWORD_CONFIGS.get(_config_key(platform, keyword))
        if config_value is not None:
            return config_value
    return build_default_keyword_config(keyword)


def resolve_keyword_status(has_data: bool, has_error: bool) -> int:
    """把“是否有数据/是否出错”映射为 keywords.status。"""
    if has_error:
        return KEYWORD_STATUS_ERROR if has_data else KEYWORD_STATUS_NO_DATA
    return KEYWORD_STATUS_SUCCESS if has_data else KEYWORD_STATUS_NO_DATA


async def update_keyword_status(platform: str, keyword: str, status: int) -> None:
    """回写关键词状态；非 DATABASE 关键词模式或数据库未初始化时不做任何事。"""
    if not keyword_source_is_database():
        return

    db = media_crawler_db_var.get(None)
    if db is None:
        utils.logger.warning(
            "[keywords] KEYWORD_SOURCE=DATABASE 但数据库未初始化，跳过关键词状态更新"
        )
        return

    try:
        await db.execute(
            "UPDATE `keywords` SET `status`=%s "
            "WHERE `platform`=%s AND `keyword`=%s",
            status,
            platform,
            keyword,
        )
    except Exception as exc:
        # 状态更新失败不应该影响爬取主流程。
        utils.logger.warning(
            f"[keywords] 更新关键词状态失败 "
            f"platform={platform}, keyword={keyword}, status={status}: {exc}"
        )
