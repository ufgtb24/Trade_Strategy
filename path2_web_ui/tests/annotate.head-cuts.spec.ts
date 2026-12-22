// 行首里拨一个 node 的两头(annotate/headCuts.ts):一头三种样子、按交易日挪、拨回 app 那天等于没动、认可、
// 回到没动、点事件起止一起挪、开口那一头从第一个买点日那段起(D4);块和切法记录怎么对上(补认按形状或样本日认,同后端
// heads.block_hits_cut)、和另一份相交时拦下(否认、补认也算);写前的 ≠app(同后端 check_cut 的 ends,只算 hit)与悬停的写法。
import { describe, it, expect } from 'vitest'
import {
  agree, appDay, blockHasCut, clashingNodes, cutEnds, cutsOfLines, dial, dialTo, endView, isEmptyCut, isOpen, pivotSpan, reset,
  sameAdd, sameCut, tagTitle,
  type CutDraft, type HeadCtx,
} from '../src/annotate/headCuts'
import type { HitShape } from '../src/annotate/lineHeads'
import type { AnnCut } from '../src/annotate/model'

const D = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10', '2025-01-13']
const LAST = '2025-12-31'
const span = (a: string, b: string): [string, string] => [a, b]
const ctx = (seen: [string, string][], extra: Partial<HeadCtx> = {}): HeadCtx =>
  ({ seen, pivot: seen[0], point: false, ...extra })

describe('一头的样子', () => {
  it('没动:写 app 那天;开口的写 …;认可的等于 app 那天;拨过的写拨到的那天', () => {
    const c = ctx([span('2025-01-06', '2025-01-08')])
    expect(endView(null, c, 'start')).toEqual({ day: '2025-01-06', state: 'app', app: '2025-01-06' })
    expect(endView({ end: '2025-01-08' }, c, 'end')).toEqual({ day: '2025-01-08', state: 'agree', app: '2025-01-08' })
    expect(endView({ end: '2025-01-09' }, c, 'end')).toEqual({ day: '2025-01-09', state: 'moved', app: '2025-01-08' })
    // 一族里起点相同、终点各不相同:终点开口,app 那天取 pivot(第一个买点日那段)的终点
    const open = ctx([span('2025-01-06', '2025-01-07'), span('2025-01-06', '2025-01-09')],
                     { pivot: span('2025-01-06', '2025-01-09') })
    expect(isOpen(open.seen, 'end')).toBe(true)
    expect(isOpen(open.seen, 'start')).toBe(false)
    expect(endView(null, open, 'end')).toEqual({ day: null, state: 'app', app: '2025-01-09' })
    expect(appDay(open, 'start')).toBe('2025-01-06')
  })

  it('点事件:两头都看起点那一个日子', () => {
    const c = ctx([span('2025-01-07', '2025-01-07')], { point: true })
    expect(endView({ start: '2025-01-08', end: '2025-01-08' }, c, 'end').state).toBe('moved')
    expect(endView(null, c, 'start')).toEqual({ day: '2025-01-07', state: 'app', app: '2025-01-07' })
  })
})

