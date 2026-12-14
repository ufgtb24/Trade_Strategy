/**
 * 贴在页面上的说明(annotation-round 写的「读成 X，所以改成 Y」与其余说明)的纯函数:形状、贴在哪、他点没点「不对」、
 * 点「不对」存成什么。不碰网络和界面;状态在 stores/remarks.ts,一条的样子在 components/RemarkItem.vue。
 *
 * 说明只经会话侧脚本写进轮次目录,后端 GET /remarks 原样投影还贴着的(已撤回的不在;格式见后端
 * path2_web/annotation/remarks.py,接口,改要先问用户)。两种(kind):
 * - read_as:会话多推了一步的读法,read 是「读成 X」的 X,change 是「所以改成 Y」的 Y;
 * - remark:其余说明(两种对不上、辅证没够线这类),text 是那一句。
 * 贴的地方恰好一样:question(题号)、feedback(他的反馈编号)、sample(样本编号)、symbol + date(一张图)。
 *
 * 「不对」由页面写进标注:一条回答记录 {id, pattern, question: 说明编号, value: wrong}(后端 store.py「回答记录」)。
 * 一条说明只留一个「不对」;再点一次就是撤回它(删掉那条记录)。下一轮会话照它把那一处改回去、写撤回记录,说明就不再贴着。
 */
import type { AnnReply, AnnState } from './model'
import type { Question } from './questions'

interface RemarkBase {
  schema: number
  id: string
  pattern: string
  created: string
  machine: string
  round: string
  question?: string
  feedback?: string
  sample?: string
  symbol?: string
  date?: string
}
export interface ReadAsRemark extends RemarkBase {
  kind: 'read_as'
  read: string
  change: string
}
export interface PlainRemark extends RemarkBase {
  kind: 'remark'
  text: string
}
export type Remark = ReadAsRemark | PlainRemark

/** 贴的地方的种类。 */
export type RemarkPin = 'question' | 'feedback' | 'sample' | 'chart'

export function pinOf(r: Remark): RemarkPin {
  return r.question ? 'question' : r.feedback ? 'feedback' : r.sample ? 'sample' : 'chart'
}

/** 一条说明的键:pattern 加编号(编号只在一个 pattern 里唯一)。 */
export const remarkKey = (pattern: string, id: string): string => `${pattern}\u0000${id}`

/** 他点的「不对」:{说明的键 → 那条回答记录的编号}(取编号小的那条;两台各点一次时另一条照旧在标注里)。 */
export function wrongMarks(state: AnnState | null): Map<string, string> {
  const out = new Map<string, string>()
  for (const r of state?.replies ?? []) {
    if (r.value !== 'wrong') continue
    const k = remarkKey(r.pattern, r.question)
    if (!out.has(k)) out.set(k, r.id)
  }
  return out
}

/** 点「不对」存成的回答记录。 */
export function wrongReply(r: Remark, id: string): AnnReply {
  return { id, pattern: r.pattern, question: r.id, value: 'wrong' }
}

/** 说明贴着的那张图:题贴着的图、样本那天、给的那张图、反馈那段的起点;找不到为 null。
 *  questions 是全部题(GET /questions),state 是当前标注(找样本、反馈所在的股票与日子)。 */
export function remarkChart(r: Remark, questions: readonly Question[], state: AnnState | null):
    { symbol: string; date: string } | null {
  if (r.symbol && r.date) return { symbol: r.symbol, date: r.date }
  if (r.question) {
    const q = questions.find(x => x.pattern === r.pattern && x.id === r.question)
    return q && 'symbol' in q && q.symbol && q.date ? { symbol: q.symbol, date: q.date } : null
  }
  for (const c of state?.charts ?? []) {
    if (r.sample) {
      const s = c.samples.find(x => x.id === r.sample)
      if (s) return { symbol: c.symbol, date: s.date }
    }
    if (r.feedback) {
      const f = (c.feedback ?? []).find(x => x.id === r.feedback)
      if (f) return { symbol: c.symbol, date: f.start }
    }
  }
  return null
}

/** 贴在某条反馈旁的说明,按写的先后。 */
export function remarksOnFeedback(remarks: readonly Remark[], fid: string): Remark[] {
  return remarks.filter(r => r.feedback === fid)
}

/** 说明一览的先后:新写的在前(同一时刻按编号)。 */
export function remarkOrder(remarks: readonly Remark[]): Remark[] {
  return [...remarks].sort((a, b) => (a.created < b.created ? 1 : a.created > b.created ? -1 : a.id < b.id ? 1 : -1))
}
