# 基础配置
import os
from typing import List

from constant import MYSQL_ACCOUNT_SAVE, EXCEL_ACCOUNT_SAVE, COOKIE_BRIDGE_ACCOUNT_SAVE

def _env_list(env_name: str, default: List[str]) -> List[str]:
    raw_value = os.getenv(env_name)
    if raw_value is None:
        return default
    return [item.strip() for item in raw_value.split(",") if item.strip()]

# 关键词来源：
#   CONFIG_FILE = 使用下面的 KEYWORDS
#   DATABASE    = 从 keywords 表读取 platform=当前平台 且 enable=1 的关键词
# DATABASE 模式下 KEYWORDS / --keywords 会被数据库内容覆盖；关键词中不要包含英文逗号
KEYWORD_SOURCE = os.getenv("KEYWORD_SOURCE", "DATABASE")

# PLATFORM = "dy"
PLATFORM = "xhs"

# KEYWORDS = "大学生伴读,教培,辅导,家教,找家教"
# KEYWORDS = "找家教,家教,辅导,教培,大学生伴读,北京大学生伴读,上海大学生伴读,广东大学生伴读,北京家教,上海家教,广东家教,"
KEYWORDS = "北京家教,上海家教,广东家教"

# 是否使用海外版小红书（rednote.com）
# 开启后 API 走 webapi.rednote.com，页面及生成的内容链接使用 www.rednote.com
XHS_INTERNATIONAL = os.getenv("XHS_INTERNATIONAL", "false").lower() == "true"

# 具体值参见media_platform.xxx.field下的枚举值，暂时只支持小红书
SORT_TYPE = "popularity_descending"

# 具体值参见media_platform.xxx.field下的枚举值，暂时只支持抖音
PUBLISH_TIME_TYPE = 0

# 搜索过滤来源：
#   DEFAULT  = 程序内置默认过滤
#              抖音 sort_type=0(综合)、publish_time=PUBLISH_TIME_TYPE
#              小红书 sort_type=general、filter_note_time=一周内
#   DATABASE = 使用 keywords 表中每个关键词对应行的过滤字段
#              sort_type_dy / publish_time_dy / sort_type_xhs / filter_note_time_xhs
SEARCH_FILTER = os.getenv("SEARCH_FILTER", "DATABASE")

CRAWLER_TYPE = "search"  # 爬取类型，search(关键词搜索) | detail(帖子详情)| creator(创作者主页数据) | homefeed(首页推荐) | hot_search(热搜列表)
# CRAWLER_TYPE = "creator"  # 爬取类型，search(关键词搜索) | detail(帖子详情)| creator(创作者主页数据) | homefeed(首页推荐) | hot_search(热搜列表)

# 数据保存类型选项配置,支持三种类型：csv、db、json
SAVE_DATA_OPTION = os.getenv("SAVE_DATA_OPTION", "db")  # csv or db or json

# 账号池保存类型选项配置,支持3种类型：xlsx、mysql、cookie_bridge
ACCOUNT_POOL_SAVE_TYPE = os.getenv("ACCOUNT_POOL_SAVE_TYPE", MYSQL_ACCOUNT_SAVE)

# CookieBridge 服务地址（仅当 ACCOUNT_POOL_SAVE_TYPE 为 cookie_bridge 时使用）
COOKIE_BRIDGE_URL = os.getenv("COOKIE_BRIDGE_URL", "http://localhost:8274")

# 爬取开始页数 默认从第一页开始
START_PAGE = 1

# 爬取视频/帖子的数量控制
CRAWLER_MAX_NOTES_COUNT = int(os.getenv("CRAWLER_MAX_NOTES_COUNT", "40"))

# 热搜模式的榜单项数量控制。不同于关键词搜索，热搜应先覆盖榜单项，再控制每个热搜项下的内容数量。
HOT_SEARCH_MAX_ITEMS_COUNT = int(os.getenv("HOT_SEARCH_MAX_ITEMS_COUNT", "50"))

# 热搜模式下每个热搜项最多抓取的帖子/视频/回答数量，避免前几个热搜项耗尽全局配额。
HOT_SEARCH_PER_ITEM_CONTENT_COUNT = int(
    os.getenv("HOT_SEARCH_PER_ITEM_CONTENT_COUNT", "4")
)