describe('拨', () => {
  const c = ctx([span('2025-01-06', '2025-01-08')])
  it('一格一根交易日(跳过周末);拨回 app 那天这一头拿掉;Shift 一格几根由调用方给步数', () => {
    expect(dial(null, c, 'start', -1, D, LAST)).toEqual({ start: '2025-01-03' })
    expect(dial(null, c, 'start', -2, D, LAST)).toEqual({ start: '2025-01-02' })
    expect(dial({ start: '2025-01-03' }, c, 'start', 1, D, LAST)).toEqual({})           // 回到 app 那天 = 没动
    expect(dial(null, c, 'end', 1, D, LAST)).toEqual({ end: '2025-01-09' })
    expect(dial({ end: '2025-01-09' }, c, 'end', 5, D, LAST)).toEqual({ end: '2025-01-13' })    // 到图的末尾就停
    expect(dial(null, c, 'start', -5, D, LAST)).toEqual({ start: '2025-01-02' })               // 到图的开头就停
  })
  it('不联动:拨一头另一头原样;起点不越过终点(没动的终点按外包络)', () => {
    expect(dial({ end: '2025-01-10' }, c, 'start', -1, D, LAST)).toEqual({ start: '2025-01-03', end: '2025-01-10' })
    expect(dial(null, c, 'start', 5, D, LAST)).toEqual({ start: '2025-01-08' })
    expect(dial({ end: '2025-01-07' }, c, 'start', 3, D, LAST)).toEqual({ start: '2025-01-07', end: '2025-01-07' })
    expect(dial({ start: '2025-01-07' }, c, 'end', -3, D, LAST)).toEqual({ start: '2025-01-07', end: '2025-01-07' })
  })
  it('不越过训练段末日', () => {
    expect(dial(null, c, 'end', 5, D, '2025-01-09')).toEqual({ end: '2025-01-09' })
  })
  it('开口那一头第一次拨从 pivot 那段的值起;一根一根拨,每一天都停得住、算拨过,pivot 那天也是;回到没动只有 Backspace', () => {
    const open = ctx([span('2025-01-06', '2025-01-07'), span('2025-01-06', '2025-01-09')],
                     { pivot: span('2025-01-06', '2025-01-07') })
    // 新平台到第一次买错的前一天为止(pivot 那天)是最常要说的;以前拨到它就被当成没动、变回 …
    expect(dial(null, open, 'end', -1, D, LAST)).toEqual({ end: '2025-01-06' })
    expect(dial({ end: '2025-01-06' }, open, 'end', 1, D, LAST)).toEqual({ end: '2025-01-07' })
    expect(dial({ end: '2025-01-07' }, open, 'end', 1, D, LAST)).toEqual({ end: '2025-01-08' })
    expect(dial({ end: '2025-01-08' }, open, 'end', -1, D, LAST)).toEqual({ end: '2025-01-07' })
    expect(dialTo(null, open, 'end', '2025-01-07', D, LAST)).toEqual({ end: '2025-01-07' })
    for (const day of ['2025-01-07', '2025-01-09']) {           // 等于哪个 hit 的那天都是拨过,不是认可
      expect(endView({ end: day }, open, 'end')).toEqual({ day, state: 'moved', app: '2025-01-07' })
    }
    expect(reset({ end: '2025-01-07' }, open, 'end')).toEqual({})
  })
  it('开口那一头认可不了:空格什么都不改;不开口的另一头照样认可', () => {
    const open = ctx([span('2025-01-06', '2025-01-07'), span('2025-01-06', '2025-01-09')])
    expect(agree(null, open, 'end')).toEqual({})
    expect(agree({ end: '2025-01-08' }, open, 'end')).toEqual({ end: '2025-01-08' })
    expect(agree(null, open, 'start')).toEqual({ start: '2025-01-06' })
  })
  it('点事件起止一起挪、一起认可、一起回到没动', () => {
    const p = ctx([span('2025-01-07', '2025-01-07')], { point: true })
    expect(dial(null, p, 'start', 2, D, LAST)).toEqual({ start: '2025-01-09', end: '2025-01-09' })
    expect(dial({ start: '2025-01-09', end: '2025-01-09' }, p, 'end', -2, D, LAST)).toEqual({})
    expect(agree(null, p, 'start')).toEqual({ start: '2025-01-07', end: '2025-01-07' })
    expect(reset({ start: '2025-01-09', end: '2025-01-09' }, p, 'start')).toEqual({})
  })
  it('从不是交易日的日子起拨:往后一格是它后面第一根,往前一格是它前面那一根', () => {
    expect(dial({ start: '2025-01-04' }, c, 'start', 1, D, LAST)).toEqual({})               // 01-06 是 app 那天
    expect(dial({ start: '2025-01-04' }, c, 'start', -1, D, LAST)).toEqual({ start: '2025-01-03' })
  })
  it('空格认可这一头、Backspace 回到没动;另一头不动', () => {
    expect(agree({ end: '2025-01-10' }, c, 'start')).toEqual({ start: '2025-01-06', end: '2025-01-10' })
    expect(reset({ start: '2025-01-03', end: '2025-01-10' }, c, 'start')).toEqual({ end: '2025-01-10' })
  })
})

