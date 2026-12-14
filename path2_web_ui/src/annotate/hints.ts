/**
 * 提示列表(规格 `.scratch/feature-unification/spec.md` 第 7 节「看得见已有的；提示列表」,agent 默认 D4～D6、D32;
 * 整行挑选照 `.scratch/feedback-atom-concept/spec.md` 第 1 节「提示」、第 4 节「整行挑选在反馈之间是共享」「挑来时」):
 * 纯函数,不碰网络和界面。原话编辑器(components/LinesEditor.vue)与给框起名、加属性(components/BoxPanel.vue)按这里
 * 的规则弹出、筛、排;候选从标注的全部记录里取(buildHintPool),由装它们的一方给。
 *
 * 候选两种:
 * - 特征(feature):全部特征,同名的几条(两台机器各建了一条)并成一条;名字去掉首尾空白(认引用就按它比)。还没有
 *   特征记录、下次保存会补建的主动引用(annotate/featureRecords.ts 的 wordIsNew:没有特征现在叫它、也没有哪个特征
 *   以前叫过它)也当一条特征列,挑它和挑已有的一样;只被已删的特征叫过、没接上的字不列。挑一条特征插进原话的是对它
 *   的主动引用(D5)。每条带:原话里用过几处(places;认引用的规则 annotate/mentions.ts,带名字历史:主动引用和自动
 *   匹配都算、退出的不算,一处 = 一条记录,feedback 含盲看标记,加 sample)、框里用过几处(box、attr:同特征页
 *   `box×n · attr×m`,跨全部图与 pattern 的用量)、各 pattern 里用在哪(uses,见下「用到」)。原话里的处数和对照窗
 *   (annotate/atomPeek.ts)按这个特征翻的是同一批;
 * - 整行(line):写过的一行原话(连同主动引用),按共享认:带同一个共享标识 issue 的各行是一条,没带的一行自成一条;
 *   原话一字不差的几条只列处数多的那条。正在写的这条记录自己的行不列;只有一个主动引用的行不列(和那个特征重了)。
 *   挑来是共享还是复制:挑来的那一处是同一个 pattern 里用户的反馈(isOwnFeedback)才共享;正样本、盲看记录里的(D14)、别的
 *   pattern 的(issue 是对一个 app 挑出的毛病)只复制;挑到正样本、盲看里的一律复制(装编辑器的一方给 copyOnly)。
 * 「一处」是用过它的一条记录(同一条里用了几次算一处)。每处记下股票、pattern、日期范围、编号的序号(最近用过
 * 按它比,没有时间戳可用,同 annotate/feedback.ts 的 issueChoices)和用到它的那几行挂的 node。
 *
 * 用到(规格第 10 节,同后端 path2_web/annotation/feature_checks.py 的 used_features):特征在 pattern P 里用到 =
 * P 的 mapping 写了它(由装它的一方给 mapped)、P 的样本(正负都算)收的框框它或记了它这个属性、P 的 pattern 定义
 * (带引用的各行,没有就是纯文字)里引用了它、P 的样本原话里引用了它、P 的反馈原话(用户写的 picked、题带出的作答
 * asked、盲看标记 blind,分法同后端 feature_checks.feedback_source)里引用了它。特征定义、框的 note 里的引用不算。
 *
 * 写在哪一边(sideOf):反馈一边是写反馈原话(用户写的、题带出的作答、盲看标记);样本一边是写样本原话(正负样本都算)和给框
 * 起名、加属性;pattern 定义两边都不是。特征本身不分正负:同一个特征在反馈里常带着否定写(「还没稳定」引用的是
 * 「稳定」),在样本里照正面写,所以不按特征分类、不藏任何一条,只按它以前在哪一边用过排先后,让写反馈时样本那边的、
 * 写样本时反馈那边的特征沉到后面。
 *
 * 排(D4、D32):特征先按这个 pattern 用到没有分前后。写在某一边时,用到的那一档里只在另一边用到的(写反馈时只有框、
 * 属性、样本原话;写样本、起名时只有反馈原话)排在别的后面,三档:用到、只在另一边用到、没用到;mapping、pattern
 * 定义两边都不算,写了它的照算用到。写 pattern 定义时两档:用到、没用到。同一档里这一边用过的处数多的在前(反馈
 * 一边数反馈原话里的处数;样本一边数样本原话里的处数加框数、属性数;pattern 定义数全部原话里的处数),一样多时最近
 * 用过的在前(原话里的那一处或用到它的框,编号的序号大的),最后按字。这个 pattern 什么都没用过时全部特征同在
 * 「没用到」一档,也就按全局这一边的处数排。挂着 node、话还空着时同样按这一边的处数排。列表上每条特征显示的数
 * (count)就是排序用的这一边的处数,最近用过的那一处也只在这一边的原话里取;places 仍是全部原话里的处数,和对照窗
 * 翻的是同一批。整行按档(同 pattern 同 node 用过 → 同 pattern 别的 node → 其余)、处数、
 * 最近、字排。
 *
 * 看得见已有的(D6;seenOf):敲一个说法、在原话里选中一段要标成特征、给框起名或加属性时,列出名字和敲的字一样的
 * 特征(same_name)和名字被敲的字包含的特征(contained:敲「不稳定」时看得到「稳定」),最多 SEEN_MAX 条,同名的在前、
 * 其余照上面的排法;各带框里、原话里用过几处。只让用户看见,不替他选、不拦:原话编辑器里它们只是信息,挑不了、
 * ↑↓ 不移到、Enter 不挑(挑一条被包含的会把正在打的字换掉,意思就变了);起名、加属性时点它是用这个特征。
 *
 * 什么时候列什么(原话编辑器):
 * - 一行挂着 node、话还空着(nodeHints):列这些 node 下用过的特征(同 pattern 的在前,再是别的 pattern 上同名 node 的),
 *   处数多的在前、一样多时最近用过的在前,最多 HINT_MAX 条;
 * - 在一行里敲字(typedHints):先是看得见已有的(拿正在打的那一段比),再是整行和特征。整行拿这一行的全部字去筛
 *   (挑了就把这一行整个换成那一行),最多 LINE_MAX 条;特征拿「正在打的那一段」去筛(hintQuery:从光标往回到最近
 *   的标点、空白、主动引用或行首)。筛 = 名字里一字不差地含着筛的字(英文不分大小写),只留筛中的,筛中的那一段加粗;
 *   已经列在看得见已有的里的不重复列。整行和特征一共最多 HINT_MAX 条;
 * - 打了触发字 `[` 或 `【`(triggerQuery / triggerHints):不管这一行有没有字,一列列出全部特征(不限条数),触发字后面
 *   接着打的字拿来筛;名字被它包含的另列在前头(看得见已有的,不含同名的:同名的就是要挑的那一条);挑了连触发字
 *   一起换成那个特征的主动引用。筛不中、也没有已有的时不列;
 * 在一行里选中了一段能标成特征的字时,编辑器在工具行下面列 seenOf(选中的字)。
 *
 * 退出(annotate/exits.ts):行里的 {exit} 和记录上的 note_exits 一起算。用过特征的处数照认引用的规则,退出的不算。
 *
 * 原话里的特征名(featureMarks):一行原话里引用了特征的各处(annotate/mentions.ts 认引用的规则,和会话认「被引用的
 * 特征」是同一条:主动引用接上了特征的——写着旧名、照名字历史认到现在那个特征的也算,标出 former——以及自动匹配上的;
 * 主动引用是边界,它里面套着的短名字不另算;自动匹配只认现在的名字;退出的那几处不算,它们也是边界),编辑器照它在字
 * 底下画线——有定义的实线、没定义的虚线;写着旧名的主动引用另把原子的框换成虚线框。
 *
 * 别的股票的日期(foreignDates):整行挑来的一行里,和挑来那一处原话里一样的日期标出(要改这类日期就是
 * only this,D17),用户改动过的日期不再标。
 */
