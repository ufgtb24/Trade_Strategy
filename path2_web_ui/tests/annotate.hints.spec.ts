// 原话编辑器的提示列表(annotate/hints.ts;原子反馈 spec 第 1 节「提示」、第 4 节、D1):候选从全部记录里取
// (原子按字去重、跨 pattern,正样本和盲看记录也算;整行按共享认);挂着 node、话还空着时列这些 node 下用过的原子;
// 敲字时先整行、再原子和特征,就地筛(只留含着筛的字的,筛中的那一段加粗),按档、处数、最近用过排(D1 同档同处数时
// 最近的在前);整行只在同一个 pattern 里共享,别的 pattern 的、正样本与盲看里的只复制;
// 正在打的那一段;别的股票的日期。特征用过几处、原话里画线的特征名都照认引用的规则(annotate/mentions.ts):
// 提示里一个特征的处数 = 规则在同样的原话上认出它的记录数。
import { describe, it, expect } from 'vitest'
import {
  buildHintPool, datesIn, foreignDates, glossOf, hintQuery, HINT_MAX, LINE_MAX, featureMarks, matchParts, nodeHints, triggerHints, triggerQuery, typedHints,
  type HintCtx,
} from '../src/annotate/hints'
import { counted, mentions } from '../src/annotate/mentions'
import { lineText, type AnnChart, type AnnFeedback, type AnnLine, type AnnSample, type AnnState } from '../src/annotate/model'
import { bodyMarks } from '../src/annotate/exits'

const blk = (node: string) => ({ node, seen: [] as [string, string][], ver: 'v1' })
const line = (body: AnnLine['body'], nodes: string[] = [], extra: Partial<AnnLine> = {}): AnnLine =>
  ({ body, ...(nodes.length ? { nodes: nodes.map(blk) } : {}), ...extra })
const fb = (id: string, lines: AnnLine[] | null, extra: Partial<AnnFeedback> = {}): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
  ...(lines ? { lines, note: lines.map(l => lineText(l)).join('\n') } : {}),
  ...extra,
})
const smp = (id: string, lines: AnnLine[], extra: Partial<AnnSample> = {}): AnnSample => ({
  id, date: '2025-02-03', pattern: 'p', judgment: 'pos', members: [], lines,
  note: lines.map(l => lineText(l)).join('\n'), ...extra,
})
const chart = (symbol: string, feedback: AnnFeedback[] = [], samples: AnnSample[] = []): AnnChart =>
  ({ symbol, boxes: [], samples, ...(feedback.length ? { feedback } : {}) })
const state = (charts: AnnChart[], features: AnnState['features'] = []): AnnState =>
  ({ machine: 'pc', data_fingerprint: null, features, patterns: [{ name: 'p' }, { name: 'q' }], charts })
const ctx = (nodes: string[] = [], extra: Partial<HintCtx> = {}): HintCtx => ({ pattern: 'p', nodes, selfId: null, ...extra })
const pick = (items: { kind: string; text: string; places: number }[]) => items.map(i => [i.kind, i.text, i.places])

