import re

from model.m_kuaishou import VideoUrlInfo


def parse_video_info_from_url(url: str) -> VideoUrlInfo:
    """从快手视频链接或纯 ID 解析出视频 ID。

    支持以下形式：
    1. 纯视频 ID：3x3zxz4mjrsc8ke
    2. 标准视频页：https://www.kuaishou.com/short-video/3x3zxz4mjrsc8ke?authorId=xxx
    3. 分享短链：https://www.kuaishou.com/f/X9Idt15MQb9L2cv
       路径里是 share_token 而非视频 ID，这里只标记 url_type="short"，
       由调用方跟随 302 重定向后再解析一次

    Args:
        url: 快手视频链接或视频 ID

    Returns:
        VideoUrlInfo: 含 video_id 与 url_type

    Raises:
        ValueError: 无法识别的输入
    """
    url = (url or "").strip()
    if not url:
        raise ValueError("empty kuaishou video url")

    # 不含 http 也不含 kuaishou.com，视为纯视频 ID
    if not url.startswith("http") and "kuaishou.com" not in url:
        return VideoUrlInfo(video_id=url, url_type="normal")

    # 标准视频页：/short-video/<video_id>
    match = re.search(r"/short-video/([a-zA-Z0-9_-]+)", url)
    if match:
        return VideoUrlInfo(video_id=match.group(1), url_type="normal")

    # 分享短链：/f/<share_token>
    match = re.search(r"kuaishou\.com/f/([a-zA-Z0-9_-]+)", url)
    if match:
        return VideoUrlInfo(video_id=match.group(1), url_type="short")

    raise ValueError(f"Unable to parse video ID from URL: {url}")
