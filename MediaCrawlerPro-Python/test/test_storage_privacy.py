# -*- coding: utf-8 -*-
import asyncio
import json
import pathlib

import pytest


ROOT = pathlib.Path(__file__).resolve().parent.parent

FORBIDDEN_KEYS = {
    "user_id",
    "sec_uid",
    "short_user_id",
    "user_unique_id",
    "user_signature",
    "avatar",
    "user_avatar",
    "ip_location",
    "gender",
    "profile_url",
    "user_link",
    "user_url_token",
    "url_token",
    "description",
}

RAW_SENTINELS = {
    "PII_USER",
    "PII_SEC",
    "PII_SHORT",
    "PII_UNIQUE",
    "PII_NICK",
    "PII_AVATAR",
    "PII_IP",
    "PII_PROFILE",
    "PII_LINK",
    "PII_TOKEN",
    "PII_SIGNATURE",
}


class SpyStore:
    def __init__(self):
        self.calls = []

    async def store_content(self, content_item):
        self.calls.append(("content", dict(content_item)))

    async def store_comment(self, comment_item):
        self.calls.append(("comment", dict(comment_item)))

    async def store_creator(self, creator):
        self.calls.append(("creator", dict(creator)))


def _assert_sanitized(item, preserved_fields=()):
    assert "creator_hash" in item
    preserved = set(preserved_fields)
    assert not (set(item) & (FORBIDDEN_KEYS - preserved))
    payload = json.dumps(item, ensure_ascii=False)
    allowed_values = {str(item[field]) for field in preserved if field in item}
    for raw_value in RAW_SENTINELS:
        if raw_value in allowed_values:
            continue
        assert raw_value not in payload


def _patch_factory(monkeypatch, factory, spy):
    monkeypatch.setattr(factory, "create_store", staticmethod(lambda: spy))


