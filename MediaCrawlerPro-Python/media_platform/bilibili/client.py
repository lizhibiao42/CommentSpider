# -*- coding: utf-8 -*-
import asyncio
import json
import traceback
from typing import Callable, Dict, List, Optional, Tuple, Union
from urllib.parse import urlencode

import httpx
from httpx import Response
from tenacity import RetryError, retry, stop_after_attempt, wait_fixed

import config
from base.base_crawler import AbstractApiClient
from config import PER_NOTE_MAX_COMMENTS_COUNT
from constant.bilibili import (
    BILI_API_URL,
    BILI_INDEX_URL,
    BILI_POPULAR_URL,
    BILI_SPACE_URL,
)
from model.m_bilibili import (
    CreatorQueryResponse,
    BilibiliVideo,
    BilibiliComment,
    BilibiliUpInfo,
)
from media_platform.bilibili.extractor import BilibiliExtractor
from pkg.account_pool import AccountWithIpModel
from pkg.account_pool.pool import AccountWithIpPoolManager
from pkg.cache.cache_factory import CacheFactory
from pkg.rpc.sign_srv_client import BilibliSignRequest, SignServerClient
from pkg.tools import utils

from .exception import DataFetchError
from .field import CommentOrderType, SearchOrderType

memory_cache = CacheFactory().create_cache("memory")


