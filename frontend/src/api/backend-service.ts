import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  EntryRow,
  EvidenceView,
  OverviewResult,
  PageResult,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

/** 按候选来源分组的证据卡视图（含排除样点、证据版本与历史快照）。 */
export async function loadEvidence(caseId: number): Promise<EvidenceView> {
  const response = await request(`/api/pollution_source/${caseId}/evidence`)
  if (!response.ok) throw new Error('证据卡读取失败')
  return await response.json()
}

/**
 * 固化证据快照。证据版本过期时后端返回 409，
 * 调用方据此提示排查员重新展开卡片核对，而不是静默覆盖。
 */
export async function submitEvidence(
  caseId: number,
  证据版本: string,
  提交人?: string,
): Promise<{ ok: boolean; status: number; message: string; entry?: EntryRow }> {
  const response = await request(`/api/pollution_source/${caseId}/evidence/submissions`, {
    method: 'POST',
    body: JSON.stringify({ 证据版本, 提交人 }),
  })
  if (response.status === 409) {
    const payload = (await response.json()) as { detail: string }
    return { ok: false, status: 409, message: payload.detail }
  }
  const payload = (await response.json()) as ActionResult
  return { ...payload, status: response.status }
}

/** 重新打开已提交/已确认案件，原采用样点、快照与后补读数全部保留。 */
export async function reopenCase(caseId: number): Promise<ActionResult> {
  return runAction('pollution_source', caseId, '重新排查')
}

/** 化验更正读数；后端保留原值并关联已采用该样点的排查案件。 */
export async function correctReading(
  sampleId: number,
  payload: { 指标: string; 更正后读数: string; 更正人?: string; 原因?: string },
): Promise<ActionResult> {
  const response = await request(
    `/api/pollution_source/sediment/${sampleId}/reading-corrections`,
    { method: 'POST', body: JSON.stringify(payload) },
  )
  return await response.json()
}

/** 单条业务记录详情（用于样点复核详情与历史更正回看）。 */
export async function loadEntry(key: string, id: number): Promise<EntryRow> {
  const response = await request(`/api/${key}/${id}`)
  if (!response.ok) throw new Error('业务记录读取失败')
  return await response.json()
}
