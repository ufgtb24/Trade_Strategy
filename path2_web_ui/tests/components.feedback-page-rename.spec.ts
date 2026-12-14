// 侧栏 feedback 页特征组组头的 rename 与从反馈面板定位过来(components/FeedbackPage.vue、components/FeatureRename.vue、
// stores/atomLocate.ts、components/AnnotationNotices.vue;原子反馈 spec 第 7 节、第 1 节「定位到侧栏」,
// `.scratch/feature-unification/spec.md` 第 6 节「上一份 spec 侧栏组头的 `rename` 并进特征改名」):
// - rename 就是特征改名:点了在组头下开改名的确认,和特征页的 rename 是同一块(同样的数、同一批);确认后特征名与各处主动
//   引用的字一起换,定位到新名字的那一组,图上方 rename … undo,撤销后逐字恢复;改成别的特征现在的名字换成合并的预览
//   (Enter 不并,点 merge 才并;并后图上方 merge … undo 撤回逐字恢复);组没接上特征时点不了,悬停写明(中英两版);开着的对照窗认的是这个特征时改名、撤销后跟上它现在的名字;
// - 定位:canLocate 只认当前 pattern 里用户自己挑的反馈里用到的原子(落进它指的特征那一组);locate 把标注侧栏展开、
//   切到 feedback 页,那一页把那一组展开、标出来,过一会儿标记消失;没有组的原子不做事。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import { nextTick } from 'vue'
import { tipLang } from '../src/i18n/tipText'
import { lineText, type AnnLine, type AnnOp, type AnnRead } from '../src/annotate/model'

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
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [],
  }
})

import FeedbackPage from '../src/components/FeedbackPage.vue'
import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import FeatureRename from '../src/components/FeatureRename.vue'
import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useAtomLocateStore } from '../src/stores/atomLocate'
import { useAtomPeekStore } from '../src/stores/atomPeek'
import { usePanelsStore } from '../src/stores/panels'
import { useItemCollapseStore } from '../src/stores/itemCollapse'

const X = '持续放量'
const Y = '回吐过半'
const Z = '放量滞涨'
const W = '新说法'
const noteOf = (ls: AnnLine[]) => ls.map(l => lineText(l)).join('\n')
const fbRec = (id: string, pattern: string, lines: AnnLine[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern, app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines, ...extra }) as any

/** X、Y 是特征;X 用在:当前 pattern p 的 f-pc-1、f-pc-2(第二行还有 Y)、一个样本、pattern q 的 f-pc-4、盲看标记 f-pc-6;
 *  Y 另用在 f-pc-3;Z 只在样本和盲看标记里(侧栏没有它的组);W 还没有特征记录(f-pc-7,组没接上特征)。 */
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [{ id: 'w-pc-1', name: X }, { id: 'w-pc-2', name: Y }],
      patterns: [{ name: 'p' }, { name: 'q' }],
      charts: [
        { symbol: 'AAA', boxes: [],
          samples: [{ id: 's-pc-8', date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [],
                      note: `回踩${X}${Z}`, lines: [{ body: ['回踩', { atom: X }, { atom: Z }] }] }],
          feedback: [
            fbRec('f-pc-1', 'p', [{ body: ['平台上', { atom: X }] }]),
            fbRec('f-pc-2', 'p', [{ body: [{ atom: X }] }, { body: ['又', { atom: Y }] }]),
            fbRec('f-pc-3', 'p', [{ body: [{ atom: Y }] }]),
            fbRec('f-pc-4', 'q', [{ body: [{ atom: X }] }]),
            fbRec('f-pc-6', 'p', [{ body: [{ atom: X }, { atom: Z }] }], { source: 'random', answer: 'neg' }),
            fbRec('f-pc-7', 'p', [{ body: [{ atom: W }] }]),
          ] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, feedback: {}, sample: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
  await flushPromises()
}
let ws: VueWrapper[] = []
async function setup() {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const page = mount(FeedbackPage, { attachTo: document.body })
  const notices = mount(AnnotationNotices)
  ws = [page, notices]
  await settle()
  return { ann, page, notices }
}
const group = (w: VueWrapper, atom: string) => w.find(`[data-testid="feedback-group"][data-key="feature:${atom}"]`)

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  fake.read = annRead()
  fake.batches = []
})
afterEach(() => { ws.forEach(w => w.unmount()); ws = [] })

