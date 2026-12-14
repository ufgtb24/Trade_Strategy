// features 页条目的收起与展开(components/FeaturesPanel.vue + stores/itemCollapse.ts):
// - 初始每块都收起:只留名字这一行,定义藏起来(只藏不拆)、已合并的那几行不显示;定义还空着的写 def null;
// - 小三角点开、再点收起;页头 collapse all / expand all 一次全收、全展;重新挂上(切页签回来)状态还在;
// - 收起时选 merge 目标,预览行照常出现;定义写到一半收起再展开,字还在;悬停两版。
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
      const next = model.applyOps(fake.read, ops)
      fake.read = { ...next }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'

// 横盘:有定义,名下并进过「盘整」;放量:定义还空着
function annRead(): AnnRead {
  const box = { id: 'b-pc-1', symbol: 'AAA', feature: 'w-pc-7', start: '2025-01-06', end: '2025-01-10' }
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-9', name: '横盘', definition: '价格在窄幅里走' }, { id: 'w-pc-8', name: '放量' }],
      patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA', boxes: [{ id: 'b-pc-1', feature: 'w-pc-9', start: '2025-01-06', end: '2025-01-10' }],
                 samples: [], feedback: [] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true },
    merges: [{ ref: 'pc-1#0', machine: 'pc', ts: '2025-02-01T00:00:00Z', feature: { id: 'w-pc-7', name: '盘整' }, into: 'w-pc-9',
               boxes: [{ id: 'b-pc-1', before: box, after: { ...box, feature: 'w-pc-9' } }] }],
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
const tri = (w: VueWrapper<any>, name: string) => blk(w, name).get('[data-testid="feature-collapse"]')
/** 定义那一格看不看得见(v-show:收起时 display: none) */
const defShown = (w: VueWrapper<any>, name: string) => (blk(w, name).get('.fnd-def').element as HTMLElement).style.display !== 'none'
const all = (w: VueWrapper<any>) => w.get('[data-testid="features-collapse-all"]')

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
  document.body.innerHTML = ''
})

