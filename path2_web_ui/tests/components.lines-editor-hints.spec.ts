// 原话编辑器的提示列表(src/components/LinesEditor.vue;规格 .scratch/feature-unification/spec.md 第 7 节,整行照
// 原子反馈 spec 第 1 节「提示」「按键」、第 4 节「挑来时」),在 jsdom 里接上一份最小的宿主(各行的状态照
// annotate/draftLines.ts 改):一列特征;挂着 node、话还空着时弹出这个 node 用过的特征;敲字时弹出、就地筛;↑↓ 移、
// Enter 挑(特征插成主动引用、整行交给宿主);点也是挑、按下不夺焦点;看得见已有的(same_name / contained)只是信息,
// ↑↓ 不移到、Enter 不挑;选中一段能标的字时工具行下面列看得见已有的;悬停写处数与一处股票日期;Esc 经宿主的逐层退收起,
// 这一段打完之前不再弹;组字中不弹;挑了能撤销;别的股票的日期标出;原话里引用了特征的地方画线(认引用的规则:
// 主动引用里面套着的短名字不画)。
// 真实浏览器里的整套流程见 e2e/feedback-hints.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, toStoredLines, withText, type DraftLine } from '../src/annotate/draftLines'
import { buildHintPool, type ForeignSource, type HintSource, type LinePick } from '../src/annotate/hints'
import { fromBody } from '../src/annotate/atomText'
import { lineText, type AnnFeedback, type AnnLine, type AnnLineNode, type AnnState } from '../src/annotate/model'

const blk = (node: string): AnnLineNode => ({ node, seen: [], ver: 'v1' })
const fb = (id: string, lines: AnnLine[], start = '2025-01-06'): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start, end: start, target: 'point', source: 'picked', lines,
  note: lines.map(l => lineText(l)).join('\n'),
})
const STATE: AnnState = {
  machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }],
  features: [{ id: 'w-pc-1', name: '放量阳线', definition: '一根放量的阳线\n都要有:……' }],
  charts: [{ symbol: 'BBB', boxes: [], samples: [], feedback: [
    fb('f-pc-1', [{ body: [{ atom: '放量突破' }, '后回落'], nodes: [blk('step')] }], '2025-01-06'),
    fb('f-pc-2', [{ body: [{ atom: '放量突破' }], nodes: [blk('step')] }], '2025-01-09'),
    fb('f-pc-3', [{ body: [{ atom: '缩量' }], nodes: [blk('step')] }]),
    fb('f-pc-4', [{ body: ['放量之后回落'], nodes: [blk('plateau')] }]),
  ] }],
}
const SOURCE: HintSource = { pool: buildHintPool({ state: STATE }), pattern: 'p', selfId: null }

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null })

/** 装一个编辑器;held 记着叠上的 Esc 层(exit 是宿主按 Esc 时调的),picks 记着交给宿主的整行。 */
async function mountEditor(start: DraftLine[],
                           extra: { foreign?: (ForeignSource | null)[]; noEsc?: boolean; hints?: HintSource } = {}) {
  const lines = ref<DraftLine[]>(start)
  const cur = ref(0)
  const held: { layer: string; exit: () => void; released: boolean }[] = []
  const picks: LinePick[] = []
  const ops: LinesOps = {
    focus: (i) => { cur.value = i },
    setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
    split: (i, at) => { lines.value = splitLine(lines.value, i, at); cur.value = i + 1 },
    mergeUp: (i) => { const r = mergeUp(lines.value, i); if (!r) return null; lines.value = r.lines; return r.caret },
    restore: (ls, c) => { lines.value = ls; cur.value = c },
    pickLine: (i, pick) => {
      picks.push(pick)
      const { text, atoms } = fromBody(pick.body)
      lines.value = lines.value.map((l, k) => (k === i ? { ...withText(l, text, atoms), pick } : l))
      return i
    },
  }
  const holdEsc = (layer: string, exit: () => void) => {
    const rec = { layer, exit, released: false }
    held.push(rec)
    return () => { rec.released = true }
  }
  const key = ref(0)
  const Host = defineComponent(() => () => h(LinesEditor, {
    lines: lines.value, cur: cur.value, ops, tid: 't', hints: extra.hints ?? SOURCE, foreign: extra.foreign ?? [],
    historyKey: key.value,
    ...(extra.noEsc ? {} : { holdEsc }),
  }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { lines, held, picks, key, body: () => toStoredLines(lines.value).map(l => l.body) }
}
const area = (k = 0) => w!.findAll('[data-testid="t-note"]')[k].element as HTMLTextAreaElement
/** 列表各条:[种类(看得见已有的写 same_name / contained), 字, 处数] */
const items = () => w!.findAll('[data-testid="t-hint"]').map(x => [x.attributes('data-seen') || x.attributes('data-kind'),
                                                                     x.attributes('data-text'), Number(x.attributes('data-places'))])
const active = () => w!.findAll('[data-testid="t-hint"]').findIndex(x => x.attributes('data-on') === 'true')
function key(el: HTMLElement, k: string, init: KeyboardEventInit = {}) {
  const ev = new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...init })
  el.dispatchEvent(ev)
  return ev.defaultPrevented
}
async function place(el: HTMLTextAreaElement, s: number, e = s) {
  el.focus()
  el.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}
