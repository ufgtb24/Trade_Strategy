/**
 * 一道题(components/QuestionRow.vue)的题面与过时:选择题分格(哪类题、关于哪件事、几条事实分两边、中间一行 VS、app 现状、最后
 * 那一句问话),几条事实(components/QuestionFacts.vue、QuestionItem.vue)一条一条列(股票与日子能点、原话、只属于这一条的一句);他后来改过、删过的那条划掉,点 outdated 看现在的样子(删掉的是
 * null;挂的 node、拨过的头尾变了才写);行头标过时几条(只数要他判的;答过的题不标);贴着的图过时了落到第一条有效的;没分条
 * 的旧题只列过时的,题干里指到它的日期也划掉。
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import type { ChoiceQuestion, ItemState, RefSide, SavedAnswer } from '../../src/annotate/questions'

vi.mock('../../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  return Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
})

import QuestionRow from '../../src/components/QuestionRow.vue'
import { useQuestionsStore } from '../../src/stores/questions'

const side = (start: string, body: string, extra = {}): RefSide => ({ start, end: '2023-03-15', lines: [{ body, ...extra }] })
const CBUS: ItemState = { role: 'asked', symbol: 'CBUS', start: '2023-01-20', end: '2023-03-15', ref: 'f-pc-114', quote: '一直很大',
                          text: '改过之后还买 17 天', was: side('2023-01-20', '一直很大', { nodes: ['new_plat'] }), outdated: false }
const CYPH: ItemState = { role: 'asked', symbol: 'CYPH', start: '2025-10-14', end: '2025-10-14', ref: 'f-pc-110', quote: '下跌还没稳定',
                          was: { start: '2025-10-14', end: '2025-10-14', lines: [{ body: '下跌还没稳定' }] }, outdated: false }
const KULR: ItemState = { role: 'compare', symbol: 'KULR', start: '2024-04-01', end: '2024-04-01', ref: 's-pc-7',
                          was: { start: '2024-04-01', end: '2024-04-01', judgment: 'pos', lines: [] }, outdated: false }
const old = (x: ItemState, now: RefSide | null): ItemState => ({ ...x, outdated: true, now })
const Q: ChoiceQuestion = {
  schema: 3, id: 'q-pc-55', pattern: 'new_step', type: 'escalation', created: '2026-12-16T03:41:51Z', machine: 'pc', rank: 2,
  topic: '你标的「稳定」还在买', text: '{asked} 比 {compare} 差在哪？', app: '{asked}、{compare} 都买', options: ['甲', '乙'], recommendation: 'a',
  symbol: 'CBUS', date: '2023-01-20', items: [CBUS, CYPH, KULR].map(({ outdated: _o, ...x }) => x) }
const PLAIN: ChoiceQuestion = { ...Q, schema: 1, items: undefined, app: undefined, text: 'CBUS 2023-01-20～03-15 你写「一直很大」；CYPH 2025-10-14 你写「下跌还没稳定」。差在哪？' }
const SAVED: SavedAnswer = { via: 'page', at: '2026-12-20T00:00:00Z', choice: 'option', option: 'a', scope: null, note: '', said: null,
                             records: [], ownNote: true }

beforeEach(() => { setActivePinia(createPinia()) })

async function row(items: ItemState[] | null, { q = Q, saved = null as SavedAnswer | null } = {}) {
  const qs = useQuestionsStore()
  qs.all = [q]
  vi.spyOn(qs, 'outdatedOf').mockReturnValue(items && { pattern: q.pattern, question: q.id, gone: false, items })
  if (!qs.isCurrent(q)) void qs.select(q)                       // 落图在这里取不到,不等它
  const w = mount(QuestionRow, { props: { question: q, saved } })
  const text = (id: string, at = 0) => w.findAll(`[data-testid="${id}"]`)[at].text().replace(/\s+/g, ' ')
  return { w, text, has: (id: string) => w.find(`[data-testid="${id}"]`).exists() }
}

describe('题引的几条', () => {
  it('一条一只股票:能点的股票日子、原话、只属于它的一句;该买、不该买写在左边;没过时的没有 outdated', async () => {
    const { w, text, has } = await row(null)
    const rows = w.findAll('[data-testid="question-item"]')
    expect(rows.map(r => r.attributes('data-ref'))).toEqual(['f-pc-114', 'f-pc-110', 's-pc-7'])
    expect(rows[0].text().replace(/\s+/g, ' ')).toBe('CBUS 2023-01-20… 2023-03-15quote一直很大fact改过之后还买 17 天')
    expect(rows[2].text().replace(/\s+/g, ' ')).toBe('KULR 2024-04-01')
    expect(w.findAll('[data-testid="item-chart"] a')).toHaveLength(3)
    expect([has('item-outdated'), has('question-outdated')]).toEqual([false, false])
    expect([text('question-app'), text('question-text')]).toEqual(['CBUS、CYPH、KULR 都买', 'CBUS、CYPH 比 KULR 差在哪？'])
    const seen = [...w.element.querySelectorAll('[data-testid]')].map(e => e.getAttribute('data-testid')!)
    const parts = ['question-kind', 'question-topic', 'fact-group', 'question-vs', 'question-app', 'question-text', 'question-option-a']
    expect(parts.map(p => seen.indexOf(p))).toEqual(parts.map(p => seen.indexOf(p)).sort((a, b) => a - b))
    expect(seen.lastIndexOf('fact-group')).toBeGreaterThan(seen.indexOf('question-vs'))        // VS 夹在两边中间
  })

  it('他两处说法对不上:两边各写哪天说的,同一天的归一格;不带股票的一句也列;省了年份的日期照整道题补、能点', async () => {
    const at = (x: ItemState, said: string, role: ItemState['role'] = 'asked'): ItemState => ({ ...x, said, role })
    const q: ChoiceQuestion = { ...Q, type: 'supersession', text: '{asked} 还作不作数？', app: undefined,
      items: [at(CBUS, '2026-11-15'), at(CYPH, '2026-11-15')],
      words: [{ role: 'against', quote: 'CYPH 10-14 已经稳了', source: '对话 2026-11-22「CYPH 10-14 已经稳了」', said: '2026-11-22' },
              { role: 'against', text: '定义里列成了不算' }] }
    const { w, text, has } = await row(null, { q })
    expect(text('question-kind')).toBe('前后说法不一致')
    expect(w.findAll('[data-testid="fact-group"]').map(g => g.find('.label').text())).toEqual(['you2026-11-15', 'you2026-11-22', 'fact'])
    expect(w.findAll('[data-testid="question-vs"]')).toHaveLength(1)
    expect(w.findAll('[data-testid="question-item"]')[1].text().replace(/\s+/g, ' ')).toBe('CYPH 2025-10-14下跌还没稳定')
    expect(w.find('[data-testid="fact-words"] a').attributes('data-date')).toBe('2025-10-14')
    expect(has('question-app')).toBe(false)
  })

  it('哪类题照题面写:只有一边的照题型;和该买、不该买说不清的比;早先摆的没有这一格', async () => {
    expect((await row(null)).text('question-kind')).toBe('该买的和不该买的，app 分不开')
    expect((await row(null, { q: { ...Q, items: [CBUS], text: '{asked} 差在哪？', app: undefined } })).text('question-kind')).toBe('改了两轮还在买')
    const chart = { role: 'asked' as const, symbol: 'AAA', start: '2024-01-02', end: '2024-01-02' }
    expect((await row(null, { q: { ...Q, items: [chart, KULR] } })).text('question-kind')).toBe('放在一起比，差在哪')
    const { has } = await row(null, { q: PLAIN })
    expect([has('question-kind'), has('question-facts'), has('question-type')]).toEqual([false, false, true])
    expect((await row(null)).has('question-type')).toBe(false)                       // kind 写了哪类题,行头不再写题型
  })

  it('没写字的反馈放在「他说的」那一格:写出他标的是不该买;写了字的不写', async () => {
    const mute: ItemState = { ...CYPH, quote: undefined, said: '2026-11-15', was: { ...CYPH.was!, lines: [] } }
    const { w } = await row(null, { q: { ...Q, items: [{ ...CBUS, said: '2026-11-15' }, mute], text: '{asked} 差在哪？', app: '都买' } })
    expect(w.findAll('[data-testid="question-item"]').map(x => x.find('[data-testid="item-judgment"]').exists())).toEqual([false, true])
    expect(w.find('[data-testid="item-judgment"]').text()).toBe('neg')
  })

  it('改过的那条划掉,点 outdated 才写现在的样子;行头写过时几条;开着的题换到第一条有效的图', async () => {
    const { w, text, has } = await row([old(CBUS, side('2023-02-01', '平台超涨', { nodes: ['new_plat'] })), CYPH, KULR])
    expect(text('question-outdated')).toBe('outdated 1/2')
    expect(text('question-chart')).toBe('CYPH 2025-10-14')
    expect([text('question-app'), text('question-text')]).toEqual(['CYPH、KULR 都买', 'CYPH 比 KULR 差在哪？'])          // 过时的不再点名
    expect(w.findAll('.ref.stale').map(a => a.text())).toEqual(['CBUS 2023-01-20'])
    expect(w.findAll('[data-testid="question-item"]').map(r => r.attributes('data-ref'))).toEqual(['f-pc-110', 'f-pc-114', 's-pc-7'])   // 过时的排在它那一边的最后
    expect(w.findAll('[data-testid="item-quote"]')[1].classes()).toContain('gone')
    expect(has('item-now')).toBe(false)
    await w.find('[data-testid="item-outdated"]').trigger('click')
    expect(text('item-now')).toBe('now2023-02-01 … 2023-03-15quote平台超涨')
  })

  it('只动了拨过的头尾:写出拨到哪;删掉的写 null', async () => {
    const cut = (d: string) => side('2023-01-20', '一直很大', { nodes: ['new_plat'], cuts: [['new_plat', 'cut', null, d]] })
    const { w, text, has } = await row([old({ ...CBUS, was: cut('2023-02-01') }, cut('2023-01-31')), old(CYPH, null), KULR])
    for (const b of w.findAll('[data-testid="item-outdated"]')) await b.trigger('click')
    expect(text('item-cut')).toBe('cut new_plat … 2023-02-01 → new_plat … 2023-01-31')
    expect(has('item-nodes')).toBe(false)
    expect(text('item-now', 1)).toBe('nownull')
  })

  it('字以外变了的几样写成 原来 → 现在,没有的写 null:去掉现象时段、一族改成一天、该不该买改了', async () => {
    const st = { stretch: { start: '2023-01-20', end: '2023-01-31' } }
    const { w, text } = await row([old({ ...CBUS, was: { ...side('2023-01-20', '一直很大', st), target: 'family', answer: 'neg' } },
                                       { ...side('2023-01-20', '一直很大'), target: 'point', answer: 'pos' }), CYPH, KULR])
    await w.find('[data-testid="item-outdated"]').trigger('click')
    expect(['item-stretch', 'item-target', 'item-answer'].map(id => text(id))).toEqual([
      'stretch 2023-01-20 … 2023-01-31 → null', 'target family → point', 'answer neg → pos'])
  })

  it('要他判的全过时、题还摆着(旧题、该不该买的题):悬停说可以不答、答了照用;还有有效的,说这条用不上', async () => {
    const tip = (w: any) => w.find('[data-testid="item-outdated"]').attributes('title')
    expect(tip((await row([old(CBUS, null)], { q: PLAIN })).w)).toContain('You do not have to answer')
    expect(tip((await row([old(CBUS, null), CYPH], { q: PLAIN })).w)).toContain('will not be used for it')
  })

  it('过时的只有拿来比的那条:行头不标;答过的题行头也不标', async () => {
    expect((await row([CBUS, CYPH, old(KULR, null)])).has('question-outdated')).toBe(false)
    const { has } = await row([old(CBUS, null), CYPH, KULR], { saved: SAVED })
    expect([has('question-outdated'), has('item-outdated')]).toEqual([false, true])
  })

  it('没分条的旧题:只列过时的那条,题干里指到它的日期也划掉;一条都没过时就什么也不多', async () => {
    const { w, text } = await row([old({ ...CBUS, quote: undefined, text: undefined }, null), CYPH], { q: PLAIN })
    expect(w.findAll('[data-testid="question-item"]')).toHaveLength(1)
    expect(text('item-quote')).toBe('一直很大')
    expect(w.findAll('[data-testid="question-text"] .stale').map(a => a.text())).toEqual(['CBUS 2023-01-20～03-15'])
    expect(text('question-chart')).toBe('CBUS 2023-01-20')
    expect((await row(null, { q: PLAIN })).has('question-items')).toBe(false)
  })
})