describe('features 页:收起与展开', () => {
  it('初始都收起:定义藏着、已合并的行不显示;定义空着的写 def null,有定义的不写;名字行的改名、merge、用量(空着的是 delete)照常', async () => {
    const w = await setup()
    for (const name of ['横盘', '放量']) {
      expect(blk(w, name).attributes('data-collapsed')).toBe('true')
      expect(tri(w, name).text()).toBe('▸')
      expect(defShown(w, name)).toBe(false)
      expect(blk(w, name).find('[data-testid="rename"]').exists()).toBe(true)
      expect(blk(w, name).find('[data-testid="merge-select"]').exists()).toBe(true)
    }
    // 用量照常;放量空着,在 empty 段,用量那里换成 delete
    expect(blk(w, '横盘').find('[data-testid="usage"]').exists()).toBe(true)
    expect(blk(w, '放量').find('[data-testid="feature-delete"]').exists()).toBe(true)
    expect(blk(w, '横盘').find('[data-testid="merged-盘整"]').exists()).toBe(false)
    expect(blk(w, '横盘').find('[data-testid="def-null"]').exists()).toBe(false)
    const mark = blk(w, '放量').get('[data-testid="def-null"]')
    expect(mark.text()).toBe('def null')
    expect(mark.attributes('title')).toBe('def null: this 特征 has no 定义 yet')
    expect(all(w).text()).toBe('expand all')
    w.unmount()
  })

  it('小三角:点开显示定义与已合并的行、def null 没了;再点收起;只动这一块', async () => {
    const w = await setup()
    await tri(w, '横盘').trigger('click')
    expect(blk(w, '横盘').attributes('data-collapsed')).toBe('false')
    expect(tri(w, '横盘').text()).toBe('▾')
    expect(defShown(w, '横盘')).toBe(true)
    expect(blk(w, '横盘').get('[data-testid="definition-text"]').text()).toBe('价格在窄幅里走')
    expect(blk(w, '横盘').find('[data-testid="merged-盘整"]').exists()).toBe(true)
    expect(blk(w, '放量').attributes('data-collapsed')).toBe('true')
    expect(all(w).text()).toBe('collapse all')
    await tri(w, '放量').trigger('click')
    expect(blk(w, '放量').find('[data-testid="def-null"]').exists()).toBe(false)
    expect(defShown(w, '放量')).toBe(true)
    await tri(w, '横盘').trigger('click')
    expect(defShown(w, '横盘')).toBe(false)
    expect(blk(w, '横盘').find('[data-testid="merged-盘整"]').exists()).toBe(false)
    w.unmount()
  })

  it('页头按钮:expand all 全展、collapse all 全收;重新挂上(切页签回来)和新开 store(刷新)后状态还在', async () => {
    let w = await setup()
    await all(w).trigger('click')
    expect(all(w).text()).toBe('collapse all')
    expect(['横盘', '放量'].map(n => blk(w, n).attributes('data-collapsed'))).toEqual(['false', 'false'])
    await tri(w, '放量').trigger('click')
    w.unmount()
    w = mount(FeaturesPanel, { attachTo: document.body })
    await flushPromises()
    expect(['横盘', '放量'].map(n => blk(w, n).attributes('data-collapsed'))).toEqual(['false', 'true'])
    w.unmount()
    setActivePinia(createPinia())
    w = await setup()
    expect(['横盘', '放量'].map(n => blk(w, n).attributes('data-collapsed'))).toEqual(['false', 'true'])
    await all(w).trigger('click')
    expect(['横盘', '放量'].map(n => blk(w, n).attributes('data-collapsed'))).toEqual(['true', 'true'])
    expect(all(w).text()).toBe('expand all')
    w.unmount()
  })

  it('收起时选 merge 目标:预览行照常出现,cancel 收回', async () => {
    const w = await setup()
    await blk(w, '放量').get('[data-testid="merge-select"]').setValue('w-pc-9')
    expect(blk(w, '放量').attributes('data-collapsed')).toBe('true')
    const preview = blk(w, '放量').get('[data-testid="merge-preview"]')
    expect(preview.find('[data-testid="merge-apply"]').exists()).toBe(true)
    await preview.findAll('button').find(b => b.text() === 'cancel')!.trigger('click')
    expect(blk(w, '放量').find('[data-testid="merge-preview"]').exists()).toBe(false)
    w.unmount()
  })

  it('定义写到一半收起再展开:字还在(收起只藏不拆)', async () => {
    const w = await setup()
    await tri(w, '放量').trigger('click')
    const area = () => blk(w, '放量').get('[data-testid="definition-input"]')
    ;(area().element as HTMLTextAreaElement).value = '成交量比前几天大'
    await area().trigger('input')
    await tri(w, '放量').trigger('click')
    expect(defShown(w, '放量')).toBe(false)
    await tri(w, '放量').trigger('click')
    expect((area().element as HTMLTextAreaElement).value).toBe('成交量比前几天大')
    w.unmount()
  })

  it('悬停两版:小三角、页头按钮、def null', async () => {
    const w = await setup()
    expect(tri(w, '横盘').attributes('title')).toBe('expand: show the 定义 and the merges of this 特征')
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(tri(w, '横盘').attributes('title')).toBe('展开：显示这个特征的定义和 merge 记录')
      expect(all(w).attributes('title')).toBe('expand all：把这一页的每个特征都展开；以后新加的也先展开')
      expect(blk(w, '放量').get('[data-testid="def-null"]').attributes('title')).toBe('def null：这个特征还没写定义')
      await tri(w, '横盘').trigger('click')
      expect(tri(w, '横盘').attributes('title')).toBe('收起：只留这个特征名字的这一行（记在这个浏览器里）')
      expect(all(w).attributes('title')).toBe('collapse all：把这一页的每个特征都收起；以后新加的也先收起')
    } finally { tipLang.value = 'en' }
    w.unmount()
  })
})
