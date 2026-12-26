/**
 * 标注的数据形状与纯函数:读结果的类型、把一批操作套到状态上、属性三态、词表用量、起名候选、
 * 特征轨的排法、合并的波及面。不碰网络和界面,stores/annotation.ts 和侧栏、图都用它。
 *
 * 形状与后端 path2_web/annotation/store.py 的读结果一致(GET /annotations):
 *   {state: {machine, data_fingerprint, features, patterns, charts}, conflicts, unsynced, violations,
 *    fingerprint, merges, name_history, revs, next_seq, ignored_files, membership}
 * membership 是成员框推断的默认值 {gap, near},和会话用的参照实现读同一处设定。
 * 一条操作把一个对象改成新值 {kind, id, base, value};value 为 null 表示删除;框、样本、反馈、切法记录的 value
 * 带 symbol。读结果的 machines 是 {机器名: {through: n}}(这台机器从 1 起连续到齐的批次序号,会话定格用,界面不读)。
 *
 * 反馈(feedback,spec 6.13):用户在 compare 里对 app 已经买了的地方挑刺,一条落成一段日期 [start, end],
 * 挂在各自股票下(charts[i].feedback),与 boxes、samples 并列;这只股票没有反馈时不出 feedback 键。
 * 字段与校验见后端 path2_web/annotation/store.py 模块说明「反馈」;界面侧的取法与保存条件在 annotate/feedback.ts。
 *
 * 新写法(后端模块说明「一行一行的原话」「切法记录」):反馈、正样本、盲看标记可以带 lines(一行一行的原话,
 * note、nodes 由它派生,见 linesNote、linesNodes,和后端同一规则);切法记录(annotated_cut,编号字母 c)挂在
 * charts[i].annotated_cuts,这只股票没有时不出这个键;同一只股票、同一个 app、同一个 node 上用户那段相交的只存一份
 * (按 cutSpan 比)。xxxValue 写出的值键序同后端重放出来的,存回的格式往返一致。
 *
 * 属性三态:attrs 是特征编号 → true / false,键不在就是 null(没看过)。null 不算「没有」:
 * 后加的属性在旧框上是没看过,不能被当成 false 算进「没有」里。
 */
import { canAttach, chartParents as scopedParents, chartScope, encloses, rankOf, type NestBox } from './membership'
import type { Bi } from '../i18n/tipText'

export type AnnKind = 'feature' | 'pattern' | 'box' | 'sample' | 'feedback' | 'annotated_cut' | 'reply'

/**
 * 一行一行的原话(lines;反馈、正样本、盲看标记都可以带,字段与校验见后端 store.py 模块说明「一行一行的原话」)。
 * 原话是字串、原子与退出交替的数组:字串非空、不含换行,原子 {atom} 只带原子的字,退出 {exit} 只带退出的字(原来是
 * 原子的另带 prior: 'atom',恢复时变回原子;不带的原来是自动匹配,恢复时照认),相邻两个字串并成一个;不存字符偏移。
 * 盲看标记的行里没有退出(它的退出存在记录上的 note_exits,见 NoteExit)。退出的规矩见后端 store.py 模块说明
 * 「退出、自动匹配开关、pattern 定义里的引用」。
 */
export type AnnAtomPart = { atom: string }
export type AnnExitPart = { exit: string; prior?: 'atom' }
export type AnnBodyPart = string | AnnAtomPart | AnnExitPart
/** 原话的一个元素是不是原子。 */
export const isAtomPart = (e: AnnBodyPart): e is AnnAtomPart => typeof e !== 'string' && 'atom' in e
/** 原话的一个元素是不是退出。 */
export const isExitPart = (e: AnnBodyPart): e is AnnExitPart => typeof e !== 'string' && 'exit' in e
/** 一个退出元素:字为 t,prior 有才带(原来是原子的是 'atom')。 */
export const exitPart = (t: string, prior?: 'atom'): AnnExitPart => (prior ? { exit: t, prior } : { exit: t })
/** 原话的一个元素的字(字串照抄,原子、退出取它们的字)。 */
export const partText = (e: AnnBodyPart): string => (typeof e === 'string' ? e : 'atom' in e ? e.atom : e.exit)
/**
 * 文字之外的一处退出(反馈、样本上的 note_exits:盲看标记、不带 lines 的旧写法 note 用;后端 store.py 同名一节):
 * line 是那一行的全部字,line_nth 是它在一字不差的那几行里排第几(从 0 起),text 是退出的字,nth 是 text 在这一行里
 * 第几次出现(从 0 起,重叠的也数)。按行认、不存字符偏移;对不上的读时跳过。
 */
export interface NoteExit { line: string; line_nth: number; text: string; nth: number }
/** 见到的段从哪来:当前版的 hit、没成买点的候选、写反馈那一版存下的段;空白、自己设日期时不带。 */
export type SeenFrom = 'hit' | 'candidate' | 'old'
/**
 * 行首挂的一个 node:node 名;seen 是这个 node 在这一处的事件组各段起止(没有事件时为空,也是它绑哪一组的
 * 身份);ver 是取 seen 时的 app 版本;ref 是这一组属于这一处存下的哪一段基准 event 起止;show 只存 false(收起日期);
 * seen_from 见 SeenFrom。拨过、认可过的头不存在这里,存进切法记录。
 */
export interface AnnLineNode {
  node: string
  seen: [string, string][]
  ver: string
  ref?: [string, string]
  show?: false
  seen_from?: SeenFrom
}
/** 现象时段:{start, end},或 {start, to_day: true}(终点到当天)。正样本的行不带。 */
export type AnnStretch = { start: string; end: string } | { start: string; to_day: true }
/** 一行:原话 body,行首挂的 node(可以不带)、现象时段、共享标识 issue(只有 picked 的反馈)、挑来的那一处 from。 */
export interface AnnLine {
  body: AnnBodyPart[]
  nodes?: AnnLineNode[]
  stretch?: AnnStretch
  issue?: string
  from?: string
}

/**
 * 切法记录(annotated_cut,字段与校验见后端 store.py 模块说明「切法记录」):用户对一个 node 在一次形状上的切法。
 * seen 是见到的段(同行首挂的 node 的 seen);start、end 是动过的那一头(认可的那一头也存在这里);deny 否认(不带起止);
 * add 补认(seen 为空,起止都带或都不带);ref 这次形状的基准 event 起止;note 一句话。状态里不带 symbol。
 */
export interface AnnCut {
  id: string
  pattern: string
  app_id: string
  app_ver: string
  node: string
  seen: [string, string][]
  start?: string
  end?: string
  deny?: true
  add?: true
  ref?: [string, string]
  note?: string
  /** 补认记下的样本日(说它的那个正样本的样本日;只跟 add 一起出现) */
  sample_date?: string
}

/**
 * 一个特征(词):编号、名字、定义(没写不带)。auto_match 只存 false(这个特征的自动匹配关着,规格
 * `.scratch/feature-unification/spec.md` 第 4 节 `all to text`),开着就不带;definition_exits 是定义里逐处退出的字
 * (存在定义的字之外,见 NoteExit;只跟 definition 一起出现)。
 */
