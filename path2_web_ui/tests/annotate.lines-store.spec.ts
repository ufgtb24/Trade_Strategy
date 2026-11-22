// 新写法的乐观重放与存回格式(annotate/model.ts):
// - 一份固定的例子标注(tests/path2_web/fixtures/annotation_lines_v1,标注存储的批次文件:带 lines 的反馈、正样本、
//   盲看标记,共享的一行,各种切法记录,删掉的反馈留下的切法记录,只有切法记录的股票)套到空状态上,结果和后端
//   重放出的 expected.json 逐键(连键的先后)相同——后端那一半在 tests/path2_web/test_annotation_store.py;
// - 例子里每条带 lines 的记录,前端按 lines 派生的 note / nodes 等于存下的(后端保存时按同一规则重算比对);
// - xxxValue 写出的值往返一致:状态里的对象再写回去,和文件里的值逐键相同;
// - 切法记录的编号字母 c 让 next_seq 前进;删光了就不出 annotated_cuts 键;cutSpan / sameCut 照身份规矩。
import { describe, it, expect } from 'vitest'
import { readdirSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import {
  applyOps, cutSpan, cutValue, feedbackValue, findCut, linesNodes, linesNote, newId, sameCut, sampleValue,
  type AnnCut, type AnnOp, type AnnRead,
} from '../src/annotate/model'

const DIR = resolve(__dirname, '../../tests/path2_web/fixtures/annotation_lines_v1')

function emptyRead(): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [], charts: [] },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: {}, next_seq: 1, ignored_files: [],
    membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  }
}

const batches: AnnOp[][] = readdirSync(resolve(DIR, 'batches')).sort()
  .map(f => JSON.parse(readFileSync(resolve(DIR, 'batches', f), 'utf8')).ops)
const expected = JSON.parse(readFileSync(resolve(DIR, 'expected.json'), 'utf8'))

function replayed(): AnnRead {
  let r = emptyRead()
  for (const ops of batches) r = applyOps(r, ops)
  return r
}

describe('乐观重放与后端重放同一批的结果逐键相同', () => {
  it('例子标注套到空状态上 = 后端 expected.json(连键的先后)', () => {
    const r = replayed()
    expect(JSON.stringify(r.state)).toBe(JSON.stringify(expected.state))
    expect(r.next_seq).toBe(expected.next_seq)
  })

  it('一批一批套、每批后都按 kind 分桶:切法记录不进 samples,只有切法记录的股票照样在 charts 里', () => {
    const r = replayed()
    const tsla = r.state.charts.find(c => c.symbol === 'TSLA')!
    expect(Object.keys(tsla)).toEqual(['symbol', 'boxes', 'samples', 'annotated_cuts'])
    expect(tsla.samples).toEqual([])
    expect(r.state.charts.find(c => c.symbol === 'MSFT')).not.toHaveProperty('annotated_cuts')
  })
})

describe('lines 派生 note / nodes:和存下的(后端按同一规则核过)一致', () => {
  const fixtures = expected.state.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples])
    .filter((x: any) => x.lines)
  it('例子里每条带 lines 的记录', () => {
    expect(fixtures.length).toBeGreaterThanOrEqual(4)
    for (const x of fixtures) {
      expect(linesNote(x.lines)).toBe(x.note ?? '')
      if ('target' in x) expect(linesNodes(x.lines)).toEqual(x.nodes ?? [])
    }
  })

  it('不 trim、空行照样连上换行;原子只取它的字;生僻字、emoji 不靠偏移', () => {
    const lines = [{ body: ['阶跃', { atom: '放量不够' }] }, { body: [{ atom: '𠀀字' }, '🙂'] }, { body: [] }]
    expect(linesNote(lines)).toBe('阶跃放量不够\n𠀀字🙂\n')
    expect(linesNodes([
      { body: [], nodes: [{ node: 'step', seen: [], ver: 'v' }, { node: 'plateau', seen: [], ver: 'v' }] },
      { body: ['x'], nodes: [{ node: 'plateau', seen: [], ver: 'v' }, { node: 'today', seen: [], ver: 'v' }] },
    ])).toEqual(['step', 'plateau', 'today'])
  })
})

