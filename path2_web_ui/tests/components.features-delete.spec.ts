// features 页的分段与删空着的特征(components/FeaturesPanel.vue、stores/annotation.ts 的 deleteFeature、
// components/AnnotationNotices.vue 的 deleted … undo;规格 `.scratch/feature-unification/spec.md` 第 5、8 节,D2、D15、D17;
// 票 11):
// - 三段 box / attr、words、empty,段名与个数,空着的在最后;段内照词表的先后;没有特征的段不列;段名悬停两版;
// - delete 只在 empty 段(那里不列 box×0 · attr×0);有框、属性、定义、主动引用、对到 node 的没有 delete;mapping 还没读到时
//   空着的点不了,悬停写明;
// - 点 delete:一批只删这一条;提示条 deleted feature <名字>,undo 用原编号放回原值(自动匹配开关一起);
// - 和 all to text 共用同一份「最近一次」;选好的合并用到它时清掉;
// - 删后名字被别的特征用了:undo 点不了、悬停写明,撤销什么都不放回;
// - 保存时已不空(重读后另一台同步来了框):什么都不写,也不留可撤的记录。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia, type Pinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], mappings: null as any, reject: null as any }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    getMappings: async () => (fake.mappings === null ? new Promise(() => {}) : structuredClone(fake.mappings)),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.reject) {
        const next = fake.reject
        fake.reject = null
        fake.read = next
        throw new m.AnnotationSaveError('rejected', 400, [{ code: 'bad_op', message: 'x' }])
      }
      fake.batches.push(structuredClone(ops))
      const after = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { revs[op.kind][op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...after, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'
import { useAppLinkStore } from '../src/stores/appLink'

const fb = (id: string, body: any[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: body.map(e => (typeof e === 'string' ? e : e.atom)).join(''), lines: [{ body }], ...extra })

// 横盘:有框;缩量:当过属性;派发:有定义;持续阴跌:原话里主动引用;平台:只对到 node;放量:只有自动匹配上的字,自动匹配
// 关着;空:什么都没有
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '放量', auto_match: false }, { id: 'w-pc-2', name: '横盘' }, { id: 'w-pc-3', name: '派发', definition: '高位卖出' },
                 { id: 'w-pc-4', name: '持续阴跌' }, { id: 'w-pc-5', name: '空' }, { id: 'w-pc-6', name: '缩量' },
                 { id: 'w-pc-7', name: '平台' }],
      patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-2', start: '2025-01-06', end: '2025-01-10' },
                { id: 'b-pc-2', feature: 'w-pc-2', start: '2025-01-13', end: '2025-01-17', attrs: { 'w-pc-6': true } }],
        samples: [],
        feedback: [fb('f-pc-8', ['又', { atom: '持续阴跌' }, '放量']), fb('f-pc-9', [{ atom: '持续阴跌' }])] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    name_history: { features: [], by_name: {} },
    revs: { feature: { 'w-pc-1': 'pc-0#0', 'w-pc-5': 'pc-0#4' }, pattern: {}, box: {}, sample: {}, feedback: {} },
    next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as any
}
const MAPPINGS = [{ app: 'new_step', pattern: 'p', features: { 'w-pc-7': 'plateau' }, problem: null }]

// 组件都装上本测试的 pinia:前面测试留下的 store(如窗口拿到焦点就重读 mapping 的那个)跑动作时会把「当前 pinia」换回
// 它自己的,不装的话组件可能拿到上一条测试的 store
let pinia: Pinia
async function setup(): Promise<{ w: VueWrapper<any>; n: VueWrapper<any>; ann: ReturnType<typeof useAnnotationStore> }> {
  const ann = useAnnotationStore(pinia)
  await ann.load()
  void useAppLinkStore(pinia).load()
  const w = mount(FeaturesPanel, { attachTo: document.body, global: { plugins: [pinia] } })
  const n = mount(AnnotationNotices, { attachTo: document.body, global: { plugins: [pinia] } })
  await flushPromises()
  return { w, n, ann }
}
const blk = (w: VueWrapper<any>, name: string) => w.get(`[data-testid="feature-${name}"]`)
const del = (w: VueWrapper<any>, name: string) => blk(w, name).get('[data-testid="feature-delete"]')
const order = (w: VueWrapper<any>) => w.findAll('[data-testid="features-segment"], [data-segment]').map(x =>
  (x.attributes('data-testid') === 'features-segment' ? `[${x.text()}]` : x.attributes('data-testid')!.slice('feature-'.length)))

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  fake.read = annRead()
  fake.batches = []
  fake.mappings = structuredClone(MAPPINGS)
  fake.reject = null
  localStorage.clear()
  document.body.innerHTML = ''
  tipLang.value = 'en'
})

