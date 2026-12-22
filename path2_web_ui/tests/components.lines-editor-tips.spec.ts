// 原话编辑器(src/components/LinesEditor.vue)悬停说明的两版:行首上每种控件(日期各状态、×n、deny、add 三态、补认日期、
// dates、old、现象时段一块与它的起止、to_day 两态)、行号、`dates from`、`to feature` 都画出来,
// 分别在 en、zh 下看悬停:没有拼坏的([object Object]、空串),两版不同;抽几句核对译文。另核行首日期的来历(app、old 什么时候写)。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import LinesEditor, { type HeadOps, type LinesOps } from '../src/components/LinesEditor.vue'
import type { DraftLine } from '../src/annotate/draftLines'
import type { EndView, HeadView } from '../src/annotate/headCuts'
import { tipLang } from '../src/i18n/tipText'

const noop = () => {}
const OPS: LinesOps = { focus: noop, setText: () => 0, split: noop, mergeUp: () => null, restore: noop }
const HEAD_OPS: HeadOps = {
  dial: noop, agree: noop, reset: noop, cycle: noop, deny: noop, add: noop, addDates: noop,
  show: noop, stretchDates: noop, stretchToDay: noop,
}
const end = (state: EndView['state'], day: string | null, app = '2025-01-06'): EndView => ({ day, state, app })
const head = (over: Partial<HeadView>): HeadView => ({
  dialable: true, point: false, start: end('app', '2025-01-06'), end: end('app', '2025-01-08', '2025-01-08'),
  groups: 0, group: 0, tag: null, buy: false, from: null, deny: false, add: null, editable: true, recut: false, ...over,
})

const LINES: DraftLine[] = [
  {
    text: '一句', nodes: [
      { node: 'step', seen: [['2025-01-06', '2025-01-08']], ver: 'v1' },
      { node: 'plat', seen: [['2025-01-06', '2025-01-08']], ver: 'v1', seen_from: 'old' },
      { node: 'today', seen: [['2025-01-09', '2025-01-09']], ver: 'v1' },
    ],
    stretch: { start: '2025-01-03', end: '2025-01-07' },
  },
  {
    text: '二句', nodes: [
      { node: 'step', seen: [], ver: 'v1' },
      { node: 'plat', seen: [['2025-01-06', '2025-01-08']], ver: 'v1', show: false },
    ],
    stretch: { start: '2025-01-03', toDay: true },
  },
  { text: '三句 2024-03-01', nodes: [] },
]
const HEADS: HeadView[][] = [
  [
    head({ start: end('moved', '2025-01-07'), end: end('agree', '2025-01-08', '2025-01-08'), groups: 2, group: 1,
           add: { on: true, start: '2025-01-10', end: '2025-01-12', waiting: false } }),
    head({ start: end('app', null), dialable: false, deny: true, groups: 3, group: -1,
           add: { on: false, start: null, end: null, waiting: true } }),
    head({ point: true, buy: true, dialable: false, deny: null, add: null, editable: false }),
  ],
  [
    head({ start: null, end: null, deny: null, add: { on: false, start: null, end: null, waiting: false } }),
    head({ dialable: false }),
  ],
  [],
]

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null; tipLang.value = 'en' })

function mountEditor(stretchRedrag: number | null = null) {
  w = mount(LinesEditor, {
    attachTo: document.body,
    props: {
      lines: LINES, cur: 0, ops: OPS, tid: 't', heads: HEADS, headOps: HEAD_OPS, stretchRedrag,
      foreign: [null, null, { symbol: 'CCC', source: '三句 2024-03-01' }],
    },
  })
}
const titles = (): string[] => w!.findAll('[title]').map(x => x.attributes('title')!)

