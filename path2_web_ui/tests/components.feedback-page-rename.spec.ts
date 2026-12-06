// 侧栏 feedback 页原子组组头的 rename 与从反馈面板定位过来(components/FeedbackPage.vue、stores/atomLocate.ts、
// components/AnnotationNotices.vue;原子反馈 spec 第 7 节、第 1 节「定位到侧栏」):
// - rename:点了在组头下开一行,输入框先填着原来的字、取得焦点;四类处数;新字为空或没变时 confirm 点不了;新字已经是
//   另一个原子的字时写 merge n;confirm 一批存完(盲看标记留着旧字),这一组换成新字的那一组并定位过去,图上方一行
//   rename 旧 → 新 places n,undo 换回;和 all to text 同时只开一行;Enter 确认、Esc 不改;
// - 定位:canLocate 只认当前 pattern 里用户自己挑的反馈里用到的原子;locate 把标注侧栏展开、切到 feedback 页,那一页把
//   那一组展开、标出来,过一会儿标记消失;没有组的原子不做事。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnLine, AnnOp, AnnRead } from '../src/annotate/model'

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

const X = '持续放量'
const Y = '回吐过半'
const Z = '放量滞涨'
const noteOf = (ls: AnnLine[]) => ls.map(l => l.body.map(e => (typeof e === 'string' ? e : e.atom)).join('')).join('\n')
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
const group = (w: VueWrapper, atom: string) => w.find(`[data-testid="feedback-group"][data-key="atom:${atom}"]`)
const atomsIn = (id: string) => fake.read.state.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples])
  .find((x: any) => x.id === id).lines.flatMap((l: any) => l.body.filter((e: any) => typeof e !== 'string').map((e: any) => e.atom))

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  fake.read = annRead()
  fake.batches = []
})
afterEach(() => { ws.forEach(w => w.unmount()); ws = [] })

describe('rename', () => {
  it('开一行:输入框先填着原来的字、取得焦点;四类处数;没变、为空时 confirm 点不了;和 all to text 同时只开一行', async () => {
    const { page } = await setup()
    const g = () => group(page, X)
    expect(g().get('[data-testid="feedback-group-rename"]').text()).toBe('rename')
    await g().get('[data-testid="feedback-group-to-text"]').trigger('click')
    expect(g().find('[data-testid="feedback-to-text-confirm"]').exists()).toBe(true)
    await g().get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    expect(g().find('[data-testid="feedback-to-text-confirm"]').exists()).toBe(false)
    const input = g().get('[data-testid="feedback-rename-input"]')
    expect((input.element as HTMLInputElement).value).toBe(X)
    expect(document.activeElement).toBe(input.element)
    expect(['group', 'samples', 'other', 'blind'].map(k => g().get(`[data-testid="feedback-rename-${k}"]`).text()))
      .toEqual(['group 2', 'samples 1', 'other_patterns 1', 'blind_kept 1'])
    const confirm = () => g().get('[data-testid="feedback-rename-confirm"]')
    expect(confirm().attributes('disabled')).toBeDefined()                       // 没变
    await input.setValue('   ')
    expect(confirm().attributes('disabled')).toBeDefined()                       // 为空
    await input.setValue(' 缓慢放量 ')
    expect(confirm().attributes('disabled')).toBeUndefined()
    expect(g().find('[data-testid="feedback-rename-merge"]').exists()).toBe(false)
    await input.setValue(Y)                                                       // 已经是另一个原子:写它用在几处
    expect(g().get('[data-testid="feedback-rename-merge"]').text()).toBe('merge 2')
    await g().get('[data-testid="feedback-group-to-text"]').trigger('click')     // 换成 all to text:改字那一行收起
    expect(g().find('[data-testid="feedback-rename"]').exists()).toBe(false)
    expect(fake.batches).toEqual([])
  })

  it('confirm:一批存完,盲看标记留着旧字;这一组换成新字的那一组并定位过去;图上方 rename 旧 → 新,undo 换回', async () => {
    const { ann, page, notices } = await setup()
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    await group(page, X).get('[data-testid="feedback-rename-input"]').setValue(' 缓慢放量 ')
    await group(page, X).get('[data-testid="feedback-rename-confirm"]').trigger('click')
    await ann.flushed()
    await settle()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}`)).toEqual([
      'feedback:f-pc-1', 'feedback:f-pc-2', 'feedback:f-pc-4', 'sample:s-pc-8'])
    expect(atomsIn('f-pc-1')).toEqual(['缓慢放量'])
    expect(atomsIn('f-pc-2')).toEqual(['缓慢放量', Y])
    expect(atomsIn('s-pc-8')).toEqual(['缓慢放量', Z])
    expect(atomsIn('f-pc-6')).toEqual([X, Z])                                     // 盲看标记照原样
    expect(fake.read.state.charts[0].feedback[0].note).toBe('平台上缓慢放量')      // 原话跟着变
    expect(group(page, X).exists()).toBe(false)
    const moved = group(page, '缓慢放量')
    expect(moved.attributes('data-places')).toBe('2')
    expect(moved.attributes('data-collapsed')).toBe('false')                      // 定位过去:展开、标出来
    expect(moved.attributes('data-located')).toBe('true')
    const bar = notices.get('[data-testid="notice-to-text"]')
    expect(bar.get('[data-testid="notice-to-text-kind"]').text()).toBe('rename')
    expect(bar.get('[data-testid="notice-to-text-atom"]').text()).toBe(X)
    expect(bar.get('[data-testid="notice-to-text-to"]').text()).toBe('缓慢放量')
    expect(bar.text()).toContain('places 4')
    await bar.get('[data-testid="notice-to-text-undo"]').trigger('click')
    await ann.flushed()
    await settle()
    expect(atomsIn('f-pc-1')).toEqual([X])
    expect(atomsIn('s-pc-8')).toEqual([X, Z])
    expect(fake.read.state.charts[0].feedback[0].note).toBe(`平台上${X}`)
    expect(group(page, X).attributes('data-places')).toBe('2')
    expect(notices.find('[data-testid="notice-to-text"]').exists()).toBe(false)
  })

  it('并进另一个原子:两组成一组;输入框里 Enter 等于 confirm、Esc 等于 cancel', async () => {
    const { ann, page } = await setup()
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    await group(page, X).get('[data-testid="feedback-rename-input"]').trigger('keydown', { key: 'Escape' })
    expect(group(page, X).find('[data-testid="feedback-rename"]').exists()).toBe(false)
    await group(page, X).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    const input = group(page, X).get('[data-testid="feedback-rename-input"]')
    await input.setValue(Y)
    await input.trigger('keydown', { key: 'Enter' })
    await ann.flushed()
    await settle()
    expect(group(page, X).exists()).toBe(false)
    expect(group(page, Y).attributes('data-places')).toBe('3')                    // f-pc-1、f-pc-2、f-pc-3
    expect(atomsIn('f-pc-2')).toEqual([Y, Y])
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
    expect(group(page, X).attributes('data-collapsed')).toBe('true')              // 组初始收起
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
    expect(loc.locate(Y)).toBe(true)
    const page = mount(FeedbackPage, { attachTo: document.body })
    ws = [page]
    await settle()
    expect(group(page, Y).attributes('data-located')).toBe('true')
    expect(group(page, Y).attributes('data-collapsed')).toBe('false')
  })
})
