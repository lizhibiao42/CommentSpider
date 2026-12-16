# -*- coding: utf-8 -*-
import asyncio
import json

import config
import constant
from media_platform.reddit.client import RedditClient
from media_platform.reddit.handlers.search_handler import SearchHandler
from media_platform.reddit.handlers.creator_handler import CreatorHandler
from media_platform.reddit.handlers.detail_handler import DetailHandler
from media_platform.reddit.parser import parse_creator_name, parse_post_id
from media_platform.reddit.processors.comment_processor import CommentProcessor
from model.m_checkpoint import Checkpoint, CheckpointNote
from model.m_reddit import RedditComment, RedditCreator, RedditPost
from pkg.tools.user_privacy import anonymize_user_id
from repo.platform_save_data.reddit.reddit_store_impl import (
    RedditDbStoreImplement,
)


class StubRedditClient(RedditClient):
    def __init__(self, responses):
        super().__init__()
        self.responses = list(responses)

    async def request(self, method, path, *, params=None):
        return self.responses.pop(0)


def _comment(comment_id: str, post_id: str = "p1") -> RedditComment:
    return RedditComment(
        comment_id=comment_id,
        post_id=post_id,
        content=f"comment-{comment_id}",
        parent_comment_id=f"t3_{post_id}",
    )


def test_reddit_client_extracts_search_posts_and_cursor():
    client = StubRedditClient(
        [
            {
                "kind": "Listing",
                "data": {
                    "after": "t3_next",
                    "children": [
                        {
                            "kind": "t3",
                            "data": {
                                "id": "abc",
                                "title": "Kimi K3",
                                "author": "alice",
                                "author_fullname": "t2_alice",
                                "created_utc": 1700000000,
                                "permalink": "/r/test/comments/abc/kimi_k3/",
                                "num_comments": 12,
                                "score": 99,
                                "subreddit": "test",
                                "selftext": "body",
                                "is_self": True,
                            },
                        }
                    ],
                },
            }
        ]
    )

    posts, after = asyncio.run(client.search_posts("kimi k3", limit=1))

    assert after == "t3_next"
    assert len(posts) == 1
    assert posts[0].post_id == "abc"
    assert posts[0].source_keyword == "kimi k3"
    assert posts[0].post_type == "self"
    assert posts[0].post_url.endswith("/r/test/comments/abc/kimi_k3/")


def test_reddit_client_keeps_only_top_level_comments_and_more_cursor():
    client = StubRedditClient(
        [
            [
                {"kind": "Listing", "data": {"children": []}},
                {
                    "kind": "Listing",
                    "data": {
                        "children": [
                            {
                                "kind": "t1",
                                "data": {
                                    "id": "top",
                                    "parent_id": "t3_p1",
                                    "body": "top-level",
                                    "author": "alice",
                                },
                            },
                            {
                                "kind": "t1",
                                "data": {
                                    "id": "nested",
                                    "parent_id": "t1_top",
                                    "body": "nested",
                                    "author": "bob",
                                },
                            },
                            {
                                "kind": "more",
                                "data": {
                                    "parent_id": "t3_p1",
                                    "children": ["next1", "next2"],
                                },
                            },
                        ]
                    },
                },
            ]
        ]
    )

    comments, pending_ids = asyncio.run(client.get_post_comments("p1", limit=5))

    assert [comment.comment_id for comment in comments] == ["top"]
    assert pending_ids == ["next1", "next2"]