describe('候选:原子按字去重、跨 pattern;整行按共享认', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line(['先', { atom: '持续阴跌' }, '再', { atom: '放量' }], ['step'])]),
      fb('f-pc-2', [line([{ atom: '持续阴跌' }], ['plateau']), line([{ atom: '持续阴跌' }, '又一次'], ['step'])]),
      fb('f-pc-3', null, { note: '旧写法里写了派发两个字', nodes: ['step'] }),
    ]),
    chart('BBB', [
      fb('f-pc-4', [line([{ atom: '持续阴跌' }], ['new_plat'])], { pattern: 'q', start: '2025-03-03', end: '2025-03-05' }),
      fb('f-pc-5', [line(['共享的一行'], ['step'], { issue: 'i-pc-1' })]),
      fb('f-pc-6', [line(['共享的一行'], ['plateau'], { issue: 'i-pc-1', from: 'f-pc-5' })]),
      fb('f-pc-7', [line(['共享的一行'], [])]),                                      // 字一样、没共享:处数少,被并掉
      fb('f-pc-8', [line(['盲看里写的'])], { source: 'random', answer: 'neg' }),
    ], [smp('s-pc-9', [line([{ atom: '放量' }, '后站稳'])])]),
  ], [{ id: 'w-pc-1', name: '派发', definition: '机构在高位卖出离场\n都要有:……' }])
  const pool = buildHintPool(st)

  it('原子:同一个字一条,一条记录里用几次算一处;正样本、别的 pattern 也算;各处记着用到它的那几行挂的 node', () => {
    const a = pool.atoms.find(e => e.text === '持续阴跌')!
    expect(a.places.map(p => [p.id, p.pattern, p.nodes])).toEqual([
      ['f-pc-1', 'p', ['step']], ['f-pc-2', 'p', ['plateau', 'step']], ['f-pc-4', 'q', ['new_plat']]])
    expect(pool.atoms.find(e => e.text === '放量')!.places.map(p => p.id)).toEqual(['f-pc-1', 's-pc-9'])
  })

  it('特征:原话(新写法按行、旧写法按 note)里写了它的名字的算一处', () => {
    expect(pool.features.map(e => [e.text, e.places.map(p => [p.id, p.nodes])]))
      .toEqual([['派发', [['f-pc-3', ['step']]]]])
  })

  it('整行:带同一个 issue 的各行是一条,挑来的那一处取最早写下的(没有 from 的);字一样的只留处数多的;正样本、盲看里的只能复制', () => {
    const shared = pool.lines.find(e => e.text === '共享的一行')!
    expect(shared.places.map(p => p.id)).toEqual(['f-pc-5', 'f-pc-6'])
    expect(shared.line).toEqual({ issue: 'i-pc-1', from: 'f-pc-5', line: 0, share: true, nodes: ['step'], body: ['共享的一行'] })
    expect(pool.lines.filter(e => e.text === '共享的一行')).toHaveLength(1)
    expect(pool.lines.find(e => e.text === '盲看里写的')!.line).toMatchObject({ share: false, issue: null, from: 'f-pc-8' })
    expect(pool.lines.find(e => e.text === '放量后站稳')!.line).toMatchObject({ share: false, from: 's-pc-9' })
    // 自己没共享过的一行:能共享,还没有 issue 值;记下第几行
    expect(pool.lines.find(e => e.text === '持续阴跌又一次')!.line).toMatchObject({ share: true, issue: null, from: 'f-pc-2', line: 1 })
  })
})

describe('特征用过几处:和画线同一条认法(认引用的规则)', () => {
  const st = state([
    chart('AAA', [
      fb('f-lm-1', [line(['平台交界放量之后回落'], ['step'])]),                      // 只算「平台交界放量」
      fb('f-lm-2', [line(['先放量,再到平台交界放量'], ['plateau'])]),                // 两个都写了
      fb('f-lm-3', [line([{ atom: '持续放量' }], [])]),                              // 主动引用里面套着的「放量」不算
      fb('f-lm-4', null, { note: '平台交界放量', nodes: ['step'] }),                      // 旧写法按 note
      fb('f-lm-5', [line([{ atom: '放量' }, '之后'], [])]),                          // 主动引用接上了「放量」:算
    ], [smp('s-lm-6', [line(['又放量'])])]),                                          // sample 原话也算
  ], [{ id: 'w-lm-1', name: '放量' }, { id: 'w-lm-2', name: '平台交界放量' }, { id: 'w-lm-3', name: '  ' }])
  const places = (name: string) => buildHintPool(st).features.find(e => e.text === name)!.places.map(p => p.id)

  it('名字套在更长的特征名里、套在主动引用里的不算一处;单独写了的、主动引用它的照算', () => {
    expect(places('平台交界放量')).toEqual(['f-lm-1', 'f-lm-2', 'f-lm-4'])
    expect(places('放量')).toEqual(['f-lm-2', 'f-lm-5', 's-lm-6'])
  })

  it('处数等于认引用的规则在同样原话上认出这个特征的记录数', () => {
    const recs = st.charts.flatMap(c => [
      ...(c.feedback ?? []).map(f => ({ id: f.id, kind: 'feedback' as const, bodies: f.lines?.map(l => bodyMarks(l.body).body) ?? [f.note ?? ''] })),
      ...c.samples.map(x => ({ id: x.id, kind: 'sample' as const, bodies: x.lines?.map(l => bodyMarks(l.body).body) ?? [x.note ?? ''] })),
    ])
    for (const f of st.features) {
      const want = recs.filter(r => r.bodies.some(b => mentions(b, r.kind, st.features).some(m => counted(m) && m.fids.includes(f.id))))
        .map(r => r.id)
      expect(places(f.name), f.name).toEqual(want)
    }
  })

  it('名字是空的特征一处也不算', () => {
    expect(places('  ')).toEqual([])
  })
})

