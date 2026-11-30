"""污染源排查领域服务。

在通用资源骨架之上扩展「按候选来源分组的证据卡」取证能力：

- 每个候选来源（疑似来源）对应一张证据卡，同一证据组仅纳入覆盖该来源排查区域、
  且状态为「已复核」的底泥样点；相邻排口同号样点、未复核 / 被拒绝记录一律排除；
- 空检样点卡标记为「待补证」，确认低于报告限的样点标记为「低值证据」，
  遭到复核拒绝的样点不能参与确认来源；
- 提交结果采用快照：提交时的样点名单与读数被原样固化，后续化验更正只追加关联记录，
  绝不改写或静默拼装快照；证据版本（version）变化导致的并发冲突由上层转成 409；
- 重新打开原案件（发起复核）保留原采用样点、快照与后补读数，全部可追溯。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from app.services.base import BaseModuleService
from app.services.sediment_analysis import (
    REVIEW_REJECTED,
    SCENARIO_BLANK,
    SCENARIO_LOW,
)
from app.store import store

SEDIMENT_MODULE = "sediment_analysis"
REVIEWED_STATUS = "已复核"

# 证据标记（卡片级别）。
TAG_NORMAL = "有效证据"
TAG_BLANK = "待补证"
TAG_LOW = "低值证据"


class EvidenceConflict(Exception):
    """证据版本与排查员展开卡片时不一致：必须重新核对，禁止静默合并。"""


class PollutionSourceService(BaseModuleService):
    MODULE = "pollution_source"
    ENTITY = "排查记录"
    OPERATION_TERM = "开始排查"
    ACTION_HOLD = None
    LIST_FIELDS = ["排查区域", "污染类型", "疑似来源", "污染程度", "排查人员", "排查日期", "排查状态", "备注说明"]
    REQUIRED_FIELDS = ["排查区域", "污染类型", "疑似来源"]
    STATUS_ORDER = ["待排查", "排查中", "已提交", "已确认"]
    ACTION_RULES = {"开始排查": "排查中", "提交结果": "已提交", "确认来源": "已确认", "重新排查": "排查中"}
    NEGATIVE_ACTIONS = []

    # ------------------------------------------------------------------ 基础骨架
    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        entry, missing = super()._create_entry(values)
        if entry is not None:
            entry["候选来源"] = self._normalize_candidates(values.get("候选来源"), entry)
            entry["证据提交"] = []
            entry["关联更正"] = []
            entry["流转记录"] = []
        return entry, missing

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _normalize_candidates(
        self, raw: Any, entry: dict[str, Any] | None = None
    ) -> list[dict[str, str]]:
        """候选来源统一成 [{名称, 排查区域}]；兼容字符串与旧数据。"""
        if isinstance(raw, list) and raw:
            candidates = []
            for item in raw:
                if isinstance(item, dict) and str(item.get("名称") or "").strip():
                    candidates.append({
                        "名称": str(item["名称"]).strip(),
                        "排查区域": str(item.get("排查区域") or "").strip(),
                    })
            if candidates:
                return candidates
        # 兼容只有「疑似来源」文本的登记：默认候选区域即案件排查区域。
        fallback_area = str((entry or {}).get("排查区域") or "").strip()
        names = [part.strip() for part in str(raw or (entry or {}).get("疑似来源") or "").replace("；", ";").split(";")]
        return [
            {"名称": name, "排查区域": fallback_area}
            for name in names if name
        ]

    # ------------------------------------------------------------------ 证据视图
    def evidence_view(self, entry_id: int) -> dict[str, Any]:
        case = store.find(self.MODULE, entry_id)
        if case is None:
            raise ValueError(f"{self.ENTITY} {entry_id} 不存在或已归档")
        case.setdefault("候选来源", self._normalize_candidates(None, case))
        samples = list(store.rows(SEDIMENT_MODULE))

        groups: list[dict[str, Any]] = []
        included_ids: set[int] = set()
        for candidate in case["候选来源"]:
            area = candidate["排查区域"]
            points: list[dict[str, Any]] = []
            for sample in samples:
                if str(sample.get("覆盖区域") or "").strip() != area:
                    continue
                if sample.get("status") != REVIEWED_STATUS:
                    continue
                point = self._point_payload(sample)
                points.append(point)
                included_ids.add(int(sample["id"]))
            points.sort(key=lambda item: item["样点编号"])
            tags = {point["样点编号"]: point["证据标记"] for point in points}
            groups.append({
                "候选来源": candidate["名称"],
                "排查区域": area,
                "样点数": len(points),
                "证据标记": tags,
                "样点": points,
            })

        version = self._compute_version(case, samples)
        return {
            "案件id": int(case["id"]),
            "排查区域": case.get("排查区域", ""),
            "状态": case.get("status", ""),
            "候选来源": case["候选来源"],
            "证据分组": groups,
            "排除样点": self._excluded_samples(case, samples, included_ids),
            "证据版本": version,
            "证据提交": case.get("证据提交", []),
            "关联更正": case.get("关联更正", []),
            "流转记录": case.get("流转记录", []),
        }

    def _point_payload(self, sample: dict[str, Any]) -> dict[str, Any]:
        scenario = str(sample.get("检测情形") or "常规").strip()
        if scenario == SCENARIO_BLANK:
            tag = TAG_BLANK
        elif scenario == SCENARIO_LOW:
            tag = TAG_LOW
        else:
            tag = TAG_NORMAL
        return {
            "样点id": int(sample["id"]),
            "样点编号": str(sample.get("样点编号") or f"S-{sample['id']}"),
            "采样站点": sample.get("采样站点", ""),
            "覆盖区域": sample.get("覆盖区域", ""),
            "重金属指标": sample.get("重金属指标", ""),
            "检测情形": scenario,
            "复核状态": sample.get("status", ""),
            "证据标记": tag,
            "读数更正记录": list(sample.get("读数更正记录", [])),
        }

    def _excluded_samples(
        self,
        case: dict[str, Any],
        samples: list[dict[str, Any]],
        included_ids: set[int],
    ) -> list[dict[str, Any]]:
        """给出进入排查员视野但未纳入卡片的样点及原因，支持逐点核对。"""
        candidate_areas = {item["排查区域"] for item in case["候选来源"]}
        candidate_area_codes = {
            str(sample.get("样点编号") or "")
            for sample in samples
            if str(sample.get("覆盖区域") or "").strip() in candidate_areas
        }
        excluded: list[dict[str, Any]] = []
        for sample in samples:
            sample_id = int(sample["id"])
            if sample_id in included_ids:
                continue
            area = str(sample.get("覆盖区域") or "").strip()
            code = str(sample.get("样点编号") or "")
            if area not in candidate_areas and code not in candidate_area_codes:
                continue  # 与本案候选区域完全无关的样点不打扰排查员
            if area in candidate_areas and sample.get("status") == REVIEW_REJECTED:
                reason = "复核拒绝，不得参与来源确认"
            elif area in candidate_areas:
                reason = f"样点状态为「{sample.get('status')}」，未完成复核，暂不入卡"
            else:
                reason = f"覆盖区域为「{area or '未填写'}」，不属于本案候选来源排查区域（同号相邻排口样点）"
            excluded.append({
                "样点id": sample_id,
                "样点编号": code or f"S-{sample_id}",
                "覆盖区域": area,
                "复核状态": sample.get("status", ""),
                "排除原因": reason,
            })
        excluded.sort(key=lambda item: (item["覆盖区域"], item["样点编号"]))
        return excluded

    def _compute_version(self, case: dict[str, Any], samples: list[dict[str, Any]]) -> str:
        """版本仅由候选区域内样点的取证相关字段决定；读数更正等任一变化都会换版本。"""
        candidate_areas = {item["排查区域"] for item in case["候选来源"]}
        basis = [
            {
                "id": sample["id"],
                "编号": sample.get("样点编号"),
                "区域": sample.get("覆盖区域"),
                "状态": sample.get("status"),
                "情形": sample.get("检测情形"),
                "重金属指标": sample.get("重金属指标"),
                "读数更正记录": sample.get("读数更正记录", []),
            }
            for sample in samples
            if str(sample.get("覆盖区域") or "").strip() in candidate_areas
        ]
        encoded = json.dumps(basis, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]

    # ------------------------------------------------------------------ 证据提交
    def submit_evidence(
        self, entry_id: int, payload: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, str]:
        base_version = str(payload.get("证据版本") or "").strip()
        with store.edit(self.MODULE):
            case = store.find(self.MODULE, entry_id)
            if case is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if case.get("status") not in ("排查中",):
                return None, "仅排查中的案件可以提交证据"
            view = self.evidence_view(entry_id)
            if not base_version:
                return None, "缺少证据版本，请先展开证据卡核对后再提交"
            if base_version != view["证据版本"]:
                raise EvidenceConflict(
                    "证据版本已变化（样点名单或读数被更正），请重新打开证据卡核对后再提交"
                )
            included = [
                point
                for group in view["证据分组"]
                for point in group["样点"]
            ]
            if not included:
                return None, "候选来源排查区域内没有已复核底泥样点，暂无法形成证据提交"
            # 快照原样固化提交时刻的名单、读数与标记；之后任何更正都不改写快照。
            snapshot_groups = [
                {
                    "候选来源": group["候选来源"],
                    "排查区域": group["排查区域"],
                    "样点": [dict(point) for point in group["样点"]],
                }
                for group in view["证据分组"]
            ]
            submission = {
                "提交时间": self._now(),
                "证据版本": view["证据版本"],
                "提交人": str(payload.get("提交人") or case.get("排查人员") or "排查员"),
                "采用样点id": sorted(point["样点id"] for point in included),
                "证据分组快照": snapshot_groups,
            }
            case.setdefault("证据提交", []).append(submission)
            case["status"] = "已提交"
            case["pending"] = False
            case.setdefault("流转记录", []).append({
                "时间": submission["提交时间"],
                "动作": "提交结果",
                "说明": f"固化证据快照，采用样点 {len(included)} 个，版本 {view['证据版本']}",
            })
            # 反向关联由路由层在事务外调用沉积物服务完成，这里只返回待关联样点。
            return case, submission["提交时间"]

    # ------------------------------------------------------------------ 读数更正关联
    def attach_correction(self, sample_id: int, correction: dict[str, Any]) -> list[int]:
        """化验更正后，把更正记录关联到所有已采用该样点的排查案件，返回受影响案件。"""
        affected: list[int] = []
        with store.edit(self.MODULE):
            for case in store.rows(self.MODULE):
                adopted = self._adopted_sample_ids(case)
                if sample_id not in adopted:
                    continue
                case.setdefault("关联更正", []).append({
                    "样点id": sample_id,
                    "样点编号": correction.get("样点编号", ""),
                    "指标": correction.get("指标", ""),
                    "更正前读数": correction.get("更正前读数", ""),
                    "更正后读数": correction.get("更正后读数", ""),
                    "更正时间": correction.get("更正时间", ""),
                    "更正人": correction.get("更正人", ""),
                    "更正原因": correction.get("更正原因", ""),
                    "快照是否变更": False,
                })
                case.setdefault("流转记录", []).append({
                    "时间": correction.get("更正时间", self._now()),
                    "动作": "读数更正关联",
                    "说明": (
                        f"样点 {correction.get('样点编号', sample_id)} 的"
                        f"{correction.get('指标', '')}读数由"
                        f"{correction.get('更正前读数', '')}更正为"
                        f"{correction.get('更正后读数', '')}，原证据快照保持不变"
                    ),
                })
                affected.append(int(case["id"]))
        return affected

    @staticmethod
    def _adopted_sample_ids(case: dict[str, Any]) -> set[int]:
        ids: set[int] = set()
        for submission in case.get("证据提交", []):
            ids.update(int(value) for value in submission.get("采用样点id", []))
        return ids

    # ------------------------------------------------------------------ 动作守卫
    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"

        if action == "提交结果":
            if not entry.get("证据提交"):
                return None, "请先在证据卡中核对并提交候选来源证据，再提交排查结果"
        elif action == "确认来源":
            error = self._block_confirm_reason(entry)
            if error:
                return None, error
        elif action == "重新排查":
            if entry.get("status") not in ("已提交", "已确认"):
                return None, "仅已提交或已确认的案件可以重新打开发起复核"

        result, message = super()._run_action(entry_id, action)
        if result is not None and action == "重新排查":
            result["pending"] = True
            result.setdefault("流转记录", []).append({
                "时间": self._now(),
                "动作": "重新排查",
                "说明": "案件重新打开，原采用样点、证据快照与后补读数均保留可查",
            })
        return result, message

    def _block_confirm_reason(self, entry: dict[str, Any]) -> str:
        submissions = entry.get("证据提交", [])
        if not submissions:
            return "尚未提交任何证据，不能确认来源"
        latest = submissions[-1]
        sample_by_id = {
            int(sample["id"]): sample
            for sample in store.rows(SEDIMENT_MODULE)
        }
        for sample_id in latest.get("采用样点id", []):
            sample = sample_by_id.get(int(sample_id))
            if sample is None:
                return f"快照采用的样点 {sample_id} 已不存在，无法确认来源"
            if sample.get("status") == REVIEW_REJECTED:
                return (
                    f"样点 {sample.get('样点编号', sample_id)} 已被复核拒绝，"
                    "不能参与确认来源，请重新排查"
                )
        # 待补证（空检）卡片不能单独支撑来源确认，至少要有一张有效或低值证据卡。
        has_substantive = False
        for group in latest.get("证据分组快照", []):
            for point in group.get("样点", []):
                if point.get("证据标记") in (TAG_NORMAL, TAG_LOW):
                    has_substantive = True
        if not has_substantive:
            return "现有证据均为待补证（空检）样点，缺少可支撑来源确认的证据"
        return ""