export interface AnnFeature { id: string; name: string; definition?: string; auto_match?: false; definition_exits?: NoteExit[] }
export interface AnnBox {
  id: string
  feature: string | null
  start: string
  end: string
  attrs?: Record<string, boolean>
  note?: string
  detach?: true
  attach?: string
}
export interface AnnSample {
  id: string
  date: string
  pattern: string | null
  judgment: 'pos' | 'neg'
  members: string[]
  members_edited?: boolean
  /** 带 lines 时由它派生(linesNote) */
  note?: string
  /** 一行一行的原话;正样本的行不挂现象时段、不带 issue */
  lines?: AnnLine[]
  /** 文字之外的退出(只给不带 lines 的旧写法 note;带 lines 的退出存在行里) */
  note_exits?: NoteExit[]
}
/** pattern:名字、定义的纯文字、flags;definition_lines 是带引用的定义(各行 {body},连起来等于 definition;一处原子、
 *  退出都没有时不带;读写见 patternLines、withDefinitionLines、patternValue)。 */
export interface AnnPattern {
  name: string
  definition?: string
  flags?: { feature: string; mapping_row: number }[]
  definition_lines?: { body: AnnBodyPart[] }[]
}
/** 反馈落成的那段日期从哪来:point 一个买点日、family 一族 hit、range 拖出来的一段。 */
export type FeedbackTarget = 'point' | 'family' | 'range'
/** picked 是用户自己挑的;asked 是题带出的作答(他在答题那一块答「是 / 不是」,后端 store.py「题带出的作答」);
 *  其余是盲看标记的来源(和反馈共用这个 kind,创建后不可改)。 */
export type FeedbackSource = 'picked' | 'asked' | 'random' | 'added' | 'removed' | 'tuned_added' | 'tuned_removed'
/** 带答案的记录里答案的取值:盲看标记三选一(pos / neg / off_pattern);用户自己挑的反馈只有旧记录才带(neg / off_pattern);
 *  题带出的作答恒带(pos 是 / neg 不是)。 */
export type FeedbackAnswer = 'neg' | 'off_pattern' | 'pos'
/**
 * 一条反馈(状态里的,不带 symbol;存进文件时带上,见 feedbackValue)。
 * pattern 是标注里的 pattern 名,app_id 是 app 模块名,app_ver 是记录时 app 的版本指纹(只记出处);
 * family_start 只在 target 为 family 时有(这一族 hit 的起点日期);
 * reference 三种 target 都有:写这条反馈时当天、这段日期或这一族在买的各 hit 的基准 event 起止(node 是 mapping
 * 声明的基准 node),新建的必带,之后改 note、nodes、issue 原样带着、不按当前版 app 重算,拖边改起止时按当前版
 * 重取;以前存下的可能没有;
 * note 是用户写的理由;nodes 是点出的 node(node_id),意思是「问题落在这一块上」,可以一个都不点;
 * issue 把共享同一份内容(note、nodes)的几处连起来:内容仍写在每一处上,带同一个 issue 值的各处内容相同
 * (后端保存时校验);不带的自成一个只有一处的 issue。只有用户写的反馈(picked、asked,不是盲看标记)能带。
 *
 * 用户自己挑的反馈(picked)有两种形状,靠有没有 answer 键分:
 * - 新形状(界面写出的每一条):没有 answer、没有 dag,note 必有;
 * - 旧形状(以前存下的):带 answer(neg / off_pattern),可能带 dag(只存 true)、可能没写 note。照样读、照样
 *   显示 note 与 nodes(answer 与 dag 界面上不显示),经面板保存后改写成新形状。
 * 题带出的作答(asked)与盲看标记(source 不是 picked、asked)恒带 answer。
 */
/** 反馈存下的基准 event 起止:node 是基准 node,spans 是 [start, end] 日期对(去重、按起止排序,不合并)。 */
export interface FeedbackReference { node: string; spans: [string, string][] }
/** 基准 event 起止的一份拷贝(存进记录时用,不和草稿、状态共用数组)。 */
export function copyReference(r: FeedbackReference): FeedbackReference {
  return { node: r.node, spans: r.spans.map(([a, b]) => [a, b]) }
}
export interface AnnFeedback {
  id: string
  pattern: string
  app_id: string
  app_ver: string
  start: string
  end: string
  target: FeedbackTarget
  source: FeedbackSource
  /** 盲看标记、题带出的作答恒有;用户自己挑的只有旧形状的记录才有 */
  answer?: FeedbackAnswer
  note?: string
  nodes?: string[]
  /** 只在读旧形状的记录时会遇到;界面不显示、不再写出 */
  dag?: true
  issue?: string
  family_start?: string
  reference?: FeedbackReference
  /** 一行一行的原话(新写法):带它时 note、nodes 由它派生(linesNote、linesNodes),不带顶层 issue(共享标识挂在行上) */
  lines?: AnnLine[]
  /** 文字之外的退出(盲看标记,创建后只有它能增删;不带 lines 的旧写法 note);带 lines 的 picked、asked 反馈的退出存在行里 */
  note_exits?: NoteExit[]
  /** 题号:只有题带出的作答(source = asked)带 */
  question?: string
  /** 「不是这个毛病、是别的毛病」:只有答「不是」的作答可带,只存 true */
  other?: true
}
/**
 * 回答记录(kind reply,后端 store.py「回答记录」):题的「不问了 / 先放着」、选择题点了一个选项、起草题点了「好 / 不好」,
 * 不挂在哪张图上,在状态顶层 replies(一条都没有时不出这个键)。value:drop / later / choice / approve / reject;
 * option 只跟 choice,是点的那个选项的键(题里第 1、2、3 个选项为 a、b、c);note 是他附的一句(可选)。
 * 贴在页面上的说明上点的「不对」也是回答记录:value wrong,question 是那条说明的编号(x-…,annotate/remarks.ts),
 * 不是哪道题的作答。
 * 他对某一天说的「还算 / 不算」也是回答记录:value upheld / cleared,另带 feedback(反馈编号)与 date(那一天);
 * 答逐天题的 question 是那道题的题号,在反馈面板上把 skill 判的那天改判的 question 为 null(不是哪道题的作答)。
 * 同一条反馈的同一天只留一条(后端 store.py「回答记录」末段)。
 */
export type ReplyValue = 'drop' | 'later' | 'choice' | 'approve' | 'reject' | 'wrong' | 'upheld' | 'cleared'
/** 选择题的选项键(同后端 store.OPTION_KEYS)。 */
export const OPTION_KEYS = ['a', 'b', 'c'] as const
export type OptionKey = typeof OPTION_KEYS[number]
export interface AnnReply {
  id: string; pattern: string; question: string | null; value: ReplyValue; note?: string; option?: OptionKey
  feedback?: string; date?: string
}
/** 他对某一天说的还算 / 不算(回答记录的这两个取值)。 */
export const DAY_REPLIES = ['upheld', 'cleared'] as const
export type DayReply = typeof DAY_REPLIES[number]
export const isDayReply = (r: Pick<AnnReply, 'value'>): r is AnnReply & { value: DayReply } =>
  (DAY_REPLIES as readonly string[]).includes(r.value)

