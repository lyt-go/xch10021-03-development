/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: unknown
}

export type ReadingCorrection = {
  更正时间: string
  指标: string
  更正前读数: string
  更正后读数: string
  更正人: string
  更正原因: string
}

export type EvidencePoint = {
  样点id: number
  样点编号: string
  采样站点: string
  覆盖区域: string
  重金属指标: string
  检测情形: string
  复核状态: string
  证据标记: string
  读数更正记录: ReadingCorrection[]
}

export type EvidenceGroup = {
  候选来源: string
  排查区域: string
  样点数: number
  证据标记: Record<string, string>
  样点: EvidencePoint[]
}

export type ExcludedSample = {
  样点id: number
  样点编号: string
  覆盖区域: string
  复核状态: string
  排除原因: string
}

export type EvidenceSubmission = {
  提交时间: string
  证据版本: string
  提交人: string
  采用样点id: number[]
  证据分组快照: EvidenceGroup[]
}

export type LinkedCorrection = ReadingCorrection & {
  样点id: number
  样点编号: string
  快照是否变更: boolean
}

export type FlowRecord = {
  时间: string
  动作: string
  说明: string
}

export type EvidenceView = {
  案件id: number
  排查区域: string
  状态: string
  候选来源: { 名称: string; 排查区域: string }[]
  证据分组: EvidenceGroup[]
  排除样点: ExcludedSample[]
  证据版本: string
  证据提交: EvidenceSubmission[]
  关联更正: LinkedCorrection[]
  流转记录: FlowRecord[]
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}