describe('行首日期的来历', () => {
  const BLOCK = { node: 'step', seen: [['2022-07-25', '2022-07-26']] as [string, string][], ver: 'v1', seen_from: 'hit' as const }
  const APP = { start: end('app', '2022-07-25', '2022-07-25'), end: end('app', '2022-07-26', '2022-07-26') }
  const at = (h: Partial<HeadView>, block: object = BLOCK) => {
    w = mount(LinesEditor, { attachTo: document.body, props: {
      lines: [{ text: '07-25 到 08-01 阶跃上涨耗时较久', nodes: [block] }] as any, cur: 0, ops: OPS, tid: 't',
      heads: [[head({ groups: 4, group: 0, ...h })]], headOps: HEAD_OPS } })
    const of = (id: string) => w!.find(`[data-testid="t-head-${id}"]`)
    return { src: of('src'), old: of('old'), text: w.get('[data-testid="t-head-block"]').text(),
             date: w.findAll('[data-testid="t-head-date"]').map(x => x.attributes('title'))[0] }
  }

  it('没拨过:日期前写 app,悬停说不是你写的、哪一版切的;当前 app 还这样切,不写 old', () => {
    const r = at(APP)
    expect(r.text).toMatch(/^step\s*app\s*07-25→07-26/)
    expect(r.src.attributes('title')).toBe('app: the app cut these dates, you did not write them; saved with this line as app v1 cut them')
    expect(r.date).toMatch(/^start: 2022-07-25, cut by app v1\n/)
    expect(r.old.exists()).toBe(false)
  })
  it('写下之后 app 换了版、已经不这样切(recut):再写 old,悬停说明', () => {
    const r = at({ ...APP, group: -1, recut: true })
    expect(r.src.exists()).toBe(true)
    expect(r.old.attributes('title')).toBe('old: the app cut it this way when this line was written (app v1); '
      + 'the current app no longer cuts step this way')
  })
  it('只是对不上这一处的哪一组(如他改过反馈的起止):不写 old', () => {
    expect(at({ ...APP, group: -1 }).old.exists()).toBe(false)
  })
  it('他拨过或认可过一头:日期里有他的,不写 app、old', () => {
    for (const h of [{ ...APP, end: end('moved', '2022-08-01', '2022-07-26') }, { ...APP, end: end('agree', '2022-07-26', '2022-07-26') }]) {
      const r = at({ ...h, group: -1, recut: true })
      expect([r.src.exists(), r.old.exists()]).toEqual([false, false])
      w!.unmount()
    }
  })
  it('日期收起、这一处没有它的事件(none):都不写', () => {
    expect(at(APP, { ...BLOCK, show: false } as any).src.exists()).toBe(false)
    w!.unmount()
    expect(at({ start: null, end: null }, { ...BLOCK, seen: [] }).src.exists()).toBe(false)
  })
})

describe('行首一块、一头日期在说什么', () => {
  const SEEN2 = [['2023-01-18', '2023-01-20'], ['2023-01-18', '2023-01-23']] as [string, string][]
  const at = (h: Partial<HeadView>, o: { seen?: [string, string][]; single?: boolean } = {}) => {
    w?.unmount()
    w = mount(LinesEditor, { attachTo: document.body, props: {
      lines: [{ text: '拖太久', nodes: [{ node: 'plat', seen: o.seen ?? SEEN2, ver: 'v1', seen_from: 'hit' }] }] as any,
      cur: 0, ops: OPS, tid: 't', headOps: HEAD_OPS, single: o.single ?? false,
      heads: [[head({ start: end('app', '2023-01-18', '2023-01-18'), end: end('app', null, '2023-01-20'), ...h })]] } })
    return { block: w.get('[data-testid="t-head-block"]').attributes('title')!.split('\n')[0],
             dates: w.findAll('[data-testid="t-head-date"]').map(x => x.attributes('title')!) }
  }

  it('块的第一句跟着他的标法走:只挂着、拨过、认可、否认各说一件事', () => {
    expect(at({}).block).toBe('you say: this line is about the chart in plat; nothing about whether the app cut it right')
    expect(at({ end: end('moved', '2023-01-19', '2023-01-20') }).block).toBe('you say: plat should run over the dates you moved it to')
    expect(at({ start: end('agree', '2023-01-18', '2023-01-18') }).block).toBe('you say: the app cuts the end marked agree right')
    expect(at({ deny: true, dialable: false }).block).toBe('you say: no plat should be here')
  })
  it('买点 node、cut 面板(single)的块不写这一句', () => {
    expect(at({ buy: true, deny: null, dialable: false }).block).toBe("plat: the app's segments here")
    expect(at({}, { single: true }).block).toBe("plat: the app's segments here")
  })
  it('结束那一头在几个 hit 里不同一天:拨了照样是说 app 切错了;空格写明不起作用,拨过的不拿某一天说成 app 的那天', () => {
    const r = at({}).dates
    expect(r.map(t => t.includes('the app cut this end wrong'))).toEqual([true, true])
    expect(r.map(t => t.includes('Space (agree) does nothing here'))).toEqual([false, true])
    expect(r.map(t => t.includes('Space: the app cuts this end right (agree)'))).toEqual([true, false])
    expect(at({ end: end('moved', '2023-01-20', '2023-01-20') }).dates[1].split('\n')[0])
      .toBe('end: yours 2023-01-20; the app cuts this end differently across the hits here')
    expect(at({}, { seen: [['2023-01-18', '2023-01-20']] }).dates.some(t => t.includes('does nothing here'))).toBe(false)
  })
})

