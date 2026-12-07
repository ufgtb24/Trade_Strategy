// 原话编辑器里打开同原子的对照窗的两个入口(src/components/LinesEditor.vue;原子反馈 spec 第 1 节「对照窗」):
// - 工具行 `places n`:光标挨着或落在一个原子上时可点,n 是写着这几个字的主动引用用过几处;点了交给宿主的 openPlaces,
//   字、光标不动;没挨着原子写 places、是灰的;还没在哪一处存下的原子(n 为 0)也是灰的;宿主没给 openPlaces 时没有这个按钮;
// - 提示列表里特征那几条右边的处数:这个特征在原话里有主动引用时能点,点了按写下的字交给 openPlaces,不挑这一条,
//   列表还开着、之后照常能挑;只有自动匹配的特征、整行的处数不能点。
// - 工具行 `locate`(定位到侧栏 feedback 页里这个原子的那一组):光标挨着一个在侧栏有组的原子时可点,点了交给宿主,
//   字、光标不动;没挨着原子、这个原子没有组时是灰的,悬停写原因;宿主没给时没有这个按钮。
// 真实浏览器里的整套流程见 e2e/feedback-atom-peek.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, toStoredLines, type DraftLine } from '../src/annotate/draftLines'
import { buildHintPool, type HintSource } from '../src/annotate/hints'
import { lineText, type AnnFeedback, type AnnLine, type AnnState } from '../src/annotate/model'

const fb = (id: string, lines: AnnLine[], start = '2025-01-06'): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start, end: start, target: 'point', source: 'picked', lines,
  note: lines.map(l => lineText(l)).join('\n'),
})
const STATE: AnnState = {
  machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }], features: [{ id: 'w-pc-1', name: '放量阳线' }],
  charts: [{ symbol: 'BBB', boxes: [], samples: [], feedback: [
    fb('f-pc-1', [{ body: [{ atom: '放量突破' }, '后回落'] }], '2025-01-06'),
    fb('f-pc-2', [{ body: [{ atom: '放量突破' }] }], '2025-01-09'),
    fb('f-pc-3', [{ body: ['放量之后回落'] }, { body: ['放量阳线'] }]),
  ] }],
}
const SOURCE: HintSource = { pool: buildHintPool({ state: STATE }), pattern: 'p', selfId: null }

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null })

