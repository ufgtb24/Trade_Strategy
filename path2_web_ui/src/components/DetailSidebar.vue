<template>
  <div ref="sidebarEl" class="sidebar">
    <div class="panel-name">DetailSidebar</div>
    <SelectionCard />

    <!-- 入口 A(brush 时段查询)/ 入口 D(shift+click pair 查询):query 结果卡片,叠在其余
         内容之上、互斥展示(activeDetailCard 单值)。caveats 顶部条挂在各自 response 上。 -->
    <div v-if="activeDetailCard === 'time' && timeScopeResponse" class="detail-query-card">
      <button type="button" class="close-query-btn" :title="tipText(CLOSE_TIP)" @click="closeDetailCard">×</button>
      <div v-if="timeScopeResponse.caveats.length" class="caveats-top">
        <div v-for="c in timeScopeResponse.caveats" :key="c.code" class="caveat">⚠ {{ c.message }}</div>
      </div>
      <FailedAttemptsCard
        :payload="timeScopeResponse.payload"
        :node="view.currentDiagnoseNode"
        @update:node="onDiagnoseNodeChange"
      />
    </div>
    <div v-else-if="activeDetailCard === 'pair' && pairScopeResponse" class="detail-query-card">
      <button type="button" class="close-query-btn" :title="tipText(CLOSE_TIP)" @click="closeDetailCard">×</button>
      <div v-if="pairScopeResponse.caveats.length" class="caveats-top">
        <div v-for="c in pairScopeResponse.caveats" :key="c.code" class="caveat">⚠ {{ c.message }}</div>
      </div>
      <PairDetailCard
        v-if="pairPayloadValid"
        :payload="(pairScopeResponse.payload as PairPayload)"
        @undo-swap="undoSwap"
      />
      <div v-else class="hint">scope=pair 端点未接线(见上方 caveat)</div>
    </div>

    <!-- v2 event-debug(2026-07-15) · marker 右键触发的 debug pending 卡片
         detail-debug-card 只作 hook class(不带样式) · 视觉全靠 detail-query-card 继承 -->
    <div v-else-if="activeDetailCard === 'debug' && debugTarget" class="detail-query-card detail-debug-card">
      <button type="button" class="close-query-btn" :title="tipText(CLOSE_TIP)" @click="closeDetailCard">×</button>
      <div class="debug-header">
        Debugging <b>{{ debugTarget.node_id }}</b>
        <b>{{ debugTarget.anchor }}</b>
        at bar <b>{{ debugTarget.bar }}</b>
      </div>
      <div v-if="debugPending" class="debug-spinner">
        <span class="spinner-dot"></span>
        等待 IDE 断点命中,请在 PyCharm 按 F9 继续,或点取消放弃本次 debug
      </div>
      <div v-else-if="debugError" class="debug-error">断点释放失败({{ debugError }})· 请检查后端 / 网络</div>
      <div v-else class="debug-done">断点已释放,可再次触发或关闭卡片</div>
      <button type="button" class="debug-cancel-btn"
              :title="tipText(CANCEL_DEBUG_TIP)"
              @click="onCancelDebug">
        取消
      </button>
    </div>

    <!-- 硬伤级修补:被 A2 post-filter 淘汰的残缺 hit(数据未到时恒不渲染,见 droppedHits 注释) -->
    <div v-if="droppedHits.length" class="dropped-hits-notice" :title="tipText(DROPPED_HITS_TIP)">
      ⚠ dropped_hits: {{ droppedHits.length }}
    </div>

    <!-- 漏斗总览:analysis 就绪时常驻 -->
    <template v-if="effectivePattern && effectiveAnalysis">
      <h3 class="section-title">node 漏斗</h3>
      <div v-for="node in effectivePattern.topology.nodes" :key="node.node_id">
        <div class="funnel-row"
             :class="{ 'funnel-row--selected': expandedNodeIds.has(node.node_id) && !isolated.has(node.node_id) }"
             @click="!isolated.has(node.node_id) && toggleExpand(node.node_id)">
          <!-- stream-source(孤立 node):密度徽标行 -->
          <template v-if="isolated.has(node.node_id)">
            <span class="node-label stream-source">{{ node.node_id }}</span>
            <span class="badge">原始检测 {{ detectedCount(node) }}</span>
          </template>
          <!-- pattern node(有边):完整漏斗行 -->
          <template v-else>
            <span class="node-label">{{ node.node_id }}</span>
            <span class="funnel-segment" :style="{ color: tierColor('detected', node.node_id) }">
              {{ detectedCount(node) }}
            </span>
            <span class="funnel-arrow">▸</span>
            <span class="funnel-segment" :style="{ color: tierColor('qualified', node.node_id) }">
              {{ tracedCount(node) }}
            </span>
            <span class="funnel-arrow">▸</span>
            <span class="funnel-segment" :style="{ color: tierColor('in_hit', node.node_id) }">
              {{ inHitCountForNode(node) }}
            </span>
            <span class="expand-icon">{{ expandedNodeIds.has(node.node_id) ? '▲' : '▼' }}</span>
          </template>
        </div>
        <!-- 就地展开:候选表跟在当前展开的 funnel-row 下方(spec §3.4a) -->
        <div v-if="expandedNodeIds.has(node.node_id) && !isolated.has(node.node_id) && diag"
             class="candidate-table-wrap">
          <table class="candidate-table" v-if="nodeAttr(node.node_id).length">
            <thead>
              <tr>
                <th>事件</th>
                <th v-for="cid in nodeClauseIds(node.node_id)" :key="cid">{{ cid }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="row in nodeAttr(node.node_id)"
                :key="row.instance_id"
                class="attr-row"
                :class="{ 'attr-row--selected': markedEventIds.has(row.instance_id) }"
                @click="selectCandidateRow(row.instance_id)"
              >
                <td class="cell-id" :style="{ borderLeft: `${leftWidth(row)}px solid ${leftColor(row, node.node_id)}`, paddingLeft: `${15 - leftWidth(row)}px` }">seg@{{ row.start_idx }}-{{ row.end_idx }}<span
                    v-if="markedEventIds.has(row.instance_id) && belowLevel(row)" class="row-hidden" data-testid="candidate-hidden"
                    :title="tipText(hiddenTip(view.level))"> hidden</span></td>
                <td v-for="cid in nodeClauseIds(node.node_id)" :key="cid" class="cell-clause">
                  <template v-if="row.clauses[cid]">
                    <!-- 组合子 clause:单元格聚合 n/m(kind),完整逐分支明细挂 native title;
                         全量树形展示在 K线 hover tooltip(主诊断面),此处保持表格紧凑 -->
                    <span
                      v-if="(row.clauses[cid].children?.length ?? 0) > 0"
                      :title="rawTip(combinatorDetail(row.clauses[cid]))"
                    >{{ combinatorSummary(row.clauses[cid]) }} {{ row.clauses[cid].satisfied ? '✓' : '✗' }}</span>
                    <template v-else>
                      {{ fmtValue(row.clauses[cid].measured) }}
                      <em v-if="row.clauses[cid].op"> ({{ row.clauses[cid].op }}{{ row.clauses[cid].threshold }})</em>
                      {{ row.clauses[cid].satisfied ? '✓' : '✗' }}
                    </template>
                  </template>
                  <template v-else>—</template>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="hint">无候选数据</div>
        </div>
      </div>
    </template>

    <!-- hit 列表:analysis 就绪时常驻;点行 → 选中 hit 展开 trace + 图上高亮 -->
    <template v-if="effectivePattern && effectiveAnalysis && effectiveAnalysis.hits.length">
      <h3 class="section-title section-title--sym"
          :title="tipText(HITS_TIP)">hits</h3>
      <div
        v-for="(m, i) in hitRows" :key="m.hit_id"
        class="hit-row" :data-hit-id="m.hit_id"
        :class="{ 'hit-row--batch': rowLooks[i].led, 'hit-row--current': rowLooks[i].framed,
                  'hit-row--joined': rowLooks[i].joinNext }"
        :style="rowLooks[i].style"
        :title="rawTip(hitRowTitle(m))"
        @click="selectHitRow(m.hit_id)"
      >
        <span class="hit-span">{{ hitDayLabel(m) }}</span>
        <span v-if="m.forward_return !== undefined" class="hit-ret"
              :class="m.forward_return !== null && m.forward_return >= 0 ? 'ret-pos' : 'ret-neg'">
          ret_{{ (effectiveScan ?? scanFile?.scan)?.label_horizon }}: {{ formatForwardReturn(m.forward_return) }}
          <span v-if="view.isExploring" class="ret-live"
                :title="tipText(LIVE_RET_TIP)">†</span>
        </span>
        <span v-if="m.forward_drawdown !== undefined" class="hit-dd"
              :class="m.forward_drawdown !== null && m.forward_drawdown < 0 ? 'dd-neg' : 'dd-pos'">
          d_{{ (effectiveScan ?? scanFile?.scan)?.label_horizon }}: {{ formatForwardReturn(m.forward_drawdown) }}
          <span v-if="view.isExploring" class="ret-live"
                :title="tipText(LIVE_D_TIP)">†</span>
        </span>
        <span v-if="rowLabels.get(m.hit_id)" class="hit-diff" data-testid="hit-row-diff">{{ shortLabel(m.hit_id) }}</span>
      </div>
    </template>

    <!-- per-hit trace:选中 hit 时叠加显示 -->
    <div v-if="showTrace && selectedHit" ref="traceEl" class="hit-trace">
      <h3 class="section-title section-title--sym" :title="tipText(TRACE_TIP)">hit_trace</h3>
      <div v-if="selectedHit.forward_return !== undefined" class="ret-row">
        ret_{{ (effectiveScan ?? scanFile?.scan)?.label_horizon }}: <strong>{{ formatForwardReturn(selectedHit.forward_return) }}</strong>
        <span v-if="view.isExploring" class="ret-live"
              :title="tipText(LIVE_RET_TIP)">†</span>
      </div>
      <div v-if="selectedHit.forward_drawdown !== undefined" class="ret-row">
        d_{{ (effectiveScan ?? scanFile?.scan)?.label_horizon }}: <strong>{{ formatForwardReturn(selectedHit.forward_drawdown) }}</strong>
        <span v-if="view.isExploring" class="ret-live"
              :title="tipText(LIVE_D_TIP)">†</span>
      </div>
      <!-- node 行:可点击,高亮当前聚焦实例 focusedInstanceRef -->
      <div
        v-for="(nid, nodeKey) in selectedHit.node_index" :key="nodeKey"
        class="node-row trace-node-row"
        :class="{ 'trace-node-row--selected': isNodeSelected(nid) }"
        @click="selectNodeEvent(nid)"
      >
        <strong>{{ nodeKey }}</strong>
        <!-- 硬伤 A · node.rel "K/N ✓" 徽标(数据存在才亮,来自 diag.nodes[node].rel) -->
        <RelBadge v-if="nodeRel(nodeKey)" :ok="nodeRel(nodeKey)!.ok" :total="nodeRel(nodeKey)!.total" size="sm" />
        <span class="event-ref">{{ nid }}</span>
        <template v-if="selectedHit.predicate_trace?.where_results[nodeKey]">
          <span v-for="(w, cid) in selectedHit.predicate_trace.where_results[nodeKey]" :key="cid" class="clause">
            {{ cid }}={{ fmtValue(w.measured) }}
            <em v-if="w.op">({{ w.op }}{{ w.threshold }})</em>
            {{ w.satisfied ? '✓' : '✗' }}
          </span>
        </template>
      </div>
      <h4>边</h4>
      <div v-for="(w, key) in selectedHit.predicate_trace?.edge_results" :key="key" class="edge-row">
        {{ key }} {{ fmt(w.measured?.value, w.measured?.kind) }} {{ w.satisfied ? '✓' : '✗' }}
      </div>
    </div>

    <div v-if="!effectivePattern || !effectiveAnalysis" class="hint">hover K 线 event 看属性 · 点 bracket 看 trace · 点拓扑节点展开候选表</div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore } from '../stores/view'
