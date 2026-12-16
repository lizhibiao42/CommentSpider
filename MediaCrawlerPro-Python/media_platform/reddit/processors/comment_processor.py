import asyncio
import json
from typing import Dict, List

import config
from pkg.tools import utils
from repo.platform_save_data import reddit as reddit_store

from ..client import REDDIT_MAX_COMMENT_PAGE_SIZE, REDDIT_MORE_CHILDREN_BATCH_SIZE


class CommentProcessor:
    def __init__(self, reddit_client, checkpoint_manager, semaphore) -> None:
        self.reddit_client = reddit_client
        self.checkpoint_manager = checkpoint_manager
        self.semaphore = semaphore

    async def batch_get_post_comments(
        self, post_ids: List[str], checkpoint_id: str
    ) -> None:
        if not config.ENABLE_GET_COMMENTS:
            return

        tasks = []
        for post_id in post_ids:
            if await self.checkpoint_manager.check_note_comments_is_crawled_in_checkpoint(
                checkpoint_id, post_id
            ):
                continue
            tasks.append(
                asyncio.create_task(
                    self.get_post_comments(post_id, checkpoint_id), name=post_id
                )
            )
        if tasks:
            await asyncio.gather(*tasks)

    @staticmethod
    def _decode_cursor(raw_cursor: str) -> Dict:
        if not raw_cursor:
            return {}
        try:
            state = json.loads(raw_cursor)
            if not isinstance(state, dict) or not isinstance(
                state.get("pending_ids"), list
            ):
                return {}
            saved_count = max(0, int(state.get("saved_count", 0)))
        except (TypeError, ValueError, json.JSONDecodeError):
            return {}
        return {
            "pending_ids": [str(item) for item in state["pending_ids"] if item],
            "saved_count": saved_count,
        }

    @staticmethod
    def _encode_cursor(pending_ids: List[str], saved_count: int) -> str:
        return json.dumps(
            {"pending_ids": pending_ids, "saved_count": saved_count},
            separators=(",", ":"),
        )

    async def _save_state(
        self,
        checkpoint_id: str,
        post_id: str,
        pending_ids: List[str],
        saved_count: int,
        completed: bool,
    ) -> None:
        await self.checkpoint_manager.update_note_comment_cursor(
            checkpoint_id=checkpoint_id,
            note_id=post_id,
            comment_cursor=(
                "" if completed else self._encode_cursor(pending_ids, saved_count)
            ),
            is_success_crawled_comments=completed,
        )

    async def get_post_comments(self, post_id: str, checkpoint_id: str) -> None:
        async with self.semaphore:
            max_comments = config.PER_NOTE_MAX_COMMENTS_COUNT
            raw_cursor = await self.checkpoint_manager.get_note_comment_cursor(
                checkpoint_id, post_id
            )
            state = self._decode_cursor(raw_cursor)
            pending_ids = state.get("pending_ids", [])
            saved_count = state.get("saved_count", 0)

            if not state:
                initial_limit = (
                    REDDIT_MAX_COMMENT_PAGE_SIZE
                    if max_comments == 0
                    else min(max_comments, REDDIT_MAX_COMMENT_PAGE_SIZE)
                )
                comments, pending_ids = await self.reddit_client.get_post_comments(
                    post_id, limit=initial_limit
                )
                if max_comments:
                    comments = comments[:max_comments]
                await reddit_store.batch_update_reddit_comments(post_id, comments)
                saved_count = len(comments)
                completed = (
                    max_comments > 0 and saved_count >= max_comments
                ) or not pending_ids
                await self._save_state(
                    checkpoint_id,
                    post_id,
                    pending_ids,
                    saved_count,
                    completed,
                )
                if completed:
                    return

            while pending_ids and (max_comments == 0 or saved_count < max_comments):
                remaining = (
                    REDDIT_MORE_CHILDREN_BATCH_SIZE
                    if max_comments == 0
                    else max_comments - saved_count
                )
                batch_size = min(REDDIT_MORE_CHILDREN_BATCH_SIZE, remaining)
                requested_ids = pending_ids[:batch_size]
                comments = await self.reddit_client.get_more_comments(
                    post_id, requested_ids
                )
                if max_comments:
                    comments = comments[: max_comments - saved_count]
                await reddit_store.batch_update_reddit_comments(post_id, comments)
                saved_count += len(comments)
                pending_ids = pending_ids[len(requested_ids) :]
                completed = (
                    max_comments > 0 and saved_count >= max_comments
                ) or not pending_ids
                await self._save_state(
                    checkpoint_id,
                    post_id,
                    pending_ids,
                    saved_count,
                    completed,
                )
                if not completed:
                    await asyncio.sleep(config.CRAWLER_TIME_SLEEP)

            utils.logger.info(
                f"[RedditCommentProcessor] post_id={post_id}, saved_comments={saved_count}"
            )
