// 改名时开着的草稿跟着换(src/annotate/draftRename.ts;规格 `.scratch/feature-edit-complete/spec.md` 第一节 D2～D6):
// - 草稿里换哪几处:主动引用它的字(现在的名字、照名字历史认到它的旧名)换成新名字;没标的同样的字、退出的字、别的特征
//   现在叫着的字、这份草稿里选了另起新特征的旧名(fresh)不动;
// - 和来处(打开已存的那一行、整行挑来的那一条)一字不差的行照存下那一行改后的样子换(连先标上的也一样),来处一并换;
// - 撤销:还是改后样子的行换回;用户改过的行按原子换回(写着新名字的原子换回原来的名字),别的字不动;
// - 还没有特征记录的说法:只换没接上特征的主动引用(或 fresh 里的),fresh 里的名字拿掉;能不能改的几种原因;
// - 改名前报的数:各份草稿里主动引用它的处数,按种类分;
// - 光标:只是原子里的字换了时,改之前的光标位置 → 改之后的;别的改动不给。
import { describe, it, expect } from 'vitest'
import { bodyOf } from '../src/annotate/atomText'
import {
  caretMap, draftCounts, draftWordsOf, renameDraft, renameUnrecordedDraft, revertDraft, unrecordedIn, unrecordedOff, unrecordedProblem,
  type DraftText,
} from '../src/annotate/draftRename'
import { fromStored, type DraftLine } from '../src/annotate/draftLines'
import { renameRecord } from '../src/annotate/featureRename'
import { linesNote, type AnnFeedback, type AnnLine, type AnnRead } from '../src/annotate/model'

const W = 'w-pc-1'
const fb = (id: string, lines: AnnLine[]): AnnFeedback =>
  ({ id, pattern: 'W底', app_id: 'a', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
     source: 'picked', note: linesNote(lines), lines }) as AnnFeedback

