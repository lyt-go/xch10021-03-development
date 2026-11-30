"""污染源取证路由：证据卡视图、证据提交（带并发冲突保护）与化验读数更正关联。

通用资源路由负责列表/登记/动作，本路由只承载取证场景的领域接口，
跨模块编排（沉积物样点 ↔ 排查案件）在这里完成，服务层不互相持有事务。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.schemas import ActionResult
from app.services.pollution_source import EvidenceConflict, PollutionSourceService
from app.services.sediment_analysis import SedimentAnalysisService

router = APIRouter(prefix="/api/pollution_source", tags=["污染源取证"])

pollution_service = PollutionSourceService()
sediment_service = SedimentAnalysisService()


class EvidenceSubmitPayload(BaseModel):
    证据版本: str
    提交人: str | None = None
    remark: str | None = None


class ReadingCorrectionPayload(BaseModel):
    指标: str
    更正后读数: str
    更正人: str | None = None
    原因: str | None = None
    remark: str | None = None


@router.get("/{case_id}/evidence")
def get_evidence(case_id: int) -> dict[str, Any]:
    """按候选来源分组的证据卡视图，含未纳入样点的排除原因与证据版本。"""
    try:
        return pollution_service.evidence_view(case_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{case_id}/evidence/submissions", response_model=ActionResult)
def submit_evidence(case_id: int, payload: EvidenceSubmitPayload) -> ActionResult:
    """固化证据快照；证据版本变化时返回 409，禁止把旧名单与新读数静默拼组。"""
    try:
        entry, message = pollution_service.submit_evidence(
            case_id, payload.model_dump(exclude_none=True)
        )
    except EvidenceConflict as exc:
        # 409 让前端明确感知冲突，必须重新展开卡片核对而不是覆盖提交。
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if entry is None:
        return ActionResult(ok=False, message=message)
    # 事务已落库，再为每个被采用样点写入「已进入排查」的反向关联。
    latest = entry.get("证据提交", [])[-1]
    for sample_id in latest.get("采用样点id", []):
        sediment_service.link_case(int(sample_id), case_id)
    return ActionResult(ok=True, message="证据已固化为快照，排查结果已提交", entry=entry)


@router.post("/sediment/{sample_id}/reading-corrections", response_model=ActionResult)
def correct_sediment_reading(sample_id: int, payload: ReadingCorrectionPayload) -> ActionResult:
    """化验更正读数：保留原值，并关联所有已采用该样点的排查案件证据提交。"""
    entry, error = sediment_service.correct_reading(
        sample_id, payload.model_dump(exclude_none=True)
    )
    if entry is None:
        return ActionResult(ok=False, message=error)
    correction = entry["读数更正记录"][-1]
    correction_link = {
        "样点编号": entry.get("样点编号", f"S-{sample_id}"),
        **correction,
    }
    affected_cases = pollution_service.attach_correction(sample_id, correction_link)
    # 后补读数同样要在样点侧关联所有已采用它的证据提交（含本次更正前就已提交的案件）。
    for case_id in affected_cases:
        sediment_service.link_case(sample_id, case_id)
    message = (
        f"读数已更正（{correction['指标']}：{correction['更正前读数']} → "
        f"{correction['更正后读数']}），原值保留；已关联排查案件 {len(affected_cases)} 起"
    )
    return ActionResult(ok=True, message=message, entry=entry)
