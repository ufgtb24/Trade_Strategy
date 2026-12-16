/**
 * compare 下 hits 行底部的反馈带(spec 6.13「图上」):这只股票、当前 pattern 的每条反馈一个横跨 [start, end] 的记号,
 * 几条范围交叠时错行(render/geometry.ts 的 packLanes),不叠压。本文件只管数据:日期 → K 线下标、错行、配色档、
 * 悬停文字、字放不放得下;画法在 render/chart.ts(makeRenderFeedbackMark),行高与带的顶在 render/subGeometry.ts。
 *
 * - 只画用户的反馈(isOwnFeedback):盲看标记(6.5)不在这里画,也打不开面板(stores/feedback.ts 的 openRecord);
 * - 配色档只照后端状态接口给的 red 与 status(朱红与否只在后端判一次):red → 朱红底黑字;status 为 unjudged(同一次
 *   形状上还在买你没评过的日子)→ 黄底黑字;其余(含状态还没取到)→ 常色,白底深灰描边黑字。hits 区底色是浅黄,
 *   常色靠描边认,不靠白底。页面上的状态只有 matched / unjudged / unmatched(「基准 node 对不上」在后端已并进
 *   unmatched,见 path2_web/annotation/match.py 的 shown_status);
 * - 选中的那条(feedbackMarkStyle):描边换成黑色并明显加粗(加粗的部分画在记号外侧,不挤字),压在别的记号上面;图上另有一条贯穿主副图的竖带
 *   标出它的日期范围(components/KlineChart.vue);选中的东西在它里面时(它是外层)不描粗边,记号下沿画一道底线;
 * - 记号上的字(feedbackLabelText)是点出的 node 名,逗号连起来;整串放不下时退成「第一个 node 名加 +n」
 *   (n 是没写出来的个数),再放不下或一个 node 都没点就只画记号,内容靠悬停看;
 * - 悬停文字不写任何「旧版本 / 过期」提示(反馈不过期,1.11);nodes 里当前拓扑已没有的 node 原样显示;
 * - 以前存下的记录上的 answer、dag 不上记号、不进悬停。
 */
import { isOwnFeedback, type AnnFeedback } from '../annotate/model'
import type { FeedbackStatusOf } from '../annotate/feedback'
import type { FeedbackDays } from '../types'
import { endIndex, startIndex } from '../annotate/boxGeometry'
import { packLanes } from './geometry'
import { CHIP_BG, VERMILION } from './annotateLanes'
import { MONO } from './fonts'
import { bi, biJoin, type Bi, type TipLang } from '../i18n/tipText'

/** 反馈带系列名(副图点击按它分流;e2e 也按它找) */
export const FEEDBACK_SERIES = 'feedback-strip'

/** 配色档:常色 / 朱红(app 还在买你说不该买的日子) / unjudged(同一次形状上还在买你没评过的日子) */
export type FeedbackTone = 'plain' | 'red' | 'unjudged'

/** 反馈带上的一个记号:K 线下标范围、错行后的行号、点出的 node(记号上的字由它来)、配色档、选没选中。 */
export interface FeedbackMark {
  id: string
  start: number
  end: number
  lane: number
  nodes: string[]
  tone: FeedbackTone
  selected: boolean
  /** 画淡(用户那一边有选中样本的成员框时,其余的反馈记号画淡;render/selHighlight.ts) */
  dim?: boolean
  /** 外层:选中的东西在这条反馈里面(如从它走进的一次 hit),记号下沿画一道底线 */
  under?: boolean
}

/** 记号的底色与描边(字一律黑)。常色描边是中等深度的深灰;朱红底、黄底也描同一种深灰 */
export const FEEDBACK_EDGE = '#555555'
/** unjudged 的黄底:取确认过的安全色「5 黄」#F0E442(spec 4.4 的 palette.html),要和三样分开(色值待验证,用户
 *  看图时判):白底常色(明度 L* 100,差约 11,另差在黄的浓淡)、hits 区浅黄底 HITS_FILL #fffbdb(L* 约 98,
 *  差约 9;那是很淡的奶油色,这是浓黄)、朱红 #E8875A(L* 约 66,差约 23)。hit 行的琥珀格 #fbbf24(L* 约 81)
 *  在上面几行,不在反馈带里,记号另有深灰描边。 */
