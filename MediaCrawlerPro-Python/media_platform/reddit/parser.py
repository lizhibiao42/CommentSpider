import re
from urllib.parse import unquote, urlparse


POST_ID_PATTERN = re.compile(r"^[a-z0-9]+$", re.IGNORECASE)
CREATOR_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,20}$")


def parse_post_id(value: str) -> str:
    """Accept a Reddit post ID, fullname, comments URL, or redd.it URL."""
    raw_value = value.strip()
    if not raw_value:
        raise ValueError("Reddit 帖子 ID/URL 不能为空")

    if raw_value.lower().startswith("t3_"):
        raw_value = raw_value[3:]
    if POST_ID_PATTERN.fullmatch(raw_value):
        return raw_value.lower()

    parsed = urlparse(raw_value if "://" in raw_value else f"https://{raw_value}")
    hostname = (parsed.hostname or "").lower()
    path_parts = [unquote(item) for item in parsed.path.split("/") if item]
    if hostname in {"redd.it", "www.redd.it"} and path_parts:
        post_id = path_parts[0]
    elif hostname == "reddit.com" or hostname.endswith(".reddit.com"):
        try:
            comments_index = path_parts.index("comments")
            post_id = path_parts[comments_index + 1]
        except (ValueError, IndexError) as exc:
            raise ValueError(f"无法从 Reddit URL 解析帖子 ID: {value}") from exc
    else:
        raise ValueError(f"不支持的 Reddit 帖子 ID/URL: {value}")

    if not POST_ID_PATTERN.fullmatch(post_id):
        raise ValueError(f"无效的 Reddit 帖子 ID: {post_id}")
    return post_id.lower()


def parse_creator_name(value: str) -> str:
    """Accept a username, u/name, user/name, or Reddit profile URL."""
    raw_value = value.strip().rstrip("/")
    if not raw_value:
        raise ValueError("Reddit 创作者用户名/URL 不能为空")

    if "://" not in raw_value and not raw_value.lower().startswith(
        ("reddit.com/", "www.reddit.com/")
    ):
        path_parts = [unquote(item) for item in raw_value.split("/") if item]
    else:
        parsed = urlparse(
            raw_value if "://" in raw_value else f"https://{raw_value}"
        )
        hostname = (parsed.hostname or "").lower()
        if hostname != "reddit.com" and not hostname.endswith(".reddit.com"):
            raise ValueError(f"不支持的 Reddit 创作者 URL: {value}")
        path_parts = [unquote(item) for item in parsed.path.split("/") if item]

    if len(path_parts) == 1:
        creator_name = path_parts[0]
    elif len(path_parts) >= 2 and path_parts[0].lower() in {"u", "user"}:
        creator_name = path_parts[1]
    else:
        raise ValueError(f"无法从 Reddit URL 解析创作者用户名: {value}")

    if not CREATOR_NAME_PATTERN.fullmatch(creator_name):
        raise ValueError(f"无效的 Reddit 创作者用户名: {creator_name}")
    return creator_name