/** 用户的反馈(侧栏列它、图上画它、面板能改):他自己挑的(picked),和题带出的作答里答「不是」的(asked、neg)。
 *  同后端 store.own_feedback。注释里「用户的反馈」指它;「用户写的反馈」指不是盲看标记的(picked 与全部 asked)。 */
export function isOwnFeedback(f: Pick<AnnFeedback, 'source' | 'answer'>): boolean {
  return f.source === 'picked' || (f.source === 'asked' && f.answer === 'neg')
}
/** 盲看标记:来源不是 picked、asked 的反馈这种记录(创建后不可改)。同后端 store.blind_mark。 */
export function isBlindMark(f: Pick<AnnFeedback, 'source'>): boolean {
  return f.source !== 'picked' && f.source !== 'asked'
}
/** 一张图:这只股票没有反馈时不出 feedback 键,没有切法记录时不出 annotated_cuts 键(同后端)。 */
export interface AnnChart {
  symbol: string
  boxes: AnnBox[]
  samples: AnnSample[]
  feedback?: AnnFeedback[]
  annotated_cuts?: AnnCut[]
}
export interface AnnState {
  machine: string
  data_fingerprint: string | null
  features: AnnFeature[]
  patterns: AnnPattern[]
  charts: AnnChart[]
  /** 回答记录,按(pattern、题号、编号)排;一条都没有时不出这个键(同后端) */
  replies?: AnnReply[]
  /** 会话代写的批次(后端 store.py「会话代写的批次」),按重放先后;没有就不出这个键。这里只用到哪道起草题(标记出现之前
   *  认出的为 null)写了哪个对象 */
  drafted?: { question: string | null; kind: 'pattern' | 'feature'; id: string }[]
}
export interface AnnEdit { ref: string; machine: string; ts: string }
export interface AnnConflict { kind: AnnKind; id: string; base: string | null; later: AnnEdit; earlier: AnnEdit | null }
export interface AnnFingerprint {
  local: string | null
  local_error: string | null
  /** local_error 的悬停说明两版(后端 _bi 字段);算不出指纹时才有 */
  local_error_bi?: Bi | null
  recorded: { fingerprint: string | null; batches: number }[]
  consistent: boolean
}
/** 成员框推断的默认值:gap(前后两段空几根以内算连着)、near(画了没收的范围)。 */
/** match 的容差:正样本、负样本的买点离样本日几根以内算 matched(spec 第 10 节「match 容差」)。 */
/** compare 对照容差(后端 path2_web/annotation/match.py 唯一设定):pos / neg 是 match 的买点离样本日根数,sub 是子框对子段的终点根数。 */
export interface MatchTolerance { pos: number; neg: number; sub: number }
export interface MembershipDefaults { gap: number; near: number }
export interface AnnRead {
  state: AnnState
  conflicts: AnnConflict[]
  unsynced: { kind: AnnKind; id: string; base: string; ref: string }[]
  violations: { code: string; message: string }[]
  fingerprint: AnnFingerprint
  merges: AnnMerge[]
  /** 名字历史(后端 store.py「改名、合并与名字历史」);类型上可缺,手拼的读结果不用带 */
  name_history?: NameHistory
  /** 后端每种 kind 都给一个桶;类型上可缺(读的人一律按「没有就是没改过」处理,见 baseOf) */
  revs: Partial<Record<AnnKind, Record<string, string>>>
  next_seq: number
  ignored_files: string[]
  membership: MembershipDefaults
  /** match 的容差(根数):后端 path2_web/annotation/match.py 唯一设定,判 match 时读它(annotate/compareRead.ts) */
  match: MatchTolerance
  /** 每台机器从 1 起连续到齐的批次序号(会话定格用;界面不读) */
  machines?: Record<string, { through: number }>
  /** 被会话代写过的定义每一行是谁写的(后端 path2_web/annotation/authorship.py,读结果另带的;没有就不出这个键):
   *  pattern 按名字、特征按编号,和现在的定义逐行对齐;null 是他写的 */
  drafted_lines?: { pattern: Record<string, LineAuthor[]>; feature: Record<string, LineAuthor[]> }
}
/** 定义的一行是谁写的:null 是他写的;{question} 是会话照他的原话起草、他在答题那一块点了 approve 的那道起草题
 *  (标记出现之前认出的旧批次题号为 null)。 */
export type LineAuthor = { question: string | null } | null
export interface AnnOp { kind: AnnKind; id: string; base: string | null; value: any }
/** 存进文件的框:状态里的框再带上它所在的股票。 */
export type StoredBox = AnnBox & { symbol: string }
/** 存进文件的反馈:状态里的反馈再带上它所在的股票。 */
export type StoredFeedback = AnnFeedback & { symbol: string }
/** 存进文件的切法记录:状态里的再带上它所在的股票。 */
export type StoredCut = AnnCut & { symbol: string }
/** 合并那一批里原话改了的一条记录(改前改后的值;kind 定 before、after 是哪种记录)。 */
export type AnnMergeText =
  | { kind: 'feedback'; id: string; before: AnnFeedback; after: AnnFeedback }
  | { kind: 'sample'; id: string; before: AnnSample; after: AnnSample }
  | { kind: 'pattern'; id: string; before: AnnPattern; after: AnnPattern }
/** 读结果里一条还能拆回的合并:被删的词(删之前的值)、并进的词、那些框在合并那一批改前改后的值,以及同一批里原话
 *  换掉被并名字的反馈、样本、pattern 改前改后的值(没有就不带;后端 store.py「改名、合并与名字历史」)。 */
export interface AnnMerge {
  ref: string
  machine: string
  ts: string
  feature: AnnFeature
  into: string
  boxes: { id: string; before: StoredBox; after: StoredBox }[]
  texts?: AnnMergeText[]
}

/**
 * 名字历史,只从批次里读出来(后端 store.py「改名、合并与名字历史」)。
 * features:改过名或已删的特征,former_names 是以前叫过的名字(还在的不含现名,已删的是全部);survivor 是被并掉的
 * 特征最后留下的那个(连并几次跟到底;认不出去向的不带)。by_name:{旧名: [特征编号…]},收还在的特征改名前的名字,
 * 已删的特征叫过的名字不进。
 */
export interface NameHistory {
  features: { id: string; former_names: string[]; deleted?: true; survivor?: string }[]
  by_name: Record<string, string[]>
}

/** 编号末尾的序号(`f-<机器名>-<n>` 的 n);认不出为 0。没有时间戳可用时,「最近」按它比。 */
export function idSeq(id: string): number {
  const m = /-(\d+)$/.exec(id)
  return m ? Number(m[1]) : 0
}

/** 带机器名的新编号:词 w、框 b、样本 s、反馈 f、切法记录 c、回答记录 r。 */
export function newId(letter: 'w' | 'b' | 's' | 'f' | 'c' | 'r', machine: string, seq: number): string {
  return `${letter}-${machine}-${seq}`
}

// ── 一行一行的原话与切法记录 ──────────────────────────────────────────

/** 一行原话去掉标记后的字:字串照抄,原子、退出取它们的字,依次连起来。 */
export function lineText(line: Pick<AnnLine, 'body'>): string {
  return line.body.map(partText).join('')
}

