<template>
  <!-- 页头的通知区:占页头中段与 tip 之间余下的宽度(自身宽度不随内容变,页头的高度也就不随通知变),内容靠右。
       data-merged、data-undo-* 是这一步的压法(noticeLayout.ts 的 fitNotices),样式照它收起 -->
  <div ref="zoneEl" class="notice-area" data-testid="notice-area" :data-merged="fit.merged ? 1 : 0"
       :data-undo-names="fit.undo.names" :data-undo-details="String(fit.undo.detailsShown)"
       :data-undo-kind="String(fit.undo.kindShown)">
    <div ref="innerEl" class="inner">
      <!-- 各自一块(合并时整排藏起、换成 notices N)。小块、下拉、下拉里的 ok 都挂 data-feedback-keep:作答面板开着时
           点它们面板不关;mousedown.prevent:点它们不夺焦点(焦点留在正在打字的输入框里) -->
      <template v-for="c in chips" :key="c.kind">
        <span v-if="!hasDropdown(c.kind)" class="chip single" :data-testid="TID[c.kind]" data-feedback-keep
              :title="c.kind === 'annotations' ? rawTip(ann.loadError) : tipText(chipTip(c.kind))" @mousedown.prevent>{{ chipLabel(c) }}</span>
        <span v-else class="wrap single" :data-testid="TID[c.kind]">
          <button :ref="el => setOpener(c.kind, el)" type="button"
                  :class="['chip', { urgent: autoOpens(c.kind), open: pop.current === keyOf(c.kind) }]"
                  :data-testid="`${TID[c.kind]}-chip`" data-feedback-keep :title="tipText(chipTip(c.kind))"
                  @mousedown.prevent @click="toggle(keyOf(c.kind))"><template v-if="c.name !== undefined">{{ chipPieces(c, true).key }} <span
                  class="biz">{{ c.name }}</span> {{ chipPieces(c, true).rest }}</template><template v-else>{{ chipLabel(c) }}</template></button>
          <div v-if="pop.current === keyOf(c.kind)" :ref="el => setRoot(c.kind, el)"
               :class="['drop', { urgent: autoOpens(c.kind) }]" data-feedback-keep @mousedown.prevent>
            <NoticeDetail :kind="c.kind" :tid="TID[c.kind]" />
          </div>
        </span>
      </template>
      <!-- 合成的一块:下拉里把合进来的各块全列出来;被拒在里面时它也自己展开 -->
      <span v-if="mergedChip" class="wrap merged" data-testid="notice-merged">
        <button ref="mergedOpener" type="button"
                :class="['chip', { urgent: mergedChip.autoOpen, open: pop.current === MERGED_KEY }]"
                data-testid="notice-merged-chip" data-feedback-keep :title="tipText(mergedTip(mergedChip))"
                @mousedown.prevent @click="toggle(MERGED_KEY)">{{ mergedLabel(mergedChip) }}</button>
        <div v-if="pop.current === MERGED_KEY" ref="mergedRoot" :class="['drop', { urgent: mergedChip.autoOpen }]"
             data-testid="notice-merged-list" data-feedback-keep @mousedown.prevent>
          <NoticeDetail v-for="c in mergedChip.chips" :key="c.kind" class="sect" :kind="c.kind" :tid="TID[c.kind]" :head="c" />
        </div>
      </span>
      <UndoRow v-if="!scanView" :parts="fit.undo" />
    </div>
  </div>
</template>

<script lang="ts">
/** 已经自己展开过的被拒(按被拒的那份原因认):切到扫描块再回来、通知区重挂,都不再弹第二次 */
const autoOpened = new WeakSet<object>()
</script>

