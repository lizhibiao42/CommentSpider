# -*- coding: utf-8 -*-
import json
from typing import Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from parsel import Selector

from constant import zhihu as zhihu_constant
from model.m_zhihu import ZhihuComment, ZhihuContent, ZhihuCreator
from pkg.tools.crawler_util import extract_text_from_html
from pkg.tools.user_privacy import anonymize_user_id, mask_nickname


class ZhihuExtractor:
    def __init__(self):
        pass

    def extract_contents_from_search(self, json_data: Dict) -> List[ZhihuContent]:
        """
        extract zhihu contents
        Args:
            json_data: zhihu json data

        Returns:

        """
        if not json_data:
            return []

        search_result: List[Dict] = json_data.get("data", [])
        search_result = [
            s_item
            for s_item in search_result
            if s_item.get("type") in ["search_result", "zvideo"]
        ]
        return self._extract_content_list(
            [
                sr_item.get("object")
                for sr_item in search_result
                if sr_item.get("object")
            ]
        )

    def _extract_content_list(self, content_list: List[Dict]) -> List[ZhihuContent]:
        """
        extract zhihu content list
        Args:
            content_list:

        Returns:

        """
        if not content_list:
            return []

        res: List[ZhihuContent] = []
        for content in content_list:
            if content.get("type") == zhihu_constant.ANSWER_NAME:
                res.append(self._extract_answer_content(content))
            elif content.get("type") == zhihu_constant.ARTICLE_NAME:
                res.append(self._extract_article_content(content))
            elif content.get("type") == zhihu_constant.VIDEO_NAME:
                res.append(self._extract_zvideo_content(content))
            else:
                continue
        return res

    def _extract_answer_content(self, answer: Dict) -> ZhihuContent:
        """
        extract zhihu answer content
        Args:
            answer: zhihu answer

        Returns:
        """
        res = ZhihuContent()
        res.content_id = answer.get("id")
        res.content_type = answer.get("type")
        res.content_text = extract_text_from_html(answer.get("content", ""))
        res.question_id = answer.get("question").get("id")
        res.content_url = f"{zhihu_constant.ZHIHU_URL}/question/{res.question_id}/answer/{res.content_id}"
        res.title = extract_text_from_html(answer.get("title", ""))
        res.desc = extract_text_from_html(
            answer.get("description", "") or answer.get("excerpt", "")
        )
        res.created_time = answer.get("created_time") or answer.get("createdTime")
        res.updated_time = answer.get("updated_time") or answer.get("updatedTime")
        res.voteup_count = answer.get("voteup_count", 0) or answer.get("voteupCount", 0)
        res.comment_count = answer.get("comment_count", 0) or answer.get(
            "commentCount", 0
        )

        # extract author info
        author_info = self._extract_content_or_comment_author(answer.get("author"))
        res.creator_hash = author_info.creator_hash
        res.user_nickname = author_info.user_nickname
        return res

    def _extract_article_content(self, article: Dict) -> ZhihuContent:
        """
        extract zhihu article content
        Args:
            article: zhihu article

        Returns:

        """
        res = ZhihuContent()
        res.content_id = article.get("id")
        res.content_type = article.get("type")
        res.content_text = extract_text_from_html(article.get("content"))
        res.content_url = f"{zhihu_constant.ZHIHU_URL}/p/{res.content_id}"
        res.title = extract_text_from_html(article.get("title"))
        res.desc = extract_text_from_html(article.get("excerpt"))
        res.created_time = (
            article.get("created_time", 0)
            or article.get("created", 0)
            or article.get("createdTime", 0)
        )
        res.updated_time = (
            article.get("updated_time", 0)
            or article.get("updated", 0)
            or article.get("updatedTime", 0)
        )
        res.voteup_count = article.get("voteup_count", 0) or article.get(
            "voteupCount", 0
        )
        res.comment_count = article.get("comment_count", 0) or article.get(
            "commentCount", 0
        )

        # extract author info
        author_info = self._extract_content_or_comment_author(article.get("author"))
        res.creator_hash = author_info.creator_hash
        res.user_nickname = author_info.user_nickname
        return res

    def _extract_zvideo_content(self, zvideo: Dict) -> ZhihuContent:
        """
        extract zhihu zvideo content
        Args:
            zvideo:

        Returns:

        """
        res = ZhihuContent()

        if "video" in zvideo and isinstance(zvideo.get("video"), dict):
            res.content_url = f"{zhihu_constant.ZHIHU_URL}/zvideo/{res.content_id}"
            res.created_time = zvideo.get("published_at") or zvideo.get("publishedAt")
            res.updated_time = zvideo.get("updated_at") or zvideo.get("updatedAt")
        else:
            res.content_url = zvideo.get("video_url")
            res.created_time = zvideo.get("created_at")
        res.content_id = zvideo.get("id")
        res.content_type = zvideo.get("type")
        res.title = extract_text_from_html(zvideo.get("title"))
        res.desc = extract_text_from_html(zvideo.get("description"))
        res.voteup_count = zvideo.get("voteup_count") or zvideo.get("voteupCount")
        res.comment_count = zvideo.get("comment_count") or zvideo.get("commentCount")

        # extract author info
        author_info = self._extract_content_or_comment_author(zvideo.get("author"))
        res.creator_hash = author_info.creator_hash
        res.user_nickname = author_info.user_nickname
        return res

    @staticmethod
    def _extract_content_or_comment_author(author: Dict) -> ZhihuCreator:
        """
        extract zhihu author
        Args:
            author:

        Returns:

        """
        if not author:
            return ZhihuCreator()

        if author.get("is_anonymous"):
            return ZhihuCreator(
                creator_hash=anonymize_user_id("ANONYMOUS"),
                user_nickname=mask_nickname("匿名用户"),
            )

        if not author.get("id"):
            author = author.get("member")

        return ZhihuCreator(
            creator_hash=anonymize_user_id(author.get("id")),
            user_nickname=mask_nickname(author.get("name")),
            url_token=author.get("url_token") or author.get("urlToken") or "",
        )

    def extract_comments(
        self, page_content: ZhihuContent, comments: List[Dict]
    ) -> List[ZhihuComment]:
        """
        extract zhihu comments
        Args:
            page_content: zhihu content object
            comments: zhihu comments

        Returns:

        """
        if not comments:
            return []
        res: List[ZhihuComment] = []
        for comment in comments:
            if comment.get("type") != "comment":
                continue
            res.append(self._extract_comment(page_content, comment))
        return res

    def _extract_comment(
        self, page_content: ZhihuContent, comment: Dict
    ) -> ZhihuComment:
        """
        extract zhihu comment
        Args:
            page_content: comment with content object
            comment: zhihu comment

        Returns:

        """
        res = ZhihuComment()
        res.comment_id = str(comment.get("id", ""))
        res.parent_comment_id = comment.get("reply_comment_id")
        res.content = extract_text_from_html(comment.get("content"))
        res.publish_time = comment.get("created_time")
        res.sub_comment_count = comment.get("child_comment_count")
        res.like_count = comment.get("like_count") if comment.get("like_count") else 0
        res.dislike_count = (
            comment.get("dislike_count") if comment.get("dislike_count") else 0
        )
        res.content_id = page_content.content_id
        res.content_type = page_content.content_type

        # extract author info
        author_info = self._extract_content_or_comment_author(comment.get("author"))
        res.creator_hash = author_info.creator_hash
        res.user_nickname = author_info.user_nickname
        return res

    @staticmethod
    def extract_offset(paging_info: Dict) -> str:
        """
        extract offset

        Args:
            paging_info:

        Returns:

        """
        # https://www.zhihu.com/api/v4/comment_v5/zvideos/1424368906836807681/root_comment?limit=10&offset=456770961_10125996085_0&order_by=score
        next_url = paging_info.get("next")
        if not next_url:
            return ""

        parsed_url = urlparse(next_url)
        query_params = parse_qs(parsed_url.query)
        offset = query_params.get("offset", [""])[0]
        return offset

    @staticmethod
    def extract_next_req_params_from_url(
        paging_info: Dict, specific_params: List[str] = []
    ) -> Dict:
        """
        extract next request params from url

        Args:
            paging_info: 分页信息
            specific_params: 需要提取的参数列表

        Returns:

        """
        # https://www.zhihu.com/api/v4/questions/659910649/feeds?cursor=f46f77d99a5694b20e64e73b9587443&limit=5&offset=1........
        next_url = paging_info.get("next")
        if not next_url:
            return {}

        res_params = {}
        parsed_url = urlparse(next_url)
        query_params = parse_qs(parsed_url.query)
        for key, value in query_params.items():
            if key in specific_params:
                res_params[key] = value[0]
        return res_params

    def extract_creator(
        self, runtime_url_token: str, html_content: str
    ) -> Optional[ZhihuCreator]:
        """
        extract zhihu creator
        Args:
            runtime_url_token : zhihu creator url token used for runtime requests
            html_content: zhihu creator html content

        Returns:

        """
        if not html_content:
            return None

        js_init_data = (
            Selector(text=html_content)
            .xpath("//script[@id='js-initialData']/text()")
            .get(default="")
            .strip()
        )
        if not js_init_data:
            return None

        js_init_data_dict: Dict = json.loads(js_init_data)
        users_info: Dict = (
            js_init_data_dict.get("initialState", {})
            .get("entities", {})
            .get("users", {})
        )
        if not users_info:
            return None

        creator_info: Dict = users_info.get(runtime_url_token)
        if not creator_info:
            return None

        res = ZhihuCreator(
            creator_hash=anonymize_user_id(creator_info.get("id")),
            user_nickname=mask_nickname(creator_info.get("name")),
            url_token=creator_info.get("urlToken") or runtime_url_token,
        )
        res.follows = creator_info.get("followingCount")
        res.fans = creator_info.get("followerCount")
        res.anwser_count = creator_info.get("answerCount")
        res.video_count = creator_info.get("zvideoCount")
        res.question_count = creator_info.get("questionCount")
        res.article_count = creator_info.get("articlesCount")
        res.column_count = creator_info.get("columnsCount")
        res.get_voteup_count = creator_info.get("voteupCount")
        return res

    def extract_content_list_from_creator(
        self, anwser_list: List[Dict]
    ) -> List[ZhihuContent]:
        """
        extract content list from creator
        Args:
            anwser_list:

        Returns:

        """
        if not anwser_list:
            return []

        return self._extract_content_list(anwser_list)

    def extract_answer_content_from_html(
        self, html_content: str
    ) -> Optional[ZhihuContent]:
        """
        extract zhihu answer content from html
        Args:
            html_content:

        Returns:

        """
        js_init_data: str = (
            Selector(text=html_content)
            .xpath("//script[@id='js-initialData']/text()")
            .get(default="")
        )
        if not js_init_data:
            return None
        json_data: Dict = json.loads(js_init_data)
        answer_info: Dict = (
            json_data.get("initialState", {}).get("entities", {}).get("answers", {})
        )
        if not answer_info:
            return None

        return self._extract_answer_content(
            answer_info.get(list(answer_info.keys())[0])
        )

    def extract_article_content_from_html(
        self, html_content: str
    ) -> Optional[ZhihuContent]:
        """
        extract zhihu article content from html
        Args:
            html_content:

        Returns:

        """
        js_init_data: str = (
            Selector(text=html_content)
            .xpath("//script[@id='js-initialData']/text()")
            .get(default="")
        )
        if not js_init_data:
            return None
        json_data: Dict = json.loads(js_init_data)
        article_info: Dict = (
            json_data.get("initialState", {}).get("entities", {}).get("articles", {})
        )
        if not article_info:
            return None

        return self._extract_article_content(
            article_info.get(list(article_info.keys())[0])
        )

    def extract_anwser_list_from_questions_feeds(
        self, questions_feeds: List[Dict]
    ) -> List[ZhihuContent]:
        """
        从问题下的feed中提取回答列表

        Args:
            questions_feeds (List[Dict]): 问题下的feed列表

        Returns:
            List[ZhihuContent]: 回答列表

        Yields:
            Iterator[List[ZhihuContent]]: 回答列表
        """
        if not questions_feeds:
            return []

        contents: List[ZhihuContent] = []
        for feed in questions_feeds:
            if feed.get("target_type") != zhihu_constant.ANSWER_NAME:
                continue
            content = self._extract_answer_content(feed.get("target"))
            if content:
                contents.append(content)
        return contents

    def extract_zvideo_content_from_html(
        self, html_content: str
    ) -> Optional[ZhihuContent]:
        """
        extract zhihu zvideo content from html
        Args:
            html_content:

        Returns:

        """
        js_init_data: str = (
            Selector(text=html_content)
            .xpath("//script[@id='js-initialData']/text()")
            .get(default="")
        )
        if not js_init_data:
            return None
        json_data: Dict = json.loads(js_init_data)
        zvideo_info: Dict = (
            json_data.get("initialState", {}).get("entities", {}).get("zvideos", {})
        )
        users: Dict = (
            json_data.get("initialState", {}).get("entities", {}).get("users", {})
        )
        if not zvideo_info:
            return None

        # handler user info and video info
        video_detail_info: Dict = zvideo_info.get(list(zvideo_info.keys())[0])
        if not video_detail_info:
            return None
        if isinstance(video_detail_info.get("author"), str):
            author_name: str = video_detail_info.get("author")
            video_detail_info["author"] = users.get(author_name)

        return self._extract_zvideo_content(video_detail_info)

    def extract_contents_from_homefeed(self, homefeed_res: Dict) -> List[ZhihuContent]:
        """
        extract contents from homefeed

        Args:
            homefeed_res (Dict): homefeed response data

        Returns:
            List[ZhihuContent]: contents list
        """
        if not homefeed_res:
            return []

        contents: List[ZhihuContent] = []
        homefeed_data: Dict = homefeed_res.get("data", [])
        if not homefeed_data:
            return []
        homefeed_data = [
            item.get("target") for item in homefeed_data if item.get("type") == "feed"
        ]
        for item in homefeed_data:
            if item.get("type") == zhihu_constant.ANSWER_NAME:
                contents.append(self._extract_answer_content(item))
            elif item.get("type") == zhihu_constant.ARTICLE_NAME:
                contents.append(self._extract_article_content(item))
            elif item.get("type") == zhihu_constant.VIDEO_NAME:
                contents.append(self._extract_zvideo_content(item))
        return contents


def judge_zhihu_url(note_detail_url: str) -> str:
    """
    judge zhihu url type
    Args:
        note_detail_url:
            eg1: https://www.zhihu.com/question/123456789/answer/123456789 # answer
            eg2: https://www.zhihu.com/p/123456789 # article
            eg3: https://www.zhihu.com/zvideo/123456789 # zvideo
            eg4: https://www.zhihu.com/question/659910649 # question

    Returns:

    """
    if "/answer/" in note_detail_url:
        return zhihu_constant.ANSWER_NAME
    elif "/p/" in note_detail_url:
        return zhihu_constant.ARTICLE_NAME
    elif "/zvideo/" in note_detail_url:
        return zhihu_constant.VIDEO_NAME
    elif "/question/" in note_detail_url:
        return zhihu_constant.QUESTION_NAME
    else:
        return ""
