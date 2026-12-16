# -*- coding: utf-8 -*-
import os

WEIBO_API_URL = os.getenv("MCPRO_WEIBO_API_URL", "https://m.weibo.cn")
WEIBO_HOT_SEARCH_URL = os.getenv(
    "MCPRO_WEIBO_HOT_SEARCH_URL", "https://weibo.com/ajax/side/hotSearch"
)
WEIBO_HOT_BAND_URL = os.getenv(
    "MCPRO_WEIBO_HOT_BAND_URL", "https://weibo.com/ajax/statuses/hot_band"
)
