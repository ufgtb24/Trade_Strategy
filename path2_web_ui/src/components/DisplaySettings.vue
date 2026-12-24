<template>
  <div class="display-settings" data-testid="display-group">
    <!-- 按钮上常显摘要:peaks 一段不截,档位、nodes 一段放不下时从后往前截成省略号,完整的在悬停(displaySummary.ts)。
         开关和弹层都挂 data-feedback-keep:开着作答面板时点它们、在里面切开关,面板不关 -->
    <button ref="btnEl" type="button" :class="['entry', 'display-btn', { on: open }]" data-testid="display-button"
            data-feedback-keep :title="tipText(summary.tip)" @click="pop.toggle(KEY)">
      <span class="lbl">display ▾</span>
      <span v-if="summary.head" class="peaks-part" data-testid="display-summary-head">{{ summary.head }}</span>
      <span v-if="summary.tail" class="rest-part" data-testid="display-summary-tail">{{ summary.tail }}</span>
    </button>
    <!-- mousedown.prevent:点里面的勾选、按钮不夺焦点(焦点留在勾选框上,Shift+K、Shift+R 等快捷键会当成在输入框里而不接) -->
    <div v-if="open" ref="rootEl" class="pop" data-testid="display-popover" data-feedback-keep @mousedown.prevent>
      <div class="sec" :title="tipText(LAYERS_TIP)">layers</div>
      <div class="prow" data-testid="ref-group">
        <span class="key" :title="tipText(REF_KEY_TIP)">ref</span>
        <label :class="['chk', { off: !refs.available }]" :title="tipText(refs.available ? PEAKS_TIP : PEAKS_OFF_TIP)">
          <input type="checkbox" data-testid="ref-peaks" :checked="refs.peaks" :disabled="!refs.available"
                 @change="refs.setPeaks(($event.target as HTMLInputElement).checked)" />peaks
        </label>
        <span v-if="refs.status" class="status" data-testid="ref-status"
              :title="tipText(PEAKS_HINT[refs.status])">{{ refs.status }}</span>
        <span class="kbd" :title="tipText(refs.available ? SHIFT_K_TIP : PEAKS_OFF_TIP)">Shift+K</span>
      </div>
      <div class="prow" data-testid="display-row-level">
        <span class="key" :title="tipText(appTip(LEVEL_KEY_TIP))">level</span>
        <span class="opts" data-testid="level-control">
          <button v-for="opt in LEVEL_OPTIONS" :key="opt.value" type="button"
                  :class="['entry', { on: drawsApp && level === opt.value }]" :disabled="!drawsApp"
                  :title="tipText(appTip(opt.title))"
                  @click="view.setLevel(opt.value)">{{ opt.value }}</button>
        </span>
      </div>
      <div class="prow top" data-testid="display-row-nodes">
        <span class="key" :title="tipText(appTip(NODES_KEY_TIP))">nodes</span>
        <span class="node-list">
          <label v-for="n in nodeIds" :key="n" class="chk" :title="tipText(NODE_TIP)">
            <input type="checkbox" data-testid="display-node" :data-node="n" :checked="nodeVisible[n] !== false"
                   @change="view.toggleNode(n)" />{{ n }}
          </label>
          <span v-if="!nodeIds.length" class="none" :title="tipText(appTip(NO_NODES_TIP))">none</span>
        </span>
      </div>
      <div class="sec" :title="tipText(SIZE_TIP)">size</div>
      <div class="prow" data-testid="display-row-band-zoom">
        <span class="key" :title="tipText(appTip(BAND_ZOOM_TIP))">band_zoom</span>
        <!-- 能缩放时,KlineChart.vue 把 − 读数 + ↺ 传到这一格(bandZoomSlot.ts);annotate 下副图不缩放,放三个点不了的按钮 -->
        <span :ref="setZoomSlot" class="zoom-slot" />
        <span v-if="!drawsApp" class="zoom-off">
          <button v-for="g in ['−', '+', '↺']" :key="g" type="button" class="zoom-btn" disabled
                  :title="tipText(APP_ONLY_TIP)">{{ g }}</button>
        </span>
        <span class="kbd" :title="tipText(appTip(BAND_ZOOM_TIP))">Shift+wheel</span>
      </div>
      <div class="sec" :title="tipText(PANELS_TIP)">panels</div>
      <div class="prow" data-testid="display-row-topology">
        <span class="key" :title="tipText(appTip(TOPOLOGY_TIP))">topology</span>
        <label :class="['chk', { off: !drawsApp }]" :title="tipText(appTip(TOPOLOGY_TIP))">
          <input type="checkbox" data-testid="panel-toggle-topology" :checked="drawsApp && showTopology" :disabled="!drawsApp"
                 @change="panels.toggle('topology')" />
        </label>
      </div>
      <div class="prow" data-testid="display-row-slider">
        <span class="key" :title="tipText(annotating ? SLIDER_ALWAYS_TIP : SLIDER_TIP)">slider</span>
        <label :class="['chk', { off: annotating }]" :title="tipText(annotating ? SLIDER_ALWAYS_TIP : SLIDER_TIP)">
          <input type="checkbox" data-testid="panel-toggle-slider" :checked="annotating || showSlider" :disabled="annotating"
                 @change="panels.toggle('slider')" />
        </label>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 图头最右的 `display`:按钮上常显显示设置的摘要,点开是显示设置弹层(不挡图的弹出层,从按钮往下展开,只盖主图右上
 * 一角;没有遮罩、没有确定 / 取消,改了立刻生效,当场在副图上看得到)。开关规矩照弹层共用的那一套(stores/popovers.ts):
 * 点外面、Esc、再点 display 都关;同一时刻只开一个弹层;不关作答面板。
 *
 * 弹层按维度分三节:
 * - layers 图上画什么:ref(peaks 勾选,旁边写快捷键 Shift+K,规矩见 stores/refLayers.ts)、level(显示档位三选一)、
 *   nodes(当前 pattern 的每个 node 一个勾选;拓扑面板里点 node 改的是同一个开关,stores/view.ts 的 nodeVisible);
 * - size 副图每条 band 画多高:band_zoom(控件在 KlineChart.vue,经 bandZoomSlot.ts 传进来;副图上 Shift+wheel 同);
 * - panels 摆哪些面板:topology(拓扑面板)、slider(K 线下方的缩放滑块);显隐记在 stores/panels.ts。
 * 各看法下弹层同一个样子,用不上的行变灰、悬停写原因:annotate 下只有 peaks 能点(不画 app 的输出,档位、node、
 * 副图缩放、拓扑面板都用不上);peaks 只在 annotate、compare 下能点;slider 在 annotate、compare 下常显,勾着、点不了。
 * 灰着的只有点不了的勾选、按钮(键名照旧黑字,悬停写原因);没有 node 可勾时(annotate 下、还没有 app 的输出时)
 * nodes 一行写空态的 none。
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore } from '../stores/view'
import { usePanelsStore } from '../stores/panels'
import { useRefLayerStore, type PeaksStatus } from '../stores/refLayers'
import { usePopoverStore } from '../stores/popovers'
import { bandZoomSlot } from './bandZoomSlot'
import { displaySummary } from './displaySummary'
import { bi, tipText, type Bi } from '../i18n/tipText'
import type { Level } from '../types'

