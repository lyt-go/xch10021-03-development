"""协作单位领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CooperationUnitService(BaseModuleService):
    MODULE = "cooperation_unit"
    ENTITY = "协作档案"
    OPERATION_TERM = "确认协作"
    ACTION_HOLD = None
    LIST_FIELDS = ["单位名称", "协作内容", "协作周期", "联系人", "联系方式", "登记人", "协作状态", "备注说明"]
    REQUIRED_FIELDS = ["单位名称", "协作内容", "协作周期"]
    STATUS_ORDER = ["待确认", "已确认", "协作中", "已结束"]
    ACTION_RULES = {"确认协作": "已确认", "启动协作": "协作中", "结束协作": "已结束"}
    NEGATIVE_ACTIONS = []
