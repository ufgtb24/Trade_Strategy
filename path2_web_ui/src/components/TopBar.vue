<template>
  <!-- data-rows:一行还是两行,只看页头的宽度(headerFit.ts) -->
  <header ref="barEl" class="top-bar" data-testid="top-bar" :data-rows="rows">
    <!-- 块页签:换整页(左栏、页头中段、图头、右栏一起换)。scan 页签的 testid 是 mode-scan(页面测试认它) -->
    <nav class="blocks" data-testid="block-tabs">
      <button type="button" :class="['btab', { on: !scanView }]" data-testid="block-annotation"
              :aria-pressed="!scanView" :title="tipText(ANNOTATION_TAB_TIP)"
              @click="appLink.enterAnnotationBlock()">annotation</button>
      <button type="button" :class="['btab', { on: scanView }]" data-testid="mode-scan"
              :aria-pressed="scanView" :title="tipText(scanTitle)" @click="toScan">scan</button>
    </nav>
    <!-- 标注块:pattern 下拉加流程导航(FlowNav.vue) -->
    <FlowNav v-if="!scanView" />
    <!-- 扫描块:画哪个 app 的扫描结果(active pattern)与它的参数 chip;没加载扫描时都不出现 -->
    <div v-else class="grp" data-testid="active-group">
      <template v-if="view.patternIds.length > 0">
        <span class="key" :title="tipText(ACTIVE_TIP)">active</span>
        <select :value="view.activePatternId ?? ''" data-role="active-pattern" class="active-pattern-select"
                :title="tipText(ACTIVE_TIP)" @change="onActivePatternChange">
          <option v-for="pid in view.patternIds" :key="pid" :value="pid">{{ pid }}</option>
        </select>
      </template>
      <ParamsChip :drawer-open="paramsDrawer" @toggle-drawer="paramsDrawer = !paramsDrawer" />
    </div>
    <!-- 两行时从这里换行:第二行是通知区和 tip;一行时不占地方 -->
    <span class="row-break" />
    <!-- 通知区:占中段与 tip 之间余下的宽度,内容靠右;撤销那一行在它最右(NoticeArea.vue) -->
    <NoticeArea />
    <!-- data-feedback-keep:开着 feedback / cut 面板时切语言不算「点面板外」,面板不关(正是要看它的悬停的时候) -->
    <div class="grp" data-testid="tip-group" data-feedback-keep :title="tipText(TIP_GROUP_TIP)">
      <span class="key">tip</span>
      <button type="button" :class="['entry', { on: tipLang === 'en' }]" data-testid="tip-en" :aria-pressed="tipLang === 'en'"
              @click="setTipLang('en')">en</button>
      <button type="button" :class="['entry', { on: tipLang === 'zh' }]" data-testid="tip-zh" :aria-pressed="tipLang === 'zh'"
              @click="setTipLang('zh')">zh</button>
    </div>
  </header>
</template>

<script setup lang="ts">
/**
 * 页头:页面最上面、整宽、白底,管流程和整页的事;换股票、换看法都不影响这里的东西。怎么看这张图在图头(ChartHeader.vue)。
 * 从左到右:
 * - 块页签 annotation / scan:换整页(没选上灰字、选上黑字加下划线,和图头上换看法的分段按钮长得不一样)。
 *   scan = 扫描文件里的结果:左栏是扫描面板,图头没有 mode、tool 只有 brush,右栏是诊断侧栏;加载扫描、从扫描列表选股
 *   也落在这里;没加载扫描时图区是 no_scan;进出时股票怎么带见 stores/view.ts 的 enterScan / leaveScan。
 *   annotation = 标注块:点它回到进扫描前的那种看法(annotate / compare / app),那种看法这时用不了就落在 annotate
 *   (stores/appLink.ts 的 enterAnnotationBlock)。点块页签算换上下文,开着的作答面板照旧关(有没存的先问)。
 * - 标注块:流程导航(FlowNav.vue)——pattern 下拉(当前 pattern,不写键名;下拉里有 unsorted · n 和 + new)、第几轮、
 *   两轮之间还是一轮走到哪一步、该谁、questions N(点它跳到左栏 questions 页)、维修看板与等他的工具毛病几件(RepairsNav.vue)。别的 pattern 有轮在走时由通知区的
 *   other 一块说。
 * - 扫描块:active(画哪个 app 的扫描结果,active pattern)与它的参数 chip(ParamsChip;参数抽屉开没开记在
 *   stores/panels.ts,抽屉画在图区)。
 * - 通知区(中段与 tip 之间余下的宽度,内容靠右):提示按「要不要用户动手」分成小块,撤销那一行摊开在最右;标注块
 *   显示标注的通知,扫描块只显示扫描的通知(休眠草稿)。宽度不够时先合小块、再截撤销那一行,页头不因通知变高
 *   (NoticeArea.vue)。
 * 找图的入口 symbol、random 不在这里,在标注块左栏的顶行(SymbolRandomRow.vue)。
 * - tip(最右):悬停说明的语言 en / zh(i18n/tipText.ts),管整页;只切悬停说明,按钮、字段名、术语不变。
 *   开着作答面板时切它不关面板(正是要看面板的悬停的时候)。
 * 看过什么一律不记。tip 是设置、不是浏览记录,记在 localStorage(刷新不丢)。
 * 一行还是两行只看页头有多宽(两块、来不来通知、导航走到哪都一样),窄了整条改两行、第二行放通知区和 tip;高度写死,
 * 换块、来通知 K 线都不跳(界线怎么来的见 headerFit.ts)。
 */