def test_comment_processor_honors_limit_and_persists_completed_checkpoint(monkeypatch):
    saved_comments = []

    class FakeClient:
        more_calls = []

        async def get_post_comments(self, post_id, *, limit):
            assert limit == 3
            return [_comment("c1"), _comment("c2")], ["c3", "c4"]

        async def get_more_comments(self, post_id, child_ids):
            self.more_calls.append(child_ids)
            return [_comment(comment_id) for comment_id in child_ids]

    class FakeCheckpointManager:
        cursor = ""
        completed = False

        async def get_note_comment_cursor(self, checkpoint_id, post_id):
            return self.cursor

        async def update_note_comment_cursor(
            self,
            checkpoint_id,
            note_id,
            comment_cursor,
            is_success_crawled_comments=False,
        ):
            self.cursor = comment_cursor
            self.completed = is_success_crawled_comments
            return True

    async def fake_store(post_id, comments):
        saved_comments.extend(comments)

    monkeypatch.setattr(config, "PER_NOTE_MAX_COMMENTS_COUNT", 3)
    monkeypatch.setattr(
        "media_platform.reddit.processors.comment_processor.reddit_store.batch_update_reddit_comments",
        fake_store,
    )
    client = FakeClient()
    checkpoint = FakeCheckpointManager()
    processor = CommentProcessor(client, checkpoint, asyncio.Semaphore(1))

    asyncio.run(processor.get_post_comments("p1", "cp1"))

    assert [item.comment_id for item in saved_comments] == ["c1", "c2", "c3"]
    assert client.more_calls == [["c3"]]
    assert checkpoint.cursor == ""
    assert checkpoint.completed is True


def test_comment_processor_resumes_morechildren_cursor(monkeypatch):
    saved_comments = []

    class FakeClient:
        async def get_post_comments(self, post_id, *, limit):
            raise AssertionError("resume must not refetch the initial comment listing")

        async def get_more_comments(self, post_id, child_ids):
            return [_comment(comment_id) for comment_id in child_ids]

    class FakeCheckpointManager:
        cursor = json.dumps({"pending_ids": ["c2", "c3"], "saved_count": 1})
        completed = False

        async def get_note_comment_cursor(self, checkpoint_id, post_id):
            return self.cursor

        async def update_note_comment_cursor(
            self,
            checkpoint_id,
            note_id,
            comment_cursor,
            is_success_crawled_comments=False,
        ):
            self.cursor = comment_cursor
            self.completed = is_success_crawled_comments
            return True

    async def fake_store(post_id, comments):
        saved_comments.extend(comments)

    monkeypatch.setattr(config, "PER_NOTE_MAX_COMMENTS_COUNT", 3)
    monkeypatch.setattr(
        "media_platform.reddit.processors.comment_processor.reddit_store.batch_update_reddit_comments",
        fake_store,
    )
    checkpoint = FakeCheckpointManager()
    processor = CommentProcessor(FakeClient(), checkpoint, asyncio.Semaphore(1))

    asyncio.run(processor.get_post_comments("p1", "cp1"))

    assert [item.comment_id for item in saved_comments] == ["c2", "c3"]
    assert checkpoint.completed is True


def test_search_handler_applies_post_limit_and_marks_checkpoint_complete(monkeypatch):
    class FakeCheckpointManager:
        checkpoint = None

        async def load_checkpoint(self, platform=None, mode=None, checkpoint_id=None):
            return None

        async def save_checkpoint(self, checkpoint):
            checkpoint.id = "reddit_search_test"
            self.checkpoint = checkpoint.model_copy(deep=True)
            return self.checkpoint.model_copy(deep=True)

        async def update_checkpoint(self, checkpoint):
            self.checkpoint = checkpoint.model_copy(deep=True)
            return self.checkpoint.model_copy(deep=True)

        async def load_checkpoint_by_id(self, checkpoint_id):
            return self.checkpoint.model_copy(deep=True)

    class FakeClient:
        calls = []

        async def search_posts(self, keyword, *, after=None, limit=100):
            self.calls.append((keyword, after, limit))
            posts = [
                RedditPost(post_id=f"p{index}", title=f"post-{index}")
                for index in range(1, limit + 1)
            ]
            return posts, "t3_next"

    class FakePostProcessor:
        def __init__(self, checkpoint_manager):
            self.checkpoint_manager = checkpoint_manager

        async def batch_save_posts(self, posts, checkpoint_id, source_keyword):
            for post in posts:
                self.checkpoint_manager.checkpoint.crawled_note_list.append(
                    CheckpointNote(
                        note_id=post.post_id,
                        extra_params_info={"source_keywords": [source_keyword]},
                        is_success_crawled=True,
                    )
                )
            return [post.post_id for post in posts]

    class FakeCommentProcessor:
        post_ids = []

        async def batch_get_post_comments(self, post_ids, checkpoint_id):
            self.post_ids.extend(post_ids)

    monkeypatch.setattr(config, "KEYWORDS", "kimi k3")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 2)
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", True)
    monkeypatch.setattr(config, "SPECIFIED_CHECKPOINT_ID", "")
    checkpoint_manager = FakeCheckpointManager()
    client = FakeClient()
    comments = FakeCommentProcessor()
    handler = SearchHandler(
        client,
        checkpoint_manager,
        FakePostProcessor(checkpoint_manager),
        comments,
    )

    asyncio.run(handler.handle())

    assert client.calls == [("kimi k3", None, 2)]
    assert comments.post_ids == ["p1", "p2"]
    assert checkpoint_manager.checkpoint.platform == constant.REDDIT_PLATFORM_NAME
    assert checkpoint_manager.checkpoint.is_completed is True


