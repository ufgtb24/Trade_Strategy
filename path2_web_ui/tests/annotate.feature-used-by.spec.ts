// 空着的特征与特征页的分段(annotate/featureRecords.ts 的 usedBy、featureSegment、canDelete、mappedFeatures、
// nameTakenByOther;规格 `.scratch/feature-unification/spec.md` 第 5、8 节,票 11):
// - 用在哪看五样:框、属性、定义、主动引用(盲看标记里的、写着旧名照名字历史认上的也算,退出的不算)、对到 node(全部
//   app 的 mapping);五样都没有的空着、能删;各有一样的都删不了;
// - 自动匹配上的字不算用着;
// - mapping 还没读到、或有一个读不出时,说不清对没对到 node:空着的照样排在 empty 段,但删不了;
// - 分三段,每个特征恰好落一段,能删的只在 empty 段;
// - 撤销删除时名字已被别的特征用了就不放回。
import { describe, it, expect } from 'vitest'
import {
  canDelete, featureSegment, mappedFeatures, nameTakenByOther, usedBy, type UsedBy,
} from '../src/annotate/featureRecords'
import type { AnnFeature, AnnRead } from '../src/annotate/model'

const fb = (id: string, body: any[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join(''), lines: [{ body }], ...extra })

// 框:有框;属性:当过属性(false 也算);定义:有定义;阴跌:原话里主动引用;企稳:改名前叫稳定,只在盲看标记里写着旧名;
// 平台:只对到 node;放量:原话里只有自动匹配上的字;退了:主动引用退出了;空:什么都没有;空白定义:定义只有空白
const FEATURES: AnnFeature[] = [
  { id: 'w-pc-1', name: '框' }, { id: 'w-pc-2', name: '属性' }, { id: 'w-pc-3', name: '定义', definition: '一句释义' },
  { id: 'w-pc-4', name: '阴跌' }, { id: 'w-pc-5', name: '企稳' }, { id: 'w-pc-6', name: '平台' },
  { id: 'w-pc-7', name: '放量' }, { id: 'w-pc-8', name: '退了' }, { id: 'w-pc-9', name: '空' },
  { id: 'w-pc-10', name: '空白定义', definition: '  ' },
]

function read(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: structuredClone(FEATURES), patterns: [{ name: 'p' }],
      charts: [{
        symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-02', end: '2025-01-03' },
                { id: 'b-pc-2', feature: null, start: '2025-01-02', end: '2025-01-03', attrs: { 'w-pc-2': false } }],
        samples: [],
        feedback: [
          fb('f-pc-1', ['又', { atom: '阴跌' }, '放量']),
          fb('f-pc-2', [{ atom: '稳定' }], { source: 'random', answer: 'neg' }),
          fb('f-pc-3', ['已经', { exit: '退了', prior: 'atom' }]),
        ],
      }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    name_history: { features: [{ id: 'w-pc-5', former_names: ['稳定'] }], by_name: { 稳定: ['w-pc-5'] } },
    revs: { feature: {}, feedback: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  } as any
}
type Mapping = { app: string; features: Record<string, string>; problem: string | null }
const MAPPINGS: Mapping[] = [
  { app: 'zeta', features: { 'w-pc-6': 'plateau' }, problem: null },
  { app: 'alpha', features: { 'w-pc-6': 'step', 'w-pc-1': 'today' }, problem: 'node today is not in the dag' },
  { app: 'idle', features: {}, problem: null },
]
const byName = (uses: Map<string, UsedBy>, name: string) => uses.get(FEATURES.find(f => f.name === name)!.id)!

describe('mapping 里写了的特征', () => {
  it('全部 app 的 mapping 都算(带问题、但特征编号读出来了的照算;没写特征的照收);没读到为 null', () => {
    expect([...mappedFeatures(MAPPINGS)!].sort()).toEqual(['w-pc-1', 'w-pc-6'])
    expect(mappedFeatures(null)).toBeNull()
  })

  it('有一个 mapping 带着问题、一个特征编号都没读出来(文件读不出):说不清,为 null', () => {
    expect(mappedFeatures([...MAPPINGS, { app: 'broken', features: {}, problem: 'mapping.yaml cannot be read' }])).toBeNull()
  })
})