import { computed, onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore } from '../stores/view'
import { useAppLinkStore } from '../stores/appLink'
import { usePanelsStore } from '../stores/panels'
import { useProgressStore } from '../stores/progress'
import FlowNav from './FlowNav.vue'
import ParamsChip from './ParamsChip.vue'
import NoticeArea from './NoticeArea.vue'
import { mayLeave } from '../stores/leaveDraft'
import { pageHeaderRows, useElementWidth } from './headerFit'
import { bi, setTipLang, tipLang, tipText, type Bi } from '../i18n/tipText'
/** tip 一组的悬停(它自己也随语言切换) */
const TIP_GROUP_TIP = bi('language of the hover explanations (this one included); buttons, field names and terms stay as they are',
                         '悬停说明的语言（包括这一条）；按钮、字段名和术语不随之改变')
const ANNOTATION_TAB_TIP = bi('annotation: your boxes and samples, compared with the app of the current pattern (mode annotate / compare / app); coming back from 扫描 returns to the mode you left',
                              'annotation：你的框和 sample，和当前 pattern 的 app 对照（mode annotate / compare / app）；从扫描回来时回到离开时的那种 mode')
const ACTIVE_TIP = bi('active pattern: the app whose 扫描 results the chart draws', 'active pattern：图上画哪个 app 的扫描结果')

const view = useViewStore()
const { scanView } = storeToRefs(view)
const barEl = ref<HTMLElement | null>(null)
const barWidth = useElementWidth(barEl)
const rows = computed(() => pageHeaderRows(barWidth.value))
const appLink = useAppLinkStore()
/** 切到扫描块;开着的面板里有没存的字先问一声(stores/leaveDraft.ts) */
function toScan() { if (mayLeave()) view.enterScan() }
// 流程导航与通知区 other 一块读的进度:页头一挂上就取(在扫描块打开页面也取,切回标注块就有)
const prog = useProgressStore()
const { paramsDrawer } = storeToRefs(usePanelsStore())
/** scan 页签的悬停:扫描文件里的结果;没加载扫描时说怎么加载。 */
const scanTitle = computed<Bi>(() => {
  if (!view.scanFile) return bi('扫描 results; no 扫描 loaded; open or run one in the left panel', '扫描结果；没加载扫描；在左栏打开或跑一个')
  const name = view.currentScanName ?? ''
  return bi(`results saved in the 扫描 file ${name}: 扫描 window, active pattern of the 扫描, one band per node`,
            `扫描文件 ${name} 里存的结果：扫描窗口、这次扫描的 active pattern，每个 node 一条 band`)
})
function onActivePatternChange(e: Event) {
  view.setActivePattern((e.target as HTMLSelectElement).value)
}

onMounted(() => { void prog.refresh() })
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。白底,下沿一条线。高度写死(一行 32、两行 61,见 headerFit.ts):两块里放的东西
   不一样高、来了通知,都不改它;一行时不许自己折行,宽度不够由通知区按内容压。两行时在 row-break 处换行,中间那条
   空行高 0,两行贴着上下沿 */
.top-bar {
  display: flex; align-items: center; gap: 0 16px; flex-wrap: nowrap; height: 32px;
  padding: 4px 10px; background: #fff; border-bottom: 1px solid var(--line); color: var(--ink);
}
.row-break { display: none; }
.top-bar[data-rows="2"] { flex-wrap: wrap; align-content: space-between; height: 61px; }
.top-bar[data-rows="2"] > .row-break { display: block; flex-basis: 100%; height: 0; }
.grp { display: flex; align-items: center; gap: 6px; }
.key, .entry { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了(变灰)的样子见 shared/theme.css 的 button:disabled */
/* 块页签:没选上灰字,选上黑字加下划线(页签的样子,不是按钮) */
.blocks { display: flex; align-items: stretch; gap: 8px; align-self: stretch; padding-right: 12px; border-right: 1px solid var(--line-strong); }
.btab {
  font-family: var(--mono); font-size: 13px; padding: 1px 4px 0; border: none; border-bottom: 2px solid transparent;
  background: none; color: var(--ink-off); cursor: pointer;
}
.btab.on { color: var(--ink); border-bottom-color: var(--ink); font-weight: 600; }
.btab:focus:not(:focus-visible) { outline: none; }
.active-pattern-select {
  font-family: var(--mono); font-size: 12px; color: var(--ink); padding: 1px 4px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff;
}
</style>
