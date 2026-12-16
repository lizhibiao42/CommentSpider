import asyncio
from typing import Optional

import config
import constant
from base.base_crawler import AbstractCrawler
from pkg.account_pool.pool import AccountWithIpPoolManager
from pkg.proxy.proxy_ip_pool import ProxyIpPool, create_ip_pool
from pkg.tools import utils
from repo.checkpoint import create_checkpoint_manager
from var import crawler_type_var

from .client import RedditClient
from .handlers import CreatorHandler, DetailHandler, SearchHandler
from .processors import CommentProcessor, PostProcessor


class RedditCrawler(AbstractCrawler):
    def __init__(self) -> None:
        self.reddit_client = RedditClient()
        self.checkpoint_manager = create_checkpoint_manager()
        self.comment_semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY_NUM)
        self.post_processor = PostProcessor(self.checkpoint_manager)
        self.comment_processor = CommentProcessor(
            self.reddit_client,
            self.checkpoint_manager,
            self.comment_semaphore,
        )
        self.search_handler = SearchHandler(
            self.reddit_client,
            self.checkpoint_manager,
            self.post_processor,
            self.comment_processor,
        )
        self.detail_handler = DetailHandler(
            self.reddit_client,
            self.checkpoint_manager,
            self.post_processor,
            self.comment_processor,
        )
        self.creator_handler = CreatorHandler(
            self.reddit_client,
            self.checkpoint_manager,
            self.post_processor,
            self.comment_processor,
        )

    async def async_initialize(self) -> None:
        proxy_ip_pool: Optional[ProxyIpPool] = None
        if config.ENABLE_IP_PROXY:
            proxy_ip_pool = await create_ip_pool(
                config.IP_PROXY_POOL_COUNT, enable_validate_ip=True
            )

        account_pool = AccountWithIpPoolManager(
            platform_name=constant.REDDIT_PLATFORM_NAME,
            account_save_type=config.ACCOUNT_POOL_SAVE_TYPE,
            proxy_ip_pool=proxy_ip_pool,
        )
        await account_pool.async_initialize()
        self.reddit_client.account_with_ip_pool = account_pool
        await self.reddit_client.update_account_info()
        crawler_type_var.set(config.CRAWLER_TYPE)

    async def start(self) -> None:
        if config.CRAWLER_TYPE == constant.CRALER_TYPE_SEARCH:
            await self.search_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_DETAIL:
            await self.detail_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_CREATOR:
            await self.creator_handler.handle()
        else:
            raise NotImplementedError(
                f"Reddit 不支持 crawler type: {config.CRAWLER_TYPE}"
            )
        utils.logger.info("[RedditCrawler] Reddit crawler finished")
