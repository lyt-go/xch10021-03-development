"""数据校准领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DataCalibrationService(BaseModuleService):
    MODULE = "data_calibration"
    ENTITY = "校准记录"
    OPERATION_TERM = "执行校准"
    ACTION_HOLD = None
    LIST_FIELDS = ["仪器编号", "校准项目", "标准值", "实测值", "偏差分析", "校准人", "校准日期", "备注说明"]
    REQUIRED_FIELDS = ["仪器编号", "校准项目", "标准值"]
    STATUS_ORDER = ["待校准", "已校准", "已确认", "不合格"]
    ACTION_RULES = {"执行校准": "已校准", "确认结果": "已确认", "标记不合格": "不合格"}
    NEGATIVE_ACTIONS = []