@pytest.mark.parametrize(
    "module_path,factory_name,update_name,model_path,kwargs",
    [
        (
            "repo.platform_save_data.xhs",
            "XhsStoreFactory",
            "update_xhs_note",
            "model.m_xhs:XhsNote",
            {
                "note_id": "xhs-note",
                "type": "normal",
                "title": "title",
                "time": "1",
                "last_update_time": "1",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "creator_avatar": "PII_CREATOR_AVATAR",
                "avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
        ),
        (
            "repo.platform_save_data.douyin",
            "DouyinStoreFactory",
            "update_douyin_aweme",
            "model.m_douyin:DouyinAweme",
            {
                "aweme_id": "dy-aweme",
                "aweme_type": "video",
                "title": "title",
                "create_time": "1",
                "user_id": "PII_USER",
                "sec_uid": "PII_SEC",
                "short_user_id": "PII_SHORT",
                "user_unique_id": "PII_UNIQUE",
                "nickname": "PII_NICK",
                "creator_uid": "PII_CREATOR_UID",
                "creator_unique_id": "PII_CREATOR_UNIQUE_ID",
                "creator_avatar": "PII_CREATOR_AVATAR",
                "avatar": "PII_AVATAR",
                "user_signature": "PII_SIGNATURE",
                "ip_location": "PII_IP",
            },
        ),
        (
            "repo.platform_save_data.kuaishou",
            "KuaishouStoreFactory",
            "update_kuaishou_video",
            "model.m_kuaishou:KuaishouVideo",
            {
                "video_id": "ks-video",
                "video_type": "video",
                "title": "title",
                "create_time": "1",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "avatar": "PII_AVATAR",
            },
        ),
        (
            "repo.platform_save_data.bilibili",
            "BiliStoreFactory",
            "update_bilibili_video",
            "model.m_bilibili:BilibiliVideo",
            {
                "video_id": "100",
                "bvid": "BV100",
                "video_type": "video",
                "title": "title",
                "create_time": "1",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "avatar": "PII_AVATAR",
            },
        ),
        (
            "repo.platform_save_data.weibo",
            "WeibostoreFactory",
            "update_weibo_note",
            "model.m_weibo:WeiboNote",
            {
                "note_id": "wb-note",
                "content": "content",
                "create_time": "1",
                "create_date_time": "2026-01-01",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "gender": "PII_GENDER",
                "profile_url": "PII_PROFILE",
                "avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
        ),
        (
            "repo.platform_save_data.tieba",
            "TieBaStoreFactory",
            "update_tieba_note",
            "model.m_baidu_tieba:TiebaNote",
            {
                "note_id": "tb-note",
                "title": "title",
                "note_url": "https://tieba.baidu.com/p/1",
                "tieba_name": "bar",
                "tieba_link": "https://tieba.baidu.com/f?kw=bar",
                "user_link": "PII_LINK",
                "user_nickname": "PII_NICK",
                "user_avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
        ),
        (
            "repo.platform_save_data.zhihu",
            "ZhihuStoreFactory",
            "update_zhihu_content",
            "model.m_zhihu:ZhihuContent",
            {
                "content_id": "zh-content",
                "content_type": "answer",
                "title": "title",
                "user_id": "PII_USER",
                "user_link": "PII_LINK",
                "user_nickname": "PII_NICK",
                "user_avatar": "PII_AVATAR",
                "user_url_token": "PII_TOKEN",
            },
        ),
    ],
)
def test_platform_content_storage_is_sanitized(
    monkeypatch, module_path, factory_name, update_name, model_path, kwargs
):
    module = __import__(module_path, fromlist=[factory_name, update_name])
    model_module_name, model_name = model_path.split(":")
    model_module = __import__(model_module_name, fromlist=[model_name])
    model = getattr(model_module, model_name)
    spy = SpyStore()
    _patch_factory(monkeypatch, getattr(module, factory_name), spy)

    asyncio.run(getattr(module, update_name)(model(**kwargs)))

    assert len(spy.calls) == 1
    stored = spy.calls[0][1]
    preserved = getattr(model, "privacy_preserve_fields", frozenset())
    _assert_sanitized(stored, preserved)
    for field in preserved:
        assert stored[field] == kwargs[field]


@pytest.mark.parametrize(
    "module_path,factory_name,update_name,model_path,kwargs,args_prefix",
    [
        (
            "repo.platform_save_data.xhs",
            "XhsStoreFactory",
            "update_xhs_note_comment",
            "model.m_xhs:XhsComment",
            {
                "comment_id": "xhs-comment",
                "note_id": "xhs-note",
                "content": "comment",
                "create_time": "1",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "creator_avatar": "PII_CREATOR_AVATAR",
                "avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
            [],
        ),
        (
            "repo.platform_save_data.douyin",
            "DouyinStoreFactory",
            "update_dy_aweme_comment",
            "model.m_douyin:DouyinAwemeComment",
            {
                "comment_id": "dy-comment",
                "aweme_id": "dy-aweme",
                "content": "comment",
                "create_time": "1",
                "sub_comment_count": "0",
                "user_id": "PII_USER",
                "sec_uid": "PII_SEC",
                "nickname": "PII_NICK",
                "creator_uid": "PII_CREATOR_UID",
                "creator_unique_id": "PII_CREATOR_UNIQUE_ID",
                "creator_avatar": "PII_CREATOR_AVATAR",
                "avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
            [],
        ),
        (
            "repo.platform_save_data.kuaishou",
            "KuaishouStoreFactory",
            "update_ks_video_comment",
            "model.m_kuaishou:KuaishouVideoComment",
            {
                "comment_id": "ks-comment",
                "video_id": "ks-video",
                "content": "comment",
                "create_time": "1",
                "sub_comment_count": "0",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "avatar": "PII_AVATAR",
            },
            [],
        ),
        (
            "repo.platform_save_data.bilibili",
            "BiliStoreFactory",
            "update_bilibili_video_comment",
            "model.m_bilibili:BilibiliComment",
            {
                "comment_id": "bili-comment",
                "video_id": "100",
                "content": "comment",
                "create_time": "1",
                "sub_comment_count": "0",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "avatar": "PII_AVATAR",
            },
            [],
        ),
        (
            "repo.platform_save_data.weibo",
            "WeibostoreFactory",
            "update_weibo_note_comment",
            "model.m_weibo:WeiboComment",
            {
                "comment_id": "wb-comment",
                "note_id": "wb-note",
                "content": "comment",
                "create_time": "1",
                "create_date_time": "2026-01-01",
                "user_id": "PII_USER",
                "nickname": "PII_NICK",
                "profile_url": "PII_PROFILE",
                "avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
            [],
        ),
        (
            "repo.platform_save_data.tieba",
            "TieBaStoreFactory",
            "update_tieba_note_comment",
            "model.m_baidu_tieba:TiebaComment",
            {
                "comment_id": "tb-comment",
                "content": "comment",
                "note_id": "tb-note",
                "note_url": "https://tieba.baidu.com/p/1",
                "tieba_id": "1",
                "tieba_name": "bar",
                "tieba_link": "https://tieba.baidu.com/f?kw=bar",
                "user_link": "PII_LINK",
                "user_nickname": "PII_NICK",
                "user_avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
            ["tb-note"],
        ),
        (
            "repo.platform_save_data.zhihu",
            "ZhihuStoreFactory",
            "update_zhihu_content_comment",
            "model.m_zhihu:ZhihuComment",
            {
                "comment_id": "zh-comment",
                "content_id": "zh-content",
                "content_type": "answer",
                "content": "comment",
                "publish_time": 1,
                "user_id": "PII_USER",
                "user_link": "PII_LINK",
                "user_nickname": "PII_NICK",
                "user_avatar": "PII_AVATAR",
                "ip_location": "PII_IP",
            },
            [],
        ),
    ],
)
def test_platform_comment_storage_is_sanitized(
    monkeypatch, module_path, factory_name, update_name, model_path, kwargs, args_prefix
):
    # 本测试只验证隐私脱敏，不受运行时 IP_FILTER 配置影响。
    import config
    monkeypatch.setattr(config, "IP_FILTER", "")

    module = __import__(module_path, fromlist=[factory_name, update_name])
    model_module_name, model_name = model_path.split(":")
    model_module = __import__(model_module_name, fromlist=[model_name])
    model = getattr(model_module, model_name)
    spy = SpyStore()
    _patch_factory(monkeypatch, getattr(module, factory_name), spy)

    asyncio.run(getattr(module, update_name)(*args_prefix, model(**kwargs)))

    assert len(spy.calls) == 1
    stored = spy.calls[0][1]
    preserved = getattr(model, "privacy_preserve_fields", frozenset())
    _assert_sanitized(stored, preserved)
    for field in preserved:
        assert stored[field] == kwargs[field]


def test_schema_no_persisted_identity_columns():
    allowed_schema_fields = {"sec_uid", "user_id", "ip_location"}
    forbidden_schema_tokens = (FORBIDDEN_KEYS - allowed_schema_fields) | {
        "bilibili_up_info",
        "dy_creator",
        "kuaishou_creator",
        "xhs_creator",
        "weibo_creator",
        "tieba_creator",
        "zhihu_creator",
    }
    for path in [ROOT / "schema/tables.sql", ROOT / "schema/sqlite_tables.sql"]:
        text = path.read_text()
        for token in forbidden_schema_tokens:
            assert f"`{token}`" not in text
        assert text.count("creator_hash") >= 14
        # sec_uid 只允许出现在抖音视频/评论两张表的列定义和索引中
        assert text.count("`sec_uid`") == 4
        # creator_uid / creator_unique_id 只允许出现在抖音视频/评论两张表中
        assert text.count("`creator_uid`") == 2
        assert text.count("`creator_unique_id`") == 2
        # creator_avatar 只允许出现在抖音视频/评论和小红书笔记/评论四张表中
        assert text.count("`creator_avatar`") == 4
        # ip_label 只出现在抖音视频/评论两张表的列定义中
        assert text.count("`ip_label`") == 2
        # user_id 只允许出现在小红书笔记/评论两张表的列定义和索引中
        assert text.count("`user_id`") == 4
        # ip_location 只出现在小红书笔记/评论两张表的列定义中
        assert text.count("`ip_location`") == 2


def test_hot_search_raw_json_is_sanitized():
    from repo.platform_save_data.hot_search import build_bilibili_hot_search_item

    item = build_bilibili_hot_search_item(
        {
            "bvid": "BV100",
            "title": "safe title",
            "owner": {"mid": "PII_USER", "name": "PII_NICK", "face": "PII_AVATAR"},
            "stat": {"view": 1},
        },
        rank_no=1,
    )

    assert "safe title" in item.raw_json
    assert "owner" not in item.raw_json
    for raw_value in RAW_SENTINELS:
        assert raw_value not in item.raw_json


def test_checkpoint_dump_does_not_persist_creator_id_or_raw_snapshot():
    from model.m_checkpoint import Checkpoint, CheckpointNote

    checkpoint = Checkpoint(
        platform="xhs",
        mode="creator",
        current_creator_id="PII_USER",
        current_hot_search_snapshot_items=[
            {"title": "safe title", "author": {"id": "PII_USER", "name": "PII_NICK"}}
        ],
        crawled_note_list=[
            CheckpointNote(
                note_id="note",
                extra_params_info={"user": {"id": "PII_USER"}, "safe": "value"},
            )
        ],
    )

    dumped = checkpoint.model_dump()
    assert "current_creator_id" not in dumped
    payload = json.dumps(dumped, ensure_ascii=False)
    assert "safe title" in payload
    assert "value" in payload
    for raw_value in RAW_SENTINELS:
        assert raw_value not in payload


def test_sqlite_legacy_privacy_migration_preserves_and_scrubs_old_tables(monkeypatch, tmp_path):
    async def scenario():
        import config
        import db
        from async_db import AsyncSQLiteDB
        from pkg.tools.user_privacy import anonymize_user_id
        from var import media_crawler_db_var

        monkeypatch.setattr(config, "DB_TYPE", "sqlite")

        sqlite_db = AsyncSQLiteDB(str(tmp_path / "legacy.db"))
        await sqlite_db.connect()
        token = media_crawler_db_var.set(sqlite_db)
        try:
            await sqlite_db.execute(
                """
                CREATE TABLE `xhs_note`
                (
                    `id`               INTEGER PRIMARY KEY AUTOINCREMENT,
                    `user_id`          TEXT NOT NULL,
                    `nickname`         TEXT,
                    `avatar`           TEXT,
                    `ip_location`      TEXT,
                    `add_ts`           INTEGER NOT NULL,
                    `last_modify_ts`   INTEGER NOT NULL,
                    `note_id`          TEXT NOT NULL,
                    `time`             INTEGER NOT NULL,
                    `last_update_time` INTEGER NOT NULL,
                    `title`            TEXT
                );
                CREATE TABLE `xhs_creator`
                (
                    `id`             INTEGER PRIMARY KEY AUTOINCREMENT,
                    `user_id`        TEXT NOT NULL UNIQUE,
                    `nickname`       TEXT,
                    `avatar`         TEXT,
                    `ip_location`    TEXT,
                    `add_ts`         INTEGER NOT NULL,
                    `last_modify_ts` INTEGER NOT NULL
                );
                INSERT INTO `xhs_note`
                    (`user_id`, `nickname`, `avatar`, `ip_location`, `add_ts`, `last_modify_ts`,
                     `note_id`, `time`, `last_update_time`, `title`)
                VALUES
                    ('PII_USER', 'PII_NICK', 'PII_AVATAR', 'PII_IP', 1, 1, 'old-note', 1, 1, 'old title');
                INSERT INTO `xhs_creator`
                    (`user_id`, `nickname`, `avatar`, `ip_location`, `add_ts`, `last_modify_ts`)
                VALUES
                    ('PII_CREATOR', 'PII_CREATOR_NICK', 'PII_CREATOR_AVATAR', 'PII_CREATOR_IP', 1, 1);
                """
            )

            await db.ensure_privacy_schema_compatibility()
            await db.ensure_privacy_schema_compatibility()

            note_columns = {
                row["name"] for row in await sqlite_db.query("PRAGMA table_info(`xhs_note`)")
            }
            creator_columns = {
                row["name"] for row in await sqlite_db.query("PRAGMA table_info(`xhs_creator`)")
            }
            assert {"user_id", "avatar", "ip_location", "creator_hash"} <= note_columns
            assert {"user_id", "avatar", "ip_location", "creator_hash"} <= creator_columns

            note = await sqlite_db.get_first("SELECT * FROM `xhs_note` WHERE `note_id`=%s", "old-note")
            assert note["creator_hash"] == anonymize_user_id("PII_USER")
            assert note["nickname"] == "PII_NICK"
            # 小红书笔记表现在显式保留 user_id / ip_location / nickname
            assert note["user_id"] == "PII_USER"
            assert note["avatar"] == ""
            assert note["ip_location"] == "PII_IP"

            creator = await sqlite_db.get_first("SELECT * FROM `xhs_creator` WHERE `id`=%s", 1)
            assert creator["creator_hash"] == anonymize_user_id("PII_CREATOR")
            assert creator["nickname"] == "P***K"
            assert creator["user_id"] == "redacted_1"
            assert creator["avatar"] == ""
            assert creator["ip_location"] == ""

            await sqlite_db.item_to_table(
                "xhs_note",
                {
                    "note_id": "new-note",
                    "nickname": "NEW_NICK",
                    "add_ts": 2,
                    "last_modify_ts": 2,
                    "time": 2,
                    "last_update_time": 2,
                    "title": "new title",
                },
            )
            inserted = await sqlite_db.get_first(
                "SELECT * FROM `xhs_note` WHERE `note_id`=%s", "new-note"
            )
            assert inserted["nickname"] == "NEW_NICK"
            assert inserted["user_id"].startswith("redacted_")
            assert inserted["avatar"] == ""
            assert inserted["ip_location"] == ""

            await sqlite_db.item_to_table(
                "xhs_note",
                {
                    "note_id": "preserved-note",
                    "user_id": "PII_USER_KEEP",
                    "ip_location": "上海",
                    "nickname": "Keeper",
                    "add_ts": 3,
                    "last_modify_ts": 3,
                    "time": 3,
                    "last_update_time": 3,
                    "title": "preserved title",
                },
            )
            preserved = await sqlite_db.get_first(
                "SELECT * FROM `xhs_note` WHERE `note_id`=%s", "preserved-note"
            )
            assert preserved["user_id"] == "PII_USER_KEEP"
            assert preserved["ip_location"] == "上海"
            assert preserved["nickname"] == "Keeper"
        finally:
            media_crawler_db_var.reset(token)
            await sqlite_db.close()

    asyncio.run(scenario())


def test_privacy_migration_does_not_drop_old_schema_objects():
    text = (ROOT / "db.py").read_text()
    assert "DROP COLUMN" not in text
    assert "DROP TABLE IF EXISTS `{table_name}`" not in text


def test_xhs_user_id_and_ip_location_extraction():
    from media_platform.xhs.extractor import XiaoHongShuExtractor

    extractor = XiaoHongShuExtractor()
    note = extractor._extract_note_from_dict(
        {
            "note_id": "n1",
            "type": "normal",
            "title": "note",
            "time": 1,
            "user": {
                "user_id": "XHS_USER",
                "nickname": "Tester",
                "avatar": "https://example.com/xhs_note_avatar.jpeg",
            },
            "ip_location": "上海",
        }
    )
    assert note.user_id == "XHS_USER"
    assert note.ip_location == "上海"
    assert note.nickname == "Tester"
    assert note.creator_avatar == "https://example.com/xhs_note_avatar.jpeg"
    assert note.model_dump()["user_id"] == "XHS_USER"
    assert note.model_dump()["ip_location"] == "上海"
    assert note.model_dump()["nickname"] == "Tester"
    assert (
        note.model_dump()["creator_avatar"]
        == "https://example.com/xhs_note_avatar.jpeg"
    )

    wrapped_note = extractor._extract_note_from_dict(
        {
            "id": "n2",
            "note_card": {
                "type": "normal",
                "title": "wrapped note",
                "time": 1,
                "user": {
                    "user_id": "XHS_USER_2",
                    "nickname": "Tester2",
                    "avatar": "https://example.com/wrapped_avatar.jpeg",
                },
                "ip_location": "上海",
            },
        }
    )
    assert wrapped_note.note_id == "n2"
    assert wrapped_note.nickname == "Tester2"
    assert wrapped_note.creator_avatar == "https://example.com/wrapped_avatar.jpeg"

    comment = extractor._extract_comment_from_dict(
        "n1",
        {
            "id": "c1",
            "content": "comment",
            "create_time": 1,
            "user_info": {
                "user_id": "XHS_COMMENT_USER",
                "nickname": "Tester",
                "image": "https://example.com/xhs_comment_avatar.jpeg",
            },
            "ip_location": "北京",
        },
        "",
    )
    assert comment.user_id == "XHS_COMMENT_USER"
    assert comment.ip_location == "北京"
    assert comment.nickname == "Tester"
    assert comment.creator_avatar == "https://example.com/xhs_comment_avatar.jpeg"
    assert comment.model_dump()["user_id"] == "XHS_COMMENT_USER"
    assert comment.model_dump()["ip_location"] == "北京"
    assert comment.model_dump()["nickname"] == "Tester"
    assert (
        comment.model_dump()["creator_avatar"]
        == "https://example.com/xhs_comment_avatar.jpeg"
    )


def test_douyin_extra_columns_migration_and_ip_label_extraction(
    monkeypatch, tmp_path
):
    from media_platform.douyin.extractor import DouyinExtractor

    extractor = DouyinExtractor()
    comment = extractor._extract_comment_from_dict(
        "a1",
        {
            "cid": "c1",
            "text": "comment",
            "create_time": 1,
            "user": {
                "uid": "u1",
                "unique_id": "dy_comment_unique",
                "nickname": "Tester",
                "sec_uid": "SEC_UID_COMMENT",
                "avatar_thumb": {
                    "url_list": ["https://example.com/comment_avatar.jpeg"]
                },
            },
            "ip_label": "山东",
        },
    )
    assert comment.ip_label == "山东"
    assert comment.creator_uid == "u1"
    assert comment.creator_unique_id == "dy_comment_unique"
    assert comment.creator_avatar == "https://example.com/comment_avatar.jpeg"
    assert comment.nickname == "Tester"
    assert comment.model_dump()["ip_label"] == "山东"
    assert comment.model_dump()["creator_uid"] == "u1"
    assert comment.model_dump()["creator_unique_id"] == "dy_comment_unique"
    assert (
        comment.model_dump()["creator_avatar"]
        == "https://example.com/comment_avatar.jpeg"
    )
    assert comment.model_dump()["nickname"] == "Tester"

    aweme = extractor._extract_aweme_from_dict(
        {
            "aweme_id": "a1",
            "desc": "video",
            "create_time": 1,
            "ip_label": "北京",
            "author": {
                "uid": "u1",
                "unique_id": "dy_aweme_unique",
                "nickname": "Tester",
                "sec_uid": "SEC_UID_AWEME",
                "avatar_thumb": {
                    "url_list": ["https://example.com/aweme_avatar.jpeg"]
                },
            },
        }
    )
    assert aweme.ip_label == "北京"
    assert aweme.creator_uid == "u1"
    assert aweme.creator_unique_id == "dy_aweme_unique"
    assert aweme.creator_avatar == "https://example.com/aweme_avatar.jpeg"
    assert aweme.nickname == "Tester"
    assert aweme.model_dump()["ip_label"] == "北京"
    assert aweme.model_dump()["creator_uid"] == "u1"
    assert aweme.model_dump()["creator_unique_id"] == "dy_aweme_unique"
    assert (
        aweme.model_dump()["creator_avatar"]
        == "https://example.com/aweme_avatar.jpeg"
    )
    assert aweme.model_dump()["nickname"] == "Tester"

    async def scenario():
        import config
        import db
        from async_db import AsyncSQLiteDB
        from var import media_crawler_db_var

        monkeypatch.setattr(config, "DB_TYPE", "sqlite")

        sqlite_db = AsyncSQLiteDB(str(tmp_path / "douyin_extra.db"))
        await sqlite_db.connect()
        token = media_crawler_db_var.set(sqlite_db)
        try:
            await sqlite_db.execute(
                """
                CREATE TABLE `douyin_aweme`
                (
                    `id`             INTEGER PRIMARY KEY AUTOINCREMENT,
                    `aweme_id`       TEXT NOT NULL,
                    `aweme_type`     TEXT NOT NULL,
                    `create_time`    INTEGER NOT NULL,
                    `add_ts`         INTEGER NOT NULL,
                    `last_modify_ts` INTEGER NOT NULL
                );
                CREATE TABLE `douyin_aweme_comment`
                (
                    `id`                INTEGER PRIMARY KEY AUTOINCREMENT,
                    `comment_id`        TEXT NOT NULL,
                    `aweme_id`          TEXT NOT NULL,
                    `create_time`       INTEGER NOT NULL,
                    `sub_comment_count` TEXT NOT NULL,
                    `add_ts`            INTEGER NOT NULL,
                    `last_modify_ts`    INTEGER NOT NULL
                );
                CREATE TABLE `xhs_note`
                (
                    `id`             INTEGER PRIMARY KEY AUTOINCREMENT,
                    `note_id`        TEXT NOT NULL,
                    `add_ts`         INTEGER NOT NULL,
                    `last_modify_ts` INTEGER NOT NULL
                );
                CREATE TABLE `xhs_note_comment`
                (
                    `id`             INTEGER PRIMARY KEY AUTOINCREMENT,
                    `comment_id`     TEXT NOT NULL,
                    `note_id`        TEXT NOT NULL,
                    `add_ts`         INTEGER NOT NULL,
                    `last_modify_ts` INTEGER NOT NULL
                );
                """
            )

            await db.ensure_analysis_extra_columns_compatibility()
            await db.ensure_analysis_extra_columns_compatibility()

            expected_columns = {
                "douyin_aweme": {
                    "sec_uid",
                    "ip_label",
                    "creator_uid",
                    "creator_unique_id",
                    "creator_avatar",
                },
                "douyin_aweme_comment": {
                    "sec_uid",
                    "ip_label",
                    "creator_uid",
                    "creator_unique_id",
                    "creator_avatar",
                },
                "xhs_note": {"user_id", "ip_location", "creator_avatar"},
                "xhs_note_comment": {
                    "user_id",
                    "ip_location",
                    "creator_avatar",
                },
            }
            for table_name, expected in expected_columns.items():
                columns = {
                    row["name"]
                    for row in await sqlite_db.query(
                        f"PRAGMA table_info(`{table_name}`)"
                    )
                }
                assert expected <= columns
        finally:
            media_crawler_db_var.reset(token)
            await sqlite_db.close()

    asyncio.run(scenario())


def test_douyin_sec_uid_survives_privacy_migration_and_db_sanitization(
    monkeypatch, tmp_path
):
    async def scenario():
        import config
        import db
        from async_db import AsyncSQLiteDB
        from var import media_crawler_db_var

        monkeypatch.setattr(config, "DB_TYPE", "sqlite")

        sqlite_db = AsyncSQLiteDB(str(tmp_path / "douyin_sec_uid.db"))
        await sqlite_db.connect()
        token = media_crawler_db_var.set(sqlite_db)
        try:
            await sqlite_db.execute(
                """
                CREATE TABLE `douyin_aweme`
                (
                    `id`             INTEGER PRIMARY KEY AUTOINCREMENT,
                    `nickname`       TEXT DEFAULT NULL,
                    `creator_hash`   TEXT DEFAULT '',
                    `sec_uid`        TEXT DEFAULT '',
                    `creator_uid`    TEXT DEFAULT '',
                    `creator_unique_id` TEXT DEFAULT '',
                    `creator_avatar` TEXT DEFAULT '',
                    `add_ts`         INTEGER NOT NULL,
                    `last_modify_ts` INTEGER NOT NULL,
                    `aweme_id`       TEXT NOT NULL,
                    `aweme_type`     TEXT NOT NULL,
                    `create_time`    INTEGER NOT NULL
                );
                CREATE TABLE `douyin_aweme_comment`
                (
                    `id`                INTEGER PRIMARY KEY AUTOINCREMENT,
                    `nickname`          TEXT DEFAULT NULL,
                    `creator_hash`      TEXT DEFAULT '',
                    `sec_uid`           TEXT DEFAULT '',
                    `creator_uid`       TEXT DEFAULT '',
                    `creator_unique_id` TEXT DEFAULT '',
                    `creator_avatar`    TEXT DEFAULT '',
                    `add_ts`            INTEGER NOT NULL,
                    `last_modify_ts`    INTEGER NOT NULL,
                    `comment_id`        TEXT NOT NULL,
                    `aweme_id`          TEXT NOT NULL,
                    `create_time`       INTEGER NOT NULL,
                    `sub_comment_count` TEXT NOT NULL
                );
                INSERT INTO `douyin_aweme`
                    (`nickname`, `creator_hash`, `sec_uid`, `creator_uid`, `creator_unique_id`,
                     `creator_avatar`, `add_ts`, `last_modify_ts`, `aweme_id`, `aweme_type`,
                     `create_time`)
                VALUES ('Tester', 'hash', 'SEC_UID_AWEME', 'UID_AWEME', 'UNIQUE_AWEME',
                        'https://example.com/aweme_avatar.jpeg', 1, 1, 'a1', 'video', 1);
                INSERT INTO `douyin_aweme_comment`
                    (`nickname`, `creator_hash`, `sec_uid`, `creator_uid`, `creator_unique_id`,
                     `creator_avatar`, `add_ts`, `last_modify_ts`, `comment_id`, `aweme_id`,
                     `create_time`, `sub_comment_count`)
                VALUES ('Tester', 'hash', 'SEC_UID_COMMENT', 'UID_COMMENT', 'UNIQUE_COMMENT',
                        'https://example.com/comment_avatar.jpeg', 1, 1, 'c1', 'a1', 1, '0');
                """
            )

            await db.ensure_privacy_schema_compatibility()

            aweme = await sqlite_db.get_first(
                "SELECT * FROM `douyin_aweme` WHERE `aweme_id`=%s", "a1"
            )
            comment = await sqlite_db.get_first(
                "SELECT * FROM `douyin_aweme_comment` WHERE `comment_id`=%s", "c1"
            )
            assert aweme["sec_uid"] == "SEC_UID_AWEME"
            assert comment["sec_uid"] == "SEC_UID_COMMENT"
            assert aweme["nickname"] == "Tester"
            assert comment["nickname"] == "Tester"
            assert aweme["creator_uid"] == "UID_AWEME"
            assert aweme["creator_unique_id"] == "UNIQUE_AWEME"
            assert aweme["creator_avatar"] == "https://example.com/aweme_avatar.jpeg"
            assert comment["creator_uid"] == "UID_COMMENT"
            assert comment["creator_unique_id"] == "UNIQUE_COMMENT"
            assert (
                comment["creator_avatar"]
                == "https://example.com/comment_avatar.jpeg"
            )

            await sqlite_db.item_to_table(
                "douyin_aweme_comment",
                {
                    "comment_id": "c2",
                    "aweme_id": "a1",
                    "create_time": 1,
                    "sub_comment_count": "0",
                    "add_ts": 2,
                    "last_modify_ts": 2,
                    "sec_uid": "SEC_UID_NEW",
                    "creator_uid": "UID_NEW",
                    "creator_unique_id": "UNIQUE_NEW",
                    "creator_avatar": "https://example.com/new_avatar.jpeg",
                    "nickname": "Tester",
                },
            )
            inserted = await sqlite_db.get_first(
                "SELECT * FROM `douyin_aweme_comment` WHERE `comment_id`=%s", "c2"
            )
            assert inserted["sec_uid"] == "SEC_UID_NEW"
            assert inserted["nickname"] == "Tester"
            assert inserted["creator_uid"] == "UID_NEW"
            assert inserted["creator_unique_id"] == "UNIQUE_NEW"
            assert inserted["creator_avatar"] == "https://example.com/new_avatar.jpeg"
        finally:
            media_crawler_db_var.reset(token)
            await sqlite_db.close()

    asyncio.run(scenario())