import { featureUsage, copyBody, idSeq, isAtomPart, isBlindMark, isOwnFeedback, lineText, type AnnBodyPart, type AnnFeature, type AnnFeedback, type AnnLine, type AnnState, type NoteExit } from './model'
import { counted, mentions, trimName, utf16Offsets, type MentionKind } from './mentions'
import { bodyMarks, recordMentionLines } from './exits'
import { reusedNames, wordIsNew, type NamesRead } from './featureRecords'

/** 一次最多列几条(D1,待验证)。 */
export const HINT_MAX = 8
/** 其中整行最多几条(待验证):整行拿整行的字去筛,短的字时会把特征挤出列表。 */
export const LINE_MAX = 3
/** 看得见已有的最多列几条(D6,待验证)。 */
export const SEEN_MAX = 5

/** 用过一条候选的一处:那条记录的编号、来源(用户写的反馈、题带出的作答、盲看标记、正 / 负样本)、股票、pattern、日期范围、
 *  编号的序号,和用到它的那几行挂的 node。 */
export interface HintPlace {
  id: string
  source: RecordSource
  symbol: string
  pattern: string | null
  start: string
  end: string
  seq: number
  nodes: string[]
}

/** 整行挑来要用的:共享标识(那一行还没和谁共享过时为 null)、挑来的那一处(记录编号与第几行,从 0 起)、
 *  能不能共享(那一处是用户的反馈才能;正样本、盲看记录里的行只能复制)、那一行行首挂的 node、原话。 */
export interface LinePick {
  issue: string | null
  from: string
  line: number
  share: boolean
  nodes: string[]
  body: AnnBodyPart[]
}

/** 一个特征在一个 pattern 里用在哪(同后端 used_features 的来源;mapping 由装它的一方另给):框与属性、pattern 定义、
 *  正 / 负样本原话、用户写的反馈、题带出的作答、盲看标记。 */
export type UseSource = 'box' | 'pattern_definition' | 'pos' | 'neg' | 'picked' | 'asked' | 'blind'
/** 原话写在哪种记录里(用到的来源里属于一条记录的那几种)。 */
export type RecordSource = 'picked' | 'asked' | 'blind' | 'pos' | 'neg'

/** 一条特征候选(还没按这一行筛、排):键(feature:名字)、名字、同名的几条特征的编号(还没有特征记录的为空)、
 *  定义(同名几条里写了定义的那条的)、原话里用过的各处、框数与属性数、各 pattern 里用在哪、最近用过的序号。 */
