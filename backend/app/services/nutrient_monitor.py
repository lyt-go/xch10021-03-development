"""营养盐监测领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class NutrientMonitorService(BaseModuleService):
    MODULE = "nutrient_monitor"
    ENTITY = "营养盐数据"
    OPERATION_TERM = "采集水样"
    ACTION_HOLD = None
    LIST_FIELDS = ["监测站点", "硝酸盐浓度", "磷酸盐浓度", "硅酸盐浓度", "氨氮浓度", "采样深度", "监测时间", "备注说明"]
    REQUIRED_FIELDS = ["监测站点", "硝酸盐浓度", "磷酸盐浓度"]
    STATUS_ORDER = ["待采集", "已采集", "已分析", "超标预警"]
    ACTION_RULES = {"采集水样": "已采集", "提交数据": "已分析", "标记预警": "超标预警"}
    NEGATIVE_ACTIONS = []
