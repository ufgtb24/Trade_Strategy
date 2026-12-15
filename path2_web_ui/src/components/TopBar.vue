<template>
  <header class="top-bar" data-testid="top-bar">
    <label class="grp">
      <span class="key">symbol</span>
      <input
        v-model="draft"
        class="symbol-input"
        data-testid="symbol-input"
        list="symbol-list"
        spellcheck="false" autocomplete="off"
        :title="tipText(SYMBOL_TIP)"
        @input="status = null"
        @keydown.enter.prevent="onEnter"
        @keydown.up.stop
        @keydown.down.stop
      />
      <datalist id="symbol-list">
        <option v-for="s in symbols" :key="s" :value="s" />
      </datalist>
    </label>
    <div class="grp">
      <button type="button" class="entry" data-testid="random-button"
              :title="tipText(randomStatus === 'loading' ? RANDOM_HINT.loading : RANDOM_TIP)" :disabled="randomStatus === 'loading'"
              @click="onRandom">random</button>
      <span v-if="randomStatus" class="status" data-testid="random-status"
            :title="tipText(RANDOM_HINT[randomStatus])">{{ randomStatus }}</span>
    </div>
    <div class="grp" data-testid="mode-group">
      <span class="key" :title="tipText(MODE_KEY_TIP)">mode</span>
      <button type="button" :class="['entry', { on: mode === 'annotate' }]" data-testid="mode-annotate"
              :title="tipText(ANNOTATE_TIP)" @click="appLink.setMode('annotate')">annotate</button>
      <button type="button" :class="['entry', { on: mode === 'compare' }]"
              data-testid="mode-compare" :disabled="!appLink.available" :title="tipText(modeTitle('compare'))"
              @click="appLink.setMode('compare')">compare</button>
      <button type="button" :class="['entry', { on: mode === 'app' && !scanView }]"
              data-testid="mode-app" :disabled="!appLink.available" :title="tipText(modeTitle('app'))"
              @click="appLink.setMode('app')">app</button>
      <span v-if="linkedView && appLink.mapping" class="app-id" data-testid="linked-app"
            :title="tipText(LINKED_APP_TIP)">{{ appLink.mapping.app }}</span>
      <span v-if="linkedView && appLink.runStatus" class="status" data-testid="app-status"
            :title="tipText(RUN_HINT[appLink.runStatus])">{{ appLink.runStatus }}</span>
      <span class="mode-sep" data-testid="mode-sep" aria-hidden="true" />
      <button type="button" :class="['entry', { on: scanView }]" data-testid="mode-scan"
              :title="tipText(scanTitle)" @click="view.enterScan()">scan</button>
    </div>
    <div v-if="annotating" class="grp" data-testid="tool-group">
      <span class="key" :title="tipText(TOOL_KEY_TIP)">tool</span>
      <button type="button" :class="['entry', { on: ann.tool === 'box' }]" data-testid="tool-box"
              :title="tipText(TOOL_BOX_TIP)"
              @click="ann.toggleTool('box')">box</button>
      <button type="button" :class="['entry', { on: ann.tool === 'point' }]" data-testid="tool-point"
              :title="tipText(TOOL_POINT_TIP)"
              @click="ann.toggleTool('point')">point</button>
      <button v-if="mode === 'compare'" type="button" :class="['entry', { on: ann.tool === 'feedback' }]"
              data-testid="tool-feedback"
              :title="tipText(TOOL_FEEDBACK_TIP)"
              @click="ann.toggleTool('feedback')">feedback</button>
    </div>
    <div v-if="annotating" class="grp" data-testid="pattern-group">
      <span class="key" :title="tipText(PATTERN_TIP)">pattern</span>
      <PatternPicker :value="ann.currentPattern" tid="top-pattern" :tip="PATTERN_TIP"
                     @pick="ann.setCurrentPattern($event)" />
    </div>
    <div class="grp" data-testid="ref-group">
      <span class="key" :title="tipText(REF_KEY_TIP)">ref</span>
      <label :class="['chk', { off: !refs.available }]"
             :title="tipText(refs.available ? PEAKS_TIP : PEAKS_OFF_TIP)">
        <input type="checkbox" data-testid="ref-peaks" :checked="refs.peaks" :disabled="!refs.available"
               @change="refs.setPeaks(($event.target as HTMLInputElement).checked)" />peaks
      </label>
      <span v-if="refs.status" class="status" data-testid="ref-status"
            :title="tipText(PEAKS_HINT[refs.status])">{{ refs.status }}</span>
    </div>
    <div v-if="prog.cell" class="grp" data-testid="next-group" :data-step="prog.cell.step"
         :title="tipText(prog.cell.tip)">
      <span class="key">next</span>
      <span v-if="prog.cell.other" class="name" data-testid="next-pattern"
            :title="tipText(prog.cell.otherTip)">{{ prog.cell.other }}</span>
      <span class="val" data-testid="next-step">step {{ prog.cell.step }}/{{ TOTAL_STEPS }}</span>
      <span class="val" data-testid="next-name">{{ prog.cell.name }}</span>
      <span class="val" data-testid="next-who">{{ prog.cell.who }}</span>
      <span class="val" data-testid="next-open" :title="tipText(prog.cell.countTip)">questions {{ prog.cell.open }}</span>
    </div>
    <div v-else-if="prog.status === 'load_failed'" class="grp" data-testid="next-group">
      <span class="key">next</span>
      <span class="status" data-testid="next-status" :title="tipText(NEXT_FAILED_TIP)">load_failed</span>
    </div>
    <!-- data-feedback-keep:开着 feedback / cut 面板时切语言不算「点面板外」,面板不关(正是要看它的悬停的时候) -->
    <div class="grp" data-testid="tip-group" data-feedback-keep :title="tipText(TIP_GROUP_TIP)">
      <span class="key">tip</span>
      <button type="button" :class="['entry', { on: tipLang === 'en' }]" data-testid="tip-en" :aria-pressed="tipLang === 'en'"
              @click="setTipLang('en')">en</button>
      <button type="button" :class="['entry', { on: tipLang === 'zh' }]" data-testid="tip-zh" :aria-pressed="tipLang === 'zh'"
              @click="setTipLang('zh')">zh</button>
    </div>
    <span v-if="status" class="status" data-testid="symbol-status"
          :title="tipText(NOT_FOUND_TIP)">{{ status }}</span>
  </header>
