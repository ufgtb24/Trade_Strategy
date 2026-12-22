/**
 * 一道题(components/QuestionRow.vue)里「问到的反馈改过」那一块:行头标 feedback_changed,问到不止一条的写改了几条;开着时最上面写 old、new 两版的日期与
 * 原话,删掉的 new 是 null;挂的 node、现象时段变了才写出来;没改过的、答过的题都不标。
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import type { AskedSide, ChangedFeedback, ChoiceQuestion, SavedAnswer } from '../../src/annotate/questions'

vi.mock('../../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  return Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
})

import QuestionRow from '../../src/components/QuestionRow.vue'
import { useQuestionsStore } from '../../src/stores/questions'

const Q: ChoiceQuestion = {
  schema: 1, id: 'q-pc-55', pattern: 'new_step', type: 'escalation', created: '2026-12-16T03:41:51Z', machine: 'pc', rank: 2,
  topic: '你标的「稳定」还在买', text: '差在哪？', options: ['甲', '乙'], recommendation: 'a' }
const side = (start: string, body: string, extra = {}): AskedSide => ({ start, end: '2023-03-15', lines: [{ body, ...extra }] })
const item = (was: AskedSide, now: AskedSide | null): ChangedFeedback => ({ feedback: 'f-pc-114', symbol: 'CBUS', at: '', was, now })
const SAVED: SavedAnswer = { via: 'page', at: '2026-12-20T00:00:00Z', choice: 'option', option: 'a', scope: null, note: '', said: null,
                             records: [], ownNote: true }

beforeEach(() => { setActivePinia(createPinia()) })

async function row(items: ChangedFeedback[], saved: SavedAnswer | null = null, asked = 1) {
  const qs = useQuestionsStore()
  vi.spyOn(qs, 'changedOf').mockReturnValue(items.length ? { pattern: Q.pattern, question: Q.id, asked, items } : null)
  qs.all = [Q]
  await qs.select(Q)
  const w = mount(QuestionRow, { props: { question: Q, saved } })
  return { w, text: (id: string) => w.find(`[data-testid="${id}"]`).text().replace(/\s+/g, ' ') }
}

describe('问到的反馈改过', () => {
  it('行头标出来,开着时写旧话、新话与各自的日期;挂的 node 没变不写', async () => {
    const { w, text } = await row([item(side('2023-01-20', '一直很大', { nodes: ['new_plat'] }), side('2023-02-01', '平台超涨', { nodes: ['new_plat'] }))])
    expect(text('question-feedback-changed')).toBe('feedback_changed')
    expect(text('changed-was')).toBe('CBUS 2023-01-20 … 2023-03-15一直很大')
    expect(text('changed-now')).toBe('2023-02-01 … 2023-03-15平台超涨')
    expect(w.find('[data-testid="changed-feedback"]').text()).not.toContain('nodes')
  })
  it('只换了挂的 node:两版各写挂在哪', async () => {
    const { text } = await row([item(side('2023-01-20', '话', { nodes: ['step'] }), side('2023-01-20', '话'))])
    expect(text('changed-was')).toContain('nodes step')
    expect(text('changed-now')).toContain('nodes null')
  })
  it('问到不止一条的写改了几条', async () => {
    expect((await row([item(side('2023-01-20', '话'), null)], null, 2)).text('question-feedback-changed')).toBe('feedback_changed 1/2')
  })
  it('删掉的写 null', async () => {
    const { text } = await row([item(side('2023-01-20', '话'), null)])
    expect(text('changed-now')).toBe('null')
  })
  it('没改过的不标;答过的题不标', async () => {
    expect((await row([])).w.find('[data-testid="question-feedback-changed"]').exists()).toBe(false)
    const { w } = await row([item(side('2023-01-20', '话'), null)], SAVED)
    expect(w.find('[data-testid="question-feedback-changed"]').exists()).toBe(false)
    expect(w.find('[data-testid="changed-feedback"]').exists()).toBe(false)
  })
})