def test_reddit_parsers_accept_ids_shortlinks_and_profile_urls():
    assert parse_post_id("t3_1UYD77A") == "1uyd77a"
    assert parse_post_id("https://redd.it/1uyd77a") == "1uyd77a"
    assert (
        parse_post_id(
            "https://www.reddit.com/r/LocalLLaMA/comments/1uyd77a/title/"
        )
        == "1uyd77a"
    )
    assert parse_creator_name("u/ExampleUser123") == "ExampleUser123"
    assert (
        parse_creator_name(
            "https://www.reddit.com/user/ExampleUser123/?utm_source=test"
        )
        == "ExampleUser123"
    )


def test_checkpoint_counts_ignore_failed_posts():
    checkpoint = Checkpoint(
        platform=constant.REDDIT_PLATFORM_NAME,
        mode=constant.CRALER_TYPE_SEARCH,
        crawled_note_list=[
            CheckpointNote(
                note_id="failed",
                extra_params_info={
                    "source_keywords": ["kimi k3"],
                    "creator_hash": "creator-hash",
                },
                is_success_crawled=False,
            ),
            CheckpointNote(
                note_id="saved",
                extra_params_info={
                    "source_keywords": ["kimi k3"],
                    "creator_hash": "creator-hash",
                },
                is_success_crawled=True,
            ),
        ],
    )

    assert SearchHandler._count_keyword_posts(checkpoint, "kimi k3") == 1
    assert CreatorHandler._count_creator_posts(checkpoint, "creator-hash") == 1


def test_checkpoint_decoders_reject_invalid_counts():
    assert CreatorHandler._decode_state(
        '{"creator_index":"invalid","after":"t3_next"}'
    ) == {"creator_index": 0, "after": None}
    assert CommentProcessor._decode_cursor(
        '{"pending_ids":["c1"],"saved_count":"invalid"}'
    ) == {}


def test_reddit_client_extracts_detail_creator_and_creator_posts():
    client = StubRedditClient(
        [
            {
                "kind": "Listing",
                "data": {
                    "children": [
                        {
                            "kind": "t3",
                            "data": {
                                "id": "p1",
                                "title": "detail",
                                "author": "alice",
                                "author_fullname": "t2_creator",
                            },
                        }
                    ]
                },
            },
            {
                "kind": "t2",
                "data": {
                    "id": "creator",
                    "name": "alice",
                    "created_utc": 1700000000,
                    "total_karma": 10,
                    "link_karma": 6,
                    "comment_karma": 4,
                },
            },
            {
                "kind": "Listing",
                "data": {
                    "after": "t3_next",
                    "children": [
                        {
                            "kind": "t3",
                            "data": {
                                "id": "p2",
                                "title": "creator post",
                                "author": "alice",
                                "author_fullname": "t2_creator",
                            },
                        }
                    ],
                },
            },
        ]
    )

    post = asyncio.run(client.get_post("p1"))
    creator = asyncio.run(client.get_creator("alice"))
    posts, after = asyncio.run(client.get_creator_posts("alice", limit=1))

    assert post.post_id == "p1"
    assert creator.creator_hash == anonymize_user_id("t2_creator")
    assert creator.nickname != "alice"
    assert creator.total_karma == "10"
    assert [item.post_id for item in posts] == ["p2"]
    assert after == "t3_next"