import { colorOf } from '../render/colors'
import { formatForwardReturn } from '../render/visible'
import RelBadge from '../shared/RelBadge.vue'
// fmt(val, kind) 按 EdgeWitness.measured.kind 加前缀(硬伤 E · Task 13 落地接线);fmtValue 硬伤 D 数组/scalar 递归格式化
import { fmt, fmtValue } from '../shared/formatters'
import FailedAttemptsCard from './FailedAttemptsCard.vue'
import PairDetailCard from './PairDetailCard.vue'
import SelectionCard from './SelectionCard.vue'
import type { TopoNode, AttrRow, ClauseWitness, PairPayload, HitDict } from '../types'
import { buyDaysOf } from '../render/fold'
import { hitOrderOf, stackLabelTexts } from '../render/walk'
import { bi, rawTip, tipText, type Bi } from '../i18n/tipText'

const CLOSE_TIP = bi('close', '关闭')
const CANCEL_DEBUG_TIP = bi('取消 = drop this fetch; release the IDE breakpoint yourself with F9/F8; a new debug request aborts this one',
                            '取消 = 放弃本次 fetch；IDE 断点需自行 F9/F8 unblock；新 debug 请求会 abort 本次')
const DROPPED_HITS_TIP = bi('these markers belong to a consumed node; the current pattern did not fire',
                            '这些 marker 属于被消费的 node，当前 pattern 未触发')
