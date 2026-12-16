# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawlerPro-SignSrv project.
# Repository: https://github.com/MediaCrawlerPro/MediaCrawlerPro-SignSrv/blob/main/logic/douyin/douyin_web_sign.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。


# -*- coding: utf-8 -*-
"""
抖音 Web 端组合加签（a_bogus + SecSDK）。

抖音 detail / post 等接口目前除了 a_bogus，还要求 SecSDK 的
``x-secsdk-web-signature``（以及 uifid / timestamp）。本模块：

1. 剔除调用方可能传入的、属于 a_bogus 之后的参数（verifyFp/fp/uifid/
   timestamp/x-secsdk-web-signature），保证 a_bogus 的签名输入与最终 query 一致；
2. 用 douyin.js 计算 a_bogus；
3. 按浏览器顺序拼出 URL（a_bogus 位于中间，后接 verifyFp / fp）；
4. 调用内置的 SecSDK 运行时（pkg/js/douyin_secsdk/secsdk_sign.cjs，
   Node + 打包版 jsdom）追加 uifid / timestamp / x-secsdk-web-signature；
5. 返回带签名的完整 query，供调用方原样使用。

仅用于学习与研究，禁止商用。
"""
import asyncio
import json
import logging
import os
import urllib.parse
from pathlib import Path

from params.douyin_sign import DouyinSignRequest, DouyinWebSignResponse

from .douyin_logic import DouyinJavascriptSign

logger = logging.getLogger(__name__)

# pkg/js/douyin_secsdk/secsdk_sign.cjs 的绝对路径
SECSDK_SIGN_SCRIPT = (
    Path(__file__).resolve().parents[2] / "pkg" / "js" / "douyin_secsdk" / "secsdk_sign.cjs"
)

# 位于 a_bogus 之后的参数，不参与 a_bogus 计算
_SIGNED_SUFFIX_KEYS = {
    "a_bogus",
    "verifyFp",
    "fp",
    "uifid",
    "timestamp",
    "x-secsdk-web-signature",
}


def _cookie_value(cookies: str, name: str) -> str:
    for item in cookies.split(";"):
        key, _, value = item.strip().partition("=")
        if key == name and value:
            return value
    return ""


def _strip_signed_suffix(query_params: str) -> str:
    """去掉 a_bogus 之后的参数，保留原始编码与顺序。

    浏览器真实请求里，a_bogus 之后依次是 verifyFp / fp / uifid / timestamp /
    x-secsdk-web-signature，它们都不参与 a_bogus 计算。调用方若已把这些参数
    放进 query_params，需要先剔除，否则 SecSDK 去重后会改变 a_bogus 之前的
    字符串，导致签名校验失败。
    """
    kept = []
    for item in query_params.split("&"):
        if not item:
            continue
        key = item.split("=", 1)[0]
        if key in _SIGNED_SUFFIX_KEYS:
            continue
        kept.append(item)
    return "&".join(kept)


class DouyinWebSignLogic:
    """抖音 Web 端 a_bogus + SecSDK 组合签名。"""

    def __init__(self):
        self.js_sign = DouyinJavascriptSign()
        # 限制同时运行的 Node 进程数量，避免并发时内存/CPU 激增。
        self._semaphore = asyncio.Semaphore(int(os.getenv("SECSDK_MAX_CONCURRENCY", "2")))

    async def sign(self, req: DouyinSignRequest) -> DouyinWebSignResponse:
        uifid = _cookie_value(req.cookies, "UIFID") or _cookie_value(req.cookies, "UIFID_TEMP")
        if not uifid:
            raise RuntimeError(
                "cookie missing UIFID/UIFID_TEMP; cannot generate SecSDK signature"
            )
        verify_fp = _cookie_value(req.cookies, "s_v_web_id")

        # a_bogus 只覆盖 a_bogus 之前的参数。
        query_for_sign = _strip_signed_suffix(req.query_params)
        sign_req = req.model_copy(update={"query_params": query_for_sign})

        # 1) 计算 a_bogus。
        a_bogus_resp = await self.js_sign.sign(sign_req)
        a_bogus = a_bogus_resp.a_bogus

        # 2) 按浏览器顺序拼 URL：prefix + a_bogus + verifyFp/fp。
        url = (
            "https://www.douyin.com"
            + req.uri
            + "?"
            + query_for_sign
            + "&a_bogus="
            + urllib.parse.quote(a_bogus, safe="")
        )
        if verify_fp:
            fp = urllib.parse.quote(verify_fp, safe="")
            url += "&verifyFp=" + fp + "&fp=" + fp

        # 3) 交给 SecSDK 运行时追加 uifid / timestamp / x-secsdk-web-signature。
        payload = json.dumps(
            {"url": url, "uifid": uifid, "user_agent": req.user_agent},
            ensure_ascii=False,
        )
        final_url, headers = await self._run_secsdk(payload, req)

        final_query = urllib.parse.urlparse(final_url).query
        return DouyinWebSignResponse(a_bogus=a_bogus, final_query=final_query, headers=headers)

    async def _run_secsdk(self, payload: str, req: DouyinSignRequest):
        if not SECSDK_SIGN_SCRIPT.exists():
            raise RuntimeError(f"SecSDK sign script not found: {SECSDK_SIGN_SCRIPT}")

        node_bin = os.getenv("NODE_BIN", "node")
        timeout = float(os.getenv("SECSDK_SIGN_TIMEOUT", "30"))
        logger.info("[DouyinWebSignLogic] run secsdk uri=%s", req.uri)

        async with self._semaphore:
            try:
                proc = await asyncio.create_subprocess_exec(
                    node_bin,
                    str(SECSDK_SIGN_SCRIPT),
                    payload,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "Node.js not found. SecSDK signing requires Node.js in PATH "
                    "(or set NODE_BIN)."
                ) from exc

            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError as exc:
                proc.kill()
                await proc.wait()
                raise RuntimeError("SecSDK signing timed out") from exc

        out = (stdout or b"").decode("utf-8", "replace").strip()
        err = (stderr or b"").decode("utf-8", "replace").strip()
        if proc.returncode != 0 or not out:
            raise RuntimeError(f"SecSDK signing failed: {err or out or 'no output'}")

        try:
            result = json.loads(out)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"SecSDK signing returned invalid JSON: {out[:200]}") from exc

        if result.get("error"):
            raise RuntimeError(f"SecSDK signing error: {result['error']}")
        if not result.get("url"):
            raise RuntimeError("SecSDK signing returned no url")

        return result["url"], result.get("headers") or {}
