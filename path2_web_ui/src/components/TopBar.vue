<template>
  <header class="top-bar" data-testid="top-bar">
    <!-- 块页签:换整页(左栏、页头中段、图头、右栏一起换)。scan 页签的 testid 是 mode-scan(页面测试认它) -->
    <nav class="blocks" data-testid="block-tabs">
      <button type="button" :class="['btab', { on: !scanView }]" data-testid="block-annotation"
              :aria-pressed="!scanView" :title="tipText(ANNOTATION_TAB_TIP)"
              @click="appLink.enterAnnotationBlock()">annotation</button>
      <button type="button" :class="['btab', { on: scanView }]" data-testid="mode-scan"
              :aria-pressed="scanView" :title="tipText(scanTitle)" @click="view.enterScan()">scan</button>
    </nav>
    <template v-if="!scanView">
      <div class="grp" data-testid="pattern-group">
        <span class="key" :title="tipText(PATTERN_TIP)">pattern</span>
        <PatternPicker :value="ann.currentPattern" tid="top-pattern" :tip="PATTERN_TIP"
                       @pick="ann.setCurrentPattern($event)" />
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
    </template>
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
 *   (stores/appLink.ts 的 enterAnnotationBlock)。点块页签算换上下文,开着的作答面板照旧关。
 * - 标注块:pattern(当前 pattern,新放的样本归它;下拉里有 unsorted · n 和 + new);next 一格:当前 pattern 的一轮
 *   现在第几步(step k/4)、步名、该谁(you / skill)、questions 页还有几道这个 pattern 的题没答;当前 pattern 没有轮
 *   在走、别的 pattern 有时,显示那个并写出它的名字(浅灰底,是他起的名字);悬停写这一步做什么、做完怎么告诉会话、
 *   还能做什么(annotate/progress.ts,状态在 stores/progress.ts)。还没取到不显示,取失败写 load_failed。
 * - 扫描块:active(画哪个 app 的扫描结果,active pattern)与它的参数 chip(ParamsChip;参数抽屉开没开记在
 *   stores/panels.ts,抽屉画在图区)。
 * - 通知区(中段与 tip 之间余下的宽度,内容靠右):提示按「要不要用户动手」分成小块,撤销那一行摊开在最右;标注块
 *   显示标注的通知,扫描块只显示扫描的通知(休眠草稿)。宽度不够时先合小块、再截撤销那一行,页头不因通知变高
 *   (NoticeArea.vue)。
 * 找图的入口 symbol、random 不在这里,在标注块左栏的顶行(SymbolRandomRow.vue)。
 * - tip(最右):悬停说明的语言 en / zh(i18n/tipText.ts),管整页;只切悬停说明,按钮、字段名、术语不变。
 *   开着作答面板时切它不关面板(正是要看面板的悬停的时候)。
 * 看过什么一律不记。tip 是设置、不是浏览记录,记在 localStorage(刷新不丢)。
 */
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useAppLinkStore } from '../stores/appLink'
import { usePanelsStore } from '../stores/panels'
import PatternPicker from './PatternPicker.vue'
import ParamsChip from './ParamsChip.vue'
import NoticeArea from './NoticeArea.vue'
import { useProgressStore } from '../stores/progress'
import { TOTAL_STEPS } from '../annotate/progress'
import { bi, setTipLang, tipLang, tipText, type Bi } from '../i18n/tipText'
/** 页头 pattern 一组的悬停 */
const PATTERN_TIP = bi('the current pattern: new samples go to it', '当前 pattern：新的 sample 归到它下面')
/** tip 一组的悬停(它自己也随语言切换) */
const TIP_GROUP_TIP = bi('language of the hover explanations (this one included); buttons, field names and terms stay as they are',
                         '悬停说明的语言（包括这一条）；按钮、字段名和术语不随之改变')
const NEXT_FAILED_TIP = bi('could not fetch which step the round is at; it is fetched again when the window gets focus',
                           '没取到这一轮走到哪一步；窗口重新拿到焦点时再取')
const ANNOTATION_TAB_TIP = bi('annotation: your boxes and samples, compared with the app of the current pattern (mode annotate / compare / app); coming back from 扫描 returns to the mode you left',
                              'annotation：你的框和 sample，和当前 pattern 的 app 对照（mode annotate / compare / app）；从扫描回来时回到离开时的那种 mode')
const ACTIVE_TIP = bi('active pattern: the app whose 扫描 results the chart draws', 'active pattern：图上画哪个 app 的扫描结果')

const view = useViewStore()
const { scanView } = storeToRefs(view)
const ann = useAnnotationStore()
const appLink = useAppLinkStore()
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
/* 字体与色值见 App.vue 的 :root 变量。白底,下沿一条线。排成一行时高度不随块变:两块里放的东西不一样高,min-height
   取两块里最高的那样,换块时 K 线不跳(窄到折行时的压法与行数另管) */
.top-bar {
  display: flex; align-items: center; gap: 6px 16px; flex-wrap: wrap; min-height: 31px;
  padding: 4px 10px; background: #fff; border-bottom: 1px solid var(--line); color: var(--ink);
}
.grp { display: flex; align-items: center; gap: 6px; }
.key, .status, .entry { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.entry {
  padding: 1px 8px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.entry.on { border-color: var(--ink); box-shadow: inset 0 -2px 0 currentColor; }   /* 点不了(变灰)的样子见 App.vue 的 button:disabled */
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
.val { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.name { font-family: system-ui, sans-serif; font-size: 12px; color: var(--ink); padding: 0 4px; background: var(--chip-bg); border-radius: 3px; }   /* 他起的 pattern 名:自然字体、浅灰底 */
</style>
