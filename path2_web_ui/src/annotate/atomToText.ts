/**
 * 一个特征的主动引用在所有地方一起退回普通文字(原子反馈 spec 第 7 节侧栏 `feedback` 页的 `all to text`、第 1 节「原子
 * 退回普通文字」):纯函数,不碰网络和界面。按钮与确认行在 components/FeedbackPage.vue,保存与撤销在 stores/annotation.ts,
 * 撤销那一行在 components/AnnotationNotices.vue。侧栏按特征分组后(`.scratch/feature-unification/spec.md` 第 8 节),一个
 * 特征的主动引用可能写着几种字(现在的名字、照名字历史认到它的旧名),所以用到哪几处(atomPlaces)与退回
 * (toTextRecord、toTextOps)都收一组字(words),哪个字都算。特征改名(同一 spec 第 6 节)在 annotate/featureRename.ts,
 * 改的也是这里的「能改的记录」(editableRecords、recordWriteOps),撤销同用 undoToTextOps。
 *
 * 用到它的地方(atomPlaces;一处 = 用到它的一条记录,同一条里用了几次算一处,同 annotate/hints.ts):
 * - group:当前 pattern 里用户自己挑的反馈(侧栏那一组列着的就是这些);
 * - samples:样本的 note(正、负样本共用一个编辑器,都算;不分 pattern);
 * - other:别的 pattern 里用户自己挑的反馈;
 * - blind:盲看标记(反馈那种记录、来源不是 picked;不分 pattern)。创建后不能改(存储规则 blind_immutable),照原样留下。
 *
 * 退回(toTextRecord、toTextOps):group、samples、other 各处原话里的这个原子都换成同样的字,和前后的字串并成一个
 * (atomText.ts 的 bodyWithoutAtom);字一个不动,所以 note 不变;行首、共享标识、其余键都不动。共享同一行的各处
 * 都是用户自己挑的反馈、都在这几类里,同一批一起改,改完仍一样(后端「共享的一行各处一样」照常过)。这个特征的自动
 * 匹配同一批关掉(`.scratch/feature-unification/spec.md` 第 4 节),那一半在 stores/annotation.ts 的 atomToText。
 *
 * 撤销(undoToTextOps):另写一批,把退回(或改名)时改了的那几行换回原来的原话。只换现在还是退回后那样的行(之后又改过的行、
 * 删掉的记录不动,同撤销删除「之后做的修改都保留」);换回的一行带共享标识时,带同一个标识、原话也还是退回后那样的
 * 别的行一起换回(之后又挑来共享这一行的也算),否则那几处不一样、整批被拒。
 */
import { bodyHasAtom, bodyWithoutAtom, sameBody } from './atomText'
import {
  baseOf, copyAnnLine, copyBody, feedbackValue, linesNote, sampleValue, withSampleNote,
  type AnnBodyPart, type AnnLine, type AnnOp, type AnnRead, type AnnState,
} from './model'

/** 用到一个原子的各处,分四类(编号;见模块说明)。 */
export interface AtomPlaces { group: string[]; samples: string[]; other: string[]; blind: string[] }

/** 退回(或改名)时改的一行:第几行(从 0 起)、改之前与改之后的原话。 */
export interface ToTextLine { k: number; before: AnnBodyPart[]; after: AnnBodyPart[] }
/** 退回(或改名)时改的一条记录:反馈或样本、编号、改的那几行。 */
export interface ToTextPlace { kind: 'feedback' | 'sample'; id: string; lines: ToTextLine[] }
/**
 * 一次退回或特征改名(同一份「最近一次」):atom 是记下的名字(撤销那一行显示它;改名时是原来的名字),places 是改了
 * 哪几条记录(撤销照它换回);auto 是退回时同一批关掉自动匹配的特征(本来开着的,或连同关着的开关新建的;撤销时重新
 * 打开,见 stores/annotation.ts 的 atomToText)。改名时另有 to(新名字)、feature(改了名的特征编号,撤销时把名字改回
 * atom)、n(换了几处引用的字,一处 = 一处引用;见 annotate/featureRename.ts)。写着旧名的主动引用换成现名时另有 to
 * (现在的名字)与 former(恒为 true),atom 是换掉的旧名,不带 feature(撤销不动特征名)。
 */
export interface ToTextRecord {
  atom: string; places: ToTextPlace[]; to?: string; auto?: string[]; feature?: string; n?: number; former?: true
}

/** 一行原话里有没有写着 words 里任一个字的主动引用。 */
const hasAny = (body: readonly AnnBodyPart[], words: readonly string[]) => words.some(w => bodyHasAtom(body, w))
const uses = (lines: readonly AnnLine[] | undefined, words: readonly string[]) => (lines ?? []).some(l => hasAny(l.body, words))

/**
 * 用到原子的各处,按四类分开(编号按标注里的先后)。
 * @param state 标注状态
 * @param words 主动引用的字(几种字都算这一个,见模块说明)
 * @param pattern 当前 pattern(null 为 unsorted:那时没有 group,用户自己挑的反馈都算 other)
 */
export function atomPlaces(state: AnnState, words: readonly string[], pattern: string | null): AtomPlaces {
  const out: AtomPlaces = { group: [], samples: [], other: [], blind: [] }
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      if (!uses(f.lines, words)) continue
      if (f.source !== 'picked') out.blind.push(f.id)
      else if (pattern !== null && f.pattern === pattern) out.group.push(f.id)
      else out.other.push(f.id)
    }
    for (const s of c.samples) if (uses(s.lines, words)) out.samples.push(s.id)
  }
  return out
}