class InMemoryCheckpointManager:
    def __init__(self, checkpoint=None):
        self.checkpoint = checkpoint

    async def load_checkpoint(self, platform=None, mode=None, checkpoint_id=None):
        return self.checkpoint.model_copy(deep=True) if self.checkpoint else None

    async def save_checkpoint(self, checkpoint):
        checkpoint.id = checkpoint.id or f"reddit_{checkpoint.mode}_test"
        self.checkpoint = checkpoint.model_copy(deep=True)
        return self.checkpoint.model_copy(deep=True)

    async def update_checkpoint(self, checkpoint):
        self.checkpoint = checkpoint.model_copy(deep=True)
        return self.checkpoint.model_copy(deep=True)

    async def load_checkpoint_by_id(self, checkpoint_id):
        return self.checkpoint.model_copy(deep=True)

    async def get_note_info_from_checkpont(self, checkpoint_id, note_id):
        for note in self.checkpoint.crawled_note_list or []:
            if note.note_id == note_id:
                return note.model_copy(deep=True)
        return None


class FakeRedditPostProcessor:
    def __init__(self, checkpoint_manager):
        self.checkpoint_manager = checkpoint_manager

    async def batch_save_posts(
        self,
        posts,
        checkpoint_id,
        source_keyword,
        extra_params_info=None,
    ):
        known = {
            note.note_id for note in self.checkpoint_manager.checkpoint.crawled_note_list
        }
        for post in posts:
            if post.post_id in known:
                continue
            self.checkpoint_manager.checkpoint.crawled_note_list.append(
                CheckpointNote(
                    note_id=post.post_id,
                    extra_params_info=dict(extra_params_info or {}),
                    is_success_crawled=True,
                )
            )
        return [post.post_id for post in posts]


class FakeRedditCommentProcessor:
    def __init__(self):
        self.post_ids = []

    async def batch_get_post_comments(self, post_ids, checkpoint_id):
        self.post_ids.extend(post_ids)


def test_detail_handler_normalizes_deduplicates_and_marks_complete(monkeypatch):
    class FakeClient:
        calls = []

        async def get_post(self, post_id):
            self.calls.append(post_id)
            return RedditPost(post_id=post_id, title=post_id)

    monkeypatch.setattr(
        config,
        "REDDIT_SPECIFIED_POST_LIST",
        ["t3_p1", "https://redd.it/p1", "https://reddit.com/r/test/comments/p2/x"],
    )
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", True)
    monkeypatch.setattr(config, "SPECIFIED_CHECKPOINT_ID", "")
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    manager = InMemoryCheckpointManager()
    comments = FakeRedditCommentProcessor()
    client = FakeClient()
    handler = DetailHandler(
        client,
        manager,
        FakeRedditPostProcessor(manager),
        comments,
    )

    asyncio.run(handler.handle())

    assert client.calls == ["p1", "p2"]
    assert comments.post_ids == ["p1", "p2"]
    assert manager.checkpoint.is_completed is True
    assert len(manager.checkpoint.crawled_note_list) == 2