/** 由 lines 派生的 note:各行原话依次连起来,行与行之间一个换行;不 trim。同后端 store.lines_note(对不上整批拒收)。 */
export function linesNote(lines: readonly AnnLine[]): string {
  return lines.map(lineText).join('\n')
}

/** 由 lines 派生的反馈 nodes(只供显示):各行行首挂的 node 名,按第一次出现的先后去重。同后端 store.lines_nodes。 */
export function linesNodes(lines: readonly AnnLine[]): string[] {
  const out: string[] = []
  for (const line of lines) for (const b of line.nodes ?? []) if (!out.includes(b.node)) out.push(b.node)
  return out
}

const copyPairs = (ps: readonly (readonly [string, string])[]): [string, string][] => ps.map(([a, b]) => [a, b])

/** 一行原话的一份拷贝(原子、退出另起对象,不和草稿、状态共用;退出的 prior 有才带)。 */
export const copyBody = (body: readonly AnnBodyPart[]): AnnBodyPart[] =>
  body.map(e => (typeof e === 'string' ? e : isAtomPart(e) ? { atom: e.atom } : exitPart(e.exit, e.prior)))

/** 一张文字之外的退出清单的拷贝。 */
export const copyNoteExits = (xs: readonly NoteExit[]): NoteExit[] =>
  xs.map(x => ({ line: x.line, line_nth: x.line_nth, text: x.text, nth: x.nth }))

/**
 * 一行的一份拷贝(存进记录时用,不和草稿、状态共用数组);键序同后端(body、nodes、stretch、issue、from)。
 * 空的 nodes、空的 issue / from 不写(后端要求不挂 node 就不带 nodes 键)。
 */
export function copyAnnLine(line: AnnLine): AnnLine {
  const out: AnnLine = { body: copyBody(line.body) }
  if (line.nodes?.length) {
    out.nodes = line.nodes.map((b) => {
      const nb: AnnLineNode = { node: b.node, seen: copyPairs(b.seen), ver: b.ver }
      if (b.ref) nb.ref = [b.ref[0], b.ref[1]]
      if (b.show === false) nb.show = false
      if (b.seen_from) nb.seen_from = b.seen_from
      return nb
    })
  }
  if (line.stretch) out.stretch = 'to_day' in line.stretch ? { start: line.stretch.start, to_day: true }
    : { start: line.stretch.start, end: line.stretch.end }
  if (line.issue) out.issue = line.issue
  if (line.from) out.from = line.from
  return out
}

/**
 * 一份切法记录里「用户那段」[start, end](身份与排序都按它;同后端 store.cut_span):
 * 否认取见到的段的外包络;补认带日期就是它的起止,不带为 null(不和谁相交);其余动过的那一头取用户的,
 * 没动的那一头取见到的段外包络的那一头。
 */
export function cutSpan(c: Pick<AnnCut, 'seen' | 'start' | 'end' | 'deny' | 'add'>): [string, string] | null {
  const hull: [string, string] | null = c.seen.length
    ? [c.seen.reduce((m, s) => (s[0] < m ? s[0] : m), c.seen[0][0]), c.seen.reduce((m, s) => (s[1] > m ? s[1] : m), c.seen[0][1])]
    : null
  if (c.deny) return hull
  if (c.add) return c.start !== undefined && c.end !== undefined ? [c.start, c.end] : null
  if (!hull) return null
  return [c.start ?? hull[0], c.end ?? hull[1]]
}


/** 写操作时的 base:这个对象的最后一次修改(含已删的);新建为 null。 */
export function baseOf(r: AnnRead, kind: AnnKind, id: string): string | null {
  return r.revs[kind]?.[id] ?? null
}

/** 框存进操作的值:带 symbol;空的 attrs、note 不写,detach 只写 true,attach 只写编号。 */
export function boxValue(symbol: string, b: AnnBox): Record<string, unknown> {
  const v: Record<string, unknown> = { id: b.id, symbol, feature: b.feature, start: b.start, end: b.end }
  if (b.attrs && Object.keys(b.attrs).length) v.attrs = { ...b.attrs }
  if (b.note) v.note = b.note
  if (b.detach) v.detach = true
  else if (b.attach) v.attach = b.attach
  return v
}

/** 样本存进操作的值:带 symbol;members_edited 只写 true,空的 note 不写;lines、note_exits 有才写(拷一份;空清单不写)。
 *  键序同后端。 */
export function sampleValue(symbol: string, smp: AnnSample): Record<string, unknown> {
  const v: Record<string, unknown> = {
    id: smp.id, symbol, date: smp.date, pattern: smp.pattern, judgment: smp.judgment, members: [...smp.members],
  }
  if (smp.members_edited) v.members_edited = true
  if (smp.note) v.note = smp.note
  if (smp.lines) v.lines = smp.lines.map(copyAnnLine)
  if (smp.note_exits?.length) v.note_exits = copyNoteExits(smp.note_exits)
  return v
}

/** 一条 note 可以不写的记录(样本)要存的 note:新写法给 lines(note 由它派生),旧写法给一段 note(连同它上面的退出
 *  note_exits,有才给);都不给 = 不带 note。 */
export interface NoteContent { lines?: AnnLine[]; note?: string; note_exits?: NoteExit[] }

/**
 * 样本换上要存的 note,其余键不变:content.lines 给了是新写法,note 由它派生(linesNote;派生出空串时不带 note,
 * 同后端「正样本 note 可以为空串即不带」);没给是旧写法的一段 note(去首尾空白后为空就不带),连同 content 给的
 * note_exits(只跟旧写法的 note 一起带);都不给 = 不带 note。原来的 note_exits 一律换成 content 的。
 */
export function withSampleNote(smp: AnnSample, content: NoteContent): AnnSample {
  const next: AnnSample = { ...smp }
  delete next.note
  delete next.lines
  delete next.note_exits
  if (content.lines) {
    next.lines = content.lines.map(copyAnnLine)
    const note = linesNote(next.lines)
    if (note) next.note = note
  } else if (content.note?.trim()) {
    next.note = content.note
    if (content.note_exits?.length) next.note_exits = copyNoteExits(content.note_exits)
  }
  return next
}

/** 样本换上 content 之后和现在存下的一样(存进操作的值逐键相同):这时不用写。 */
export function sameSampleNote(symbol: string, smp: AnnSample, content: NoteContent): boolean {
  return JSON.stringify(sampleValue(symbol, smp)) === JSON.stringify(sampleValue(symbol, withSampleNote(smp, content)))
}

/**
 * 切法记录存进操作的值:带 symbol;可选键有才写(deny、add 只写 true),日期段拷一份。键序同后端
 * (id、symbol、pattern、app_id、app_ver、node、seen、start、end、deny、add、ref、note、sample_date)。
 */
export function cutValue(symbol: string, c: AnnCut): Record<string, unknown> {
  const v: Record<string, unknown> = {
    id: c.id, symbol, pattern: c.pattern, app_id: c.app_id, app_ver: c.app_ver, node: c.node, seen: copyPairs(c.seen),
  }
  if (c.start !== undefined) v.start = c.start
  if (c.end !== undefined) v.end = c.end
  if (c.deny) v.deny = true
  if (c.add) v.add = true
  if (c.ref) v.ref = [c.ref[0], c.ref[1]]
  if (c.note) v.note = c.note
  if (c.sample_date) v.sample_date = c.sample_date
  return v
}

