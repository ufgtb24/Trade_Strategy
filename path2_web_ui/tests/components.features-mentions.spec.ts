// features 页上和主动引用有关的两样(components/FeaturesPanel.vue;规格 `.scratch/feature-unification/spec.md` 第 4、8 节):
// - 列出全部特征,含只有名字的(保存时补建出来的);
// - merge 对每个特征都能点(有主动引用的也能);预览两边各几个框、属性、主动引用,被并的那个盲看标记里还有时另写
//   blind_kept;并进后原话里主动引用它的字换成留下那个的名字,盲看标记不动;
// - 自动匹配关着的特征显示 auto_match: false,点了重新打开(只去掉开关,别的不动);开着时不显示。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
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
      fake.read = { ...model.applyOps(fake.read, ops) }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'

// 横盘:有框,没有主动引用;持续阴跌:只有名字,两条反馈里主动引用了它;企稳:改名前叫稳定,只在盲看标记里写着旧名;
// 放量:自动匹配关着,没有主动引用
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '横盘' }, { id: 'w-pc-2', name: '持续阴跌' }, { id: 'w-pc-3', name: '企稳' },
                 { id: 'w-pc-4', name: '放量', auto_match: false }],
      patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA', boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-10' }], samples: [],
                 feedback: [
                   { id: 'f-pc-5', pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-06', end: '2025-01-06', target: 'point',
                     source: 'picked', note: '持续阴跌', lines: [{ body: [{ atom: '持续阴跌' }] }] },
                   { id: 'f-pc-6', pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-07', end: '2025-01-07', target: 'point',
                     source: 'picked', note: '又持续阴跌放量', lines: [{ body: ['又', { atom: '持续阴跌' }, '放量'] }] },
                   { id: 'f-pc-7', pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-08', end: '2025-01-08', target: 'point',
                     source: 'random', answer: 'neg', note: '稳定', lines: [{ body: [{ atom: '稳定' }] }] },
                 ] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    name_history: { features: [{ id: 'w-pc-3', former_names: ['稳定'] }], by_name: { 稳定: ['w-pc-3'] } },
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

async function setup(): Promise<VueWrapper<any>> {
  const ann = useAnnotationStore()
  await ann.load()
  const w = mount(FeaturesPanel, { attachTo: document.body })
  await flushPromises()
  return w
}
const blk = (w: VueWrapper<any>, name: string) => w.get(`[data-testid="feature-${name}"]`)
const merge = (w: VueWrapper<any>, name: string) => blk(w, name).get('[data-testid="merge-select"]')

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
  document.body.innerHTML = ''
})

describe('features 页:主动引用与 merge', () => {
  it('列出全部特征,含只有名字的;有主动引用的(含盲看标记里写着旧名的)merge 照样能点,悬停是同一句', async () => {
    const w = await setup()
    expect(w.findAll('[data-testid^="feature-"][data-collapsed]').map(x => x.attributes('data-testid')))
      .toEqual(['feature-横盘', 'feature-持续阴跌', 'feature-企稳', 'feature-放量'])
    for (const name of ['横盘', '持续阴跌', '企稳', '放量']) {
      expect(merge(w, name).attributes('disabled')).toBeUndefined()
      expect(merge(w, name).attributes('title')).toBe('merge this 特征 into another: preview first, then merge')
    }
  })

  it('预览两边各几个框、属性、主动引用;并进后原话里写着它的字换成留下那个的名字,框改指留下的,它被删掉', async () => {
    const w = await setup()
    await merge(w, '持续阴跌').setValue('w-pc-1')
    const pv = w.get('[data-testid="merge-preview"]')
    expect(pv.get('[data-testid="merge-from"]').text()).toContain('持续阴跌')
    expect(pv.get('[data-testid="merge-from-boxes"]').text()).toBe('box×0 · attr×0')
    expect(pv.get('[data-testid="merge-from-marked"]').text()).toBe('marked×2')
    expect(pv.find('[data-testid="merge-from-blind"]').exists()).toBe(false)
    expect(pv.get('[data-testid="merge-into"]').text()).toContain('横盘')
    expect(pv.get('[data-testid="merge-into-boxes"]').text()).toBe('box×1 · attr×0')
    expect(pv.get('[data-testid="merge-into-marked"]').text()).toBe('marked×0')
    await w.get('[data-testid="merge-apply"]').trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`))
      .toEqual(['feedback:f-pc-5:put', 'feedback:f-pc-6:put', 'feature:w-pc-2:del'])
    const fb = (id: string) => fake.read.state.charts[0].feedback.find((f: any) => f.id === id)
    expect(fb('f-pc-5').lines[0].body).toEqual([{ atom: '横盘' }])
    expect(fb('f-pc-6').lines[0].body).toEqual(['又', { atom: '横盘' }, '放量'])
    expect(fb('f-pc-6').note).toBe('又横盘放量')
    expect(fb('f-pc-7').lines[0].body).toEqual([{ atom: '稳定' }])                 // 盲看标记不动
  })

  it('只在盲看标记里写着旧名的特征:预览写 blind_kept×1,并进后那一批只有一条删除', async () => {
    const w = await setup()
    await merge(w, '企稳').setValue('w-pc-1')
    const pv = w.get('[data-testid="merge-preview"]')
    expect(pv.get('[data-testid="merge-from-marked"]').text()).toBe('marked×1')
    expect(pv.get('[data-testid="merge-from-blind"]').text()).toBe('blind_kept×1')
    expect(pv.get('[data-testid="merge-from-blind"]').attributes('title')).toContain('connect to no 特征')
    await w.get('[data-testid="merge-apply"]').trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`))
      .toEqual(['feature:w-pc-3:del'])
  })

  it('被并的那个在 pattern 定义里有主动引用:预览另写 pattern_definition×1,照样能并,定义里的字同一批换成留下那个的名字(票 17)', async () => {
    fake.read.state.patterns = [{ name: 'p', definition: '右侧持续阴跌', definition_lines: [{ body: ['右侧', { atom: '持续阴跌' }] }] }]
    const w = await setup()
    await merge(w, '持续阴跌').setValue('w-pc-1')
    const pv = w.get('[data-testid="merge-preview"]')
    expect(pv.get('[data-testid="merge-from-marked"]').text()).toBe('marked×2')
    expect(pv.get('[data-testid="merge-from-pattern"]').text()).toBe('pattern_definition×1')
    expect(pv.get('[data-testid="merge-from-pattern"]').attributes('title')).toContain('the plain text of the 定义 with them')
    const btn = pv.get('[data-testid="merge-apply"]')
    expect(btn.attributes('disabled')).toBeUndefined()
    expect(btn.attributes('title')).toContain('feedback, samples and pattern 定义 change to the name of the second')
    await btn.trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`))
      .toEqual(['feedback:f-pc-5:put', 'feedback:f-pc-6:put', 'pattern:p:put', 'feature:w-pc-2:del'])
    expect(fake.batches[0].find((o: AnnOp) => o.kind === 'pattern')!.value)
      .toEqual({ name: 'p', definition: '右侧横盘', definition_lines: [{ body: ['右侧', { atom: '横盘' }] }] })
  })

  it('有框的并进别的:框改指留下的,一批里先框后删', async () => {
    const w = await setup()
    await merge(w, '横盘').setValue('w-pc-2')
    await w.get('[data-testid="merge-apply"]').trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`))
      .toEqual(['box:b-pc-1:put', 'feature:w-pc-1:del'])
  })
})

