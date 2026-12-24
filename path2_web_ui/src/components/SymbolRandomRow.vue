<template>
  <div class="symbol-random" data-testid="left-top-row">
    <div class="row">
      <label class="grp">
        <span class="key">symbol</span>
        <input
          v-model="draft"
          class="symbol-input"
          data-testid="symbol-input"
          list="symbol-list"
          spellcheck="false" autocomplete="off"
          :title="tipText(SYMBOL_TIP)"
          @input="clearStatus"
          @keydown.enter.prevent="onEnter"
          @keydown.up.stop
          @keydown.down.stop
        />
        <datalist id="symbol-list">
          <option v-for="s in symbols" :key="s" :value="s" />
        </datalist>
      </label>
      <button type="button" class="entry" data-testid="random-button"
              :title="tipText(randomStatus === 'loading' ? RANDOM_HINT.loading : RANDOM_TIP)" :disabled="randomStatus === 'loading'"
              @click="onRandom">random</button>
    </div>
    <!-- 状态单占顶行下面一行,不浮在页签上(左栏窄时浮起的状态会盖住最右的 questions 页签) -->
    <div v-if="status || randomStatus" class="status-row" data-testid="left-top-status">
      <span v-if="status" class="status" data-testid="symbol-status"
            :title="tipText(NOT_FOUND_TIP)">{{ status }}</span>
      <span v-if="randomStatus" class="status" data-testid="random-status"
            :title="tipText(RANDOM_HINT[randomStatus])">{{ randomStatus }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 标注块左栏的顶行:找图的两个入口,在找图清单四个页签上面、四页共用(LeftPanel.vue 挂它;扫描块的左栏是扫描面板,
 * 不见它;左栏收起时它随左栏收起)。
 * - symbol:输入代码回车,不经扫描直接打开那只股票的图,落在 annotate(compare 下留在 compare,random 同)。代码先对股票列表
 *   (训练段副本里有的股票)核一遍,不在列表里就报 not_found、不动当前的图。输入框平时显示当前打开的股票。
 * - random:从股票池 × 训练段随机给一段图,落在 annotate,图停在那一段上(正在取时点不了,悬停写正在取);抽到的这张记进
 *   左栏 random 页(stores/finder.ts,只在页面内存里)。
 * 状态(symbol 的 not_found,random 的 loading / load_failed / empty)有就在顶行下面多占一行写它;改输入、回车、点 random
 * 清掉旧的,所以平时只有一个,只在 random 正在取时又输错代码才两个一起写(loading 抽完才消失);换了股票全消失。
 * 这一行不带 data-feedback-keep:开着作答面板时点它算换上下文,面板照旧关(有没存的先问,stores/leaveDraft.ts)。
 */
import { computed, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { getRandom, getSymbols } from '../api'
import { useViewStore } from '../stores/view'
import { useFinderStore } from '../stores/finder'
import { leavingDrops, mayLeave } from '../stores/leaveDraft'
import { resolveSymbolInput } from '../annotate/symbolInput'
import { bi, tipText, type Bi } from '../i18n/tipText'

const SYMBOL_TIP = bi('type a symbol and press Enter to open it (stocks in the training snapshot; the chart runs to 2025-12-31)',
                      '输入代码按 Enter 打开（训练数据快照里的股票，图画到 2025-12-31）')
const NOT_FOUND_TIP = bi('this symbol is not in the training snapshot (stocks listed only in 2026 are not in the list)',
                         '训练数据快照里没有这只股票（2026 年才上市的不在列表里）')
const RANDOM_TIP = bi('a random chart window from the stock pool × 训练段', '从股票池 × 训练段随机给一段图')

type RandomStatus = 'loading' | 'load_failed' | 'empty'
const RANDOM_HINT: Record<RandomStatus, Bi> = {
  loading: bi('fetching a random chart window (the first time computes over the whole pool, about half a minute)',
              '正在取随机的一段图（第一次要整池算一遍，约半分钟）'),
  load_failed: bi('could not fetch a random chart window', '没取到随机的一段图'),
  empty: bi('the stock pool is empty', '股票池是空的'),
}

const view = useViewStore()
const { symbol } = storeToRefs(view)
const finder = useFinderStore()

const symbols = ref<string[] | null>(null)        // null:还没拿到或拿失败(此时交给后端判)
const symbolSet = computed(() => symbols.value ? new Set(symbols.value) : null)
const draft = ref(symbol.value ?? '')
const status = ref<'not_found' | null>(null)          // symbol 输入框的状态
const randomStatus = ref<RandomStatus | null>(null)

/** 改输入、回车、点 random 时清掉旧状态;random 正在取(loading)的留着,抽完才消失(按钮这期间点不了)。 */
function clearStatus() {
  status.value = null
  if (randomStatus.value !== 'loading') randomStatus.value = null
}

watch(symbol, (s) => { draft.value = s ?? ''; status.value = null; randomStatus.value = null })

onMounted(async () => {
  try { symbols.value = await getSymbols() } catch { symbols.value = null }
})

function onEnter() {
  const r = resolveSymbolInput(draft.value, symbolSet.value)
  if (r.kind === 'empty') return
  clearStatus()
  if (r.kind === 'not_found') { status.value = 'not_found'; return }
  if (!mayLeave({ symbol: r.symbol })) { draft.value = symbol.value ?? ''; return }
  draft.value = r.symbol
  view.openSymbol(r.symbol)
}

async function onRandom() {
  if (!mayLeave()) return                         // 点的这一下就问:取图要几秒,那时才弹框,他可能正在打字
  clearStatus()
  randomStatus.value = 'loading'
  try {
    const w = await getRandom()
    randomStatus.value = null
    finder.addDraw(w)
    if (leavingDrops()) return                    // 取的这会儿又写了字:不换也不问(他可能正在打字),抽到的已在 random 页里
    view.openSymbol(w.symbol, { start: w.start, end: w.end })
  } catch (e: any) {
    randomStatus.value = e?.status === 404 ? 'empty' : 'load_failed'
  }
}
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。白底,下沿一条线和页签栏分开(同页签栏下沿)。字段名、按钮、状态是程序固定文字
   (等宽、黑字);状态是黑框小块。这一行不比页签那一行宽,换页签时左栏宽度不因它变 */
.symbol-random { flex: none; background: #fff; color: var(--ink); border-bottom: 1px solid var(--line-soft); }
.row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; padding: 6px calc(8px + var(--fit-gap, 0px)) 6px 8px; white-space: nowrap; }   /* --fit-gap 见 LeftPanel.vue */
.grp { display: flex; align-items: center; gap: 6px; }
.status-row { display: flex; gap: 6px; padding: 0 8px 6px; }
.key, .status, .entry { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.symbol-input {
  width: 96px; padding: 2px 6px; font-size: 13px; color: var(--ink);
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff;
}
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}   /* 点不了(变灰)的样子见 shared/theme.css 的 button:disabled */
</style>