</template>

<script setup lang="ts">
/**
 * 主视图顶栏:
 * - mode:annotate / compare / app │ scan。前三档看这只股票:app 是当前 pattern 的 app 在这只股票上现算的输出;
 *   compare、app 只在当前 pattern 有 app(有一个能用的 mapping,stores/appLink.ts)且切过去时有一只股票时可用,
 *   否则变灰。compare、app 下旁边写 app 的名字(不显示 mapping)。scan 是扫描文件里的结果(加载扫描、从扫描列表
 *   选股时也落在这里),随时能点,没加载扫描时是 no_scan;进出 scan 时股票怎么带见 stores/view.ts 的 enterScan / leaveScan。
 * - symbol:输入代码回车,不经扫描直接打开那只股票的图,落在 annotate(compare 下留在 compare,random 同)。代码先对股票列表
 *   (训练段副本里有的股票)核一遍,不在列表里就报 not_found、不动当前的图。输入框平时显示当前打开的股票。
 * - random:从股票池 × 训练段随机给一段图,落在 annotate,图停在那一段上(正在取时点不了,悬停写正在取);抽到的这张记进左栏 random 页
 *   (stores/finder.ts,只在页面内存里)。大涨段清单在左栏 rally 页(FinderList)。
 * - tool(annotate、compare 下):默认都不亮,图上拖动是平移;box = 点亮后在图上拖出一个框或改一次框的起止;
 *   point = 点亮后点一根 K 线放样本;feedback(只在 compare 出现)= 点亮后在图上拖一段,对这段里 app 的买点作答
 *   (spec 6.13)。点亮一个只用一次,用完自动熄灭;再点一下、Esc 也熄灭;Shift+B 点亮 / 熄灭 box,Shift+F 点亮 / 熄灭 feedback。
 * - pattern(annotate 下):当前 pattern,新放的样本归它;下拉里有 unsorted · n 和 + new。
 * - ref:参照层,目前只有 peaks(stores/refLayers.ts)。只在 annotate / compare 下可用,别的模式下变灰;默认关,换股票自动关。
 * - next:页头「下一步」一格,当前 pattern 的一轮现在第几步(step k/4)、步名、该谁(you / skill)、questions 页还有几道
 *   这个 pattern 的题没答;当前 pattern 没有轮在走、别的 pattern 有时,显示那个并写出它的名字(浅灰底,是他起的名字);
 *   悬停写这一步做什么、做完怎么告诉会话、还能做什么(annotate/progress.ts,状态在 stores/progress.ts)。各档都显示;
 *   还没取到不显示,取失败写 load_failed。
 * - tip:悬停说明的语言 en / zh(i18n/tipText.ts);只切悬停说明,按钮、字段名、术语不变。
 * 看过什么一律不记。tip 是设置、不是浏览记录,记在 localStorage(刷新不丢)。
 */
