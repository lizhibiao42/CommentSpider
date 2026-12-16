# -*- coding: utf-8 -*-
"""抖音 ArgusSecurityPlugin 请求头的回归测试。

回归背景：抖音在边缘网关挂了 ArgusSecurityPlugin，对一批接口做业务前置校验。
缺少 ``x-tt-argus`` 请求头时直接 403，响应体为
``Blocked by ArgusSecurityPlugin Uifid Not Found``；补上 uifid 参数但仍没有这个头
则是 ``... Signature Not Found``（容易误导成 a_bogus / verifyFp 的问题）。
网关当前不校验该头的取值，传固定字符串即可。

这里不发起任何网络请求。
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from constant.douyin import DOUYIN_ARGUS_HEADER_VALUE  # noqa: E402
from media_platform.douyin.client import DouYinApiClient  # noqa: E402


def _make_client(cookies: str) -> DouYinApiClient:
    client = DouYinApiClient(user_agent="test-user-agent", common_verfiy_params=None)
    # _headers 只依赖 account_info.account.cookies
    client.account_info = SimpleNamespace(
        account=SimpleNamespace(cookies=cookies), ip_info=None
    )
    return client


def test_argus_header_is_present_by_default():
    headers = _make_client("sessionid=s")._headers

    assert headers["x-tt-argus"] == DOUYIN_ARGUS_HEADER_VALUE


def test_uifid_header_comes_from_cookie():
    headers = _make_client("sessionid=s;UIFID=uifid-from-cookie")._headers

    assert headers["uifid"] == "uifid-from-cookie"


def test_uifid_header_falls_back_to_uifid_temp():
    headers = _make_client("sessionid=s;UIFID_TEMP=temp-only")._headers

    assert headers["uifid"] == "temp-only"


def test_missing_uifid_omits_header():
    """cookie 里两种都没有时不发这个头（发空值可能被当成「有但为空」）"""
    headers = _make_client("sessionid=s")._headers

    assert "uifid" not in headers
    assert headers["x-tt-argus"] == DOUYIN_ARGUS_HEADER_VALUE
