// 标注 store 里的特征化(规格 `.scratch/feature-unification/spec.md` 第 4、5 节;stores/annotation.ts 模块说明「保存时补建
// 特征记录」「自动匹配开关」「升级时的同名」):
// - 每次保存:被主动引用、却没有特征记录的说法各建一条只有名字的,和那次保存同一批;编号接在这一批自己的编号之后、
//   显示与保存用同一个;再保存一次不再新增;没有新说法时不建;新标一个还没有的说法,存时多一条;
// - 连着几个动作还没存完:后一个动作取的编号不和前一批补建的撞;保存时要补建的比预留的多,多出的留给下一次;
// - 写着旧名(还在的特征改名前叫过)的主动引用、盲看标记里只被已删特征叫过的名字:保存时不建;同名的两条记录读得出、
//   不另建;
// - 改名、改定义不丢关着的开关;
// - 定义面板里写定义(writeDefinition):还没有记录的写下就建(带名字和定义),只有空白不写;保存时已有同名的不另建、写到
//   没写定义的那条上,都写了定义的不改;
// - 升级时的同名:第一次读到时列出,ok 后记在浏览器里不再数;一处都没有时当场记下。
// 后端换成内存里的假实现:收到一批就套到状态上,给每条操作记一个引用,和真后端的 revs 一样。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnLine, AnnOp, AnnRead, AnnState } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0, hold: null as Promise<void> | null }))

vi.mock('../src/api', async () => {
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  class AnnotationSaveError extends Error {
    constructor(message: string, readonly status: number, readonly reasons: any[]) { super(message) }
  }
  return {
    AnnotationSaveError,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.hold) await fake.hold
      fake.batches.push(structuredClone(ops))
      const stem = `pc-batch-${++fake.n}`
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { revs[op.kind][op.id] = `${stem}#${i}` })
      fake.read = { ...next, revs }
      return { file: `${stem}.json`, ...structuredClone(fake.read) }
    },
  }
})

import { useAnnotationStore } from '../src/stores/annotation'

const noteOf = (lines: AnnLine[]) => lines.map(l => l.body.map(e => (typeof e === 'string' ? e : 'atom' in e ? e.atom : e.exit)).join('')).join('\n')
const smp = (id: string, lines: AnnLine[]) =>
  ({ id, date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [], note: noteOf(lines), lines }) as any
const fb = (id: string, lines: AnnLine[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines, ...extra }) as any