describe('features 页的分段', () => {
  it('box / attr、words、empty 三段,空着的在最后,段内照词表的先后;段名悬停两版', async () => {
    const { w } = await setup()
    expect(order(w)).toEqual(['[box / attr×2]', '横盘', '缩量', '[words×3]', '派发', '持续阴跌', '平台', '[empty×2]', '放量', '空'])
    const seg = (k: string) => w.get(`[data-testid="features-segment"][data-key="${k}"]`)
    expect(seg('words').attributes('title')).toContain('on no box, but still used')
    expect(seg('empty').attributes('title')).toContain('only these can be deleted')
    tipLang.value = 'zh'
    await nextTick()
    expect(seg('box_attr').attributes('title')).toBe('box / attr：画成了框，或记成了框上属性的特征')
    expect(seg('empty').attributes('title')).toContain('只有它们能删')
  })

  it('没有特征的段不列', async () => {
    fake.read.state.features = fake.read.state.features.filter((f: any) => f.id === 'w-pc-5')
    const { w } = await setup()
    expect(order(w)).toEqual(['[empty×1]', '空'])
  })
})

describe('delete', () => {
  it('只在 empty 段,点得了,悬停两版;有框、属性、定义、主动引用、对到 node 的没有 delete(照旧列用量)', async () => {
    const { w } = await setup()
    for (const n of ['放量', '空']) {
      expect(del(w, n).attributes('disabled'), n).toBeUndefined()
      expect(blk(w, n).find('[data-testid="usage"]').exists(), n).toBe(false)
    }
    for (const n of ['横盘', '缩量', '派发', '持续阴跌', '平台']) {
      expect(blk(w, n).find('[data-testid="feature-delete"]').exists(), n).toBe(false)
      expect(blk(w, n).find('[data-testid="usage"]').exists(), n).toBe(true)
    }
    expect(del(w, '空').attributes('title')).toContain('delete: remove this 特征 (nothing uses it)')
    tipLang.value = 'zh'
    await nextTick()
    expect(del(w, '空').attributes('title')).toBe('delete：删掉这个特征（没有地方用它）；图上方有 undo。没标、和它名字一样的字'
      + '（自动匹配）之后不再算')
  })

  it('mapping 还没读到:空着的点不了,悬停写原因;只对到 node 的说不清,也排在 empty 段、点不了', async () => {
    fake.mappings = null
    const { w } = await setup()
    for (const n of ['空', '平台']) {
      expect(blk(w, n).attributes('data-segment'), n).toBe('empty')
      expect(del(w, n).attributes('disabled'), n).toBeDefined()
      expect(del(w, n).attributes('title'), n).toContain('the mappings are not read yet')
    }
  })

  it('有一个 mapping 读不出:同样说不清,空着的点不了', async () => {
    fake.mappings = [...MAPPINGS, { app: 'other', pattern: null, features: {}, problem: 'mapping.yaml cannot be read' }]
    const { w } = await setup()
    expect(del(w, '空').attributes('disabled')).toBeDefined()
    expect(del(w, '空').attributes('title')).toContain('(or one of them cannot be read)')
  })

  it('点了一批只删这一条;提示条 deleted feature 名字;undo 用原编号放回原值(自动匹配开关一起)', async () => {
    const { w, n } = await setup()
    await del(w, '放量').trigger('click')
    await flushPromises()
    expect(fake.batches).toEqual([[{ kind: 'feature', id: 'w-pc-1', base: 'pc-0#0', value: null }]])
    expect(w.find('[data-testid="feature-放量"]').exists()).toBe(false)
    const notice = n.get('[data-testid="notice-undo"]')
    expect(notice.attributes('data-kind')).toBe('feature')
    expect(notice.text()).toContain('deleted')
    expect(notice.get('.biz').text()).toBe('放量')
    await notice.get('[data-testid="notice-undo-btn"]').trigger('click')
    await flushPromises()
    expect(fake.batches[1]).toEqual([{ kind: 'feature', id: 'w-pc-1', base: 'pc-batch-1#0',
                                       value: { id: 'w-pc-1', name: '放量', auto_match: false } }])
    expect(blk(w, '放量').attributes('data-segment')).toBe('empty')
    expect(n.find('[data-testid="notice-undo"]').exists()).toBe(false)
  })

  it('和 all to text 共用同一份「最近一次」;选好的合并用到它时清掉', async () => {
    const { ann } = await setup()
    ann.atomToText('持续阴跌')
    await flushPromises()
    expect(ann.lastToText).not.toBeNull()
    ann.pendingMerge = { from: 'w-pc-2', into: 'w-pc-5' }
    ann.deleteFeature('w-pc-5', new Set())
    await flushPromises()
    expect(ann.lastToText).toBeNull()
    expect(ann.lastDeletion?.removed[0]).toMatchObject({ kind: 'feature', id: 'w-pc-5' })
    expect(ann.pendingMerge).toBeNull()
  })

  it('不空的从 store 删也什么都不写', async () => {
    const { ann } = await setup()
    ann.deleteFeature('w-pc-4', new Set())
    ann.deleteFeature('w-pc-5', null)
    await flushPromises()
    expect(fake.batches).toEqual([])
    expect(ann.lastDeletion).toBeNull()
  })

  it('删后别的特征改成了这个名字(另一台同步来的):undo 点不了、悬停写明;撤销什么都不放回', async () => {
    const { n, ann } = await setup()
    ann.deleteFeature('w-pc-5', new Set())
    await flushPromises()
    // 另一台已把「放量」改名成「空」:下一批(改一个框的起止)被拒,重读到它
    const synced = structuredClone(fake.read)
    synced.state.features.find((f: { id: string }) => f.id === 'w-pc-1').name = '空'
    fake.reject = synced
    ann.resizeBox('b-pc-1', '2025-01-06', '2025-01-09')
    await flushPromises()
    const btn = n.get('[data-testid="notice-undo-btn"]')
    expect(btn.attributes('disabled')).toBeDefined()
    expect(btn.attributes('title')).toContain('another 特征 now has this name')
    ann.undoDeletion()
    await flushPromises()
    expect(fake.batches).toHaveLength(1)                                                   // 只有删;撤销没写东西
    expect(ann.state!.features.filter(f => f.name === '空').map(f => f.id)).toEqual(['w-pc-1'])
  })

  it('删后在本机改名:改名换掉「最近一次」(删除那一行没了,换成 rename 那一行)', async () => {
    const { n, ann } = await setup()
    ann.deleteFeature('w-pc-5', new Set())
    await flushPromises()
    expect(ann.renameFeature('w-pc-1', '空')).toBe('ok')
    await flushPromises()
    expect(ann.lastDeletion).toBeNull()
    expect(n.find('[data-testid="notice-undo"]').exists()).toBe(false)
    expect(n.get('[data-testid="notice-to-text-kind"]').text()).toBe('rename')
  })

  it('保存时已不空(重读后另一台同步来了一个用它的框):什么都不写,也不留可撤的记录', async () => {
    const { ann } = await setup()
    // 第一批(改一个框的起止)被拒;重读到的标注里,另一台已给「空」画了一个框
    const synced = annRead()
    synced.state.charts[0].boxes.push({ id: 'b-upc-3', feature: 'w-pc-5', start: '2025-02-03', end: '2025-02-07' })
    fake.reject = synced
    ann.resizeBox('b-pc-1', '2025-01-06', '2025-01-09')
    ann.deleteFeature('w-pc-5', new Set())
    expect(ann.lastDeletion?.removed[0]).toMatchObject({ kind: 'feature', id: 'w-pc-5' })
    await flushPromises()
    expect(fake.batches).toEqual([])
    expect(ann.lastDeletion).toBeNull()
    expect(ann.state!.features.some(f => f.id === 'w-pc-5')).toBe(true)
  })
})