describe('挂着 node、话还空着:这些 node 下用过的原子', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '甲' }, { atom: '乙' }], ['step'])]),
      fb('f-pc-2', [line([{ atom: '乙' }, { atom: '丙' }], ['step'])]),
      fb('f-pc-3', [line([{ atom: '丙' }], ['step'])]),
      fb('f-pc-4', [line([{ atom: '丁' }], ['plateau'])]),                    // 别的 node:不列
      fb('f-pc-5', [line([{ atom: '戊' }, { atom: '己' }], ['step'])], { pattern: 'q' }),   // 别的 pattern 上同名 node:排在后面
      fb('f-pc-6', [line([{ atom: '戊' }], ['x'])], { pattern: 'q' }),
    ]),
  ])
  const pool = buildHintPool(st)

  it('同 pattern 的在前、按处数排;处数一样时最近用过的在前(D1);别的 pattern 上同名 node 的排后', () => {
    // 乙 2 处(最近 f-pc-2)、丙 2 处(最近 f-pc-3):一样多,丙更近排前;甲 1 处
    expect(pick(nodeHints(pool, ctx(['step'])))).toEqual([
      ['atom', '丙', 2], ['atom', '乙', 2], ['atom', '甲', 1], ['atom', '戊', 2], ['atom', '己', 1]])
  })

  it('悬停附的一处是最近用过的那一处', () => {
    const it = nodeHints(pool, ctx(['step'])).find(x => x.text === '乙')!
    expect(it.latest).toMatchObject({ id: 'f-pc-2', symbol: 'AAA', start: '2025-01-06' })
  })

  it('没挂 node 不列;最多 HINT_MAX 条', () => {
    expect(nodeHints(pool, ctx([]))).toEqual([])
    const many = buildHintPool(state([chart('AAA', Array.from({ length: 12 }, (_, k) =>
      fb(`f-pc-${k + 1}`, [line([{ atom: `原子${k}` }], ['step'])])))]))
    expect(nodeHints(many, ctx(['step']))).toHaveLength(HINT_MAX)
  })
})