export interface FeatureEntry {
  kind: 'feature'
  key: string
  text: string
  fids: string[]
  definition: string | null
  places: HintPlace[]
  box: number
  attr: number
  uses: Map<string | null, Set<UseSource>>
  seq: number
}

/** 一条整行候选。 */
interface LineEntry { kind: 'line'; key: string; text: string; places: HintPlace[]; line: LinePick }

/** 全部候选(buildHintPool 从标注读结果里取):特征、整行;featureList 是认引用用的特征清单(同标注状态里的 features)。 */
export interface HintPool {
  features: FeatureEntry[]
  lines: LineEntry[]
  featureList: readonly AnnFeature[]
  /** 名字历史({旧名: [特征编号…]},标注读结果的 name_history.by_name;没有为 undefined):原话编辑器认写着旧名的主动引用 */
  history?: Readonly<Record<string, readonly string[]>>
  /** 名字被再用(annotate/featureRecords.ts 的 reusedNames):别的特征以前叫过、眼下没人叫的名字 → 写着它的主动引用的处数
   *  (哪儿都没写着的也在里面,处数为 0;原话编辑器据此认「亲手标的是一个旧名」) */
  reuse?: ReadonlyMap<string, number>
}

/** 空的候选(还没读到标注时)。 */
export const EMPTY_POOL: HintPool = { features: [], lines: [], featureList: [] }

/** 列表里的一条。match 是筛中的那一段在 text 里的 [起, 止)(没筛为 null);latest 是悬停里附的那一处(最近用过的;
 *  特征只在这一边的原话里取);places 是用过几处(特征是全部原话里的,和对照窗翻的同一批);count 是列表上显示的数
 *  (特征是排序用的这一边的处数,见 countOf;整行同 places);side 是特征那一条按哪一边排的(sideOf)。
 *  特征另带编号、定义、框数、属性数;seen 是看得见已有的那几条的来由(同名 / 名字被包含),
 *  原话编辑器里它们只是信息;near 是起名时和敲的字有共同字(起名、加属性时排最前、加粗);整行另带挑来要用的。 */
export interface HintItem {
  kind: 'feature' | 'line'
  key: string
  text: string
  places: number
  count: number
  side?: HintSide | null
  latest: HintPlace | null
  match: [number, number] | null
  fids?: string[]
  definition?: string | null
  box?: number
  attr?: number
  seen?: 'same_name' | 'contained' | 'former_name'
  near?: boolean
  line?: LinePick
}

/** 提示是在哪儿写的:当前 pattern、正在写的这条记录的编号(它自己的行不当整行候选);copyOnly 为真时挑来的整行一律
 *  复制(正样本、盲看里写,D14);mapped 是这个 pattern 的 app 的 mapping 写了的特征编号(没有 app 或还没读到为空);
 *  kind 是正在写的原话是哪种记录(认引用的记录种类,不给为 feedback;特征按它定写在哪一边排,见模块说明)。 */
export interface HintScope {
  pattern: string | null
  selfId: string | null
  copyOnly?: boolean
  mapped?: ReadonlySet<string>
  kind?: MentionKind
}

/** 列表的上下文:写在哪儿(HintScope)、这一行挂的 node;naming 为真是给框起名、加属性(排法多一层,见模块说明)。 */
export interface HintCtx extends HintScope {
  nodes: readonly string[]
  naming?: boolean
}

/** 提示列表的来源(装原话编辑器的一方给):全部候选、写在哪儿(HintScope)。 */
export interface HintSource extends HintScope {
  pool: HintPool
}
/** 一行里别的股票的日期从哪来:挑来的那一处的股票与原话(两边写法一样的日期标出)。 */
export interface ForeignSource { symbol: string; source: string }

/** 一处用过的 node 并进已有的那一处(同一条记录用了几次算一处)。 */
function addPlace(places: HintPlace[], p: HintPlace): void {
  const had = places.find(x => x.id === p.id)
  if (!had) { places.push({ ...p, nodes: [...p.nodes] }); return }
  for (const n of p.nodes) if (!had.nodes.includes(n)) had.nodes.push(n)
}

/** 一条记录:编号、种类、来源(用到的来源)、股票、pattern、日期范围、原话各行(新写法)或 note 与点出的 node(旧写法)、
 *  能不能共享行。 */
interface Rec {
  id: string
  kind: MentionKind
  source: RecordSource
  symbol: string
  pattern: string | null
  start: string
  end: string
  lines?: readonly AnnLine[]
  note?: string
  note_exits?: readonly NoteExit[]
  nodes?: readonly string[]
  share: boolean
}

/** 一条反馈这种记录按谁挑的那天分来源:用户自己挑的 picked、题带出的作答 asked(答「是」「不是」都算)、盲看标记
 *  blind;同后端 feature_checks.feedback_source。能不能共享另按 isOwnFeedback(答「不是」的作答是他的反馈,能共享)。 */
function feedbackSource(f: Pick<AnnFeedback, 'source'>): RecordSource {
  return isBlindMark(f) ? 'blind' : f.source === 'picked' ? 'picked' : 'asked'
}

