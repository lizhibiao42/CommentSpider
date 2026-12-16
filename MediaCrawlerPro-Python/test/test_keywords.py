# -*- coding: utf-8 -*-
import asyncio

import pytest

import config
import db
from async_db import AsyncSQLiteDB
from repo.keywords import (
    KEYWORD_STATUS_ERROR,
    KEYWORD_STATUS_NO_DATA,
    KEYWORD_STATUS_SUCCESS,
    get_enabled_keywords,
    get_keyword_config,
    get_keyword_source,
    get_search_filter_source,
    get_search_filters,
    load_keywords_into_config,
    resolve_keyword_status,
    update_keyword_status,
)
from var import media_crawler_db_var


def test_resolve_keyword_status():
    assert resolve_keyword_status(True, False) == KEYWORD_STATUS_SUCCESS
    assert resolve_keyword_status(False, False) == KEYWORD_STATUS_NO_DATA
    assert resolve_keyword_status(True, True) == KEYWORD_STATUS_ERROR
    assert resolve_keyword_status(False, True) == KEYWORD_STATUS_NO_DATA


def test_invalid_keyword_source(monkeypatch):
    monkeypatch.setattr(config, "KEYWORD_SOURCE", "invalid")
    with pytest.raises(ValueError):
        get_keyword_source()


def test_invalid_search_filter_source(monkeypatch):
    monkeypatch.setattr(config, "SEARCH_FILTER", "invalid")
    with pytest.raises(ValueError):
        get_search_filter_source()


def test_xhs_client_uses_filter_params():
    from media_platform.xhs.client import XiaoHongShuClient
    from media_platform.xhs.field import SearchSortType

    client = object.__new__(XiaoHongShuClient)
    captured = {}

    async def fake_post(uri, data):
        captured["uri"] = uri
        captured["data"] = data
        return {}

    client.post = fake_post
    asyncio.run(
        client.get_note_by_keyword(
            "测试关键词",
            page=1,
            sort=SearchSortType.GENERAL,
            filter_sort_type="time_descending",
            filter_note_time="一天内",
        )
    )

    filters = {
        item["type"]: item["tags"]
        for item in captured["data"]["filters"]
    }
    assert filters["sort_type"] == ["time_descending"]
    assert filters["filter_note_time"] == ["一天内"]