describe('用在哪、能不能删', () => {
  const uses = usedBy(read(), mappedFeatures(MAPPINGS))

  it('五样各有一例的都删不了,用在哪各自对', () => {
    expect(byName(uses, '框')).toMatchObject({ box: 1, attr: 0, definition: false, marked: 0, mapped: true })
    expect(byName(uses, '属性')).toMatchObject({ box: 0, attr: 1 })                     // 判 false 的属性也算当过属性
    expect(byName(uses, '定义')).toMatchObject({ definition: true })
    expect(byName(uses, '阴跌')).toMatchObject({ marked: 1 })
    expect(byName(uses, '企稳')).toMatchObject({ marked: 1 })                            // 盲看标记里写着旧名
    expect(byName(uses, '平台')).toMatchObject({ mapped: true })
    for (const n of ['框', '属性', '定义', '阴跌', '企稳', '平台']) expect(canDelete(byName(uses, n)), n).toBe(false)
  })

  it('空着的能删:什么都没有的、只有自动匹配上的字的、主动引用退出了的、定义只有空白的', () => {
    expect(byName(uses, '放量')).toEqual({ box: 0, attr: 0, definition: false, marked: 0, mapped: false })
    for (const n of ['空', '放量', '退了', '空白定义']) expect(canDelete(byName(uses, n)), n).toBe(true)
  })

  it('说不清对没对到 node:空着的照样排在 empty 段,但删不了;别的段照旧', () => {
    const u = usedBy(read(), null)
    expect(byName(u, '空').mapped).toBeNull()
    expect(featureSegment(byName(u, '空'))).toBe('empty')
    expect(canDelete(byName(u, '空'))).toBe(false)
    expect(featureSegment(byName(u, '平台'))).toBe('empty')                              // 说不清对没对到 node,先排在 empty
    expect(canDelete(byName(u, '平台'))).toBe(false)
    expect(featureSegment(byName(u, '阴跌'))).toBe('words')
  })
})

describe('特征页的分段', () => {
  it('有框或属性的 box_attr;没框和属性、但有主动引用、定义或对到 node 的 words;空着的 empty;能删的恰好是 empty 段', () => {
    const uses = usedBy(read(), mappedFeatures(MAPPINGS))
    const seg = Object.fromEntries(FEATURES.map(f => [f.name, featureSegment(uses.get(f.id)!)]))
    expect(seg).toEqual({
      框: 'box_attr', 属性: 'box_attr', 定义: 'words', 阴跌: 'words', 企稳: 'words', 平台: 'words',
      放量: 'empty', 退了: 'empty', 空: 'empty', 空白定义: 'empty',
    })
    for (const f of FEATURES) expect(canDelete(uses.get(f.id)!), f.name).toBe(seg[f.name] === 'empty')
  })

  it('既有框又有主动引用、定义的仍在 box_attr', () => {
    const r = read()
    r.state.charts[0].boxes.push({ id: 'b-pc-3', feature: 'w-pc-4', start: '2025-01-02', end: '2025-01-03' })
    expect(featureSegment(usedBy(r, new Set()).get('w-pc-4')!)).toBe('box_attr')
  })
})

describe('撤销删除时的同名', () => {
  it('别的特征现在叫这个名字(去掉首尾空白比)才算占用;自己那条不算', () => {
    const s = read().state
    expect(nameTakenByOther(s, 'w-pc-99', '空')).toBe(true)
    expect(nameTakenByOther(s, 'w-pc-99', ' 空 ')).toBe(true)
    expect(nameTakenByOther(s, 'w-pc-9', '空')).toBe(false)
    expect(nameTakenByOther(s, 'w-pc-99', '没有的名字')).toBe(false)
  })
})
