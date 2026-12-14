/**
 * 只读显示的一段纯文字里的各处引用:特征定义、框的 note(规格 `.scratch/feature-unification/spec.md` 第 2 节五种文字那张
 * 表的后两行、第 4 节末、agent 默认 D11、D35)。纯函数,不碰网络和界面。
 *
 * - 两种文字都不能主动引用,里面只有自动匹配(和特征现在的名字一字不差的字);认法是 annotate/mentions.ts 的 mentions,
 *   和会话那边(后端 path2_web/annotation/mentions.py)同一条规则。
 * - 特征定义:不认它自己的名字(owner);能逐处退出,退出存在定义的字之外——特征上的 definition_exits(写法见
 *   annotate/model.ts 的 NoteExit,对到字上用 annotate/exits.ts 的 exitSpans,后端 store.text_marks 同一种摊法);
 *   定义的字一个不动。
 * - 框的 note:只算提到,没有逐处退出(D11),所以只切出自动匹配。
 *
 * 位置一律是 JS 下标(UTF-16),页面拿它切字;认引用的规则按字数算,这里来回换算。
 */
import { exitSpans, exitsToggled, toCodePoints, type Span } from './exits'
import { mentions, trimName, utf16Offsets, type MentionKind } from './mentions'
import type { AnnFeature, NoteExit } from './model'

/**
 * 一段:普通字(text)、自动匹配上的特征名(auto_matched)、退出(exit);连起来就是整段字。s、e 是它在整段字里的位置
 * (JS 下标);name 是它指的特征现在的名字(同名的几条取第一条;退出的字对不上任何特征时为 null);defined 是那个特征
 * 写没写定义(画实线还是虚线,同原话编辑器)。
 */
export interface TextSeg {
  text: string; kind: 'text' | 'auto_matched' | 'exit'; s: number; e: number; name: string | null; defined: boolean
}

/** 一段纯文字切成的各段(见 TextSeg):kind 是记录种类;owner 是特征定义的主人;exits 是退出的各处(JS 下标)。 */
function textSegs(text: string, kind: MentionKind, features: readonly AnnFeature[],
                  opts: { owner?: string; exits?: readonly Span[] } = {}): TextSeg[] {
  const u = utf16Offsets(text)
  const byId = new Map(features.map(f => [f.id, f]))
  const out: TextSeg[] = []
  let at = 0
  const plain = (to: number) => {
    if (to > at) out.push({ text: text.slice(at, to), kind: 'text', s: at, e: to, name: null, defined: false })
  }
  for (const m of mentions(text, kind, features, { owner: opts.owner, exits: toCodePoints(text, opts.exits ?? []) })) {
    const s = u[m.s], e = u[m.e]
    plain(s)
    const fs = m.fids.map(id => byId.get(id)).filter((f): f is AnnFeature => !!f)
    out.push({ text: text.slice(s, e), kind: m.state === 'exited' ? 'exit' : 'auto_matched', s, e,
               name: fs.length ? trimName(fs[0].name) : null, defined: fs.some(f => !!f.definition?.trim()) })
    at = e
  }
  plain(text.length)
  return out
}

/** 一个特征的定义切成的各段:别的特征的名字是自动匹配,它自己的名字不认;definition_exits 里的各处是退出。 */
export function definitionSegs(f: AnnFeature, features: readonly AnnFeature[]): TextSeg[] {
  const text = f.definition ?? ''
  return textSegs(text, 'feature_definition', features, { owner: f.id, exits: exitSpans(text, f.definition_exits) })
}

/** 框的 note 切成的各段:只有自动匹配(只算提到,不提供退出)。 */
export function boxNoteSegs(note: string, features: readonly AnnFeature[]): TextSeg[] {
  return textSegs(note, 'box_note', features)
}

/**
 * 在特征定义的只读显示上点了一段之后的 definition_exits:点的是退出就恢复,点的是自动匹配上的字就退出这一处(annotate/
 * exits.ts 的 exitsToggled);别的项原样留着。
 */
export function definitionExitsToggled(f: AnnFeature, seg: Pick<TextSeg, 'kind' | 's' | 'e'>): NoteExit[] {
  return exitsToggled(f.definition ?? '', f.definition_exits, seg)
}