/** 标注状态里的全部反馈(含盲看记录)与样本,摊成一样的形状(样本的日期范围是样本日那一天)。 */
function recordsOf(state: AnnState): Rec[] {
  const out: Rec[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      out.push({ id: f.id, kind: 'feedback', source: feedbackSource(f), symbol: c.symbol,
                 pattern: f.pattern, start: f.start, end: f.end, lines: f.lines, note: f.note, note_exits: f.note_exits,
                 nodes: f.nodes, share: isOwnFeedback(f) })
    }
    for (const s of c.samples) {
      out.push({ id: s.id, kind: 'sample', source: s.judgment === 'pos' ? 'pos' : 'neg', symbol: c.symbol, pattern: s.pattern,
                 start: s.date, end: s.date, lines: s.lines, note: s.note, note_exits: s.note_exits, share: false })
    }
  }
  return out
}

const bodyKey = (body: readonly AnnBodyPart[]): string => JSON.stringify(body)
/** 一条记录当一处(用到它的那几行挂的 node 另给)。 */
const placeOf = (r: Rec, nodes: string[]): HintPlace =>
  ({ id: r.id, source: r.source, symbol: r.symbol, pattern: r.pattern, start: r.start, end: r.end, seq: idSeq(r.id), nodes })

/** 记一个来源:特征在 pattern 里用在了哪。 */
function addUse(e: FeatureEntry, pattern: string | null, source: UseSource): void {
  const s = e.uses.get(pattern) ?? e.uses.set(pattern, new Set()).get(pattern)!
  s.add(source)
}

/**
 * 从标注读结果里取全部候选(规则见模块说明):特征(同名并成一条,加上下次保存会补建的主动引用)、整行(按共享认)。
 * 跨股票、跨 pattern;盲看记录和样本也算。
 */
export function buildHintPool(read: NamesRead): HintPool {
  const state = read.state
  const history = read.name_history?.by_name
  const recs = recordsOf(state)
  const groups = new Map<string, { body: AnnBodyPart[]; issue: string | null; places: HintPlace[];
                                   members: { rec: Rec; line: number; from?: string; nodes: string[] }[] }>()
  for (const r of recs) {
    ;(r.lines ?? []).forEach((l, k) => {
      const nodes = (l.nodes ?? []).map(b => b.node)
      // 没字的行不当整行;只有一个主动引用的行也不当(和那个特征重了,挑特征就是)
      if (!lineText(l).trim() || (l.body.length === 1 && isAtomPart(l.body[0]))) return
      const issue = r.share && l.issue ? l.issue : null
      const key = issue ? `issue:${issue}` : `${r.id}#${k}`
      const g = groups.get(key) ?? { body: copyBody(l.body), issue, places: [], members: [] }
      addPlace(g.places, placeOf(r, nodes))
      g.members.push({ rec: r, line: k, from: l.from, nodes })
      groups.set(key, g)
    })
  }

  // 特征:同名(去掉首尾空白)的几条并成一条
  const byName = new Map<string, FeatureEntry>()
  const byFid = new Map<string, FeatureEntry>()
  const entryNamed = (name: string): FeatureEntry => {
    let e = byName.get(name)
    if (!e) {
      e = { kind: 'feature', key: `feature:${name}`, text: name, fids: [], definition: null, places: [], box: 0, attr: 0,
            uses: new Map(), seq: 0 }
      byName.set(name, e)
    }
    return e
  }
  for (const f of state.features) {
    const name = trimName(f.name)
    if (!name) continue
    const e = entryNamed(name)
    e.fids.push(f.id)
    if (!e.definition && f.definition?.trim()) e.definition = f.definition
    byFid.set(f.id, e)
  }
  const usage = featureUsage(state)
  for (const [id, u] of usage) {
    const e = byFid.get(id)
    if (e) { e.box += u.box; e.attr += u.attr }
  }
  // 原话里用过的各处:和画线同一条认法(annotate/mentions.ts,带名字历史);主动引用里面套着的短名字、
  // 退出的那几处(行里的、note_exits 的)不记。还没有特征记录、下次保存会补建的主动引用当一条特征
  const pending = new Map<string, boolean>()
  const isPending = (w: string) => pending.get(w) ?? pending.set(w, wordIsNew(read, w)).get(w)!
  for (const r of recs) {
    for (const m of recordMentionLines(r)) {
      const nodes = m.line ? (m.line.nodes ?? []).map(b => b.node) : [...(r.nodes ?? [])]
      const hit = new Set<FeatureEntry>()
      for (const x of mentions(m.body, r.kind, state.features, { exits: m.exits, history })) {
        if (x.state === 'exited') continue
        const es = x.fids.length ? x.fids.map(id => byFid.get(id)).filter((e): e is FeatureEntry => !!e)
          : x.state === 'marked' && isPending(x.text) ? [entryNamed(x.text)] : []
        for (const e of es) hit.add(e)
      }
      for (const e of hit) { addPlace(e.places, placeOf(r, nodes)); addUse(e, r.pattern, r.source) }
    }
  }
  // 框:最近用过算进它的编号;用到它的 pattern = 收了这个框的样本的 pattern
  for (const c of state.charts) {
    const holders = new Map<string, Set<string | null>>()
    for (const s of c.samples) for (const b of s.members) {
      ;(holders.get(b) ?? holders.set(b, new Set()).get(b)!).add(s.pattern)
    }
    for (const b of c.boxes) {
      for (const id of new Set([b.feature, ...Object.keys(b.attrs ?? {})])) {
        const e = id ? byFid.get(id) : undefined
        if (!e) continue
        e.seq = Math.max(e.seq, idSeq(b.id))
        for (const p of holders.get(b.id) ?? []) addUse(e, p, 'box')
      }
    }
  }
  // pattern 定义:带引用的各行,没有就是纯文字
  for (const p of state.patterns) {
    if (!p.definition) continue
    const rec = p.definition_lines ? { lines: p.definition_lines } : { note: p.definition }
    for (const m of recordMentionLines(rec)) {
      for (const x of mentions(m.body, 'pattern_definition', state.features, { exits: m.exits, history }).filter(counted)) {
        for (const id of x.fids) { const e = byFid.get(id); if (e) addUse(e, p.name, 'pattern_definition') }
      }
    }
  }
  const features = [...byName.values()]
  for (const e of features) e.seq = Math.max(e.seq, ...e.places.map(p => p.seq))

  // 整行:一字不差的几条只留处数多的(一样多留最近用过的)
  const byBody = new Map<string, LineEntry>()
  for (const [key, g] of groups) {
    // 挑来的那一处:最早写下这一行的(没有 from 的里序号最小的;都有 from 时取序号最小的)
    const src = [...g.members].sort((a, b) => Number(!!a.from) - Number(!!b.from) || idSeq(a.rec.id) - idSeq(b.rec.id))[0]
    const e: LineEntry = {
      kind: 'line', key: `line:${key}`, text: lineText(g), places: g.places,
      line: { issue: g.issue, from: src.rec.id, line: src.line, share: g.members.some(m => m.rec.share),
              nodes: src.nodes, body: g.body },
    }
    const bk = bodyKey(g.body)
    const had = byBody.get(bk)
    if (!had || e.places.length > had.places.length
        || (e.places.length === had.places.length && latestSeq(e.places) > latestSeq(had.places))) byBody.set(bk, e)
  }
  return { features, lines: [...byBody.values()], featureList: state.features, history, reuse: reusedNames(read) }
}

