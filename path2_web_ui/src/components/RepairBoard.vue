<template>
  <main class="board" data-testid="repair-board">
    <header>
      <h1>维修看板</h1>
      <span v-if="readAt" class="read" data-testid="board-read-at" :title="tipText(READ_TIP)">最后读取 {{ clock(readAt) }}</span>
      <span v-if="failed" class="failed" data-testid="board-failed">读不到：{{ failed }}{{ readAt ? '，下面是上一次读到的' : '' }}</span>
    </header>
    <SeatNote v-if="told?.key === ''" class="top" :say="told.seat.say?.zh ?? ''" :paste="null" />
    <p v-if="readAt && !busy.length" class="none" data-testid="board-none">没有在修的，也没有等你的</p>
    <section v-for="g in shown" :key="g.group" :class="['group', g.group]" :data-testid="`board-${g.group}`">
      <h2 v-if="g.group !== 'landed'">{{ g.name }} <span class="n">{{ g.rows.length }}</span></h2>
      <button v-else type="button" class="fold" data-testid="board-landed-fold" :aria-expanded="unfolded" @click="unfolded = !unfolded">
        <span class="mark">{{ unfolded ? '▾' : '▸' }}</span>{{ g.name }} <span class="n">{{ g.rows.length }}</span>
      </button>
      <template v-if="g.group !== 'landed' || unfolded">
        <div v-for="(r, i) in g.rows" :key="i" :class="['item', { open: isOpen(r) }]" data-testid="board-row" :data-kind="r.kind">
          <div :class="['cells', { more: r.shown }]" @click="selecting() || toggle(r)">
            <span class="no" :title="tipText(noTip(r))">
              <button v-if="r.shown" type="button" class="mark" data-testid="board-open" :aria-expanded="isOpen(r)" :title="tipText(OPEN_TIP)" @click.stop="toggle(r)">{{ isOpen(r) ? '▾' : '▸' }}</button>
              <span v-else class="mark" />#{{ r.no }}</span>
            <span class="word">{{ r.word }}</span>
            <span class="text" :title="rawTip(full(r))"><span class="chip">{{ r.text }}</span></span>
            <span class="noted">{{ r.noted }} 记下</span>
            <span><button v-if="r.to" type="button" class="go" data-testid="board-go" :title="tipText(goTip(g, r, r.to))"
                          @click.stop="repairs.go(keyOf(g, r), r.to)">去「{{ r.to.name }}」 ↗</button></span>
            <span class="why">{{ r.why }}</span>
          </div>
          <SeatNote v-if="told && told.key === keyOf(g, r)" class="note" :say="told.seat.say?.zh ?? ''" :paste="told.seat.paste" />
          <div v-if="isOpen(r)" class="shown" data-testid="board-shown">
            <template v-for="(p, k) in shownParts(r.shown!)" :key="k">
              <p v-if="p.text" class="words">{{ p.text }}</p>
              <p v-else-if="lost.has(p.image!)" class="say" data-testid="board-image-lost">图打不开：只有出图的那台电脑上有，重启过也打不开。{{ again(r) }}</p>
              <a v-else :href="p.image" target="_blank" :title="tipText(IMAGE_TIP)"><img :src="p.image" alt="" @error="lost.add(p.image!)"></a>
            </template>
            <p v-if="r.kind === 'review' && r.to" class="say">{{ replyWith(g, r, r.to) }}
              <button type="button" class="go" data-testid="board-go-end" :title="tipText(goTip(g, r, r.to))"
                      @click="repairs.go(endKey(g, r), r.to)">去「{{ r.to.name }}」 ↗</button></p>
            <SeatNote v-if="told?.key === endKey(g, r)" :say="told.seat.say?.zh ?? ''" :paste="told.seat.paste" />
          </div>
        </div>
      </template>
    </section>
    <section v-if="problems.length" class="problems" data-testid="board-problems">
      <p>有 {{ problems.length }} 条记录读不出，上面没有它们：</p>
      <p v-for="p in problems" :key="p" class="why">{{ p }}</p>
    </section>
  </main>
</template>

