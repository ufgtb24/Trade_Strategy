<template>
  <div class="chart-header" data-testid="chart-header">
    <!-- 股票代码可以直接选中复制,旁边的按钮一键复制。类名 symbol-title-bar 与 data-symbol 是页面测试认「图开了」的记号 -->
    <div v-if="symbol" class="grp symbol-title-bar">
      <span class="symbol-text" :data-symbol="symbol">{{ symbol }}</span>
      <button type="button" class="copy-symbol-btn" data-testid="copy-symbol"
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
              :title="tipText(ANNOTATE_TIP)" @click="appLink.setMode('annotate')">annotate</button>
      <button type="button" :class="['entry', { on: mode === 'compare' }]"
              data-testid="mode-compare" :disabled="!appLink.available" :title="tipText(modeTitle('compare'))"
              @click="appLink.setMode('compare')">compare</button>
      <button type="button" :class="['entry', { on: mode === 'app' }]"
              data-testid="mode-app" :disabled="!appLink.available" :title="tipText(modeTitle('app'))"
              @click="appLink.setMode('app')">app</button>
    </div>
    <div class="grp" data-testid="tool-group">
      <span class="key" :title="tipText(TOOL_KEY_TIP)">tool</span>
      <template v-if="annotating">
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
      </template>
      <button v-else type="button" :class="['entry', { on: brush.on }]" data-testid="tool-brush"
              :aria-pressed="brush.on" :title="tipText(TOOL_BRUSH_TIP)"
              @click="brush.toggle()">brush</button>
    </div>
    <span class="spacer" />
    <div v-if="linkedView && (appLink.mapping || appLink.runStatus)" class="grp">
      <span v-if="appLink.mapping" class="app-id" data-testid="linked-app"
            :title="tipText(LINKED_APP_TIP)">{{ appLink.mapping.app }}</span>
      <span v-if="appLink.runStatus" class="status" data-testid="app-status"
            :title="tipText(RUN_HINT[appLink.runStatus])">{{ appLink.runStatus }}</span>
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
  </div>
</template>

<script setup lang="ts">
/**
 * 图头:紧贴图上方、只横跨图那一列,上面的东西都作用在这张图上(怎么看、拖动做什么、画什么);
 * 流程和整页的事在页头(TopBar.vue)。从左到右:
 * - 股票代码加复制按钮(复制成功弹 toast);没打开股票时不出现;
 * - mode:三种看法 annotate / compare / app,只在标注块。前两种之外都看这只股票上 app 的输出:compare 是标注上叠着
 *   当前 pattern 的 app 的输出,app 是它现算的输出;两者只在当前 pattern 有 app(有一个能用的 mapping,stores/appLink.ts)
 *   且切过去时有一只股票时可用,否则变灰,悬停写原因。扫描块没有看法,这一组不出现;
 * - tool:只列当前看法用得上的。annotate:box / point;compare 多一个 feedback;app 看法与扫描块:brush。
 *   box = 点亮后在图上拖出一个框或改一次框的起止;point = 点亮后点一根 K 线放样本;feedback = 点亮后在图上拖一段,
 *   对这段里 app 的买点作答。这三个点亮一次只用一次,用完自动熄灭;再点一下、Esc 也熄灭;Shift+B 点亮 / 熄灭 box,
 *   Shift+F 点亮 / 熄灭 feedback。brush = 点亮后在主图上拖过一段,列出这段里在闸上失败的 attempt;它点亮后一直亮着,
 *   直到再点、Shift+, 或换股票才熄(stores/brush.ts);
 * - compare、app 下:当前 pattern 的 app 名与它的运行状态(loading / load_failed);
 * - ref:参照层,目前只有 peaks(stores/refLayers.ts)。只在 annotate / compare 下可用,别的看法下变灰;默认关,换股票自动关。
 * 点 mode、tool 的按钮不算作答面板的「面板里」,面板关(换上下文)。
 */
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useRefLayerStore, type PeaksStatus } from '../stores/refLayers'
import { useAppLinkStore, type RunStatus } from '../stores/appLink'
import { useBrushStore } from '../stores/brush'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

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
const TOOL_BRUSH_TIP = bi('on: drag across the 主图 to list the attempts that failed at a 闸 in that period. Unlike box, point and feedback, which turn off after one use, it stays on: click again or press Shift+, to turn it off (changing the symbol and Esc also turn it off)',
                          '点亮后：在主图上拖过一段，列出这段里在闸上失败的 attempt。它和 box、point、feedback 不同（那几个用一次就熄灭），会一直亮着：再点或按 Shift+, 熄灭（换股票、Esc 也会熄）')
