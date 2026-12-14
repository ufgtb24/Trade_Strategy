// 特征定义格(DefinitionField):定义随时能改(spec 6.14 G3 的新锁只提示、不拦)。
// - 写下的定义照原样多行显示(出处、会话加那几行原样);点 ✎ 打开一格,里面是现在的全文;
// - Enter 换行,离开就存成一批(整条特征记录,别的字段照旧);和原来一样不存;清空就拿掉定义;Esc 放弃;
// - 空着的特征照旧留一格写,离开就存。
// - 只读显示里定义写到别的特征的名字画线(自动匹配),它自己的名字不画;点画线的字这一处退出(只多存 definition_exits,
//   定义的字不动),点退出的字恢复(清单空了就不带这个键);改定义的格里不画线、没有退出(规格
//   .scratch/feature-unification/spec.md 第 4 节末、D35;第 13 节「站上新平台的定义」「派发的定义里出现的『派发』」两行)。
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

describe('只读显示里的画线与逐处 to text', () => {
  const PLAT_DEF = '稳定到一个比之前稳定价位更高的价位'
  beforeEach(() => {
    fake.read.state.features.push({ id: 'w-pc-3', name: '稳定' }, { id: 'w-pc-4', name: '站上新平台', definition: PLAT_DEF })
    fake.read.revs.feature['w-pc-4'] = 'pc-2#0'
  })
  const feats = (w: ReturnType<typeof mount>) => w.findAll('[data-testid="definition-feature"]')
    .map(e => `${e.text()}:${e.attributes('data-feature')}:${e.attributes('data-state')}`)
  const exits = (w: ReturnType<typeof mount>) => w.findAll('[data-testid="definition-exit"]').map(e => e.text())

  it('站上新平台的定义写到「稳定」两处:两处都画线,字照原样;派发的定义里写到它自己的不画', async () => {
    const plat = await mountFeature('w-pc-4')
    expect(feats(plat.w)).toEqual(['稳定:稳定:auto_matched', '稳定:稳定:auto_matched'])
    expect(plat.w.get('[data-testid="definition-text"]').element.textContent).toBe(PLAT_DEF)
    expect(plat.w.get('[data-testid="definition-feature"]').attributes('title')).toContain('to text')
    plat.w.unmount()
    const dump = await mountFeature('w-pc-1')
    expect(DEF).toContain('派发')
    expect(feats(dump.w)).toEqual([])
    dump.w.unmount()
  })

  it('点第一处:这一处退出、另一处照认,只多存 definition_exits、定义的字不动;点退出的字恢复,清单空了不带这个键', async () => {
    const { ann, w, sync } = await mountFeature('w-pc-4')
    await w.findAll('[data-testid="definition-feature"]')[0].trigger('click')
    await ann.flushed()
    const exit = { line: PLAT_DEF, line_nth: 0, text: '稳定', nth: 0 }
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-4', base: 'pc-2#0',
      value: { id: 'w-pc-4', name: '站上新平台', definition: PLAT_DEF, definition_exits: [exit] } }]])
    await sync()
    expect(exits(w)).toEqual(['稳定'])
    expect(feats(w)).toEqual(['稳定:稳定:auto_matched'])
    expect(w.get('[data-testid="definition-exit"]').attributes('data-state')).toBe('exit')
    expect(w.get('[data-testid="definition-text"]').element.textContent).toBe(PLAT_DEF)
    expect(w.get('[data-testid="definition-text"]').findAll('span').map(e => e.text())).toEqual(['稳定', '稳定'])

    await w.get('[data-testid="definition-exit"]').trigger('click')
    await ann.flushed()
    expect(fake.batches[1]).toEqual([{ kind: 'feature', id: 'w-pc-4', base: 'pc-batch-1#0',
      value: { id: 'w-pc-4', name: '站上新平台', definition: PLAT_DEF } }])
    await sync()
    expect(exits(w)).toEqual([])
    expect(feats(w)).toEqual(['稳定:稳定:auto_matched', '稳定:稳定:auto_matched'])
    w.unmount()
  })

  it('改定义的格里不画线、没有退出;改完离开,退出照旧带着', async () => {
    const { ann, w, sync } = await mountFeature('w-pc-4')
    await w.findAll('[data-testid="definition-feature"]')[1].trigger('click')
    await ann.flushed()
    await sync()
    await w.get('[data-testid="definition-edit"]').trigger('click')
    expect(w.find('[data-testid="definition-input"]').exists()).toBe(true)
    expect(w.findAll('[data-testid="definition-feature"]')).toEqual([])
    expect(w.findAll('[data-testid="definition-exit"]')).toEqual([])
    await w.get('[data-testid="definition-input"]').setValue(`${PLAT_DEF}\n都要有：`)
    await w.get('[data-testid="definition-input"]').trigger('blur')
    await ann.flushed()
    expect(fake.batches[1][0].value).toEqual({ id: 'w-pc-4', name: '站上新平台', definition: `${PLAT_DEF}\n都要有：`,
      definition_exits: [{ line: PLAT_DEF, line_nth: 0, text: '稳定', nth: 1 }] })
    await sync()
    expect(exits(w)).toEqual(['稳定'])
    w.unmount()
  })
})