<script setup lang="ts">
/**
 * 页头的通知区(页头见 TopBar.vue;分类、合并与截法见 noticeLayout.ts,下拉里的明细见 NoticeDetail.vue,撤销那一行见
 * UndoRow.vue)。提示放在页头,来了提示 K 线图不被往下挤。
 *
 * - 在哪几块显示:标注块(annotate、compare、app 三种看法)显示标注的通知、别的 pattern 有轮在走(other,读
 *   stores/progress.ts 的 others)和撤销那一行;扫描块只显示扫描的通知(dormant_drafts)。通知的状态都在各自的 store
 *   里,切回标注块,没点掉的还在。点 other 只开下拉、不切 pattern(切 pattern 会改新放的 sample 归谁)。
 * - 小块的下拉照弹层共用的开关规矩(stores/popovers.ts):一个时刻只开一个(开下拉会关掉显示设置,反过来也一样)、
 *   Esc 只关下拉、点外面收回、再点小块也收回。每种小块一个 key(notice:<种类>),合成的那块是 notice:merged。
 *   下拉开着时那种通知没了(点了 ok、条件消失、换了块),下拉跟着关,免得之后点外面的一下被白白吞掉。
 * - save rejected 自己展开:来了一份新的被拒原因就打开它的下拉(合并着时打开合成的那块),每份只弹一次。不抢键盘焦点
 *   (用户可能正在 note 或作答面板里打字);正在拖框、拖反馈的竖带(鼠标键按着)时不弹,等松手再展开
 *   (pointerHeld.ts);自己展开的,点外面收回成小块时这一下照常落到下面(登记的 passThrough 只在 autoShown 时为真:
 *   用户这一下本来是要点下面的东西),用户自己点开的照别的下拉吞掉;小块留到点 ok(之后的保存不清掉它,拖框松手
 *   存下新框照样展开,见 stores/annotation.ts 的模块说明)。
 * - 宽度不够时依次压:先把小块合成 notices N,再截撤销那一行。压到哪一步按实测定:通知区自己的宽度由页头余下的宽度
 *   决定、不随内容变,每次宽度或内容变了(ResizeObserver、内容的 watch),从不压起一步步试,直到内容放得下或压到底。
 *   试的时候直接改通知区上的 data-* 属性、当场量(不经 Vue 重绘),所以试的中间步骤不会画出来;两种排法(各自一块、
 *   合成一块)一直都在 DOM 里,由样式按属性藏起一种。量不到宽度时(单元测试里)按放得下、不压。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch, type ComponentPublicInstance } from 'vue'
import { storeToRefs } from 'pinia'
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { useViewStore } from '../stores/view'
import { usePopoverStore } from '../stores/popovers'
import { useProgressStore } from '../stores/progress'
import { rawTip, tipText } from '../i18n/tipText'
import NoticeDetail from './NoticeDetail.vue'
import UndoRow from './UndoRow.vue'
import {
  FIT_LEVELS, MERGE_LEVEL, autoOpens, chipLabel, chipPieces, fitNotices, hasDropdown, mergedLabel, mergedTip, noticeChips,
  type ChipKind, type NoticeFit,
} from './noticeLayout'
import { useNoticeTips } from './noticeTips'
import { installPointerHeld, whenPointerReleased } from './pointerHeld'

const ann = useAnnotationStore()
const links = useDirectLinkStore()
const view = useViewStore()
const { scanView } = storeToRefs(view)
const pop = usePopoverStore()
const prog = useProgressStore()
const { chipTip } = useNoticeTips()
installPointerHeld()

/** 各种小块的 testid(小块按钮加 -chip,下拉里的明细加 -list;休眠草稿的叫 dormant-banner) */
const TID: Readonly<Record<ChipKind, string>> = {
  save: 'notice-save', annotations: 'notice-annotations', fingerprint: 'notice-fingerprint', conflict: 'notice-conflict',
  same_name: 'notice-same-name', url: 'notice-url', other: 'notice-other', dormant_drafts: 'dormant-banner',
}
const KINDS = Object.keys(TID) as ChipKind[]
const keyOf = (k: ChipKind) => `notice:${k}`
const MERGED_KEY = 'notice:merged'
const SAVE_KEY = keyOf('save')

const chips = computed(() => noticeChips({
  scanBlock: scanView.value,
  saveReasons: ann.saveError ? ann.saveError.length : null,
  annotations: ann.status === 'unavailable' || ann.status === 'load_failed' ? ann.status : null,
  fingerprintMismatch: !!ann.fingerprint && !ann.fingerprint.consistent,
  conflicts: ann.newConflicts.length,
  sameName: ann.sameName ? ann.sameName.length : null,
  url: !!links.problem,
  dormantDrafts: view.dormantDrafts.length,
  otherRound: prog.others.length ? { pattern: prog.others[0].pattern, step: prog.others[0].name } : null,
}))