async function type(el: HTMLTextAreaElement, value: string, caret: number) {
  el.value = value
  el.setSelectionRange(caret, caret)
  el.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('挂着 node、话还空着', () => {
  it('光标进了这一行就弹出这个 node 用过的特征,按处数排;悬停写释义、处数与最近用过的那一处', async () => {
    await mountEditor([{ text: '', nodes: [blk('step')] }])
    await place(area(), 0)
    expect(items()).toEqual([['feature', '放量突破', 2], ['feature', '缩量', 1]])
    expect(active()).toBe(0)
    expect(w!.findAll('[data-testid="t-hint"]')[0].attributes('title'))
      .toBe('feature: no 定义 yet\nused at 2 places in feedback words (feedback and blind marks of every pattern); latest BBB 2025-01-09\n'
            + 'click to put it here as a 主动引用 (marked by hand)')
  })
  it('没挂 node 不弹;焦点离开就收起', async () => {
    await mountEditor([{ text: '', nodes: [] }, { text: '', nodes: [blk('step')] }])
    await place(area(0), 0)
    expect(items()).toEqual([])
    await place(area(1), 0)
    expect(items()).toHaveLength(2)
    area(1).blur()
    await flushPromises()
    expect(items()).toEqual([])
  })
  it('↓ 移到第二条、Enter 挑:插成主动引用;挑完收起;Ctrl+Z 撤回', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [blk('step')] }])
    const el = area()
    await place(el, 0)
    expect(key(el, 'ArrowDown')).toBe(true)
    await flushPromises()
    expect(active()).toBe(1)
    expect(key(el, 'Enter')).toBe(true)
    await flushPromises()
    expect(body()).toEqual([[{ atom: '缩量' }]])
    expect(items()).toEqual([])
    key(el, 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([[]])
  })
})

