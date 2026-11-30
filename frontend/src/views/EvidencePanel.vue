<template>
  <div class="modal-backdrop" data-testid="evidence-modal" @click.self="emit('close')">
    <section class="modal evidence-modal" role="dialog" aria-modal="true" aria-label="候选来源证据卡">
      <header class="evidence-head">
        <div>
          <h3>候选来源证据卡</h3>
          <p class="page-desc">
            案件 #{{ caseId }} · {{ view?.排查区域 ?? '加载中' }} · 当前状态：{{ view?.状态 ?? '—' }}
          </p>
        </div>
        <button class="btn ghost" type="button" @click="emit('close')">关闭</button>
      </header>

      <p v-if="loading" class="evidence-loading" role="status">正在读取证据卡…</p>
      <p v-else-if="errorMessage" class="error-text" role="alert">{{ errorMessage }}</p>

      <template v-else-if="view">
        <div v-if="conflictMessage" class="conflict-banner" data-testid="conflict-banner" role="alert">
          <strong>提交冲突：</strong>{{ conflictMessage }}
          <span>页面已按最新数据刷新，请重新逐点核对后再提交。</span>
        </div>

        <p class="version-line">
          证据版本：<code data-testid="evidence-version">{{ view.证据版本 }}</code>
          <span class="muted">（样点名单或任一读数变化都会换版本，旧版本提交将被拒绝）</span>
        </p>

        <div class="evidence-groups" data-testid="evidence-groups">
          <article
            v-for="group in view.证据分组"
            :key="group.候选来源"
            class="evidence-card"
            :data-testid="`evidence-card-${group.候选来源}`"
          >
            <header class="evidence-card-head">
              <div>
                <h4>{{ group.候选来源 }}</h4>
                <p class="muted">排查区域：{{ group.排查区域 }} · 已复核样点 {{ group.样点数 }} 个</p>
              </div>
              <span
                v-for="tag in tagSummary(group)"
                :key="tag.label"
                class="tag-pill"
                :class="tag.class"
              >{{ tag.label }} × {{ tag.count }}</span>
            </header>

            <table v-if="group.样点.length" class="data-table evidence-table">
              <thead>
                <tr>
                  <th>样点编号</th>
                  <th>采样站点</th>
                  <th>重金属读数（当前）</th>
                  <th>检测情形</th>
                  <th>证据标记</th>
                  <th>读数更正</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="point in group.样点" :key="point.样点id" :data-testid="`evidence-point-${point.样点编号}`">
                  <td>{{ point.样点编号 }}</td>
                  <td>{{ point.采样站点 }}</td>
                  <td>{{ point.重金属指标 }}</td>
                  <td>{{ point.检测情形 }}</td>
                  <td>
                    <span class="tag-pill" :class="tagClass(point.证据标记)">{{ point.证据标记 }}</span>
                  </td>
                  <td>
                    <ul v-if="point.读数更正记录.length" class="correction-list">
                      <li v-for="(item, index) in point.读数更正记录" :key="index">
                        {{ item.指标 }}：{{ item.更正前读数 }} → {{ item.更正后读数 }}
                        <span class="muted">（{{ item.更正时间 }} / {{ item.更正人 }}）</span>
                      </li>
                    </ul>
                    <span v-else class="muted">无更正</span>
                  </td>
                </tr>
              </tbody>
            </table>
            <p v-else class="empty-state evidence-empty">该排查区域暂无已复核底泥样点</p>
          </article>
        </div>

        <section class="excluded-box" data-testid="excluded-samples">
          <h4>未纳入卡片的样点（逐点核对）</h4>
          <table v-if="view.排除样点.length" class="data-table evidence-table">
            <thead>
              <tr><th>样点编号</th><th>覆盖区域</th><th>复核状态</th><th>排除原因</th></tr>
            </thead>
            <tbody>
              <tr v-for="item in view.排除样点" :key="item.样点id" :data-testid="`excluded-${item.样点编号}`">
                <td>{{ item.样点编号 }}</td>
                <td>{{ item.覆盖区域 || '—' }}</td>
                <td>{{ item.复核状态 }}</td>
                <td>{{ item.排除原因 }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else class="muted">没有需要排除的相关样点。</p>
        </section>

        <section v-if="view.关联更正.length" class="linked-box" data-testid="linked-corrections">
          <h4>后补读数更正（原证据快照不变，仅关联追溯）</h4>
          <ul class="correction-list">
            <li v-for="(item, index) in view.关联更正" :key="index">
              样点 {{ item.样点编号 }} · {{ item.指标 }}：
              <del>{{ item.更正前读数 }}</del> → <strong>{{ item.更正后读数 }}</strong>
              <span class="muted">（{{ item.更正时间 }} / {{ item.更正人 }}）</span>
              <em class="snapshot-note">快照未变更：{{ item.快照是否变更 ? '是' : '否' }}</em>
            </li>
          </ul>
        </section>

        <section v-if="view.证据提交.length" class="history-box" data-testid="submission-history">
          <h4>已固化的证据提交（{{ view.证据提交.length }} 次）</h4>
          <details v-for="(submission, index) in view.证据提交" :key="index" class="submission-details">
            <summary>
              {{ submission.提交时间 }} · {{ submission.提交人 }} · 版本
              <code>{{ submission.证据版本 }}</code> · 采用样点
              {{ submission.采用样点id.length }} 个
            </summary>
            <div v-for="group in submission.证据分组快照" :key="group.候选来源" class="snapshot-group">
              <h5>{{ group.候选来源 }}（{{ group.排查区域 }}）</h5>
              <ul class="correction-list">
                <li v-for="point in group.样点" :key="point.样点id">
                  {{ point.样点编号 }} · {{ point.重金属指标 }} ·
                  <span class="tag-pill" :class="tagClass(point.证据标记)">{{ point.证据标记 }}</span>
                </li>
              </ul>
            </div>
          </details>
        </section>

        <section v-if="view.流转记录.length" class="history-box">
          <h4>案件流转记录</h4>
          <ul class="flow-list">
            <li v-for="(record, index) in view.流转记录" :key="index">
              <span class="muted">{{ record.时间 }}</span> · {{ record.动作 }} — {{ record.说明 }}
            </li>
          </ul>
        </section>

        <footer class="evidence-actions">
          <button
            v-if="view.状态 === '排查中'"
            class="btn primary"
            type="button"
            data-testid="submit-evidence"
            :disabled="submitting"
            @click="onSubmit"
          >
            {{ submitting ? '提交中…' : '核对无误，提交证据' }}
          </button>
          <button
            v-if="view.状态 === '已提交' || view.状态 === '已确认'"
            class="btn"
            type="button"
            data-testid="reopen-case"
            :disabled="submitting"
            @click="onReopen"
          >
            重新打开案件发起复核
          </button>
          <span v-if="view.状态 !== '排查中'" class="muted">
            仅排查中的案件可提交证据；已提交/已确认案件可重新打开，原样点与读数均可找回。
          </span>
        </footer>
      </template>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  loadEvidence,
  reopenCase,
  submitEvidence,
} from '@/api/backend-service'
import type { EvidenceGroup, EvidenceView } from '@/data/types'

