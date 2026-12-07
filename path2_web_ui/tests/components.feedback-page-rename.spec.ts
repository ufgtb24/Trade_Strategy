// 侧栏 feedback 页特征组组头的 rename 与从反馈面板定位过来(components/FeedbackPage.vue、stores/atomLocate.ts、
// components/AnnotationNotices.vue;原子反馈 spec 第 7 节、第 1 节「定位到侧栏」):
// - rename:眼下点不了(它只换原话里的字、不改特征记录,保存时补建会把一样东西分成两个;`.scratch/feature-unification/spec.md`
//   第 6 节),点了不开那一行,悬停写明原因;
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
import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useAtomLocateStore } from '../src/stores/atomLocate'
import { usePanelsStore } from '../src/stores/panels'
import { useItemCollapseStore } from '../src/stores/itemCollapse'

const X = '持续放量'
const Y = '回吐过半'
const Z = '放量滞涨'
const noteOf = (ls: AnnLine[]) => ls.map(l => lineText(l)).join('\n')
const fbRec = (id: string, pattern: string, lines: AnnLine[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern, app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines, ...extra }) as any

/** X 用在:当前 pattern p 的 f-pc-1、f-pc-2(第二行还有 Y)、一个样本、pattern q 的 f-pc-4、盲看标记 f-pc-6;
 *  Y 另用在 f-pc-3;Z 只在样本和盲看标记里(侧栏没有它的组)。 */
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }, { name: 'q' }],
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
          ] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feedback: {}, sample: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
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

describe('rename', () => {
  it('眼下点不了:点了不开那一行、不存;悬停写明原因(中英两版)', async () => {
    const { page } = await setup()
    const btn = () => group(page, X).get('[data-testid="feedback-group-rename"]')
    expect(btn().text()).toBe('rename')
    expect(btn().attributes('disabled')).toBeDefined()
    expect(btn().attributes('title')).toContain('would make a new 特征 from the new words')
    await btn().trigger('click')
    await settle()
    expect(group(page, X).find('[data-testid="feedback-rename"]').exists()).toBe(false)
    expect(fake.batches).toEqual([])
    tipLang.value = 'zh'
    await nextTick()
    expect(btn().attributes('title')).toBe('rename：暂时点不了。它只换原话里的字、不改特征记录，下次保存就会按新字另建一个特征，'
      + '一样东西被分成两个。改名要连特征记录一起改，等特征改名做好（票 15）再开')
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
