# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawlerPro-SignSrv project.
# Repository: https://github.com/MediaCrawlerPro/MediaCrawlerPro-SignSrv/blob/main/params/douyin_sign.py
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

from typing import Dict

from pydantic import BaseModel, Field


class DouyinSignRequest(BaseModel):
    uri: str = Field(..., title="request_uri", description="请求的uri")
    query_params: str = Field(..., title="query_params", description="请求的query_params(urlencode之后的参数)")
    user_agent: str = Field(..., title="user_agent", description="请求的user_agent")
    cookies: str = Field(..., title="cookies", description="请求的cookies")


class DouyinSignResponse(BaseModel):
    a_bogus: str = Field(..., title="a_bogus", description="a_bogus")


class DouyinWebSignResponse(BaseModel):
    """a_bogus + SecSDK 组合签名结果。

    final_query 已包含 a_bogus / verifyFp / fp / uifid / timestamp /
    x-secsdk-web-signature，调用方应原样拼到 ``{host}{uri}?`` 之后，
    不要重排参数顺序。
    """

    a_bogus: str = Field(..., title="a_bogus", description="a_bogus")
    final_query: str = Field(..., title="final_query", description="可直接用于请求的完整 query string")
    headers: Dict[str, str] = Field(default_factory=dict, title="headers", description="SecSDK 返回的请求头")
