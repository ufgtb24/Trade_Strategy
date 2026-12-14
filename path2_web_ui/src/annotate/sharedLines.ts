/**
 * 共享的一行(原子反馈 spec 第 4 节「整行挑选在反馈之间是共享」、第 5 节「共享的校验在行一级」,D10):保存一条
 * 一行一行写的反馈时,各行带不带共享标识 issue、同一批里还要改别处的哪几行。纯函数,不碰网络和界面;
 * 面板状态在 stores/feedback.ts,写盘在 stores/annotation.ts 的 saveFeedback。
 *
 * 一行连着哪个共享(按先后认):
 * - 这一次挑来的整行(草稿行的 pick):连着挑来时那一条——它有共享标识就是那个;还没有(那一处的行还没和谁共享过)
 *   就是挑来的那一处那一行,存的时候取一个新值、同一批给那一行也带上;能不能共享看 pick.share(正样本、盲看记录里
 *   挑来的只复制:不带 issue,只记 from);
 * - 打开的已存的一行带着 issue(草稿行的 base):连着那个 issue;
 * - 都没有:不共享。
 * 别处 = 用户自己挑的反馈里带同一个 issue 的各行(正在存的这条除外;跨股票,也不分 pattern:后端校验不分 pattern,
 * 漏了哪一处整批会被拒。挑来时只在同一个 pattern 里共享,见 annotate/hints.ts)。
 * 一行原来连着一个共享、又从提示里挑来另一整行:连着挑来的那一条,原来那个不问就离开(同旧形状 issue 的「挑另一条
 * 就改指过去」)。
 *
 * 规则(同旧形状 issue 的 planIssueSave):
 * - 别处没有了(只有这一处):照存,原来的 issue 值留着(没有就不带),不问;
 * - 别处还有、原话(字连同原子、退出)和别处现在的一样:带上 issue(还没有值时取新值,同一批给挑来的那一行也带上);
 * - 别处还有、原话变了:要先问。all = 各处一批改成这一行(行首各处各管各的,不动);only_this = 这一行不带 issue,
 *   另立一行(只有一处,不用值),别处不动;
 * 一次保存只问一次,all / only_this 管这次全部改了的共享行。挑来的行一律记下 from(挑来的那一处的记录编号)。
 */
import { bodyOf, sameBody } from './atomText'
import type { DraftLine, LineShare } from './draftLines'
import type { FeedbackRow, IssueChoice } from './feedback'
import { isOwnFeedback, type AnnBodyPart } from './model'

/** 同一批里对别处一行的改动:改成 body、带上 issue。join 给了是头一回共享时挑来的那一处那一行(记录编号、第几行),
 *  没给就是带这个 issue 的各行(正在存的这条除外)一起改。 */
export interface LineShareWrite { issue: string; body: AnnBodyPart[]; join?: { id: string; line: number } }

/** 一次保存的安排:ask 为真表示还得先问 all / only_this;lines 是各行要带的 issue 与 from(和要存的各行一一对应);
 *  writes 是同一批里对别处的改动;changed 是原话变了、别处还共享着的行(行号从 0 起)与连同这一处一共几处。 */
export interface LineSharePlan {
  ask: boolean
  lines: LineShare[]
  writes: LineShareWrite[]
  changed: { line: number; places: number }[]
}

/** 别处的一行:记录编号、第几行、原话。 */
interface Member { id: string; line: number; body: AnnBodyPart[] }

/** 带 issue 的各行(用户自己挑的反馈里,selfId 那条除外)。 */
function membersOf(rows: readonly FeedbackRow[], issue: string, selfId: string | null): Member[] {
  const out: Member[] = []
  for (const { feedback: f } of rows) {
    if (!isOwnFeedback(f) || f.id === selfId) continue
    ;(f.lines ?? []).forEach((l, k) => { if (l.issue === issue) out.push({ id: f.id, line: k, body: l.body }) })
  }
  return out
}

/**
 * 保存时各行的共享怎么带(规则见模块说明)。
 * @param lines 要存的各行(草稿行,末尾不存的空行已去掉)
 * @param selfId 正在存的这条的编号(新建为 null)
 * @param rows 用户自己挑的全部反馈(全部股票、全部 pattern,含还没存完的)
 * @param choice 用户点的 all / only_this(还没点为 null)
 * @param newIssue 取一个新的 issue 值(每调一次一个不同的值)
 */
export function planLineShares(lines: readonly DraftLine[], selfId: string | null, rows: readonly FeedbackRow[],
                               choice: IssueChoice | null, newIssue: () => string): LineSharePlan {
  const plan: LineSharePlan = { ask: false, lines: [], writes: [], changed: [] }
  /** 头一回共享的那一行取过的新值(同一行被挑进两行时用同一个) */
  const fresh = new Map<string, string>()
  lines.forEach((l, k) => {
    const out: LineShare = {}
    const from = l.pick?.from ?? l.base?.from
    if (from) out.from = from
    plan.lines.push(out)
    const body = bodyOf(l.text, l.atoms, l.exits)
    let issue: string | null = null
    let others: Member[] = []
    let join: Member | null = null
    if (l.pick) {
      if (!l.pick.share) return
      issue = l.pick.issue
      if (!issue) {
        const src = rows.find(r => r.feedback.id === l.pick!.from && isOwnFeedback(r.feedback))?.feedback
        const line = src && src.id !== selfId ? src.lines?.[l.pick.line] : undefined
        if (line?.issue) issue = line.issue
        else if (line) join = { id: src!.id, line: l.pick.line, body: line.body }
      }
    } else if (l.base?.issue) issue = l.base.issue
    if (issue) others = membersOf(rows, issue, selfId)
    else if (join) others = [join]
    if (!others.length) {
      if (issue) out.issue = issue
      return
    }
    const same = sameBody(body, others[0].body)
    if (!same) plan.changed.push({ line: k, places: new Set(others.map(m => m.id)).size + 1 })
    if (!same && choice !== 'all') {
      if (choice === null) plan.ask = true
      return
    }
    if (!issue) {
      const key = `${join!.id}#${join!.line}`
      issue = fresh.get(key) ?? newIssue()
      fresh.set(key, issue)
    }
    out.issue = issue
    if (join) plan.writes.push({ issue, body, join: { id: join.id, line: join.line } })
    else if (!same) plan.writes.push({ issue, body })
  })
  return plan
}