const HITS_TIP = bi('every hit of this pattern on this symbol, ordered by its first buy point; clicking a row = clicking its bracket on the chart. '
  + 'Thick black edge: the hits the selected one is made of (adjacent rows join into one block); blue bar on the left: the hits it leads to '
  + 'that are drawn as usual on the chart (one per day); when a day has several rows, the difference is written under the date, '
  + 'in the same order as ↑ / ↓',
  '这只股票、这个 pattern 的每一次 hit，按第一个 buy point 排；点行 = 点图上的 bracket。黑粗边：选中的那一个由这几次 hit 组成'
  + '（相邻的连成一块）；左边蓝条：它牵出的、图上照常的 hit（同一天只算一次）；同一天几行时日期下面写区别，顺序和 ↑ / ↓ 一致')
/** † 的悬停:探索态下现算的 ret / d 与左栏扫描冻结的口径不同 */
const liveTip = (k: 'ret' | 'd'): Bi => bi(
  `value from 临时计算 in explore mode (Working Copy basis); not the ${k} frozen in the 扫描 that the left list shows`,
  `探索态下临时计算的值（Working Copy 口径），与左侧列表里扫描冻结的 ${k} 口径不同`)
const LIVE_RET_TIP = liveTip('ret')
const LIVE_D_TIP = liveTip('d')
const TRACE_TIP = bi("trace of the selected hit: whether each node's where and each 边 holds",
                     '选中这次 hit 的留痕：各 node 的 where、各条边是否成立')
