# -*- coding: utf-8 -*-
import os

KUAISHOU_API = os.getenv('MCPRO_KUAISHOU_API_URL', 'https://www.kuaishou.com/graphql')

# V2 REST API 端点
KUAISHOU_REST_API = os.getenv('MCPRO_KUAISHOU_REST_API_URL', 'https://www.kuaishou.com')
KUAISHOU_HOT_FEED = '/rest/v/feed/hot'
KUAISHOU_PROFILE_FEED = '/rest/v/profile/feed'
KUAISHOU_SEARCH_FEED = '/rest/v/search/feed'
KUAISHOU_COMMENT_LIST_V2 = '/rest/v/photo/comment/list'
KUAISHOU_SUB_COMMENT_LIST_V2 = '/rest/v/photo/comment/sublist'
