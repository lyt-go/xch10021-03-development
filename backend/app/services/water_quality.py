"""水质监测领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class WaterQualityService(BaseModuleService):
    MODULE = "water_quality"
    ENTITY = "水质数据"
    OPERATION_TERM = "采集数据"
    ACTION_HOLD = None
    LIST_FIELDS = ["监测站点", "水温读数", "盐度读数", "溶解氧", "pH值", "浊度", "监测时间", "备注说明"]
    REQUIRED_FIELDS = ["监测站点", "水温读数", "盐度读数"]
    STATUS_ORDER = ["待采集", "已采集", "已上传", "异常数据"]
    ACTION_RULES = {"采集数据": "已采集", "上传数据": "已上传", "标记异常": "异常数据"}
    NEGATIVE_ACTIONS = []