<script setup lang="ts">
/**
 * 维修看板(board.html,单独一页,从标注页头的 board ↗ 打开):标注工具的毛病一件一行,六格——短编号、状态、哪件事、哪天记下的、去哪个窗口、
 * 为什么停在这一步;短编号和哪天记下的是他 2026-12-25 要加的。
 * 单独一页、不放进标注页面,和只按轮到谁动分四组,都是他 2026-12-24 定的:一件只出现一次,不另外按窗口、按状态再列一遍。空的组不出现,
 * 「等你」排最前、蓝底,「今天换上的」折叠着。分组和写的话都是后端给的(annotate/repairs.ts)。
 * 号前面有 ▸ 的点得开(整行都能点):维修窗口给他看这件时的正文和图。那条消息在窗口里会被后面的话顶上去,从这里看就不用往上翻(他 2026-12-25 要的);
 * 开着哪几行按短编号记,自己刷新、换了组都不收。从页头 needs you 过来的(网址带 LOOK_HASH),等他看图的几行取到就展开;用过就从网址里去掉,
 * 这一页开着时他再点一次才认得出。
 * 只读,唯一的动作是去那个窗口;去不成的、到了还要自己点标签的,在那一行下面写怎么办(SeatNote.vue)。页面看得见时每 BOARD_MS 取一次。
 */
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { LOOK_HASH, rowsOf, shownParts, toLook, type RepairGroup, type RepairRow, type Seat } from '../annotate/repairs'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'
import { useRepairsStore } from '../stores/repairs'
import SeatNote from './SeatNote.vue'

/** 多久取一次(毫秒;后端一次约 0.1 秒) */
const BOARD_MS = 5_000

const repairs = useRepairsStore()
const { groups, problems, readAt, failed, told } = storeToRefs(repairs)
const unfolded = ref(false)
const opened = reactive(new Set<number>())
/** 没取到的图 */
const lost = reactive(new Set<string>())
const isOpen = (r: RepairRow) => !!r.shown && opened.has(r.no)
/** 开、收这一行。重新点开时,上次没取到的图再取一次 */
function toggle(r: RepairRow) {
  if (!r.shown || opened.delete(r.no)) return
  for (const p of shownParts(r.shown)) if (p.image) lost.delete(p.image)
  opened.add(r.no)
}
/** 正在这一行上选字:选完松手不算点它 */
const selecting = () => !!window.getSelection()?.toString()

const shown = computed(() => groups.value.filter(g => g.rows.length))
const busy = computed(() => shown.value.filter(g => g.group !== 'landed'))

const keyOf = (g: RepairGroup, r: RepairRow) => `${g.group} ${r.kind} ${r.text}`
/** 展开的末尾那个去窗口的按钮:图长,看到底了不用再翻回那一行;去不成的写在它下面 */
const endKey = (g: RepairGroup, r: RepairRow) => `${keyOf(g, r)} 末尾`
/** 放不下时截掉了的整句,连同原话 */
const full = (r: RepairRow) => (r.quote ? `${r.text}\n「${r.quote}」` : r.text)
const noTip = (r: RepairRow): Bi => bi(
  `#${r.no} stays the same until it is fixed; use it to say which one you mean\none computer takes the odd numbers, the other the even ones: a gap is not a missing one`,
  `修好为止一直是 #${r.no}，跟会话说到这件时，说这个号就行\n两台电脑一台用单数、一台用双数，中间跳过的不是漏了`)
const goTip = (g: RepairGroup, r: RepairRow, to: Seat): Bi => biJoin([
  to.say ?? bi(`bring the window 「${to.name}」 to the front`, `把「${to.name}」窗口调到最前`),
  g.group === 'held' ? bi(`\nto have it fixed, say 「修 ${r.no}」 there`, `\n想修，到那边说「修 ${r.no}」`) : null])
/** 看完怎么回:他在那个窗口回一个「好」,那边等他看图的几件都算,不止点开的这件 */
function replyWith(g: RepairGroup, r: RepairRow, to: Seat): string {
  const n = g.rows.filter(x => x.kind === 'review' && x.to?.name === to.name && x.to.session === to.session && x.to.how === to.how).length
  return `${n > 1 ? `等你看图的 ${n} 件都对` : '对'}，就到「${to.name}」回「好」；${n > 1 ? '这件' : ''}不对，说「#${r.no}」哪里不对`
}
/** 图没取到时怎么办;换上了的、没有去处的不用再看,为空 */
const again = (r: RepairRow) => !r.to ? '' : r.to.how === 'elsewhere' ? '到那台电脑上看' : `要看，到「${r.to.name}」说「#${r.no} 的图重新贴」`
const OPEN_TIP = bi('what changed and its screenshots', '改了什么和它的图')
const IMAGE_TIP = bi('click to see it full size in a new tab', '点一下，在新标签页里看原图')
const READ_TIP = bi(`read again by itself every ${BOARD_MS / 1000} seconds`, `每 ${BOARD_MS / 1000} 秒自己读一次`)
const two = (n: number) => String(n).padStart(2, '0')
const clock = (d: Date) => `${two(d.getHours())}:${two(d.getMinutes())}:${two(d.getSeconds())}`

