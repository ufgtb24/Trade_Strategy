<template>
  <!-- 下拉里一种通知的明细(小块自己的下拉、合成的 notices N 下拉里各一节都是它);testid 是 <小块的 testid>-list -->
  <div class="detail" :data-testid="`${tid}-list`">
    <template v-if="kind === 'save'">
      <div class="dline" :title="tipText(SAVE_TIP)">
        <span class="key">save</span><span class="val strong">rejected</span>
      </div>
      <div v-for="(r, i) in ann.saveError ?? []" :key="i" class="dline" data-testid="notice-save-reason"
           :title="r.message_bi ? tipText(r.message_bi) : rawTip(r.message)">
        <span class="val">{{ r.code }}</span>
        <template v-if="boxOf(r)">
          <span class="key">box</span>
          <span v-if="boxOf(r)!.feature" class="biz">{{ ann.nameOf(boxOf(r)!.feature) }}</span>
          <span class="key">{{ boxOf(r)!.start }} – {{ boxOf(r)!.end }}</span>
        </template>
        <template v-if="sampleOf(r)">
          <span class="key">sample</span><span class="key">{{ sampleOf(r) }}</span>
        </template>
      </div>
      <div class="dline foot">
        <button type="button" class="ok" data-testid="notice-save-ok" :title="tipText(SAVE_OK_TIP)"
                @click="ann.saveError = null">ok</button>
      </div>
    </template>

    <div v-else-if="kind === 'annotations'" class="dline" :title="rawTip(ann.loadError)">
      <span class="key">annotations</span><span class="val">{{ ann.status }}</span>
    </div>

    <div v-else-if="kind === 'fingerprint'" class="dline" :title="tipText(fingerprintTip)">
      <span class="key">data_fingerprint</span><span class="val">mismatched</span>
    </div>

    <template v-else-if="kind === 'conflict'">
      <div class="dline" :title="tipText(CONFLICT_TIP)">
        <span class="key">conflict</span><span class="val">×{{ ann.newConflicts.length }}</span>
      </div>
      <div v-for="c in ann.newConflicts" :key="c.later.ref" class="dline">
        <span class="key">{{ c.kind }}</span>
        <span v-if="label(c)" class="biz">{{ label(c) }}</span>
        <span v-else-if="feedbackLabel(c)" class="val">{{ feedbackLabel(c) }}</span>
        <span class="key" :title="tipText(LATER_TIP)">later</span><span class="val">{{ c.later.machine }} {{ when(c.later.ts) }}</span>
        <span class="key" :title="tipText(EARLIER_TIP)">earlier</span><span class="val">{{ c.earlier ? `${c.earlier.machine} ${when(c.earlier.ts)}` : '—' }}</span>
      </div>
      <div class="dline foot">
        <button type="button" class="ok" data-testid="notice-conflict-ok" :title="tipText(CONFLICT_OK_TIP)"
                @click="ann.ackConflicts()">ok</button>
      </div>
    </template>

    <template v-else-if="kind === 'same_name'">
      <div class="dline" :title="tipText(SAME_NAME_TIP)">
        <span class="key">same_name</span><span class="val">×{{ ann.sameName?.length ?? 0 }}</span>
      </div>
      <div v-for="x in ann.sameName ?? []" :key="x.fid" class="dline" data-testid="notice-same-name-row">
        <span class="biz" data-testid="notice-same-name-feature">{{ x.name }}</span>
        <span class="key" data-testid="notice-same-name-places" :title="tipText(SAME_NAME_PLACES_TIP)">places {{ x.places }}</span>
      </div>
      <div class="dline foot">
        <button type="button" class="ok" data-testid="notice-same-name-ok" :title="tipText(SAME_NAME_OK_TIP)"
                @click="ann.ackSameName()">ok</button>
      </div>
    </template>

    <template v-else-if="kind === 'url' && links.problem">
      <div class="dline" :title="tipText(urlTip)">
        <span class="key">url</span>
        <template v-if="links.problem.code === 'not_found'">
          <span class="key">{{ links.problem.kind }}</span>
          <span v-if="links.problem.kind === 'pattern'" class="biz">{{ links.problem.id }}</span>
          <span v-else class="key">{{ links.problem.id }}</span>
        </template>
        <template v-else-if="links.problem.code === 'compare_unavailable'">
          <span class="key">pattern</span><span class="biz">{{ links.problem.pattern }}</span>
        </template>
        <span class="val">{{ links.problem.code }}</span>
      </div>
      <div class="dline foot">
        <button type="button" class="ok" data-testid="notice-url-ok" :title="tipText(URL_OK_TIP)"
                @click="links.problem = null">ok</button>
      </div>
    </template>

    <template v-else-if="kind === 'dormant_drafts'">
      <div class="dline" :title="tipText(DORMANT_TIP)">
        <span class="key">dormant_drafts</span><span class="val">×{{ view.dormantDrafts.length }}</span>
      </div>
      <div v-for="d in view.dormantDrafts" :key="d.pid" class="dline" data-testid="dormant-draft">
        <span class="key">{{ d.pid }}</span>
        <button type="button" class="ok" :data-testid="`dormant-restore-${d.pid}`" :title="tipText(RESTORE_TIP)"
                @click="view.restoreDormant(d.pid)">restore</button>
        <button type="button" class="ok" :data-testid="`dormant-discard-${d.pid}`" :title="tipText(DISCARD_TIP)"
                @click="view.discardWorkingCopy(d.pid)">discard</button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * 通知区下拉里一种通知的明细(小块与下拉的开关、合并见 NoticeArea.vue,分类见 noticeLayout.ts):
 * - save rejected:这次保存没通过后端的校验(比如另一台机器同步来的修改让这个框成了某个样本的成员框,改起止就越过
 *   了那个样本日)。每条原因写出 code 和它说的是哪个框、哪个样本(按重读后的状态),悬停看后端的原话;这次改动没有
 *   保存,点 ok 才收起(下一次保存也会清掉它,stores/annotation.ts 的 commit)。
 * - annotations(标注读不到:标注目录不在 / 读失败)、data_fingerprint mismatched(标注是对着另一份训练段副本做的,
 *   或本机副本没有指纹;只报出来,图照常显示):一直成立的状态,只在合成的 notices N 下拉里占一行,悬停写原因。
 * - conflict:两台机器同步前改了同一个对象,后改的那次生效。每条冲突只提示一次,点 ok 后不再出现。
 * - same_name:这个浏览器第一次读到标注时,主动引用的字和已有特征(有框、属性或定义的)同名的,列出特征名和处数:
 *   这几处算到了那个特征上(规则见 annotate/featureRecords.ts 的 upgradeSameName)。不拦,点 ok 后不再出现。
 * - url:直达链接没跟成(股票代码、样本编号或 pattern 不存在,认不出的写法,或要落在 compare 却用不了),点 ok 收起。
 * - dormant_drafts(扫描块):上次会话遗留、没扫描过的 Working Copy 草稿(休眠,未生效),逐个 restore(装回内容,
 *   图用不用它仍由参数 chip 决定,stores/view.ts 的 restoreDormant)或 discard(连同浏览器里存的一起删)。
 * 特征名、pattern 名是用户的内容,加浅灰底;其余是程序固定文字,等宽黑字。
 */
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { useViewStore } from '../stores/view'
import { findBox, findFeedback, findSample, type AnnConflict } from '../annotate/model'
import { sampleLetters, sampleTag } from '../annotate/samples'
import type { SaveProblem } from '../stores/annotation'
import { bi, rawTip, tipText } from '../i18n/tipText'
import type { ChipKind } from './noticeLayout'
import { CONFLICT_TIP, DORMANT_TIP, SAME_NAME_TIP, SAVE_TIP, useNoticeTips } from './noticeTips'

