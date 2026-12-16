# -*- coding: utf-8 -*-
import os

XHS_DOMESTIC_API_URL = "https://edith.xiaohongshu.com"
XHS_DOMESTIC_INDEX_URL = "https://www.xiaohongshu.com"
XHS_INTERNATIONAL_API_URL = "https://webapi.rednote.com"
XHS_INTERNATIONAL_INDEX_URL = "https://www.rednote.com"


def get_xhs_api_url(use_international: bool = False) -> str:
    default_url = (
        XHS_INTERNATIONAL_API_URL if use_international else XHS_DOMESTIC_API_URL
    )
    return os.getenv("MCPRO_XHS_API_URL", default_url)


def get_xhs_index_url(use_international: bool = False) -> str:
    default_url = (
        XHS_INTERNATIONAL_INDEX_URL if use_international else XHS_DOMESTIC_INDEX_URL
    )
    return os.getenv("MCPRO_XHS_INDEX_URL", default_url)


# 保留原常量，兼容已有调用方和自定义环境变量。
XHS_API_URL = get_xhs_api_url()
XHS_INDEX_URL = get_xhs_index_url()