/** 从 needs you 过来的,等下一次取到就展开等他看图的几行 */
let unfold = false
function arrive() {
  if (location.hash !== LOOK_HASH) return
  history.replaceState(null, '', location.pathname)
  unfold = true
  void repairs.refresh()
}
watch(readAt, () => {
  if (!unfold) return
  unfold = false
  for (const r of toLook(rowsOf(groups.value, 'yours'))) { opened.delete(r.no); toggle(r) }        // 开着的也重开一次:没取到的图再取
  window.scrollTo(0, 0)
})

let stop = () => {}
onMounted(() => {
  stop = repairs.watch(BOARD_MS)
  arrive()
  window.addEventListener('hashchange', arrive)
})
onBeforeUnmount(() => { stop(); window.removeEventListener('hashchange', arrive) })
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。等他的一组蓝底,和别的组靠冷色和深浅分开 */
.board { --card-line: #c8c8c4; min-height: 100vh; padding: 28px 62px 40px; background: #fafaf7; color: var(--ink); }
header { display: flex; align-items: baseline; gap: 18px; margin-bottom: 16px; }
h1 { margin: 0; font-size: 24px; }
.read, .failed, .none, .no, .noted, .why, .n, .problems p { font-family: var(--mono); }
.read, .failed { font-size: 13px; }
.failed { font-weight: 700; }
.none { font-size: 15px; }
.group { margin-bottom: 14px; border: 1px solid var(--card-line); border-radius: 6px; background: #fff; overflow: hidden; }
h2, .fold { margin: 0; padding: 9px 16px; font-family: inherit; font-size: 15px; font-weight: 700; line-height: 20px; color: var(--ink); }
.n { margin-left: 6px; }
.yours { border: 2px solid var(--blue); }
.yours h2 { color: #fff; background: var(--blue); }
.fold { display: block; width: 100%; border: none; background: none; text-align: left; cursor: pointer; }
.mark { display: inline-block; width: 18px; padding: 0; border: none; background: none; font-size: 12px; text-align: left; color: inherit; }
.more { cursor: pointer; }
.open .chip { white-space: normal; }
.shown { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; padding: 2px 16px 14px 34px; font-size: 14px; line-height: 1.6; }
.shown p { margin: 0; }
.words { padding: 4px 10px; border-radius: 3px; background: var(--chip-bg); white-space: pre-wrap; overflow-wrap: anywhere; }
.shown img { display: block; max-width: 100%; border: 1px solid var(--card-line); }
.say { font-family: var(--mono); font-size: 13px; }
.say .go { margin-left: 10px; }
.item { border-top: 1px solid var(--card-line); }
.cells { display: grid; grid-template-columns: 58px 84px minmax(160px, 1fr) 114px minmax(110px, 188px) minmax(110px, 300px); align-items: center; gap: 16px; padding: 7px 16px; font-size: 14px; }
.word { font-size: 13px; font-weight: 700; }
.text { min-width: 0; display: flex; }
.chip { padding: 2px 7px; border-radius: 3px; background: var(--chip-bg); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.go {
  max-width: 100%; padding: 2px 10px; font: inherit; font-size: 13px; line-height: 18px; color: var(--ink); background: #fff; border: 1.5px solid var(--ink);
  border-radius: 4px; cursor: pointer; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.yours .go { font-weight: 700; color: #fff; background: var(--blue); border-color: var(--blue); }
.no, .noted, .why { font-size: 13px; }
.noted { white-space: nowrap; }
.why { overflow-wrap: anywhere; }
.note { padding: 0 16px 10px 190px; }
.top { margin-bottom: 14px; }
.problems p { margin: 0 0 4px; font-size: 13px; }
</style>
