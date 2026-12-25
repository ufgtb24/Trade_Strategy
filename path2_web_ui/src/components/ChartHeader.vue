<template>
  <!-- data-fold、data-rows:收起了哪几样、几行,只看宽度(标注块是三种看法的图那一列里最窄的,compare、app 点不了时
       不算 app 那一列;扫描块是图头自己的;headerFit.ts);收起的东西由样式按它藏 -->
  <div ref="headEl" class="chart-header" data-testid="chart-header" :data-fold="fit.fold" :data-rows="fit.rows">
    <!-- 股票代码可以直接选中复制,旁边的按钮一键复制。类名 symbol-title-bar 与 data-symbol 是页面测试认「图开了」的记号 -->
    <div v-if="symbol" class="grp symbol-title-bar">
      <template v-if="!scanView">
        <button type="button" class="icon-btn" data-testid="symbol-back" :disabled="!steps.backTo"
                :title="tipText(backTip)" aria-label="后退" @click="steps.go('back')">
          <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
            <path d="M14 8H2.5M7 3.5L2.5 8L7 12.5" fill="none" stroke="currentColor" stroke-width="1.6"/>
          </svg>
        </button>
        <button type="button" class="icon-btn" data-testid="symbol-forward" :disabled="!steps.forwardTo"
                :title="tipText(forwardTip)" aria-label="前进" @click="steps.go('forward')">
          <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
            <path d="M2 8H13.5M9 3.5L13.5 8L9 12.5" fill="none" stroke="currentColor" stroke-width="1.6"/>
          </svg>
        </button>
      </template>
      <span class="symbol-text" :data-symbol="symbol">{{ symbol }}</span>
      <button type="button" class="icon-btn" data-testid="copy-symbol"
              :title="tipText(copySymbolTip)" aria-label="复制股票代码"
              @click="copySymbol">
        <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
          <rect x="5.2" y="5.2" width="8.6" height="8.6" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.4"/>
          <rect x="2.2" y="2.2" width="8.6" height="8.6" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.4"/>
        </svg>
      </button>
    </div>
    <div v-if="!scanView" class="grp" data-testid="mode-group">
      <span class="key" :title="tipText(MODE_KEY_TIP)">mode</span>
      <button type="button" :class="['entry', { on: mode === 'annotate' }]" data-testid="mode-annotate"
              :title="tipText(modeTip(ANNOTATE_TIP))" @click="toMode('annotate')">annotate</button>
      <button type="button" :class="['entry', { on: mode === 'compare' }]"
              data-testid="mode-compare" :disabled="!appLink.available" :title="tipText(modeTip(modeTitle('compare')))"
              @click="toMode('compare')">compare</button>
      <button type="button" :class="['entry', { on: mode === 'app' }]"
              data-testid="mode-app" :disabled="!appLink.available" :title="tipText(modeTip(modeTitle('app')))"
              @click="toMode('app')">app</button>
    </div>
    <div class="grp" data-testid="tool-group">
      <span class="key" :title="tipText(TOOL_KEY_TIP)">tool</span>
      <template v-if="annotating">
        <button type="button" :class="['entry', { on: ann.tool === 'box' }]" data-testid="tool-box"
                :title="tipText(toolTip(TOOL_BOX_TIP))"
                @click="ann.toggleTool('box')">box</button>
        <button type="button" :class="['entry', { on: ann.tool === 'point' }]" data-testid="tool-point"
                :title="tipText(toolTip(TOOL_POINT_TIP))"
                @click="ann.toggleTool('point')">point</button>
        <button v-if="mode === 'compare'" type="button" :class="['entry', { on: ann.tool === 'feedback' }]"
                data-testid="tool-feedback"
                :title="tipText(toolTip(TOOL_FEEDBACK_TIP))"
                @click="ann.toggleTool('feedback')">feedback</button>
      </template>
      <button v-else type="button" :class="['entry', { on: brush.on }]" data-testid="tool-brush"
              :aria-pressed="brush.on" :title="tipText(toolTip(TOOL_BRUSH_TIP))"
              @click="brush.toggle()">brush</button>
    </div>
    <!-- 两行时从这里换行:第二行是 app 名一组与 display,靠右;一行时不占地方 -->
    <span class="row-break" />
    <span class="spacer" />
    <div v-if="linkedView && (appLink.mapping || appLink.runStatus)" class="grp">
      <span v-if="appLink.mapping" class="app-id" data-testid="linked-app"
            :title="tipText(linkedAppTip(appLink.mapping.app))">{{ appLink.mapping.app }}</span>
      <span v-if="appLink.runStatus" class="status" data-testid="app-status"
            :title="tipText(RUN_HINT[appLink.runStatus])">{{ appLink.runStatus }}</span>
    </div>
    <DisplaySettings />
  </div>
</template>

