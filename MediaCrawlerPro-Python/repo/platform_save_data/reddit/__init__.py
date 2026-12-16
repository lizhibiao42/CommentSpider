# -*- coding: utf-8 -*-
from typing import List

import config
from base.base_crawler import AbstractStore
from model.m_reddit import RedditComment, RedditCreator, RedditPost
from pkg.tools import utils

from .reddit_store_impl import (
    RedditCsvStoreImplement,
    RedditDbStoreImplement,
    RedditJsonStoreImplement,
)


class RedditStoreFactory:
    STORES = {
        "csv": RedditCsvStoreImplement,
        "db": RedditDbStoreImplement,
        "json": RedditJsonStoreImplement,
    }

    @staticmethod
    def create_store() -> AbstractStore:
        store_class = RedditStoreFactory.STORES.get(config.SAVE_DATA_OPTION)
        if not store_class:
            raise ValueError("Reddit 存储仅支持 csv、db 或 json")
        return store_class()


async def update_reddit_post(post: RedditPost) -> None:
    utils.logger.info(
        f"[reddit_store.update_reddit_post] post_id={post.post_id}, title={post.title[:24]}"
    )
    item = post.model_dump()
    item["last_modify_ts"] = utils.get_current_timestamp()
    await RedditStoreFactory.create_store().store_content(item)


async def update_reddit_creator(creator: RedditCreator) -> None:
    utils.logger.info(
        f"[reddit_store.update_reddit_creator] creator_hash={creator.creator_hash}"
    )
    item = creator.model_dump()
    item["last_modify_ts"] = utils.get_current_timestamp()
    await RedditStoreFactory.create_store().store_creator(item)


async def batch_update_reddit_comments(
    post_id: str, comments: List[RedditComment]
) -> None:
    for comment in comments:
        utils.logger.info(
            f"[reddit_store.update_reddit_comment] post_id={post_id}, comment_id={comment.comment_id}"
        )
        item = comment.model_dump()
        item["last_modify_ts"] = utils.get_current_timestamp()
        await RedditStoreFactory.create_store().store_comment(item)