# 未完成热搜快照的自动续爬窗口，超过该时间的旧快照会被视为过期并开启新快照。
HOT_SEARCH_CHECKPOINT_MAX_AGE_SECONDS = int(
    os.getenv("HOT_SEARCH_CHECKPOINT_MAX_AGE_SECONDS", str(6 * 60 * 60))
)

# 并发爬虫数量控制（请勿对平台发起大规模请求，并发控制仅限用于学习python的并发控制技术⚠️⚠️）
MAX_CONCURRENCY_NUM = 1

# 是否开启爬评论模式, 默认开启爬评论（可通过环境变量或CLI参数 --no-enable_comments 关闭）
ENABLE_GET_COMMENTS = os.getenv("ENABLE_GET_COMMENTS", "true").lower() == "true"

# 是否开启爬二级评论模式, 默认不开启爬二级评论
ENABLE_GET_SUB_COMMENTS = os.getenv("ENABLE_GET_SUB_COMMENTS", "true").lower() == "true"

# 有的帖子评论数量太大了，这个变量用于一个帖子评论的最大数量，0表示不限制
PER_NOTE_MAX_COMMENTS_COUNT = int(os.getenv("PER_NOTE_MAX_COMMENTS_COUNT", "0"))

# 评论用户 IP 属地过滤：留空表示不过滤；多个值用英文逗号分隔，例如 "北京,上海,广东"
# 仅对评论入库生效：抖音取 ip_label，小红书取 ip_location；只入库匹配属地的评论
IP_FILTER = "北京,上海,广东"

# 是否开启日志打印输出到文件中
ENABLE_LOG_FILE = os.getenv("ENABLE_LOG_FILE", "true").lower() == "true"

# 是否启用断点续爬功能
ENABLE_CHECKPOINT = False

# 指定断点续爬的检查点ID，如果为空，则加载最新的检查点
SPECIFIED_CHECKPOINT_ID = ""

# 检查点存储类型，支持 file 和 redis
CHECKPOINT_STORAGE_TYPE = "file"  # file or redis

# 是否开启微博爬取全文的功能，默认不开启（关键词搜索、创作者主页的返回的帖子里表，如果正文过长，则只返回部分内容）
# 如果开启的话会增加被风控的概率，相当于一个关键词搜索请求会再遍历所有帖子的时候，再请求一次帖子详情
ENABLE_WEIBO_FULL_TEXT = False

# 爬虫请求间隔时间，单位：秒，默认1秒（请勿对平台发起大规模请求， 应最大限度减少对平台的压力，仅用于学习python爬虫）
CRAWLER_TIME_SLEEP = int(os.getenv("CRAWLER_TIME_SLEEP", "1"))

# 已废弃⚠️⚠️⚠️指定小红书需要爬虫的笔记ID列表
# 已废弃⚠️⚠️⚠️ 指定笔记ID笔记列表会因为缺少xsec_token和xsec_source参数导致爬取失败
# XHS_SPECIFIED_ID_LIST = [
#     "66fad51c000000001b0224b8",
#     # ........................
# ]

# 指定小红书需要爬虫的笔记URL列表, 目前要携带xsec_token和xsec_source参数， xsec_token是有时间限制的
# xsec_token和xsec_source是有时效的，需要在web端打开一个小红书笔记，复制地址栏的url参数
XHS_SPECIFIED_NOTE_URL_LIST = [
    "https://www.xiaohongshu.com/explore/69ba256f000000001d01b555?xsec_token=YB8N82Ph8qL3Wde1dTOUgocvrGrSJooLXy706TUIz9ano%3D&xsec_source=pc_creatormng"
    # ........................
]

# 已废弃⚠️⚠️⚠️指定小红书创作者ID列表
# 已废弃⚠️⚠️⚠️ 指定小红书创作者ID列表会因为缺少xsec_token和xsec_source参数导致爬取主页和主页的笔记列表失败
# 指定小红书创作者ID列表
# XHS_CREATOR_ID_LIST = [
#     "66215710000000000303097b",
#     # ........................
# ]