const latestSeq = (places: readonly HintPlace[]): number => Math.max(0, ...places.map(p => p.seq))
/** 最近用过的那一处(序号最大;一样大按编号)。 */
function latestOf(places: readonly HintPlace[]): HintPlace | null {
  let best: HintPlace | null = null
  for (const p of places) if (!best || p.seq > best.seq || (p.seq === best.seq && p.id > best.id)) best = p
  return best
}

/** 整行的档:0 同 pattern 上在这一行挂的 node 下用过;1 同 pattern 上用过;2 其余。 */
function lineTier(e: LineEntry, ctx: HintCtx): 0 | 1 | 2 {
  const same = e.places.filter(p => p.pattern === ctx.pattern)
  if (same.some(p => p.nodes.some(n => ctx.nodes.includes(n)))) return 0
  return same.length ? 1 : 2
}

/** 一个特征在这个 pattern 里用在哪(模块说明「用到」;mapping 写了它记成 mapping)。 */
function usesIn(e: FeatureEntry, ctx: HintCtx): Set<UseSource | 'mapping'> {
  const out = new Set<UseSource | 'mapping'>(e.uses.get(ctx.pattern) ?? [])
  if (e.fids.some(id => ctx.mapped?.has(id))) out.add('mapping')
  return out
}

/** 写在哪一边(模块说明「写在哪一边」):反馈、样本。 */
export type HintSide = 'feedback' | 'sample'
/** 这份上下文写在哪一边:起名、加属性和样本原话是样本一边,反馈原话(kind 不给也是)是反馈一边,pattern 定义等为 null。 */
export function sideOf(ctx: HintCtx): HintSide | null {
  if (ctx.naming) return 'sample'
  const k = ctx.kind ?? 'feedback'
  return k === 'feedback' ? 'feedback' : k === 'sample' ? 'sample' : null
}
/** 各边的来源:反馈一边是反馈原话(用户写的、题带出的作答、盲看标记),样本一边是框与属性、样本原话 */
const SIDE_SOURCES: Record<HintSide, ReadonlySet<UseSource | 'mapping'>> = {
  feedback: new Set(['picked', 'asked', 'blind']),
  sample: new Set(['box', 'pos', 'neg']),
}
const OTHER: Record<HintSide, HintSide> = { feedback: 'sample', sample: 'feedback' }

/**
 * 特征的档(D4):这个 pattern 用到的在前。写在某一边时(sideOf)三档:0 用到、不只在另一边,1 只在另一边用到,
 * 2 没用到;两边都不是时(pattern 定义)两档:0 用到、1 没用到。
 */
export function featureTier(e: FeatureEntry, ctx: HintCtx): number {
  const u = usesIn(e, ctx)
  const side = sideOf(ctx)
  if (!u.size) return side ? 2 : 1
  return side && [...u].every(s => SIDE_SOURCES[OTHER[side]].has(s)) ? 1 : 0
}

