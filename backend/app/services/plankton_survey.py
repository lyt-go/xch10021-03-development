"""浮游生物调查领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class PlanktonSurveyService(BaseModuleService):
    MODULE = "plankton_survey"
    ENTITY = "浮游生物记录"
    OPERATION_TERM = "开始调查"
    ACTION_HOLD = None
    LIST_FIELDS = ["调查站点", "网具型号", "采样深度", "优势物种", "个体密度", "调查人", "调查日期", "备注说明"]
    REQUIRED_FIELDS = ["调查站点", "网具型号", "采样深度"]
    STATUS_ORDER = ["待调查", "已调查", "已鉴定", "已归档"]
    ACTION_RULES = {"开始调查": "已调查", "提交记录": "已鉴定", "鉴定物种": "已归档"}
    NEGATIVE_ACTIONS = []