describe('敲字:先整行、再原子和特征;就地筛,按档、处数、最近排', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '放量突破' }], ['step'])]),                      // 档 0
      fb('f-pc-2', [line([{ atom: '突破放量' }], ['plateau'])]),                   // 档 1(同 pattern 别的 node)
      fb('f-pc-3', [line([{ atom: '缩量放量' }], ['x'])], { pattern: 'q' }),        // 档 2
      fb('f-pc-4', [line([{ atom: '放量突破' }], ['plateau'])]),
      fb('f-pc-5', [line(['放量之后回落'], ['step'])]),
      fb('f-pc-6', [line(['这里放量太晚'], ['step'])]),
      fb('f-pc-7', [line(['ABC Volume'])]),
      fb('f-pc-8', [line(['放量了又回落'], ['step'])], { pattern: 'q' }),           // 别的 pattern 的整行:只复制
    ]),
  ], [{ id: 'w-pc-1', name: '放量阳线' }, { id: 'w-pc-2', name: '缩量' }])
  const pool = buildHintPool(st)

  it('整行拿整行的字筛,原子和特征拿正在打的那一段筛;只留筛中的;按档(同 pattern 同 node → 同 pattern 别的 node → 其余)、处数、最近', () => {
    const got = typedHints(pool, ctx(['step']), '放量', '放量')
    expect(pick(got)).toEqual([
      ['line', '这里放量太晚', 1], ['line', '放量之后回落', 1], ['line', '放量了又回落', 1],   // 整行:档 0 两条最近的在前,别的 pattern 的档 2
      ['atom', '放量突破', 2],                                       // 档 0
      ['atom', '突破放量', 1],                                       // 档 1
      ['atom', '缩量放量', 1], ['feature', '放量阳线', 0]])          // 档 2:处数多的在前
    expect(got.map(i => i.match)).toEqual([[2, 4], [0, 2], [0, 2], [0, 2], [2, 4], [2, 4], [0, 2]])
  })

  it('整行挑来:同一个 pattern 里的共享;别的 pattern 的只复制;挑到只复制的地方(copyOnly)一律复制', () => {
    const shares = (c: HintCtx) => typedHints(pool, c, '回落', '回落').filter(i => i.kind === 'line').map(i => [i.text, i.line!.share])
    expect(shares(ctx(['step']))).toEqual([['放量之后回落', true], ['放量了又回落', false]])
    expect(shares(ctx(['step'], { copyOnly: true }))).toEqual([['放量之后回落', false], ['放量了又回落', false]])
  })

  it('筛不中就没有;不接整行时(whole 为 null)不列整行;正在写的这条自己的行不列', () => {
    expect(typedHints(pool, ctx(['step']), '跌破', '跌破')).toEqual([])
    expect(typedHints(pool, ctx(['step']), null, '放量').every(i => i.kind !== 'line')).toBe(true)
    expect(typedHints(pool, ctx(['step'], { selfId: 'f-pc-5' }), '放量', '放量').map(i => i.text)).not.toContain('放量之后回落')
  })

  it('名字就是正在打的那一段的特征不列(挑了字不变,白吃一下 Enter);原子照列(挑了把这几个字换成原子)', () => {
    const p = buildHintPool(state([chart('AAA', [fb('f-pc-1', [line([{ atom: '缩量' }, '后'])])])],
                                  [{ id: 'w-pc-1', name: '缩量' }, { id: 'w-pc-2', name: '缩量横盘' }]))
    expect(pick(typedHints(p, ctx(), null, '缩量'))).toEqual([['atom', '缩量', 1], ['feature', '缩量横盘', 0]])
  })

  it('英文不分大小写', () => {
    expect(pick(typedHints(pool, ctx(), 'volume', 'volume'))).toEqual([['line', 'ABC Volume', 1]])
  })

  it('整行最多 LINE_MAX 条,一共最多 HINT_MAX 条', () => {
    const many = buildHintPool(state([chart('AAA', [
      ...Array.from({ length: 6 }, (_, k) => fb(`f-pc-${k + 1}`, [line([`放行${k}`])])),
      ...Array.from({ length: 9 }, (_, k) => fb(`f-pc-${k + 11}`, [line([{ atom: `放子${k}` }])])),
    ])]))
    const got = typedHints(many, ctx(), '放', '放')
    expect(got.filter(i => i.kind === 'line')).toHaveLength(LINE_MAX)
    expect(got).toHaveLength(HINT_MAX)
  })

  it('处数一样、档一样时最近用过的在前(D1)', () => {
    const tie = buildHintPool(state([chart('AAA', [
      fb('f-pc-3', [line([{ atom: '量能甲' }], ['step'])]),
      fb('f-pc-9', [line([{ atom: '量能乙' }], ['step'])]),
    ])]))
    expect(typedHints(tie, ctx(['step']), '量能', '量能').map(i => i.text)).toEqual(['量能乙', '量能甲'])
  })

  it('筛中的那一段加粗', () => {
    expect(matchParts({ text: '突破放量', match: [2, 4] })).toEqual([{ text: '突破', bold: false }, { text: '放量', bold: true }])
    expect(matchParts({ text: '甲', match: null })).toEqual([{ text: '甲', bold: false }])
  })
})