/** 特征「稳定」(以前叫「平稳」)、「底部稳定」;f-pc-1 两行:「没有真的{稳定}」(和 f-pc-2 共享)与没标的「价格稳定了」。 */
function read(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: W, name: '稳定' }, { id: 'w-pc-3', name: '底部稳定' }],
      patterns: [{ name: 'W底' }],
      charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [
        fb('f-pc-1', [{ body: ['没有真的', { atom: '稳定' }], issue: 'i-1' }, { body: ['价格稳定了'] }]),
        fb('f-pc-2', [{ body: ['没有真的', { atom: '稳定' }], issue: 'i-1' }]),
      ] }],
    },
    name_history: { features: [{ id: W, former_names: ['平稳'] }], by_name: { 平稳: [W] } },
    conflicts: [], unsynced: [], violations: [], merges: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true },
    revs: { feature: {}, feedback: {}, sample: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

/** 一行草稿:字与原子(按字给出,依次在 text 里找第一个没用过的位置) */
function line(text: string, atoms: string[] = [], extra: Partial<DraftLine> = {}): DraftLine {
  let from = 0
  const spans = atoms.map((a) => { const s = text.indexOf(a, from); from = s + a.length; return { s, e: s + a.length } })
  return { text, nodes: [], ...(spans.length ? { atoms: spans } : {}), ...extra }
}
const texts = (ls: readonly DraftLine[]) => ls.map(l => bodyOf(l.text, l.atoms, l.exits))
const newDraft = (lines: DraftLine[], fresh?: string[]): DraftText =>
  ({ kind: 'feedback', record: null, lines, ...(fresh ? { fresh } : {}) })

describe('renameDraft', () => {
  it('主动引用它的字换成新名字(现名、旧名);没标的、退出的、别的特征的、fresh 里的旧名不动', () => {
    const r = read()
    const d = newDraft([
      line('又稳定了'),
      line('先稳定再平稳', ['稳定', '平稳']),
      line('底部稳定和稳定', ['底部稳定', '稳定']),
      { ...line('退出稳定', []), exits: [{ s: 2, e: 4 }] },
    ])
    const rec = renameRecord(r, W, '企稳', false)!
    const out = renameDraft(d, r, W, rec)
    expect(out.changed).toBe(true)
    expect(texts(out.lines)).toEqual([
      ['又稳定了'],
      ['先', { atom: '企稳' }, '再', { atom: '企稳' }],
      [{ atom: '底部稳定' }, '和', { atom: '企稳' }],
      ['退出', { exit: '稳定' }],
    ])
    expect(out.lines[0]).toBe(d.lines[0])                                       // 没变的行是原来的对象
    // fresh 里的旧名(选了另起新特征的「平稳」)不算这个特征
    const withFresh = newDraft([line('平稳', ['平稳'])], ['平稳'])
    expect(draftWordsOf(withFresh, r, W)).toEqual([])
    expect(renameDraft(withFresh, r, W, rec).changed).toBe(false)
  })

  it('和来处一字不差的行照存下那一行改后的样子换,来处一并换;用户改过的行只换主动引用,来处照样跟上', () => {
    const r = read()
    const stored = r.state.charts[0].feedback![0].lines!
    const lines = fromStored(stored)
    lines[1] = { ...lines[1], text: '价格稳定了吗' }                              // 第二行用户改过
    const d: DraftText = { kind: 'feedback', record: { kind: 'feedback', id: 'f-pc-1' }, lines }
    const rec = renameRecord(r, W, '企稳', true)!                                // 先把能标的标上:存下的「价格稳定了」也标上
    const out = renameDraft(d, r, W, rec)
    expect(texts(out.lines)).toEqual([['没有真的', { atom: '企稳' }], ['价格稳定了吗']])
    expect(out.lines.map(l => l.base?.body)).toEqual([['没有真的', { atom: '企稳' }], ['价格', { atom: '企稳' }, '了']])
    expect(out.lines[0].base?.issue).toBe('i-1')
    // 没改过的那一行带着先标上的一起照搬(共享的一行和别处一样)
    const same: DraftText = { ...d, lines: fromStored(stored) }
    expect(texts(renameDraft(same, r, W, rec).lines)).toEqual([['没有真的', { atom: '企稳' }], ['价格', { atom: '企稳' }, '了']])
  })

  it('整行挑来的一行:和挑来的那一条一样时照它改后的样子换,pick 里的原话跟上', () => {
    const r = read()
    const pick = { issue: 'i-1', from: 'f-pc-2', line: 0, share: true, nodes: [], body: ['没有真的', { atom: '稳定' }] as any }
    const d = newDraft([line('没有真的稳定', ['稳定'], { pick })])
    const out = renameDraft(d, r, W, renameRecord(r, W, '企稳', false)!)
    expect(texts(out.lines)).toEqual([['没有真的', { atom: '企稳' }]])
    expect(out.lines[0].pick?.body).toEqual(['没有真的', { atom: '企稳' }])
    expect(out.lines[0].pick?.issue).toBe('i-1')
  })
})

describe('revertDraft', () => {
  it('还是改后样子的行换回;改过的行按原子换回,别的字不动;来处换回', () => {
    const r = read()
    const rec = renameRecord(r, W, '企稳', false)!
    const d: DraftText = { kind: 'feedback', record: { kind: 'feedback', id: 'f-pc-1' }, lines: fromStored(r.state.charts[0].feedback![0].lines!) }
    const renamed = renameDraft(d, r, W, rec)
    // 改名之后:第一行没动;第二行加了一处新标的「企稳」、又打了字
    const after: DraftText = { ...d, lines: [renamed.lines[0], line('价格稳定了,又企稳', ['企稳'], { base: renamed.lines[1].base })] }
    const back = revertDraft(after, rec)
    expect(texts(back.lines)).toEqual([['没有真的', { atom: '稳定' }], ['价格稳定了,又', { atom: '稳定' }]])
    expect(back.lines[0].base?.body).toEqual(['没有真的', { atom: '稳定' }])
    expect(back.lines[1].base?.body).toEqual(['价格稳定了'])                      // 这一行没被改名改到:来处照旧
    // 新建的草稿(没有来处):写着新名字的原子换回,用户后来删掉的就没了
    const fresh = newDraft([line('先企稳再说', ['企稳']), line('企稳')])
    expect(texts(revertDraft(fresh, rec).lines)).toEqual([['先', { atom: '稳定' }, '再说'], ['企稳']])
  })
})

describe('还没有特征记录的说法', () => {
  it('只换没接上特征的主动引用(或 fresh 里的),fresh 里的名字拿掉;能不能改的几种原因', () => {
    const r = read()
    const d = newDraft([line('新说法和稳定', ['新说法', '稳定']), line('平稳', ['平稳'])], ['平稳'])
    expect(unrecordedIn(d, r, '新说法')).toBe(1)
    expect(unrecordedIn(d, r, '平稳')).toBe(1)                                   // 旧名但选了另起新特征
    expect(unrecordedIn(newDraft([line('平稳', ['平稳'])]), r, '平稳')).toBe(0)  // 没选:照名字历史认到稳定
    const out = renameUnrecordedDraft(d, r, '新说法', '新说法2')
    expect(texts(out.lines)).toEqual([[{ atom: '新说法2' }, '和', { atom: '稳定' }], [{ atom: '平稳' }]])
    const f = renameUnrecordedDraft(d, r, '平稳', '平台')
    expect(texts(f.lines)[1]).toEqual([{ atom: '平台' }])
    expect(f.fresh).toEqual([])
    expect(unrecordedProblem(r, [d], '新说法', '  ', false)).toBe('empty')
    expect(unrecordedProblem(r, [d], '新说法', '新说法 ', false)).toBe('same')
    expect(unrecordedProblem(r, [d], '稳定', '企稳', false)).toBe('recorded')
    expect(unrecordedProblem(r, [d], '新说法', '新说法2', true)).toBe('stored')
    expect(unrecordedProblem(r, [d], '没写过', '新的', false)).toBe('absent')
    expect(unrecordedProblem(r, [d], '新说法', '稳定', false)).toBeNull()      // 改成已有特征的名字:可以,就算到它上面
    // 不看新名字就知道的(改名按钮灰不灰):同上面的 recorded、stored、absent,能改为 null
    expect(unrecordedOff(r, [d], '稳定', false)).toBe('recorded')
    expect(unrecordedOff(r, [d], '新说法', true)).toBe('stored')
    expect(unrecordedOff(r, [d], '没写过', false)).toBe('absent')
    expect(unrecordedOff(r, [d], '新说法', false)).toBeNull()
  })
})

describe('draftCounts', () => {
  it('各份草稿里主动引用它的处数,按种类分;没标的另数,和来处一字不差的行能先标上', () => {
    const r = read()
    const ds: DraftText[] = [
      newDraft([line('稳定和平稳', ['稳定', '平稳']), line('稳定')]),
      { kind: 'sample', record: { kind: 'sample', id: 's-1' }, lines: [line('稳定', ['稳定'])] },
      { kind: 'pattern_definition', record: { kind: 'pattern', id: 'W底' }, lines: [line('不稳定', [])] },
    ]
    expect(draftCounts(ds, r, W)).toEqual({ feedback: 2, samples: 1, pattern_definition: 0, unmarked: 2, markable: 0 })
    // 和来处一字不差的行:没标的能先标上,按下先标上时算进对应那一项;用户改过的行里没标的只算 unmarked
    const lines = fromStored(r.state.charts[0].feedback![0].lines!)
    const same: DraftText = { kind: 'feedback', record: { kind: 'feedback', id: 'f-pc-1' }, lines }
    expect(draftCounts([same], r, W)).toEqual({ feedback: 1, samples: 0, pattern_definition: 0, unmarked: 1, markable: 1 })
    expect(draftCounts([same], r, W, true)).toEqual({ feedback: 2, samples: 0, pattern_definition: 0, unmarked: 0, markable: 1 })
    const edited: DraftText = { ...same, lines: [lines[0], { ...lines[1], text: '价格稳定了吗' }] }
    expect(draftCounts([edited], r, W, true)).toEqual({ feedback: 1, samples: 0, pattern_definition: 0, unmarked: 1, markable: 0 })
  })
})

describe('caretMap', () => {
  it('只是原子里的字换了:普通字里的照段内位置,原子两头落在同一头;别的改动为 null', () => {
    const prev = line('先稳定再平稳了', ['稳定', '平稳'])
    const next = line('先企稳了吧再企稳了吧了', ['企稳了吧', '企稳了吧'])
    const m = caretMap(prev, next)!
    expect([0, 1, 3, 4, 6, 7].map(m)).toEqual([0, 1, 5, 6, 10, 11])
    expect(caretMap(prev, line('先稳定再平稳了!', ['稳定', '平稳']))).toBeNull()
    expect(caretMap(prev, line('先稳定再平稳了', ['稳定']))).toBeNull()
    expect(caretMap(line('abc'), line('abc'))!(2)).toBe(2)
  })
})
