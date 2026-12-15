// 顶栏 next(页头「下一步」一格,票 07):当前 pattern 的一轮现在第几步(step k/4)、步名、该谁、questions 页还有几道
// 这个 pattern 的题没答;悬停写这一步做什么、做完怎么告诉会话、还能做什么,中英两版。各步由后端 GET /progress 给,
// 没有轮次目录、这个 pattern 没跑过、没选 pattern 都是第 1 步;窗口重新拿到焦点时重取;取失败写 load_failed。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useQuestionsStore } from '../../src/stores/questions'
import { setTipLang } from '../../src/i18n/tipText'
import { nextCell, STEPS } from '../../src/annotate/progress'
import type { BuyQuestion } from '../../src/annotate/questions'
import * as api from '../../src/api'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
}))

const progress = (step: 1 | 2 | 3 | 4, extra: object = {}) =>
  ({ step, round: step === 1 ? null : '2026-12-14-1', last: null, problems: [], problems_bi: [], ...extra })
const q = (id: string, pattern: string): BuyQuestion => ({
  schema: 1, id, pattern, type: 'buy', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 1,
  symbol: 'AAA', date: '2025-01-08', unannotated: false,
})

async function mountIt(patterns: Record<string, object>, current: string | null = 'p') {
  vi.mocked(api.getProgress).mockResolvedValue({ patterns } as any)
  const ann = useAnnotationStore()
  ann.currentPattern = current
  useQuestionsStore().all = [q('q-pc-1', 'p'), q('q-pc-2', 'p'), q('q-pc-3', 'other')]
  const w = mount(TopBar)
  await flushPromises()
  return w
}
const shown = (w: any) => ['next-step', 'next-name', 'next-who', 'next-open'].map(t => w.get(`[data-testid="${t}"]`).text())

describe('TopBar · next', () => {
  beforeEach(() => { setActivePinia(createPinia()); setTipLang('en'); vi.clearAllMocks() })

  it('这个 pattern 没跑过:第 1 步 look、该 you;题数只数当前 pattern 的', async () => {
    const w = await mountIt({ other: progress(3) })
    expect(w.get('[data-testid="next-group"] .key').text()).toBe('next')
    expect(shown(w)).toEqual(['step 1/4', 'look', 'you', 'questions 2'])
  })

  it('各步写进去后显示对的步、步名、该谁', async () => {
    for (const [step, name, who] of [[2, 'asking', 'skill'], [3, 'answer', 'you'], [4, 'revising', 'skill']] as const) {
      setActivePinia(createPinia())
      const w = await mountIt({ p: progress(step) })
      expect(shown(w)).toEqual([`step ${step}/4`, name, who, 'questions 2'])
      expect(w.get('[data-testid="next-group"]').attributes('data-step')).toBe(String(step))
    }
  })

  it('没选 pattern:第 1 步、0 道', async () => {
    const w = await mountIt({ p: progress(3) }, null)
    expect(shown(w)).toEqual(['step 1/4', 'look', 'you', 'questions 0'])
  })

  it('悬停:这一步做什么、做完怎么告诉会话、还能做什么,中英两版;后端报的问题接在末尾', async () => {
    const note = { en: 'the step record x cannot be read', zh: '步记录 x 读不出' }
    const w = await mountIt({ p: progress(3, { problems: ['步记录 x 读不出'], problems_bi: [note] }) })
    const g = w.get('[data-testid="next-group"]')
    expect(g.attributes('title')).toMatch(/^step 3 of 4, yours: answer the questions on the questions page/)
    expect(g.attributes('title')).toContain('You can also: you see a problem the skill did not ask about')
    expect(g.attributes('title')).toMatch(/\nNote: the step record x cannot be read$/)
    expect(w.get('[data-testid="next-open"]').attributes('title')).toMatch(/^questions of the current pattern/)
    setTipLang('zh')
    await flushPromises()
    expect(g.attributes('title')).toMatch(/^第 3 步，共 4 步，该你：在 questions 页答题/)
    expect(g.attributes('title')).toContain('还能做：skill 没问到的毛病你看见了 → 自己在图上写 feedback')
    expect(g.attributes('title')).toMatch(/\n注意：步记录 x 读不出$/)
  })

  it('窗口重新拿到焦点时重取;取失败写 load_failed', async () => {
    const w = await mountIt({ p: progress(2) })
    vi.mocked(api.getProgress).mockResolvedValue({ patterns: { p: progress(3) } } as any)
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(shown(w)[0]).toBe('step 3/4')
    vi.mocked(api.getProgress).mockRejectedValue(new Error('boom'))
    setActivePinia(createPinia())
    const w2 = mount(TopBar)
    await flushPromises()
    expect(w2.get('[data-testid="next-status"]').text()).toBe('load_failed')
    expect(w2.find('[data-testid="next-step"]').exists()).toBe(false)
  })
})

describe('nextCell', () => {
  it('四步的名字与该谁;每一步的悬停都写四种别的做法', () => {
    expect(Object.values(STEPS)).toEqual([
      { name: 'look', who: 'you' }, { name: 'asking', who: 'skill' }, { name: 'answer', who: 'you' },
      { name: 'revising', who: 'skill' }])
    for (const step of [1, 2, 3, 4] as const) {
      const c = nextCell(progress(step) as any, 5)
      expect(c.open).toBe(5)
      expect(c.tip.zh).toMatch(new RegExp(`^第 ${step} 步，共 4 步，该${step % 2 ? '你' : ' skill'}：`))
      for (const way of ['写 feedback', '放 positive sample', '说一句改掉', '「这里不对」']) expect(c.tip.zh).toContain(way)
      expect(c.tip.en).toMatch(new RegExp(`^step ${step} of 4, ${step % 2 ? 'yours' : 'the skill’s'}: `))
    }
    expect(nextCell(undefined, 0).step).toBe(1)
  })
})