/**
 * 反馈存进操作的值:带 symbol;answer、dag 记录上有才写(原样照抄:盲看标记与撤销删除写回旧形状的记录时用,
 * 面板保存的新形状本来就没有这两个键);空的 note、空的 nodes 不写;issue 有才写;family_start 只在 target 为
 * family 时写(后端只许 family 带它);reference 有才写;lines 有才写(拷一份);note_exits 有才写(拷一份,空清单不写:
 * 后端拒收和「没用」等价的写法);题号 question 有才写,other 只写 true(题带出的作答)。其余字段照抄。
 * 键的先后同后端重放出来的(answer 在 source 之后,lines、note_exits、question、other 在最后)。
 */
export function feedbackValue(symbol: string, fb: AnnFeedback): Record<string, unknown> {
  const v: Record<string, unknown> = {
    id: fb.id, symbol, pattern: fb.pattern, app_id: fb.app_id, app_ver: fb.app_ver,
    start: fb.start, end: fb.end, target: fb.target, source: fb.source,
  }
  if (fb.answer !== undefined) v.answer = fb.answer
  if (fb.note) v.note = fb.note
  if (fb.nodes?.length) v.nodes = [...fb.nodes]
  if (fb.dag) v.dag = true
  if (fb.issue) v.issue = fb.issue
  if (fb.target === 'family' && fb.family_start) v.family_start = fb.family_start
  if (fb.reference) v.reference = copyReference(fb.reference)
  if (fb.lines) v.lines = fb.lines.map(copyAnnLine)
  if (fb.note_exits?.length) v.note_exits = copyNoteExits(fb.note_exits)
  if (fb.question !== undefined) v.question = fb.question
  if (fb.other) v.other = true
  return v
}

/**
 * 词存进操作的值:定义为空就不写;auto_match 只在关着时写 false;definition_exits 只跟定义一起写(拷一份,空清单不写:
 * 后端拒收和「没用」等价的写法)。键的先后同后端(id、name、definition、auto_match、definition_exits)。改名、改定义、
 * 拆回合并都经它,所以开关和定义里的退出不会被悄悄丢掉。
 */
export function featureValue(f: AnnFeature): Record<string, unknown> {
  const v: Record<string, unknown> = { id: f.id, name: f.name }
  if (f.definition) v.definition = f.definition
  if (f.auto_match === false) v.auto_match = false
  if (f.definition && f.definition_exits?.length) v.definition_exits = copyNoteExits(f.definition_exits)
  return v
}

// ── pattern 定义(规格 `.scratch/feature-unification/spec.md` 第 3 节「pattern 定义里的主动引用」) ──
// 纯文字 definition 照旧一字不变;带引用的各行另存在 definition_lines(每行只有 body,不挂行首),definition 等于各行的字
// 用换行连起来;一处原子、退出都没有就不带 definition_lines(后端 store.py「退出、自动匹配开关、pattern 定义里的引用」,
// 对不上整批拒收)。页面上写 pattern 的地方(定义的编辑器、改名、合并、all to text、换成现名与它们的撤销)都经下面三个函数。

/** pattern 定义能不能带引用、被改写(all to text、改名、合并、换成现名都照它):后端行里的字串不收回车符,定义里有回车符
 *  的照原样留下。 */
export const definitionEditable = (p: AnnPattern): boolean => !p.definition?.includes('\r')

/** pattern 定义的各行:存了带引用的(definition_lines)就是它(拷一份);没存的由纯文字按换行拆,每行一个字串(空行为
 *  空的原话);没有定义为 []。同后端 store.definition_lines。 */
export function patternLines(p: AnnPattern): AnnLine[] {
  if (p.definition_lines) return p.definition_lines.map(l => ({ body: copyBody(l.body) }))
  if (!p.definition) return []
  return p.definition.split('\n').map(t => ({ body: t ? [t] : [] }))
}

/** pattern 定义的这几行里有没有原子或退出(有才带 definition_lines)。 */
const hasMarks = (lines: readonly { body: readonly AnnBodyPart[] }[]) =>
  lines.some(l => l.body.some(e => typeof e !== 'string'))

/**
 * pattern 换上这几行定义,其余键不变:definition 由各行连出(linesNote,不 trim);各行有原子或退出时 definition_lines
 * 存各行(只留 body),没有时不带;连出空串时 definition、definition_lines 都不带(拿掉定义)。
 */
export function withDefinitionLines(p: AnnPattern, lines: readonly { body: readonly AnnBodyPart[] }[]): AnnPattern {
  const next: AnnPattern = { ...p }
  delete next.definition
  delete next.definition_lines
  const kept = lines.map(l => ({ body: copyBody(l.body) }))
  const text = linesNote(kept)
  if (!text) return next
  next.definition = text
  if (hasMarks(kept)) next.definition_lines = kept
  return next
}

/** pattern 存进操作的值:定义为空不写;flags 有才写(拷一份);definition_lines 有才写(拷一份,每行只有 body)。键序同
 *  后端(name、definition、flags、definition_lines)。 */
export function patternValue(p: AnnPattern): Record<string, unknown> {
  const v: Record<string, unknown> = { name: p.name }
  if (p.definition) v.definition = p.definition
  if (p.flags !== undefined) v.flags = p.flags.map(f => ({ feature: f.feature, mapping_row: f.mapping_row }))
  if (p.definition && p.definition_lines) v.definition_lines = p.definition_lines.map(l => ({ body: copyBody(l.body) }))
  return v
}

export function findBox(s: AnnState, id: string): { chart: AnnChart; box: AnnBox } | null {
  for (const chart of s.charts) {
    const box = chart.boxes.find(b => b.id === id)
    if (box) return { chart, box }
  }
  return null
}

export function findSample(s: AnnState, id: string): { chart: AnnChart; sample: AnnSample } | null {
  for (const chart of s.charts) {
    const sample = chart.samples.find(x => x.id === id)
    if (sample) return { chart, sample }
  }
  return null
}

export function findFeedback(s: AnnState, id: string): { chart: AnnChart; feedback: AnnFeedback } | null {
  for (const chart of s.charts) {
    const feedback = chart.feedback?.find(x => x.id === id)
    if (feedback) return { chart, feedback }
  }
  return null
}

export function findCut(s: AnnState, id: string): { chart: AnnChart; cut: AnnCut } | null {
  for (const chart of s.charts) {
    const cut = chart.annotated_cuts?.find(x => x.id === id)
    if (cut) return { chart, cut }
  }
  return null
}

export function chartOf(s: AnnState, symbol: string | null): AnnChart | null {
  return symbol ? s.charts.find(c => c.symbol === symbol) ?? null : null
}

const ID_SEQ = /^[wbsfcr]-[A-Za-z0-9_]+-([1-9]\d*)$/

function stripSymbol(v: any): any {
  const { symbol: _s, ...rest } = v
  return rest
}

const boxOrder = (a: AnnBox, b: AnnBox) =>
  a.start < b.start ? -1 : a.start > b.start ? 1 : a.end < b.end ? -1 : a.end > b.end ? 1 : a.id < b.id ? -1 : 1