/** 候选表行在当前显示档位下不画时的悬停 */
const hiddenTip = (level: string): Bi => bi(`not drawn at 显示档位 ${level}; switch the 显示档位 buttons to see it`,
                                            `显示档位 ${level} 下不画；切换显示档位按钮才能看到`)

const view = useViewStore()
const {
  selectedHit, effectivePattern, effectiveAnalysis,
  diag, isolated, inHitIds, inHitEventIds, qualifiedIds, nodeColors, focusedInstanceRef, scanFile, effectiveScan,
  activeDetailCard, timeScopeResponse, pairScopeResponse,
  debugPending, debugTarget, debugError,
  showTrace, expandedNodeIds, markedEventIds,   // Task 4 新增(集合版)
  focusedHitId,   // watch 滚动 trace 用
  barDates, endNode,
} = storeToRefs(view)

// hit 列表:按第一个买入日(没有买入日取终点)排、行上写这一天的日期(bracket 折叠后一行有几十次 hit,圈号会重号)。
// 同一天的几行按 hit 的先后(和图上 ↑ / ↓ 换同一天的几次同一顺序),行尾写和显示栏 diff 格同一个区别标签。
// 标法跟着图上的选中走(stores/view.ts 的 highlight):选中的那一个由哪几次 hit 组成,那几行黑粗边(一次 hit → 它自己;
// 买点日 → 那个 ▼ 上的几次;一族 → 全族;相邻的连成一块框,不相邻的分段框);它牵出的、图上照常的 hit(同一天只算一次)
// 行左挂中蓝竖条;同一层不标。
const hitDays = computed<Map<string, number>>(() => {
  const byId = new Map((effectiveAnalysis.value?.events ?? []).map(e => [e.instance_id, e]))
  return new Map((effectiveAnalysis.value?.hits ?? [])
    .map(m => [m.hit_id, buyDaysOf(m, byId, endNode.value)[0] ?? m.end_idx]))
})
const hitRows = computed<HitDict[]>(() => {
  const hits = effectiveAnalysis.value?.hits ?? []
  const days = hitDays.value
  const order = hitOrderOf(hits)
  const rank = (id: string) => order.get(id) ?? Number.MAX_SAFE_INTEGER
  return hits.map(m => ({ m, d: days.get(m.hit_id) ?? m.end_idx }))
    .sort((a, b) => a.d - b.d || rank(a.m.hit_id) - rank(b.m.hit_id)).map(x => x.m)
})
/** 同一天几行时各行的区别标签(和显示栏 diff 格同一套写法);分不出的不写 */
const rowLabels = computed<Map<string, string>>(() => {
  const out = new Map<string, string>()
  const hits = effectiveAnalysis.value?.hits ?? []
  const events = effectiveAnalysis.value?.events ?? []
  const byId = new Map(events.map(e => [e.instance_id, e]))
  const hitsById = new Map(hits.map(m => [m.hit_id, m]))
  const topo = effectivePattern.value?.topology
  const nodeOrder = (topo?.nodes ?? []).map(n => n.node_id)
  const anchorFields = [...new Set((topo?.edges ?? []).map(e => e.anchor_field).filter((f): f is string => !!f))]
  const groups = new Map<number, string[]>()
  for (const m of hitRows.value) {
    const d = hitDays.value.get(m.hit_id) ?? m.end_idx
    const g = groups.get(d)
    if (g) g.push(m.hit_id)
    else groups.set(d, [m.hit_id])
  }
  for (const ids of groups.values()) {
    if (ids.length < 2) continue
    const ls = stackLabelTexts(ids.map(hitId => ({ hitId, instanceId: null })), hitsById, byId, nodeOrder,
                               anchorFields, barDates.value)
    ids.forEach((id, i) => { if (ls[i]) out.set(id, ls[i]) })
  }
  return out
})
/**
 * 侧栏里的区别写短日期(`step→11-21`):侧栏窄,全写会把能分开几行的日期截掉。同一天的几行日子都在同一年时去掉年份,
 * 跨年才写全;全文(和显示栏一样的写法)在行的悬停里。
 */
