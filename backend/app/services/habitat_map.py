"""栖息地制图领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class HabitatMapService(BaseModuleService):
    MODULE = "habitat_map"
    ENTITY = "栖息地图层"
    OPERATION_TERM = "提交图层"
    ACTION_HOLD = None
    LIST_FIELDS = ["图层名称", "覆盖海域", "底质类型", "植被分布", "地形特征", "制图人", "更新日期", "备注说明"]
    REQUIRED_FIELDS = ["图层名称", "覆盖海域", "底质类型"]
    STATUS_ORDER = ["待绘制", "已绘制", "已发布", "待更新"]
    ACTION_RULES = {"提交图层": "已绘制", "发布图层": "已发布", "更新图层": "待更新"}
    NEGATIVE_ACTIONS = []
