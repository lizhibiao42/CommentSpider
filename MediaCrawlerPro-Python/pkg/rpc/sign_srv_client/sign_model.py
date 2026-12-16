# -*- coding: utf-8 -*-
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class XhsSignResult(BaseModel):
    x_s: str = Field(..., title="x_s", description="x_s")
    x_t: str = Field(..., title="x_t", description="x_t")
    x_s_common: str = Field(..., title="x_s_common", description="x_s_common")
    x_b3_traceid: str = Field(..., title="x_t_common", description="x_b3_trace_id")
    # x_mns: str = Field(..., title="x_mns", description="x_mns")


class XhsSignRequest(BaseModel):
    uri: str = Field(..., title="uri", description="请求的uri")
    data: Optional[Any] = Field(None, title="data", description="请求body的数据")
    cookies: str = Field("", title="cookies", description="cookies")


class XhsSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[XhsSignResult] = None


class DouyinSignResult(BaseModel):
    a_bogus: str = Field(..., title="a_bogus", description="a_bogus")


class DouyinSignRequest(BaseModel):
    uri: str = Field(..., title="request_uri", description="请求的uri")
    query_params: str = Field(..., title="query_params", description="请求的query_params(urlencode之后的参数)")
    user_agent: str = Field(..., title="user_agent", description="请求的user_agent")
    cookies: str = Field(..., title="cookies", description="请求的cookies")


class DouyinSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[DouyinSignResult] = None


class DouyinWebSignResult(BaseModel):
    a_bogus: str = Field(..., title="a_bogus", description="a_bogus")
    final_query: str = Field(..., title="final_query", description="含 a_bogus 与 SecSDK 签名的完整 query")
    headers: Dict[str, str] = Field(default_factory=dict, title="headers", description="SecSDK 返回的请求头")


class DouyinWebSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[DouyinWebSignResult] = None


class BililiSignResult(BaseModel):
    wts: str = Field(..., title="wts", description="wts")
    w_rid: str = Field(..., title="w_rid", description="w_rid")


class BilibliSignRequest(BaseModel):
    req_data: Dict = Field(..., title="req_data", description="json格式的请求参数")
    cookies: str = Field(..., title="cookis", description="登录成功的cookis")


class BilibliSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[BililiSignResult] = None


class ZhihuSignResult(BaseModel):
    x_zst_81: str = Field(..., title="x_zst_81", description="x_zst_81")
    x_zse_96: str = Field(..., title="x_zse_96", description="x_zse_96")

class ZhihuSignRequest(BaseModel):
    uri: str = Field(..., title="uri", description="请求的uri")
    cookies: str = Field(..., title="cookies", description="请求的cookies")


class ZhihuSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[ZhihuSignResult] = None


class KsSignResult(BaseModel):
    ns_hxfalcon: str = Field(..., title="ns_hxfalcon", description="快手 __NS_hxfalcon 签名（请求时作为 __NS_hxfalcon 参数传入）")


class KsSignRequest(BaseModel):
    uri: str = Field(..., title="request_uri", description="请求的uri，如 /rest/v/profile/feed")
    query_params: str = Field(..., title="query_params", description="请求的query_params(urlencode之后的参数，如 caver=2)")
    body: str = Field("", title="body", description="请求的body(JSON字符串)")
    user_agent: str = Field("", title="user_agent", description="请求的user_agent(签名不绑定UA，可留空)")
    cookies: str = Field("", title="cookies", description="请求的cookies(签名不绑定cookie，可留空)")


class KsSignResponse(BaseModel):
    biz_code: int = 0
    msg: str = "OK!"
    isok: bool = True
    data: Optional[KsSignResult] = None
