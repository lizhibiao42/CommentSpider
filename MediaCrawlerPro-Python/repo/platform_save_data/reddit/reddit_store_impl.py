# -*- coding: utf-8 -*-
import asyncio
import csv
import json
import os
import pathlib
from typing import Dict

import aiofiles

from base.base_crawler import AbstractStore
from pkg.tools import utils
from pkg.tools.user_privacy import sanitize_user_item
from var import crawler_type_var


class RedditCsvStoreImplement(AbstractStore):
    store_path = "data/reddit"

    def _file_name(self, store_type: str) -> str:
        return f"{self.store_path}/{crawler_type_var.get()}_{store_type}_{utils.get_current_date()}.csv"

    async def _save(self, item: Dict, store_type: str) -> None:
        item = sanitize_user_item(item)
        pathlib.Path(self.store_path).mkdir(parents=True, exist_ok=True)
        file_name = self._file_name(store_type)
        async with aiofiles.open(
            file_name, mode="a+", encoding="utf-8-sig", newline=""
        ) as file:
            writer = csv.writer(file)
            if await file.tell() == 0:
                await writer.writerow(item.keys())
            await writer.writerow(item.values())

    async def store_content(self, content_item: Dict) -> None:
        await self._save(content_item, "contents")

    async def store_comment(self, comment_item: Dict) -> None:
        await self._save(comment_item, "comments")

    async def store_creator(self, creator: Dict) -> None:
        await self._save(creator, "creators")


class RedditDbStoreImplement(AbstractStore):
    async def store_content(self, content_item: Dict) -> None:
        from .reddit_store_sql import add_post, query_post_by_id, update_post

        post_id = content_item.get("post_id", "")
        if not await query_post_by_id(post_id):
            content_item["add_ts"] = utils.get_current_timestamp()
            await add_post(content_item)
        else:
            content_item.pop("add_ts", None)
            if not content_item.get("source_keyword"):
                content_item.pop("source_keyword", None)
            await update_post(post_id, content_item)

    async def store_comment(self, comment_item: Dict) -> None:
        from .reddit_store_sql import (
            add_comment,
            query_comment_by_id,
            update_comment,
        )

        comment_id = comment_item.get("comment_id", "")
        if not await query_comment_by_id(comment_id):
            comment_item["add_ts"] = utils.get_current_timestamp()
            await add_comment(comment_item)
        else:
            comment_item.pop("add_ts", None)
            await update_comment(comment_id, comment_item)

    async def store_creator(self, creator: Dict) -> None:
        from .reddit_store_sql import (
            add_creator,
            query_creator_by_hash,
            update_creator,
        )

        creator_hash = creator.get("creator_hash", "")
        if not await query_creator_by_hash(creator_hash):
            creator["add_ts"] = utils.get_current_timestamp()
            await add_creator(creator)
        else:
            creator.pop("add_ts", None)
            await update_creator(creator_hash, creator)


class RedditJsonStoreImplement(AbstractStore):
    store_path = "data/reddit/json"
    lock = asyncio.Lock()

    def _file_name(self, store_type: str) -> str:
        return f"{self.store_path}/{crawler_type_var.get()}_{store_type}_{utils.get_current_date()}.json"

    async def _save(self, item: Dict, store_type: str) -> None:
        item = sanitize_user_item(item)
        pathlib.Path(self.store_path).mkdir(parents=True, exist_ok=True)
        file_name = self._file_name(store_type)
        async with self.lock:
            saved = []
            if os.path.exists(file_name):
                async with aiofiles.open(file_name, "r", encoding="utf-8") as file:
                    saved = json.loads(await file.read())
            saved.append(item)
            async with aiofiles.open(file_name, "w", encoding="utf-8") as file:
                await file.write(json.dumps(saved, ensure_ascii=False))

    async def store_content(self, content_item: Dict) -> None:
        await self._save(content_item, "contents")

    async def store_comment(self, comment_item: Dict) -> None:
        await self._save(comment_item, "comments")

    async def store_creator(self, creator: Dict) -> None:
        await self._save(creator, "creators")