/** 这一步压到哪(0 不压,见 noticeLayout.ts) */
const level = ref(0)
const fit = computed<NoticeFit>(() => fitNotices(chips.value, level.value))
/** 合成的那一块:只要有小块就一直在 DOM 里(不合并时由样式藏起),量宽度时两种排法都现成 */
const mergedChip = computed(() => fitNotices(chips.value, MERGE_LEVEL).merged)
const merged = computed(() => fit.value.merged !== null)

// ── 弹层登记 ─────────────────────────────────────────────
const openers = new Map<ChipKind, HTMLElement>()
const roots = new Map<ChipKind, HTMLElement>()
const mergedOpener = ref<HTMLElement | null>(null)
const mergedRoot = ref<HTMLElement | null>(null)
type El = Element | ComponentPublicInstance | null
function setOpener(k: ChipKind, el: El) {
  if (el instanceof HTMLElement) openers.set(k, el)
  else openers.delete(k)
}
function setRoot(k: ChipKind, el: El) {
  if (el instanceof HTMLElement) roots.set(k, el)
  else roots.delete(k)
}
/** 开着的是自己展开的被拒(它的下拉,或合并着时合成的那块):点外面收回时这一下落到下面 */
const autoShown = ref(false)
/** 用户点小块开关下拉 */
function toggle(key: string) {
  autoShown.value = false
  pop.toggle(key)
}
watch(() => pop.current, (cur) => { if (cur !== SAVE_KEY && cur !== MERGED_KEY) autoShown.value = false })
let offs: (() => void)[] = []
onMounted(() => {
  offs = KINDS.filter(hasDropdown).map(k => pop.register({
    key: keyOf(k), root: () => roots.get(k) ?? null, opener: () => openers.get(k) ?? null,
    get passThrough() { return autoOpens(k) && autoShown.value },
  }))
  offs.push(pop.register({
    key: MERGED_KEY, root: () => mergedRoot.value, opener: () => mergedOpener.value,
    get passThrough() { return autoShown.value },
  }))
})
onBeforeUnmount(() => { for (const off of offs) off() })

/** 开着的下拉属于通知区、但它那种通知已经没了:关上 */
watch(chips, (cs) => {
  const cur = pop.current
  if (!cur?.startsWith('notice:')) return
  if (cur === MERGED_KEY ? !cs.length : !cs.some(c => keyOf(c.kind) === cur)) pop.close(cur)
})
/** 合并、拆开时,开着的下拉换到另一种排法上 */
watch(merged, (m) => {
  const cur = pop.current
  if (m && cur?.startsWith('notice:') && cur !== MERGED_KEY) pop.open(MERGED_KEY)
  else if (!m && cur === MERGED_KEY) {
    if (chips.value.some(c => autoOpens(c.kind))) pop.open(SAVE_KEY)
    else pop.close(MERGED_KEY)
  }
})

/** 来了一份新的被拒原因:自己展开(在标注块时;按着鼠标键时等松手) */
watch([() => ann.saveError, scanView], ([err, scan]) => {
  if (!err || scan || autoOpened.has(err)) return
  autoOpened.add(err)
  whenPointerReleased(() => {
    if (ann.saveError !== err || scanView.value) return
    pop.open(merged.value ? MERGED_KEY : SAVE_KEY)
    autoShown.value = true
  })
}, { immediate: true })

// ── 按宽度压 ─────────────────────────────────────────────
const zoneEl = ref<HTMLElement | null>(null)
const innerEl = ref<HTMLElement | null>(null)