describe('存回的格式往返一致', () => {
  it('状态里的反馈、正样本、切法记录经 xxxValue 写回 = 文件里的值(连键的先后)', () => {
    const stored = new Map<string, any>()
    for (const ops of batches) for (const op of ops) stored.set(op.id, op.value)
    const r = replayed()
    let n = 0
    for (const c of r.state.charts) {
      for (const f of c.feedback ?? []) { expect(JSON.stringify(feedbackValue(c.symbol, f))).toBe(JSON.stringify(stored.get(f.id))); n++ }
      for (const s of c.samples) { expect(JSON.stringify(sampleValue(c.symbol, s))).toBe(JSON.stringify(stored.get(s.id))); n++ }
      for (const x of c.annotated_cuts ?? []) { expect(JSON.stringify(cutValue(c.symbol, x))).toBe(JSON.stringify(stored.get(x.id))); n++ }
    }
    expect(n).toBe(11)
  })

  it('写出的值是拷贝:改写出的 lines 不动状态', () => {
    const r = replayed()
    const c = r.state.charts.find(x => x.symbol === 'MSFT')!
    const v = feedbackValue(c.symbol, c.feedback![0]) as any
    v.lines[0].body.push('多一句')
    v.lines[0].nodes[0].seen[0][0] = '2000-01-01'
    expect(c.feedback![0].lines![0].body).toHaveLength(3)
    expect(c.feedback![0].lines![0].nodes![0].seen[0][0]).toBe('2023-05-01')
  })
})

describe('切法记录的编号、增删与身份', () => {
  const cut = (id: string, extra: Partial<AnnCut> = {}): AnnCut => ({
    id, pattern: 'new_step', app_id: 'new_step', app_ver: 'v', node: 'step', seen: [['2024-02-26', '2024-02-27']], ...extra,
  })

  it('编号字母 c 让 next_seq 前进;删光了就不出 annotated_cuts 键,只有它的股票随之拿掉', () => {
    expect(newId('c', 'pc', 7)).toBe('c-pc-7')
    let r = applyOps(emptyRead(), [{ kind: 'annotated_cut', id: 'c-pc-7', base: null,
                                     value: cutValue('AAA', cut('c-pc-7', { start: '2024-02-23' })) }])
    expect(r.next_seq).toBe(8)
    expect(findCut(r.state, 'c-pc-7')?.chart.symbol).toBe('AAA')
    r = applyOps(r, [{ kind: 'annotated_cut', id: 'c-pc-7', base: 'x', value: null }])
    expect(r.state.charts).toEqual([])
  })

  it('用户那段:动过的头取用户的、没动的取见到的段外包络;否认取见到的段;补认取自己的日期或没有段', () => {
    const family: [string, string][] = [['2024-01-02', '2024-01-10'], ['2024-01-02', '2024-01-12']]
    expect(cutSpan(cut('c', { seen: family, end: '2024-01-15' }))).toEqual(['2024-01-02', '2024-01-15'])
    expect(cutSpan(cut('c', { seen: family }))).toEqual(['2024-01-02', '2024-01-12'])
    expect(cutSpan(cut('c', { deny: true }))).toEqual(['2024-02-26', '2024-02-27'])
    expect(cutSpan(cut('c', { seen: [], add: true }))).toBeNull()
    expect(cutSpan(cut('c', { seen: [], add: true, start: '2024-03-20', end: '2024-03-22' }))).toEqual(['2024-03-20', '2024-03-22'])
  })

  it('同一份:同 app、同 node、共用一根 K 线;挨着、别的 node / app、没有段的补认都不算', () => {
    const a = cut('a', { start: '2024-02-23' })
    expect(sameCut(a, cut('b', { deny: true }))).toBe(true)
    expect(sameCut(a, cut('b', { seen: [], add: true, start: '2024-02-20', end: '2024-02-23' }))).toBe(true)
    expect(sameCut(a, cut('b', { seen: [['2024-02-28', '2024-03-01']], end: '2024-03-04' }))).toBe(false)
    expect(sameCut(a, cut('b', { node: 'plateau', deny: true }))).toBe(false)
    expect(sameCut(a, cut('b', { app_id: 'bb_v1', deny: true }))).toBe(false)
    expect(sameCut(a, cut('b', { app_ver: 'other', deny: true }))).toBe(true)
    expect(sameCut(a, cut('b', { seen: [], add: true }))).toBe(false)
  })
})
