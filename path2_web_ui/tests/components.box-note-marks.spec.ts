// 框的 note 里对上的特征名看得见(src/components/BoxPanel.vue;规格 .scratch/feature-unification/spec.md 第 2 节五种文字
// 那张表「框的 note」一行、第 4 节末、D11;第 13 节「框的 note 里写『放量不够』」一行):
// - 输入框照旧;存下的 note 里有和特征名一样的字时,下面另显示一行存下的 note,那几个字画线(自动匹配);
// - 这一行只读:点画线的字什么都不写(框的 note 不提供逐处退出);
// - 没有对上的字时不出这一行;note 改了(输入框离开就存)这一行跟着换。
// 后端换成内存里的假实现;别的读请求(含 mapping)一律挂起。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[] }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      fake.batches.push(structuredClone(ops))
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import BoxPanel from '../src/components/BoxPanel.vue'
import { useAnnotationStore } from '../src/stores/annotation'

// 框 b-pc-1(横盘)的 note 写着「放量不够」,b-pc-2(横盘)的 note 里没有特征名;放量有定义,持续阴跌没有
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '横盘' }, { id: 'w-pc-2', name: '放量', definition: '成交量比前几天大' },
                 { id: 'w-pc-3', name: '持续阴跌' }],
      patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-10', note: '放量不够' },
                { id: 'b-pc-2', feature: 'w-pc-1', start: '2025-01-13', end: '2025-01-17', note: '量不够' }],
        samples: [{ id: 's-pc-6', date: '2025-02-10', pattern: 'p', judgment: 'pos', members: ['b-pc-1'] }],
        feedback: [] }],
    } as any,
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: { 'b-pc-1': 'pc-1#0', 'b-pc-2': 'pc-1#1' }, sample: {}, feedback: {} },
    next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
})

async function setup(box: string) {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  ann.selectBox(box)
  const w = mount(BoxPanel)
  await flushPromises()
  return { ann, w }
}
const marks = (w: ReturnType<typeof mount>) => w.findAll('[data-testid="box-note-feature"]')
  .map(e => `${e.text()}:${e.attributes('data-feature')}:${e.attributes('data-state')}:${e.classes().join(' ')}`)

describe('框的 note 里对上的特征名', () => {
  it('「放量不够」:输入框照旧,下面一行存下的 note、「放量」画线(有定义,实线);点它什么都不写', async () => {
    const { ann, w } = await setup('b-pc-1')
    expect((w.get('[data-testid="box-note"]').element as HTMLInputElement).value).toBe('放量不够')
    expect(w.get('[data-testid="box-note-marks"]').text()).toBe('放量不够')
    expect(marks(w)).toEqual(['放量:放量:auto_matched:ann-feat is-def'])
    expect(w.get('[data-testid="box-note-feature"]').attributes('title')).toContain('自动匹配')
    expect(w.find('[data-testid="box-note-marks"] .ann-click').exists()).toBe(false)
    await w.get('[data-testid="box-note-feature"]').trigger('click')
    await ann.flushed()
    expect(fake.batches).toEqual([])
    w.unmount()
  })

  it('没有对上的字时不出这一行;note 改成写到特征名的(离开就存),这一行跟着出来', async () => {
    const { ann, w } = await setup('b-pc-2')
    expect(w.find('[data-testid="box-note-marks"]').exists()).toBe(false)
    await w.get('[data-testid="box-note"]').setValue('持续阴跌后又放量')     // setValue 连带触发 change
    await ann.flushed()
    await flushPromises()
    expect(marks(w)).toEqual(['持续阴跌:持续阴跌:auto_matched:ann-feat is-nodef', '放量:放量:auto_matched:ann-feat is-def'])
    expect(fake.batches.flat().map(o => [o.kind, o.id, o.value?.note])).toEqual([['box', 'b-pc-2', '持续阴跌后又放量']])
    w.unmount()
  })
})