function read(state: Partial<AnnState> = {}, extra: Partial<AnnRead> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }], charts: [], ...state },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 }, ...extra,
  }
}
/** 旧版里标下的:两个样本里三个说法(「放量」已有特征),一条盲看标记里还有一个 */
const upgraded = () => read({
  features: [{ id: 'w-pc-1', name: '放量' }],
  charts: [{ symbol: 'AAA', boxes: [], samples: [
    smp('s-pc-2', [{ body: [{ atom: '持续阴跌' }, '了'] }, { body: [{ atom: '放量' }] }]),
    smp('s-pc-3', [{ body: ['又', { atom: '稳定' }, { atom: '持续阴跌' }] }]),
  ], feedback: [fb('f-pc-4', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg' })] }],
})
const featureOps = (ops: AnnOp[]) => ops.filter(o => o.kind === 'feature').map(o => [o.id, o.base, o.value])

async function ready(r: AnnRead) {
  fake.read = r
  const s = useAnnotationStore()
  await s.load()
  return s
}

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  fake.hold = null
  localStorage.clear()
})

describe('保存时补建', () => {
  it('第一次保存:同一批里给每个没有记录的说法各建一条只有名字的,编号接在这一批自己的编号之后;原话一字不动;再存一次不再新增', async () => {
    const s = await ready(upgraded())
    const before = structuredClone(fake.read.state.charts)
    const id = s.createBox('AAA', '2025-01-06', '2025-01-08', null)
    expect(id).toBe('b-pc-10')
    // 还没存完就显示出来,编号和存下的一样;次序按标注里第一次出现的先后(一张图先反馈、后样本)
    expect(s.state!.features.map(f => [f.id, f.name])).toEqual([
      ['w-pc-1', '放量'], ['w-pc-11', '连续阴线'], ['w-pc-12', '持续阴跌'], ['w-pc-13', '稳定']])
    await s.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0][0].id).toBe('b-pc-10')
    expect(featureOps(fake.batches[0])).toEqual([
      ['w-pc-11', null, { id: 'w-pc-11', name: '连续阴线' }], ['w-pc-12', null, { id: 'w-pc-12', name: '持续阴跌' }],
      ['w-pc-13', null, { id: 'w-pc-13', name: '稳定' }]])
    expect(fake.read.state.charts[0].samples).toEqual(before[0].samples)
    expect(fake.read.state.charts[0].feedback).toEqual(before[0].feedback)
    s.resizeBox('b-pc-10', '2025-01-06', '2025-01-09')
    await s.flushed()
    expect(fake.batches).toHaveLength(2)
    expect(featureOps(fake.batches[1])).toEqual([])
  })

  it('没有新说法时保存不建;新标一个还没有的说法,存时多一条(和样本同一批)', async () => {
    const s = await ready(read({ features: [{ id: 'w-pc-1', name: '放量' }],
                                 charts: [{ symbol: 'AAA', boxes: [], samples: [smp('s-pc-2', [{ body: [{ atom: '放量' }] }])] }] }))
    s.saveSampleNote('s-pc-2', { lines: [{ body: [{ atom: '放量' }, '了'] }] })
    await s.flushed()
    expect(featureOps(fake.batches[0])).toEqual([])
    s.saveSampleNote('s-pc-2', { lines: [{ body: [{ atom: '放量' }, '后', { atom: '缩量横盘' }] }] })
    await s.flushed()
    expect(fake.batches[1].map((o: AnnOp) => o.kind)).toEqual(['sample', 'feature'])
    expect(featureOps(fake.batches[1])).toEqual([['w-pc-10', null, { id: 'w-pc-10', name: '缩量横盘' }]])
  })

  it('连着两个动作还没存完:后一个起的新特征编号不撞前一批补建的;框挂在自己起的那个特征上', async () => {
    let release!: () => void
    fake.hold = new Promise<void>((r) => { release = r })
    const s = await ready(upgraded())
    const id = s.createBox('AAA', '2025-01-06', '2025-01-08', null)!
    s.setBoxFeature(id, { name: '横盘' })
    release()
    await s.flushed()
    expect(fake.batches).toHaveLength(2)
    expect(featureOps(fake.batches[1])).toEqual([['w-pc-14', null, { id: 'w-pc-14', name: '横盘' }]])
    expect(fake.read.state.charts[0].boxes[0].feature).toBe('w-pc-14')
    expect(new Set(fake.read.state.features.map((f: any) => f.id)).size).toBe(fake.read.state.features.length)
  })

  it('保存时要补建的比预留的多(另一台机器同步来了新的说法):多出的留给下一次保存', async () => {
    const s = await ready(read({ features: [{ id: 'w-pc-1', name: '放量' }],
                                 charts: [{ symbol: 'AAA', boxes: [], samples: [smp('s-pc-2', [{ body: [{ atom: '放量' }] }])] }] }))
    let release!: () => void
    fake.hold = new Promise<void>((r) => { release = r })
    s.createBox('AAA', '2025-01-06', '2025-01-08', null)
    // 动作之后、保存之前,后端多了一个带新说法的样本(别的机器写的)
    fake.read = { ...fake.read, state: { ...fake.read.state, charts: [{ ...fake.read.state.charts[0],
      samples: [...fake.read.state.charts[0].samples, smp('s-upc-5', [{ body: [{ atom: '缩量' }] }])] }] }, next_seq: 10 }
    s.server = structuredClone(fake.read)
    release()
    await s.flushed()
    expect(featureOps(fake.batches[0])).toEqual([])
    s.resizeBox('b-pc-10', '2025-01-06', '2025-01-09')
    await s.flushed()
    expect(featureOps(fake.batches[1]).map(x => (x[2] as any).name)).toEqual(['缩量'])
  })

  it('写着旧名的主动引用(还在的特征改名前叫过)、盲看标记里只被已删特征叫过的名字:都不建;同名的两条记录照常读、不另建', async () => {
    const s = await ready(read({
      features: [{ id: 'w-pc-1', name: '企稳' }, { id: 'w-pc-2', name: '放量' }, { id: 'w-upc-2', name: '放量' }],
      charts: [{ symbol: 'AAA', boxes: [], samples: [smp('s-pc-3', [{ body: [{ atom: '稳定' }, { atom: '放量' }] }])],
                 feedback: [fb('f-pc-4', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg' })] }],
    }, { name_history: { features: [{ id: 'w-pc-1', former_names: ['稳定'] }, { id: 'w-pc-9', former_names: ['连续阴线'], deleted: true }],
                         by_name: { 稳定: ['w-pc-1'] } } }))
    s.createBox('AAA', '2025-01-06', '2025-01-08', null)
    await s.flushed()
    expect(featureOps(fake.batches[0])).toEqual([])
  })
})

describe('自动匹配开关', () => {
  it('改名、改定义、拆回都不丢关着的开关;重新打开只去掉这个键', async () => {
    const s = await ready(read({ features: [{ id: 'w-pc-1', name: '放量', auto_match: false }] }))
    s.renameFeature('w-pc-1', '大量')
    s.editDefinition('w-pc-1', '量比放大')
    await s.flushed()
    expect(fake.batches.map(b => b[0].value)).toEqual([
      { id: 'w-pc-1', name: '大量', auto_match: false }, { id: 'w-pc-1', name: '大量', definition: '量比放大', auto_match: false }])
    s.reopenAutoMatch('w-pc-1')
    await s.flushed()
    expect(fake.batches[2][0].value).toEqual({ id: 'w-pc-1', name: '大量', definition: '量比放大' })
  })
})

describe('定义面板里写定义(writeDefinition)', () => {
  it('还没有特征记录:写下的不空就建一条带名字和定义的(编号此刻取定);只有空白不写;给了编号就是改那个特征的定义', async () => {
    const s = await ready(read({ features: [{ id: 'w-pc-1', name: '放量' }] }))
    s.writeDefinition('缩量横走', null, '  ')
    await s.flushed()
    expect(fake.batches).toEqual([])
    s.writeDefinition('缩量横走', null, '横着走\n量比小 ')
    await s.flushed()
    expect(featureOps(fake.batches[0])).toEqual([['w-pc-10', null, { id: 'w-pc-10', name: '缩量横走', definition: '横着走\n量比小' }]])
    s.writeDefinition('放量', 'w-pc-1', '量比放大')
    await s.flushed()
    expect(fake.batches[1].map((o: AnnOp) => o.value)).toEqual([{ id: 'w-pc-1', name: '放量', definition: '量比放大' }])
  })
  it('保存时已有特征叫这个名字(这期间保存记录时补建了它):不另建,写到它上面', async () => {
    const s = await ready(read({ charts: [{ symbol: 'AAA', boxes: [], samples: [smp('s-pc-2', [{ body: ['看图'] }])] }] }))
    let release!: () => void
    fake.hold = new Promise<void>((r) => { release = r })
    s.saveSampleNote('s-pc-2', { lines: [{ body: ['又', { atom: '缩量横走' }] }] })
    s.writeDefinition('缩量横走', null, '横着走')
    release()
    await s.flushed()
    expect(fake.read.state.features).toEqual([{ id: 'w-pc-10', name: '缩量横走', definition: '横着走' }])
  })
  it('保存时同名的特征都已写了定义(别处同步来的):不改它、这次不写', async () => {
    const s = await ready(read({ charts: [{ symbol: 'AAA', boxes: [], samples: [] }] }))
    let release!: () => void
    fake.hold = new Promise<void>((r) => { release = r })
    s.createBox('AAA', '2025-01-06', '2025-01-08', null)
    s.writeDefinition('新说法', null, '我写的')
    // 动作之后、写定义那一批保存之前,后端多了一个同名、已写了定义的特征(别的机器写的),随前一批的回读带回来
    fake.read = { ...fake.read, state: { ...fake.read.state, features: [{ id: 'w-upc-3', name: '新说法', definition: '别处写的' }] } }
    release()
    await s.flushed()
    expect(fake.batches.map(b => b.map((o: AnnOp) => o.kind))).toEqual([['box']])
    expect(fake.read.state.features).toEqual([{ id: 'w-upc-3', name: '新说法', definition: '别处写的' }])
  })
})

describe('升级时的同名', () => {
  const sameNameRead = () => read({
    features: [{ id: 'w-pc-1', name: '放量', definition: '量大' }, { id: 'w-pc-2', name: '持续阴跌' }],
    charts: [{ symbol: 'AAA', boxes: [], samples: [smp('s-pc-3', [{ body: [{ atom: '放量' }, { atom: '持续阴跌' }] }]),
                                                     smp('s-pc-4', [{ body: [{ atom: '放量' }] }])] }],
  })
  it('第一次读到:列出已有特征(有定义的)和处数;ok 后不再列,换一个 store 也不列', async () => {
    const s = await ready(sameNameRead())
    expect(s.sameName).toEqual([{ fid: 'w-pc-1', name: '放量', places: 2 }])
    s.ackSameName()
    expect(s.sameName).toBeNull()
    setActivePinia(createPinia())
    const t = await ready(sameNameRead())
    expect(t.sameName).toBeNull()
  })
  it('一处都没有时当场记下:之后再有同名的也不列', async () => {
    await ready(read())
    setActivePinia(createPinia())
    const t = await ready(sameNameRead())
    expect(t.sameName).toBeNull()
  })
})