class BilibiliClient(AbstractApiClient):
    def __init__(
        self,
        timeout: int = 10,
        user_agent: str = None,
        account_with_ip_pool: AccountWithIpPoolManager = None,
    ):
        """
        bilibili client constructor

        Args:
            timeout: 请求超时时间配置
            user_agent: 自定义的User-Agent
            account_with_ip_pool: 账号池管理器
        """
        self.timeout = timeout
        self._user_agent = user_agent or utils.get_user_agent()
        self._sign_client = SignServerClient()
        self.account_with_ip_pool = account_with_ip_pool
        self.account_info: Optional[AccountWithIpModel] = None
        self._extractor = BilibiliExtractor()
        self._w_webid = ""

    @property
    def headers(self):
        return {
            "Content-Type": "application/json;charset=UTF-8",
            "Accept": "application/json, text/plain, */*",
            "Cookie": self._cookies,
            "origin": BILI_INDEX_URL,
            "referer": BILI_INDEX_URL,
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        }

    @property
    def _proxies(self):
        return (
            self.account_info.ip_info.format_httpx_proxy()
            if self.account_info.ip_info
            else None
        )

    @property
    def _cookies(self):
        return self.account_info.account.cookies

    async def update_account_info(self):
        """
        更新客户端的账号信息
        Returns:

        """
        have_account = False
        while not have_account:
            utils.logger.info(
                f"[BilibiliClient.update_account_info] try to get a new account"
            )
            account_info = await self.account_with_ip_pool.get_account_with_ip_info()
            self.account_info = account_info
            have_account = await self.pong()
            if not have_account:
                utils.logger.info(
                    f"[BilibiliClient.update_account_info] current account {account_info.account.account_name} is invalid, try to get a new one"
                )

    async def mark_account_invalid(self, account_with_ip: AccountWithIpModel):
        """
        标记账号为无效
        Args:
            account_with_ip:

        Returns:

        """
        if self.account_with_ip_pool:
            await self.account_with_ip_pool.mark_account_invalid(
                account_with_ip.account
            )
            await self.account_with_ip_pool.mark_ip_invalid(account_with_ip.ip_info)

    async def pre_request_data(self, req_data: Dict) -> Dict:
        """
        预处理请求参数，获取签名参数

        Args:
            req_data: 请求参数

        Returns:
            预处理后的请求参数
        """

        if not req_data:
            return {}
        sign_req = BilibliSignRequest(req_data=req_data, cookies=self._cookies)
        sign_resp = await self._sign_client.bilibili_sign(sign_req)
        req_data.update({"wts": sign_resp.data.wts, "w_rid": sign_resp.data.w_rid})
        return req_data

    async def check_ip_expired(self):
        """
        检查IP是否过期, 由于IP的过期时间在运行中是不确定的，所以每次请求都需要验证下IP是否过期
        如果过期了，那么需要重新获取一个新的IP，赋值给当前账号信息

        Returns:

        """
        if (
            config.ENABLE_IP_PROXY
            and self.account_info.ip_info
            and self.account_info.ip_info.is_expired
        ):
            utils.logger.info(
                f"[BilibiliClient.request] current ip {self.account_info.ip_info.ip} is expired, "
                f"mark it invalid and try to get a new one"
            )
            await self.account_with_ip_pool.mark_ip_invalid(self.account_info.ip_info)
            self.account_info.ip_info = (
                await self.account_with_ip_pool.proxy_ip_pool.get_proxy()
            )

    @retry(stop=stop_after_attempt(5), wait=wait_fixed(1))
    async def request(self, method, url, **kwargs) -> Union[Response, Dict]:
        """
        封装httpx的公共请求方法，对请求响应做一些处理
        Args:
            method: 请求方法
            url: 请求的URL
            **kwargs: 其他请求参数，例如请求头、请求体等

        Returns:

        """
        await self.check_ip_expired()
        async with httpx.AsyncClient(proxy=self._proxies) as client:
            response = await client.request(method, url, timeout=self.timeout, **kwargs)
        try:
            data: Dict = response.json()
            if data.get("code") != 0:
                if (
                    data.get("code") == -404
                ):  # 这种情况多半是请求的资源不可见了（被隐藏了或者被删除了）
                    utils.logger.warn(
                        f"[BilibiliClient.request] 请求失败: {url}, error: {data.get('message')}"
                    )
                    return {}
                raise DataFetchError(data.get("message", "unkonw error"))
            else:
                return data.get("data", {})
        except Exception as e:
            utils.logger.error(
                f"[BilibiliClient.request] 请求失败: {url}, error: {e}, response: {response.text}"
            )
            raise DataFetchError("数据请求失败")

    async def get(
        self, uri: str, params=None, enable_params_sign: bool = True, **kwargs
    ) -> Union[Dict, Response]:
        """
        GET请求，对请求头参数进行签名
        Args:
            uri: 请求路径
            params: 请求参数
            enable_params_sign: 是否对请求参数进行签名

        Returns:

        """
        final_uri = uri
        try:
            if enable_params_sign:
                params = await self.pre_request_data(params)
            if isinstance(params, dict):
                final_uri = f"{uri}?" f"{urlencode(params)}"
            return await self.request(
                method="GET",
                url=f"{BILI_API_URL}{final_uri}",
                headers=self.headers,
                **kwargs,
            )
        except RetryError as e:
            # 获取原始异常
            original_exception = e.last_attempt.exception()
            traceback.print_exception(
                type(original_exception),
                original_exception,
                original_exception.__traceback__,
            )

            utils.logger.error(
                f"[BilibiliClient.get] 重试了5次: {uri} 请求，均失败了，尝试更换账号与IP再次发起重试, error: {e}"
            )
            await self.mark_account_invalid(self.account_info)
            await self.update_account_info()
            if enable_params_sign:
                params = await self.pre_request_data(params)
            if isinstance(params, dict):
                final_uri = f"{uri}?" f"{urlencode(params)}"
            return await self.request(
                method="GET",
                url=f"{BILI_API_URL}{final_uri}",
                headers=self.headers,
                **kwargs,
            )

    async def post(self, uri: str, data: dict) -> Union[Dict, Response]:
        """
        POST请求, 对请求参数进行签名
        Args:
            uri: 请求路径
            data: 请求参数

        Returns:

        """
        try:
            data = await self.pre_request_data(data)
            json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
            return await self.request(
                method="POST",
                url=f"{BILI_API_URL}{uri}",
                data=json_str,
                headers=self.headers,
            )
        except RetryError as e:
            # 获取原始异常
            original_exception = e.last_attempt.exception()
            traceback.print_exception(
                type(original_exception),
                original_exception,
                original_exception.__traceback__,
            )

            utils.logger.error(
                f"[BilibiliClient.post] 重试了5次: {uri} 请求，均失败了，尝试更换账号与IP再次发起重试"
            )
            await self.mark_account_invalid(self.account_info)
            await self.update_account_info()
            data = await self.pre_request_data(data)
            json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
            return await self.request(
                method="POST",
                url=f"{BILI_API_URL}{uri}",
                data=json_str,
                headers=self.headers,
            )

    async def pong(self) -> bool:
        """
        ping bilibili to check login state
        Returns:

        """
        utils.logger.info("[BilibiliClient.pong] Begin pong bilibili...")
        ping_flag = False
        try:
            check_login_uri = "/x/web-interface/nav"
            async with httpx.AsyncClient(proxy=self._proxies) as client:
                response = await client.get(
                    f"{BILI_API_URL}{check_login_uri}",
                    headers=self.headers,
                )
            res = response.json()
            if res and res.get("code") == 0 and res.get("data").get("isLogin"):
                ping_flag = True
        except Exception as e:
            utils.logger.error(f"[BilibiliClient.pong] Pong bilibili failed: {e}")
            ping_flag = False
        return ping_flag

    @retry(stop=stop_after_attempt(5), wait=wait_fixed(1))
    async def get_w_webid(self, up_id: str) -> str:
        """
        获取w_webid， 已废弃！！，不需要获取w_webid了

        Args:
            up_id (str): UP主ID

        Returns:
            str: w_webid
        """
        cache_key = f"w_webid_key"
        ttl = 3600 * 12
        if memory_cache.get(cache_key):
            return memory_cache.get(cache_key)

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BILI_SPACE_URL}/{up_id}/dynamic", headers=self.headers
            )
            w_webid = self._extractor.extract_w_webid(response.text)
            memory_cache.set(cache_key, w_webid, ttl)
            if not w_webid:
                raise DataFetchError("获取w_webid失败")
        return w_webid

    async def search_video_by_keyword(
        self,
        keyword: str,
        page: int = 1,
        page_size: int = 20,
        order: SearchOrderType = SearchOrderType.DEFAULT,
    ):
        """
        search video by keyword

        Args:
            keyword: 搜索关键词
            page: 分页参数具体第几页
            page_size: 每一页参数的数量
            order: 搜索结果排序，默认位综合排序

        Returns:

        """
        uri = "/x/web-interface/wbi/search/type"
        post_data = {
            "search_type": "video",
            "keyword": keyword,
            "page": page,
            "page_size": page_size,
            "order": order.value,
        }
        return await self.get(uri, post_data)

    async def get_hot_search_items(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict:
        """
        获取 B 站热门视频列表。
        """
        params = {
            "ps": page_size,
            "pn": page,
        }
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://www.bilibili.com/v/popular/all/",
            "User-Agent": self._user_agent,
        }
        if self.account_info and self._cookies:
            headers["Cookie"] = self._cookies

        proxy = self._proxies if self.account_info else None
        async with httpx.AsyncClient(proxy=proxy, timeout=self.timeout) as client:
            response = await client.get(
                BILI_POPULAR_URL,
                params=params,
                headers=headers,
            )

        try:
            res = response.json()
        except Exception as exc:
            raise DataFetchError(f"get bilibili hot search failed: {exc}")

        if res.get("code") != 0:
            raise DataFetchError(
                res.get("message") or "get bilibili hot search failed"
            )
        return res.get("data") or {}

    async def get_video_info(
        self, aid: Optional[str] = None, bvid: Optional[str] = None
    ) -> Optional[BilibiliVideo]:
        """
        Bilibli web video detail api, aid 和 bvid任选一个参数

        Args:
            aid: 稿件avid
            bvid: 稿件bvid

        Returns:

        """
        if not aid and not bvid:
            raise ValueError("请提供 aid 或 bvid 中的至少一个参数")

        uri = "/x/web-interface/view/detail"
        params = dict()
        if aid:
            params.update({"aid": aid})
        else:
            params.update({"bvid": bvid})
        res = await self.get(uri, params, enable_params_sign=True)

        # 提取视频信息
        video_data = res.get("View", {})
        if video_data:
            return self._extractor.extract_video_from_dict(video_data)
        return None

    async def get_video_comments(
        self,
        video_id: str,
        order_mode: CommentOrderType = CommentOrderType.DEFAULT,
        next_page: int = 0,
    ) -> Tuple[List[BilibiliComment], Dict]:
        """
        获取视频评论

        Args:
            video_id: 视频 ID (aid)
            order_mode: 排序方式
            next_page: 评论页选择

        Returns:

        """
        uri = "/x/v2/reply/wbi/main"
        post_data = {
            "oid": video_id,
            "mode": order_mode.value,
            "type": 1,
            "ps": 20,
            "next": next_page,
        }
        res = await self.get(uri, post_data)

        # 提取评论列表
        comments_data = res.get("replies", [])
        comments = self._extractor.extract_comments_from_dict(video_id, comments_data)

        # 返回评论和原始响应（包含分页信息等）
        return comments, res

    async def get_video_sub_comments(
        self,
        video_id: str,
        root_comment_id: str,
        pn: int,
        ps: int,
        order_mode: CommentOrderType,
    ) -> Tuple[List[BilibiliComment], Dict]:
        """
        获取子评论

        Args:
            video_id: 子评论的视频ID (aid)
            root_comment_id: 根评论ID
            pn: 页码
            ps: 每页大小
            order_mode: 排序方式

        Returns:
            Tuple[List[BilibiliComment], Dict]: 子评论列表和响应数据
        """
        uri = "/x/v2/reply/reply"
        params = {
            "oid": video_id,
            "mode": order_mode.value,
            "type": 1,
            "ps": ps,
            "pn": pn,
            "root": root_comment_id,
        }
        res = await self.get(uri, params)

        # 提取子评论列表
        sub_comments_data = res.get("replies", [])
        sub_comments = self._extractor.extract_comments_from_dict(
            video_id, sub_comments_data
        )

        # 返回子评论和原始响应（包含分页信息等）
        return sub_comments, res

    async def get_up_info(self, up_id: str) -> Dict:
        """
        获取UP主信息

        Args:
            up_id: UP主ID

        Returns:

        """
        params = {
            "mid": up_id,
            "token": "",
            "platform": "web",
            "web_location": "1550101",
            # 下面这个几个是浏览器指纹信息
            "dm_img_list": "[]",
            "dm_img_str": "V2ViR0wgMS4wIChPcGVuR0wgRVMgMi4wIENocm9taXVtKQ",
            "dm_cover_img_str": "QU5HTEUgKEFwcGxlLCBBTkdMRSBNZXRhbCBSZW5kZXJlcjogQXBwbGUgTTEsIFVuc3BlY2lmaWVkIFZlcnNpb24pR29vZ2xlIEluYy4gKEFwcGxlKQ",
            "dm_img_inter": '{"ds":[],"wh":[4437,2834,85],"of":[321,642,321]}',
        }
        return await self.get("/x/space/wbi/acc/info", params)

    async def get_relation_state(self, up_id: str) -> Dict:
        """
        获取UP主关系状态

        Args:
            up_id: UP主ID

        Returns:

        """
        params = {"vmid": up_id, "web_location": 333.999}
        return await self.get("/x/relation/stat", params)

    async def get_space_navnum(self, up_id: str) -> Dict:
        """
        获取UP主空间导航栏数据

        Args:
            up_id: UP主ID

        Returns:

        """
        params = {"mid": up_id, "platform": "web", "web_location": 333.999}
        return await self.get("/x/space/navnum", params)

    async def get_creator_info(self, creator_id: str) -> Optional[BilibiliUpInfo]:
        """
        Get creator info

        Args:
            creator_id (str): 创作者ID

        Returns:
            BilibiliUpInfo: 创作者信息
        """
        up_info, relation_state, space_navnum = await asyncio.gather(
            self.get_up_info(creator_id),
            self.get_relation_state(creator_id),
            self.get_space_navnum(creator_id),
        )

        # 合并数据
        user_data = {
            **up_info,
            "follower": relation_state.get("follower"),
            "following": relation_state.get("following"),
            "archive_count": space_navnum.get("video"),
        }

        return self._extractor.extract_up_info_from_dict(user_data)

    async def get_creator_videos(
        self,
        creator_id: str,
        page_num: int,
        page_size: int = 30,
        order_mode: SearchOrderType = SearchOrderType.LAST_PUBLISH,
    ) -> Dict:
        """
        获取创作者的视频列表
        Args:
            creator_id: 创作者 ID
            page_num:
            page_size:
            order_mode:

        Returns:

        """
        uri = "/x/space/wbi/arc/search"
        post_data = {
            "mid": creator_id,
            "pn": page_num,
            "ps": page_size,
            "order": order_mode.value,
        }
        return await self.get(uri, post_data)

    async def get_all_videos_by_creator(
        self,
        creator_id: str,
        order_mode: SearchOrderType = SearchOrderType.LAST_PUBLISH,
    ) -> List[Dict]:
        """
        获取创作者的所有视频
        Args:
            creator_id: 创作者 ID
            order_mode: 排序方式

        Returns:

        """
        result = []
        page_num = 1
        page_size = 30
        has_more = True
        while has_more:
            utils.logger.info(
                f"[BilibiliClient.get_all_videos_by_creator] Begin get creator videos, page_num: {page_num}"
            )
            videos_res = await self.get_creator_videos(
                creator_id, page_num, page_size, order_mode
            )
            utils.logger.info(
                f"[BilibiliClient.get_all_videos_by_creator] Get creator videos success, page_num: {page_num}, count: {len(videos_res.get('list', {}).get('vlist', []))}"
            )
            video_list = videos_res.get("list", {}).get("vlist", [])
            result.extend(video_list)
            has_more = videos_res.get("page").get("count") > page_num * page_size
            page_num += 1
        return result

    async def get_homefeed_videos(
        self,
        fresh_type: int = 4,
        page_count: int = 12,
        fresh_idx: int = 1,
    ) -> Dict:
        """
        Get homefeed videos

        Args:
            fresh_type: 相关性, 默认为 4, 值越大推荐内容越相关
            page_count: 单页返回的记录条数, 默认为 12
            fresh_idx: 当前翻页号, 默认为 1
        Returns:

        """
        uri = "/x/web-interface/wbi/index/top/feed/rcmd"
        params = {
            "web_location": 1430650,
            "fresh_type": fresh_type,
            "ps": page_count,
            "fresh_idx": fresh_idx,
            "fresh_idx_1h": fresh_idx,
            "brush": fresh_idx,
            "feed_version": "v8",
            "screen": "1265-1294",
            "uniq_id": "1368300403943",
        }
        return await self.get(uri, params)
