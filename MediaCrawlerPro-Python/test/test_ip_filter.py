# -*- coding: utf-8 -*-
import asyncio

import config
from pkg.tools.ip_filter import is_comment_ip_allowed, parse_ip_filter


class SpyStore:
    def __init__(self):
        self.comments = []

    async def store_comment(self, comment_item):
        self.comments.append(dict(comment_item))


def test_empty_filter_allows_all(monkeypatch):
    monkeypatch.setattr(config, "IP_FILTER", "")
    assert parse_ip_filter() == frozenset()
    assert is_comment_ip_allowed("北京")
    assert is_comment_ip_allowed("")


def test_filter_supports_multiple_values_and_spaces(monkeypatch):
    monkeypatch.setattr(config, "IP_FILTER", " 北京, 上海，广东 ")
    assert parse_ip_filter() == frozenset({"北京", "上海", "广东"})
    assert is_comment_ip_allowed("北京")
    assert is_comment_ip_allowed(" 上海 ")
    assert is_comment_ip_allowed("广东")
    assert not is_comment_ip_allowed("山东")
    assert not is_comment_ip_allowed("")


def test_filter_accepts_list_and_ignores_case(monkeypatch):
    monkeypatch.setattr(config, "IP_FILTER", ["Beijing", "上海"])
    assert is_comment_ip_allowed("beijing")
    assert is_comment_ip_allowed("上海")
    assert not is_comment_ip_allowed("广东")


def test_douyin_comment_store_applies_ip_filter(monkeypatch):
    import repo.platform_save_data.douyin as douyin_store
    from model.m_douyin import DouyinAwemeComment

    spy = SpyStore()
    monkeypatch.setattr(
        douyin_store.DouyinStoreFactory,
        "create_store",
        staticmethod(lambda: spy),
    )
    monkeypatch.setattr(config, "IP_FILTER", "北京,上海")

    comments = [
        DouyinAwemeComment(comment_id="c1", aweme_id="a1", content="x", ip_label="北京"),
        DouyinAwemeComment(comment_id="c2", aweme_id="a1", content="x", ip_label="山东"),
        DouyinAwemeComment(comment_id="c3", aweme_id="a1", content="x", ip_label=""),
    ]
    for comment in comments:
        asyncio.run(douyin_store.update_dy_aweme_comment(comment))

    assert [item["comment_id"] for item in spy.comments] == ["c1"]
    assert spy.comments[0]["ip_label"] == "北京"


def test_xhs_comment_store_applies_ip_filter(monkeypatch):
    import repo.platform_save_data.xhs as xhs_store
    from model.m_xhs import XhsComment

    spy = SpyStore()
    monkeypatch.setattr(
        xhs_store.XhsStoreFactory,
        "create_store",
        staticmethod(lambda: spy),
    )
    monkeypatch.setattr(config, "IP_FILTER", "北京,上海")

    comments = [
        XhsComment(comment_id="c1", note_id="n1", content="x", ip_location="北京"),
        XhsComment(comment_id="c2", note_id="n1", content="x", ip_location="广东"),
    ]
    for comment in comments:
        asyncio.run(xhs_store.update_xhs_note_comment(comment))

    assert [item["comment_id"] for item in spy.comments] == ["c1"]
    assert spy.comments[0]["ip_location"] == "北京"
