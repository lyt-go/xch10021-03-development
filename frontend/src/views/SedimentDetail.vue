<template>
  <div class="modal-backdrop" data-testid="sediment-modal" @click.self="emit('close')">
    <section class="modal" role="dialog" aria-modal="true" aria-label="底泥样点详情">
      <header class="evidence-head">
        <div>
          <h3>底泥样点详情</h3>
          <p class="page-desc">{{ row.样点编号 ?? row.id }} · 覆盖区域：{{ row.覆盖区域 ?? '—' }} · 状态：{{ row.status }}</p>
        </div>
        <button class="btn ghost" type="button" @click="emit('close')">关闭</button>
      </header>

      <dl class="detail-grid">
        <template v-for="field in detailFields" :key="field">
          <dt>{{ field }}</dt>
          <dd>{{ (row[field] ?? '—') || '—' }}</dd>
        </template>
        <dt>当前复核状态</dt>
        <dd>{{ row.status }}</dd>
      </dl>

      <section class="history-box">
        <h4>读数更正记录（原值全程保留）</h4>
        <ul v-if="corrections.length" class="correction-list" data-testid="correction-history">
          <li v-for="(item, index) in corrections" :key="index">
            {{ item.更正时间 }} · {{ item.更正人 }} · {{ item.指标 }}：
            <del>{{ item.更正前读数 }}</del> → <strong>{{ item.更正后读数 }}</strong>
            <span v-if="item.更正原因" class="muted">（{{ item.更正原因 }}）</span>
          </li>
        </ul>
        <p v-else class="muted">暂无读数更正。</p>
      </section>

      <section class="history-box">
        <h4>已进入的排查案件</h4>
        <p v-if="linkedCases.length" class="muted">案件编号：{{ linkedCases.join('、') }}</p>
        <p v-else class="muted">尚未被任何排查证据提交采用。</p>
      </section>

      <section v-if="canCorrect" class="correction-form" data-testid="correction-form">
        <h4>化验更正读数</h4>
        <p class="muted">仅已提交或已复核样点可更正；更正后自动关联已采用该样点的排查案件，原证据快照不变。</p>
        <form class="analysis-form" @submit.prevent="onCorrect">
          <label>
            指标
            <input v-model="form.指标" data-testid="correction-indicator" placeholder="如：镉" required />
          </label>
          <label>
            更正后读数
            <input v-model="form.更正后读数" data-testid="correction-value" placeholder="如：0.7" required />
          </label>
          <label>
            更正人
            <input v-model="form.更正人" :placeholder="String(row.分析人 ?? '化验员')" />
          </label>
          <label class="correction-reason">
            更正原因
            <input v-model="form.原因" placeholder="如：复测后修正" />
          </label>
          <button class="btn primary" type="submit" data-testid="submit-correction" :disabled="saving">
            {{ saving ? '提交中…' : '提交更正' }}
          </button>
        </form>
      </section>
      <p v-else class="muted">当前状态（{{ row.status }}）不允许更正读数，请先完成分析与复核流程。</p>

      <div v-if="message" class="evidence-foot" :class="messageError ? 'error-text' : 'ok-text'">
        {{ message }}
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'

import { correctReading } from '@/api/backend-service'
import { moduleMeta } from '@/data/modules'
import type { EntryRow, ReadingCorrection } from '@/data/types'

const props = defineProps<{ row: EntryRow }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const meta = moduleMeta('sediment_analysis')
const detailFields = meta.fields

const corrections = computed<ReadingCorrection[]>(
  () => (props.row.读数更正记录 as ReadingCorrection[] | undefined) ?? [],
)
const linkedCases = computed<number[]>(
  () => (props.row.关联排查 as number[] | undefined) ?? [],
)
const canCorrect = computed(() => ['已提交', '已复核'].includes(String(props.row.status)))

const form = reactive({ 指标: '镉', 更正后读数: '', 更正人: '', 原因: '' })
const saving = ref(false)
const message = ref('')
const messageError = ref(false)

async function onCorrect() {
  saving.value = true
  message.value = ''
  try {
    const result = await correctReading(Number(props.row.id), { ...form })
    message.value = result.message
    messageError.value = !result.ok
    if (result.ok) {
      form.更正后读数 = ''
      form.原因 = ''
      emit('changed')
    }
  } catch (error) {
    message.value = error instanceof Error ? error.message : '读数更正失败'
    messageError.value = true
  } finally {
    saving.value = false
  }
}
</script>
