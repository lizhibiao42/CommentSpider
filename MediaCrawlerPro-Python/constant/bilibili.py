import os

BILI_API_URL = os.getenv("MCPRO_BILIBILI_API_URL", "https://api.bilibili.com")
BILI_INDEX_URL = os.getenv("MCPRO_BILIBILI_INDEX_URL", "https://www.bilibili.com")
BILI_POPULAR_URL = f"{BILI_API_URL}/x/web-interface/popular"
BILI_SPACE_URL = os.getenv("MCPRO_BILIBILI_SPACE_URL", "https://space.bilibili.com")