/** 装一个编辑器;opened 记着交给宿主的 openPlaces。 */
async function mountEditor(start: DraftLine[], withPlaces = true, groups: string[] | null = null) {
  const lines = ref<DraftLine[]>(start)
  const cur = ref(0)
  const opened: string[] = []
  const located: string[] = []
  const ops: LinesOps = {
    focus: (i) => { cur.value = i },
    setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
    split: (i, at) => { lines.value = splitLine(lines.value, i, at); cur.value = i + 1 },
    mergeUp: (i) => { const r = mergeUp(lines.value, i); if (!r) return null; lines.value = r.lines; return r.caret },
    restore: (ls, c) => { lines.value = ls; cur.value = c },
    pickLine: () => 0,
  }
  const Host = defineComponent(() => () => h(LinesEditor, {
    lines: lines.value, cur: cur.value, ops, tid: 't', hints: SOURCE, holdEsc: () => () => {},
    ...(withPlaces ? { openPlaces: (a: string) => { opened.push(a) } } : {}),
    ...(groups ? { locate: { can: (a: string) => groups.includes(a), go: (a: string) => { located.push(a) } } } : {}),
  }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { opened, located, body: () => toStoredLines(lines.value).map(l => l.body) }
}
const area = () => w!.find('[data-testid="t-note"]').element as HTMLTextAreaElement
const btn = () => w!.find('[data-testid="t-places"]')
async function place(s: number) {
  const el = area()
  el.focus()
  el.setSelectionRange(s, s)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}
async function type(value: string, caret: number) {
  const el = area()
  el.value = value
  el.setSelectionRange(caret, caret)
  el.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}
const LINE: DraftLine[] = [{ text: '先放量突破了', nodes: [], atoms: [{ s: 1, e: 5 }] }]

describe('工具行 places n', () => {
  it('没挨着原子:写 places、灰的;挨着(前后都算)或落在里面:places 2,点了交给 openPlaces,字和光标不动', async () => {
    const { opened, body } = await mountEditor(LINE.map(l => ({ ...l })))
    await place(0)
    expect(btn().text()).toBe('places')
    expect(btn().attributes('disabled')).toBeDefined()
    for (const at of [1, 3, 5]) {
      await place(at)
      expect(btn().text()).toBe('places 2')
      expect(btn().attributes('disabled')).toBeUndefined()
      expect(btn().attributes('data-atom')).toBe('放量突破')
    }
    await btn().trigger('click')
    expect(opened).toEqual(['放量突破'])
    expect(body()).toEqual([['先', { atom: '放量突破' }, '了']])
    expect(document.activeElement).toBe(area())
    expect(area().selectionStart).toBe(5)
  })

  it('还没在哪一处存下的原子:places 0、灰的;宿主没给 openPlaces 时没有这个按钮', async () => {
    await mountEditor([{ text: '新原子', nodes: [], atoms: [{ s: 0, e: 3 }] }])
    await place(3)
    expect(btn().text()).toBe('places 0')
    expect(btn().attributes('disabled')).toBeDefined()
    w!.unmount()
    await mountEditor(LINE.map(l => ({ ...l })), false)
    expect(btn().exists()).toBe(false)
  })
})

describe('工具行 locate', () => {
  const loc = () => w!.find('[data-testid="t-locate"]')
  it('挨着在侧栏有组的原子:可点,点了交给宿主,字和光标不动;没挨着原子是灰的', async () => {
    const { located, body } = await mountEditor(LINE.map(l => ({ ...l })), true, ['放量突破'])
    await place(0)
    expect(loc().text()).toBe('locate')
    expect(loc().attributes('disabled')).toBeDefined()
    expect(loc().attributes('title')).toContain('with the cursor next to a 主动引用')
    await place(5)
    expect(loc().attributes('disabled')).toBeUndefined()
    expect(loc().attributes('data-atom')).toBe('放量突破')
    await loc().trigger('click')
    expect(located).toEqual(['放量突破'])
    expect(body()).toEqual([['先', { atom: '放量突破' }, '了']])
    expect(document.activeElement).toBe(area())
    expect(area().selectionStart).toBe(5)
  })

  it('这个原子在侧栏没有组:灰的,悬停写原因;宿主没给 locate 时没有这个按钮', async () => {
    const { located } = await mountEditor(LINE.map(l => ({ ...l })), true, [])
    await place(5)
    expect(loc().attributes('disabled')).toBeDefined()
    expect(loc().attributes('title')).toContain('have no group on the sidebar')
    await loc().trigger('click')
    expect(located).toEqual([])
    w!.unmount()
    await mountEditor(LINE.map(l => ({ ...l })))
    expect(loc().exists()).toBe(false)
  })
})

describe('提示列表里特征的处数', () => {
  it('触发字列出的一列里:有主动引用的特征,点它的处数按写下的字交给 openPlaces、不挑,列表还开着;之后照常能挑;'
    + '只有自动匹配的特征处数不能点', async () => {
    const { opened, body } = await mountEditor([{ text: '', nodes: [] }])
    await place(0)
    await type('[', 1)
    const row = w!.find('[data-testid="t-hint"][data-text="放量突破"]')
    expect(row.get('[data-testid="t-hint-places"]').attributes('data-peek')).toBe('放量突破')
    await row.find('[data-testid="t-hint-places"]').trigger('click')
    expect(opened).toEqual(['放量突破'])
    expect(body()).toEqual([['[']])                                     // 没挑
    expect(w!.find('[data-testid="t-hints"]').exists()).toBe(true)
    expect(w!.find('[data-testid="t-hint"][data-text="放量阳线"] [data-testid="t-hint-places"]').exists()).toBe(false)
    await row.trigger('click')                                            // 点这一条别的地方照旧是挑
    expect(body()).toEqual([[{ atom: '放量突破' }]])
  })

  it('敲字时:特征的处数能点,整行的不能', async () => {
    const { opened } = await mountEditor([{ text: '', nodes: [] }])
    await place(0)
    await type('放量', 2)
    expect(w!.find('[data-testid="t-hints"]').attributes('data-mode')).toBe('typed')
    expect(w!.find('[data-testid="t-hint"][data-kind="line"] [data-testid="t-hint-places"]').exists()).toBe(false)
    await w!.find('[data-testid="t-hint"][data-text="放量突破"] [data-testid="t-hint-places"]').trigger('click')
    expect(opened).toEqual(['放量突破'])
  })
})
