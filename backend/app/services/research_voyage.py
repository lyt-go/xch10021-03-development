"""调查航次领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ResearchVoyageService(BaseModuleService):
    MODULE = "research_voyage"
    ENTITY = "航次档案"
    OPERATION_TERM = "确认出航"
    ACTION_HOLD = None
    LIST_FIELDS = ["航次编号", "调查海域", "起止日期", "调查目标", "参与人员", "船舶名称", "航次状态", "备注说明"]
    REQUIRED_FIELDS = ["航次编号", "调查海域", "起止日期"]
    STATUS_ORDER = ["策划中", "已确认", "执行中", "已完成"]
    ACTION_RULES = {"确认出航": "已确认", "开始执行": "执行中", "完成航次": "已完成"}
    NEGATIVE_ACTIONS = []