describe('触发字 [ / 【', () => {
  const mode = () => w!.find('[data-testid="t-hints"]').attributes('data-mode')
  const texts = () => w!.findAll('[data-testid="t-hint"]').map(x => x.attributes('data-text'))
  it('行里已有字、没挂 node:打 [ 一列列出全部特征(这个 pattern 用到的在前);接着打的字拿来筛;Enter 挑,连触发字一起换成主动引用', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '出现在[', 4)
    expect(mode()).toBe('trigger')
    expect(texts()).toEqual(['放量突破', '缩量', '放量阳线'])
    expect(w!.findAll('[data-testid="t-hint"]').map(x => x.attributes('data-kind'))).toEqual(['feature', 'feature', 'feature'])
    // 每条一行(没有定义那一行),名字下的线只回答有没有定义:有定义的实线,没定义的不画线
    const rows = w!.findAll('[data-testid="t-hint"]')
    expect(rows[2].find('.ln-hint-text').classes()).toEqual(expect.arrayContaining(['ln-feat', 'is-def']))
    expect(rows[0].find('.ln-hint-text').classes()).not.toContain('ln-feat')
    expect(rows[0].find('.ln-hint-text').classes()).not.toContain('is-nodef')
    expect(w!.findAll('.ln-hint-gloss')).toHaveLength(0)
    expect(w!.find('[data-testid="t-hints"]').text()).not.toContain('no def')
    await type(el, '出现在[缩', 5)
    expect(items()).toEqual([['feature', '缩量', 1]])
    expect(key(el, 'Enter')).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['出现在', { atom: '缩量' }]])
    expect(items()).toEqual([])
  })
  it('↑↓ 在一列里移(到头绕回);←/→ 照常挪光标、不拦;挑一个特征插成主动引用,连触发字一起换掉', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '看[', 2)
    expect(active()).toBe(0)
    key(el, 'ArrowDown'); await flushPromises()
    expect(active()).toBe(1)
    key(el, 'ArrowDown'); await flushPromises()
    expect(active()).toBe(2)
    key(el, 'ArrowDown'); await flushPromises()
    expect(active()).toBe(0)
    key(el, 'ArrowUp'); await flushPromises()
    expect(active()).toBe(2)
    expect(key(el, 'ArrowRight')).toBe(false)
    expect(key(el, 'ArrowLeft')).toBe(false)
    key(el, 'Enter'); await flushPromises()
    expect(body()).toEqual([['看', { atom: '放量阳线' }]])
  })
  it('来源给的记录种类定写在哪一边:写样本原话时只画成框的特征排在只在反馈里用过的前面,写反馈时反过来', async () => {
    const st: AnnState = { ...STATE, features: [{ id: 'w-pc-9', name: '站上新平台' }],
      charts: [{ ...STATE.charts[0], samples: [{ id: 's-pc-8', date: '2025-02-03', pattern: 'p', judgment: 'pos',
                                                  members: ['b-pc-7'], lines: [], note: '' }],
                 boxes: [{ id: 'b-pc-7', feature: 'w-pc-9', start: '2025-01-02', end: '2025-01-03' }] }] }
    const pool = buildHintPool({ state: st })
    await mountEditor([{ text: '', nodes: [] }], { hints: { pool, pattern: 'p', selfId: null, kind: 'sample' } })
    await place(area(), 0)
    await type(area(), '[', 1)
    expect(texts()).toEqual(['站上新平台', '缩量', '放量突破'])   // 后两条样本里都没用过:最近用过的在前
    // 显示的数是样本这边的(框、属性加样本原话),data-places 仍是全部原话里的;悬停拆开写,最近一次只在样本这边取(没有就不写)
    const rows = w!.findAll('[data-testid="t-hint"]')
    expect(rows.map(r => [r.attributes('data-text'), r.find('.ln-hint-places').text(), r.attributes('data-places')]))
      .toEqual([['站上新平台', '1', '0'], ['缩量', '0', '1'], ['放量突破', '0', '2']])
    expect(rows[0].attributes('title')).toBe('feature: no 定义 yet\nused 1 time in boxes and sample words (boxes 1, '
      + 'attributes 0, sample words 0; all charts and patterns)\nclick to put it here as a 主动引用 (marked by hand)')
    w!.unmount()
    await mountEditor([{ text: '', nodes: [] }], { hints: { pool, pattern: 'p', selfId: null } })
    await place(area(), 0)
    await type(area(), '[', 1)
    expect(texts()).toEqual(['放量突破', '缩量', '站上新平台'])
    expect(w!.findAll('[data-testid="t-hint"]').map(r => r.find('.ln-hint-places').text())).toEqual(['2', '1', '0'])
  })
  it('全角【也算;行里已有主动引用时照样列', async () => {
    const { body } = await mountEditor([{ text: '放量突破之后', atoms: [{ s: 0, e: 4 }], nodes: [blk('step')] }])
    const el = area()
    await place(el, 6)
    await type(el, '放量突破之后【', 7)
    expect(texts()).toEqual(['放量突破', '缩量', '放量阳线'])
    key(el, 'ArrowDown')
    await flushPromises()
    key(el, 'Enter')
    await flushPromises()
    expect(body()).toEqual([[{ atom: '放量突破' }, '之后', { atom: '缩量' }]])
  })
  it('名字被触发字后面的字包含的特征列在前头(contained),只是信息:↑↓ 不移到,只列着它们时 Enter 不挑', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '[不缩量', 4)
    expect(mode()).toBe('trigger')
    expect(items()).toEqual([['contained', '缩量', 1]])
    expect(active()).toBe(-1)
    expect(key(el, 'ArrowDown')).toBe(false)
    expect(key(el, 'Enter')).toBe(false)
    await flushPromises()
    expect(body()).toEqual([['[不缩量']])
  })
  it('触发字后面的字都筛不中:收起;删回去又列出来', async () => {
    await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '[派发', 3)
    expect(items()).toEqual([])
    await type(el, '[', 1)
    expect(items()).toHaveLength(3)
  })
  it('Esc 收起,触发字留在话里', async () => {
    const { held, body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '看[', 2)
    expect(items()).toHaveLength(3)
    held[held.length - 1].exit()
    await flushPromises()
    expect(items()).toEqual([])
    expect(body()).toEqual([['看[']])
  })
})

