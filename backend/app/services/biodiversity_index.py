"""生物多样性评估领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class BiodiversityIndexService(BaseModuleService):
    MODULE = "biodiversity_index"
    ENTITY = "评估记录"
    OPERATION_TERM = "提交评估"
    ACTION_HOLD = None
    LIST_FIELDS = ["评估区域", "Shannon指数", "Simpson指数", "物种丰富度", "均匀度指数", "评估人", "评估日期", "备注说明"]
    REQUIRED_FIELDS = ["评估区域", "Shannon指数", "Simpson指数"]
    STATUS_ORDER = ["待评估", "已评估", "已复核", "需重算"]
    ACTION_RULES = {"提交评估": "已评估", "复核通过": "已复核", "申请重算": "需重算"}
    NEGATIVE_ACTIONS = []