import { computed, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { getRandom, getSymbols } from '../api'
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useRefLayerStore, type PeaksStatus } from '../stores/refLayers'
import { useAppLinkStore, type RunStatus } from '../stores/appLink'
import { useFinderStore } from '../stores/finder'
import { resolveSymbolInput } from '../annotate/symbolInput'
import PatternPicker from './PatternPicker.vue'
import { useProgressStore } from '../stores/progress'
import { TOTAL_STEPS } from '../annotate/progress'
import { bi, biJoin, setTipLang, tipLang, tipText, type Bi } from '../i18n/tipText'
/** 顶栏 pattern 一组的悬停 */
const PATTERN_TIP = bi('the current pattern: new samples go to it', '当前 pattern：新的 sample 归到它下面')
/** tip 一组的悬停(它自己也随语言切换) */
const TIP_GROUP_TIP = bi('language of the hover explanations (this one included); buttons, field names and terms stay as they are',
                         '悬停说明的语言（包括这一条）；按钮、字段名和术语不随之改变')
const SYMBOL_TIP = bi('type a symbol and press Enter to open it (stocks in the training snapshot; the chart runs to 2025-12-31)',
                      '输入代码按 Enter 打开（训练数据快照里的股票，图画到 2025-12-31）')
const NOT_FOUND_TIP = bi('this symbol is not in the training snapshot (stocks listed only in 2026 are not in the list)',
                         '训练数据快照里没有这只股票（2026 年才上市的不在列表里）')
const RANDOM_TIP = bi('a random chart window from the stock pool × 训练段', '从股票池 × 训练段随机给一段图')
const MODE_KEY_TIP = bi('pressed = your choice; grayed = unavailable now', '按下 = 你选的；变灰 = 现在用不了')
const ANNOTATE_TIP = bi('your annotation only', '只有你的标注')
const LINKED_APP_TIP = bi('the app of the current pattern', '当前 pattern 的 app')
const TOOL_KEY_TIP = bi('what dragging on the chart does; none on: drag pans, click selects',
                        '在图上拖动做什么；都不亮时：拖动是平移，点击是选中')
const TOOL_BOX_TIP = bi('on: drag on the chart to draw a box, or drag a box edge on its lane to change it; off after one use. Shift+B toggles, Esc turns off',
                        '点亮后：在图上拖出一个框，或在框所在的 lane 上拖它的边来改；用一次就熄灭。Shift+B 点亮 / 熄灭，Esc 熄灭')
const TOOL_POINT_TIP = bi('on: click a bar to place a sample there (current pattern, pos); off after one use. Esc turns off',
                          '点亮后：点一根 K 线在那里放一个 sample（当前 pattern，pos）；用一次就熄灭。Esc 熄灭')
const TOOL_FEEDBACK_TIP = bi("on: drag across the chart to give feedback on the app's buy points in that range, or drag an edge of the selected feedback's band to change its range; off after one use. Shift+F toggles, Esc turns off",
                             '点亮后：在图上拖过一段，对这段里 app 的 buy point 给 feedback，或拖选中那条 feedback 的竖带的边来改它的范围；用一次就熄灭。Shift+F 点亮 / 熄灭，Esc 熄灭')
const REF_KEY_TIP = bi('reference layers computed by the system; off by default, off again when the symbol changes',
                       '系统算出的参照层；默认关，换股票后自动关上')
const PEAKS_TIP = bi('pk found by bo detection, as horizontal lines up to the bar that first breaks them',
                     'bo 检测找到的 pk，画成横线，一直画到第一次突破它的那根 K 线')
const PEAKS_OFF_TIP = bi('only in annotate / compare, with a symbol open', '只在 annotate / compare 下、打开了股票时可用')
const NEXT_FAILED_TIP = bi('could not fetch which step the round is at; it is fetched again when the window gets focus',
                           '没取到这一轮走到哪一步；窗口重新拿到焦点时再取')

