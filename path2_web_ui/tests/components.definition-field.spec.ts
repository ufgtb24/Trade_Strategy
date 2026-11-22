// 特征定义格(DefinitionField):定义随时能改(spec 6.14 G3 的新锁只提示、不拦)。
// - 写下的定义照原样多行显示(出处、会话加那几行原样);点 ✎ 打开一格,里面是现在的全文;
// - Enter 换行,离开就存成一批(整条特征记录,别的字段照旧);和原来一样不存;清空就拿掉定义;Esc 放弃;
// - 空着的特征照旧留一格写,离开就存。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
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
      ops.forEach((op, i) => { revs[op.kind][op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import DefinitionField from '../src/components/DefinitionField.vue'
import { useAnnotationStore } from '../src/stores/annotation'

const DEF = '在高位卖出离场\n都要有：\n1. 必须伴随下跌迹象\n  出处：f-pc-90「派发必须伴随下跌迹象」\n  会话加：必须'

function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '派发', definition: DEF }, { id: 'w-pc-2', name: '放量' }],
      patterns: [], charts: [],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: { 'w-pc-1': 'pc-1#0' }, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10,
    ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
})

async function mountFeature(fid: string) {
  const ann = useAnnotationStore()
  await ann.load()
  const feature = () => ann.state!.features.find(f => f.id === fid)!
  const w = mount(DefinitionField, { props: { feature: feature() }, attachTo: document.body })
  return { ann, w, feature, sync: () => w.setProps({ feature: feature() }) }
}

describe('特征定义格', () => {
  it('写下的定义照原样多行显示,出处与会话加那几行都在;没有输入格', async () => {
    const { w } = await mountFeature('w-pc-1')
    const text = w.get('[data-testid="definition-text"]')
    expect(text.element.textContent).toBe(DEF)
    expect(text.classes()).toContain('def-text')           // pre-wrap:换行与缩进照原样
    expect(w.find('[data-testid="definition-input"]').exists()).toBe(false)
    w.unmount()
  })

  it('点 ✎:一格里是现在的全文;改成多行、离开就存成一批,别的字段照旧;刷新后的状态就是新全文', async () => {
    const { ann, w, sync } = await mountFeature('w-pc-1')
    await w.get('[data-testid="definition-edit"]').trigger('click')
    const area = w.get('[data-testid="definition-input"]')
    expect((area.element as HTMLTextAreaElement).value).toBe(DEF)
    const next = `${DEF}\n例图（不算）：\nIZM 2024-04-16`
    await area.setValue(next)
    await area.trigger('blur')
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-1', base: 'pc-1#0',
      value: { id: 'w-pc-1', name: '派发', definition: next } }]])
    await sync()
    expect(w.get('[data-testid="definition-text"]').element.textContent).toBe(next)
    w.unmount()
  })

  it('和原来一样不存;Esc 放弃这次改动;清空就拿掉定义', async () => {
    const { ann, w, sync } = await mountFeature('w-pc-1')
    await w.get('[data-testid="definition-edit"]').trigger('click')
    await w.get('[data-testid="definition-input"]').trigger('blur')
    await w.get('[data-testid="definition-edit"]').trigger('click')
    await w.get('[data-testid="definition-input"]').setValue('改了一半')
    await w.get('[data-testid="definition-input"]').trigger('keydown', { key: 'Escape' })
    await ann.flushed()
    expect(fake.batches).toEqual([])
    expect(w.get('[data-testid="definition-text"]').element.textContent).toBe(DEF)

    await w.get('[data-testid="definition-edit"]').trigger('click')
    await w.get('[data-testid="definition-input"]').setValue('  ')
    await w.get('[data-testid="definition-input"]').trigger('blur')
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-1', base: 'pc-1#0',
      value: { id: 'w-pc-1', name: '派发' } }]])
    await sync()
    expect(w.find('[data-testid="definition-input"]').exists()).toBe(true)   // 空着:又留一格写
    w.unmount()
  })

  it('空着的格里正在打的字:同一个特征换成内容相同的新对象(别的保存回来、重读)时不被清掉', async () => {
    const { w, feature } = await mountFeature('w-pc-2')
    const area = w.get('[data-testid="definition-input"]')
    await area.setValue('打了一半')
    await w.setProps({ feature: { ...feature() } })
    expect((w.get('[data-testid="definition-input"]').element as HTMLTextAreaElement).value).toBe('打了一半')
    w.unmount()
  })

  it('空着的特征留一格写,离开就存', async () => {
    const { ann, w } = await mountFeature('w-pc-2')
    const area = w.get('[data-testid="definition-input"]')
    await area.setValue('量比前 20 根均量大一倍\n只看当天')
    await area.trigger('blur')
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-2', base: null,
      value: { id: 'w-pc-2', name: '放量', definition: '量比前 20 根均量大一倍\n只看当天' } }]])
    w.unmount()
  })
})
