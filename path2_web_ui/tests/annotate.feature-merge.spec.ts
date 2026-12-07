// 特征合并带上主动引用(src/annotate/featureMerge.ts;规格 `.scratch/feature-unification/spec.md` 第 6 节「改成已有的名字就是
// 合并」,第 13 节「把『连续阴线』改名成已有的『持续阴跌』」「盲看标记里写着{连续阴线},之后并进」两行,D13、D17):
// - 预览两边的数:框、属性、主动引用(一处 = 一条记录;盲看标记里的、写着旧名的也算),被并的那边盲看标记里的单独数;
// - 合并这一批:框改指留下的;能改的记录里主动引用被并那个的字(现在的名字、照名字历史认到它的旧名)换成留下那个的名字,
//   引用外面的字、没标的同样的字、退出的、盲看标记逐字不变;共享的一行各处一起换;note 重连;删掉被并的,留下的定义不动;
// - 合并后写着被并名字的盲看标记显示没接上(名字历史不收被删特征叫过的名字);
// - 拆回(当场的记录、读结果里后端认出的记录走同一个):特征连同定义用原编号放回,框改回,原话逐字换回;之后又改过的行不动;
//   被并的那个原来的名字已被别的特征叫着时不拆;
// - 读结果里的合并(后端带 texts):换出改了的那几行(反馈、样本与 pattern 定义的);
// - pattern 定义里主动引用被并那个的字同一批换成留下那个的名字,纯文字跟着变;拆回逐字恢复(票 17)。
// 套用 model.ts 的乐观重放(applyOps)核对写出去的值;后端认出「并进了谁」与拆回在 e2e/feature-merge.spec.ts 里真存一遍。
import { describe, it, expect } from 'vitest'
import { mergeOps, mergeRecordOf, mergeRecords, mergeSides, unmergeBlocked, unmergeOps } from '../src/annotate/featureMerge'
import { recordMentionLines } from '../src/annotate/exits'
import { mentions } from '../src/annotate/mentions'
import { applyOps, linesNote, type AnnFeedback, type AnnLine, type AnnRead, type AnnSample } from '../src/annotate/model'

const A = 'w-pc-1'   // 连续阴线(被并的;以前叫过「阴线」)
const B = 'w-pc-2'   // 持续阴跌(留下的)