describe('定义面板(触发字那一列,规格 .scratch/def-nearby-gray-disabled/spec.md 第二节)', () => {
  const def = () => w!.find('[data-testid="t-def"]')
  const row = (k: number) => w!.findAll('[data-testid="t-hint"]')[k]
  /** 鼠标在一个元素上移到 (x, y)(window 捕获阶段先记下位置,同真浏览器) */
  function move(el: Element, x: number, y: number) {
    el.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, cancelable: true, clientX: x, clientY: y }))
  }
  const posOf = () => { const e = def().element as HTMLElement; return [e.style.left, e.style.top] }
  it('跟着 ↑↓ 移到的那一条:没定义写 no def,有定义的写全文(多行照原样);在面板上按下不夺焦点', async () => {
    await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '看[', 2)
    expect(def().attributes('data-feature')).toBe('放量突破')
    expect(def().get('[data-testid="t-def-name"]').text()).toBe('放量突破')
    expect(def().attributes('data-defined')).toBe('false')
    expect(def().get('[data-testid="t-def-none"]').text()).toBe('no def')
    expect(row(0).attributes('data-panel')).toBe('true')
    expect(row(0).classes()).not.toContain('shown')
    key(el, 'ArrowDown'); key(el, 'ArrowDown'); await flushPromises()
    expect(def().attributes('data-feature')).toBe('放量阳线')
    expect(def().attributes('data-defined')).toBe('true')
    expect(def().get('[data-testid="t-def-text"]').element.textContent).toBe('一根放量的阳线\n都要有:……')
    expect(def().find('[data-testid="t-def-none"]').exists()).toBe(false)
    const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true })
    def().get('[data-testid="t-def-body"]').element.dispatchEvent(down)
    expect(down.defaultPrevented).toBe(true)
    expect(document.activeElement).toBe(el)
  })
  it('鼠标真移到另一行就换成那一条,Enter 挑的照旧是 ↑↓ 移到的;坐标没变的 mousemove 不算;↑↓ 之后跟回移到的那条', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '看[', 2)
    move(row(2).element, 10, 50); await flushPromises()
    expect(def().attributes('data-feature')).toBe('放量阳线')
    expect(row(2).attributes('data-panel')).toBe('true')
    expect(row(2).classes()).toContain('shown')         // 面板显示的不是 ↑↓ 移到的那条:那一行描虚线
    expect(active()).toBe(0)
    move(row(1).element, 10, 50); await flushPromises()     // 停着的鼠标底下换了一行(列表滚了):不算移到
    expect(def().attributes('data-feature')).toBe('放量阳线')
    move(row(1).element, 10, 40); await flushPromises()
    expect(def().attributes('data-feature')).toBe('缩量')
    move(def().element, 400, 40); await flushPromises()      // 从那一行移进面板:面板照旧
    expect(def().attributes('data-feature')).toBe('缩量')
    key(el, 'ArrowDown'); await flushPromises()
    expect(active()).toBe(1)
    key(el, 'ArrowDown'); await flushPromises()
    expect(def().attributes('data-feature')).toBe('放量阳线')
    move(row(0).element, 10, 20); await flushPromises()
    expect(def().attributes('data-feature')).toBe('放量突破')
    key(el, 'Enter'); await flushPromises()
    expect(body()).toEqual([['看', { atom: '放量阳线' }]])
    expect(def().exists()).toBe(false)
  })
  it('只在触发字那一列、能挑的特征上出:挂着 node、敲字时不出,看得见已有的不出;Esc 收起列表面板跟着关', async () => {
    const { held } = await mountEditor([{ text: '', nodes: [blk('step')] }])
    const el = area()
    await place(el, 0)
    expect(items()).toHaveLength(2)
    expect(def().exists()).toBe(false)
    await type(el, '放量', 2)
    expect(items().length).toBeGreaterThan(0)
    expect(def().exists()).toBe(false)
    await type(el, '[不缩量', 4)
    expect(items()).toEqual([['contained', '缩量', 1]])
    move(row(0).element, 5, 5); await flushPromises()
    expect(def().exists()).toBe(false)
    await type(el, '[', 1)
    expect(def().attributes('data-feature')).toBe('放量突破')
    await type(el, '[缩', 2)
    expect(def().attributes('data-feature')).toBe('缩量')
    await type(el, '[缩x', 3)
    expect(items()).toEqual([])
    expect(def().exists()).toBe(false)
    await type(el, '[', 1)
    expect(def().exists()).toBe(true)
    held[held.length - 1].exit()
    await flushPromises()
    expect(def().exists()).toBe(false)
  })
  it('按住页头拖开:留在放下的地方;再 ↑↓ 只换内容、不跳回去;列表关了再开回到默认位置', async () => {
    const { held } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '看[', 2)
    const at0 = posOf()
    const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true, button: 0, clientX: 10, clientY: 10 })
    def().get('[data-testid="t-def-drag"]').element.dispatchEvent(down)
    expect(down.defaultPrevented).toBe(true)
    window.dispatchEvent(new MouseEvent('mousemove', { clientX: 210, clientY: 110 }))
    window.dispatchEvent(new MouseEvent('mouseup', { clientX: 210, clientY: 110 }))
    await flushPromises()
    expect(def().attributes('data-dragged')).toBe('true')
    const at1 = posOf()
    expect(at1).not.toEqual(at0)
    window.dispatchEvent(new MouseEvent('mousemove', { clientX: 400, clientY: 400 }))     // 松手之后不再跟
    await flushPromises()
    expect(posOf()).toEqual(at1)
    key(el, 'ArrowDown'); await flushPromises()
    expect(def().attributes('data-feature')).toBe('缩量')
    expect(posOf()).toEqual(at1)
    expect(document.activeElement).toBe(el)
    held[held.length - 1].exit()
    await flushPromises()
    await type(el, '看[[', 3)
    expect(def().attributes('data-dragged')).toBe('false')
    expect(posOf()).toEqual(at0)
  })
})