const KEY = 'display'

const LAYERS_TIP = bi('what the chart draws', '图上画什么')
const SIZE_TIP = bi('how tall each band of the 副图 is', '副图每条 band 画多高')
const PANELS_TIP = bi('which panels are shown around the chart', '图周围摆哪些面板')
const REF_KEY_TIP = bi('reference layers computed by the system; off by default, off again when the symbol changes',
                       '系统算出的参照层；默认关，换股票后自动关上')
const PEAKS_TIP = bi('pk found by bo detection, as horizontal lines up to the bar that first breaks them',
                     'bo 检测找到的 pk，画成横线，一直画到第一次突破它的那根 K 线')
const PEAKS_OFF_TIP = bi('only in annotate / compare, with a symbol open', '只在 annotate / compare 下、打开了股票时可用')
const SHIFT_K_TIP = bi('Shift+K turns peaks on / off without opening this', 'Shift+K 开关 peaks，不用打开这里')
const PEAKS_HINT: Record<PeaksStatus, Bi> = {
  loading: bi('loading the pk of this symbol', '正在取这只股票的 pk'),
  load_failed: bi('could not load the pk', '没取到 pk'),
  empty: bi('bo detection found no pk in the 训练段 of this symbol', 'bo 检测在这只股票的训练段里没找到 pk'),
}
const APP_ONLY_TIP = bi('only in compare / app / scan: annotate draws no app output',
                        '只在 compare / app / scan 下可用：annotate 不画 app 的输出')
const LEVEL_KEY_TIP = bi('level: the 显示档位, which 事件 of the app are drawn', 'level：显示档位，画 app 的哪些事件')
const LEVEL_OPTIONS: { value: Level; title: Bi }[] = [
  { value: 'in_hit', title: bi('show only 事件 that are in some hit', '仅显示进了某一次 hit 的事件') },
  { value: 'qualified', title: bi('show 事件 that are in a hit or take part in a diagnosis trace', '显示进了 hit 或出现在诊断留痕里的事件') },
  { value: 'detected', title: bi('show every 事件 the detector found', '显示所有被 detector 检出的事件') },
]
const NODES_KEY_TIP = bi('show / hide each node of the app; clicking a node in the 拓扑面板 flips the same switch',
                         '逐个显示 / 隐藏 app 的 node；在拓扑面板里点 node 改的是同一个开关')
const NODE_TIP = bi('checked = drawn; uncheck to hide this node', '勾着 = 画出来；勾掉就藏起这个 node')
const NO_NODES_TIP = bi('no app output on this chart yet', '这张图上还没有 app 的输出')
const BAND_ZOOM_TIP = bi('height of each band in the 副图; Shift+wheel on the 副图 does the same',
                         '副图里每条 band 的高度；在副图上 Shift+wheel 同样能调')