const shortLabels = computed<Map<string, string>>(() => {
  const out = new Map<string, string>()
  const groups = new Map<number, string[]>()
  for (const [id] of rowLabels.value) {
    const m = (effectiveAnalysis.value?.hits ?? []).find(h => h.hit_id === id)
    const d = m ? hitDays.value.get(id) ?? m.end_idx : -1
    const g = groups.get(d)
    if (g) g.push(id)
    else groups.set(d, [id])
  }
  const DATE = /\b(\d{4})-(\d{2}-\d{2})\b/g
  for (const ids of groups.values()) {
    const years = new Set(ids.flatMap(id => [...rowLabels.value.get(id)!.matchAll(DATE)].map(x => x[1])))
    for (const id of ids) {
      const full = rowLabels.value.get(id)!
      out.set(id, years.size <= 1 ? full.replace(DATE, '$2') : full)
    }
  }
  return out
})
function shortLabel(hitId: string): string { return shortLabels.value.get(hitId) ?? rowLabels.value.get(hitId) ?? '' }
const FRAME_EDGE = '#111111'
const BLUE_BAR = 'inset 3px 0 0 #1a80ba'   // 牵出的 hit:左边中蓝竖条(浅底上看得见)
/** 每一行的标法:蓝条、黑粗边;黑粗边相邻的几行连成一块(块内的行与行之间不画边、不留空) */
const rowLooks = computed(() => {
  const hl = view.highlight
  const rows = hitRows.value
  const framed = (i: number) => i >= 0 && i < rows.length && hl.frameHits.has(rows[i].hit_id)
  return rows.map((m, i) => {
    const led = hl.ledHits.has(m.hit_id)
    const f = framed(i)
    const shadows: string[] = led ? [BLUE_BAR] : []
    if (f) {
      shadows.push(`inset 2px 0 0 ${FRAME_EDGE}`, `inset -2px 0 0 ${FRAME_EDGE}`)
      if (!framed(i - 1)) shadows.push(`inset 0 2px 0 ${FRAME_EDGE}`)
      if (!framed(i + 1)) shadows.push(`inset 0 -2px 0 ${FRAME_EDGE}`)
    }
    return { led, framed: f, joinNext: f && framed(i + 1), style: shadows.length ? { boxShadow: shadows.join(', ') } : {} }
  })
})
// 悬停给这次 hit 的起止日期(不给 K 线下标)
function hitSpanTitle(m: HitDict): string {
  const d = (i: number) => barDates.value[i] ?? String(i)
  return `${d(m.start_idx)} – ${d(m.end_idx)}`
}
/** hit 行的悬停(数据):起止日期,同一天几行时再接上区别标签全文 */
function hitRowTitle(m: HitDict): string {
  const label = rowLabels.value.get(m.hit_id)
  return hitSpanTitle(m) + (label ? `  ${label}` : '')
}
function hitDayLabel(m: HitDict): string {
  const d = hitDays.value.get(m.hit_id) ?? m.end_idx
  return barDates.value[d] ?? String(d)
}

// DOM refs for scroll-to-trace
const sidebarEl = ref<HTMLElement | null>(null)
const traceEl = ref<HTMLElement | null>(null)

// 手动 toggle:点已展开 node → 折叠该行;点未展开 → 加入展开集(不折叠其他)。
function toggleExpand(nodeId: string) {
  view.toggleExpandedNode(nodeId)
}

// 当前那次 hit、标出的候选表行变了 → 滚到看得见(按键在一族几十次 hit 里走时靠它)
watch([focusedHitId, () => view.highlight, markedEventIds], () => {
  nextTick(() => {
    for (const sel of ['.hit-row--current', '.attr-row--selected']) {
      const el = sidebarEl.value?.querySelector(sel) as HTMLElement | null
      if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ block: 'nearest' })
    }
  })
})

// trace 展开时滚入视口
watch([showTrace, focusedHitId], ([show]) => {
  if (show) {
    nextTick(() => {
      if (traceEl.value && sidebarEl.value && typeof traceEl.value.scrollIntoView === 'function') {
        traceEl.value.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
      }
    })
  }
})

// ─── 计数派生(单一真相源,从 store computed 读) ────────────────────────────────

/** 某 node 所对应 band 的所有 events。band 键 = node_id;段等子事件由引擎
 * children 声明命名表直标子结构 node_id(如 tb_seg),天然独立泳道。 */
function bandEvents(node: TopoNode) {
  const events = effectiveAnalysis.value?.events ?? []
  return events.filter(e => e.node_id === node.node_id)
}

function detectedCount(node: TopoNode): number {
  return bandEvents(node).length
}

function tracedCount(node: TopoNode): number {
  // 实例流:inHitIds 集合元素为复合键,单键 has 恒 miss;改用 eventTier(实例级正确,
  // 与 KlineChart.vue marker 上色同一判定)。traced = qualified ∪ in_hit = 非 detected。
  return bandEvents(node).filter(e => view.eventTier(e) !== 'detected').length
}

function inHitCountForNode(node: TopoNode): number {
  // 实例流:同上,in_hit 档判定走 eventTier(实例级)
  return bandEvents(node).filter(e => view.eventTier(e) === 'in_hit').length
}

// ─── 着色 ─────────────────────────────────────────────────────────────────────

