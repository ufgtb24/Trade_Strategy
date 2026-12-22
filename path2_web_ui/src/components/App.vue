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
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { useAppLinkStore } from '../stores/appLink'
import { useFeedbackStore } from '../stores/feedback'
import { useLastViewStore } from '../stores/lastView'
import { parseLink } from '../annotate/directLinks'
import { onColumnKey } from './columnKeys'
import { onPeaksKey } from './peaksKey'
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

// 刷新、关页面前,有没存的才让浏览器问一句,没有就一声不吭(问的字由浏览器定;页面没被点过时浏览器不问):
// - 标注这边会丢的各样(stores/unsaved.ts);
// - 探索态有未落盘/未固化的脏 WC 时(Task 13 双保险):localStorage 已实时兜底(updateWorkingCopy 每次编辑都落盘),
//   只是防用户误刷新丢当前编辑焦点。
const _view = useViewStore()
function _guard(e: BeforeUnloadEvent) {
  const anyDirty = Object.keys(_view.workingCopy).some(pid => _view.wcDirty(pid))
  if (anyDirty || unsavedNow().length) { e.preventDefault(); e.returnValue = '' }
}
onMounted(() => window.addEventListener('beforeunload', _guard))
onBeforeUnmount(() => window.removeEventListener('beforeunload', _guard))

// 左右栏的收起快捷键 Shift+L / Shift+R(columnKeys.ts)
onMounted(() => window.addEventListener('keydown', onColumnKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onColumnKey))
// Shift+K 开关 peaks(peaksKey.ts)
onMounted(() => window.addEventListener('keydown', onPeaksKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onPeaksKey))

// 点在点不了的按钮上不夺走原话、输入框的焦点(./disabledPress.ts)
onMounted(() => window.addEventListener('pointerdown', keepFocusOnDisabled, true))
onBeforeUnmount(() => window.removeEventListener('pointerdown', keepFocusOnDisabled, true))
</script>

<style>
/* 标注界面的共用字体与中性色(灰都取自用户确认过的安全色板):
   --mono       程序固定文字(字段名、状态、页签)的等宽字体
   --ink        文字一律黑
   --ink-off    没选上的状态(如未选中的页签),和点不了的按钮(见下 button:disabled)
   --ink-empty  空着的状态(如空页、占位)
   --line       面板分隔线;--line-strong 输入框边;--line-soft 页签栏下沿;--bar-bg 找图清单表头的底色(页头、图头是白底)
   --chip-bg    不在输入框里的业务内容(用户起的名字、清单里的股票代码)的浅灰底:白底上要看得出,和 --line-soft 同值;
                画布里画的、悬停框里的同一种底用 render/annotateLanes.ts 的 CHIP_BG(同值,测试核对);副图 band 表头
                隔行灰条上的名字底深一档,用同一文件的 CHIP_BG_ON_STRIPE(在灰条上和在白底上一样看得出)
   --hover-bg   清单行悬停的底:比 --chip-bg 深一档,行里名字的浅灰底照样看得出
   --name-max   页头上 pattern 名的最长宽度(pattern 下拉按钮、通知区 other 小块),超出截成省略号
   --edge-bg    左右栏栏边开着时的底(一大条浅灰面,不是名字的底,比 --chip-bg 浅一档,见 ColumnEdge.vue) */
:root {
  --mono: ui-monospace, "JetBrains Mono", "DejaVu Sans Mono", Consolas, monospace;
  --ink: #111;
  --ink-off: #888888;
  --ink-empty: #9ca3af;
  --line: #d1d5db;
  --line-strong: #9ca3af;
  --line-soft: #e4e4e7;
  --bar-bg: #fafafa;
  --chip-bg: #e4e4e7;
  --hover-bg: #d1d5db;
  --edge-bg: #f4f4f5;
  --name-max: 140px;
}
/* 点不了的按钮,全界面一种样子:字(连同按钮里的字)--ink-off、边框 --line(比能点的按钮的边浅)、白底、
   指针不是手形;悬停照旧说原因。各组件的按钮样式是 scoped 的(带属性选择器,优先级更高),这里用 !important
   压住,组件里不再各写一套禁用样式。按下(.on)的下沿线写成 currentColor 的,随字一起变灰。
   灰之外的颜色不用来表示「点不了」;灰只用在空着、没选上和点不了这三种状态上(界面文字风格的规矩)。 */
button:disabled, button:disabled * { color: var(--ink-off) !important; }
button:disabled { border-color: var(--line) !important; background: #fff !important; cursor: default !important; }
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; color: #0f172a; }
/* 左栏的宽度由它自己定(抽屉露出多少 + 靠图一侧的那条边,见 LeftPanel.vue),图区占其余 */
.app { display: grid; grid-template-columns: auto minmax(0, 1fr); grid-template-rows: auto 1fr; height: 100vh; }
.app > .top { grid-column: 1 / -1; }
.left { grid-column: 1; grid-row: 2; min-height: 0; }
.right { grid-column: 2; grid-row: 2; display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: auto; }
</style>