/** 把第 lv 步的压法直接写到通知区上(和模板里绑的是同一组属性) */
function apply(zone: HTMLElement, lv: number) {
  const f = fitNotices(chips.value, lv)
  zone.dataset.merged = f.merged ? '1' : '0'
  zone.dataset.undoNames = f.undo.names
  zone.dataset.undoDetails = String(f.undo.detailsShown)
  zone.dataset.undoKind = String(f.undo.kindShown)
}
/** 从不压起一步步试,停在第一个放得下的一步(或压到底) */
function refit() {
  const zone = zoneEl.value
  const inner = innerEl.value
  if (!zone || !inner) return
  let lv = 0
  for (;; lv++) {
    apply(zone, lv)
    if (lv >= FIT_LEVELS - 1 || inner.offsetWidth <= zone.clientWidth) break
  }
  level.value = lv
}
let ro: ResizeObserver | null = null
onMounted(() => {
  refit()
  if (typeof ResizeObserver !== 'undefined' && zoneEl.value) {
    ro = new ResizeObserver(() => refit())
    ro.observe(zoneEl.value)
  }
})
onBeforeUnmount(() => ro?.disconnect())
// 内容变了(来了、走了通知,撤销那一行换了,名字改了,换了块)重新试;等这一轮画好再量
watch([chips, () => ann.lastDeletion, () => ann.lastToText, () => ann.lastMerge, () => ann.state, scanView],
      () => refit(), { flush: 'post' })
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量。紧急程度不靠颜色:被拒的小块边框加粗(加粗的部分画在框外,不占高度,页头不被
   撑高)且会自己展开;其余小块普通黑边框;小块的下拉开着时下沿加一道线。撤销那一行不带框(UndoRow.vue) */
/* 高度定死:内容怎么变都不改它的高(ResizeObserver 只因宽度变才重试) */
.notice-area { flex: 1 1 0; min-width: 0; height: 22px; display: flex; justify-content: flex-end; align-items: center; }
.inner { flex: none; display: flex; align-items: center; gap: 6px; white-space: nowrap; }
.wrap { position: relative; display: inline-flex; }
.chip {
  font-family: var(--mono); font-size: 12px; line-height: 16px; color: var(--ink); padding: 1px 7px;
  border: 1.5px solid var(--ink); border-radius: 4px; background: #fff; cursor: help;
}
button.chip { cursor: pointer; }
.chip.urgent { font-weight: 700; box-shadow: 0 0 0 1.5px var(--ink); }
.chip.open { box-shadow: inset 0 -2px 0 var(--ink); }
.chip.urgent.open { box-shadow: 0 0 0 1.5px var(--ink), inset 0 -2px 0 var(--ink); }
.chip:focus:not(:focus-visible) { outline: none; }
/* other 小块上用户起的 pattern 名:自然字体、浅灰底;最长宽度同页头的 pattern 下拉,超出截短(下拉里写全) */
.biz {
  display: inline-block; max-width: 140px; overflow: hidden; text-overflow: ellipsis; vertical-align: bottom;
  font-family: system-ui, sans-serif; font-size: 12px; background: var(--chip-bg); padding: 0 4px; border-radius: 3px;
}
/* 下拉:从小块往下展开、右沿对齐小块,浮在图上;层级同显示设置弹层(DisplaySettings.vue) */
.drop {
  position: absolute; top: calc(100% + 5px); right: 0; z-index: 10000005; width: max-content; min-width: 220px; max-width: 520px;
  padding: 6px 10px 8px; background: #fff; border: 1px solid var(--ink); border-radius: 4px; white-space: normal;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22); cursor: default;
}
.drop.urgent { border-width: 2px; }
.sect + .sect { margin-top: 6px; padding-top: 6px; border-top: 1px solid var(--line); }

/* 压法:合并时藏各自一块、露出 notices N,不合并时反过来;撤销那一行照截法收起(类名见 UndoRow.vue) */
.notice-area[data-merged="1"] .single, .notice-area[data-merged="0"] .merged { display: none; }
.notice-area[data-undo-names="short"] :deep(.nm) {
  display: inline-block; max-width: 64px; overflow: hidden; text-overflow: ellipsis; vertical-align: bottom;
}
.notice-area[data-undo-names="hidden"] :deep(.nm), .notice-area[data-undo-details="false"] :deep(.dt),
.notice-area[data-undo-kind="false"] :deep(.kd) { display: none; }
</style>