function tierColor(tier: 'detected' | 'qualified' | 'in_hit', nodeId: string): string {
  return colorOf(tier, nodeId, nodeColors.value)
}

// ─── 候选表 ───────────────────────────────────────────────────────────────────

// 循环体内每 node 独立取候选表数据(避免 expandedNode 单值假设)。
function nodeAttr(nodeId: string): AttrRow[] {
  return diag.value?.nodes[nodeId]?.attr ?? []
}

function nodeClauseIds(nodeId: string): string[] {
  const ids = new Set<string>()
  for (const row of nodeAttr(nodeId))
    for (const cid of Object.keys(row.clauses)) ids.add(cid)
  return [...ids]
}

/** 组合子 witness 单元格摘要:如 "1/2(or)"。 */
function combinatorSummary(w: ClauseWitness): string {
  const kids = w.children ?? []
  if (w.label === 'not') return '(not)'      // n/m 对 not 无意义(0 个子分支通过恰是 not 成立)
  const pass = kids.filter((k) => k.satisfied).length
  return `${pass}/${kids.length}(${w.label ?? '?'})`
}

/** 组合子 witness 悬停明细(native title):逐分支一行,层次用树线 ├ └ │ 显式画出
 * (与 K 线 tooltip 同款记号)。组合子行不出 n/m —— 子分支恒全量展开,数字属冗余。 */
function combinatorDetail(w: ClauseWitness, prefix = ''): string {
  const kids = w.children ?? []
  return kids.map((k, i) => {
    const last = i === kids.length - 1
    const mark = k.satisfied ? '✓' : '✗'
    const head = `${prefix}${last ? '└ ' : '├ '}${k.label ?? '?'}`
    const grand = k.children ?? []
    if (grand.length > 0) {
      return `${head} ${mark}\n` + combinatorDetail(k, prefix + (last ? '  ' : '│ '))
    }
    const opStr = k.op != null ? ` ${k.op} ${k.threshold}` : ''
    return `${head}: ${fmtValue(k.measured)}${opStr} ${mark}`
  }).join('\n')
}

/** 候选表行的 tier:先看 in_hit 实例集,再看 qualifiedIds,否则 detected。
 *  实例流:AttrRow.instance_id 直接查集(inHitEventIds/qualifiedIds 集合元素即 instance_id)。 */
function rowTier(row: AttrRow): 'in_hit' | 'qualified' | 'detected' {
  if (inHitEventIds.value.has(row.instance_id)) return 'in_hit'
  if (qualifiedIds.value.has(row.instance_id)) return 'qualified'
  return 'detected'
}
/** 选中的这一行在当前档位下画不出来(聚焦不改档位按钮,档位只由用户点):行尾写 hidden。 */
const TIER_RANK = { detected: 0, qualified: 1, in_hit: 2 } as const
function belowLevel(row: AttrRow): boolean { return TIER_RANK[rowTier(row)] < TIER_RANK[view.level] }
/** 候选表首列左侧色块色 · 走 colorOf 与副图 marker + 漏斗数字三处共用同一 API
 * leftColor 接受 nodeId 参数(template 从 v-for 传入,取代 expandedNode 单值假设) */
function leftColor(row: AttrRow, nodeId: string): string {
  return colorOf(rowTier(row), nodeId, nodeColors.value)
}
/** 色条宽度按 tier 分档:in_hit 最宽,便于色盲/低对比场景通过宽度识别层级(色恒非唯一信道)。
 * total = borderWidth + paddingLeft 保持 15px 恒定 → 文字左端在三档间对齐,只有色条本身变宽/变窄。 */
function leftWidth(row: AttrRow): number {
  const t = rowTier(row)
  return t === 'in_hit' ? 12 : t === 'qualified' ? 6 : 3
}

// ─── hit trace 双向高亮 ─────────────────────────────────────────────────────

/**
 * 硬伤 A · node 的入边关系判定汇总(K/N)。diag.nodes[node].rel 是 RelRow[](按 src class 分行);
 * 汇总 ok_count/total_src 得 RelBadge 的 {ok,total}。空数组(无关系边节点,或诊断未跑)→ null 不渲染。
 */
function nodeRel(nodeKey: string | number): { ok: number; total: number } | null {
  const rel = diag.value?.nodes[String(nodeKey)]?.rel
  if (!rel || rel.length === 0) return null
  return {
    ok: rel.reduce((sum, r) => sum + r.ok_count, 0),
    total: rel.reduce((sum, r) => sum + r.total_src, 0),
  }
}

/** hit.node_index 值为 instance_id 字符串(node 名 → 实例键),直接参与聚焦判定 */
function isNodeSelected(instanceId: string): boolean {
  return !!instanceId && instanceId === focusedInstanceRef.value
}

/** 点击 trace node 行 → focusEvent(spec §3.3 统一 action,实例级入口) */
function selectNodeEvent(instanceId: string) {
  if (instanceId) view.focusEvent(instanceId)
}

