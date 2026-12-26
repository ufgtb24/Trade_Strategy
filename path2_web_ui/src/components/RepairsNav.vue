<template>
  <!-- data-feedback-keep:去看板、去维修窗口,开着的作答面板不关(回来还要接着写) -->
  <div class="repairs-nav" data-testid="repairs-nav" data-feedback-keep>
    <a class="board" data-testid="board-link" :href="BOARD_URL" :target="BOARD_TAB" :title="tipText(BOARD_TIP)">board ↗</a>
    <div v-if="yours.length" class="mine">
      <a v-if="look.length" ref="openerEl" class="needs" data-testid="needs-you" :href="BOARD_URL + LOOK_HASH" :target="BOARD_TAB"
         :title="tipText(needsTip)" @click="pop.close(KEY)">needs you {{ yours.length }}</a>
      <button v-else ref="openerEl" type="button" class="needs" data-testid="needs-you" :aria-expanded="open"
              :title="tipText(needsTip)" @click="press">needs you {{ yours.length }}</button>
      <div v-if="open" ref="panelEl" class="pop" data-testid="needs-you-list" :style="{ left: `${shift}px` }">
        <SeatNote v-if="told?.key === ''" class="note top" :say="tipText(told.seat.say)" :paste="null" />
        <template v-for="(r, i) in yours" :key="i">
          <button type="button" class="row" data-testid="needs-you-row" :data-kind="r.kind" :title="tipText(rowTip(r))"
                  @click="r.to && repairs.go(keyOf(r), r.to)">
            <span class="word">{{ yoursWord(r).word }}</span>
            <span class="text"><span class="chip">{{ r.text }}</span></span>
            <span v-if="r.to" class="to">go to <span class="chip">{{ r.to.name }}</span> ↗</span>
          </button>
          <SeatNote v-if="told && told.key === keyOf(r)" class="note" :say="tipText(told.seat.say)" :paste="told.seat.paste" />
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 页头上标注工具的毛病两个按钮(流程导航末尾,FlowNav.vue;不属于哪个 pattern):
 * - board ↗:维修看板(RepairBoard.vue),另一个标签页,一直都在;已经开着的,切到那一页。
 * - needs you N:等他的几件(看改好的图、选改法……),0 件不出现。有等他看图的,点了到看板,那几行展开着(他 2026-12-26 定:那条消息在窗口里会被顶上去,
 *   看板上点开就能看)。没有的(选改法、点选择框……只能在窗口里做)直接去窗口:几件都在一个窗口的,按一下就到;牵涉几个窗口的,往下展开单子,一行
 *   一件,点哪行去哪个。去不成的、到了还要自己点标签的,在那一行下面写怎么办。
 * 单子照弹层共用的开关规矩(stores/popovers.ts,key needs-you)。页面看得见时每分钟取一次,窗口重新拿到焦点时再取(stores/repairs.ts)。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { BOARD_TAB, BOARD_URL, LOOK_HASH, seatsOf, toLook, yoursWord, type RepairRow } from '../annotate/repairs'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import { usePopoverStore } from '../stores/popovers'
import { POLL_MS } from '../stores/progress'
import { useRepairsStore } from '../stores/repairs'
import SeatNote from './SeatNote.vue'

const BOARD_TIP = bi('board: every problem of the annotation tool and whose turn it is; opens in another tab',
                     'board：标注工具的毛病每件轮到谁动；在另一个标签页打开')
const NEEDS_TIP = bi('needs you: problems of the annotation tool waiting for you. ', 'needs you：标注工具有几件在等你。')

const KEY = 'needs-you'
const repairs = useRepairsStore()
const pop = usePopoverStore()
const { yours, told } = storeToRefs(repairs)

const open = computed(() => pop.current === KEY && yours.value.length > 0)
const seats = computed(() => seatsOf(yours.value))
const only = computed(() => (seats.value.length === 1 ? seats.value[0] : null))
const look = computed(() => toLook(yours.value))
const needsTip = computed<Bi>(() => biJoin([NEEDS_TIP, look.value.length
  ? bi('Click to open the board: the ones with screenshots to look at are unfolded there', '点一下到维修看板，等你看图的几件都展开着')
  : only.value
  ? bi(`Click to go to the window 「${only.value.name}」`, `点一下到「${only.value.name}」窗口去`)
  : bi('Click to list them, then click a row to go to its window', '点一下列出来，再点哪行就到哪个窗口去')]))

const keyOf = (r: RepairRow) => `${r.kind} ${r.text}`
const rowTip = (r: RepairRow): Bi => biJoin([yoursWord(r).tip, r.quote ? bi(`\nnoted as: ${r.quote}`, `\n原话：${r.quote}`) : null])

/** 一个窗口的直接去,有话要说才展开;几个窗口的开关单子 */
async function press() {
  if (!only.value || open.value) { repairs.told = null; pop.toggle(KEY); return }
  await repairs.go(keyOf(yours.value[0]), only.value)
  if (told.value) pop.open(KEY)
}

/** 单子左沿对齐按钮;右边放不下时往左挪 */
const shift = ref(0)
watch(open, async (is) => {
  shift.value = 0
  if (!is) return
  await nextTick()
  const box = panelEl.value?.getBoundingClientRect()
  if (box) shift.value = Math.min(0, window.innerWidth - 10 - box.right)
}, { flush: 'post' })
watch(() => yours.value.length, (n) => { if (!n) pop.close(KEY) })

const openerEl = ref<HTMLElement | null>(null)           // 链接或按钮,看点了去哪
const panelEl = ref<HTMLElement | null>(null)
let offs: (() => void)[] = []
onMounted(() => {
  offs = [repairs.watch(POLL_MS), pop.register({ key: KEY, root: () => panelEl.value, opener: () => openerEl.value })]
})
onBeforeUnmount(() => { for (const off of offs) off() })
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。needs you 是页头上唯一的蓝底:有事等他才出现,和旁边的白底按钮靠冷色和深浅拉开 */
.repairs-nav, .mine { display: flex; align-items: center; gap: 8px; }
.mine { position: relative; }
.board, .needs {
  font-family: var(--mono); font-size: 12px; line-height: 16px; padding: 1px 7px; border: 1px solid var(--line-strong); border-radius: 3px;
  background: #fff; color: var(--ink); text-decoration: none; white-space: nowrap; cursor: pointer;
}
.needs { font-weight: 700; color: #fff; background: var(--blue); border-color: var(--blue); }
.needs:focus:not(:focus-visible) { outline: none; }
.pop {
  position: absolute; top: calc(100% + 7px); z-index: 10000005; width: max-content; min-width: 480px; max-width: min(720px, calc(100vw - 20px));
  max-height: calc(100vh - 60px); overflow-y: auto; padding: 4px 0; background: #fff; border: 1px solid var(--ink); border-radius: 4px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
}
.row {
  display: grid; grid-template-columns: 64px minmax(0, 1fr) auto; align-items: center; gap: 12px; width: 100%; padding: 6px 12px;
  border: none; background: none; text-align: left; font-family: var(--mono); font-size: 12px; color: var(--ink); cursor: pointer;
}
.row:hover { background: var(--hover-bg); }
.text { min-width: 0; display: flex; }
.chip {
  font-family: system-ui, sans-serif; font-size: 13px; padding: 1px 6px; border-radius: 3px; background: var(--chip-bg);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.row:hover .chip { background: #fff; }
.to { white-space: nowrap; }
.note { padding: 2px 12px 8px 88px; }
.note.top { padding: 6px 12px; }
</style>
