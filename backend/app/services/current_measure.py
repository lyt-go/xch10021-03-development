"""海流测量领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CurrentMeasureService(BaseModuleService):
    MODULE = "current_measure"
    ENTITY = "海流数据"
    OPERATION_TERM = "开始测量"
    ACTION_HOLD = None
    LIST_FIELDS = ["测量站点", "流速数据", "流向数据", "测量层次", "测量方法", "测量人", "测量时间", "备注说明"]
    REQUIRED_FIELDS = ["测量站点", "流速数据", "流向数据"]
    STATUS_ORDER = ["待测量", "已测量", "已校验", "数据异常"]
    ACTION_RULES = {"开始测量": "已测量", "提交数据": "已校验", "校验数据": "数据异常"}
    NEGATIVE_ACTIONS = []