def test_database_keyword_source(monkeypatch, tmp_path):
    async def scenario():
        monkeypatch.setattr(config, "DB_TYPE", "sqlite")
        monkeypatch.setattr(config, "KEYWORD_SOURCE", "DATABASE")
        monkeypatch.setattr(config, "SEARCH_FILTER", "DATABASE")
        monkeypatch.setattr(config, "PLATFORM", "dy")
        monkeypatch.setattr(config, "KEYWORDS", "config-only")
        monkeypatch.setattr(config, "PUBLISH_TIME_TYPE", 0)

        sqlite_db = AsyncSQLiteDB(str(tmp_path / "keywords.db"))
        await sqlite_db.connect()
        token = media_crawler_db_var.set(sqlite_db)
        try:
            await db.ensure_keywords_schema_compatibility()
            await sqlite_db.execute(
                """
                INSERT INTO `keywords` (`platform`, `keyword`, `enable`, `status`) VALUES
                    ('dy', '北京家教', 1, 0),
                    ('dy', '上海家教', 1, 0),
                    ('dy', '广东家教', 0, 0),
                    ('dy', '北京家教', 1, 0),
                    ('xhs', '北京家教', 1, 0),
                    ('xhs', '找家教', 1, 0)
                """
            )

            assert await get_enabled_keywords("dy") == ["北京家教", "上海家教"]
            assert await get_enabled_keywords("xhs") == ["北京家教", "找家教"]

            columns = {
                row["name"]
                for row in await sqlite_db.query("PRAGMA table_info(`keywords`)")
            }
            assert {
                "sort_type_dy",
                "publish_time_dy",
                "sort_type_xhs",
                "filter_note_time_xhs",
            } <= columns

            loaded = await load_keywords_into_config()
            assert loaded == ["北京家教", "上海家教"]
            assert config.KEYWORDS == "北京家教,上海家教"
            assert get_keyword_config("dy", "北京家教") is not None

            await sqlite_db.execute(
                "UPDATE `keywords` SET "
                "`sort_type_dy`=1, `publish_time_dy`=7, "
                "`sort_type_xhs`='time_descending', `filter_note_time_xhs`='一天内' "
                "WHERE `platform`='dy' AND `keyword`='北京家教'"
            )
            await load_keywords_into_config()

            beijing = get_search_filters("dy", "北京家教")
            assert (
                beijing.sort_type_dy,
                beijing.publish_time_dy,
                beijing.sort_type_xhs,
                beijing.filter_note_time_xhs,
            ) == (1, 7, "time_descending", "一天内")

            # 数据库行的默认 filter_note_time_xhs 是“不限”
            shanghai = get_search_filters("dy", "上海家教")
            assert (
                shanghai.sort_type_dy,
                shanghai.publish_time_dy,
                shanghai.sort_type_xhs,
                shanghai.filter_note_time_xhs,
            ) == (0, 0, "general", "不限")

            # DEFAULT 模式始终使用程序默认值，不受数据库影响
            monkeypatch.setattr(config, "SEARCH_FILTER", "DEFAULT")
            beijing_default = get_search_filters("dy", "北京家教")
            assert (
                beijing_default.sort_type_dy,
                beijing_default.publish_time_dy,
                beijing_default.sort_type_xhs,
                beijing_default.filter_note_time_xhs,
            ) == (0, 0, "general", "一周内")

            # 非法数据库值回退到默认值
            monkeypatch.setattr(config, "SEARCH_FILTER", "DATABASE")
            await sqlite_db.execute(
                "UPDATE `keywords` SET "
                "`sort_type_dy`=9, `publish_time_dy`=3, "
                "`sort_type_xhs`='invalid', `filter_note_time_xhs`='invalid' "
                "WHERE `platform`='dy' AND `keyword`='上海家教'"
            )
            await load_keywords_into_config()
            invalid = get_search_filters("dy", "上海家教")
            assert (
                invalid.sort_type_dy,
                invalid.publish_time_dy,
                invalid.sort_type_xhs,
                invalid.filter_note_time_xhs,
            ) == (0, 0, "general", "一周内")

            await update_keyword_status("dy", "北京家教", KEYWORD_STATUS_SUCCESS)
            row = await sqlite_db.get_first(
                "SELECT `status` FROM `keywords` "
                "WHERE `platform`=%s AND `keyword`=%s AND `enable`=1 LIMIT 1",
                "dy",
                "北京家教",
            )
            assert row["status"] == KEYWORD_STATUS_SUCCESS

            xhs_row = await sqlite_db.get_first(
                "SELECT `status` FROM `keywords` WHERE `platform`=%s AND `keyword`=%s",
                "xhs",
                "北京家教",
            )
            assert xhs_row["status"] == 0

            # 负状态值应能正常写入
            await update_keyword_status("dy", "北京家教", KEYWORD_STATUS_NO_DATA)
            row = await sqlite_db.get_first(
                "SELECT `status` FROM `keywords` "
                "WHERE `platform`=%s AND `keyword`=%s AND `enable`=1 LIMIT 1",
                "dy",
                "北京家教",
            )
            assert row["status"] == KEYWORD_STATUS_NO_DATA

            # CONFIG_FILE 模式下不应回写数据库状态
            monkeypatch.setattr(config, "KEYWORD_SOURCE", "CONFIG_FILE")
            await update_keyword_status("dy", "北京家教", KEYWORD_STATUS_SUCCESS)
            row = await sqlite_db.get_first(
                "SELECT `status` FROM `keywords` "
                "WHERE `platform`=%s AND `keyword`=%s AND `enable`=1 LIMIT 1",
                "dy",
                "北京家教",
            )
            assert row["status"] == KEYWORD_STATUS_NO_DATA
        finally:
            media_crawler_db_var.reset(token)
            await sqlite_db.close()

    asyncio.run(scenario())
