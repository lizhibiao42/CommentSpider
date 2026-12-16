from typing import Any, Dict, Optional

from model.m_reddit import RedditComment, RedditCreator, RedditPost
from pkg.tools import utils
from pkg.tools.user_privacy import anonymize_user_id


class RedditExtractor:
    """把 Reddit Listing 数据转换为项目内部模型。"""

    @staticmethod
    def _created_date_time(created_utc: Any) -> str:
        if created_utc in (None, ""):
            return ""
        return utils.get_time_str_from_unix_time(int(float(created_utc)))

    def extract_post(
        self, data: Dict[str, Any], source_keyword: str
    ) -> Optional[RedditPost]:
        post_id = str(data.get("id", ""))
        if not post_id:
            return None

        permalink = str(data.get("permalink", ""))
        author = str(data.get("author", ""))
        created_utc = data.get("created_utc", "")
        is_self = bool(data.get("is_self"))
        post_hint = str(data.get("post_hint", ""))
        post_type = "self" if is_self else (post_hint or "link")

        return RedditPost(
            post_id=post_id,
            title=str(data.get("title", "")),
            self_text=str(data.get("selftext", "")),
            subreddit=str(data.get("subreddit", "")),
            created_utc=str(int(float(created_utc)))
            if created_utc not in (None, "")
            else "",
            created_date_time=self._created_date_time(created_utc),
            score=str(data.get("score", 0)),
            upvote_ratio=str(data.get("upvote_ratio", "")),
            comment_count=str(data.get("num_comments", 0)),
            post_url=f"https://www.reddit.com{permalink}" if permalink else "",
            external_url=str(
                data.get("url_overridden_by_dest") or data.get("url") or ""
            ),
            post_type=post_type,
            over_18=bool(data.get("over_18")),
            spoiler=bool(data.get("spoiler")),
            locked=bool(data.get("locked")),
            creator_hash=anonymize_user_id(data.get("author_fullname") or author),
            nickname=author,
            source_keyword=source_keyword,
        )

    def extract_comment(
        self, post_id: str, data: Dict[str, Any]
    ) -> Optional[RedditComment]:
        comment_id = str(data.get("id", ""))
        parent_id = str(data.get("parent_id", ""))
        if not comment_id or parent_id != f"t3_{post_id}":
            return None

        author = str(data.get("author", ""))
        created_utc = data.get("created_utc", "")
        return RedditComment(
            comment_id=comment_id,
            post_id=post_id,
            content=str(data.get("body", "")),
            created_utc=str(int(float(created_utc)))
            if created_utc not in (None, "")
            else "",
            created_date_time=self._created_date_time(created_utc),
            score=str(data.get("score", 0)),
            parent_comment_id=parent_id,
            controversiality=str(data.get("controversiality", 0)),
            creator_hash=anonymize_user_id(data.get("author_fullname") or author),
            nickname=author,
        )

    def extract_creator(self, data: Dict[str, Any]) -> Optional[RedditCreator]:
        creator_id = data.get("id")
        creator_name = data.get("name")
        if not creator_id and not creator_name:
            return None

        created_utc = data.get("created_utc", "")
        return RedditCreator(
            creator_hash=anonymize_user_id(
                f"t2_{creator_id}" if creator_id else creator_name
            ),
            nickname=str(creator_name or ""),
            created_utc=(
                str(int(float(created_utc)))
                if created_utc not in (None, "")
                else ""
            ),
            created_date_time=self._created_date_time(created_utc),
            total_karma=str(data.get("total_karma", 0)),
            link_karma=str(data.get("link_karma", 0)),
            comment_karma=str(data.get("comment_karma", 0)),
            awarder_karma=str(data.get("awarder_karma", 0)),
            awardee_karma=str(data.get("awardee_karma", 0)),
            is_gold=bool(data.get("is_gold")),
            is_mod=bool(data.get("is_mod")),
            is_employee=bool(data.get("is_employee")),
            is_suspended=bool(data.get("is_suspended")),
            over_18=bool(data.get("over_18")),
        )