const RENAME_TIP_ZH = 'rename：在各处改这个特征的特征名：所有图上它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字'
  + '一起换；先报处数再确认；可撤'
const counts = (w: Pick<VueWrapper, 'get'>) => ['feedback', 'samples', 'blind-kept', 'unmarked', 'fixed']
  .map(k => w.get(`[data-testid="rename-${k}"]`).text())

describe('rename', () => {
  it('开改名的确认:报会换几处(feedback、samples)与盲看标记里不动的;确认后一批改名、定位到新的那一组;撤销后逐字恢复', async () => {
    const { ann, page, notices } = await setup()
    const btn = group(page, X).get('[data-testid="feedback-group-rename"]')
    expect(btn.attributes('disabled')).toBeUndefined()
    await btn.trigger('click')
    await settle()
    const row = group(page, X).get('[data-testid="rename-row"]')
    expect(group(page, X).findComponent(FeatureRename).exists()).toBe(true)
    expect(counts(row)).toEqual(['feedback 3', 'samples 1', 'blind_kept 1', 'unmarked 0', 'fixed 0'])
    expect(row.find('[data-testid="rename-mark-first"]').exists()).toBe(false)
    expect((row.get('[data-testid="rename-input"]').element as HTMLInputElement).value).toBe(X)
    await row.get('[data-testid="rename-input"]').setValue('一直放量')
    await row.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(fake.batches).toHaveLength(1)
    // 同一批后面接着保存时补建的两条(Z、W 还没有特征记录)
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}`)).toEqual(['feature:w-pc-1', 'feedback:f-pc-1', 'feedback:f-pc-2',
                                                                         'feedback:f-pc-4', 'sample:s-pc-8', 'feature:w-pc-20', 'feature:w-pc-21'])
    expect(fake.batches[0].slice(5).map((o: AnnOp) => o.value.name)).toEqual([Z, W])
    expect(ann.state!.features[0].name).toBe('一直放量')
    expect(group(page, X).exists()).toBe(false)
    expect(group(page, '一直放量').attributes('data-located')).toBe('true')
    expect(notices.get('[data-testid="notice-to-text-kind"]').text()).toBe('rename')
    expect(notices.get('[data-testid="notice-to-text-to"]').text()).toBe('一直放量')
    expect(notices.get('[data-testid="notice-to-text-places"]').text()).toBe('places 4')
    await notices.get('[data-testid="notice-to-text-undo"]').trigger('click')
    await settle()
    expect(fake.read.state.charts).toEqual(annRead().state.charts)
    expect(fake.read.state.features[0]).toEqual({ id: 'w-pc-1', name: X })
    expect(group(page, X).exists()).toBe(true)
  })

  it('和特征页的 rename 是同一块、同一批', async () => {
    const one = await setup()
    await group(one.page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    const fromGroup = counts(group(one.page, X).get('[data-testid="rename-row"]'))
    await group(one.page, X).get('[data-testid="rename-input"]').setValue('一直放量')
    await group(one.page, X).get('[data-testid="rename-input"]').trigger('keydown', { key: 'Enter' })
    await settle()
    const batch = fake.batches[0]
    ws.forEach(w => w.unmount())
    setActivePinia(createPinia())
    fake.read = annRead()
    fake.batches = []
    const ann = useAnnotationStore()
    await ann.load()
    const fp = mount(FeaturesPanel, { attachTo: document.body })
    ws = [fp]
    await settle()
    await fp.get(`[data-testid="feature-${X}"]`).get('[data-testid="rename"]').trigger('click')
    await settle()
    const row = fp.get(`[data-testid="feature-${X}"]`).get('[data-testid="rename-row"]')
    expect(counts(row)).toEqual(fromGroup)
    await row.get('[data-testid="rename-input"]').setValue('一直放量')
    await row.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(fake.batches).toEqual([batch])
  })

  it('开着的对照窗认的是这个特征:改名后跟上新名字,撤销后换回;认的是别的特征时不动', async () => {
    const { page, notices } = await setup()
    const peek = useAtomPeekStore()
    peek.open(X)
    const ids = [...peek.ids]
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    await group(page, X).get('[data-testid="rename-input"]').setValue('一直放量')
    await group(page, X).get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(peek.name).toBe('一直放量')
    expect(peek.ids).toEqual(ids)
    await notices.get('[data-testid="notice-to-text-undo"]').trigger('click')
    await settle()
    expect(peek.name).toBe(X)
    peek.open(Y)
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    await group(page, X).get('[data-testid="rename-input"]').setValue('一直放量')
    await group(page, X).get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(peek.name).toBe(Y)
  })

  it('改成别的特征现在的名字:换成合并的预览(两边的数),Enter 不并;cancel 收起、什么都不存', async () => {
    const { page } = await setup()
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    const row = group(page, X).get('[data-testid="rename-row"]')
    await row.get('[data-testid="rename-input"]').setValue(Y)
    expect(row.find('[data-testid="rename-confirm"]').exists()).toBe(false)
    const pv = row.get('[data-testid="merge-preview"]')
    expect(pv.get('[data-testid="merge-from-marked"]').text()).toBe('marked×5')   // f-pc-1、2、4、样本、盲看标记
    expect(pv.get('[data-testid="merge-from-blind"]').text()).toBe('blind_kept×1')
    expect(pv.get('[data-testid="merge-into-marked"]').text()).toBe('marked×2')
    expect(pv.get('[data-testid="merge-apply"]').attributes('title')).toMatch(/^this name belongs to another 特征/)
    await row.get('[data-testid="rename-input"]').trigger('keydown', { key: 'Enter' })
    await settle()
    expect(fake.batches).toEqual([])
    await pv.get('[data-testid="merge-cancel"]').trigger('click')
    await settle()
    expect(group(page, X).find('[data-testid="rename-row"]').exists()).toBe(false)
    expect(fake.batches).toEqual([])
  })

  it('改成别的特征现在的名字再点 merge:并进它,原话里写着它的字换成留下那个的名字;图上方 merge … undo 撤回后逐字恢复', async () => {
    const { ann, page, notices } = await setup()
    const before = structuredClone(fake.read.state)
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    const row = group(page, X).get('[data-testid="rename-row"]')
    await row.get('[data-testid="rename-input"]').setValue(Y)
    await row.get('[data-testid="merge-apply"]').trigger('click')
    await ann.flushed()
    await settle()
    expect(fake.batches).toHaveLength(1)
    expect(fake.read.state.features.map((f: any) => f.name)).toEqual([Y, Z, W])     // 同一批照常补建 Z、W
    const fb = (id: string) => fake.read.state.charts[0].feedback.find((f: any) => f.id === id)
    expect(fb('f-pc-1').lines[0].body).toEqual(['平台上', { atom: Y }])
    expect(fb('f-pc-4').lines[0].body).toEqual([{ atom: Y }])
    expect(fb('f-pc-6').lines[0].body).toEqual([{ atom: X }, { atom: Z }])          // 盲看标记不动
    const n = notices.get('[data-testid="notice-merge"]')
    expect(n.get('[data-testid="notice-merge-from"]').text()).toBe(X)
    expect(n.get('[data-testid="notice-merge-into"]').text()).toBe(Y)
    expect(n.get('[data-testid="notice-merge-places"]').text()).toBe('places 4')
    await n.get('[data-testid="notice-merge-undo"]').trigger('click')
    await ann.flushed()
    await settle()
    expect(fake.read.state.charts).toEqual(before.charts)
    expect(fake.read.state.features.map((f: any) => f.name).sort()).toEqual([X, Y, Z, W].sort())
    expect(notices.find('[data-testid="notice-merge"]').exists()).toBe(false)
  })

  it('悬停中英两版;组没接上特征时点不了,悬停写明', async () => {
    const { page } = await setup()
    const btn = group(page, X).get('[data-testid="feedback-group-rename"]')
    const off = group(page, W).get('[data-testid="feedback-group-rename"]')
    expect(off.attributes('disabled')).toBeDefined()
    expect(off.attributes('title')).toContain('not connected to any 特征')
    await off.trigger('click')
    await settle()
    expect(group(page, W).find('[data-testid="rename-row"]').exists()).toBe(false)
    tipLang.value = 'zh'
    await nextTick()
    expect(btn.attributes('title')).toBe(RENAME_TIP_ZH)
    expect(off.attributes('title')).toBe('rename：点不了——这几个字没接上任何特征（没有特征现在叫、也没有特征以前叫过这个名字），'
      + '没有可改名的特征')
    tipLang.value = 'en'
  })
})

describe('定位到侧栏的那一组', () => {
  it('只认当前 pattern 里用户自己挑的反馈里用到的原子;没有组的不做事', async () => {
    const { ann } = await setup()
    const loc = useAtomLocateStore()
    expect(loc.canLocate(X)).toBe(true)
    expect(loc.canLocate(Z)).toBe(false)                                          // 只在样本和盲看标记里
    expect(loc.canLocate('没用过')).toBe(false)
    ann.tab = 'selection'
    expect(loc.locate(Z)).toBe(false)
    expect(ann.tab).toBe('selection')
    expect(loc.pending).toBeNull()
  })

  it('locate:标注侧栏展开、切到 feedback 页;那一组展开、标出来,过一会儿标记消失;别的组不动', async () => {
    const { ann, page } = await setup()
    const loc = useAtomLocateStore()
    const panels = usePanelsStore()
    panels.annCollapsed = true
    ann.tab = 'selection'
    useItemCollapseStore().setAll('feedback', 'p', true)                          // 先全收起
    await settle()
    expect(group(page, X).attributes('data-collapsed')).toBe('true')
    vi.useFakeTimers()
    try {
      expect(loc.locate(X)).toBe(true)
      expect(panels.annCollapsed).toBe(false)
      expect(ann.tab).toBe('feedback')
      await flushPromises()
      expect(group(page, X).attributes('data-collapsed')).toBe('false')
      expect(group(page, X).attributes('data-located')).toBe('true')
      expect(group(page, Y).attributes('data-collapsed')).toBe('true')
      expect(group(page, Y).attributes('data-located')).toBe('false')
      expect(loc.pending).toBeNull()                                              // 请求取走了
      vi.advanceTimersByTime(2000)
      await flushPromises()
      expect(group(page, X).attributes('data-located')).toBe('false')
      expect(group(page, X).attributes('data-collapsed')).toBe('false')           // 展开留着
    } finally { vi.useRealTimers() }
  })

  it('那一页这时才挂上:挂上时取走请求、照样标出来', async () => {
    const ann = useAnnotationStore()
    await ann.load()
    ann.setCurrentPattern('p')
    const loc = useAtomLocateStore()
    useItemCollapseStore().setAll('feedback', 'p', true)
    expect(loc.locate(Y)).toBe(true)
    const page = mount(FeedbackPage, { attachTo: document.body })
    ws = [page]
    await settle()
    expect(group(page, Y).attributes('data-located')).toBe('true')
    expect(group(page, Y).attributes('data-collapsed')).toBe('false')
  })
})