describe('features 页:改名成别的特征以前的名字(名字被再用)', () => {
  it('改成「稳定」(企稳以前的名字,盲看标记里还写着):改名确认里多一行 reused_name 1;企稳自己改回「稳定」时不列', async () => {
    const w = await setup()
    await blk(w, '横盘').get('[data-testid="rename"]').trigger('click')
    await flushPromises()
    await blk(w, '横盘').get('[data-testid="rename-input"]').setValue('稳定')
    expect(blk(w, '横盘').get('[data-testid="rename-reuse"]').text()).toBe('reused_name 1')
    expect(blk(w, '横盘').get('[data-testid="rename-reuse"]').attributes('title')).toMatch(/^reused_name: 1 place has 主动引用 written/)
    await blk(w, '横盘').get('[data-testid="rename-input"]').setValue('横盘2')
    expect(blk(w, '横盘').find('[data-testid="rename-reuse"]').exists()).toBe(false)
    await blk(w, '企稳').get('[data-testid="rename"]').trigger('click')
    await flushPromises()
    await blk(w, '企稳').get('[data-testid="rename-input"]').setValue('稳定')
    expect(blk(w, '企稳').find('[data-testid="rename-reuse"]').exists()).toBe(false)
  })
})

describe('features 页:写着旧名的主动引用换成现名', () => {
  it('只在盲看标记里写着旧名时没有 to current(换不了);feedback 里也写着时有 to current n,点了换成现名', async () => {
    let w = await setup()
    expect(blk(w, '企稳').find('[data-testid="feature-to-current"]').exists()).toBe(false)
    w.unmount()
    setActivePinia(createPinia())
    fake.read.state.charts[0].feedback.push({ id: 'f-pc-8', pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-09',
      end: '2025-01-09', target: 'point', source: 'picked', note: '没有真的稳定', lines: [{ body: ['没有真的', { atom: '稳定' }] }] })
    w = await setup()
    const btn = blk(w, '企稳').get('[data-testid="feature-to-current"]')
    expect(btn.text()).toBe('to current 1')
    expect(btn.attributes('title')).toContain('1 in blind marks cannot be changed')
    await btn.trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}`)).toEqual(['feedback:f-pc-8'])
    expect(fake.batches[0][0].value.lines[0].body).toEqual(['没有真的', { atom: '企稳' }])
    expect(useAnnotationStore().lastToText?.record).toMatchObject({ atom: '稳定', to: '企稳', former: true })
  })
})

describe('features 页:自动匹配开关', () => {
  it('关着的显示 auto_match: false,点了重新打开(只去掉开关);开着的不显示', async () => {
    const w = await setup()
    expect(blk(w, '横盘').find('[data-testid="feature-auto-match"]').exists()).toBe(false)
    const btn = blk(w, '放量').get('[data-testid="feature-auto-match"]')
    expect(btn.text()).toBe('auto_match: false')
    expect(btn.attributes('title')).toContain('count only where you marked them by hand')
    tipLang.value = 'zh'
    await nextTick()
    expect(btn.attributes('title')).toBe('auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：'
      + '没标的同样的字又照算')
    tipLang.value = 'en'
    await btn.trigger('click')
    await useAnnotationStore().flushed()
    await flushPromises()
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-4', base: null, value: { id: 'w-pc-4', name: '放量' } }]])
    expect(blk(w, '放量').find('[data-testid="feature-auto-match"]').exists()).toBe(false)
  })
})
