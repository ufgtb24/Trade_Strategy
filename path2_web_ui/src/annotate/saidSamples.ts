/**
 * 他在对话里对整天下的判断(「这天就该买」「这天整个不该买」),由 annotation-round 记进会话账本,和页面上放的样本
 * 同样算数(spec §2.3 最后一条、D13)。后端算好现在作数的那几条随 /mappings 带出(said_samples,
 * path2_web/annotation/ledger.py 的 dialog_samples:和页面上同一天的样本取晚的,covers 是被它盖掉的页面样本编号)。
 *
 * 页面只读、不写:它们不在标注里,点不中、改不了、删不了(要改他在对话里说,或在页面上同一天放一张样本盖掉它)。
 * 画法:同样本的三角与 bracket(正实心、负空心),旁边写 `said`、三角描虚线(靠形状与等宽标签认出来自对话,不靠颜色);
 * 悬停给原话与他说的时刻。被它盖掉的页面样本照旧画、画淡,不挂 ✓ / ✗,悬停写明被对话里更晚的话盖掉。
 * 对照(compare 的 ✓ / ✗)、反馈收进来的 hit 扣掉的正样本日,都把它和页面样本同样算(stores/compare.ts、stores/feedback.ts)。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { esc } from '../render/feedbackStrip'
import { CHIP_BG } from '../render/annotateLanes'
import type { SaidSample } from '../types'

/** 对话样本旁边写的标签(程序固定文字,等宽;界面上看得出它来自对话)。 */
export const SAID_LABEL = 'said'

/** 这张图上当前 pattern 的对话样本(said 是当前 pattern 的 app 的 mapping 带出的那几条;没有为空)。 */
export function saidOn(said: readonly SaidSample[] | null | undefined, symbol: string | null,
                       pattern: string | null): SaidSample[] {
  if (!said || !symbol || !pattern) return []
  return said.filter(s => s.symbol === symbol && s.pattern === pattern)
}

/** 被对话样本盖掉的页面样本编号。 */
export function coveredIds(said: readonly SaidSample[]): Set<string> {
  return new Set(said.flatMap(s => s.covers))
}

/** 对话样本的悬停(进 ECharts 悬停框,已转义):来自对话、他说的时刻、原话(他的字用正常字体加浅灰底,同反馈悬停里的 note),
 *  盖掉了同一天页面上的样本时写明是哪几张(画淡的那张和它落在同一处,悬停够不着它)。 */
export function saidTip(s: SaidSample): Bi {
  const quote = s.quote
    ? `<span style='font-family:sans-serif;background:${CHIP_BG};padding:0 4px;border-radius:3px'>${esc(s.quote)}</span>`
    : ''
  const at = s.at ?? ''
  const covers = s.covers.length
    ? biJoin([bi('<br>covers your sample on this day: ', '<br>盖掉了你这一天在页面上放的 sample：'), s.covers.map(esc).join(', ')])
    : null
  return biJoin([bi(`${SAID_LABEL}: you said this in the conversation; annotation-round recorded it as a sample `,
                    `${SAID_LABEL}：你在对话里说的，annotation-round 记成了 sample `), at, quote ? '<br>' : null, quote || null,
                 covers])
}

/** 被对话样本盖掉的页面样本的悬停。 */
export const COVERED_TIP: Bi = bi('what you said later in the conversation about this day counts instead of this sample',
                                  '你后来在对话里对这一天说的话盖掉了这个 sample，现在按那句算')