# 指定小红书创作者主页url列表, 需要携带xsec_token和xsec_source参数
XHS_CREATOR_URL_LIST = [
    "https://www.xiaohongshu.com/user/profile/5f58bd990000000001003753?xsec_token=ABeQXQ2ItOwgBVbCAnkaJJ_fC7PDB_Pr40MUvY9AOklUk%3D&xsec_source=pc_search"
    # ........................
]

# 指定微博平台需要爬取的帖子列表
WEIBO_SPECIFIED_ID_LIST = _env_list("WEIBO_SPECIFIED_ID_LIST", [
    "5284101855913290",
    # ........................
])
# 指定weibo创作者ID列表
WEIBO_CREATOR_ID_LIST = _env_list("WEIBO_CREATOR_ID_LIST", [
    "2172061270",
    "7449968177",
    # ........................
])

# 指定贴吧需要爬取的帖子列表
TIEBA_SPECIFIED_ID_LIST: List[str] = _env_list("TIEBA_SPECIFIED_ID_LIST", ["9815127841"])

# 指定贴吧名称列表，爬取该贴吧下的帖子
TIEBA_NAME_LIST: List[str] = _env_list("TIEBA_NAME_LIST", [
    # "盗墓笔记"
])

TIEBA_CREATOR_URL_LIST = _env_list("TIEBA_CREATOR_URL_LIST", [
    "https://tieba.baidu.com/home/main/?id=tb.1.7f139e2e.6CyEwxu3VJruH_-QqpCi6g&fr=frs",
    # "https://tieba.baidu.com/home/main?id=tb.1.b9cd9508.4BEzoO0ZJbCkecLh-M4fKQ&fr=index"  # 主页帖子没有加载更多的case
    # ........................
])


# 指定bili创作者ID列表(这里是up主页面的ID)
BILI_CREATOR_ID_LIST = [
    "434377496",
    # ........................
]

# 指定B站平台需要爬取的视频bvid列表
BILI_SPECIFIED_ID_LIST = [
    "BV1d54y1g7db",
    "BV1Sz4y1U77N",
    "BV14Q4y1n7jz",
    # ........................
]

# 指定抖音需要爬取的ID列表
DY_SPECIFIED_ID_LIST = [
    "7566756334578830627",
    "7525538910311632128",
    # ........................
]

# 指定Dy创作者ID列表(sec_id)
DY_CREATOR_ID_LIST = [
    "MS4wLjABAAAAw1ZnR_5M0Jz-dlqoS4JdxwRemFo3c1aPAV7buvqB8LZwWPyY72OFclKUxHCs1ofh",
    # ........................
]


# 指定快手平台需要爬取的ID列表
KS_SPECIFIED_ID_LIST = _env_list("KS_SPECIFIED_ID_LIST", ["3xf8enb8dbj6uig", "3x6zz972bchmvqe"])

# 指定快手创作者ID列表
KS_CREATOR_ID_LIST = _env_list("KS_CREATOR_ID_LIST", [
    "3x4sm73aye7jq7i",
    # ........................
])


# 指定知乎创作者主页url列表
ZHIHU_CREATOR_URL_LIST = _env_list("ZHIHU_CREATOR_URL_LIST", [
    "https://www.zhihu.com/people/yd1234567",
    # ........................
])

# 指定知乎需要爬取的帖子ID列表（仅支持下面这四种url链接的爬取）
ZHIHU_SPECIFIED_ID_LIST = _env_list("ZHIHU_SPECIFIED_ID_LIST", [
    "https://www.zhihu.com/question/826896610/answer/4885821440",  # 回答
    "https://zhuanlan.zhihu.com/p/673461588",  # 文章
    "https://www.zhihu.com/zvideo/1539542068422144000",  # 视频
    # 爬取知乎指定问题下的答案列表，最大数量也由 CRAWLER_MAX_NOTES_COUNT 控制
    "https://www.zhihu.com/question/659910649",
])

# Reddit detail 模式支持帖子 ID、redd.it 短链或完整帖子 URL。
REDDIT_SPECIFIED_POST_LIST = _env_list("REDDIT_SPECIFIED_POST_LIST", [])

# Reddit creator 模式支持用户名、u/用户名、user/用户名或完整主页 URL。
REDDIT_CREATOR_LIST = _env_list("REDDIT_CREATOR_LIST", [])