/** 样本的先后:样本日早的在前,再按编号。 */
export const sampleOrder = (a: AnnSample, b: AnnSample) =>
  a.date < b.date ? -1 : a.date > b.date ? 1 : a.id < b.id ? -1 : 1
/** 反馈的先后:同后端,按(start、end、编号)。 */
const feedbackOrder = (a: AnnFeedback, b: AnnFeedback) =>
  a.start < b.start ? -1 : a.start > b.start ? 1 : a.end < b.end ? -1 : a.end > b.end ? 1 : a.id < b.id ? -1 : 1
/** 切法记录的先后:同后端,按(node、用户那段的起点、终点、编号),没有段的排这个 node 最前。 */
const cutOrder = (a: AnnCut, b: AnnCut) => {
  const key = (c: AnnCut) => [c.node, ...(cutSpan(c) ?? ['', '']), c.id]
  const x = key(a), y = key(b)
  for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1
  return 0
}

/** 回答记录的先后:pattern、题号、编号的序号(同后端)。 */
const replyOrder = (a: AnnReply, b: AnnReply) => {
  const x: (string | number)[] = [a.pattern, a.question ?? '', idSeq(a.id), a.id]
  const y: (string | number)[] = [b.pattern, b.question ?? '', idSeq(b.id), b.id]
  for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1
  return 0
}

/** 挂在 charts 下的 kind → 所在的键(同后端 _CHART_KEY)。 */
const CHART_KEY = { box: 'boxes', sample: 'samples', feedback: 'feedback', annotated_cut: 'annotated_cuts' } as const
type ChartKind = keyof typeof CHART_KEY
/** 一张图里各键的先后(同后端 _CHART_ORDER);feedback、annotated_cuts 空了就不出这个键。 */
function canonicalChart(c: AnnChart): AnnChart {
  const out: AnnChart = { symbol: c.symbol, boxes: c.boxes, samples: c.samples }
  if (c.feedback?.length) out.feedback = c.feedback
  if (c.annotated_cuts?.length) out.annotated_cuts = c.annotated_cuts
  return out
}

/**
 * 把一批操作套到读结果上,返回新的读结果(不改入参):界面保存时先这样显示,后端回来的结果再整个换上。
 * next_seq 接到用过的最大号之后;revs、冲突等不动(真正保存时 base 取后端回来的 revs)。
 * 按 kind 分桶:框进 boxes、样本进 samples、反馈进 feedback、切法记录进 annotated_cuts(同后端);一只股票的反馈
 * 或切法记录删光了就不出那个键,框、样本、反馈、切法记录都没有的股票从 charts 里拿掉;一张图里键的先后同后端。
 * 回答记录进顶层 replies(按 pattern、题号、编号排),删光了就不出这个键。
 */
export function applyOps(r: AnnRead, ops: readonly AnnOp[]): AnnRead {
  const s: AnnState = {
    ...r.state,
    features: [...r.state.features],
    patterns: [...r.state.patterns],
    // 每张图的数组都拷一份(feedback、annotated_cuts 有才拷):下面的 splice / push 不能改到入参
    charts: r.state.charts.map(c => {
      const out: AnnChart = { ...c, boxes: [...c.boxes], samples: [...c.samples] }
      if (c.feedback) out.feedback = [...c.feedback]
      if (c.annotated_cuts) out.annotated_cuts = [...c.annotated_cuts]
      return out
    }),
  }
  let seq = r.next_seq
  const chartFor = (symbol: string): AnnChart => {
    let c = s.charts.find(x => x.symbol === symbol)
    if (!c) {
      c = { symbol, boxes: [], samples: [] }
      s.charts.push(c)
      s.charts.sort((a, b) => (a.symbol < b.symbol ? -1 : 1))
    }
    return c
  }
  for (const op of ops) {
    const m = ID_SEQ.exec(op.id)
    if (m) seq = Math.max(seq, Number(m[1]) + 1)
    if (op.kind === 'reply') {
      const list = (s.replies ?? []).filter(x => x.id !== op.id)
      if (op.value !== null) list.push({ ...op.value })
      list.sort(replyOrder)
      if (list.length) s.replies = list
      else delete s.replies
      continue
    }
    if (op.kind === 'feature' || op.kind === 'pattern') {
      const list: any[] = op.kind === 'feature' ? s.features : s.patterns
      const key = op.kind === 'feature' ? 'id' : 'name'
      const i = list.findIndex(x => x[key] === op.id)
      if (op.value === null) { if (i >= 0) list.splice(i, 1) }
      else if (i >= 0) list[i] = { ...op.value }
      else list.push({ ...op.value })
      continue
    }
    const field = CHART_KEY[op.kind as ChartKind]
    for (const c of s.charts) {
      const list = c[field] as { id: string }[] | undefined
      const i = list ? list.findIndex(x => x.id === op.id) : -1
      if (i >= 0) list!.splice(i, 1)
    }
    if (op.value !== null) {
      const c = chartFor(op.value.symbol)
      if (op.kind === 'box') { c.boxes.push(stripSymbol(op.value)); c.boxes.sort(boxOrder) }
      else if (op.kind === 'feedback') { c.feedback = [...(c.feedback ?? []), stripSymbol(op.value)]; c.feedback.sort(feedbackOrder) }
      else if (op.kind === 'annotated_cut') {
        c.annotated_cuts = [...(c.annotated_cuts ?? []), stripSymbol(op.value)]
        c.annotated_cuts.sort(cutOrder)
      } else { c.samples.push(stripSymbol(op.value)); c.samples.sort(sampleOrder) }
    }
  }
  s.charts = s.charts.map(canonicalChart)
    .filter(c => c.boxes.length || c.samples.length || c.feedback?.length || c.annotated_cuts?.length)
  return { ...r, state: s, next_seq: seq }
}

// ── 属性三态 ──────────────────────────────────────────────────────────

export type AttrState = 'true' | 'false' | 'null'

/** 框上某个属性的状态:键不在就是 null(没看过),不是 false。 */
export function attrState(b: Pick<AnnBox, 'attrs'>, fid: string): AttrState {
  const v = b.attrs?.[fid]
  return v === true ? 'true' : v === false ? 'false' : 'null'
}

/** 点一下 true 或 false:已按下的再点一下回到 null(把键拿掉),否则设成点的那个值。返回新的 attrs。 */
export function toggleAttr(attrs: Record<string, boolean> | undefined, fid: string, clicked: boolean): Record<string, boolean> {
  const out = { ...(attrs ?? {}) }
  if (out[fid] === clicked) delete out[fid]
  else out[fid] = clicked
  return out
}

/** 一组框上某个属性三种状态各有几个:null 单独数,不并进 false。 */
export function attrCounts(boxes: readonly AnnBox[], fid: string): Record<AttrState, number> {
  const out: Record<AttrState, number> = { true: 0, false: 0, null: 0 }
  for (const b of boxes) out[attrState(b, fid)]++
  return out
}

// ── 词表 ──────────────────────────────────────────────────────────────

export interface Usage { box: number; attr: number }