describe('开口那一头从哪一段起(D4)', () => {
  const shapes: HitShape[] = [
    { start: '2025-01-02', buys: ['2025-01-10'], refs: [], nodes: { n: [span('2025-01-06', '2025-01-09')] } },
    { start: '2025-01-02', buys: ['2025-01-08'], refs: [], nodes: { n: [span('2025-01-06', '2025-01-07')] } },
  ]
  const seen = [span('2025-01-06', '2025-01-07'), span('2025-01-06', '2025-01-09')]
  it('这一处范围里买点日最早的那个 hit 的那一段;范围外的买点日不算;找不到取第一段', () => {
    expect(pivotSpan(shapes, { start: '2025-01-08', end: '2025-01-10' }, 'n', seen)).toEqual(span('2025-01-06', '2025-01-07'))
    expect(pivotSpan(shapes, { start: '2025-01-09', end: '2025-01-10' }, 'n', seen)).toEqual(span('2025-01-06', '2025-01-09'))
    expect(pivotSpan([], { start: '2025-01-08', end: '2025-01-10' }, 'n', seen)).toEqual(seen[0])
  })
})

const cut = (extra: Partial<AnnCut>): AnnCut => ({
  id: 'c-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: [span('2025-01-06', '2025-01-08')], ...extra })

describe('块和切法记录怎么对上', () => {
  it('node 相同,用户那段或见到的段和这一块相交', () => {
    const c = cut({ end: '2025-01-09' })
    expect(sameCut(c, 'step', [span('2025-01-08', '2025-01-10')])).toBe(true)
    expect(sameCut(c, 'step', [span('2025-01-09', '2025-01-09')])).toBe(true)            // 只和用户那段相交
    expect(sameCut(c, 'step', [span('2025-01-10', '2025-01-13')])).toBe(false)
    expect(sameCut(c, 'new_plat', [span('2025-01-08', '2025-01-10')])).toBe(false)
    expect(sameCut(c, 'step', [])).toBe(false)
    // 点事件挪远了:用户那段和这一块不相交,见到的段还相交,照样是这一份
    const moved = cut({ node: 'bo', seen: [span('2025-01-03', '2025-01-03')], start: '2025-01-09', end: '2025-01-09' })
    expect(sameCut(moved, 'bo', [span('2025-01-03', '2025-01-03')])).toBe(true)
    expect(sameCut(moved, 'bo', [span('2025-01-07', '2025-01-07')])).toBe(false)         // 另一组 bo
  })
  it('补认按形状认:node 相同、两边的 ref 都有且相交,不看日期;sameCut 不认补认', () => {
    const ref = span('2025-01-03', '2025-01-06')
    const add = cut({ seen: [], add: true, ref, start: '2025-01-13', end: '2025-01-13' })
    expect(sameAdd(add, 'step', span('2025-01-06', '2025-01-07'), null)).toBe(true)
    expect(sameAdd(add, 'step', span('2025-01-08', '2025-01-09'), null)).toBe(false)      // 另一次形状
    expect(sameAdd(add, 'step', undefined, null)).toBe(false)
    expect(sameAdd(add, 'today', ref, null)).toBe(false)
    expect(sameAdd(cut({ seen: [], add: true }), 'step', undefined, null)).toBe(false)     // 两边都没有 ref:不算
    expect(sameAdd(cut({ end: '2025-01-09', ref }), 'step', ref, null)).toBe(false)       // 不是补认
    expect(sameCut(add, 'step', [span('2025-01-13', '2025-01-13')])).toBe(false)          // 日期碰上也不算
    // none 块(见到的段为空、ref 取存下的第一段)对得上
    expect(blockHasCut(add, { node: 'step', seen: [], ref }, null)).toBe(true)
    expect(blockHasCut(cut({ end: '2025-01-09' }), { node: 'step', seen: [], ref }, null)).toBe(false)
  })
  it('补认按样本日认:块所在的这一处就是它记下的样本日;只有一边有 ref 或两边都没有、又不是那一天时不算', () => {
    // 两个 app 什么都没认出的正样本(01-09、01-13):各补各的
    const first = cut({ seen: [], add: true, start: '2025-01-06', end: '2025-01-07', sample_date: '2025-01-09' })
    expect(sameAdd(first, 'step', undefined, '2025-01-09')).toBe(true)
    expect(sameAdd(first, 'step', undefined, '2025-01-13')).toBe(false)                  // 另一个正样本
    expect(sameAdd(first, 'step', undefined, null)).toBe(false)                          // 反馈、band 上起的
    expect(sameAdd(first, 'today', undefined, '2025-01-09')).toBe(false)
    // 拿掉重挂:块按当前版重取后带上 ref,说它的那个样本照样认得回
    expect(blockHasCut(first, { node: 'step', seen: [span('2025-01-06', '2025-01-07')], ref: span('2025-01-03', '2025-01-07') },
                       '2025-01-09')).toBe(true)
    // 同一次形状(两边都有 ref、相交)的两个正样本照旧共用一份
    const shaped = cut({ seen: [], add: true, ref: span('2025-01-03', '2025-01-06'), sample_date: '2025-01-09' })
    expect(sameAdd(shaped, 'step', span('2025-01-06', '2025-01-07'), '2025-01-13')).toBe(true)
  })
  it('删反馈时:行首挂的 node 对得上的才算它的切法记录(补认按形状;反馈这一处不是样本日)', () => {
    const lines = [{ nodes: [{ node: 'step', seen: [span('2025-01-07', '2025-01-07')], ver: 'v1',
                               ref: span('2025-01-06', '2025-01-07') }] }, {}]
    expect(cutsOfLines([cut({ end: '2025-01-09' }), cut({ id: 'c-pc-2', node: 'today', end: '2025-01-09' }),
                        cut({ id: 'c-pc-3', seen: [], add: true, ref: span('2025-01-07', '2025-01-08') }),
                        cut({ id: 'c-pc-4', seen: [], add: true }),
                        cut({ id: 'c-pc-5', seen: [], add: true, sample_date: '2025-01-07' })], lines, null)
      .map(c => c.id)).toEqual(['c-pc-1', 'c-pc-3'])
  })
})

describe('和另一份相交时先拦下', () => {
  const draft = (extra: Partial<CutDraft>): CutDraft =>
    ({ id: null, base: null, node: 'step', seen: [span('2025-01-06', '2025-01-08')], ver: 'v1', ...extra })
  it('拨进同一个 node 上另一份已有记录的那段;两份草稿彼此相交;被草稿顶替的、两头都没动的不算', () => {
    const other = cut({ id: 'c-pc-2', seen: [span('2025-01-10', '2025-01-13')], start: '2025-01-10' })
    expect(clashingNodes([draft({ end: '2025-01-09' })], [other])).toEqual([])
    expect(clashingNodes([draft({ end: '2025-01-10' })], [other])).toEqual(['step'])
    expect(clashingNodes([draft({ end: '2025-01-10' }), draft({ id: 'c-pc-2', base: other })], [other])).toEqual([])
    expect(clashingNodes([draft({ end: '2025-01-10' }), draft({ seen: [span('2025-01-09', '2025-01-10')], start: '2025-01-09' })],
                         [])).toEqual(['step'])
    expect(clashingNodes([draft({ node: 'today', end: '2025-01-10' })], [other])).toEqual([])
  })
  it('否认、带日期的补认也算一份;不带日期的补认不和谁相交;什么都没说的草稿不算', () => {
    const other = cut({ id: 'c-pc-2', seen: [span('2025-01-08', '2025-01-10')], end: '2025-01-13' })
    expect(clashingNodes([draft({ deny: true })], [other])).toEqual(['step'])
    expect(clashingNodes([draft({ seen: [], add: true, start: '2025-01-13', end: '2025-01-13' })], [other])).toEqual(['step'])
    expect(clashingNodes([draft({ seen: [], add: true })], [other])).toEqual([])
    expect(clashingNodes([draft({})], [other])).toEqual([])
    expect([isEmptyCut({}), isEmptyCut({ deny: true }), isEmptyCut({ add: true }), isEmptyCut({ end: '2025-01-09' })])
      .toEqual([true, false, false, false])
  })
})

describe('写前的 ≠app(同后端 check_cut 的 ends)', () => {
  const shapes: HitShape[] = [
    { start: '2025-01-02', buys: ['2025-01-09'], refs: [span('2025-01-06', '2025-01-07')],
      nodes: { step: [span('2025-01-06', '2025-01-07')], new_plat: [span('2025-01-08', '2025-01-08')] } },
    { start: '2025-01-02', buys: ['2025-01-13'], refs: [span('2025-01-06', '2025-01-07')],
      nodes: { step: [span('2025-01-06', '2025-01-07')], new_plat: [span('2025-01-08', '2025-01-10')] } },
    { start: '2025-01-09', buys: ['2025-01-13'], refs: [span('2025-01-10', '2025-01-10')],
      nodes: { step: [span('2025-01-10', '2025-01-10')] } },
  ]
  it('按 ref 认同一次形状,每个 hit 一项,差几根 = app 那天下标减用户那天的;只列动过的头', () => {
    const e = cutEnds({ node: 'new_plat', seen: [span('2025-01-08', '2025-01-08')], end: '2025-01-09',
                       ref: span('2025-01-06', '2025-01-07') }, shapes, D, 'step')
    expect(e).toEqual({ end: { user: '2025-01-09', varied: true, app: [
      { hit: 0, day: '2025-01-08', diff: -1 }, { hit: 1, day: '2025-01-10', diff: 1 }] } })
    expect(tagTitle(e)).toEqual({
      en: 'differs from how the app cuts it here now (only a fact, not a verdict on the app)\n'
        + 'end: yours 2025-01-09; app 2025-01-08 (1 bar earlier), 2025-01-10 (1 bar later)',
      zh: '和 app 这里现在的切法不同（只陈述事实，不评判 app 对错）\n'
        + 'end：你的 2025-01-09；app 2025-01-08（早 1 根），2025-01-10（晚 1 根）' })
  })
  it('切的是基准 node:按 ref 认出的之外,再加上和用户那段共用 K 线的 hit', () => {
    const e = cutEnds({ node: 'step', seen: [span('2025-01-06', '2025-01-07')], end: '2025-01-10',
                       ref: span('2025-01-06', '2025-01-07') }, shapes, D, 'step')
    expect(e.end?.app).toEqual([{ hit: 0, day: '2025-01-07', diff: -3 }, { hit: 1, day: '2025-01-07', diff: -3 },
                                { hit: 2, day: '2025-01-10', diff: 0 }])
    expect(tagTitle(e)?.en).toBe('differs from how the app cuts it here now (only a fact, not a verdict on the app)\n'
      + 'end: yours 2025-01-10; app 2025-01-07 (3 bars earlier)')
  })
  it('没存 ref:按用户那段认;认可的那一头等于 app 那天时不挂', () => {
    const e = cutEnds({ node: 'new_plat', seen: [span('2025-01-08', '2025-01-08')], start: '2025-01-08' }, shapes, D, 'step')
    expect(e.start?.app.map(r => r.diff)).toEqual([0, 0])
    expect(tagTitle(e)).toBeNull()
    expect(tagTitle({})).toBeNull()
    expect(tagTitle(null)).toBeNull()
  })
  it('不在图上的日子差几根为 null', () => {
    const e = cutEnds({ node: 'new_plat', seen: [span('2025-01-08', '2025-01-08')], end: '2025-01-11' }, shapes, D, null)
    expect(e.end?.app.map(r => r.diff)).toEqual([null, null])
    expect(tagTitle(e)?.en).toContain('2025-01-08 (not on the chart), 2025-01-10 (not on the chart)')
    expect(tagTitle(e)?.zh).toContain('2025-01-08（不在图上），2025-01-10（不在图上）')
  })
})

describe('拨到某天(副图 band 上拖横杠的端头)', () => {
  const c = ctx([span('2025-01-06', '2025-01-08')])
  it('直接设成那一天;拨到 app 那天等于没动;不是交易日取它后面第一根', () => {
    expect(dialTo(null, c, 'start', '2025-01-03', D, LAST)).toEqual({ start: '2025-01-03' })
    expect(dialTo({ start: '2025-01-03' }, c, 'start', '2025-01-06', D, LAST)).toEqual({})
    expect(dialTo(null, c, 'end', '2025-01-11', D, LAST)).toEqual({ end: '2025-01-13' })
  })
  it('拦法同拨:起点不越过终点、终点不早于起点,不越过图的首尾与训练段末日;点事件起止一起挪', () => {
    expect(dialTo(null, c, 'start', '2025-01-10', D, LAST)).toEqual({ start: '2025-01-08' })
    expect(dialTo({ start: '2025-01-07' }, c, 'end', '2025-01-02', D, LAST)).toEqual({ start: '2025-01-07', end: '2025-01-07' })
    expect(dialTo(null, c, 'end', '2025-03-01', D, '2025-01-09')).toEqual({ end: '2025-01-09' })
    expect(dialTo(null, c, 'start', '2024-12-01', D, LAST)).toEqual({ start: '2025-01-02' })
    const p = ctx([span('2025-01-07', '2025-01-07')], { point: true })
    expect(dialTo(null, p, 'end', '2025-01-09', D, LAST)).toEqual({ start: '2025-01-09', end: '2025-01-09' })
  })
})