/** 这一边的原话里用过的各处:反馈一边取反馈原话(用户写的、题带出的作答、盲看标记)的,样本一边取样本原话的;两边都不是时全部。 */
function sidePlaces(e: FeatureEntry, side: HintSide | null): HintPlace[] {
  return side ? e.places.filter(p => SIDE_SOURCES[side].has(p.source)) : e.places
}

/** 同一档里比的处数,也是列表上显示的数:这一边用过几处(反馈一边数反馈原话里的,样本一边数样本原话里的加框数、
 *  属性数);两边都不是时数全部原话里的。 */
function countOf(e: FeatureEntry, ctx: HintCtx): number {
  const side = sideOf(ctx)
  const here = sidePlaces(e, side).length
  return side === 'sample' ? here + e.box + e.attr : here
}

/** 正在打的那一段:从光标往回到最近的标点、空白、主动引用末尾或行首(D1 一带的默认,待验证)。 */
const BREAK = /[\s,.;:!?()[\]{}<>"'`~|/\\\-—…、，。；：？！（）【】「」『』《》〈〉“”‘’·]/

/**
 * 这一行里光标前正在打的那一段:start 是它的起点,q 是它的字(空串即光标前没有在打的字)。
 * @param text 这一行的字
 * @param atoms 这一行的主动引用区间
 * @param caret 光标
 */
export function hintQuery(text: string, atoms: readonly { s: number; e: number }[], caret: number): { start: number; q: string } {
  let start = 0
  for (const a of atoms) if (a.e <= caret && a.e > start) start = a.e
  for (let k = caret - 1; k >= start; k--) {
    if (BREAK.test(text[k])) { start = k + 1; break }
  }
  return { start, q: text.slice(start, caret) }
}

/** 触发字:打了它就列全部特征(半角 `[`、全角 `【`,中文输入法下也打得出)。 */
export const TRIGGERS = '[【'

/**
 * 光标前是不是「触发字 + 接着打的字」:是就返回触发字的位置 start(挑了从这里换到光标)和它后面的字 q(拿来筛,
 * 刚打完触发字时为空串);不是为 null。触发字后面打了标点、空白,或隔着主动引用,就不算了。
 * @param text 这一行的字
 * @param atoms 这一行的主动引用区间
 * @param caret 光标
 */
export function triggerQuery(text: string, atoms: readonly { s: number; e: number }[], caret: number): { start: number; q: string } | null {
  const { start, q } = hintQuery(text, atoms, caret)
  const at = start - 1
  if (at < 0 || !TRIGGERS.includes(text[at]) || atoms.some(a => a.s <= at && at < a.e)) return null
  return { start: at, q }
}

/** 候选的字里筛的字在哪(不分大小写);不含为 null。 */
function find(text: string, q: string): [number, number] | null {
  const at = text.toLowerCase().indexOf(q.toLowerCase())
  return at < 0 ? null : [at, at + q.length]
}

const cmpText = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

type Ranked<E> = { e: E; tier: number; n: number; match: [number, number] | null }
/** 同一组里的先后:按档、处数(多的在前)、最近用过、字。 */
function rank<E extends { text: string; places: readonly HintPlace[]; seq?: number }>(list: Ranked<E>[]): Ranked<E>[] {
  const recent = (e: E) => e.seq ?? latestSeq(e.places)
  return list.sort((a, b) => a.tier - b.tier || b.n - a.n || recent(b.e) - recent(a.e) || cmpText(a.e.text, b.e.text))
}

/** 特征按档、处数、最近、字排(match 是各条筛中的那一段)。 */
const rankFeatures = (es: readonly FeatureEntry[], ctx: HintCtx, matchOf: (e: FeatureEntry) => [number, number] | null) =>
  rank(es.map(e => ({ e, tier: featureTier(e, ctx), n: countOf(e, ctx), match: matchOf(e) })))

/** 列表里的一条特征:n 是排序用的这一边的处数(countOf),显示的就是它。 */
const featureItem = ({ e, n, match }: { e: FeatureEntry; n: number; match: [number, number] | null }, ctx: HintCtx,
                     seen?: HintItem['seen']): HintItem => {
  const side = sideOf(ctx)
  const it: HintItem = { kind: 'feature', key: e.key, text: e.text, places: e.places.length, count: n, side,
                         latest: latestOf(sidePlaces(e, side)), match, fids: e.fids, definition: e.definition, box: e.box,
                         attr: e.attr }
  if (seen) it.seen = seen
  return it
}

/** 列表里的一条整行;共享只在挑来的那一处和当前 pattern 相同、又不是只复制的地方时成立(别的 pattern 的只复制)。 */
const lineItem = (ctx: HintCtx) => ({ e, match }: { e: LineEntry; match: [number, number] | null }): HintItem => {
  const src = e.places.find(p => p.id === e.line.from)
  return { kind: 'line', key: e.key, text: e.text, places: e.places.length, count: e.places.length, latest: latestOf(e.places), match,
           line: { ...e.line, share: e.line.share && !ctx.copyOnly && src?.pattern === ctx.pattern } }
}

/**
 * 看得见已有的(D6):名字和 q(去掉首尾空白)一字不差的特征(same_name)、q 是它以前的名字的特征(former_name:没有特征
 * 现在叫 q,名字历史里 q 恰好指向它,同认引用的规则;规格 `.scratch/feature-unification/spec.md` 第 6 节「用户此刻亲手标
 * 一个旧名时」)、名字被 q 一字不差地包含的特征(contained);和认引用、起名时「同名就是同一个特征」用同一种比法(英文分
 * 大小写)。同名的、旧名的在前,其余按档、处数、最近、字排;最多 SEEN_MAX 条。q 只有空白时为空。
 * @param withSame 同名的列不列(触发字后面接着打的字同名时,那一条就是要挑的,不另列)
 */
export function seenOf(pool: HintPool, ctx: HintCtx, q: string, withSame = true): HintItem[] {
  const qt = trimName(q)
  if (!qt) return []
  const same = pool.features.filter(e => withSame && e.text === qt)
  const formerOf = formerFeature(pool, qt)
  const former = formerOf ? [formerOf] : []
  const inside = pool.features.filter(e => e.text !== qt && e !== formerOf && qt.includes(e.text))
  return [...rankFeatures(same, ctx, () => null).map(x => featureItem(x, ctx, 'same_name')),
          ...rankFeatures(former, ctx, () => null).map(x => featureItem(x, ctx, 'former_name')),
          ...rankFeatures(inside, ctx, () => null).map(x => featureItem(x, ctx, 'contained'))].slice(0, SEEN_MAX)
}

/**
 * q(去掉首尾空白)是哪个特征以前的名字:没有特征现在叫 q、名字历史里 q 恰好指向一个还在的特征时是它那一条候选(同认引用
 * 的规则),否则为 null。原话编辑器亲手标字时的二选一、起名时看得见已有的都照它。
 */
export function formerFeature(pool: HintPool, q: string): FeatureEntry | null {
  const qt = trimName(q)
  if (!qt || pool.features.some(e => e.text === qt && e.fids.length)) return null
  const ids = [...new Set(pool.history?.[qt] ?? [])].filter(id => pool.featureList.some(f => f.id === id))
  if (ids.length !== 1) return null
  return pool.features.find(e => e.fids.includes(ids[0])) ?? null
}

/** 名字被再用:q(去掉首尾空白)是别的特征以前叫过、眼下没人叫的名字,而且还有主动引用写着它时,给出名字与处数;否则为
 *  null(HintPool.reuse)。新建、改名成它之前先告知这几处会算到它上面。 */
export function reuseOf(pool: HintPool, q: string): { name: string; places: number } | null {
  const qt = trimName(q)
  const n = pool.reuse?.get(qt) ?? 0
  return qt && n > 0 ? { name: qt, places: n } : null
}

/**
 * 一行挂着 node、话还空着时列的:这些 node 下用过的特征(同 pattern 的在前,再是别的 pattern 上同名 node 的),
 * 同档这一边的处数(countOf)多的在前、一样多时最近用过的在前;最多 HINT_MAX 条。没有挂 node 时为空。
 */
export function nodeHints(pool: HintPool, ctx: HintCtx): HintItem[] {
  if (!ctx.nodes.length) return []
  const on = (p: HintPlace) => p.nodes.some(n => ctx.nodes.includes(n))
  const list = pool.features.filter(e => e.places.some(on))
    .map(e => ({ e, tier: e.places.some(p => on(p) && p.pattern === ctx.pattern) ? 0 : 1, n: countOf(e, ctx), match: null }))
  return rank(list).slice(0, HINT_MAX).map(x => featureItem(x, ctx))
}

/**
 * 在一行里敲字时列的(规则见模块说明):先是看得见已有的(拿 q 比),再是整行和特征;整行拿这一行的全部字 whole 去筛
 * (为 null 时不列整行),特征拿 q 去筛。都没有为空。
 * @param whole 这一行的全部字(装编辑器的一方不接整行时给 null)
 * @param q 正在打的那一段(hintQuery)
 */
export function typedHints(pool: HintPool, ctx: HintCtx, whole: string | null, q: string): HintItem[] {
  const all = whole?.trim() ?? ''
  const lines = all
    ? rank(pool.lines.filter(e => !e.places.every(p => p.id === ctx.selfId))
      .map(e => ({ e, tier: lineTier(e, ctx), n: e.places.length, match: find(e.text, all) })).filter(x => x.match))
      .slice(0, LINE_MAX).map(lineItem(ctx))
    : []
  const seen = seenOf(pool, ctx, q)
  const shown = new Set(seen.map(s => s.key))
  const rest = q
    ? rankFeatures(pool.features.filter(e => !shown.has(e.key)), ctx, e => find(e.text, q)).filter(x => x.match)
      .map(x => featureItem(x, ctx))
    : []
  return [...seen, ...[...lines, ...rest].slice(0, HINT_MAX)]
}

/**
 * 打了触发字时列的:一列全部特征,q 不空时只留名字里含着 q 的(筛中的那一段加粗),按档、处数、最近用过、字排,
 * 不限条数(列表自己滚动);名字被 q 包含的另列在前头(看得见已有的,不含同名的)。
 * @param q 触发字后面接着打的字(triggerQuery;空串即全列)
 */
export function triggerHints(pool: HintPool, ctx: HintCtx, q: string): HintItem[] {
  const seen = q ? seenOf(pool, ctx, q, false) : []
  const shown = new Set(seen.map(s => s.key))
  const list = rankFeatures(pool.features.filter(e => !shown.has(e.key)), ctx, e => (q ? find(e.text, q) : null))
    .filter(x => !q || x.match).map(x => featureItem(x, ctx))
  return [...seen, ...list]
}

/**
 * 给框起名、加属性时列的(ctx.naming 为真):seen 是看得见已有的(拿敲的字比);list 是全部特征,敲了字时和它有共同字
 * (名字或定义里)的排最前(near,共同字多的在前),其余照档、处数、最近用过、字排(D4、D32)。
 * @param query 敲的字(空串即全按档排)
 */
export function namingHints(pool: HintPool, ctx: HintCtx, query: string): { seen: HintItem[]; list: HintItem[] } {
  const chars = [...new Set([...query.trim()].filter(c => c.trim() !== ''))]
  const score = (e: FeatureEntry) => chars.filter(c => (e.text + (e.definition ?? '')).includes(c)).length
  const ranked = rankFeatures(pool.features, ctx, () => null).map(x => ({ x, s: score(x.e) }))
  const list = ranked.sort((a, b) => b.s - a.s).map(({ x, s }) => ({ ...featureItem(x, ctx), near: s > 0 }))
  return { seen: seenOf(pool, ctx, query), list }
}

/** 原话里的一处特征名:[s, e) 是它在这一行里的位置,name 是那个特征现在的名字,definition 是那个特征的定义(没写为 null),
 *  state 是主动引用(marked)还是自动匹配(auto_matched),former 是写着旧名(照名字历史认到它的主动引用;字见 text)。 */
export interface FeatureMark {
  s: number; e: number; name: string; definition: string | null; state: 'marked' | 'auto_matched'; former: boolean; text: string
}

/**
 * 一行原话里引用了特征的各处(规则见模块说明「原话里的特征名」;认法是 annotate/mentions.ts 的 mentions,这里只把
 * 算数的那几处——主动引用接上了特征的、自动匹配上的——换成画线要的样子)。[s, e) 换成这一行的字(JS 字串)里的位置;
 * name 是那个特征现在的名字,几个特征同名时取有定义的那个的定义。
 * @param body 这一行原话(字串、原子与退出交替;编辑时由 annotate/atomText.ts 的 bodyOf 从字与原子、退出区间拼出),
 *   行里的退出不算、也是边界
 * @param features 认引用用的特征清单(HintPool.featureList)
 * @param kind 这一行写在哪种记录里(不给为 feedback)
 * @param history 名字历史(HintPool.history);不给时写着旧名的主动引用认不出、不画线
 */
export function featureMarks(body: readonly AnnBodyPart[], features: readonly AnnFeature[],
                             kind: MentionKind = 'feedback',
                             history?: Readonly<Record<string, readonly string[]>>): FeatureMark[] {
  const flat = bodyMarks(body)
  const at = utf16Offsets(flat.text)
  const byId = new Map(features.map(f => [f.id, f]))
  return mentions(flat.body, kind, features, { exits: flat.exits, history }).filter(counted).map((m) => {
    const fs = m.fids.map(id => byId.get(id)!)
    const f = fs.find(x => x.definition?.trim()) ?? fs[0]
    return { s: at[m.s], e: at[m.e], name: trimName(f.name), definition: f.definition?.trim() ? f.definition! : null,
             state: m.state === 'marked' ? 'marked' : 'auto_matched', former: m.link === 'former', text: m.text }
  })
}

/** 一条候选的字按筛中的那一段切开(加粗那一段)。 */
export function matchParts(it: Pick<HintItem, 'text' | 'match'>): { text: string; bold: boolean }[] {
  if (!it.match) return [{ text: it.text, bold: false }]
  const [s, e] = it.match
  return [{ text: it.text.slice(0, s), bold: false }, { text: it.text.slice(s, e), bold: true },
          { text: it.text.slice(e), bold: false }].filter(p => p.text)
}

/** 特征的释义:定义的头一句(第一行);没有定义为 null。 */
export function glossOf(definition: string | null | undefined): string | null {
  const first = (definition ?? '').split('\n').map(s => s.trim()).find(s => s)
  return first ?? null
}

// ── 原话里的日期 ──

/** 认作日期的写法:2024-07-25、07-25、7/25、7月25日(待验证)。前后不能紧挨着数字。 */
const DATE_RE = /(?<![\d])(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}\/\d{1,2}|\d{1,2}月\d{1,2}日?)(?![\d])/g

/** 一段字里的日期:各自的 [起, 止) 与字。 */
export function datesIn(text: string): { s: number; e: number; text: string }[] {
  return [...text.matchAll(DATE_RE)].map(m => ({ s: m.index!, e: m.index! + m[0].length, text: m[0] }))
}

/**
 * 挑来的一行里还带着的别的股票的日期:text 里和挑来那一处原话 source 里写法一样的日期(用户改过的就不再算)。
 */
export function foreignDates(text: string, source: string): { s: number; e: number; text: string }[] {
  const theirs = new Set(datesIn(source).map(d => d.text))
  return datesIn(text).filter(d => theirs.has(d.text))
}