function fb(id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback {
  return { id, pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
           source: 'picked', note: linesNote(lines), lines, ...extra }
}
function smp(id: string, lines: AnnLine[]): AnnSample {
  return { id, date: '2025-02-03', pattern: 'W底', judgment: 'pos', members: [], note: linesNote(lines), lines }
}

/**
 * 「连续阴线」有一个框、定义,f-pc-1 与 f-pc-2 共享一行「又是{连续阴线}」(f-pc-1 另有没标的「连续阴线」、退出的
 * 「连续阴线」),f-pc-3 写着旧名{阴线};样本 s-pc-1 里{连续阴线};盲看标记 f-pc-9 里{连续阴线}。
 * 「持续阴跌」有定义、一个框把「连续阴线」记成属性,f-pc-4 里{持续阴跌}。
 */
function read(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: A, name: '连续阴线', definition: '三根以上阴线' }, { id: B, name: '持续阴跌', definition: '一路往下' }],
      patterns: [{ name: 'W底' }],
      charts: [
        { symbol: 'AAA',
          boxes: [{ id: 'b-pc-1', feature: A, start: '2025-01-06', end: '2025-01-10' },
                  { id: 'b-pc-2', feature: B, start: '2025-01-13', end: '2025-01-17', attrs: { [A]: true } }],
          samples: [smp('s-pc-1', [{ body: ['回踩里', { atom: '连续阴线' }] }])],
          feedback: [
            fb('f-pc-1', [{ body: ['又是', { atom: '连续阴线' }], issue: 'i-1' },
                          { body: ['连续阴线没标'] },
                          { body: [{ exit: '连续阴线' }, '不算'] }]),
            fb('f-pc-3', [{ body: ['写的是', { atom: '阴线' }] }]),
            fb('f-pc-9', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg' }),
          ] },
        { symbol: 'BBB', boxes: [], samples: [],
          feedback: [fb('f-pc-2', [{ body: ['又是', { atom: '连续阴线' }], issue: 'i-1' }]),
                     fb('f-pc-4', [{ body: [{ atom: '持续阴跌' }] }])] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    name_history: { features: [{ id: A, former_names: ['阴线'] }], by_name: { 阴线: [A] } },
    revs: { feature: { [A]: 'r0', [B]: 'r0b' }, feedback: {}, sample: {}, box: {} },
    next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

const allFb = (r: AnnRead) => r.state.charts.flatMap(c => c.feedback ?? [])
const fbOf = (r: AnnRead, id: string) => allFb(r).find(f => f.id === id)!
const smpOf = (r: AnnRead, id: string) => r.state.charts.flatMap(c => c.samples).find(s => s.id === id)!
const boxOf = (r: AnnRead, id: string) => r.state.charts.flatMap(c => c.boxes).find(b => b.id === id)!
/** 合并后的读结果(名字历史照后端:被删的特征叫过的名字不进 by_name) */
function merged(r: AnnRead): AnnRead {
  const out = applyOps(r, mergeOps(r, A, B))
  out.name_history = { features: [{ id: A, former_names: ['阴线', '连续阴线'], deleted: true, survivor: B }], by_name: {} }
  return out
}

describe('预览两边的数', () => {
  it('框、属性、主动引用各几处;被并的那边盲看标记里的单独数', () => {
    expect(mergeSides(read(), A, B)).toEqual({
      from: { box: 1, attr: 1, marked: 5, blind: 1, pattern: 0 },      // f-pc-1、f-pc-2、f-pc-3(旧名)、f-pc-9(盲看)、s-pc-1
      into: { box: 1, attr: 0, marked: 1, blind: 0, pattern: 0 },
    })
  })
  it('pattern 定义里的主动引用单独数,不进 marked', () => {
    const r = read()
    r.state.patterns = [{ name: 'W底', definition: '右侧连续阴线', definition_lines: [{ body: ['右侧', { atom: '连续阴线' }] }] }]
    const s = mergeSides(r, A, B)
    expect([s.from.marked, s.from.pattern, s.into.pattern]).toEqual([5, 1, 0])
  })
})

describe('合并这一批', () => {
  it('框改指留下的;主动引用被并那个的字(含旧名)换成留下那个的名字;别的逐字不变;删掉被并的', () => {
    const r = read()
    const ops = mergeOps(r, A, B)
    expect(ops.map(o => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`)).toEqual([
      'box:b-pc-1:put', 'box:b-pc-2:put', 'feedback:f-pc-1:put', 'feedback:f-pc-3:put', 'sample:s-pc-1:put',
      'feedback:f-pc-2:put', 'feature:w-pc-1:del'])
    const out = applyOps(r, ops)
    expect(boxOf(out, 'b-pc-1').feature).toBe(B)
    expect(boxOf(out, 'b-pc-2').attrs).toEqual({ [B]: true })
    expect(fbOf(out, 'f-pc-1').lines).toEqual([
      { body: ['又是', { atom: '持续阴跌' }], issue: 'i-1' }, { body: ['连续阴线没标'] }, { body: [{ exit: '连续阴线' }, '不算'] }])
    expect(fbOf(out, 'f-pc-1').note).toBe('又是持续阴跌\n连续阴线没标\n连续阴线不算')
    expect(fbOf(out, 'f-pc-2').lines![0].body).toEqual(['又是', { atom: '持续阴跌' }])       // 共享的一行各处一起换
    expect(fbOf(out, 'f-pc-3').lines![0].body).toEqual(['写的是', { atom: '持续阴跌' }])     // 写着旧名的也换
    expect(smpOf(out, 's-pc-1').lines![0].body).toEqual(['回踩里', { atom: '持续阴跌' }])
    expect(fbOf(out, 'f-pc-9')).toEqual(fbOf(r, 'f-pc-9'))                                   // 盲看标记不动
    expect(out.state.features).toEqual([{ id: B, name: '持续阴跌', definition: '一路往下' }])  // 留下的定义不变
  })

  it('合并后盲看标记里写着被并名字的那一处没接上:不算任何特征', () => {
    const out = merged(read())
    const [m] = recordMentionLines(fbOf(out, 'f-pc-9')).flatMap(x => mentions(x.body, 'feedback', out.state.features,
      { exits: x.exits, history: out.name_history?.by_name }))
    expect([m.text, m.state, m.link, m.fids]).toEqual(['连续阴线', 'marked', 'unlinked', []])
  })

  it('同名的两条并掉:字不用换,只删一条', () => {
    const r = read()
    r.state.features.push({ id: 'w-upc-1', name: '连续阴线' })
    expect(mergeOps(r, 'w-upc-1', A).map(o => `${o.kind}:${o.id}`)).toEqual(['feature:w-upc-1'])
  })

  it('两个不都在、或是同一个时不写', () => {
    expect(mergeOps(read(), A, A)).toEqual([])
    expect(mergeOps(read(), A, 'w-pc-404')).toEqual([])
    expect(mergeRecordOf(read(), 'w-pc-404', B)).toBeNull()
  })
})

describe('pattern 定义(票 17)', () => {
  /** W底 的定义里 {连续阴线} 与没标的「连续阴线」;「其它」的定义写着旧名 {阴线} */
  function withDefs(): AnnRead {
    const r = read()
    r.state.patterns = [
      { name: 'W底', definition: '右侧连续阴线，不是连续阴线就算',
        definition_lines: [{ body: ['右侧', { atom: '连续阴线' }, '，不是连续阴线就算'] }] },
      { name: '其它', definition: '要阴线', definition_lines: [{ body: ['要', { atom: '阴线' }] }] },
    ]
    return r
  }
  it('一批里定义的主动引用(含旧名)换成留下那个的名字、纯文字跟着变;没标的同样的字不动', () => {
    const r = withDefs()
    const out = applyOps(r, mergeOps(r, A, B))
    expect(out.state.patterns).toEqual([
      { name: 'W底', definition: '右侧持续阴跌，不是连续阴线就算',
        definition_lines: [{ body: ['右侧', { atom: '持续阴跌' }, '，不是连续阴线就算'] }] },
      { name: '其它', definition: '要持续阴跌', definition_lines: [{ body: ['要', { atom: '持续阴跌' }] }] },
    ])
  })
  it('当场的记录拆回:定义逐字恢复', () => {
    const r = withDefs()
    const rec = mergeRecordOf(r, A, B)!
    expect(rec.places.filter(p => p.kind === 'pattern').map(p => p.id)).toEqual(['W底', '其它'])
    const m = applyOps(r, mergeOps(r, A, B))
    expect(applyOps(m, unmergeOps(m, rec)).state.patterns).toEqual(r.state.patterns)
  })
  it('读结果里的合并带着 pattern 的改前改后:换出改了的那几行,拆回逐字恢复', () => {
    const r = withDefs()
    const m = applyOps(r, mergeOps(r, A, B))
    m.merges = [{ ref: 'pc-1#6', machine: 'pc', ts: 't', feature: { id: A, name: '连续阴线', definition: '三根以上阴线' }, into: B,
                  boxes: [], texts: [{ kind: 'pattern', id: '其它', before: r.state.patterns[1], after: m.state.patterns[1] }] }]
    const [rec] = mergeRecords(m)
    expect(rec.places).toEqual([{ kind: 'pattern', id: '其它', lines: [
      { k: 0, before: ['要', { atom: '阴线' }], after: ['要', { atom: '持续阴跌' }] }] }])
    expect(applyOps(m, unmergeOps(m, rec)).state.patterns[1]).toEqual(r.state.patterns[1])
  })
})

describe('拆回', () => {
  it('当场的记录:特征连同定义放回、框改回、原话逐字换回(共享的一行一起换回)', () => {
    const r = read()
    const rec = mergeRecordOf(r, A, B)!
    expect([rec.box, rec.attr, rec.places.map(p => p.id)]).toEqual([1, 1, ['f-pc-1', 'f-pc-3', 's-pc-1', 'f-pc-2']])
    const m = merged(r)
    const back = applyOps(m, unmergeOps(m, rec))
    expect(back.state.features).toEqual([{ id: B, name: '持续阴跌', definition: '一路往下' },
                                         { id: A, name: '连续阴线', definition: '三根以上阴线' }])
    for (const id of ['f-pc-1', 'f-pc-2', 'f-pc-3', 'f-pc-9']) expect(fbOf(back, id)).toEqual(fbOf(r, id))
    expect(smpOf(back, 's-pc-1')).toEqual(smpOf(r, 's-pc-1'))
    expect(boxOf(back, 'b-pc-1')).toEqual(boxOf(r, 'b-pc-1'))
    expect(boxOf(back, 'b-pc-2')).toEqual(boxOf(r, 'b-pc-2'))
  })

  it('之后又改过的行不动;别的照样换回', () => {
    const r = read()
    const rec = mergeRecordOf(r, A, B)!
    const m = merged(r)
    const s = smpOf(m, 's-pc-1')                                         // 样本那一行之后又改过
    s.lines = [{ body: ['回踩里', { atom: '持续阴跌' }, '又改'] }]
    const back = applyOps(m, unmergeOps(m, rec))
    expect(smpOf(back, 's-pc-1').lines![0].body).toEqual(['回踩里', { atom: '持续阴跌' }, '又改'])
    expect(fbOf(back, 'f-pc-3').lines![0].body).toEqual(['写的是', { atom: '阴线' }])
  })

  it('被并的那个原来的名字已被别的特征叫着:不拆', () => {
    const r = read()
    const rec = mergeRecordOf(r, A, B)!
    const m = merged(r)
    m.state.features.push({ id: 'w-pc-30', name: '连续阴线' })
    expect(unmergeBlocked(m.state, rec)).toBe(true)
    expect(unmergeOps(m, rec)).toEqual([])
  })

  it('读结果里的合并(后端带 texts):换出改了的那几行,拆回同当场的记录', () => {
    const r = read()
    const m = merged(r)
    const pick = (x: AnnRead, id: string) => ({ ...fbOf(x, id), symbol: 'AAA' })
    m.merges = [{ ref: 'pc-1#6', machine: 'pc', ts: 't', feature: { id: A, name: '连续阴线', definition: '三根以上阴线' }, into: B,
                  boxes: [{ id: 'b-pc-1', before: { ...boxOf(r, 'b-pc-1'), symbol: 'AAA' }, after: { ...boxOf(m, 'b-pc-1'), symbol: 'AAA' } }],
                  texts: [{ kind: 'feedback', id: 'f-pc-1', before: pick(r, 'f-pc-1'), after: pick(m, 'f-pc-1') },
                          { kind: 'pattern', id: 'W底', before: { name: 'W底' }, after: { name: 'W底' } }] }]   // 没改字的不算
    const [rec] = mergeRecords(m)
    expect([rec.box, rec.attr]).toEqual([1, 0])
    expect(rec.places).toEqual([{ kind: 'feedback', id: 'f-pc-1', lines: [
      { k: 0, before: ['又是', { atom: '连续阴线' }], after: ['又是', { atom: '持续阴跌' }] }] }])
    const back = applyOps(m, unmergeOps(m, rec))
    expect(fbOf(back, 'f-pc-1')).toEqual(fbOf(r, 'f-pc-1'))
    expect(fbOf(back, 'f-pc-2')).toEqual(fbOf(r, 'f-pc-2'))             // 共享的那一行跟着换回
    expect(boxOf(back, 'b-pc-1')).toEqual(boxOf(r, 'b-pc-1'))
  })
})