defineProps<{
  kind: ChipKind
  /** 小块的 testid(明细的 testid 是它加 -list) */
  tid: string
}>()

const ann = useAnnotationStore()
const links = useDirectLinkStore()
const view = useViewStore()
const { urlTip, fingerprintTip } = useNoticeTips()

const SAVE_OK_TIP = bi('hide; the change stays unsaved', '收起；这次改动仍没有保存')
const CONFLICT_OK_TIP = bi('seen; do not show these again', '看过了；不再显示这些')
const LATER_TIP = bi('the change in effect', '生效的那次修改')
const EARLIER_TIP = bi('the change it did not see', '它没看到的那次修改')
const SAME_NAME_PLACES_TIP = bi('places that count as this 特征 this way (feedback, samples, blind marks)',
                                '这样算到这个特征上的处数（feedback、sample、盲看标记）')
const SAME_NAME_OK_TIP = bi('seen; do not show this again in this browser', '看过了；这个浏览器里不再显示')
const URL_OK_TIP = bi('hide', '收起')
const RESTORE_TIP = bi('restore: put this draft back as the Working Copy; whether the chart uses it is still up to the params chip',
                       'restore：把这份草稿装回成 Working Copy；图用不用它仍由参数 chip 决定')
const DISCARD_TIP = bi('discard: delete this draft, including the copy kept in this browser', 'discard：删掉这份草稿，连同浏览器里存的')

/** 时间戳 20261103T091000.000Z → 2026-11-03 09:10 */
function when(ts: string): string {
  const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})/.exec(ts)
  return m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : ts
}

/** 被拒原因里提到的框(后端在 box 键里给框编号)。 */
function boxOf(r: SaveProblem) {
  const id = r.box
  return typeof id === 'string' && ann.state ? findBox(ann.state, id)?.box ?? null : null
}

/** 被拒原因里提到的样本(sample 键),写成「a ▲ 2025-02-28」。 */
function sampleOf(r: SaveProblem): string | null {
  const id = r.sample
  const hit = typeof id === 'string' && ann.state ? findSample(ann.state, id) : null
  return hit ? sampleTag(hit.sample, sampleLetters(hit.chart, ann.currentPattern).get(hit.sample.id)) : null
}

function label(c: AnnConflict): string | null {
  if (c.kind === 'feature') return ann.nameOf(c.id)
  if (c.kind === 'pattern') return c.id
  return null
}

/** 冲突的是一条反馈:写成「股票 起 – 止」(按眼下的状态;已被删为 null)。 */
function feedbackLabel(c: AnnConflict): string | null {
  if (c.kind !== 'feedback' || !ann.state) return null
  const hit = findFeedback(ann.state, c.id)
  return hit ? `${hit.chart.symbol} ${hit.feedback.start} – ${hit.feedback.end}` : null
}
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量;用户的名字加浅灰底,其余等宽黑字 */
.detail { display: flex; flex-direction: column; gap: 3px; }
.dline { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.dline.foot { margin-top: 4px; }
.key, .val, .ok { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.val.strong { font-weight: 700; }
.biz { font-size: 13px; color: var(--ink); background: var(--chip-bg); padding: 0 4px; border-radius: 3px; }
.ok { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; background: #fff; cursor: pointer; }
</style>
