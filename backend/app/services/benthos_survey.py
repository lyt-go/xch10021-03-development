"""底栖生物调查领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class BenthosSurveyService(BaseModuleService):
    MODULE = "benthos_survey"
    ENTITY = "底栖生物记录"
    OPERATION_TERM = "开始调查"
    ACTION_HOLD = None
    LIST_FIELDS = ["调查站点", "底质类型", "采样工具", "物种组成", "生物量", "调查人", "调查日期", "备注说明"]
    REQUIRED_FIELDS = ["调查站点", "底质类型", "采样工具"]
    STATUS_ORDER = ["待调查", "已调查", "已鉴定", "已分析"]
    ACTION_RULES = {"开始调查": "已调查", "提交报告": "已鉴定", "鉴定分析": "已分析"}
    NEGATIVE_ACTIONS = []