const props = defineProps<{ caseId: number }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const view = ref<EvidenceView | null>(null)
const loading = ref(true)
const submitting = ref(false)
const errorMessage = ref('')
const conflictMessage = ref('')

async function reload() {
  loading.value = true
  errorMessage.value = ''
  try {
    view.value = await loadEvidence(props.caseId)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '证据卡读取失败'
  } finally {
    loading.value = false
  }
}

function tagClass(tag: string): string {
  if (tag === '待补证') return 'tag-warn'
  if (tag === '低值证据') return 'tag-low'
  return 'tag-valid'
}

function tagSummary(group: EvidenceGroup): { label: string; count: number; class: string }[] {
  const counts = new Map<string, number>()
  for (const point of group.样点) {
    counts.set(point.证据标记, (counts.get(point.证据标记) ?? 0) + 1)
  }
  return Array.from(counts.entries()).map(([label, count]) => ({
    label,
    count,
    class: tagClass(label),
  }))
}

async function onSubmit() {
  if (!view.value) return
  submitting.value = true
  conflictMessage.value = ''
  errorMessage.value = ''
  try {
    const result = await submitEvidence(props.caseId, view.value.证据版本)
    if (result.status === 409) {
      // 名单/读数已被另一请求改动：绝不静默拼组，强制刷新后由排查员重新核对。
      conflictMessage.value = result.message
      await reload()
      return
    }
    if (!result.ok) {
      errorMessage.value = result.message
      return
    }
    await reload()
    emit('changed')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '证据提交失败'
  } finally {
    submitting.value = false
  }
}

async function onReopen() {
  submitting.value = true
  errorMessage.value = ''
  try {
    const result = await reopenCase(props.caseId)
    if (!result.ok) {
      errorMessage.value = result.message
      return
    }
    await reload()
    emit('changed')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '重新排查失败'
  } finally {
    submitting.value = false
  }
}

onMounted(reload)
</script>
