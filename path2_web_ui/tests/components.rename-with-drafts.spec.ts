// 写着草稿时改名的界面(规格 `.scratch/feature-edit-complete/spec.md` 第一节;stores/annotation.ts 的「开着的草稿跟着改名」):
// - 原话编辑器:编辑器之外只把原子里的字换了时,光标、选区留在原来那个字的同一个位置上(焦点不在这一行也挪好);撤销栈
//   清空,Ctrl+Z 不会把旧名字带回来;
// - 侧栏组头的 rename、改名的 confirm:反馈面板开着时点得了;报的数把草稿算进去;rename、改名那一块、提示条的 undo / ok
//   都带 data-feedback-keep(点它们不算点反馈面板外);
// - 改名的 Enter、Esc 只管改名(不传到外面);做完、取消后焦点还回打开时那一行原话;
// - 选中的样本 note 有没存的改动时 confirm 不丢它;
// - 提示条:改名的 undo 在反馈面板开着时点得了、草稿一起换回;all to text 的 undo 照旧被挡,悬停写先存或关掉。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import { defineComponent, h, nextTick, ref } from 'vue'
import { bodyOf } from '../src/annotate/atomText'
import { lineText, type AnnLine, type AnnOp, type AnnRead } from '../src/annotate/model'
import { setText, type DraftLine } from '../src/annotate/draftLines'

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
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [],
  }
})

import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import FeedbackPage from '../src/components/FeedbackPage.vue'
import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useFeedbackStore } from '../src/stores/feedback'
import { useSampleNoteStore } from '../src/stores/sampleNote'
import { useBandCutStore } from '../src/stores/bandCut'
import { tipLang } from '../src/i18n/tipText'

const X = '持续放量', FID = 'w-pc-1'
const noteOf = (ls: AnnLine[]) => ls.map(l => lineText(l)).join('\n')
const fbRec = (id: string, lines: AnnLine[]) =>
  ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines }) as any

/** 特征 X;反馈 f-pc-1「平台上{X}」;样本 s-pc-8「回踩{X}」。 */
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [{ id: FID, name: X }], patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA', boxes: [],
        samples: [{ id: 's-pc-8', date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [], note: `回踩${X}`,
                    lines: [{ body: ['回踩', { atom: X }] }] }],
        feedback: [fbRec('f-pc-1', [{ body: ['平台上', { atom: X }] }])] }],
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
afterEach(() => { ws.forEach(w => w.unmount()); ws = []; document.body.innerHTML = '' })
beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  tipLang.value = 'en'
  fake.read = annRead()
  fake.batches = []
})

/** 一行草稿:字与原子(按字给出,依次在 text 里找第一个没用过的位置) */
function line(text: string, atoms: string[] = []): DraftLine {
  let from = 0
  const spans = atoms.map((a) => { const s = text.indexOf(a, from); from = s + a.length; return { s, e: s + a.length } })
  return { text, nodes: [], ...(spans.length ? { atoms: spans } : {}) }
}

describe('原话编辑器:改名时光标跟着挪', () => {
  async function mountEditor(start: DraftLine[]) {
    const lines = ref<DraftLine[]>(start)
    const cur = ref(0)
    const ops: LinesOps = {
      focus: (i) => { cur.value = i },
      setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
      split: () => {}, mergeUp: () => null,
      restore: (ls, c) => { lines.value = ls; cur.value = c },
    }
    const Host = defineComponent(() => () => h(LinesEditor, { lines: lines.value, cur: cur.value, ops, tid: 't' }))
    const w = mount(Host, { attachTo: document.body })
    ws.push(w)
    await flushPromises()
    const area = (k: number) => w.findAll('[data-testid="t-note"]')[k].element as HTMLTextAreaElement
    return { lines, area }
  }

  it('只把原子里的字换了:各行的选区留在原来那个字的同一个位置上,焦点不在那一行也挪好;Ctrl+Z 不带回旧名', async () => {
    const { lines, area } = await mountEditor([line(`先${X}再${X}了`, [X, X]), line(`又${X}`, [X])])
    const a0 = area(0), a1 = area(1)
    a1.focus()
    a1.setSelectionRange(1, 1)                                           // 第二行「又」后面(原子前面)
    a0.setSelectionRange(6, 6)                                           // 第一行「再」后面(焦点不在这一行)
    lines.value = [line('先放量再放量了', ['放量', '放量']), line('又放量', ['放量'])]   // 改名成「放量」
    await flushPromises()
    await nextTick()
    expect(a0.value).toBe('先放量再放量了')
    expect([a0.selectionStart, a0.selectionEnd]).toEqual([4, 4])
    expect([a1.selectionStart, a1.selectionEnd]).toEqual([1, 1])
    expect(a1.getAttribute('data-note-line')).not.toBeNull()
    a1.dispatchEvent(new KeyboardEvent('keydown', { key: 'z', ctrlKey: true, bubbles: true, cancelable: true }))
    await flushPromises()
    expect(lines.value.map(l => bodyOf(l.text, l.atoms))).toEqual([['先', { atom: '放量' }, '再', { atom: '放量' }, '了'],
                                                                     ['又', { atom: '放量' }]])
  })
})

