"""沉积物分析领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SedimentAnalysisService(BaseModuleService):
    MODULE = "sediment_analysis"
    ENTITY = "沉积物样品"
    OPERATION_TERM = "开始分析"
    ACTION_HOLD = None
    LIST_FIELDS = ["采样站点", "采样深度", "粒度组成", "有机碳含量", "重金属指标", "分析人", "分析日期", "备注说明"]
    REQUIRED_FIELDS = ["采样站点", "采样深度", "粒度组成"]
    STATUS_ORDER = ["待分析", "分析中", "已提交", "已复核"]
    ACTION_RULES = {"开始分析": "分析中", "提交结果": "已提交", "复核通过": "已复核"}
    NEGATIVE_ACTIONS = []