/** 点击候选表行 → focusEvent(等价图上 marker click,spec §3.3) */
function selectCandidateRow(instanceId: string) {
  view.focusEvent(instanceId)
}

/** 点击 hit 列表行 → focusHit(等价图上 bracket click,spec §3.3) */
function selectHitRow(hitId: string): void {
  view.focusHit(hitId)
}

// ── 首次穿越方向 chip(Task 5) ─────────────────────────────────────────────
// ─── Task 18 · 入口 A(brush 时段查询)+ 入口 D(shift+click pair 查询)query 卡片 ─────────
// KlineChart 触发(brush/shift+click)→ view.triggerTimeQuery/triggerPairQuery → 落地
// timeScopeResponse/pairScopeResponse + activeDetailCard,这里只负责渲染 + 关闭。

/** scope=pair 端点未接线(api.py 尚未 recompute+attach AnalysisResult,Task 17 遗留 systemic gap)
 * 时降级为 {stub:true},非真 PairPayload——'valid' in payload 探测,防裸渲染时读 undefined 字段炸模板。*/
const pairPayloadValid = computed(() =>
  !!pairScopeResponse.value && 'valid' in pairScopeResponse.value.payload)

/** 硬伤级修补:dropped_hits(A2 post-filter 淘汰的残缺 hit)已加到 path2/dag/result.py::
 * AnalysisResult,但 serialize.py 尚未序列化进前端 Analysis 契约——any-cast 防御式探测,同
 * 数据未到时恒空数组、不渲染。*/
const droppedHits = computed<unknown[]>(() => (effectiveAnalysis.value as any)?.dropped_hits ?? [])

function closeDetailCard() {
  view.clearDetailCard()   // clearDetailCard 内部已重置 currentDiagnoseNode
}

// v2 event-debug(2026-07-15) · cancel debug fetch(不 unblock IDE 断点)
function onCancelDebug() {
  view.cancelDebug()
}

/** 入口 A · node 下拉 filter。'' = 全部 · 其余**本地过滤显示**(FailedAttemptsCard
 * 按 node 过滤),不重新请求——后端 node 严格过滤会返回子集,payload 坍缩 →
 * failedNodes 坍缩 → 下拉其他 node 全置灰不可选(2026-08-10 实测)。payload 恒全量。
 * 过滤态提升到 view store(currentDiagnoseNode),供 FailedAttemptsCard 消费。*/
function onDiagnoseNodeChange(v: string) {
  view.currentDiagnoseNode = v
}
/** 卡片切离 'time'(关闭/切走 pair/candidate)→ 复位下拉,防陈旧值。
 * brush 从 'time' → 'time' 无变化、不触发此 watch,是**正确**行为:此时应沿用当前过滤,由 KlineChart 透传。*/
watch(activeDetailCard, (v) => { if (v !== 'time') view.currentDiagnoseNode = '' })
/** PairDetailCard 撤回:无 force-no-swap 查询参数(backend 按 edge 存在性确定性判定方向,
 * 非记忆用户点击史)· "撤回" 语义上只能是撤销本次查询展示,而非重新以原始顺序强制查询。*/
function undoSwap() {
  view.clearDetailCard()
}
</script>

