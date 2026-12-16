# -*- coding: utf-8 -*-
import asyncio
from types import SimpleNamespace

import config
from constant.xiaohongshu import get_xhs_api_url, get_xhs_index_url
from media_platform.xhs.client import XiaoHongShuClient


def build_client(monkeypatch, use_international: bool) -> XiaoHongShuClient:
    monkeypatch.delenv("MCPRO_XHS_API_URL", raising=False)
    monkeypatch.delenv("MCPRO_XHS_INDEX_URL", raising=False)
    monkeypatch.setattr(config, "XHS_INTERNATIONAL", use_international)

    client = XiaoHongShuClient()
    client.account_info = SimpleNamespace(
        account=SimpleNamespace(cookies="a1=test"),
        ip_info=None,
    )
    return client


def test_domestic_xhs_endpoints_remain_default(monkeypatch):
    client = build_client(monkeypatch, use_international=False)

    assert client._api_url == "https://edith.xiaohongshu.com"
    assert client._index_url == "https://www.xiaohongshu.com"
    assert client.headers["origin"] == "https://www.xiaohongshu.com"
    assert client.headers["referer"] == "https://www.xiaohongshu.com/"


def test_international_xhs_switches_requests_headers_and_generated_urls(monkeypatch):
    client = build_client(monkeypatch, use_international=True)
    captured_request = {}

    async def fake_pre_headers(uri, data=None):
        return {}

    async def fake_request(method, url, **kwargs):
        captured_request.update(method=method, url=url, kwargs=kwargs)
        return {}

    monkeypatch.setattr(client, "_pre_headers", fake_pre_headers)
    monkeypatch.setattr(client, "request", fake_request)

    asyncio.run(client.get("/api/sns/web/v1/homefeed"))
    note = client._extractor.extract_note_from_dict(
        {"note_id": "note-1", "xsec_token": "note-token"}
    )
    comment = client._extractor.extract_comments_from_dict(
        "note-1",
        [{"id": "comment-1"}],
        note_xsec_token="comment-token",
    )[0]

    assert client._api_url == "https://webapi.rednote.com"
    assert client._index_url == "https://www.rednote.com"
    assert client.headers["origin"] == "https://www.rednote.com"
    assert client.headers["referer"] == "https://www.rednote.com/"
    assert captured_request["url"] == "https://webapi.rednote.com/api/sns/web/v1/homefeed"
    assert note.note_url.startswith("https://www.rednote.com/explore/note-1?")
    assert comment.note_url.startswith("https://www.rednote.com/explore/note-1?")


def test_custom_xhs_endpoint_overrides_still_win(monkeypatch):
    monkeypatch.setenv("MCPRO_XHS_API_URL", "https://api.example.test")
    monkeypatch.setenv("MCPRO_XHS_INDEX_URL", "https://www.example.test")

    assert get_xhs_api_url(use_international=True) == "https://api.example.test"
    assert get_xhs_index_url(use_international=True) == "https://www.example.test"
