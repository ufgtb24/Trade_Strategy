/**
 * 页头(TopBar.vue)、图头(ChartHeader.vue)是一行还是两行、图头收起了哪几样:只看宽度(页头看自己的宽度;图头量哪个
 * 宽度由在哪一块、compare 与 app 此刻点不点得了定,见下),不看当前是哪种看法、来了几条通知、开没开 peaks、流程走到
 * 哪一步、打开的是哪只股票。这样用着用着 K 线图不会跳:两条头的高度只随宽度变,宽度不变,K 线区的上沿和高度就不变(来提示、
 * 开拓扑浮窗也不挤它:通知在页头通知区里、浮窗浮在图上)。
 *
 * 界线是常数,不量当前的内容。每条界线是「最长的内容这样收起后刚好排成一行」的宽度,实测加约 2px 余量;内容变短只会
 * 留出空白,不会少折一行,反过来也一样。最长的内容(改了这些地方的字、字号、间距,要照它重量界线):
 * - 页头(标注块,扫描块的内容短得多):块页签;流程导航带全所有项——pattern 名截到最长宽度 --name-max、两轮之间(写
 *   next round)且两位数、ask 写 skill、questions 三位数、tool_needs_you 与 tool_noted 两位数;通知区压到底(小块合成 notices N、撤销那一行只剩
 *   undo ok);tip。
 * - 图头(compare,三种看法里最长的):股票代码取行情里最宽的五个字母;mode 三个按钮;tool 的 box point feedback;
 *   app 名截到最长宽度(约 12 个等宽字符,超出截成省略号,完整的在悬停);运行状态 load_failed;display 按钮上 peaks
 *   一段写 peaks load_failed(peaks 那一段永远不截,档位、nodes 那一段按钮自己会截光)。
 *
 * 页头:宽度 ≥ PAGE_ONE_ROW_MIN 一行;窄于它整条改两行,第二行放通知区和 tip。一行时宽度不够,在通知区自己的宽度里
 * 按内容压(合小块、截撤销那一行,NoticeArea.vue;pattern 名本来就有最长宽度),这些都不改高度。
 * 图头按一个宽度依次收起,收起的东西都进悬停:
 *   fold none 全露 → app 收起 app 名(名字在 compare / app 按钮的悬停里,运行状态 loading 留着)→ keys 再收起 mode、tool
 *   两个键名(各按钮的悬停先写键名那一句)→ 还放不下,改两行(第二行靠右放 app 名一组与 display,两个键名照样收着)。
 *   同一宽度下三种看法与扫描块收起的一样多,高度一样。display 摘要里截档位、nodes 由按钮自己的样式按内容截,不改高度
 *   (DisplaySettings.vue)。按哪个宽度:
 * - 标注块:三种看法(annotate、compare、app)都按「这一时刻三种看法的图那一列里最窄的那个」(narrowestChartWidth,
 *   ChartArea.vue 算)。三种看法的图那一列不一样宽:annotate、compare 右边是标注侧栏,app 右边是诊断侧栏或只有栏边;
 *   两种右栏的开合、宽度各记各的(stores/panels.ts),所以两边都要算、取较小的那个。各按自己那一列收,左栏变宽或窗口
 *   变窄时会出现 compare 两行、app 一行,换看法 K 线跳;只按 compare 那一列算也不行:诊断侧栏开着且比标注侧栏宽时,
 *   app 那一列反而更窄,放不下的图头会被判成一行。不在显示的那个右栏没有画出来,宽度按 columnLayout.ts 的 rightWidth
 *   从记下的宽度算;量的是整块图区(图那一列 + 栏边 + 右栏)的宽度,它在三种看法下一样,换看法时用来收起的宽度不变。
 *   compare、app 都点不了(stores/appLink.ts 的 available 为假:当前 pattern 没有 app、mapping 还没读到,或还没打开
 *   股票)时不算 app 那一列,只按 annotate、compare 那一列:那时切不到 app,而诊断侧栏的开合、宽度和扫描块共用,
 *   不该因为在扫描块拖宽了它就让 annotate 多收。代价:诊断侧栏开着且比标注侧栏宽时,点得了与点不了之间一变(在有 app
 *   与没有 app 的 pattern 之间来回换、页面刚打开 mapping 才读到、窗口重新拿到焦点重读 mapping 后有无变了、打开第一只
 *   股票),收起多少可能跟着变,不止一档、行数也可能变,K 线跟着挪;换看法本身不变。
 * - 扫描块:按图头自己的宽度(图那一列;左右栏拖宽、收起都会改它)。
 *
 * 高度写死在两个组件的样式里(height,不是 min-height):页头一行 32、两行 61,图头一行 27、两行 51。纵向的底线:
 * annotate 下 页头 + 图头 + 主图顶上留白 ≤ 71(两条都是一行时是 32 + 27 + 8 = 67);compare、app、扫描块的留白 40
 * 见 render/chart.ts 的 mainGridTop。
 *
 * 量不到宽度时(单元测试里宽度是 0,或没有 ResizeObserver)按最宽算:一行、什么都不收。
 */