<script setup lang="ts">
/**
 * 图头:紧贴图上方、只横跨图那一列,上面的东西都作用在这张图上(怎么看、拖动做什么、画什么);
 * 流程和整页的事在页头(TopBar.vue)。从左到右:
 * - 后退、前进两个箭头(只在标注块;在看过的股票之间走,stores/symbolSteps.ts;没有可去的那只时变灰),股票代码加复制
 *   按钮(复制成功弹 toast);没打开股票时都不出现。箭头在代码左边:代码长短不一,连着点时箭头不挪位;
 * - mode:三种看法 annotate / compare / app,只在标注块。前两种之外都看这只股票上 app 的输出:compare 是标注上叠着
 *   当前 pattern 的 app 的输出,app 是它现算的输出;两者只在当前 pattern 有 app(有一个能用的 mapping,stores/appLink.ts)
 *   且切过去时有一只股票时可用,否则变灰,悬停写原因。扫描块没有看法,这一组不出现;
 * - tool:只列当前看法用得上的。annotate:box / point;compare 多一个 feedback;app 看法与扫描块:brush。
 *   box = 点亮后在图上拖出一个框或改一次框的起止;point = 点亮后点一根 K 线放样本;feedback = 点亮后在图上拖一段,
 *   对这段里 app 的买点作答。这三个点亮一次只用一次,用完自动熄灭;再点一下、Esc 也熄灭;Shift+B 点亮 / 熄灭 box,
 *   Shift+F 点亮 / 熄灭 feedback。brush = 点亮后在主图上拖过一段,列出这段里在闸上失败的 attempt;它点亮后一直亮着,
 *   直到再点、Shift+, 或换股票才熄(stores/brush.ts);
 * - compare、app 下:当前 pattern 的 app 名与它的运行状态(loading / load_failed);
 * - display:按钮上常显显示设置的摘要,点开是显示设置弹层(peaks、显示档位、node 显隐、副图缩放、拓扑面板与滑块的
 *   开关,见 DisplaySettings.vue)。
 * 点 mode、tool 的按钮不算作答面板的「面板里」,面板关(换上下文);点 display 和弹层里的开关不关。
 * 宽度不够时按固定的次序收起:app 名收进 compare / app 按钮的悬停(运行状态留着)→ mode、tool 两个键名收进各按钮的
 * 悬停(悬停先写键名那一句)→ 改两行。收起多少只看一个宽度(界线按 compare 的最长内容定,见 headerFit.ts):标注块里
 * 是 fitWidth,三种看法的图那一列里最窄的那个(ChartArea.vue 算;compare、app 都点不了时不算 app 那一列),三种看法
 * 收起的一样多、图头一样高,换看法 K 线不跳;
 * 扫描块不给 fitWidth,按图头自己的宽度。app 名本身有最长宽度,超出截成省略号,完整的在悬停。
 */
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore, type ViewMode } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useAppLinkStore, type RunStatus } from '../stores/appLink'
import { useBrushStore } from '../stores/brush'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import { mayClosePanel } from '../stores/leaveDraft'
import { useSymbolStepsStore } from '../stores/symbolSteps'
import DisplaySettings from './DisplaySettings.vue'
import { chartHeaderFit, useElementWidth } from './headerFit'

const MODE_KEY_TIP = bi('pressed = your choice; grayed = unavailable now', '按下 = 你选的；变灰 = 现在用不了')
const ANNOTATE_TIP = bi('your annotation only', '只有你的标注')
/** app 名的悬停(名字长了截短,这里写全) */
const linkedAppTip = (app: string): Bi => bi(`the app of the current pattern: ${app}`, `当前 pattern 的 app：${app}`)
/** 键名收起时接在各按钮悬停前面的那一句 */
const MODE_KEY_LINE = biJoin([bi('mode: ', 'mode：'), MODE_KEY_TIP])
const TOOL_KEY_TIP = bi('what dragging on the chart does; none on: drag pans, click selects',
                        '在图上拖动做什么；都不亮时：拖动是平移，点击是选中')
const TOOL_KEY_LINE = biJoin([bi('tool: ', 'tool：'), TOOL_KEY_TIP])
const TOOL_BOX_TIP = bi('on: drag on the chart to draw a box, or drag a box edge on its lane to change it; off after one use. Shift+B toggles, Esc turns off',
                        '点亮后：在图上拖出一个框，或在框所在的 lane 上拖它的边来改；用一次就熄灭。Shift+B 点亮 / 熄灭，Esc 熄灭')
const TOOL_POINT_TIP = bi('on: click a bar to place a sample there (current pattern, pos); off after one use. Esc turns off',
                          '点亮后：点一根 K 线在那里放一个 sample（当前 pattern，pos）；用一次就熄灭。Esc 熄灭')
const TOOL_FEEDBACK_TIP = bi("on: drag across the chart to give feedback on the app's buy points in that range, or drag an edge of the selected feedback's band to change its range; off after one use. Shift+F toggles, Esc turns off",
                             '点亮后：在图上拖过一段，对这段里 app 的 buy point 给 feedback，或拖选中那条 feedback 的竖带的边来改它的范围；用一次就熄灭。Shift+F 点亮 / 熄灭，Esc 熄灭')
