// 对话样本(他在对话里对整天下的判断,annotate/saidSamples.ts;票 14):只取这张图、当前 pattern 的;被它盖掉的页面
// 样本编号;悬停两版(带原话与时刻,原话转义);bracket 轨上写 `said`、三角描虚线、悬停另加那一句;主图三角同样描虚线。
import { describe, it, expect, afterEach } from 'vitest'
import { COVERED_TIP, SAID_LABEL, coveredIds, saidOn, saidTip } from '../src/annotate/saidSamples'
import {
  CHIP_BG, SAID_DASH, annotateLayer, bracketGeometry, laneGeometry, mainSamplesSeries, packBrackets, type BracketItem,
} from '../src/render/annotateLanes'
import { tipLang, tipText } from '../src/i18n/tipText'
import type { SaidSample } from '../src/types'

const DATES = Array.from({ length: 8 }, (_, i) => `2025-01-${String(i + 2).padStart(2, '0')}`)
const BARS = DATES.map(date => ({ date, l: 10 } as any))
const said = (over: Partial<SaidSample> = {}): SaidSample => ({
  id: `sample AAA ${DATES[3]}`, symbol: 'AAA', date: DATES[3], pattern: 'p', judgment: 'pos',
  quote: '这天就该买 <b>', at: '2026-12-15T10:00:00Z', covers: [], ...over,
})

afterEach(() => { tipLang.value = 'en' })

describe('对话样本', () => {
  it('只取这张图、当前 pattern 的;老后端没带这个键时为空;盖掉的页面样本编号', () => {
    const xs = [said(), said({ id: 'sample BBB x', symbol: 'BBB' }), said({ pattern: 'q', covers: ['s-pc-9'] }),
                said({ id: `sample AAA ${DATES[5]}`, date: DATES[5], judgment: 'neg', covers: ['s-pc-1', 's-pc-2'] })]
    expect(saidOn(xs, 'AAA', 'p').map(s => s.date)).toEqual([DATES[3], DATES[5]])
    expect(saidOn(undefined, 'AAA', 'p')).toEqual([])
    expect(saidOn(xs, null, 'p')).toEqual([])
    expect([...coveredIds(saidOn(xs, 'AAA', 'p'))]).toEqual(['s-pc-1', 's-pc-2'])
  })
  it('悬停两版:写明来自对话、带他说的时刻与原话(原话转义,正常字体加浅灰底);被盖掉的页面样本另有一句', () => {
    const tip = saidTip(said())
    expect(tip.en).toMatch(/^said: you said this in the conversation/)
    expect(tip.en).toContain('2026-12-15T10:00:00Z')
    expect(tip.en).toContain(`<span style='font-family:sans-serif;background:${CHIP_BG};padding:0 4px;border-radius:3px'>`
                             + '这天就该买 &lt;b&gt;</span>')
    tipLang.value = 'zh'
    expect(tipText(tip)).toMatch(/^said：你在对话里说的，annotation-round 记成了 sample/)
    expect(tipText(COVERED_TIP)).toContain('盖掉了这个 sample')
    expect(saidTip(said({ quote: null })).zh).not.toContain('<span')
    expect(saidTip(said({ covers: ['s-pc-1'] })).en).toContain('<br>covers your sample on this day: s-pc-1')
    expect(saidTip(said()).en).not.toContain('covers')
  })
  it('bracket 轨:对话样本写 said、三角描虚线,悬停另加那一句;页面样本照旧', () => {
    const items: BracketItem[] = [
      { id: 's1', start: DATES[1], end: DATES[2], pos: true, letter: 'a', faded: true, emphasis: 0, mark: null,
        tip: COVERED_TIP },
      { id: said().id, start: DATES[3], end: DATES[3], pos: true, letter: SAID_LABEL, faded: false, emphasis: 0,
        mark: { sign: '✓', tip: 'matched · buy +0' }, said: true, tip: saidTip(said()) },
    ]
    const bg = bracketGeometry(1)
    const l = annotateLayer(BARS, {
      lanes: [], geom: laneGeometry([], bg.top + bg.h).geom, nameOf: () => null, selectedId: null, preview: null,
      draft: null, zoom: null, width: 800, bracket: { geom: bg, placed: packBrackets(items, DATES).placed },
    })
    const s = l.series.find(x => x.name === 'annotation-brackets')
    const api = (row: any[]) => ({ size: () => [10], coord: ([i]: number[]) => [i * 10 + 5], value: (k: number) => row[k] })
    const k = (s.data as any[][]).findIndex(r => r[1] === 3)
    const kids = s.renderItem({ dataIndex: k }, api(s.data[k])).children
    expect(kids.find((c: any) => c.type === 'polygon').style.lineDash).toEqual(SAID_DASH)
    expect(kids.find((c: any) => c.type === 'text').style.text).toBe('said {bg|✓}')
    tipLang.value = 'zh'
    expect(s.tooltip.formatter({ dataIndex: k })).toContain('你在对话里说的')
    const j = 1 - k
    expect(s.renderItem({ dataIndex: j }, api(s.data[j])).children.find((c: any) => c.type === 'polygon').style.lineDash)
      .toBeUndefined()
    expect(s.tooltip.formatter({ dataIndex: j })).toContain('盖掉了这个 sample')
  })
  it('主图:对话样本的三角描虚线、旁边写 said', () => {
    const opt: any = mainSamplesSeries(BARS, [
      { id: 's1', date: DATES[1], pos: true, selected: false, faded: false, letter: 'a' },
      { id: said().id, date: DATES[3], pos: false, selected: false, faded: false, letter: SAID_LABEL, said: true }])
    const api = (row: any[]) => ({ coord: ([i, y]: number[]) => [i * 10, y] , value: (k: number) => row[k] })
    const one = (i: number) => opt.renderItem({ dataIndex: i }, api(opt.data[i])).children
    expect(one(0)[0].style.lineDash).toBeUndefined()
    expect(one(1)[0].style.lineDash).toEqual(SAID_DASH)
    expect(one(1)[1].style.text).toBe('said')
  })
})
