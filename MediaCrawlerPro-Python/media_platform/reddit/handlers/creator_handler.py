import asyncio
import json
from typing import Dict, List, Optional

import config
import constant
from model.m_checkpoint import Checkpoint
from pkg.tools import utils
from repo.platform_save_data import reddit as reddit_store

from ..parser import parse_creator_name


class CreatorHandler:
    def __init__(
        self,
        reddit_client,
        checkpoint_manager,
        post_processor,
        comment_processor,
    ) -> None:
        self.reddit_client = reddit_client
        self.checkpoint_manager = checkpoint_manager
        self.post_processor = post_processor
        self.comment_processor = comment_processor

    @staticmethod
    def _creator_names() -> List[str]:
        result: List[str] = []
        for value in config.REDDIT_CREATOR_LIST:
            creator_name = parse_creator_name(value)
            if creator_name not in result:
                result.append(creator_name)
        if not result:
            raise ValueError(
                "Reddit creator 模式需要通过 --urls 指定用户名或主页 URL"
            )
        return result

    @staticmethod
    def _decode_state(raw_state: str) -> Dict:
        if not raw_state:
            return {"creator_index": 0, "after": None}
        try:
            state = json.loads(raw_state)
            if not isinstance(state, dict):
                return {"creator_index": 0, "after": None}
            creator_index = max(0, int(state.get("creator_index", 0)))
        except (TypeError, ValueError, json.JSONDecodeError):
            return {"creator_index": 0, "after": None}
        return {
            "creator_index": creator_index,
            "after": str(state["after"]) if state.get("after") else None,
        }

    @staticmethod
    def _encode_state(creator_index: int, after: Optional[str]) -> str:
        return json.dumps(
            {"creator_index": creator_index, "after": after},
            separators=(",", ":"),
        )

    @staticmethod
    def _count_creator_posts(checkpoint: Checkpoint, creator_hash: str) -> int:
        return sum(
            1
            for note in checkpoint.crawled_note_list or []
            if note.is_success_crawled
            and (note.extra_params_info or {}).get("creator_hash") == creator_hash
        )

    async def _load_or_create_checkpoint(self) -> Checkpoint:
        checkpoint = None
        if config.ENABLE_CHECKPOINT:
            latest = await self.checkpoint_manager.load_checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_CREATOR,
                checkpoint_id=config.SPECIFIED_CHECKPOINT_ID,
            )
            if latest and not latest.is_completed:
                checkpoint = latest
                utils.logger.info(
                    f"[RedditCreatorHandler] resume checkpoint={latest.id}, "
                    f"state={latest.current_creator_page or ''}"
                )
        if checkpoint is None:
            checkpoint = Checkpoint(
                platform=constant.REDDIT_PLATFORM_NAME,
                mode=constant.CRALER_TYPE_CREATOR,
                current_creator_page=self._encode_state(0, None),
            )
            checkpoint = await self.checkpoint_manager.save_checkpoint(checkpoint)
        return checkpoint

    async def _update_state(
        self, checkpoint_id: str, creator_index: int, after: Optional[str]
    ) -> Checkpoint:
        checkpoint = await self.checkpoint_manager.load_checkpoint_by_id(checkpoint_id)
        if checkpoint is None:
            raise RuntimeError("Reddit creator checkpoint 丢失")
        checkpoint.current_creator_page = self._encode_state(creator_index, after)
        return await self.checkpoint_manager.update_checkpoint(checkpoint)

    async def handle(self) -> None:
        creator_names = self._creator_names()
        checkpoint = await self._load_or_create_checkpoint()
        state = self._decode_state(checkpoint.current_creator_page or "")
        start_index = min(state["creator_index"], len(creator_names))

        for creator_index in range(start_index, len(creator_names)):
            creator_name = creator_names[creator_index]
            creator = await self.reddit_client.get_creator(creator_name)
            await reddit_store.update_reddit_creator(creator)

            checkpoint = await self.checkpoint_manager.load_checkpoint_by_id(
                checkpoint.id
            )
            if checkpoint is None:
                raise RuntimeError("Reddit creator checkpoint 丢失")
            is_resumed_creator = creator_index == state["creator_index"]
            after = state["after"] if is_resumed_creator else None
            saved_count = self._count_creator_posts(
                checkpoint, creator.creator_hash
            )

            while saved_count < config.CRAWLER_MAX_NOTES_COUNT:
                remaining = config.CRAWLER_MAX_NOTES_COUNT - saved_count
                utils.logger.info(
                    f"[RedditCreatorHandler] creator_index={creator_index}, "
                    f"saved={saved_count}, remaining={remaining}, after={after or ''}"
                )
                posts, next_after = await self.reddit_client.get_creator_posts(
                    creator_name,
                    after=after,
                    limit=remaining,
                )
                if not posts:
                    break

                post_ids = await self.post_processor.batch_save_posts(
                    posts,
                    checkpoint.id,
                    source_keyword="",
                    extra_params_info={
                        "source_mode": constant.CRALER_TYPE_CREATOR,
                        "creator_hash": creator.creator_hash,
                    },
                )
                await self.comment_processor.batch_get_post_comments(
                    post_ids, checkpoint.id
                )

                checkpoint = await self.checkpoint_manager.load_checkpoint_by_id(
                    checkpoint.id
                )
                if checkpoint is None:
                    raise RuntimeError("Reddit creator checkpoint 丢失")
                saved_count = self._count_creator_posts(
                    checkpoint, creator.creator_hash
                )
                after = next_after
                checkpoint = await self._update_state(
                    checkpoint.id, creator_index, after
                )
                if saved_count >= config.CRAWLER_MAX_NOTES_COUNT or not after:
                    break
                await asyncio.sleep(config.CRAWLER_TIME_SLEEP)

            checkpoint = await self._update_state(
                checkpoint.id, creator_index + 1, None
            )

        checkpoint.is_completed = True
        checkpoint.current_creator_page = ""
        await self.checkpoint_manager.update_checkpoint(checkpoint)
        utils.logger.info("[RedditCreatorHandler] Reddit creator crawl finished")