<style scoped>
.sidebar { padding: 10px 12px; font-size: 12px; overflow-y: auto; }
.panel-name { font-weight: 700; font-size: 13px; color: #334155; padding-bottom: 6px; margin-bottom: 8px; border-bottom: 1px solid #e2e8f0; }
.section-title { font-size: 12px; font-weight: 600; color: #475569; margin: 8px 0 4px; }
.section-title--sym { font-family: var(--mono); color: var(--ink); }

.funnel-row {
  display: flex; align-items: center; gap: 6px; padding: 4px 6px;
  border-radius: 4px; cursor: default; flex-wrap: wrap;
  border: 1px solid transparent; margin-bottom: 2px;
}
.funnel-row:not(.funnel-row--stream-source) { cursor: pointer; }
.funnel-row:hover:not(.funnel-row--stream-source) { background: #f1f5f9; }
.funnel-row--selected { background: #e0f2fe; border-color: #7dd3fc; }

.node-label { font-weight: 600; min-width: 48px; color: #1e293b; }
.node-label.stream-source { color: #64748b; }
.badge { background: #e2e8f0; border-radius: 4px; padding: 1px 6px; font-size: 11px; color: #475569; }
.funnel-segment { font-weight: 700; font-size: 13px; min-width: 20px; text-align: right; }
.funnel-arrow { color: #94a3b8; font-size: 10px; }
.expand-icon { margin-left: auto; color: #94a3b8; font-size: 10px; }

.candidate-table-wrap { margin: 4px 0 8px; background: #f8fafc; border-radius: 4px; padding: 6px; }
.candidate-table { width: 100%; border-collapse: collapse; font-size: 11px; }
.candidate-table th { text-align: left; padding: 2px 6px; color: #64748b; border-bottom: 1px solid #e2e8f0; }
.attr-row { cursor: pointer; }
.attr-row:hover { background: #f1f5f9; }
.row-hidden { font-family: ui-monospace, monospace; cursor: help; }
/* 选中的那一行:黑粗边(和 hits 列表、diagnose 卡片的选中同一个样子;不靠底色)。用 outline 画在行上,
   不占 td 的边(第一格左边是档位色条,用的是行内 border-left) */
.attr-row--selected { outline: 2px solid #111111; outline-offset: -2px; }
.cell-id { padding: 2px 6px; color: #475569; white-space: nowrap; }
.cell-clause { padding: 2px 6px; }
.cell-clause em { color: #94a3b8; font-style: normal; }

.hit-row {
  display: flex; flex-wrap: wrap; align-items: center; column-gap: 8px; row-gap: 0; padding: 4px 6px;
  border-radius: 4px; cursor: pointer; border: 1px solid transparent; margin-bottom: 2px;
}
.hit-row:hover { background: #f1f5f9; }
/* 蓝条、黑粗边画在行内(box-shadow,见 rowLooks);黑粗边连成一块的几行之间不留空、不画圆角 */
.hit-row--current { border-radius: 0; }
.hit-row--joined { margin-bottom: 0; padding-bottom: 6px; }
/* 日期、ret、d 一行;区别另起一行、占满整行宽(不和 ret / d 抢宽度),不折行;整行都放不下时才截断,全文在行的悬停里 */
.hit-span { font-size: 11px; color: #475569; white-space: nowrap; flex: 1; }
.hit-diff { flex-basis: 100%; min-width: 0; font-size: 11px; color: #111111;
            font-family: ui-monospace, "JetBrains Mono", "DejaVu Sans Mono", Consolas, monospace;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hit-ret { font-weight: 700; font-size: 12px; }
.ret-pos { color: #16a34a; }
.ret-neg { color: #dc2626; }
/* forward_drawdown 显示(ret 的对偶):统一带符号百分比,负值(下行)用红,零/正值用绿;
   颜色纪律遵循全项目色盲友好约定(饱和度而非色相区分,见 .hit-ret)。 */
.hit-dd { font-weight: 700; font-size: 12px; }
.dd-neg { color: #dc2626; }
.dd-pos { color: #16a34a; }
/* Task 13 · 探索态现算 ret 上标(与 scan 冻结口径区分) */
.ret-live { color: #d97706; font-weight: 700; margin-left: 1px; }

.ret-row { margin: 4px 0; color: #334155; }
.hit-trace { margin-top: 10px; border-top: 1px solid #e2e8f0; padding-top: 8px; }
.node-row, .edge-row { margin: 4px 0; display: flex; gap: 8px; flex-wrap: wrap; }
.trace-node-row { cursor: pointer; padding: 3px 6px; border-radius: 4px; border: 1px solid transparent; }
.trace-node-row:hover { background: #f1f5f9; }
.trace-node-row--selected { background: #fef9c3 !important; border-color: #fbbf24; }
.event-ref { color: #64748b; font-size: 11px; margin-left: 4px; }
.clause em { color: #64748b; font-style: normal; }
.hint { color: #94a3b8; margin-top: 8px; }

.detail-query-card {
  position: relative; margin-bottom: 10px; padding: 8px 10px 4px;
  border: 1px solid #7dd3fc; border-radius: 6px; background: #f0f9ff;
}
.close-query-btn {
  position: absolute; top: 2px; right: 4px; border: none; background: transparent;
  cursor: pointer; font-size: 14px; line-height: 1; color: #64748b; padding: 2px 4px;
}
.caveats-top { margin: 2px 20px 6px 0; }
.caveat { font-size: 11px; color: #92400e; background: #fefcbf; border-radius: 4px; padding: 3px 6px; margin-bottom: 2px; }
.dropped-hits-notice {
  font-size: 11px; color: #92400e; background: #fefcbf; border-radius: 4px;
  padding: 4px 6px; margin-bottom: 8px;
}

/* v2 event-debug(2026-07-15) */
.debug-header {
  font-size: 13px;
  padding: 8px 12px 4px;
  color: #333;
}
.debug-spinner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  font-size: 12px;
  color: #666;
  line-height: 1.5;
}
.spinner-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  background: #4a90e2;
  border-radius: 50%;
  animation: pulse 1.2s ease-in-out infinite;
  flex-shrink: 0;
}
@keyframes pulse {
  0%, 100% { opacity: 0.3; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1.2); }
}
.debug-done {
  padding: 10px 12px;
  font-size: 12px;
  color: #4a7;
}
.debug-error {
  padding: 10px 12px;
  font-size: 12px;
  color: #c0392b;
}
.debug-cancel-btn {
  margin: 4px 12px 12px;
  padding: 6px 12px;
  background: #e74c3c;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
}
.debug-cancel-btn:hover {
  background: #c0392b;
}
</style>