describe('正在打的那一段', () => {
  it('从光标往回到最近的标点、空白、原子末尾或行首', () => {
    expect(hintQuery('放量', [], 2)).toEqual({ start: 0, q: '放量' })
    expect(hintQuery('这里买早了,放量', [], 8)).toEqual({ start: 6, q: '放量' })
    expect(hintQuery('这里买早了，放量', [], 8)).toEqual({ start: 6, q: '放量' })
    expect(hintQuery('甲乙放量', [{ s: 0, e: 2 }], 4)).toEqual({ start: 2, q: '放量' })
    expect(hintQuery('放量 ', [], 3)).toEqual({ start: 3, q: '' })
    expect(hintQuery('放量突破', [], 2)).toEqual({ start: 0, q: '放量' })      // 光标在中间:只取光标前
  })
})

describe('触发字 [ / 【:列全部原子、再列全部特征', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '放量突破' }], ['step'])]),                      // 档 0
      fb('f-pc-2', [line([{ atom: '持续阴跌' }], ['plateau'])]),                   // 档 1
      fb('f-pc-3', [line([{ atom: '缩量' }], ['x'])], { pattern: 'q' }),            // 档 2
      fb('f-pc-4', [line([{ atom: '持续阴跌' }], ['plateau'])]),
      fb('f-pc-5', [line(['放量之后回落'], ['step'])]),
    ]),
  ], [{ id: 'w-pc-1', name: '放量阳线' }])
  const pool = buildHintPool(st)

  it('光标前是触发字加接着打的字才算;隔着标点、空白、原子,或触发字在原子里的不算', () => {
    expect(triggerQuery('出现在[', [], 4)).toEqual({ start: 3, q: '' })
    expect(triggerQuery('出现在【', [], 4)).toEqual({ start: 3, q: '' })
    expect(triggerQuery('[', [], 1)).toEqual({ start: 0, q: '' })
    expect(triggerQuery('出现在[放量', [], 6)).toEqual({ start: 3, q: '放量' })
    expect(triggerQuery('出现在[放量 突破', [], 9)).toBeNull()                  // 触发字后打了空白
    expect(triggerQuery('出现在放量', [], 5)).toBeNull()                        // 没有触发字
    expect(triggerQuery('出现在[放量', [], 3)).toBeNull()                       // 光标在触发字前
    expect(triggerQuery('甲[乙放量', [{ s: 0, e: 3 }], 5)).toBeNull()           // 触发字在原子里
    expect(triggerQuery('[甲乙放量', [{ s: 1, e: 3 }], 5)).toBeNull()           // 隔着原子
  })
  it('刚打完触发字:全部原子在前、全部特征在后(不含整行),各自按档、处数排;不挂 node 也列', () => {
    expect(pick(triggerHints(pool, ctx(['step']), ''))).toEqual([['atom', '放量突破', 1], ['atom', '持续阴跌', 2], ['atom', '缩量', 1],
                                                                 ['feature', '放量阳线', 0]])
    expect(pick(triggerHints(pool, ctx(), ''))).toEqual([['atom', '持续阴跌', 2], ['atom', '放量突破', 1], ['atom', '缩量', 1],
                                                         ['feature', '放量阳线', 0]])
  })
  it('接着打的字拿来筛(含着就算),原子、特征各筛各的,筛中的那一段记下;都筛不中为空', () => {
    const got = triggerHints(pool, ctx(['step']), '量')
    expect(pick(got)).toEqual([['atom', '放量突破', 1], ['atom', '缩量', 1], ['feature', '放量阳线', 0]])
    expect(got.map(i => i.match)).toEqual([[1, 2], [1, 2], [1, 2]])
    expect(pick(triggerHints(pool, ctx(['step']), '阳线'))).toEqual([['feature', '放量阳线', 0]])
    // 名字就是打的这几个字的特征也列(挑了把触发字换掉)
    expect(pick(triggerHints(pool, ctx(['step']), '放量阳线'))).toEqual([['feature', '放量阳线', 0]])
    expect(triggerHints(pool, ctx(['step']), '派发')).toEqual([])
  })
  it('不限条数', () => {
    const many = state([chart('AAA', Array.from({ length: HINT_MAX + 5 }, (_, k) =>
      fb(`f-pc-${k + 1}`, [line([{ atom: `说法${k}` }], ['step'])])))])
    expect(triggerHints(buildHintPool(many), ctx(['step']), '')).toHaveLength(HINT_MAX + 5)
  })
})