describe('反馈面板开着时改名', () => {
  async function setup() {
    const ann = useAnnotationStore()
    await ann.load()
    ann.setCurrentPattern('p')
    const fb = useFeedbackStore()
    const page = mount(FeedbackPage, { attachTo: document.body })
    const notices = mount(AnnotationNotices, { attachTo: document.body })
    ws.push(page, notices)
    await settle()
    // 反馈面板开着(改 f-pc-1,另写了一行带引用的)
    fb.panel = { symbol: 'AAA', start: '2025-01-06', end: '2025-01-06', target: 'point', editingId: 'f-pc-1',
                 lines: [{ ...line(`平台上${X}`, [X]), base: { body: ['平台上', { atom: X }] } }, line(`又${X}`, [X])],
                 cur: 1, legacy: [], cuts: [], storedNew: true } as any
    await settle()
    return { ann, fb, page, notices }
  }
  const group = (w: VueWrapper) => w.find(`[data-testid="feedback-group"][data-key="feature:${X}"]`)

  it('rename 点得了、带 data-feedback-keep;报的数算进草稿;confirm 后草稿跟着换,Enter 只管改名,焦点还回原话那一行', async () => {
    const { ann, fb, page } = await setup()
    // 焦点在原话第二行(打开改名那一块时焦点所在的那一行)
    const note = document.createElement('textarea')
    note.setAttribute('data-note-line', '')
    document.body.appendChild(note)
    note.focus()
    const btn = group(page).get('[data-testid="feedback-group-rename"]')
    expect(btn.attributes('disabled')).toBeUndefined()
    expect(btn.attributes('data-feedback-keep')).toBeDefined()
    expect(btn.attributes('title')).toMatch(/^rename: change the name of this 特征 everywhere/)
    await btn.trigger('click')
    await settle()
    const row = group(page).get('[data-testid="rename-row"]')
    expect(row.attributes('data-feedback-keep')).toBeDefined()
    expect(row.get('[data-testid="rename-feedback"]').text()).toBe('feedback 2')     // f-pc-1 按草稿里的 2 处,不另算存下的 1 处
    expect(row.get('[data-testid="rename-samples"]').text()).toBe('samples 1')
    const input = row.get('[data-testid="rename-input"]')
    await input.setValue('放量')
    expect(row.get('[data-testid="rename-confirm"]').attributes('disabled')).toBeUndefined()
    const outer = vi.fn()
    window.addEventListener('keydown', outer)
    const ev = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })
    input.element.dispatchEvent(ev)
    window.removeEventListener('keydown', outer)
    await settle()
    expect(outer).not.toHaveBeenCalled()                                                // Enter 没传到外面
    expect(fb.panel).not.toBeNull()
    expect(fb.panel!.lines.map(l => bodyOf(l.text, l.atoms))).toEqual([['平台上', { atom: '放量' }], ['又', { atom: '放量' }]])
    expect(ann.state!.features.map(f => f.name)).toEqual(['放量'])
    expect(document.activeElement).toBe(note)                                           // 焦点还回原话
    // 提示条:改名的 undo 在面板开着时点得了,点了草稿一起换回
    const undo = ws[1].get('[data-testid="notice-to-text-undo"]')
    expect(undo.attributes('disabled')).toBeUndefined()
    expect(undo.attributes('data-feedback-keep')).toBeDefined()
    expect(ws[1].get('[data-testid="notice-to-text-ok"]').attributes('data-feedback-keep')).toBeDefined()
    await undo.trigger('click')
    await settle()
    expect(fb.panel!.lines.map(l => bodyOf(l.text, l.atoms))).toEqual([['平台上', { atom: X }], ['又', { atom: X }]])
    expect(ann.state!.features.map(f => f.name)).toEqual([X])
  })

  it('Esc 取消:不传到外面,什么都不改,焦点还回原话;all to text 的 undo 照旧被草稿挡', async () => {
    const { ann, page } = await setup()
    const note = document.createElement('textarea')
    note.setAttribute('data-note-line', '')
    document.body.appendChild(note)
    note.focus()
    await group(page).get('[data-testid="feedback-group-rename"]').trigger('click')
    await settle()
    const input = group(page).get('[data-testid="rename-input"]')
    const outer = vi.fn()
    window.addEventListener('keydown', outer)
    input.element.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    window.removeEventListener('keydown', outer)
    await settle()
    expect(outer).not.toHaveBeenCalled()
    expect(group(page).find('[data-testid="rename-row"]').exists()).toBe(false)
    expect(document.activeElement).toBe(note)
    expect(fake.batches).toEqual([])
    // all to text 的 undo:面板开着时点不了,悬停写先存或关掉
    useFeedbackStore().panel = null
    await settle()
    ann.atomToText(X, [FID])
    useFeedbackStore().panel = { symbol: 'AAA', start: '2025-01-06', end: '2025-01-06', target: 'point', lines: [line('')],
                                 cur: 0, legacy: [], cuts: [] } as any
    await settle()
    const undo = ws[1].get('[data-testid="notice-to-text-undo"]')
    expect(undo.attributes('disabled')).toBeDefined()
    expect(undo.attributes('title')).toMatch(/^save or close first: the feedback panel/)
  })
})

