"""海气观测领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class MeteorologicalObsService(BaseModuleService):
    MODULE = "meteorological_obs"
    ENTITY = "气象数据"
    OPERATION_TERM = "记录数据"
    ACTION_HOLD = None
    LIST_FIELDS = ["观测站点", "风速读数", "风向数据", "气温读数", "气压读数", "相对湿度", "观测时间", "备注说明"]
    REQUIRED_FIELDS = ["观测站点", "风速读数", "风向数据"]
    STATUS_ORDER = ["待观测", "已记录", "已同步", "恶劣海况"]
    ACTION_RULES = {"记录数据": "已记录", "同步上传": "已同步", "标记恶劣": "恶劣海况"}
    NEGATIVE_ACTIONS = []