/** 每个词跨全部图的用量:box = 当特征用的框数,attr = 当属性判过(true 或 false)的框数。 */
export function featureUsage(s: AnnState): Map<string, Usage> {
  const out = new Map<string, Usage>(s.features.map(f => [f.id, { box: 0, attr: 0 }]))
  const get = (id: string) => {
    if (!out.has(id)) out.set(id, { box: 0, attr: 0 })
    return out.get(id)!
  }
  for (const c of s.charts) for (const b of c.boxes) {
    if (b.feature) get(b.feature).box++
    for (const k of Object.keys(b.attrs ?? {})) get(k).attr++
  }
  return out
}

/** 按名字找词(去掉首尾空白后完全相同)。 */
export function featureByName(s: AnnState, name: string): AnnFeature | null {
  const t = name.trim()
  return s.features.find(f => f.name === t) ?? null
}

/** 同一特征的框(全部图)用过的属性,按第一次出现的先后。 */
export function attrWordsOf(fid: string, charts: readonly AnnChart[]): string[] {
  const out: string[] = []
  for (const c of charts) for (const b of c.boxes) if (b.feature === fid) {
    for (const k of Object.keys(b.attrs ?? {})) if (!out.includes(k)) out.push(k)
  }
  return out
}

/**
 * 只为算框套框而用的交易日:这张图的 K 线在手时用它;别的图用周一到周五的日子代替
 * (只差节假日,包住与否不受影响,只在长短几乎一样的情形下可能换个所属的框)。
 */
export function weekdaysCovering(boxes: readonly { start: string; end: string }[]): string[] {
  if (!boxes.length) return []
  let lo = boxes[0].start, hi = boxes[0].end
  for (const b of boxes) { if (b.start < lo) lo = b.start; if (b.end > hi) hi = b.end }
  const out: string[] = []
  const d = new Date(`${lo}T00:00:00Z`), last = new Date(`${hi}T00:00:00Z`)
  for (; d <= last; d.setUTCDate(d.getUTCDate() + 1)) {
    const wd = d.getUTCDay()
    if (wd !== 0 && wd !== 6) out.push(d.toISOString().slice(0, 10))
  }
  return out
}

function nestOf(b: AnnBox): NestBox {
  return { id: b.id, feature: b.feature, start: b.start, end: b.end, detach: !!b.detach, attach: b.attach ?? null }
}

/** 算框套框用的交易日:这张图的 K 线日期在手(非空)就用它,否则用周一到周五代替(见 weekdaysCovering)。 */
export function daysFor(boxes: readonly AnnBox[], days?: readonly string[] | null): readonly string[] {
  return days && days.length ? days : weekdaysCovering(boxes)
}

/**
 * 一张图上框套框的结果(框编号 → 所属框编号);days 缺省或为空时用周一到周五代替。
 * 按样本分范围(membership.ts 的 chartParents):被样本收着的框只在和它同被一个样本收着的框里找。
 */
export function chartParents(boxes: readonly AnnBox[], samples: readonly AnnSample[],
                             days?: readonly string[] | null): Record<string, string | null> {
  return scopedParents(boxes.map(nestOf), samples, daysFor(boxes, days))
}

/**
 * 在这个特征的框里画成过子框的特征(全部图)→ 是哪几只股票上画的,都按第一次出现的先后:界面上这些词写「∪ 词」,不给 true。
 * daysOf(symbol) 给得出这张图的交易日就用它,给不出用周一到周五代替。
 */
export function kidWordsOf(fid: string, charts: readonly AnnChart[],
                           daysOf: (symbol: string) => readonly string[] | null = () => null): Map<string, string[]> {
  const out = new Map<string, string[]>()
  for (const c of charts) {
    if (!c.boxes.some(b => b.feature === fid)) continue
    const par = chartParents(c.boxes, c.samples, daysOf(c.symbol))
    const byId = new Map(c.boxes.map(b => [b.id, b]))
    for (const b of c.boxes) {
      const p = par[b.id]
      if (!p || byId.get(p)?.feature !== fid || !b.feature || b.feature === fid) continue
      const on = out.get(b.feature) ?? []
      if (!on.includes(c.symbol)) out.set(b.feature, [...on, c.symbol])
    }
  }
  return out
}

// ── 框套框:选中框时的 parent 一行 ──────────────────────────────────────

/**
 * 选中框时 parent 下面列的几行,每行一个别的框,点它的 ∩ 会怎样:
 * - default:被这个框包住,默认属于它(∩ 亮);点掉 = detach;
 * - attach:手动挂在这个交叠、更长的框上(∩ 亮);点掉 = 拿掉 attach,回到默认;
 * - detached:被这个框包住、但点掉过(∩ 灭);再点 = 拿掉 detach;
 * - candidate:和它交叠、比它长、可以手动挂上的框(∩ 灭);点上 = attach 到它。
 * 只列它范围里的框(membership.ts 的 chartScope):它被样本收着时,只列和它同被一个样本收着的框;
 * 没被任何样本收着时,列整张图上的。
 * 第一行是它现在属于(或点掉前属于)的框,其后是其余能挂上的框,按长短排。都没有为空数组。
 * detach 与 attach 互斥:改其中一个时另一个一并拿掉。
 *
 * rel 是两个框在日期上的关系(只看起止,不看点没点 ∩),界面照它在每行写一个词:
 * - contains:那个框把它整个包住。只有这种才会默认属于(包住它的框里最短的那个);
 * - overlaps:只有一部分日子重合,那个框更长。不会默认属于,要用户手动点上。
 */
export interface ParentRow {
  other: AnnBox; on: boolean; via: 'default' | 'attach' | 'detached' | 'candidate'
  rel: 'contains' | 'overlaps'
}

export function parentRows(b: AnnBox, boxes: readonly AnnBox[], samples: readonly AnnSample[],
                           days: readonly string[]): ParentRow[] {
  const d = daysFor(boxes, days)
  const inScope = chartScope(boxes, samples)
  const byId = new Map(boxes.map(x => [x.id, x]))
  const rows: ParentRow[] = []
  const relTo = (o: AnnBox): ParentRow['rel'] => (encloses(nestOf(o), nestOf(b), d) ? 'contains' : 'overlaps')
  const eff = chartParents(boxes, samples, d)[b.id]
  if (eff) {
    const other = byId.get(eff)!
    rows.push({ other, on: true, via: b.attach === eff ? 'attach' : 'default', rel: relTo(other) })
  } else if (b.detach) {
    const plain = chartParents(boxes.map(x => (x.id === b.id ? { ...x, detach: undefined } : x)), samples, d)[b.id]
    if (plain) rows.push({ other: byId.get(plain)!, on: false, via: 'detached', rel: 'contains' })
  }
  const length = (x: AnnBox) => rankOf(d, x.end) - rankOf(d, x.start)
  const cands = boxes.filter(o => !rows.some(r => r.other.id === o.id) && inScope(b.id, o.id)
                                  && canAttach(nestOf(b), nestOf(o), d))
    .sort((p, q) => length(p) - length(q) || (p.start < q.start ? -1 : p.start > q.start ? 1 : p.id < q.id ? -1 : 1))
  return [...rows, ...cands.map(o => ({ other: o, on: false, via: 'candidate' as const, rel: relTo(o) }))]
}