export const FEEDBACK_UNJUDGED_FILL = '#F0E442'
export const FEEDBACK_TONE: Record<FeedbackTone, { fill: string; stroke: string }> = {
  plain: { fill: '#ffffff', stroke: FEEDBACK_EDGE },
  red: { fill: VERMILION, stroke: FEEDBACK_EDGE },
  unjudged: { fill: FEEDBACK_UNJUDGED_FILL, stroke: FEEDBACK_EDGE },
}
export const FEEDBACK_STROKE_W = 1.5
/** 选中的记号:黑色粗边(不论哪一档),比平常的描边粗一倍多 */
export const FEEDBACK_SELECTED_EDGE = '#000000'
export const FEEDBACK_SELECTED_STROKE_W = 3.5
/** 选中的记号向外扩的量:粗边多出来的部分全画在记号外侧,里面留给字的地方和没选中时一样 */
export const FEEDBACK_SELECTED_OUTSET = (FEEDBACK_SELECTED_STROKE_W - FEEDBACK_STROKE_W) / 2
/** 记号在一行里上下各留的空(行高 FEEDBACK_ROW_H 减两倍即记号高) */
export const FEEDBACK_MARK_PAD = 1.5
export const FEEDBACK_FONT_PX = 10
/** 字距记号左边的空 */
export const FEEDBACK_TEXT_PAD = 3

/** 记号的画法:底色照配色档;描边平常照配色档、细,选中时一律黑色粗边。 */
export function feedbackMarkStyle(m: Pick<FeedbackMark, 'tone' | 'selected'>): { fill: string; stroke: string; lineWidth: number } {
  const tone = FEEDBACK_TONE[m.tone]
  return m.selected
    ? { fill: tone.fill, stroke: FEEDBACK_SELECTED_EDGE, lineWidth: FEEDBACK_SELECTED_STROKE_W }
    : { fill: tone.fill, stroke: tone.stroke, lineWidth: FEEDBACK_STROKE_W }
}

/** 配色档:只照后端给的 red 与 status;没取到状态按常色。 */
export function feedbackTone(st: FeedbackStatusOf | null | undefined): FeedbackTone {
  return st?.red ? 'red' : st?.status === 'unjudged' ? 'unjudged' : 'plain'
}

/** 日期范围 → K 线下标范围(起点取当天或之后第一根,终点取当天或之前最后一根);整段落在 K 线外时为 null。 */
export function dateSpanToIdx(dates: readonly string[], start: string, end: string): [number, number] | null {
  if (!dates.length || start > end || start > dates[dates.length - 1] || end < dates[0]) return null
  const s = startIndex(dates, start)
  const e = endIndex(dates, end)
  return s <= e ? [s, e] : null
}

/**
 * 这只股票当前 pattern 的反馈 → 反馈带上的记号(已错行)。只取用户的反馈;落不到 K 线上的丢掉。
 * 错行:按起点先后贪心放进第一条放得下的行(范围交叠的不同行)。
 * look:每条画淡与否、是不是外层(图上的选中给;不给时都不淡、都不是外层)。
 */
export function feedbackMarks(list: readonly AnnFeedback[], dates: readonly string[],
                              statusById: Readonly<Record<string, FeedbackStatusOf | undefined>>,
                              selectedId: string | null,
                              look?: (id: string) => { dim: boolean; under: boolean }): FeedbackMark[] {
  const spans: { start_idx: number; end_idx: number; fb: AnnFeedback }[] = []
  for (const fb of list) {
    if (!isOwnFeedback(fb)) continue
    const span = dateSpanToIdx(dates, fb.start, fb.end)
    if (span) spans.push({ start_idx: span[0], end_idx: span[1], fb })
  }
  return packLanes(spans).map(({ start_idx, end_idx, lane, fb }) => ({
    id: fb.id, start: start_idx, end: end_idx, lane, nodes: [...(fb.nodes ?? [])],
    tone: feedbackTone(statusById[fb.id]), selected: fb.id === selectedId,
    ...(look ? look(fb.id) : {}),
  }))
}

/** 反馈带的行数(没有记号为 0)。 */
export function feedbackRowCount(marks: readonly FeedbackMark[]): number {
  return marks.length ? Math.max(...marks.map((m) => m.lane)) + 1 : 0
}

/** 字(等宽)写在宽 widthPx 的记号里放不放得下:按等宽字宽约 0.62 个字号估。 */
export function feedbackLabelFits(label: string, widthPx: number): boolean {
  return label.length * FEEDBACK_FONT_PX * 0.62 + 2 * FEEDBACK_TEXT_PAD <= widthPx
}

/**
 * 宽 widthPx 的记号上写什么字:点出的 node 名用逗号连起来;整串放不下时退成「第一个 node 名加 +n」
 * (n 是没写出来的个数);再放不下、或一个 node 都没点,返回空串(不画字,只画记号)。
 */