describe('原话里的特征名', () => {
  const marks = (k = 0) => w!.findAll('[data-testid="t-atoms"]')[k].findAll('[data-testid="t-feature"]')
    .map(x => [x.attributes('data-feature'), x.attributes('data-defined'), x.text(), x.classes().includes('is-def')])
  it('引用了特征的地方画线(有定义的实线):原子「持续放量阳线」里的「放量阳线」不画,别处没标的照画,字就是特征名的原子整个画;'
    + '高亮层的字连起来还是这一行的字', async () => {
    await mountEditor([{ text: '持续放量阳线，疑似放量阳线，放量阳线', atoms: [{ s: 0, e: 6 }, { s: 14, e: 18 }], nodes: [] }])
    expect(marks()).toEqual([['放量阳线', 'true', '放量阳线', true], ['放量阳线', 'true', '放量阳线', true]])
    const hl = w!.find('[data-testid="t-atoms"]')
    const atoms = hl.findAll('[data-testid="t-atom"]')
    expect(atoms.map(a => [a.attributes('data-atom'), a.find('[data-testid="t-feature"]').exists()]))
      .toEqual([['持续放量阳线', false], ['放量阳线', true]])
    expect(hl.text().replace('\u200b', '')).toBe('持续放量阳线，疑似放量阳线，放量阳线')
  })
  it('打着字就跟着画;没对上的不画', async () => {
    await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '疑似放量', 4)
    expect(marks()).toEqual([])
    await type(el, '疑似放量阳线', 6)
    expect(marks()).toEqual([['放量阳线', 'true', '放量阳线', true]])
  })
})