const view = useViewStore()
const { symbol, annotating, mode, linkedView, scanView } = storeToRefs(view)
const ann = useAnnotationStore()
const refs = useRefLayerStore()
const appLink = useAppLinkStore()
const finder = useFinderStore()
const prog = useProgressStore()
const RUN_HINT: Record<RunStatus, Bi> = {
  loading: bi('running the app of the current pattern on this symbol', '正在这只股票上跑当前 pattern 的 app'),
  load_failed: bi('could not run the app of the current pattern on this symbol', '没能在这只股票上跑当前 pattern 的 app'),
}
/** compare / app 按钮的悬停:能用时说这一档是什么;用不了时说为什么。 */
function modeTitle(m: 'compare' | 'app'): Bi {
  if (appLink.available) {
    const app = appLink.mapping!.app
    return m === 'compare' ? bi(`annotation with the output of app ${app} overlaid; still editable`,
                                `标注上叠着 app ${app} 的输出；仍可编辑`)
      : bi(`output of app ${app} run now on this symbol (not the 扫描 file), one band per node`,
           `app ${app} 在这只股票上现算的输出（不是扫描文件），每个 node 一条 band`)
  }
  if (appLink.problem) {
    return biJoin([bi('the mapping of the current pattern cannot be used:\n', '当前 pattern 的 mapping 用不了：\n'), appLink.problem])
  }
  if (!appLink.mapping) {
    return bi('the current pattern has no app (no path2_apps/<app>/mapping.yaml names it)',
              '当前 pattern 没有 app（没有哪个 path2_apps/<app>/mapping.yaml 写了它）')
  }
  return bi('open a symbol first', '先打开一只股票')
}
/** scan 按钮的悬停:扫描文件里的结果;没加载扫描时说怎么加载。 */
const scanTitle = computed<Bi>(() => {
  if (!view.scanFile) return bi('扫描 results; no 扫描 loaded; open or run one in the left panel', '扫描结果；没加载扫描；在左栏打开或跑一个')
  const name = view.currentScanName ?? ''
  return bi(`results saved in the 扫描 file ${name}: 扫描 window, active pattern of the 扫描, one band per node`,
            `扫描文件 ${name} 里存的结果：扫描窗口、这次扫描的 active pattern，每个 node 一条 band`)
})
const PEAKS_HINT: Record<PeaksStatus, Bi> = {
  loading: bi('loading the pk of this symbol', '正在取这只股票的 pk'),
  load_failed: bi('could not load the pk', '没取到 pk'),
  empty: bi('bo detection found no pk in the 训练段 of this symbol', 'bo 检测在这只股票的训练段里没找到 pk'),
}

type RandomStatus = 'loading' | 'load_failed' | 'empty'
const RANDOM_HINT: Record<RandomStatus, Bi> = {
  loading: bi('fetching a random chart window (the first time computes over the whole pool, about half a minute)',
              '正在取随机的一段图（第一次要整池算一遍，约半分钟）'),
  load_failed: bi('could not fetch a random chart window', '没取到随机的一段图'),
  empty: bi('the stock pool is empty', '股票池是空的'),
}

const symbols = ref<string[] | null>(null)        // null:还没拿到或拿失败(此时交给后端判)
const symbolSet = computed(() => symbols.value ? new Set(symbols.value) : null)
const draft = ref(symbol.value ?? '')
const status = ref<'not_found' | null>(null)          // symbol 输入框的状态
const randomStatus = ref<RandomStatus | null>(null)

watch(symbol, (s) => { draft.value = s ?? ''; status.value = null; randomStatus.value = null })

onMounted(async () => {
  void prog.refresh()
  try { symbols.value = await getSymbols() } catch { symbols.value = null }
})

function onEnter() {
  const r = resolveSymbolInput(draft.value, symbolSet.value)
  if (r.kind === 'empty') return
  if (r.kind === 'not_found') { status.value = 'not_found'; return }
  status.value = null
  draft.value = r.symbol
  view.openSymbol(r.symbol)
}

async function onRandom() {
  randomStatus.value = 'loading'
  try {
    const w = await getRandom()
    randomStatus.value = null
    finder.addDraw(w)
    view.openSymbol(w.symbol, { start: w.start, end: w.end })
  } catch (e: any) {
    randomStatus.value = e?.status === 404 ? 'empty' : 'load_failed'
  }
}
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量 */
.top-bar {
  display: flex; align-items: center; gap: 6px 16px; flex-wrap: wrap;
  padding: 4px 10px; background: var(--bar-bg); border-bottom: 1px solid var(--line); color: var(--ink);
}
.grp { display: flex; align-items: center; gap: 6px; }
.key, .status, .entry { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.symbol-input {
  width: 110px; padding: 2px 6px; font-size: 13px; color: var(--ink);
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff;
}
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了(变灰)的样子见 App.vue 的 button:disabled */
.app-id { font-family: var(--mono); font-size: 12px; color: var(--ink); padding: 0 4px; }
.val { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.name { font-family: system-ui, sans-serif; font-size: 12px; color: var(--ink); padding: 0 4px; background: var(--chip-bg); border-radius: 3px; }   /* 他起的 pattern 名:自然字体、浅灰底 */
.mode-sep { align-self: stretch; width: 0; margin: 2px 2px; border-left: 1px solid var(--line-strong); }   /* 前三档 │ scan */
.chk { display: flex; align-items: center; gap: 3px; font-family: var(--mono); font-size: 12px; color: var(--ink); cursor: pointer; }
.chk input { margin: 0; accent-color: var(--ink); }   /* 勾上是黑的:浏览器默认的蓝会被读成会话蓝 */
.chk.off { color: var(--ink-off); cursor: default; }   /* 勾选框点不了:标签字同点不了的按钮一样灰 */
</style>