const REF_KEY_TIP = bi('reference layers computed by the system; off by default, off again when the symbol changes',
                       '系统算出的参照层；默认关，换股票后自动关上')
const PEAKS_TIP = bi('pk found by bo detection, as horizontal lines up to the bar that first breaks them',
                     'bo 检测找到的 pk，画成横线，一直画到第一次突破它的那根 K 线')
const PEAKS_OFF_TIP = bi('only in annotate / compare, with a symbol open', '只在 annotate / compare 下、打开了股票时可用')
const RUN_HINT: Record<RunStatus, Bi> = {
  loading: bi('running the app of the current pattern on this symbol', '正在这只股票上跑当前 pattern 的 app'),
  load_failed: bi('could not run the app of the current pattern on this symbol', '没能在这只股票上跑当前 pattern 的 app'),
}
const PEAKS_HINT: Record<PeaksStatus, Bi> = {
  loading: bi('loading the pk of this symbol', '正在取这只股票的 pk'),
  load_failed: bi('could not load the pk', '没取到 pk'),
  empty: bi('bo detection found no pk in the 训练段 of this symbol', 'bo 检测在这只股票的训练段里没找到 pk'),
}

const view = useViewStore()
const { symbol, annotating, mode, linkedView, scanView } = storeToRefs(view)
const ann = useAnnotationStore()
const refs = useRefLayerStore()
const appLink = useAppLinkStore()
const brush = useBrushStore()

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
/* 字体与色值见 App.vue 的 :root 变量。白底,下沿一条线。高度不随看法变:各看法放的按钮不一样,min-height 取最高的那样,
   换看法时 K 线不跳 */
.chart-header {
  display: flex; align-items: center; gap: 4px 14px; flex: none; min-width: 0; min-height: 27px;
  padding: 3px 8px; background: #fff; border-bottom: 1px solid var(--line); color: var(--ink);
}
.grp { display: flex; align-items: center; gap: 6px; }
.spacer { flex: 1 1 0; }
.key, .status, .entry, .app-id { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了(变灰)的样子见 App.vue 的 button:disabled */
/* 股票代码是数据:自然字体、浅灰底;可以选中复制 */
.symbol-text {
  font-family: system-ui, sans-serif; font-size: 13px; font-weight: 600; color: var(--ink);
  padding: 0 5px; background: var(--chip-bg); border-radius: 3px; user-select: text;
}
.symbol-title-bar { gap: 4px; }
.copy-symbol-btn {
  width: 20px; height: 20px; padding: 0; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink); cursor: pointer;
}
.copy-symbol-btn:focus:not(:focus-visible), .entry:focus:not(:focus-visible) { outline: none; }
.app-id { padding: 0 4px; }
.chk { display: flex; align-items: center; gap: 3px; font-family: var(--mono); font-size: 12px; color: var(--ink); cursor: pointer; }
.chk input { margin: 0; accent-color: var(--ink); }   /* 勾上是黑的:浏览器默认的蓝会被读成会话蓝 */
.chk.off { color: var(--ink-off); cursor: default; }   /* 勾选框点不了:标签字同点不了的按钮一样灰 */
</style>