export function feedbackLabelText(nodes: readonly string[], widthPx: number): string {
  if (!nodes.length) return ''
  const full = nodes.join(', ')
  if (feedbackLabelFits(full, widthPx)) return full
  if (nodes.length < 2) return ''
  const short = `${nodes[0]}+${nodes.length - 1}`
  return feedbackLabelFits(short, widthPx) ? short : ''
}

/** 悬停框里的字转义(悬停框按 HTML 画;对话样本的悬停 annotate/saidSamples.ts 也用它)。 */
export const esc = (t: string) => t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!))

/** 悬停里一组日子写多少:最多写 DAYS_SHOWN 个,再多的写成「+n」。 */
export const DAYS_SHOWN = 4

/** 一组日子 → 悬停里的一串:日期用逗号连起来,超过 DAYS_SHOWN 个时只写前几个、后面写 +n。 */
export function daysText(days: readonly string[]): string {
  if (days.length <= DAYS_SHOWN) return days.join(', ')
  return `${days.slice(0, DAYS_SHOWN - 1).join(', ')} +${days.length - DAYS_SHOWN + 1}`
}

/**
 * 状态的来由(后端按天拆开的买点日 days),纯文字的几行:依次 in_range(范围里在买的;一天都没有写 none)、upheld
 * (范围外在买、你说过还算的)、unjudged(同一次形状上范围外在买、你还没评的)、cleared(在买、但你说过不算的)、
 * pos_sample(同一次形状上范围外在买、你还没评、这天是你的正样本,按不算算的),再单列 skill 判的两组 skill_upheld /
 * skill_cleared(skill 拿你标的那天比着判还带 / 不带毛病、你还没亲口评过的;和你说的 upheld / cleared 分开写,不并成
 * 同一种样子)。in_range 之外的各行有日子才写。记号悬停、侧栏行与面板里状态的悬停都照它写。
 */
export function feedbackDaysLines(days: FeedbackDays): string[] {
  const rows = [`in_range: ${days.in_range.length ? daysText(days.in_range) : 'none'}`]
  for (const k of ['upheld', 'unjudged', 'cleared', 'pos_sample'] as const) {
    if (days[k].length) rows.push(`${k}: ${daysText(days[k])}`)
  }
  for (const k of ['skill_upheld', 'skill_cleared'] as const) {
    const ds = days[k] ?? []
    if (ds.length) rows.push(`${k}: ${daysText(ds)}`)
  }
  return rows
}

/**
 * 悬停文字(HTML,键值排),依次:target、日期范围、family 的起点(一族才有)、`shared: n places`(和别处共享时才有;
 * places = 连同这一处一共几处,见 annotate/feedback.ts 的 sharedPlaces)、nodes(点了才有)、
 * note、status、状态的来由(按天拆开的买点日,见 feedbackDaysLines;状态取到了才有)、会话写的原因标签、状态取不到的原因、
 * 范围里有正样本时一行 `pos sample inside`。
 * 键与程序给的值等宽;note 是用户写的,正常字体加浅灰底。字一律黑。记录上以前存下的 answer、dag 不写。
 * 两版只差 `reason:` 的值(后端说明句,读 reason_bi;老接口只有 reason 时按数据原样):键与短标签是数据框的一部分,不翻。
 * 悬停时在 formatter 里 tipText() 取当前语言。
 */
export function feedbackTip(fb: AnnFeedback, st: FeedbackStatusOf | null | undefined, posInside: boolean,
                            places = 1): Bi {
  const range = fb.start === fb.end ? fb.start : `${fb.start} … ${fb.end}`
  const head = [`target: ${esc(fb.target)}`, `range: ${esc(range)}`]
  if (fb.target === 'family' && fb.family_start) head.push(`family_start: ${esc(fb.family_start)}`)
  if (places >= 2) head.push(`shared: ${places} places`)
  if (fb.nodes?.length) head.push(`nodes: ${fb.nodes.map(esc).join(', ')}`)
  if (fb.note) {
    head.push(`note: <span style='font-family:sans-serif;background:${CHIP_BG};padding:0 4px;border-radius:3px'>`
              + `${esc(fb.note)}</span>`)
  }
  head.push(`status: ${esc(st?.status ?? 'null')}`)
  if (st?.days) head.push(...feedbackDaysLines(st.days).map(esc))
  if (st?.tag) head.push(`tag: ${esc(st.tag)}`)
  const reason: Bi | null = st?.reason_bi ?? (st?.reason ? biJoin([st.reason]) : null)
  const tail = posInside ? ['pos sample inside'] : []
  const html = (l: TipLang) => {
    const rows = reason ? [...head, `reason: ${esc(reason[l])}`, ...tail] : [...head, ...tail]
    return `<span style='font-family:${MONO};color:#000000'>${rows.join('<br/>')}</span>`
  }
  return bi(html('en'), html('zh'))
}
