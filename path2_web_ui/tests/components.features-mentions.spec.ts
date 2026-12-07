// features 页上和主动引用有关的两样(components/FeaturesPanel.vue;规格 `.scratch/feature-unification/spec.md` 第 4、8 节):
// - 列出全部特征,含只有名字的(保存时补建出来的);
// - 有主动引用的特征(盲看标记里的、写着旧名照名字历史认上的也算)自己的 merge 点不了,悬停写明为什么(中英两版);
//   没有主动引用的照旧能选、能并,也能选有主动引用的那个当并进的目标;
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
  it('列出全部特征,含只有名字的;有主动引用的(含盲看标记里写着旧名的)merge 点不了,悬停写明;没有的照旧能并,也能并进有主动引用的那个', async () => {
    const w = await setup()
    expect(w.findAll('[data-testid^="feature-"][data-collapsed]').map(x => x.attributes('data-testid')))
      .toEqual(['feature-横盘', 'feature-持续阴跌', 'feature-企稳', 'feature-放量'])
    expect(merge(w, '持续阴跌').attributes('disabled')).toBeDefined()
    expect(merge(w, '持续阴跌').attributes('title')).toContain('marked by hand (主动引用) at 2 places')
    expect(merge(w, '企稳').attributes('disabled')).toBeDefined()
    expect(merge(w, '企稳').attributes('title')).toContain('at 1 place;')
    expect(merge(w, '放量').attributes('disabled')).toBeUndefined()                      // 只有自动匹配上的字不算
    expect(merge(w, '横盘').attributes('disabled')).toBeUndefined()
    expect(merge(w, '横盘').attributes('title')).toBe('merge this 特征 into another: preview first, then merge')
    tipLang.value = 'zh'
    await nextTick()
    expect(merge(w, '持续阴跌').attributes('title')).toBe('merge：这个特征暂时不能并进别的。原话里有 2 处亲手把字标成了它'
      + '（主动引用）；合并现在只改框，那几处的字还写着被并掉的名字，从此接不上任何特征，也拆不回。要连原话里的引用一起换，'
      + '等带引用的合并做好（票 16）再开。别的特征照样能并进它')
    tipLang.value = 'en'
    await merge(w, '横盘').setValue('w-pc-2')
    expect(w.find('[data-testid="merge-preview"]').exists()).toBe(true)
    await w.get('[data-testid="merge-apply"]').trigger('click')
    await useAnnotationStore().flushed()
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null ? 'del' : 'put'}`))
      .toEqual(['box:b-pc-1:put', 'feature:w-pc-1:del'])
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