/** 点一下 parent 某一行的 ∩ 之后的框(规则见 parentRows)。 */
export function toggleParent(b: AnnBox, row: ParentRow): AnnBox {
  const next: AnnBox = { ...b }
  delete next.detach
  delete next.attach
  if (row.via === 'default') next.detach = true
  else if (row.via === 'candidate') next.attach = row.other.id
  return next
}

// ── 特征轨 ────────────────────────────────────────────────────────────

export interface LaneBox { box: AnnBox; row: number }
export interface Lane {
  key: string | null           // 特征编号;null = 还没起名的框
  parent: string | null        // 轨标题写成「key ⊂ parent」时的 parent 特征编号
  rows: number                 // 轨里叠了几行(同一轨里交叠的框分行画)
  boxes: LaneBox[]
}

/**
 * annotate 下一张图的特征轨:一个特征一条轨。
 * - 轨序:rankOfFeature 给了就先按它(当前 pattern 里各段的先后,见 annotate/grouping.ts 的 featureOrder),
 *   不在其中的特征排在后面;其余按特征在这张图上首次出现的先后(最早的起点;一样早按名字);
 * - 子框轨:这个特征的框全都属于同一个别的特征的框时,它是那个特征的子框轨,紧跟在那条轨后面,标题写成
 *   「缩量 ⊂ 横盘」;
 * - 还没起名的框单独一条轨,放最后;
 * - 同一条轨里交叠的框分行,一行里不交叠。
 * days 是这张图的交易日(算框套框的长短用);samples 是这张图的样本(框套框按样本分范围,见 chartParents)。
 */
export function computeLanes(boxes: readonly AnnBox[], samples: readonly AnnSample[], nameOf: (fid: string) => string,
                             days: readonly string[], rankOfFeature?: ReadonlyMap<string, number> | null): Lane[] {
  const par = chartParents(boxes, samples, days)
  const byId = new Map(boxes.map(b => [b.id, b]))
  const groups = new Map<string | null, AnnBox[]>()
  for (const b of boxes) {
    if (!groups.has(b.feature)) groups.set(b.feature, [])
    groups.get(b.feature)!.push(b)
  }
  const first = (fid: string) => groups.get(fid)!.reduce((m, b) => (b.start < m ? b.start : m), '9999-99-99')
  const rank = (fid: string) => rankOfFeature?.get(fid) ?? Number.POSITIVE_INFINITY
  const named = [...groups.keys()].filter((k): k is string => k !== null)
    .sort((a, b) => (rank(a) !== rank(b) ? (rank(a) < rank(b) ? -1 : 1)
      : first(a) < first(b) ? -1 : first(a) > first(b) ? 1 : nameOf(a) < nameOf(b) ? -1 : 1))
  const laneParent = new Map<string, string | null>()
  for (const fid of named) {
    const ps = groups.get(fid)!.map(b => { const p = par[b.id]; return p ? byId.get(p)?.feature ?? null : null })
    const p0 = ps[0]
    laneParent.set(fid, p0 && p0 !== fid && ps.every(p => p === p0) ? p0 : null)
  }
  const order: string[] = []
  const put = (fid: string) => {
    if (order.includes(fid)) return
    order.push(fid)
    for (const k of named) if (laneParent.get(k) === fid) put(k)
  }
  for (const fid of named) if (!laneParent.get(fid)) put(fid)
  for (const fid of named) put(fid)          // 所属的框一定更长,轨的从属不会绕成环;这一行只是兜底
  const keys: (string | null)[] = [...order]
  if (groups.has(null)) keys.push(null)
  return keys.map(key => {
    const { rows, boxes: lb } = packRows(groups.get(key)!, days)
    return { key, parent: key ? laneParent.get(key) ?? null : null, rows, boxes: lb }
  })
}

function packRows(boxes: readonly AnnBox[], days: readonly string[]): { rows: number; boxes: LaneBox[] } {
  const r = (d: string) => (days.length ? rankOf(days, d) : d)
  const sorted = [...boxes].sort((a, b) => (a.start < b.start ? -1 : a.start > b.start ? 1 : a.end > b.end ? -1 : 1))
  const ends: (number | string)[] = []
  const out: LaneBox[] = []
  for (const b of sorted) {
    let row = ends.findIndex(e => e < r(b.start))
    if (row < 0) { row = ends.length; ends.push(r(b.end)) } else ends[row] = r(b.end)
    out.push({ box: b, row })
  }
  return { rows: Math.max(1, ends.length), boxes: out }
}

// ── 合并 ──────────────────────────────────────────────────────────────

export interface MergeChange { symbol: string; before: AnnBox; after: AnnBox }
export interface MergePlan { from: string; into: string; changes: MergeChange[]; box: number; attr: number }

/**
 * 把词 from 并进 into 会改哪些框:当特征用 from 的框改成 into(box 计数);属性里有 from 的框,
 * 那个判断挪到 into 上(into 已判过的保留 into 的判断),from 的键拿掉(attr 计数)。
 */
export function mergePlan(s: AnnState, from: string, into: string): MergePlan {
  const changes: MergeChange[] = []
  let box = 0, attr = 0
  for (const c of s.charts) for (const b of c.boxes) {
    const asFeature = b.feature === from
    const asAttr = !!b.attrs && from in b.attrs
    if (!asFeature && !asAttr) continue
    const after: AnnBox = { ...b, attrs: { ...(b.attrs ?? {}) } }
    if (asFeature) { after.feature = into; box++ }
    if (asAttr) {
      if (!(into in after.attrs!)) after.attrs![into] = after.attrs![from]
      delete after.attrs![from]
      attr++
    }
    if (!Object.keys(after.attrs!).length) delete after.attrs
    changes.push({ symbol: c.symbol, before: b, after })
  }
  return { from, into, changes, box, attr }
}

/**
 * 拆回时一个框该改成什么:合并后没再动过的框整个改回合并前;动过的(比如改了起止)只把特征和属性里
 * 合并改掉的部分改回去,别的改动留着。返回 null 表示这个框不用改。
 */
export function unmergedBox(change: MergeChange, current: AnnBox, from: string, into: string): AnnBox | null {
  if (sameBox(current, change.after)) return change.before
  const next: AnnBox = { ...current, attrs: { ...(current.attrs ?? {}) } }
  if (change.before.feature === from && current.feature === into) next.feature = from
  const was = change.before.attrs ?? {}
  if (from in was) {
    next.attrs![from] = was[from]
    if (!(into in was) && next.attrs![into] === change.after.attrs?.[into]) delete next.attrs![into]
  }
  if (!Object.keys(next.attrs!).length) delete next.attrs
  return sameBox(next, current) ? null : next
}

/** 两个框的存储值是否相同(attrs 不看键的先后)。 */
export function sameBox(a: AnnBox, b: AnnBox): boolean {
  const canon = (x: AnnBox) => {
    const v = boxValue('', x)
    if (v.attrs) v.attrs = Object.fromEntries(Object.entries(v.attrs as object).sort(([p], [q]) => (p < q ? -1 : 1)))
    return JSON.stringify(v)
  }
  return canon(a) === canon(b)
}