describe('敲字', () => {
  it('弹出、就地筛:先整行再特征,筛中的那一段加粗;点一条插成主动引用,替换正在打的那一段,按下不夺焦点', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [blk('step')] }])
    const el = area()
    await place(el, 0)
    await type(el, '这里,放量', 5)
    expect(items()).toEqual([['feature', '放量突破', 2], ['feature', '放量阳线', 0]])
    await type(el, '放量', 2)
    // 整行:挂着同一个 node(step)的在前
    expect(items()).toEqual([['line', '放量突破后回落', 1], ['line', '放量之后回落', 1], ['feature', '放量突破', 2],
                             ['feature', '放量阳线', 0]])
    expect(w!.findAll('[data-testid="t-hint"]')[2].find('b').text()).toBe('放量')
    await type(el, '这里,放量', 5)
    const it = w!.findAll('[data-testid="t-hint"]')[0]
    const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true })
    it.element.dispatchEvent(down)
    expect(down.defaultPrevented).toBe(true)
    await it.trigger('click')
    await flushPromises()
    expect(body()).toEqual([['这里,', { atom: '放量突破' }]])
    expect(document.activeElement).toBe(el)
  })
  it('有定义的特征照样插成主动引用;悬停写释义、处数、挑了是什么', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '阳线', 2)
    expect(items()).toEqual([['feature', '放量阳线', 0]])
    expect(w!.get('[data-testid="t-hint"]').attributes('title'))
      .toBe('feature: 一根放量的阳线\nused at 0 places in feedback words (feedback and blind marks of every pattern)\nclick to put it here as a 主动引用 (marked by hand)')
    key(el, 'Enter')
    await flushPromises()
    expect(body()).toEqual([[{ atom: '放量阳线' }]])
  })
  it('整行交给宿主(字连同原子换成那一行的,记下挑来的那一条)', async () => {
    const { body, picks } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '之后', 2)
    expect(items()).toEqual([['line', '放量之后回落', 1]])
    key(el, 'Enter')
    await flushPromises()
    expect(picks.map(p => [p.from, p.issue, p.share])).toEqual([['f-pc-4', null, true]])
    expect(body()).toEqual([['放量之后回落']])
  })
  it('筛不中就收起;光标挪走就收起;组字中不弹、上屏后再算', async () => {
    await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '跌破', 2)
    expect(items()).toEqual([])
    await type(el, '缩', 1)
    expect(items()).toEqual([['feature', '缩量', 1]])
    await place(el, 0)
    expect(items()).toEqual([])
    el.dispatchEvent(new CompositionEvent('compositionstart'))
    await type(el, '缩', 1)
    expect(items()).toEqual([])
    el.dispatchEvent(new CompositionEvent('compositionend'))
    await flushPromises()
    expect(items()).toEqual([['feature', '缩量', 1]])
  })
})

describe('看得见已有的', () => {
  it('敲的字含着已有特征的名字(contained)、和它同名(same_name):列在最前,带框里、原话里的处数;只是信息,点了不做事,'
    + '只列着它们时 Enter 不挑(照常归宿主)', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '不缩量', 3)
    expect(items()).toEqual([['contained', '缩量', 1]])
    const row = w!.get('[data-testid="t-hint"]')
    expect(row.find('.ln-hint-kind').text()).toBe('contained')
    expect(row.get('[data-testid="t-hint-boxes"]').text()).toBe('box×0 · attr×0')
    expect(row.get('[data-testid="t-hint-words"]').text()).toBe('words×1')
    expect(row.attributes('title')).toMatch(/^contained: these words contain the name of this existing 特征/)
    expect(active()).toBe(-1)
    expect(key(el, 'Enter')).toBe(false)
    await row.trigger('click')
    await flushPromises()
    expect(body()).toEqual([['不缩量']])
    await type(el, '缩量', 2)
    expect(items()).toEqual([['same_name', '缩量', 1]])
    expect(key(el, 'Enter')).toBe(false)
  })
  it('还有能挑的时,移到的(Enter 挑的)是第一条能挑的,不是看得见已有的', async () => {
    const { picks } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '放量突破', 4)
    expect(items()).toEqual([['same_name', '放量突破', 2], ['line', '放量突破后回落', 1]])
    expect(active()).toBe(1)
    key(el, 'ArrowDown'); await flushPromises()
    expect(active()).toBe(1)
    expect(key(el, 'Enter')).toBe(true)
    await flushPromises()
    expect(picks.map(p => p.from)).toEqual(['f-pc-1'])
  })
  it('选中一段能标成特征的字:工具行下面列出看得见已有的(不浮在 to feature 上),浮着的列表不弹;标不标由用户,Alt+M 照常标', async () => {
    const { body } = await mountEditor([{ text: '这里不缩量', nodes: [] }])
    const el = area()
    const seen = () => w!.findAll('[data-testid="t-mark-seen-row"]').map(r => [r.attributes('data-seen'),
      r.get('[data-testid="t-mark-seen-name"]').text(), r.get('[data-testid="t-mark-seen-words"]').text()])
    await place(el, 2, 5)
    expect(seen()).toEqual([['contained', '缩量', 'words×1']])
    expect(w!.find('[data-testid="t-mark-seen-pick"]').exists()).toBe(false)
    expect(items()).toEqual([])
    expect(key(el, 'Enter')).toBe(false)
    await place(el, 0, 2)
    expect(seen()).toEqual([])
    await place(el, 2, 5)
    key(el, 'm', { code: 'KeyM', altKey: true })
    await flushPromises()
    expect(body()).toEqual([['这里', { atom: '不缩量' }]])
    expect(seen()).toEqual([])
  })

})