describe('LinesEditor 的悬停说明两版', () => {
  it.each([null, 0])('每种控件在 en、zh 下都有说明,没有拼坏;两版不同(重拖第 %s 行)', async (redrag) => {
    mountEditor(redrag)
    const en = titles()
    tipLang.value = 'zh'
    await nextTick()
    const zh = titles()
    expect(en.length).toBeGreaterThan(25)
    expect(zh).toHaveLength(en.length)
    for (const t of [...en, ...zh]) {
      expect(t).not.toContain('[object Object]')
      expect(t).not.toContain('undefined')
      expect(t).not.toBe('')
    }
    // 说明都换了语言(≠app 的悬停这里没挂;行首、块、按钮、日期的说明都有中文)
    const same = en.filter((t, k) => t !== '' && t === zh[k])
    expect(same).toEqual([])
  })

  it('抽几句核对译文与拼接', async () => {
    mountEditor()
    const deny = () => w!.findAll('[data-testid="t-head-deny"]')[0].attributes('title')
    const dates = () => w!.findAll('[data-testid="t-head-date"]').map(x => x.attributes('title'))
    const groups = () => w!.findAll('[data-testid="t-head-groups"]').map(x => x.attributes('title'))
    const add = () => w!.findAll('[data-testid="t-head-add"]').map(x => x.attributes('title'))
    const stretch = () => w!.findAll('[data-testid="t-head-stretch"]').map(x => x.attributes('title'))
    expect(deny()).toBe('deny: this 事件 should not be here at all: the app took something else for it. Click again to take the '
      + 'deny back\nNot for these: it is there and only looks bad → no deny, say so in words; it is there and only starts or ends on '
      + 'the wrong day → move that date; it should not count on its own but belong to the one before → move the end of the block '
      + 'before it over this one instead (the same node, one time earlier)')
    expect(dates()[0]).toBe("start: yours 2025-01-07; the app's day here 2025-01-06\nmoved: the app cut this end wrong, it should "
      + 'be on your day; left alone: nothing said about it (no need to agree on purpose)\nclick a date, then wheel or ↑ / ↓ '
      + "to move it one bar (Shift: 5); Space: the app cuts this end right (agree); Backspace: take it back to the app's day")
    expect(groups()).toEqual(['2 事件 groups of step here; bound to group 2. Click to bind the next one',
      '3 事件 groups of plat here; bound to none of them (taken from an earlier app). Click to bind the next one'])
    expect(add()).toEqual(['add: one step should be here. Click again to take it back',
      'waiting for a drag on the 主图 (a click is one day) for the dates of this add; Esc stops waiting and keeps the add '
      + 'without dates. Click add again to take it back',
      'add: one step should be here. Click, then drag a span on the 主图 for its dates (a click is one day), or press Esc '
      + 'to leave it without dates'])
    expect(stretch()[1]).toBe('stretch: the thing this line describes happened on these days; it says nothing about '
      + 'how any node is cut (2025-01-03 → each buy point)\n引用 are read against the 现象时段; whole-span 引用 against the node '
      + '(like how long it took)')
    tipLang.value = 'zh'
    await nextTick()
    expect(deny()).toBe('deny：这个事件根本不该出现在这里，是 app 把别的走势认成了它。再点一次撤回 deny\n'
      + '下面几种不要点它：有它、只是走势不好 → 写在话里就行；有它、只是开头或结尾不对 → 拨那个日期；'
      + '不该单独算、该并进前一次 → 把前一次那块（同一个 node，更早的那一次）的结束那一头拨过来盖住它')
    expect(dates()[0]).toBe('start：你的 2025-01-07；app 在这里的那天 2025-01-06\n拨了：说 app 把这一头切错了，该在你拨到的那天；'
      + '不动：没表态（也不用特意 agree）\n点一下日期，再滚轮或 ↑ / ↓ 拨一根'
      + '（Shift：一次 5 根）；Space：app 这一头切得对（agree）；Backspace：撤回，回到 app 的那天')
    expect(groups()[1]).toBe('这里有 3 组 plat 的事件；哪一组都没绑（取自更早的 app）。点一下换绑下一组')
    expect(add()[0]).toBe('add：这里该有一个 step。再点一次撤回')
    expect(stretch()[1]).toBe('stretch：这一行讲的事出在这几天；不表态任何 node 怎么切（2025-01-03 → 每个 buy point）'
      + '\n引用按现象时段读；说整段的引用按 node 读（如耗时多久）')
    expect(stretch()[0]).toBe('stretch：这一行讲的事出在这几天；不表态任何 node 怎么切（2025-01-03 → 2025-01-07）'
      + '\n引用按现象时段读；说整段的引用按 node 读（如耗时多久）')
  })
})