def test_creator_handler_pages_to_limit_and_uses_private_checkpoint_state(monkeypatch):
    class FakeClient:
        calls = []

        async def get_creator(self, creator_name):
            return RedditCreator(creator_hash="creator-hash", nickname=creator_name)

        async def get_creator_posts(self, creator_name, *, after=None, limit=100):
            self.calls.append((creator_name, after, limit))
            if after is None:
                return [
                    RedditPost(post_id="p1"),
                    RedditPost(post_id="p2"),
                ], "t3_p2"
            return [RedditPost(post_id="p3")], None

    saved_creators = []

    async def fake_save_creator(creator):
        saved_creators.append(creator)

    monkeypatch.setattr(config, "REDDIT_CREATOR_LIST", ["u/ExampleUser123"])
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", True)
    monkeypatch.setattr(config, "SPECIFIED_CHECKPOINT_ID", "")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 3)
    monkeypatch.setattr(config, "CRAWLER_TIME_SLEEP", 0)
    monkeypatch.setattr(
        "media_platform.reddit.handlers.creator_handler.reddit_store.update_reddit_creator",
        fake_save_creator,
    )
    manager = InMemoryCheckpointManager()
    comments = FakeRedditCommentProcessor()
    client = FakeClient()
    handler = CreatorHandler(
        client,
        manager,
        FakeRedditPostProcessor(manager),
        comments,
    )

    asyncio.run(handler.handle())

    assert client.calls == [
        ("ExampleUser123", None, 3),
        ("ExampleUser123", "t3_p2", 1),
    ]
    assert comments.post_ids == ["p1", "p2", "p3"]
    assert len(saved_creators) == 1
    assert manager.checkpoint.is_completed is True
    assert manager.checkpoint.current_creator_page == ""
    assert manager.checkpoint.current_creator_id is None
    assert len(manager.checkpoint.crawled_note_list) == 3


def test_creator_handler_resumes_after_cursor_without_refetching_saved_posts(
    monkeypatch,
):
    class FakeClient:
        calls = []

        async def get_creator(self, creator_name):
            return RedditCreator(creator_hash="creator-hash", nickname=creator_name)

        async def get_creator_posts(self, creator_name, *, after=None, limit=100):
            self.calls.append((creator_name, after, limit))
            return [RedditPost(post_id="p2")], None

    async def fake_save_creator(creator):
        return None

    checkpoint = Checkpoint(
        id="reddit_creator_resume_test",
        platform=constant.REDDIT_PLATFORM_NAME,
        mode=constant.CRALER_TYPE_CREATOR,
        current_creator_page=CreatorHandler._encode_state(0, "t3_saved"),
        crawled_note_list=[
            CheckpointNote(
                note_id="p1",
                extra_params_info={"creator_hash": "creator-hash"},
                is_success_crawled=True,
            )
        ],
    )
    monkeypatch.setattr(config, "REDDIT_CREATOR_LIST", ["ExampleUser123"])
    monkeypatch.setattr(config, "ENABLE_CHECKPOINT", True)
    monkeypatch.setattr(config, "SPECIFIED_CHECKPOINT_ID", "")
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 2)
    monkeypatch.setattr(
        "media_platform.reddit.handlers.creator_handler.reddit_store.update_reddit_creator",
        fake_save_creator,
    )
    manager = InMemoryCheckpointManager(checkpoint)
    client = FakeClient()
    handler = CreatorHandler(
        client,
        manager,
        FakeRedditPostProcessor(manager),
        FakeRedditCommentProcessor(),
    )

    asyncio.run(handler.handle())

    assert client.calls == [("ExampleUser123", "t3_saved", 1)]
    assert [note.note_id for note in manager.checkpoint.crawled_note_list] == [
        "p1",
        "p2",
    ]
    assert manager.checkpoint.is_completed is True


def test_reddit_db_update_keeps_existing_search_keyword(monkeypatch):
    updated = {}

    async def fake_query_post_by_id(post_id):
        return {"post_id": post_id, "source_keyword": "kimi k3"}

    async def fake_update_post(post_id, item):
        updated.update(item)
        return 1

    monkeypatch.setattr(
        "repo.platform_save_data.reddit.reddit_store_sql.query_post_by_id",
        fake_query_post_by_id,
    )
    monkeypatch.setattr(
        "repo.platform_save_data.reddit.reddit_store_sql.update_post",
        fake_update_post,
    )

    asyncio.run(
        RedditDbStoreImplement().store_content(
            {
                "post_id": "p1",
                "title": "detail refresh",
                "source_keyword": "",
                "add_ts": 1,
            }
        )
    )

    assert updated["title"] == "detail refresh"
    assert "source_keyword" not in updated
