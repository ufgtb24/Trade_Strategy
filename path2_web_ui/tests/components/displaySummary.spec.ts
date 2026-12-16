/**
 * 图头 display 按钮上的摘要(src/components/displaySummary.ts):peaks 及其状态在永远不截的 head 里;档位、nodes k/n
 * 在放不下时从后往前截的 tail 里,先后是档位在前、nodes 在后(截的时候先截 nodes);悬停给出完整的摘要。
 */
import { describe, it, expect, afterEach } from 'vitest'
import { displaySummary, type DisplayState } from '../../src/components/displaySummary'
import { tipLang, tipText } from '../../src/i18n/tipText'

const base: DisplayState = { peaks: false, peaksStatus: null, level: null, nodes: null }

describe('displaySummary', () => {
  afterEach(() => { tipLang.value = 'en' })

  it('peaks and its status always sit whole in head, never in the truncatable tail', () => {
    for (const peaksStatus of [null, 'loading', 'load_failed', 'empty'] as const) {
      for (const level of [null, 'in_hit', 'qualified', 'detected'] as const) {
        for (const nodes of [null, { shown: 5, total: 5 }, { shown: 2, total: 7 }]) {
          const s = displaySummary({ peaks: true, peaksStatus, level, nodes })
          expect(s.head).toBe(peaksStatus ? `peaks ${peaksStatus}` : 'peaks')
          expect(s.tail).not.toContain('peaks')
          if (s.tail) expect(s.tail.startsWith('· ')).toBe(true)
        }
      }
    }
  })

  it('tail lists the level first and nodes last, so cutting from the back drops nodes first', () => {
    const s = displaySummary({ ...base, peaks: true, level: 'qualified', nodes: { shown: 4, total: 5 } })
    expect(s.head).toBe('peaks')
    expect(s.tail).toBe('· qualified · nodes 4/5')
    expect(displaySummary({ ...base, level: 'in_hit', nodes: { shown: 4, total: 6 } }))
      .toMatchObject({ head: '', tail: 'in_hit · nodes 4/6' })
  })

  it('nodes k/n only when some node is hidden; nothing from rows that do not apply', () => {
    expect(displaySummary({ ...base, level: 'detected', nodes: { shown: 3, total: 3 } }).tail).toBe('detected')
    expect(displaySummary(base)).toMatchObject({ head: '', tail: '' })
    expect(displaySummary({ ...base, peaks: true, peaksStatus: 'empty' })).toMatchObject({ head: 'peaks empty', tail: '' })
  })

  it('the hover gives the whole summary, in en and in zh', () => {
    const s = displaySummary({ peaks: true, peaksStatus: 'loading', level: 'qualified', nodes: { shown: 4, total: 5 } })
    expect(tipText(s.tip)).toContain('display: peaks loading · qualified · nodes 4/5.')
    tipLang.value = 'zh'
    expect(tipText(s.tip)).toContain('display：peaks loading · qualified · nodes 4/5。')
    expect(tipText(displaySummary(base).tip)).toBe('display：点开显示设置；再点一下或按 Esc 关上')
  })
})
