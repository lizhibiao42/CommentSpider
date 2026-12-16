# -*- coding: utf-8 -*-
from typing import Dict

from async_db import AbstractAsyncDB
from var import media_crawler_db_var


async def query_creator_by_hash(creator_hash: str) -> Dict:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    row = await db.get_first(
        "SELECT * FROM reddit_creator WHERE creator_hash = %s", creator_hash
    )
    return row or {}


async def add_creator(item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.item_to_table("reddit_creator", item)


async def update_creator(creator_hash: str, item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.update_table(
        "reddit_creator", item, "creator_hash", creator_hash
    )


async def query_post_by_id(post_id: str) -> Dict:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    row = await db.get_first("SELECT * FROM reddit_post WHERE post_id = %s", post_id)
    return row or {}


async def add_post(item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.item_to_table("reddit_post", item)


async def update_post(post_id: str, item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.update_table("reddit_post", item, "post_id", post_id)


async def query_comment_by_id(comment_id: str) -> Dict:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    row = await db.get_first(
        "SELECT * FROM reddit_comment WHERE comment_id = %s", comment_id
    )
    return row or {}


async def add_comment(item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.item_to_table("reddit_comment", item)


async def update_comment(comment_id: str, item: Dict) -> int:
    db: AbstractAsyncDB = media_crawler_db_var.get()
    return await db.update_table("reddit_comment", item, "comment_id", comment_id)
