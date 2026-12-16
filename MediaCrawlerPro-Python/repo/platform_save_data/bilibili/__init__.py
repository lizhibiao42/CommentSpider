# -*- coding: utf-8 -*-
from typing import List

import config
from model.m_bilibili import BilibiliVideo, BilibiliComment, BilibiliUpInfo, CreatorQueryResponse
from var import source_keyword_var

from .bilibili_store_impl import *


class BiliStoreFactory:
    STORES = {
        "csv": BiliCsvStoreImplement,
        "db": BiliDbStoreImplement,
        "json": BiliJsonStoreImplement,
    }

    @staticmethod
    def create_store() -> AbstractStore:
        store_class = BiliStoreFactory.STORES.get(config.SAVE_DATA_OPTION)
        if not store_class:
            raise ValueError(
                "[BiliStoreFactory.create_store] Invalid save option only supported csv or db or json ..."
            )
        return store_class()


async def update_bilibili_creator(creator_info: CreatorQueryResponse):
    return


async def update_bilibili_up_info(up_info: BilibiliUpInfo):
    return


async def update_bilibili_video(video_item: BilibiliVideo):
    utils.logger.info(
        f"[store.bilibili.update_bilibili_video] bilibili bvid: {video_item.bvid}, title:{video_item.title[:100]}"
    )

    save_content_item = video_item.model_dump()
    save_content_item["last_modify_ts"] = utils.get_current_timestamp()
    await BiliStoreFactory.create_store().store_content(content_item=save_content_item)


async def update_up_info(up_info: BilibiliUpInfo):
    return


async def batch_update_bilibili_video_comments(video_id: str, comments: List[BilibiliComment]):
    if not comments:
        return
    for comment_item in comments:
        await update_bilibili_video_comment(comment_item)


async def update_bilibili_video_comment(comment_item: BilibiliComment):
    utils.logger.info(
        f"[store.bilibili.update_bilibili_video_comment] Bilibili video comment: {comment_item.comment_id}, content: {comment_item.content[:100]}"
    )

    save_comment_item = comment_item.model_dump()
    save_comment_item["last_modify_ts"] = utils.get_current_timestamp()
    await BiliStoreFactory.create_store().store_comment(comment_item=save_comment_item)