/** 一行原话里写着 words 里任一个字的主动引用都退回普通文字。 */
const changedBody = (body: readonly AnnBodyPart[], words: readonly string[]): AnnBodyPart[] =>
  words.reduce<AnnBodyPart[]>((b, w) => bodyWithoutAtom(b, w), copyBody(body))

/** 一条记录的各行里,用到 words 的那几行退回之前与之后的原话。 */
function changedLines(lines: readonly AnnLine[], words: readonly string[]): ToTextLine[] {
  const out: ToTextLine[] = []
  lines.forEach((l, k) => {
    if (!hasAny(l.body, words)) return
    out.push({ k, before: copyBody(l.body), after: changedBody(l.body, words) })
  })
  return out
}

/**
 * 原子在所有能改的地方(用户自己挑的反馈,不分 pattern;样本)退回普通文字,要改哪几条记录、哪几行;盲看标记
 * 不在里面。一处都没有时 places 为空。
 * @param state 标注状态
 * @param atom 记下的名字(撤销那一行显示它)
 * @param words 要退回的主动引用的字(缺省只有 atom;见模块说明)
 */
export function toTextRecord(state: AnnState, atom: string, words: readonly string[] = [atom]): ToTextRecord {
  return { atom, places: changedPlaces(state, words) }
}

/** 写着 words 里任一个字的主动引用在所有能改的地方要改哪几条记录、哪几行。 */
function changedPlaces(state: AnnState, words: readonly string[]): ToTextPlace[] {
  const places: ToTextPlace[] = []
  for (const t of editableRecords(state).values()) {
    const lines = changedLines(t.lines, words)
    if (lines.length) places.push({ kind: t.kind, id: t.id, lines })
  }
  return places
}

/** 一条能改的记录(用户自己挑的反馈、样本):种类、编号、各行(一份拷贝,就地改)、改过没有(没改的不写)。 */
export interface Touched { kind: 'feedback' | 'sample'; id: string; lines: AnnLine[]; changed: boolean }

/** 各行改好之后给出写操作:反馈的 note 照 lines 重新连(退回时字没变,所以不变;改名时跟着变);样本照 withSampleNote 换。
 *  没变的不写。 */
export function recordWriteOps(r: AnnRead, touched: Iterable<Touched>): AnnOp[] {
  const ops: AnnOp[] = []
  for (const t of touched) {
    if (!t.changed) continue
    for (const c of r.state.charts) {
      if (t.kind === 'feedback') {
        const f = (c.feedback ?? []).find(x => x.id === t.id)
        if (!f) continue
        ops.push({ kind: 'feedback', id: t.id, base: baseOf(r, 'feedback', t.id),
                   value: feedbackValue(c.symbol, { ...f, lines: t.lines, note: linesNote(t.lines) }) })
      } else {
        const s = c.samples.find(x => x.id === t.id)
        if (!s) continue
        ops.push({ kind: 'sample', id: t.id, base: baseOf(r, 'sample', t.id),
                   value: sampleValue(c.symbol, withSampleNote(s, { lines: t.lines })) })
      }
    }
  }
  return ops
}

/** 能改的各条记录(用户自己挑的、带 lines 的反馈,带 lines 的样本)现在的各行(拷一份),按「种类:编号」认,次序同
 *  标注里的(一张图先反馈、后样本);盲看标记、旧形状的反馈不在里面。 */
export function editableRecords(state: AnnState): Map<string, Touched> {
  const out = new Map<string, Touched>()
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      if (f.source === 'picked' && f.lines) out.set(`feedback:${f.id}`, { kind: 'feedback', id: f.id, lines: f.lines.map(copyAnnLine), changed: false })
    }
    for (const s of c.samples) {
      if (s.lines) out.set(`sample:${s.id}`, { kind: 'sample', id: s.id, lines: s.lines.map(copyAnnLine), changed: false })
    }
  }
  return out
}

/** 退回这一批的写操作(在 r 上算):写着 words 里任一个字的主动引用在用户自己挑的反馈(不分 pattern)与样本里都退回普通文字。 */
export function toTextOps(r: AnnRead, words: readonly string[]): AnnOp[] {
  const all = editableRecords(r.state)
  for (const t of all.values()) {
    t.lines.forEach((l, k) => {
      if (!hasAny(l.body, words)) return
      t.lines[k] = { ...l, body: changedBody(l.body, words) }
      t.changed = true
    })
  }
  return recordWriteOps(r, all.values())
}

/** 撤销一次退回或改名的写操作(在 r 上算;规则见模块说明)。只换原话,改名的特征名在 annotate/featureRename.ts 换回。 */
export function undoToTextOps(r: AnnRead, rec: ToTextRecord): AnnOp[] {
  const all = editableRecords(r.state)
  /** 换回的共享行:共享标识 → 退回后与退回前的原话 */
  const shared = new Map<string, { after: AnnBodyPart[]; before: AnnBodyPart[] }>()
  for (const p of rec.places) {
    const t = all.get(`${p.kind}:${p.id}`)
    if (!t) continue
    for (const x of p.lines) {
      const l = t.lines[x.k]
      if (!l || !sameBody(l.body, x.after)) continue
      t.lines[x.k] = { ...l, body: copyBody(x.before) }
      t.changed = true
      if (l.issue) shared.set(l.issue, { after: x.after, before: x.before })
    }
  }
  for (const t of all.values()) {
    if (t.kind !== 'feedback') continue
    t.lines.forEach((l, k) => {
      const s = l.issue ? shared.get(l.issue) : undefined
      if (!s || !sameBody(l.body, s.after)) return
      t.lines[k] = { ...l, body: copyBody(s.before) }
      t.changed = true
    })
  }
  return recordWriteOps(r, all.values())
}