describe('原话里的特征名', () => {
  const feats = [{ id: 'w-1', name: '放量' }, { id: 'w-2', name: '平台交界放量', definition: '交界那几根放量' },
                 { id: 'w-3', name: '派发', definition: '机构出货\n都要有：……' }, { id: 'w-4', name: '空定义', definition: '  ' }]
  it('字和名字一字不差的各处都认,带上那个特征的定义(没写、只有空白为 null)', () => {
    expect(featureMarks(['疑似派发，之后放量'], feats)).toEqual([
      { s: 2, e: 4, name: '派发', definition: '机构出货\n都要有：……', state: 'auto_matched' },
      { s: 7, e: 9, name: '放量', definition: null, state: 'auto_matched' },
    ])
    expect(featureMarks(['空定义'], feats)).toEqual([{ s: 0, e: 3, name: '空定义', definition: null, state: 'auto_matched' }])
    expect(featureMarks(['阶跃太长'], feats)).toEqual([])
  })
  it('每处取能对上的最长名字,对上了就跳过它(同后端认引用的规则)', () => {
    expect(featureMarks(['平台交界放量之后又放量'], feats).map(m => [m.s, m.e, m.name]))
      .toEqual([[0, 6, '平台交界放量'], [9, 11, '放量']])
  })
  it('主动引用里面套着的短名字不认;主动引用的字就是特征名时整个认;别处没标的照认', () => {
    expect(featureMarks(['前期', { atom: '持续放量' }, '，后来又放量'], feats).map(m => [m.s, m.e, m.name]))
      .toEqual([[10, 12, '放量']])
    expect(featureMarks([{ atom: '放量' }, '之后'], feats).map(m => [m.s, m.e, m.name])).toEqual([[0, 2, '放量']])
  })
  it('位置是这一行 JS 字串里的位置(占两个单位的字之后照样对得上)', () => {
    const body = ['𠀀', { atom: '派发' }, '后放量']
    const text = '𠀀派发后放量'
    expect(featureMarks(body, feats).map(m => text.slice(m.s, m.e))).toEqual(['派发', '放量'])
  })
  it('几个特征同名时取有定义的那个的定义;空名字不认', () => {
    expect(featureMarks(['放量'], [{ id: 'a', name: '放量' }, { id: 'b', name: '放量', definition: '量比放大' },
                                   { id: 'c', name: ' ', definition: 'x' }]))
      .toEqual([{ s: 0, e: 2, name: '放量', definition: '量比放大', state: 'auto_matched' }])
  })
})

describe('别的股票的日期', () => {
  it('认得几种写法;紧挨着数字的不算', () => {
    expect(datesIn('07-25 起放量,2024-08-01 见顶,8/3、8月5日回落,12345-6').map(d => d.text))
      .toEqual(['07-25', '2024-08-01', '8/3', '8月5日'])
  })
  it('只标和挑来那一处原话里写法一样的(改过的不再标)', () => {
    const src = '07-25→08-01 阶跃'
    expect(foreignDates('07-25→08-01 阶跃', src).map(d => [d.s, d.text])).toEqual([[0, '07-25'], [6, '08-01']])
    expect(foreignDates('07-25→08-03 阶跃', src).map(d => d.text)).toEqual(['07-25'])
  })
})

describe('特征的释义', () => {
  it('定义的头一行;没有为 null', () => {
    expect(glossOf('机构在高位卖出离场\n都要有:……')).toBe('机构在高位卖出离场')
    expect(glossOf(undefined)).toBeNull()
    expect(glossOf('\n\n')).toBeNull()
  })
})
