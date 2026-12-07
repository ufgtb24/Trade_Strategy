// 一个原子在所有地方一起退回普通文字(src/annotate/atomToText.ts;原子反馈 spec 第 7 节侧栏 feedback 页的 all to text):
// - 用到它的各处分五类(当前 pattern 的反馈、样本、别的 pattern 的反馈、pattern 定义、盲看标记),一处 = 一条记录;
// - 一个特征的主动引用写着几种字(现在的名字、旧名)时,几种字一起算、一起退回;
// - 退回这一批:用户自己挑的反馈(不分 pattern)与样本里的这个原子都换成普通文字,相邻字串并成一个,note 不变,行首、
//   共享标识、其余键不动;共享同一行的各处改完仍一样;盲看标记、别的原子、旧形状的反馈不碰;pattern 定义里的同样退回,
//   纯文字不变,最后一处原子、退出没了就不带 definition_lines(票 17);
// - 撤销:只换回现在还是退回后那样的行,之后改过的行、删掉的记录不动;换回的共享行,之后又挑来共享它的别处一起换回。
// 特征改名(同样这几处换字)另见 annotate.feature-rename.spec.ts。
// 套用 model.ts 的乐观重放(applyOps)核对写出去的值;后端的校验在 e2e/feedback-atom-to-text.spec.ts 里真存一遍。
import { describe, it, expect } from 'vitest'
import { atomPlaces, toTextOps, toTextRecord, undoToTextOps } from '../src/annotate/atomToText'
import {
  applyOps, linesNote, type AnnFeedback, type AnnLine, type AnnOp, type AnnRead, type AnnSample,
} from '../src/annotate/model'

const X = '持续阴跌'
const BLOCK = { node: 'step', seen: [['2025-01-06', '2025-01-08']] as [string, string][], ver: 'v1' }

