from typing import Any, Dict, List, Optional, Tuple

import httpx

import config
from model.m_reddit import RedditComment, RedditCreator, RedditPost
from pkg.account_pool import AccountWithIpModel
from pkg.account_pool.pool import AccountWithIpPoolManager
from pkg.proxy.proxy_ip_pool import ProxyIpPool
from .exception import DataFetchError
from .extractor import RedditExtractor


REDDIT_BASE_URL = "https://www.reddit.com"
REDDIT_MAX_SEARCH_PAGE_SIZE = 100
REDDIT_MAX_COMMENT_PAGE_SIZE = 500
REDDIT_MORE_CHILDREN_BATCH_SIZE = 100


class RedditClient:
    """使用 Reddit Web JSON Listing 接口的异步客户端。"""

    account_info: AccountWithIpModel

    def __init__(
        self,
        timeout: int = 20,
        user_agent: Optional[str] = None,
        account_with_ip_pool: Optional[AccountWithIpPoolManager] = None,
    ) -> None:
        self.timeout = timeout
        self._user_agent = user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        self.account_with_ip_pool = account_with_ip_pool
        self._extractor = RedditExtractor()

    @property
    def headers(self) -> Dict[str, str]:
        return {
            "Accept": "application/json, text/plain, */*",
            "Cookie": self.account_info.account.cookies,
            "Referer": f"{REDDIT_BASE_URL}/",
            "User-Agent": self._user_agent,
        }

    @property
    def _proxies(self) -> Optional[str]:
        return (
            self.account_info.ip_info.format_httpx_proxy()
            if self.account_info.ip_info
            else None
        )

    async def check_ip_expired(self) -> None:
        if (
            config.ENABLE_IP_PROXY
            and self.account_info.ip_info
            and self.account_info.ip_info.is_expired
        ):
            await self.account_with_ip_pool.mark_ip_invalid(self.account_info.ip_info)
            proxy_pool = self.account_with_ip_pool.proxy_ip_pool
            if not isinstance(proxy_pool, ProxyIpPool):
                raise DataFetchError("Reddit 代理池未初始化")
            self.account_info.ip_info = await proxy_pool.get_proxy()

    async def update_account_info(self) -> None:
        if self.account_with_ip_pool is None:
            raise DataFetchError("Reddit 账号池未初始化")
        self.account_info = await self.account_with_ip_pool.get_account_with_ip_info()
        if not await self.pong():
            raise DataFetchError(
                "Reddit Cookie 无效或已过期，请在浏览器登录后通过 CookieBridge 同步"
            )

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        await self.check_ip_expired()
        url = path if path.startswith("http") else f"{REDDIT_BASE_URL}{path}"
        try:
            async with httpx.AsyncClient(
                proxy=self._proxies,
                follow_redirects=True,
                timeout=self.timeout,
            ) as client:
                response = await client.request(
                    method,
                    url,
                    params=params,
                    headers=self.headers,
                )
        except httpx.HTTPError as exc:
            raise DataFetchError(f"Reddit 请求失败: {exc}") from exc

        if response.status_code == 429:
            retry_after = response.headers.get("retry-after", "unknown")
            raise DataFetchError(f"Reddit 请求触发限流，retry-after={retry_after}")
        if response.status_code in {401, 403}:
            raise DataFetchError(
                f"Reddit 返回 {response.status_code}，请检查 Cookie 是否有效"
            )
        try:
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise DataFetchError(
                f"Reddit 返回非预期响应: status={response.status_code}"
            ) from exc

    async def pong(self) -> bool:
        try:
            payload = await self.request("GET", "/api/me.json", params={"raw_json": 1})
        except DataFetchError:
            return False
        return bool(
            isinstance(payload, dict)
            and payload.get("kind") == "t2"
            and payload.get("data", {}).get("id")
        )

    async def search_posts(
        self,
        keyword: str,
        *,
        after: Optional[str] = None,
        limit: int = REDDIT_MAX_SEARCH_PAGE_SIZE,
    ) -> Tuple[List[RedditPost], Optional[str]]:
        params: Dict[str, Any] = {
            "q": keyword,
            "type": "link",
            "sort": "relevance",
            "limit": max(1, min(limit, REDDIT_MAX_SEARCH_PAGE_SIZE)),
            "raw_json": 1,
        }
        if after:
            params["after"] = after

        payload = await self.request("GET", "/search.json", params=params)
        listing = payload.get("data", {}) if isinstance(payload, dict) else {}
        posts: List[RedditPost] = []
        for child in listing.get("children", []):
            if child.get("kind") != "t3":
                continue
            post = self._extractor.extract_post(child.get("data", {}), keyword)
            if post:
                posts.append(post)
        return posts, listing.get("after")

    async def get_post(self, post_id: str) -> RedditPost:
        payload = await self.request(
            "GET",
            f"/by_id/t3_{post_id}.json",
            params={"raw_json": 1},
        )
        children = (
            payload.get("data", {}).get("children", [])
            if isinstance(payload, dict)
            else []
        )
        for child in children:
            if child.get("kind") != "t3":
                continue
            post = self._extractor.extract_post(child.get("data", {}), "")
            if post:
                return post
        raise DataFetchError(f"Reddit 帖子不存在或响应结构异常: post_id={post_id}")

    async def get_creator(self, creator_name: str) -> RedditCreator:
        payload = await self.request(
            "GET",
            f"/user/{creator_name}/about.json",
            params={"raw_json": 1},
        )
        if not isinstance(payload, dict) or payload.get("kind") != "t2":
            raise DataFetchError(
                f"Reddit 创作者不存在或响应结构异常: creator={creator_name}"
            )
        creator = self._extractor.extract_creator(payload.get("data", {}))
        if not creator:
            raise DataFetchError(
                f"Reddit 创作者数据缺少必要字段: creator={creator_name}"
            )
        return creator

    async def get_creator_posts(
        self,
        creator_name: str,
        *,
        after: Optional[str] = None,
        limit: int = REDDIT_MAX_SEARCH_PAGE_SIZE,
    ) -> Tuple[List[RedditPost], Optional[str]]:
        params: Dict[str, Any] = {
            "sort": "new",
            "limit": max(1, min(limit, REDDIT_MAX_SEARCH_PAGE_SIZE)),
            "raw_json": 1,
        }
        if after:
            params["after"] = after
        payload = await self.request(
            "GET",
            f"/user/{creator_name}/submitted.json",
            params=params,
        )
        listing = payload.get("data", {}) if isinstance(payload, dict) else {}
        posts: List[RedditPost] = []
        for child in listing.get("children", []):
            if child.get("kind") != "t3":
                continue
            post = self._extractor.extract_post(child.get("data", {}), "")
            if post:
                posts.append(post)
        return posts, listing.get("after")

    async def get_post_comments(
        self,
        post_id: str,
        *,
        limit: int = REDDIT_MAX_COMMENT_PAGE_SIZE,
    ) -> Tuple[List[RedditComment], List[str]]:
        payload = await self.request(
            "GET",
            f"/comments/{post_id}.json",
            params={
                "depth": 1,
                "limit": max(1, min(limit, REDDIT_MAX_COMMENT_PAGE_SIZE)),
                "sort": "top",
                "raw_json": 1,
            },
        )
        if not isinstance(payload, list) or len(payload) < 2:
            raise DataFetchError(f"Reddit 评论响应结构异常: post_id={post_id}")

        comments, pending_ids = self._extract_comment_listing(
            post_id, payload[1].get("data", {}).get("children", [])
        )
        return comments, pending_ids

    async def get_more_comments(
        self,
        post_id: str,
        child_ids: List[str],
    ) -> List[RedditComment]:
        requested_ids = child_ids[:REDDIT_MORE_CHILDREN_BATCH_SIZE]
        if not requested_ids:
            return []
        payload = await self.request(
            "GET",
            "/api/morechildren.json",
            params={
                "api_type": "json",
                "link_id": f"t3_{post_id}",
                "children": ",".join(requested_ids),
                "sort": "top",
                "raw_json": 1,
            },
        )
        things = (
            payload.get("json", {}).get("data", {}).get("things", [])
            if isinstance(payload, dict)
            else []
        )
        comments, _ = self._extract_comment_listing(post_id, things)
        return comments

    def _extract_comment_listing(
        self,
        post_id: str,
        children: List[Dict[str, Any]],
    ) -> Tuple[List[RedditComment], List[str]]:
        comments: List[RedditComment] = []
        pending_ids: List[str] = []
        for child in children:
            kind = child.get("kind")
            data = child.get("data", {})
            if kind == "t1":
                comment = self._extractor.extract_comment(post_id, data)
                if comment:
                    comments.append(comment)
            elif kind == "more" and data.get("parent_id") == f"t3_{post_id}":
                pending_ids.extend(
                    str(item) for item in data.get("children", []) if item
                )
        return comments, pending_ids