import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { EDGE_W } from './columnLayout'

/** 页头一行放得下最长内容的最窄宽度(px);窄于它改两行 */
export const PAGE_ONE_ROW_MIN = 1553

/** 图头收起了哪几样:none 全露;app 收起 app 名;keys 再收起 mode、tool 两个键名 */
export type ChartFold = 'none' | 'app' | 'keys'
/** 图头收起这么多时一行放得下最长内容的最窄宽度(px);keys 也放不下就改两行 */
export const CHART_ONE_ROW_MIN: Readonly<Record<ChartFold, number>> = { none: 1032, app: 931, keys: 861 }

/** 图头这一宽度下收起多少、几行 */
export interface ChartHeaderFit { fold: ChartFold; rows: 1 | 2 }

/** 页头几行(宽度量不到时一行) */
export function pageHeaderRows(width: number): 1 | 2 {
  return width <= 0 || width >= PAGE_ONE_ROW_MIN ? 1 : 2
}

/** 图头收起多少、几行(宽度量不到时全露、一行) */
export function chartHeaderFit(width: number): ChartHeaderFit {
  if (width <= 0 || width >= CHART_ONE_ROW_MIN.none) return { fold: 'none', rows: 1 }
  if (width >= CHART_ONE_ROW_MIN.app) return { fold: 'app', rows: 1 }
  return { fold: 'keys', rows: width >= CHART_ONE_ROW_MIN.keys ? 1 : 2 }
}

/**
 * 标注块里三种看法的图那一列中最窄的宽度(CSS 像素),图头按它收起。
 * areaW:整块图区(图那一列 + 右栏的栏边 + 右栏)的宽度,三种看法下一样;rights:各种右栏开着时占的宽度(收着为 0;
 * annotate、compare 的标注侧栏,app 的诊断侧栏,columnLayout.ts 的 rightWidth;compare、app 点不了时诊断侧栏由调用方
 * 按 0 传)。
 * 图区宽度量不到(0)时返回 0(按最宽算);量到了而图那一列被右栏挤没了,按 1 算(收起全部、两行),不当成量不到。
 */
export function narrowestChartWidth(areaW: number, rights: readonly number[]): number {
  if (areaW <= 0) return 0
  return Math.max(1, areaW - EDGE_W - Math.max(0, ...rights))
}

/** 元素现在的宽度(CSS 像素):挂上时量一次,之后宽度变了(ResizeObserver)再量;量不到时是 0。 */
export function useElementWidth(el: Ref<HTMLElement | null>): Ref<number> {
  const width = ref(0)
  const measure = () => { width.value = el.value?.getBoundingClientRect().width ?? 0 }
  let ro: ResizeObserver | null = null
  onMounted(() => {
    measure()
    if (typeof ResizeObserver !== 'undefined' && el.value) {
      ro = new ResizeObserver(measure)
      ro.observe(el.value)
    }
  })
  onBeforeUnmount(() => ro?.disconnect())
  return width
}

/** 窗口宽度(CSS 像素):挂上时取一次,窗口变宽变窄时再取(右栏最宽半屏,算不在显示的右栏有多宽要用它)。 */
export function useViewportWidth(): Ref<number> {
  const width = ref(window.innerWidth)
  const measure = () => { width.value = window.innerWidth }
  onMounted(() => { measure(); window.addEventListener('resize', measure) })
  onBeforeUnmount(() => window.removeEventListener('resize', measure))
  return width
}