const TOOL_BRUSH_TIP = bi('on: drag across the 主图 to list the attempts that failed at a 闸 in that period. Unlike box, point and feedback, which turn off after one use, it stays on: click again or press Shift+, to turn it off (changing the symbol and Esc also turn it off)',
                          '点亮后：在主图上拖过一段，列出这段里在闸上失败的 attempt。它和 box、point、feedback 不同（那几个用一次就熄灭），会一直亮着：再点或按 Shift+, 熄灭（换股票、Esc 也会熄）')
const RUN_HINT: Record<RunStatus, Bi> = {
  loading: bi('running the app of the current pattern on this symbol', '正在这只股票上跑当前 pattern 的 app'),
  load_failed: bi('could not run the app of the current pattern on this symbol', '没能在这只股票上跑当前 pattern 的 app'),
}

const view = useViewStore()
const { symbol, annotating, mode, linkedView, scanView } = storeToRefs(view)
const ann = useAnnotationStore()
const appLink = useAppLinkStore()
/** 换一种看法;开着的面板里有没存的字先问一声(stores/leaveDraft.ts),点现在这一种不问 */
function toMode(m: ViewMode) { if (m === mode.value || mayClosePanel()) appLink.setMode(m) }
const brush = useBrushStore()

const props = defineProps<{
  /** 按多宽收起:标注块给三种看法的图那一列里最窄的宽度(compare、app 点不了时不算 app 那一列;0 = 量不到,按最宽);
   *  不给(扫描块)按图头自己的宽度 */
  fitWidth?: number | null
}>()

const headEl = ref<HTMLElement | null>(null)
const headWidth = useElementWidth(headEl)
const fit = computed(() => chartHeaderFit(props.fitWidth ?? headWidth.value))
/** 键名收起时,按钮的悬停先写键名那一句 */
const keysHidden = computed(() => fit.value.fold === 'keys')
const modeTip = (t: Bi): Bi => keysHidden.value ? biJoin([MODE_KEY_LINE, t], '\n') : t
const toolTip = (t: Bi): Bi => keysHidden.value ? biJoin([TOOL_KEY_LINE, t], '\n') : t

const steps = useSymbolStepsStore()
const backTip = computed<Bi>(() => steps.backTo
  ? bi(`back to ${steps.backTo}, as you left it (Alt+,)`, `后退到 ${steps.backTo}，图停在你离开时的地方（Alt+,）`)
  : bi('no earlier symbol to go back to (Alt+,)', '前面没有看过的股票，不能后退（Alt+,）'))
const forwardTip = computed<Bi>(() => steps.forwardTo
  ? bi(`forward to ${steps.forwardTo}, as you left it (Alt+.)`, `前进到 ${steps.forwardTo}，图停在你离开时的地方（Alt+.）`)
  : bi('nothing to go forward to: only after going back (Alt+.)', '后退过才能前进（Alt+.）'))

const copySymbolTip = computed<Bi>(() => bi(`copy the symbol ${symbol.value ?? ''}`, `复制代码 ${symbol.value ?? ''}`))
function copySymbol() {
  const s = symbol.value
  if (!s) return
  void navigator.clipboard.writeText(s).then(() => view.showToast(`已复制:${s}`))
}

/** compare / app 按钮的悬停:能用时说这一种看法是什么;用不了时说为什么。 */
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
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。白底,下沿一条线。高度写死(一行 27、两行 51,见 headerFit.ts):各看法放的按钮
   不一样、开没开 peaks、app 在不在跑,都不改它,换看法时 K 线不跳;一行时不许自己折行。两行时在 row-break 处换行,
   中间那条空行高 0,两行贴着上下沿 */
.chart-header {
  display: flex; align-items: center; gap: 0 14px; flex: none; flex-wrap: nowrap; min-width: 0; height: 27px;
  padding: 3px 8px; background: #fff; border-bottom: 1px solid var(--line); color: var(--ink);
}
.row-break { display: none; }
.chart-header[data-rows="2"] { flex-wrap: wrap; align-content: space-between; height: 51px; }
.chart-header[data-rows="2"] > .row-break { display: block; flex-basis: 100%; height: 0; }
/* 收起 app 名(名字在 compare / app 按钮的悬停里);再收起 mode、tool 两个键名 */
.chart-header:not([data-fold="none"]) .app-id { display: none; }
.chart-header[data-fold="keys"] .key { display: none; }
.grp { display: flex; align-items: center; gap: 6px; }
.spacer { flex: 1 1 0; }
.key, .status, .entry, .app-id { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了(变灰)的样子见 shared/theme.css 的 button:disabled */
/* 股票代码是数据:自然字体、浅灰底;可以选中复制 */
.symbol-text {
  font-family: system-ui, sans-serif; font-size: 13px; font-weight: 600; color: var(--ink);
  padding: 0 5px; background: var(--chip-bg); border-radius: 3px; user-select: text;
}
.symbol-title-bar { gap: 4px; }
.icon-btn {
  width: 20px; height: 20px; padding: 0; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink); cursor: pointer;
}
.icon-btn:focus:not(:focus-visible), .entry:focus:not(:focus-visible) { outline: none; }
/* app 名有最长宽度(约 12 个等宽字符),超出截成省略号,完整的在悬停 */
.app-id { padding: 0 4px; max-width: calc(12ch + 8px); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
