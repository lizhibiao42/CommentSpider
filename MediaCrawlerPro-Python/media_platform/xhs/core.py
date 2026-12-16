# -*- coding: utf-8 -*-

import asyncio
from typing import Optional

import config
import constant
from base.base_crawler import AbstractCrawler
from pkg.account_pool.pool import AccountWithIpPoolManager
from repo.checkpoint import create_checkpoint_manager
from repo.checkpoint.checkpoint_store import CheckpointRepoManager
from pkg.proxy.proxy_ip_pool import ProxyIpPool, create_ip_pool
from pkg.tools import utils
from var import crawler_type_var

from .client import XiaoHongShuClient
from .handlers import (
    SearchHandler,
    DetailHandler,
    CreatorHandler,
    HomefeedHandler,
    HotSearchHandler,
)
from .processors import NoteProcessor, CommentProcessor


class XiaoHongShuCrawler(AbstractCrawler):
    def __init__(self) -> None:
        self.xhs_client = XiaoHongShuClient()
        self.checkpoint_manager: CheckpointRepoManager = create_checkpoint_manager()

        # 限制并发数
        self.crawler_note_task_semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY_NUM)
        self.crawler_note_comment_semaphore = asyncio.Semaphore(
            config.MAX_CONCURRENCY_NUM
        )

        # 初始化帖子处理器，评论处理器
        self.note_processor = NoteProcessor(
            self.xhs_client,
            self.checkpoint_manager,
            self.crawler_note_task_semaphore
        )
        self.comment_processor = CommentProcessor(
            self.xhs_client,
            self.checkpoint_manager,
            self.crawler_note_comment_semaphore
        )

        # 初始化搜索、详情、创作者、首页推荐流处理器
        self.search_handler = SearchHandler(
            self.xhs_client,
            self.checkpoint_manager,
            self.note_processor,
            self.comment_processor
        )
        self.detail_handler = DetailHandler(
            self.xhs_client,
            self.checkpoint_manager,
            self.note_processor,
            self.comment_processor
        )
        self.creator_handler = CreatorHandler(
            self.xhs_client,
            self.checkpoint_manager,
            self.note_processor,
            self.comment_processor
        )
        self.homefeed_handler = HomefeedHandler(
            self.xhs_client,
            self.checkpoint_manager,
            self.note_processor,
            self.comment_processor
        )
        self.hot_search_handler = HotSearchHandler(
            self.xhs_client,
            self.checkpoint_manager,
            self.note_processor,
            self.comment_processor
        )

    async def async_initialize(self):
        """
        Asynchronous Initialization
        Returns:

        """
        utils.logger.info(
            "[XiaoHongShuCrawler.async_initialize] Begin async initialize"
        )

        # 账号池和IP池的初始化
        proxy_ip_pool: Optional[ProxyIpPool] = None
        if config.ENABLE_IP_PROXY:
            # xhs对代理验证还行，可以选择长时长的IP，比如30分钟一个IP
            # 快代理：私密代理->按IP付费->专业版->IP有效时长为30分钟, 购买地址：https://www.kuaidaili.com/?ref=ldwkjqipvz6c
            proxy_ip_pool = await create_ip_pool(
                config.IP_PROXY_POOL_COUNT, enable_validate_ip=True
            )

        # 初始化账号池
        account_with_ip_pool = AccountWithIpPoolManager(
            platform_name=constant.XHS_PLATFORM_NAME,
            account_save_type=config.ACCOUNT_POOL_SAVE_TYPE,
            proxy_ip_pool=proxy_ip_pool,
        )
        await account_with_ip_pool.async_initialize()

        self.xhs_client.account_with_ip_pool = account_with_ip_pool
        await self.xhs_client.update_account_info()

        # 设置爬虫类型
        crawler_type_var.set(config.CRAWLER_TYPE)

    async def start(self) -> None:
        """
        Start the crawler
        Returns:

        """
        if config.CRAWLER_TYPE == constant.CRALER_TYPE_SEARCH:
            # Search for notes and retrieve their comment information.
            await self.search_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_DETAIL:
            # Get the information and comments of the specified post
            await self.detail_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_CREATOR:
            # Get the information and comments of the specified creator
            await self.creator_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_HOMEFEED:
            # Get the information and comments of the specified creator
            await self.homefeed_handler.handle()
        elif config.CRAWLER_TYPE == constant.CRALER_TYPE_HOT_SEARCH:
            await self.hot_search_handler.handle()
        else:
            raise NotImplementedError(
                f"[XiaoHongShuCrawler.start] Not support crawler type: {config.CRAWLER_TYPE}"
            )

        utils.logger.info("[XiaoHongShuCrawler.start] Xhs Crawler finished ...")
