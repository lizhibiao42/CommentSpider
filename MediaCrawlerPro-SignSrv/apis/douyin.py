# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawlerPro-SignSrv project.
# Repository: https://github.com/MediaCrawlerPro/MediaCrawlerPro-SignSrv/blob/main/apis/douyin.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。


# -*- coding: utf-8 -*-
import logging

from tenacity import RetryError

from apis.base_handler import TornadoBaseReqHandler
from constant import DOUYIN_DEFAULT_SIGN_SERVER
from constant.error_code import ApiCode
from logic.douyin import DouyinSignLogic, DouyinWebSignLogic
from params.douyin_sign import (
    DouyinSignRequest,
    DouyinSignResponse,
    DouyinWebSignResponse,
)

logger = logging.getLogger(__name__)
dy_sign_logic = DouyinSignLogic(DOUYIN_DEFAULT_SIGN_SERVER)
dy_web_sign_logic = DouyinWebSignLogic()


class DouyinSignHandler(TornadoBaseReqHandler):
    request_model = DouyinSignRequest

    async def post(self):
        """
        处理douyin签名请求
        :return:
        """
        try:
            req: DouyinSignRequest = self.parse_params()
            if not req:
                return

            response: DouyinSignResponse = await dy_sign_logic.sign(req)
            self.return_ok(data=response, msg="success")

        except RetryError as e:
            logger.error("douyin sign error, error: %s", e.last_attempt.exception())
            return self.return_error_info(ApiCode.EXCEPTION, errmsg="douyin sign error",
                                          extra={"error": repr(e.last_attempt.exception())})

        except Exception as e:
            logger.error("douyin sign unkown error, error: %s", e)
            return self.return_error_info(ApiCode.EXCEPTION, errmsg="douyin sign error", extra={"error": repr(e)})


class DouyinWebSignHandler(TornadoBaseReqHandler):
    """a_bogus + SecSDK 组合签名（detail / post 等接口需要）。"""

    request_model = DouyinSignRequest

    async def post(self):
        try:
            req: DouyinSignRequest = self.parse_params()
            if not req:
                return

            response: DouyinWebSignResponse = await dy_web_sign_logic.sign(req)
            self.return_ok(data=response, msg="success")

        except RetryError as e:
            logger.error("douyin web sign error, error: %s", e.last_attempt.exception())
            return self.return_error_info(ApiCode.EXCEPTION, errmsg="douyin web sign error",
                                          extra={"error": repr(e.last_attempt.exception())})

        except Exception as e:
            logger.error("douyin web sign unkown error, error: %s", e)
            return self.return_error_info(ApiCode.EXCEPTION, errmsg="douyin web sign error", extra={"error": repr(e)})
