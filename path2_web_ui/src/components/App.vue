<template>
  <div class="app">
    <TopBar class="top" />
    <LeftPanel class="left" />
    <main class="right"><ChartArea /></main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount } from 'vue'
import LeftPanel from './LeftPanel.vue'
import ChartArea from './ChartArea.vue'
import TopBar from './TopBar.vue'
import { useConfigStore } from '../stores/config'
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { useAppLinkStore } from '../stores/appLink'
import { useFeedbackStore } from '../stores/feedback'
import { useLastViewStore } from '../stores/lastView'
import { useSymbolStepsStore } from '../stores/symbolSteps'
import { parseLink } from '../annotate/directLinks'
import { onColumnKey } from './columnKeys'
import { onPeaksKey } from './peaksKey'
import { onSymbolStepKey } from './symbolStepKeys'
import { installPopoverGuards } from '../stores/popovers'
import { unsavedNow } from '../stores/unsaved'
import { keepFocusOnDisabled } from './disabledPress'

// 弹层(显示设置等)的 Esc 与点外面:在任何面板之前挂到 window 的捕获阶段,Esc 才排得在作答面板前面(stores/popovers.ts)
installPopoverGuards()
// 启动即加载 config,使 loadScanFile 能读到持久化的 last_selected_pattern
onMounted(() => { void useConfigStore().load() })
// 标注:启动即读一遍(全部批次重放出的状态);之后每次保存都换上后端回来的结果
onMounted(() => { void useAnnotationStore().load() })
// 当前 pattern 的 app(mapping 文件):启动即读一遍,之后窗口重新拿到焦点再读(stores/appLink.ts)
onMounted(() => { void useAppLinkStore().load() })
// 反馈的状态(stores/feedback.ts):store 一建起来就接好重取的时机(进 compare、换 pattern、存删反馈后、app 重跑、
// 窗口重新拿到焦点),不等图上或侧栏第一次用到它
useFeedbackStore()
// 看过的股票从打开页面起就开始记(前进、后退,stores/symbolSteps.ts),赶在下面回到上次那只之前
useSymbolStepsStore()
// 直达链接(格式见 annotate/directLinks.ts):页面带着链接打开时跟一次,地址的 # 部分变了再跟。
// 没带链接时回到上次看的地方(档、股票、侧栏页签,stores/lastView.ts);带着链接时链接优先,只从此开始记
const _links = useDirectLinkStore()
const _lastView = useLastViewStore()
const _follow = () => { void _links.follow(location.hash) }
onMounted(() => {
  if (parseLink(location.hash)) { _lastView.keep(); _follow() } else void _lastView.restore()
  window.addEventListener('hashchange', _follow)
})
onBeforeUnmount(() => window.removeEventListener('hashchange', _follow))

// 刷新、关页面前,标注这边有会丢的(stores/unsaved.ts)才让浏览器问一句,没有就一声不吭(问的字由浏览器定;页面没被点过时
// 浏览器不问)。扫描块改过的参数不算:每改一下就存进浏览器(stores/view.ts 的 updateWorkingCopy),刷新后能 restore,丢不了
function _guard(e: BeforeUnloadEvent) {
  if (unsavedNow().length) { e.preventDefault(); e.returnValue = '' }
}
onMounted(() => window.addEventListener('beforeunload', _guard))
onBeforeUnmount(() => window.removeEventListener('beforeunload', _guard))

// 左右栏的收起快捷键 Shift+L / Shift+R(columnKeys.ts)
onMounted(() => window.addEventListener('keydown', onColumnKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onColumnKey))
// Shift+K 开关 peaks(peaksKey.ts)
onMounted(() => window.addEventListener('keydown', onPeaksKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onPeaksKey))
// Alt+, / Alt+. 在看过的股票之间后退、前进(symbolStepKeys.ts)
onMounted(() => window.addEventListener('keydown', onSymbolStepKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onSymbolStepKey))

// 点在点不了的按钮上不夺走原话、输入框的焦点(./disabledPress.ts)
onMounted(() => window.addEventListener('pointerdown', keepFocusOnDisabled, true))
onBeforeUnmount(() => window.removeEventListener('pointerdown', keepFocusOnDisabled, true))
</script>

<!-- :root 变量、点不了的按钮、页面底色:和维修看板(RepairBoard.vue)共用 -->
<style src="../shared/theme.css"></style>

<style>
/* 左栏的宽度由它自己定(抽屉露出多少 + 靠图一侧的那条边,见 LeftPanel.vue),图区占其余 */
.app { display: grid; grid-template-columns: auto minmax(0, 1fr); grid-template-rows: auto 1fr; height: 100vh; }
.app > .top { grid-column: 1 / -1; }
.left { grid-column: 1; grid-row: 2; min-height: 0; }
.right { grid-column: 2; grid-row: 2; display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: auto; }
</style>
