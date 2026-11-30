"""沉积物分析领域服务。

在通用资源骨架之上扩展底泥样点取证能力：
- 样点携带编号、覆盖排查区域与检测情形（空检 / 低于报告限），供污染源排查分组取证；
- 「复核拒绝」是终态，被拒绝的样点不得进入证据卡、不得参与来源确认；
- 化验更正读数只追加读数更正记录，原值始终保留，并把受影响的排查案件交给路由层关联。
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from app.services.base import BaseModuleService
from app.store import store

# 检测情形取值，前端登记与种子数据都使用这三个标准值。
SCENARIO_NORMAL = "常规"
SCENARIO_BLANK = "空检"
SCENARIO_LOW = "低于报告限"
SCENARIO_VALUES = (SCENARIO_NORMAL, SCENARIO_BLANK, SCENARIO_LOW)

REVIEW_REJECTED = "复核拒绝"


class SedimentAnalysisService(BaseModuleService):
    MODULE = "sediment_analysis"
    ENTITY = "沉积物样品"
    OPERATION_TERM = "开始分析"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "采样站点", "采样深度", "粒度组成", "样点编号", "覆盖区域",
        "有机碳含量", "重金属指标", "检测情形", "分析人", "分析日期", "备注说明",
    ]
    REQUIRED_FIELDS = ["采样站点", "采样深度", "粒度组成"]
    STATUS_ORDER = ["待分析", "分析中", "已提交", "已复核", REVIEW_REJECTED]
    ACTION_RULES = {
        "开始分析": "分析中",
        "提交结果": "已提交",
        "复核通过": "已复核",
        "复核拒绝": REVIEW_REJECTED,
    }
    NEGATIVE_ACTIONS = [REVIEW_REJECTED]

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        entry, missing = super()._create_entry(values)
        if entry is not None:
            scenario = str(values.get("检测情形") or "").strip() or SCENARIO_NORMAL
            entry["检测情形"] = scenario if scenario in SCENARIO_VALUES else SCENARIO_NORMAL
            entry["读数更正记录"] = []
            entry["关联排查"] = []
        return entry, missing

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _extract_indicator_reading(heavy_metal_text: str, indicator: str) -> str:
        """从「镉 2.4 mg/kg；铅 18.2 mg/kg」这类组合字段里取出单项指标的读数本体（不含单位）。"""
        match = re.search(
            rf"{re.escape(indicator)}\s*([0-9]*\.?[0-9]+(?:\s*[<>≤≥]=?\s*[0-9]*\.?[0-9]+)?|<\s*[0-9]*\.?[0-9]+)",
            heavy_metal_text or "",
        )
        if match:
            return match.group(1).replace(" ", "")
        # 「未检出」等非数值情形保留原文。
        fallback = re.search(
            rf"{re.escape(indicator)}\s*([^\s；;，,]+)", heavy_metal_text or "",
        )
        return fallback.group(1).strip() if fallback else ""

    def correct_reading(
        self, entry_id: int, payload: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, str]:
        """化验更正读数：保留更正前读数，返回更新后的样点；跨模块关联由路由层编排。"""
        indicator = str(payload.get("指标") or "").strip()
        new_reading = str(payload.get("更正后读数") or "").strip()
        if not indicator or not new_reading:
            return None, "指标和更正后读数均为必填项"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") not in ("已提交", "已复核"):
                return None, "仅已提交或已复核的样点允许更正读数，请先完成分析与复核流程"
            heavy_text = str(entry.get("重金属指标") or "")
            old_reading = self._extract_indicator_reading(heavy_text, indicator)
            pattern = rf"({re.escape(indicator)}\s*)[^\s；;，,]+"
            if re.search(pattern, heavy_text):
                updated_text = re.sub(pattern, rf"\g<1>{new_reading}", heavy_text, count=1)
            else:
                updated_text = (
                    f"{heavy_text}；{indicator} {new_reading}".lstrip("；") if heavy_text
                    else f"{indicator} {new_reading}"
                )
            correction = {
                "更正时间": self._now(),
                "指标": indicator,
                "更正前读数": old_reading,
                "更正后读数": new_reading,
                "更正人": str(payload.get("更正人") or entry.get("分析人") or "化验员"),
                "更正原因": str(payload.get("原因") or "").strip(),
            }
            entry.setdefault("读数更正记录", []).append(correction)
            entry["重金属指标"] = updated_text
            return entry, ""

    def link_case(self, sample_id: int, case_id: int) -> None:
        """证据提交后写入反向关联：该样点已被哪起排查案件采用。"""
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, sample_id)
            if entry is None:
                return
            linked = entry.setdefault("关联排查", [])
            if case_id not in linked:
                linked.append(case_id)