describe('Esc', () => {
  it('列表弹出时叠上一层 Esc;宿主按 Esc 时收起,这一段打完之前不再弹;打了标点再弹;收起就撤下那一层', async () => {
    const { held } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '缩', 1)
    expect(held.map(x => [x.layer, x.released])).toEqual([['hints', false]])
    held[0].exit()
    await flushPromises()
    expect(items()).toEqual([])
    await type(el, '缩量', 2)
    expect(items()).toEqual([])
    await type(el, '缩量,缩', 4)
    expect(items()).toEqual([['feature', '缩量', 1]])
    await type(el, '缩量,缩了没', 6)
    expect(items()).toEqual([])
    expect(held.at(-1)!.released).toBe(true)
  })
  it('换了一份草稿(宿主关旧开新,编辑器不卸载):上一份上的「Esc 收起过」作废,新的一份挂上 node 照样弹', async () => {
    const { held, lines, key } = await mountEditor([{ text: '', nodes: [blk('step')] }])
    const el = area()
    await place(el, 0)
    expect(items()).toHaveLength(2)
    held[0].exit()                                         // 宿主关旧开新时退掉各层:提示那一层被 Esc 收起
    await flushPromises()
    expect(items()).toEqual([])
    lines.value = [{ text: '', nodes: [blk('step')] }]
    key.value++
    await flushPromises()
    await place(area(), 0)
    expect(items()).toHaveLength(2)
  })
  it('宿主不接 Esc 时编辑器自己接:Esc 收起列表,不往外传', async () => {
    await mountEditor([{ text: '', nodes: [] }], { noEsc: true })
    const el = area()
    await place(el, 0)
    await type(el, '缩', 1)
    expect(key(el, 'Escape')).toBe(true)
    await flushPromises()
    expect(items()).toEqual([])
  })
})

describe('别的股票的日期', () => {
  it('和挑来那一处原话里写法一样的日期标出,行下面写 dates from 那只股票;改过的不再标', async () => {
    await mountEditor([{ text: '07-25→08-01 阶跃太短', nodes: [] }],
                      { foreign: [{ symbol: 'GOVX', source: '07-25→08-01 阶跃太短' }] })
    expect(w!.findAll('[data-testid="t-foreign-date"]').map(x => x.text())).toEqual(['07-25', '08-01'])
    expect(w!.get('[data-testid="t-foreign"]').text()).toBe('dates fromGOVX07-2508-01')
    const el = area()
    await place(el, 0)
    await type(el, '07-25→08-03 阶跃太短', 11)
    expect(w!.findAll('[data-testid="t-foreign-date"]').map(x => x.text())).toEqual(['07-25'])
    // 高亮层里的字和文本区一样(标日期不改字)
    expect(w!.get('[data-testid="t-atoms"]').text()).toBe('07-25→08-03 阶跃太短​')
  })
})
