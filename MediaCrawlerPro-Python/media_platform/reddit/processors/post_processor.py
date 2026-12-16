from typing import Dict, List, Optional

from model.m_reddit import RedditPost
from repo.platform_save_data import reddit as reddit_store


class PostProcessor:
    def __init__(self, checkpoint_manager) -> None:
        self.checkpoint_manager = checkpoint_manager

    async def batch_save_posts(
        self,
        posts: List[RedditPost],
        checkpoint_id: str,
        source_keyword: str,
        extra_params_info: Optional[Dict] = None,
    ) -> List[str]:
        post_ids: List[str] = []
        for post in posts:
            if not post.post_id:
                continue
            post_ids.append(post.post_id)
            extra = dict(extra_params_info or {})
            if source_keyword:
                extra["source_keywords"] = [source_keyword]
            checkpoint_post = (
                await self.checkpoint_manager.get_note_info_from_checkpont(
                    checkpoint_id, post.post_id
                )
            )
            if checkpoint_post:
                extra = dict(checkpoint_post.extra_params_info or {})
                if extra_params_info:
                    extra.update(extra_params_info)
                if source_keyword:
                    source_keywords = list(extra.get("source_keywords") or [])
                    if source_keyword not in source_keywords:
                        source_keywords.append(source_keyword)
                    extra["source_keywords"] = source_keywords
                await self.checkpoint_manager.update_note_to_checkpoint(
                    checkpoint_id=checkpoint_id,
                    note_id=post.post_id,
                    is_success_crawled=checkpoint_post.is_success_crawled,
                    is_success_crawled_comments=checkpoint_post.is_success_crawled_comments,
                    current_note_comment_cursor=checkpoint_post.current_note_comment_cursor,
                    extra_params_info=extra,
                )
                if checkpoint_post.is_success_crawled:
                    continue
            else:
                await self.checkpoint_manager.add_note_to_checkpoint(
                    checkpoint_id=checkpoint_id,
                    note_id=post.post_id,
                    extra_params_info=extra,
                )

            await reddit_store.update_reddit_post(post)
            await self.checkpoint_manager.update_note_to_checkpoint(
                checkpoint_id=checkpoint_id,
                note_id=post.post_id,
                is_success_crawled=True,
                is_success_crawled_comments=False,
                current_note_comment_cursor=None,
                extra_params_info=extra,
            )
        return post_ids