describe('cut 面板开着', () => {
  it('rename 点得了(cut 面板没有主动引用,不挡改名);all to text 照旧点不了', async () => {
    const ann = useAnnotationStore()
    await ann.load()
    ann.setCurrentPattern('p')
    useBandCutStore().draft = { symbol: 'AAA', lines: [{ text: '', nodes: [] }], cur: 0, cuts: [], instanceId: 'x',
                                notePrefilled: '', place: { target: 'point', start: '2025-01-06', end: '2025-01-06' } } as any
    const page = mount(FeedbackPage, { attachTo: document.body })
    ws.push(page)
    await settle()
    const g = page.get(`[data-testid="feedback-group"][data-key="feature:${X}"]`)
    expect(g.get('[data-testid="feedback-group-rename"]').attributes('disabled')).toBeUndefined()
    expect(g.get('[data-testid="feedback-group-to-text"]').attributes('disabled')).toBeDefined()
    expect(g.get('[data-testid="feedback-group-to-text"]').attributes('title')).toMatch(/^save or close first: the cut panel/)
  })
})

describe('features 页与样本 note', () => {
  it('rename 带 data-feedback-keep;选中的样本 note 有没存的改动时 confirm 不丢它,里面的字跟着换', async () => {
    const ann = useAnnotationStore()
    await ann.load()
    ann.setCurrentPattern('p')
    const sn = useSampleNoteStore()
    ann.selectSample('s-pc-8', { keepTab: true })
    await settle()
    sn.draft = { ...sn.draft!, lines: [line(`回踩${X}了`, [X])] }
    await settle()
    expect(sn.dirty).toBe(true)
    const w = mount(FeaturesPanel, { attachTo: document.body })
    ws.push(w)
    await settle()
    const pen = w.get('[data-testid="rename"]')
    expect(pen.attributes('data-feedback-keep')).toBeDefined()
    await pen.trigger('click')
    await settle()
    expect(w.get('[data-testid="rename-samples"]').text()).toBe('samples 1')
    await w.get('[data-testid="rename-input"]').setValue('放量')
    await w.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(sn.draft!.lines.map(l => bodyOf(l.text, l.atoms))).toEqual([['回踩', { atom: '放量' }, '了']])
    expect(sn.dirty).toBe(true)
  })
})