const TOPOLOGY_TIP = bi('show / hide the 拓扑面板', '显示 / 隐藏拓扑面板')
const SLIDER_TIP = bi('show / hide the zoom slider below the bars', '显示 / 隐藏 K 线下方缩放滑块')
const SLIDER_ALWAYS_TIP = bi('the zoom slider below the bars is always shown in annotate / compare',
                             'annotate / compare 下 K 线下方的缩放滑块常显')

const view = useViewStore()
const { level, mode, annotating, effectivePattern, nodeVisible } = storeToRefs(view)
const panels = usePanelsStore()
const { showTopology, showSlider } = storeToRefs(panels)
const refs = useRefLayerStore()
const pop = usePopoverStore()
const open = computed(() => pop.current === KEY)

/** 这种看法画 app 的输出(annotate 不画,其余都画):档位、node、副图缩放、拓扑面板这几行只在这时用得上 */
const drawsApp = computed(() => mode.value !== 'annotate')
/** 只在画 app 的输出时用得上的那几行的悬停:用得上时说它是什么,用不上时说为什么 */
const appTip = (t: Bi): Bi => (drawsApp.value ? t : APP_ONLY_TIP)
const nodeIds = computed(() => (drawsApp.value ? effectivePattern.value?.topology.nodes.map(n => n.node_id) ?? [] : []))
const summary = computed(() => displaySummary({
  peaks: refs.peaks,
  peaksStatus: refs.status,
  level: drawsApp.value ? level.value : null,
  nodes: nodeIds.value.length
    ? { shown: nodeIds.value.filter(n => nodeVisible.value[n] !== false).length, total: nodeIds.value.length }
    : null,
}))

const btnEl = ref<HTMLElement | null>(null)
const rootEl = ref<HTMLElement | null>(null)
function setZoomSlot(el: unknown) { bandZoomSlot.value = el instanceof HTMLElement ? el : null }

let unregister = () => {}
onMounted(() => { unregister = pop.register({ key: KEY, root: () => rootEl.value, opener: () => btnEl.value }) })
onBeforeUnmount(() => unregister())
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。固定文字等宽、黑色;灰只给点不了的(勾选、按钮、键名一起变灰,悬停写原因)。 */
.display-settings { position: relative; display: flex; align-items: center; flex: 0 1 auto; }
.entry, .key, .status, .kbd, .chk, .sec, .none { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了的样子见 shared/theme.css 的 button:disabled */
.entry:focus:not(:focus-visible) { outline: none; }
/* 图头宽度不够时按钮先缩:档位、nodes 一段截成省略号,截光为止;display ▾ 与 peaks 一段不缩。三段各占一列:第三列
   最窄可到 0,按钮的下限(min-content)就只算前两列,再窄的图头由图头自己的压法、折行接手,不会裁到 peaks */
.display-btn {
  display: grid; grid-template-columns: max-content max-content minmax(0, auto); align-items: center;
  min-width: min-content; white-space: nowrap;
}
.display-btn .lbl { grid-column: 1; }
.display-btn .peaks-part { grid-column: 2; margin-left: 5px; font-weight: 700; }
.display-btn .rest-part { grid-column: 3; margin-left: 5px; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }

/* 弹层:从按钮往下展开、右沿对齐按钮;压过图上的悬停提示(9999999)与作答面板、cut 面板(10000000),
   对照窗(10000010)仍在它上面 */
.pop {
  position: absolute; top: calc(100% + 4px); right: 0; z-index: 10000005; min-width: 320px; max-width: 440px;
  padding: 6px 10px 8px; background: #fff; border: 1px solid var(--ink); border-radius: 4px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22); cursor: default;
}
.sec { font-size: 11px; font-weight: 700; padding: 6px 0 3px; margin-bottom: 4px; border-bottom: 1px solid var(--line); }
.sec:first-child { padding-top: 0; }
.prow { display: flex; align-items: center; gap: 6px; margin: 4px 0; white-space: nowrap; }
.prow.top { align-items: flex-start; }
.prow > .key:first-child { min-width: 76px; }
.prow.top > .key { padding-top: 1px; }
.chk.off { color: var(--ink-off); }
.opts { display: flex; gap: 4px; }
.node-list { display: flex; flex-wrap: wrap; gap: 4px 10px; white-space: normal; }
.chk { display: inline-flex; align-items: center; gap: 3px; cursor: pointer; }
.chk input { margin: 0; accent-color: var(--ink); }   /* 勾上是黑的:浏览器默认的蓝会被读成会话蓝 */
.chk.off { cursor: default; }
.kbd { font-size: 11px; padding: 0 4px; border: 1px solid var(--line-strong); border-radius: 3px; }
.none { color: var(--ink-empty); }
.zoom-slot, .zoom-off { display: flex; align-items: center; gap: 2px; }
.zoom-btn {
  width: 20px; height: 20px; padding: 0; border: 1px solid var(--line-strong); border-radius: 2px; background: #fff;
  font-size: 13px; line-height: 1;
}
</style>
