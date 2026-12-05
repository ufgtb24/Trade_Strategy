// 原话编辑器(src/components/LinesEditor.vue)悬停说明的两版:行首上每种控件(日期各状态、×n、deny、add 三态、补认日期、
// dates、to stretch 两态、old、现象时段一块与它的起止、to_day 两态)、行号、`dates from`、`to atom` 都画出来,
// 分别在 en、zh 下看悬停:没有拼坏的([object Object]、空串),两版不同;抽几句核对译文。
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
  show: noop, toStretch: noop, stretchDates: noop, stretchToDay: noop,
}
const end = (state: EndView['state'], day: string | null, app = '2025-01-06'): EndView => ({ day, state, app })
const head = (over: Partial<HeadView>): HeadView => ({
  dialable: true, point: false, start: end('app', '2025-01-06'), end: end('app', '2025-01-08', '2025-01-08'),
  groups: 0, group: 0, tag: null, buy: false, from: null, deny: false, add: null, editable: true, toStretch: null, ...over,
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
           toStretch: true, add: { on: true, start: '2025-01-10', end: '2025-01-12', waiting: false } }),
    head({ start: end('app', null), dialable: false, deny: true, groups: 3, group: -1, toStretch: false,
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
    expect(deny()).toBe('deny: this 事件 should not be here at all (only that; its dates stay as the app cuts them). '
      + 'To say it should not count on its own but belong to the one before, move the end of the block before it over '
      + 'this one instead. Click again to take the deny back')
    expect(dates()[0]).toBe("start: yours 2025-01-07; the app's day here 2025-01-06\nclick a date, then wheel or ↑ / ↓ "
      + "to move it one bar (Shift: 5); Space: the app cuts this end right (agree); Backspace: back to the app's day")
    expect(groups()).toEqual(['2 事件 groups of step here; bound to group 2. Click to bind the next one',
      '3 事件 groups of plat here; bound to none of them (taken from an earlier app). Click to bind the next one'])
    expect(add()).toEqual(['add: one step should be here. Click again to take it back',
      'waiting for a drag on the 主图 (a click is one day) for the dates of this add; Esc stops waiting and keeps the add '
      + 'without dates. Click add again to take it back',
      'add: one step should be here. Click, then drag a span on the 主图 for its dates (a click is one day), or press Esc '
      + 'to leave it without dates'])
    expect(stretch()[1]).toBe('stretch: the thing this line describes happened on these days; it says nothing about '
      + 'how any node is cut (2025-01-03 → each buy point)\n原子 are read against the 现象时段; whole-span 原子 against the node')
    tipLang.value = 'zh'
    await nextTick()
    expect(deny()).toBe('deny：这个事件根本不该出现在这里（只说这一点；它的日期仍按 app 切出来的为准）。如果想说它不该单独算、'
      + '而该并进前一个，就把它前面那个块的结束那一头拨过来盖住它。再点一次撤回 deny')
    expect(dates()[0]).toBe('start：你的 2025-01-07；app 在这里的那天 2025-01-06\n点一下日期，再滚轮或 ↑ / ↓ 拨一根'
      + '（Shift：一次 5 根）；Space：app 这一头切得对（agree）；Backspace：回到 app 的那天')
    expect(groups()[1]).toBe('这里有 3 组 plat 的事件；哪一组都没绑（取自更早的 app）。点一下换绑下一组')
    expect(add()[0]).toBe('add：这里该有一个 step。再点一次撤回')
    expect(stretch()[1]).toBe('stretch：这一行讲的事出在这几天；不表态任何 node 怎么切（2025-01-03 → 每个 buy point）'
      + '\n原子按现象时段读；说整段的原子按 node 读')
    expect(stretch()[0]).toBe('stretch：这一行讲的事出在这几天；不表态任何 node 怎么切（2025-01-03 → 2025-01-07）'
      + '\n原子按现象时段读；说整段的原子按 node 读')
  })
})