function fb(id: string, pattern: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback {
  return { id, pattern, app_id: 'new_step', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
           source: 'picked', note: linesNote(lines), lines, ...extra }
}
function smp(id: string, lines: AnnLine[], judgment: 'pos' | 'neg' = 'pos'): AnnSample {
  return { id, date: '2025-02-03', pattern: 'W底', judgment, members: [], note: linesNote(lines), lines }
}

/** 预置:当前 pattern W底 两条反馈(第一行共享 i-1)、一条只用别的原子的、一条旧形状;一个正样本、一个负样本;
 *  别的 pattern 一条;盲看标记一条。 */
function read(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'W底' }, { name: '其它' }],
      charts: [
        { symbol: 'AAA', boxes: [], samples: [smp('s-pc-1', [{ body: ['回踩', { atom: X }] }])],
          feedback: [
            fb('f-pc-1', 'W底', [{ body: [{ atom: X }, '后又', { atom: '缩量' }], nodes: [BLOCK], issue: 'i-1' },
                                 { body: ['别的', { atom: X }] }]),
            fb('f-pc-2', 'W底', [{ body: ['b'] }]),
            { id: 'f-pc-3', pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06',
              target: 'point', source: 'picked', note: X, nodes: ['step'] },
            fb('f-pc-9', 'W底', [{ body: [X] }], { source: 'random', answer: 'neg' }),
          ] },
        { symbol: 'BBB', boxes: [], samples: [smp('s-pc-2', [{ body: [{ atom: '缩量' }] }], 'neg'),
                                              smp('s-pc-3', [{ body: [{ atom: X }] }], 'neg')],
          feedback: [
            fb('f-pc-4', 'W底', [{ body: [{ atom: X }, '后又', { atom: '缩量' }], issue: 'i-1' }]),
            fb('f-pc-5', '其它', [{ body: [{ atom: X }] }]),
            fb('f-pc-6', 'W底', [{ body: [{ atom: X }] }], { source: 'random', answer: 'neg' }),
          ] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feedback: { 'f-pc-1': 'r1', 'f-pc-4': 'r4', 'f-pc-5': 'r5' }, sample: { 's-pc-1': 'r6', 's-pc-3': 'r7' } },
    next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

const allFb = (r: AnnRead) => r.state.charts.flatMap(c => c.feedback ?? [])
const fbOf = (r: AnnRead, id: string) => allFb(r).find(f => f.id === id)!
const smpOf = (r: AnnRead, id: string) => r.state.charts.flatMap(c => c.samples).find(s => s.id === id)!

describe('用到它的各处', () => {
  it('分五类,一处 = 一条记录;旧形状的反馈没有原子不算', () => {
    expect(atomPlaces(read().state, [X], 'W底')).toEqual({
      group: ['f-pc-1', 'f-pc-4'], samples: ['s-pc-1', 's-pc-3'], other: ['f-pc-5'], patterns: [], blind: ['f-pc-6'],
    })
    // f-pc-9 的盲看标记里 X 是普通字,不算
    expect(atomPlaces(read().state, ['缩量'], 'W底'))
      .toEqual({ group: ['f-pc-1', 'f-pc-4'], samples: ['s-pc-2'], other: [], patterns: [], blind: [] })
  })
  it('当前 pattern 为 unsorted 时用户自己挑的反馈都算别的 pattern', () => {
    expect(atomPlaces(read().state, [X], null).other).toEqual(['f-pc-1', 'f-pc-4', 'f-pc-5'])
  })
})

describe('退回这一批', () => {
  it('反馈(不分 pattern)与样本里的这个原子都退回,字串并成一个;note、行首、共享标识不变;盲看标记不动', () => {
    const r = read()
    const ops = toTextOps(r, [X])
    expect(ops.map(o => `${o.kind}:${o.id}:${o.base}`)).toEqual([
      'feedback:f-pc-1:r1', 'sample:s-pc-1:r6', 'feedback:f-pc-4:r4', 'feedback:f-pc-5:r5', 'sample:s-pc-3:r7'])
    const after = applyOps(r, ops)
    const f1 = fbOf(after, 'f-pc-1')
    expect(f1.lines).toEqual([{ body: [`${X}后又`, { atom: '缩量' }], nodes: [BLOCK], issue: 'i-1' }, { body: [`别的${X}`] }])
    expect(f1.note).toBe(fbOf(r, 'f-pc-1').note)
    expect(fbOf(after, 'f-pc-4').lines![0].body).toEqual(f1.lines![0].body)       // 共享的一行改完仍一样
    expect(fbOf(after, 'f-pc-4').lines![0].issue).toBe('i-1')
    expect(fbOf(after, 'f-pc-5').lines).toEqual([{ body: [X] }])
    expect(smpOf(after, 's-pc-1').lines).toEqual([{ body: [`回踩${X}`] }])
    expect(smpOf(after, 's-pc-1').note).toBe(`回踩${X}`)
    expect(smpOf(after, 's-pc-3').lines).toEqual([{ body: [X] }])
    expect(fbOf(after, 'f-pc-6')).toEqual(fbOf(r, 'f-pc-6'))                      // 盲看标记照原样
    expect(atomPlaces(after.state, [X], 'W底')).toEqual({ group: [], samples: [], other: [], patterns: [], blind: ['f-pc-6'] })
    expect(toTextOps(after, [X])).toEqual([])                                       // 再退一次没什么可改
  })
  it('记下改了哪几条记录的哪几行、改前改后', () => {
    const rec = toTextRecord(read().state, X)
    expect(rec.atom).toBe(X)
    expect(rec.places.map(p => `${p.kind}:${p.id}:${p.lines.map(l => l.k).join(',')}`))
      .toEqual(['feedback:f-pc-1:0,1', 'sample:s-pc-1:0', 'feedback:f-pc-4:0', 'feedback:f-pc-5:0', 'sample:s-pc-3:0'])
    expect(rec.places[0].lines[1]).toEqual({ k: 1, before: ['别的', { atom: X }], after: [`别的${X}`] })
    expect(toTextRecord(read().state, '没用过').places).toEqual([])
  })
  it('一组字(一个特征现在的名字和旧名)一起退回:同一行里两个字的原子都退,撤销换回原样;记下的名字是给的那个', () => {
    const r = read()
    const rec = toTextRecord(r.state, '新名', [X, '缩量'])
    expect(rec.atom).toBe('新名')
    expect(rec.places[0].lines[0]).toEqual({ k: 0, before: [{ atom: X }, '后又', { atom: '缩量' }], after: [`${X}后又缩量`] })
    expect(atomPlaces(r.state, [X, '缩量'], 'W底'))
      .toEqual({ group: ['f-pc-1', 'f-pc-4'], samples: ['s-pc-1', 's-pc-2', 's-pc-3'], other: ['f-pc-5'], patterns: [],
                 blind: ['f-pc-6'] })
    const after = applyOps(r, toTextOps(r, [X, '缩量']))
    expect(fbOf(after, 'f-pc-4').lines![0].body).toEqual([`${X}后又缩量`])
    expect(atomPlaces(after.state, [X, '缩量'], 'W底')).toEqual({ group: [], samples: [], other: [], patterns: [], blind: ['f-pc-6'] })
    const back = applyOps(after, undoToTextOps(after, rec))
    expect(JSON.stringify(back.state)).toBe(JSON.stringify(r.state))
  })
})

describe('pattern 定义(票 17)', () => {
  /** W底 的定义两行,第一行 {X} 与 {缩量},第二行一处退出;「其它」的定义只有 {X};「空」没写定义 */
  function withDefs(): AnnRead {
    const r = read()
    r.state.patterns = [
      { name: 'W底', definition: `底部${X}后缩量\n不是放量`,
        definition_lines: [{ body: ['底部', { atom: X }, '后', { atom: '缩量' }] }, { body: ['不是', { exit: '放量' }] }] },
      { name: '其它', definition: `要${X}`, flags: [{ feature: 'w-pc-1', mapping_row: 2 }],
        definition_lines: [{ body: ['要', { atom: X }] }] },
      { name: '空' },
    ]
    r.revs.pattern = { W底: 'rp1', 其它: 'rp2' }
    return r
  }
  it('用到它的 pattern 定义单列一类(一个定义算一处)', () => {
    expect(atomPlaces(withDefs().state, [X], 'W底').patterns).toEqual(['W底', '其它'])
    expect(atomPlaces(withDefs().state, ['缩量'], 'W底').patterns).toEqual(['W底'])
  })
  it('退回:定义里的原子换成普通的字、纯文字一字不变;最后一处标记没了就不带 definition_lines;其余键照旧;撤销逐字换回', () => {
    const r = withDefs()
    const rec = toTextRecord(r.state, X)
    expect(rec.places.filter(p => p.kind === 'pattern').map(p => p.id)).toEqual(['W底', '其它'])
    const ops = toTextOps(r, [X]).filter(o => o.kind === 'pattern')
    expect(ops).toEqual([
      { kind: 'pattern', id: 'W底', base: 'rp1', value: { name: 'W底', definition: `底部${X}后缩量\n不是放量`,
        definition_lines: [{ body: [`底部${X}后`, { atom: '缩量' }] }, { body: ['不是', { exit: '放量' }] }] } },
      { kind: 'pattern', id: '其它', base: 'rp2',
        value: { name: '其它', definition: `要${X}`, flags: [{ feature: 'w-pc-1', mapping_row: 2 }] } },
    ])
    const after = applyOps(r, toTextOps(r, [X]))
    expect(after.state.patterns[1]).toEqual({ name: '其它', definition: `要${X}`, flags: [{ feature: 'w-pc-1', mapping_row: 2 }] })
    expect(after.state.patterns[2]).toEqual({ name: '空' })
    const back = applyOps(after, undoToTextOps(after, rec))
    expect(back.state.patterns).toEqual(r.state.patterns)
  })
  it('定义里有回车符的 pattern 不碰(带不了引用)', () => {
    const r = withDefs()
    r.state.patterns.push({ name: '回车', definition: `a\r\n${X}` })
    expect(toTextOps(r, [X]).some(o => o.id === '回车')).toBe(false)
  })
})

describe('撤销', () => {
  const rewrite = (r: AnnRead, id: string, lines: AnnLine[]): AnnRead => {
    const f = fbOf(r, id)
    const symbol = r.state.charts.find(c => (c.feedback ?? []).includes(f))!.symbol
    return applyOps(r, [{ kind: 'feedback', id, base: null, value: { ...f, symbol, lines, note: linesNote(lines) } }])
  }
  it('马上撤:各处换回原来的原话(逐条和退回之前一样)', () => {
    const r = read()
    const rec = toTextRecord(r.state, X)
    const after = applyOps(r, toTextOps(r, [X]))
    const back = applyOps(after, undoToTextOps(after, rec))
    expect(JSON.stringify(back.state)).toBe(JSON.stringify(r.state))
  })
  it('之后改过的行、删掉的记录不动;别的行照样换回', () => {
    const r = read()
    const rec = toTextRecord(r.state, X)
    let after = applyOps(r, toTextOps(r, [X]))
    // f-pc-1 第二行之后又改了字;f-pc-5 删掉了
    after = rewrite(after, 'f-pc-1', [fbOf(after, 'f-pc-1').lines![0], { body: ['改过了'] }])
    after = applyOps(after, [{ kind: 'feedback', id: 'f-pc-5', base: null, value: null }])
    const ops = undoToTextOps(after, rec)
    expect(ops.map(o => o.id)).toEqual(['f-pc-1', 's-pc-1', 'f-pc-4', 's-pc-3'])
    const back = applyOps(after, ops)
    expect(fbOf(back, 'f-pc-1').lines!.map(l => l.body)).toEqual([[{ atom: X }, '后又', { atom: '缩量' }], ['改过了']])
    expect(fbOf(back, 'f-pc-1').note).toBe(`${X}后又缩量\n改过了`)
  })
  it('换回的共享行:之后又挑来共享它的别处一起换回(否则各处不一样、整批被拒)', () => {
    const r = read()
    const rec = toTextRecord(r.state, X)
    let after = applyOps(r, toTextOps(r, [X]))
    const joined = fbOf(after, 'f-pc-1').lines![0]
    after = rewrite(after, 'f-pc-2', [{ body: joined.body, issue: 'i-1' }])        // 退回之后 f-pc-2 挑来共享 i-1
    const ops: AnnOp[] = undoToTextOps(after, rec)
    const back = applyOps(after, ops)
    const bodies = allFb(back).flatMap(f => (f.lines ?? []).filter(l => l.issue === 'i-1').map(l => JSON.stringify(l.body)))
    expect(bodies.length).toBe(3)
    expect(new Set(bodies)).toEqual(new Set([JSON.stringify([{ atom: X }, '后又', { atom: '缩量' }])]))
  })
})
