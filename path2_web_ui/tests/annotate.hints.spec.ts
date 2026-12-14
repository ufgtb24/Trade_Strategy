// 提示列表(annotate/hints.ts;规格 .scratch/feature-unification/spec.md 第 7 节、D4～D6、D32,整行照原子反馈 spec
// 第 1 节「提示」、第 4 节):候选只有特征(同名的并一条,下次保存会补建的主动引用也算)和整行;挂着 node、话还空着时
// 列这些 node 下用过的特征;敲字时先是看得见已有的(同名、名字被包含),再整行、特征,就地筛(只留含着筛的字的,
// 筛中的那一段加粗);特征先按这个 pattern 用到没有排(用到 = mapping、样本收的框与属性、pattern 定义、样本原话、
// 反馈原话),写在反馈或样本一边时用到的里只在另一边用到的排后,同档按这一边用过的处数、最近用过排,不藏任何一条;整行只在同一个 pattern 里共享,
// 别的 pattern 的、正样本与盲看里的只复制;正在打的那一段;别的股票的日期。特征用过几处、原话里画线的特征名都照
// 认引用的规则(annotate/mentions.ts):提示里一个特征的处数 = 规则在同样的原话上认出它的记录数。
import { describe, it, expect } from 'vitest'
import {
  buildHintPool, datesIn, foreignDates, glossOf, hintQuery, HINT_MAX, LINE_MAX, SEEN_MAX, featureMarks, matchParts,
  formerFeature, namingHints, nodeHints, reuseOf, seenOf, triggerHints, triggerQuery, typedHints,
  type HintCtx, type HintItem,
} from '../src/annotate/hints'
import { counted, mentions } from '../src/annotate/mentions'
import {
  lineText, type AnnBox, type AnnChart, type AnnFeedback, type AnnLine, type AnnRead, type AnnSample, type AnnState,
} from '../src/annotate/model'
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
const bx = (id: string, feature: string | null, attrs?: Record<string, boolean>): AnnBox =>
  ({ id, feature, start: '2025-01-02', end: '2025-01-03', ...(attrs ? { attrs } : {}) }) as AnnBox
const chart = (symbol: string, feedback: AnnFeedback[] = [], samples: AnnSample[] = [], boxes: AnnBox[] = []): AnnChart =>
  ({ symbol, boxes, samples, ...(feedback.length ? { feedback } : {}) })
const state = (charts: AnnChart[], features: AnnState['features'] = [], patterns: AnnState['patterns'] = [{ name: 'p' }, { name: 'q' }]): AnnState =>
  ({ machine: 'pc', data_fingerprint: null, features, patterns, charts })
/** 只带状态(和名字历史)的读结果 */
const rd = (st: AnnState, extra: Partial<AnnRead> = {}): AnnRead => ({
  state: st, conflicts: [], unsynced: [], violations: [],
  fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [], revs: {}, next_seq: 100,
  ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 }, ...extra,
}) as AnnRead
const pool0 = (st: AnnState, extra: Partial<AnnRead> = {}) => buildHintPool(rd(st, extra))
const ctx = (nodes: string[] = [], extra: Partial<HintCtx> = {}): HintCtx => ({ pattern: 'p', nodes, selfId: null, ...extra })
const pick = (items: HintItem[]) => items.map(i => [i.seen ?? i.kind, i.text, i.places])

describe('候选:一列特征(同名并一条,下次保存会补建的也算);整行按共享认', () => {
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
  const pool = pool0(st)

  it('还没有特征记录的主动引用当一条特征:一条记录里用几次算一处;正样本、别的 pattern 也算;各处记着那几行挂的 node', () => {
    const a = pool.features.find(e => e.text === '持续阴跌')!
    expect(a.fids).toEqual([])
    expect(a.places.map(p => [p.id, p.pattern, p.nodes])).toEqual([
      ['f-pc-1', 'p', ['step']], ['f-pc-2', 'p', ['plateau', 'step']], ['f-pc-4', 'q', ['new_plat']]])
    expect(pool.features.find(e => e.text === '放量')!.places.map(p => p.id)).toEqual(['f-pc-1', 's-pc-9'])
    expect(pool.features.map(e => e.kind)).toEqual(['feature', 'feature', 'feature'])
  })

  it('特征:原话(新写法按行、旧写法按 note)里引用了它的算一处', () => {
    const f = pool.features.find(e => e.text === '派发')!
    expect([f.fids, f.places.map(p => [p.id, p.nodes])]).toEqual([['w-pc-1'], [['f-pc-3', ['step']]]])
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

  it('同名的几条特征并成一条(两台机器各建了一条),名字去掉首尾空白,定义取写了的那条的;框数、属性数加起来', () => {
    const p = pool0(state([chart('AAA', [], [], [bx('b-pc-1', 'w-1'), bx('b-pc-2', 'w-2', { 'w-1': false })])],
                          [{ id: 'w-1', name: ' 平台 ' }, { id: 'w-2', name: '平台', definition: '横着走' }, { id: 'w-3', name: '   ' }]))
    expect(p.features.map(e => [e.text, e.fids, e.definition, e.box, e.attr])).toEqual([['平台', ['w-1', 'w-2'], '横着走', 2, 1]])
  })

  it('不列:只被已删的特征叫过的字、首尾带空白的字;写着旧名的主动引用照名字历史算到现在那个特征上', () => {
    const st2 = state([chart('AAA', [
      fb('f-pc-1', [line([{ atom: '连续阴线' }, '和', { atom: ' 带空白' }, '和', { atom: '稳定' }])]),
    ])], [{ id: 'w-2', name: '企稳' }])
    const p = pool0(st2, { name_history: { features: [{ id: 'w-1', former_names: ['连续阴线'], deleted: true },
                                                      { id: 'w-2', former_names: ['稳定'] }],
                                           by_name: { 稳定: ['w-2'] } } })
    expect(p.features.map(e => [e.text, e.places.map(x => x.id)])).toEqual([['企稳', ['f-pc-1']]])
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
  const places = (name: string) => pool0(st).features.find(e => e.text === name)?.places.map(p => p.id) ?? []

  it('名字套在更长的特征名里、套在主动引用里的不算一处;单独写了的、主动引用它的照算', () => {
    expect(places('平台交界放量')).toEqual(['f-lm-1', 'f-lm-2', 'f-lm-4'])
    expect(places('放量')).toEqual(['f-lm-2', 'f-lm-5', 's-lm-6'])
  })

  it('处数等于认引用的规则在同样原话上认出这个特征的记录数', () => {
    const recs = st.charts.flatMap(c => [
      ...(c.feedback ?? []).map(f => ({ id: f.id, kind: 'feedback' as const, bodies: f.lines?.map(l => bodyMarks(l.body).body) ?? [f.note ?? ''] })),
      ...c.samples.map(x => ({ id: x.id, kind: 'sample' as const, bodies: x.lines?.map(l => bodyMarks(l.body).body) ?? [x.note ?? ''] })),
    ])
    for (const f of st.features.filter(x => x.name.trim())) {
      const want = recs.filter(r => r.bodies.some(b => mentions(b, r.kind, st.features).some(m => counted(m) && m.fids.includes(f.id))))
        .map(r => r.id)
      expect(places(f.name), f.name).toEqual(want)
    }
  })

  it('名字是空的特征不列', () => {
    expect(pool0(st).features.map(e => e.text)).not.toContain('')
  })
})

describe('用到(同后端 used_features 的五个来源)与排法(D4、D32)', () => {
  // p 的样本 s-1 收着框 b-1(框「横盘」、属性「缩量」);p 的 pattern 定义写了「放量」;p 的反馈写了「派发」;
  // 「回踩」只在 q 的反馈里;「突破」没人用,却处数最多(q 的反馈里写了三处);「企稳」由 mapping 对到 node
  const feats = [{ id: 'w-1', name: '横盘' }, { id: 'w-2', name: '缩量' }, { id: 'w-3', name: '放量' }, { id: 'w-4', name: '派发' },
                 { id: 'w-5', name: '回踩' }, { id: 'w-6', name: '突破' }, { id: 'w-7', name: '企稳' }]
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line(['派发'])]), fb('f-pc-2', [line(['派发'])]),
      fb('f-pc-3', [line(['回踩'])], { pattern: 'q' }),
      fb('f-pc-4', [line(['突破'])], { pattern: 'q' }), fb('f-pc-5', [line(['突破'])], { pattern: 'q' }),
      fb('f-pc-6', [line(['突破'])], { pattern: 'q' }),
    ], [smp('s-pc-1', [], { members: ['b-pc-1'] })], [bx('b-pc-1', 'w-1', { 'w-2': true })]),
  ], feats, [{ name: 'p', definition: '要有放量' }, { name: 'q' }])
  const pool = pool0(st)
  const order = (items: HintItem[]) => items.map(i => i.text)

  it('写 pattern 定义时两档:用到的在前(框、属性、pattern 定义、反馈原话、mapping 都算),同档按全部原话里的处数、最近、字', () => {
    const got = triggerHints(pool, ctx([], { mapped: new Set(['w-7']), kind: 'pattern_definition' }), '')
    // 用到:派发 2 处 → 其余 0 处,最近用到的框(横盘、缩量)在前;没用到:突破 3、回踩 1
    expect(order(got)).toEqual(['派发', '横盘', '缩量', '企稳', '放量', '突破', '回踩'])
  })

  it('写反馈时(不给 kind 也是):只在框、属性、样本原话里用到的排在用到的后面;同档按反馈原话里的处数', () => {
    const want = ['派发', '企稳', '放量', '横盘', '缩量', '突破', '回踩']
    expect(order(triggerHints(pool, ctx([], { mapped: new Set(['w-7']) }), ''))).toEqual(want)
    expect(order(triggerHints(pool, ctx([], { mapped: new Set(['w-7']), kind: 'feedback' }), ''))).toEqual(want)
  })

  it('写样本原话时同起名:只在反馈原话里用到的排在后面;同档按样本原话里的处数加框数、属性数', () => {
    expect(order(triggerHints(pool, ctx([], { mapped: new Set(['w-7']), kind: 'sample' }), '')))
      .toEqual(['横盘', '缩量', '企稳', '放量', '派发', '突破', '回踩'])
  })

  it('起名时:只在反馈原话里用到的排在有框或属性(等)的后面;同档按框数、属性数加样本原话里的处数', () => {
    const got = namingHints(pool, ctx([], { naming: true, mapped: new Set(['w-7']) }), '').list
    expect(order(got)).toEqual(['横盘', '缩量', '企稳', '放量', '派发', '突破', '回踩'])
    // 框数一样时,最近用到的框(编号的序号大)在前
    const p2 = pool0(state([chart('AAA', [], [smp('s-pc-1', [], { members: ['b-pc-1', 'b-pc-7'] })],
                                  [bx('b-pc-1', 'w-1'), bx('b-pc-7', 'w-2')])], feats.slice(0, 2)))
    expect(order(namingHints(p2, ctx([], { naming: true }), '').list)).toEqual(['缩量', '横盘'])
  })

  it('别的 pattern 的样本收的框、没被样本收着的框不算这个 pattern 用到', () => {
    const p2 = pool0(state([chart('AAA', [], [smp('s-pc-1', [], { pattern: 'q', members: ['b-pc-1'] })],
                                  [bx('b-pc-1', 'w-1'), bx('b-pc-2', 'w-2')])], feats.slice(0, 3)))
    const got = namingHints(p2, ctx([], { naming: true }), '').list
    expect(got.map(i => [i.text, i.box])).toEqual([['缩量', 1], ['横盘', 1], ['放量', 0]])
    expect(order(namingHints(p2, ctx([], { naming: true, pattern: 'q' }), '').list)).toEqual(['横盘', '缩量', '放量'])
  })

  it('pattern 定义带引用的各行照它认(退出的不算),没存就按纯文字认', () => {
    const p2 = pool0(state([chart('AAA')], feats.slice(0, 3),
      [{ name: 'p', definition: '横盘之后缩量', definition_lines: [{ body: [{ exit: '横盘' }, '之后', { atom: '缩量' }] }] }]))
    expect(order(triggerHints(p2, ctx(), ''))).toEqual(['缩量', '放量', '横盘'])
  })

  it('这个 pattern 什么都没用过:全部特征同在一档,按全局这一边的处数排(D32)', () => {
    // 写反馈:反馈原话里突破 3、派发 2、回踩 1,其余 0 按最近
    expect(order(triggerHints(pool, ctx([], { pattern: 'new' }), ''))).toEqual(['突破', '派发', '回踩', '横盘', '缩量', '企稳', '放量'])
    // 起名:框里横盘 1、缩量 1,其余 0 按最近(突破 f-pc-6、回踩 f-pc-3、派发 f-pc-2)
    expect(order(namingHints(pool, ctx([], { pattern: 'new', naming: true }), '').list))
      .toEqual(['横盘', '缩量', '突破', '回踩', '派发', '企稳', '放量'])
  })
})

describe('写在哪一边:反馈、样本各按自己那一边用过的排,不藏', () => {
  // 「稳定」反馈里带着否定写(还没稳定),正样本里照正面写;「持续阴跌」只在反馈里;「站上新平台」只画成框
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '持续阴跌' }], ['step'])]),
      fb('f-pc-2', [line(['还没', { atom: '稳定' }], ['step'])]),
      fb('f-pc-3', [line([{ atom: '持续阴跌' }], ['step'])]),
    ], [smp('s-pc-4', [line([{ atom: '稳定' }, '了'], ['step'])], { members: ['b-pc-5'] }),
        smp('s-pc-6', [line([{ atom: '稳定' }])])],
    [bx('b-pc-5', 'w-3')]),
  ], [{ id: 'w-1', name: '稳定' }, { id: 'w-2', name: '持续阴跌' }, { id: 'w-3', name: '站上新平台' }])
  const pool = pool0(st)

  it('写反馈:反馈里用过的在前,两边都用的照样在用到那一档;只画成框的排后;一条不少,显示的处数是全部原话里的', () => {
    expect(pick(triggerHints(pool, ctx(), ''))).toEqual([
      ['feature', '持续阴跌', 2], ['feature', '稳定', 3], ['feature', '站上新平台', 0]])
  })

  it('写样本原话:样本里用过的(原话、框)在前,只在反馈里用过的排后', () => {
    expect(pick(triggerHints(pool, ctx([], { kind: 'sample' }), ''))).toEqual([
      ['feature', '稳定', 3], ['feature', '站上新平台', 0], ['feature', '持续阴跌', 2]])
  })

  it('列表上显示的数(count)就是排序用的这一边的处数;places 仍是全部原话里的;最近用过的那一处只在这一边取', () => {
    const cnt = (items: HintItem[]) => items.map(i => [i.text, i.count, i.places, i.latest?.id ?? null])
    expect(cnt(triggerHints(pool, ctx(), ''))).toEqual([
      ['持续阴跌', 2, 2, 'f-pc-3'], ['稳定', 1, 3, 'f-pc-2'], ['站上新平台', 0, 0, null]])
    expect(cnt(triggerHints(pool, ctx([], { kind: 'sample' }), ''))).toEqual([
      ['稳定', 2, 3, 's-pc-6'], ['站上新平台', 1, 0, null], ['持续阴跌', 0, 2, null]])
    expect(cnt(triggerHints(pool, ctx([], { kind: 'pattern_definition' }), '')).map(x => x.slice(0, 3))).toEqual([
      ['稳定', 3, 3], ['持续阴跌', 2, 2], ['站上新平台', 0, 0]])
  })

  it('挂着 node、话还空着:同样按这一边的处数排', () => {
    expect(pick(nodeHints(pool, ctx(['step'])))).toEqual([['feature', '持续阴跌', 2], ['feature', '稳定', 3]])
    expect(pick(nodeHints(pool, ctx(['step'], { kind: 'sample' })))).toEqual([['feature', '稳定', 3], ['feature', '持续阴跌', 2]])
  })
})

describe('挂着 node、话还空着:这些 node 下用过的特征', () => {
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
  const pool = pool0(st)

  it('同 pattern 的在前、按处数排;处数一样时最近用过的在前(D1);别的 pattern 上同名 node 的排后', () => {
    // 乙 2 处(最近 f-pc-2)、丙 2 处(最近 f-pc-3):一样多,丙更近排前;甲 1 处
    expect(pick(nodeHints(pool, ctx(['step'])))).toEqual([
      ['feature', '丙', 2], ['feature', '乙', 2], ['feature', '甲', 1], ['feature', '戊', 2], ['feature', '己', 1]])
  })

  it('悬停附的一处是最近用过的那一处', () => {
    const it = nodeHints(pool, ctx(['step'])).find(x => x.text === '乙')!
    expect(it.latest).toMatchObject({ id: 'f-pc-2', symbol: 'AAA', start: '2025-01-06' })
  })

  it('没挂 node 不列;最多 HINT_MAX 条', () => {
    expect(nodeHints(pool, ctx([]))).toEqual([])
    const many = pool0(state([chart('AAA', Array.from({ length: 12 }, (_, k) =>
      fb(`f-pc-${k + 1}`, [line([{ atom: `说法${k}` }], ['step'])])))]))
    expect(nodeHints(many, ctx(['step']))).toHaveLength(HINT_MAX)
  })
})

describe('敲字:先看得见已有的,再整行、特征;就地筛,按档、处数、最近排', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '放量突破' }], ['step'])]),
      fb('f-pc-2', [line([{ atom: '突破放量' }], ['plateau'])]),
      fb('f-pc-3', [line([{ atom: '缩量放量' }], ['x'])], { pattern: 'q' }),        // 只在 q 用到
      fb('f-pc-4', [line([{ atom: '放量突破' }], ['plateau'])]),
      fb('f-pc-5', [line(['放量之后回落'], ['step'])]),
      fb('f-pc-6', [line(['这里放量太晚'], ['step'])]),
      fb('f-pc-7', [line(['ABC Volume'])]),
      fb('f-pc-8', [line(['放量了又回落'], ['step'])], { pattern: 'q' }),           // 别的 pattern 的整行:只复制
    ]),
  ], [{ id: 'w-pc-1', name: '放量阳线' }, { id: 'w-pc-2', name: '缩量' }])
  const pool = pool0(st)

  it('整行拿整行的字筛(按档、处数、最近),特征拿正在打的那一段筛;特征先按这个 pattern 用到没有,同档按处数、最近', () => {
    const got = typedHints(pool, ctx(['step']), '放量', '放量')
    expect(pick(got)).toEqual([
      ['line', '这里放量太晚', 1], ['line', '放量之后回落', 1], ['line', '放量了又回落', 1],   // 整行:档 0 两条最近的在前,别的 pattern 的档 2
      ['feature', '放量突破', 2], ['feature', '突破放量', 1],         // 用到
      ['feature', '缩量放量', 1], ['feature', '放量阳线', 0]])        // 没用到:处数多的在前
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

  it('看得见已有的:名字就是正在打的那一段(same_name)、名字被它包含(contained)的特征列在最前,带框里、原话里的处数;不再在下面重复列', () => {
    const p = pool0(state([chart('AAA', [fb('f-pc-1', [line([{ atom: '缩量' }, '后'])])], [], [bx('b-pc-1', 'w-pc-1')])],
                          [{ id: 'w-pc-1', name: '缩量' }, { id: 'w-pc-2', name: '缩量横盘' }, { id: 'w-pc-3', name: '稳定' }]))
    expect(pick(typedHints(p, ctx(), null, '缩量'))).toEqual([['same_name', '缩量', 1], ['feature', '缩量横盘', 0]])
    const seen = typedHints(p, ctx(), null, '不稳定')
    expect(pick(seen)).toEqual([['contained', '稳定', 0]])
    expect(typedHints(p, ctx(), null, '缩量')[0]).toMatchObject({ box: 1, attr: 0, places: 1, match: null })
  })

  it('英文不分大小写', () => {
    expect(pick(typedHints(pool, ctx(), 'volume', 'volume'))).toEqual([['line', 'ABC Volume', 1]])
  })

  it('整行最多 LINE_MAX 条,整行与特征一共最多 HINT_MAX 条;看得见已有的另算,最多 SEEN_MAX 条', () => {
    const many = pool0(state([chart('AAA', [
      ...Array.from({ length: 6 }, (_, k) => fb(`f-pc-${k + 1}`, [line([`放行${k}`])])),
      ...Array.from({ length: 9 }, (_, k) => fb(`f-pc-${k + 11}`, [line([{ atom: `放子${k}` }])])),
    ])]))
    const got = typedHints(many, ctx(), '放', '放')
    expect(got.filter(i => i.kind === 'line')).toHaveLength(LINE_MAX)
    expect(got).toHaveLength(HINT_MAX)
    const names = ['甲', '乙', '丙', '丁', '戊', '己', '庚']
    const seen = pool0(state([chart('AAA')], names.map((n, k) => ({ id: `w-${k}`, name: n }))))
    expect(typedHints(seen, ctx(), null, names.join(''))).toHaveLength(SEEN_MAX)
  })

  it('处数一样、档一样时最近用过的在前(D1)', () => {
    const tie = pool0(state([chart('AAA', [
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

describe('看得见已有的(D6)', () => {
  const p = pool0(state([chart('AAA', [fb('f-pc-1', [line(['不稳定,持续阴跌'])])], [], [bx('b-pc-1', 'w-1'), bx('b-pc-2', 'w-3', { 'w-1': true })])],
                        [{ id: 'w-1', name: '稳定' }, { id: 'w-2', name: '持续阴跌' }, { id: 'w-3', name: '平台' }, { id: 'w-4', name: 'Vol' }]))

  it('同名的在前,其余按档、处数排;各带框数、属性数、原话里的处数', () => {
    expect(seenOf(p, ctx(), '稳定').map(i => [i.seen, i.text, i.box, i.attr, i.places])).toEqual([['same_name', '稳定', 1, 1, 1]])
    expect(seenOf(p, ctx(), '不稳定的平台').map(i => [i.seen, i.text])).toEqual([['contained', '稳定'], ['contained', '平台']])
    expect(seenOf(p, ctx(), 'xVolx').map(i => i.text)).toEqual(['Vol'])
  })

  it('名字一字不差才算(同认引用、起名:英文分大小写)', () => {
    expect(seenOf(p, ctx(), 'vol')).toEqual([])
    expect(seenOf(p, ctx(), 'xvolx')).toEqual([])
  })

  it('只有空白、和谁都不沾时为空;触发字后面接着打的字同名时不另列(那一条就是要挑的)', () => {
    expect(seenOf(p, ctx(), '  ')).toEqual([])
    expect(seenOf(p, ctx(), '横盘')).toEqual([])
    expect(seenOf(p, ctx(), '稳定', false)).toEqual([])
  })

  it('首尾空白不算', () => {
    expect(pick(seenOf(p, ctx(), ' 不稳定 '))).toEqual([['contained', '稳定', 1]])
    expect(pick(seenOf(p, ctx(), ' 持续阴跌 '))).toEqual([['same_name', '持续阴跌', 1]])
  })

  it('起名时:看得见已有的另给;列表是全部特征,和敲的字有共同字(名字或定义里)的排最前、标 near', () => {
    const got = namingHints(p, ctx([], { naming: true }), '不稳定')
    expect(got.seen.map(i => [i.seen, i.text])).toEqual([['contained', '稳定']])
    expect(got.list.map(i => [i.text, i.near])).toEqual([['稳定', true], ['持续阴跌', false], ['平台', false], ['Vol', false]])
  })
})

describe('旧名与名字被再用(规格第 6 节)', () => {
  // 「企稳」以前叫「稳定」;已删的「连续阴线」被并掉,盲看标记里还写着{连续阴线};「平台」以前叫「横盘」,「横盘」没人写
  const st = state([chart('AAA', [
    fb('f-pc-1', [line([{ atom: '稳定' }, '了'])]),
    fb('f-pc-2', [line([{ atom: '连续阴线' }])], { source: 'random', answer: 'neg' }),
    fb('f-pc-3', [line(['又', { atom: '稳定' }])], { source: 'random', answer: 'neg' }),
  ])], [{ id: 'w-1', name: '企稳' }, { id: 'w-2', name: '平台' }])
  const hist = { name_history: { features: [
    { id: 'w-1', former_names: ['稳定'] }, { id: 'w-2', former_names: ['横盘'] },
    { id: 'w-9', former_names: ['连续阴线'], deleted: true as const, survivor: 'w-2' }],
    by_name: { 稳定: ['w-1'], 横盘: ['w-2'] } } }
  const p = pool0(st, hist)

  it('旧名恰好指向一个还在的特征:former_name 列出它(看得见已有的,带它的处数);现在的名字、说不准的不算', () => {
    expect(formerFeature(p, ' 稳定 ')?.text).toBe('企稳')
    expect(seenOf(p, ctx(), '稳定').map(i => [i.seen, i.text, i.places])).toEqual([['former_name', '企稳', 2]])
    expect(formerFeature(p, '企稳')).toBeNull()
    expect(formerFeature(p, '连续阴线')).toBeNull()
    expect(formerFeature(pool0(st), '稳定')).toBeNull()                      // 没有名字历史
  })

  it('名字被再用:别的特征以前叫过、眼下没人叫,还有主动引用写着它时给出处数(一处 = 一条记录,盲看标记也算)', () => {
    expect(reuseOf(p, '稳定')).toEqual({ name: '稳定', places: 2 })
    expect(reuseOf(p, ' 连续阴线 ')).toEqual({ name: '连续阴线', places: 1 })
    expect(reuseOf(p, '横盘')).toBeNull()                                    // 没人写着它
    expect(reuseOf(p, '企稳')).toBeNull()                                    // 现在有特征叫它
    expect([...p.reuse!.keys()].sort()).toEqual(['横盘', '稳定', '连续阴线'].sort())
  })
})

describe('正在打的那一段', () => {
  it('从光标往回到最近的标点、空白、主动引用末尾或行首', () => {
    expect(hintQuery('放量', [], 2)).toEqual({ start: 0, q: '放量' })
    expect(hintQuery('这里买早了,放量', [], 8)).toEqual({ start: 6, q: '放量' })
    expect(hintQuery('这里买早了，放量', [], 8)).toEqual({ start: 6, q: '放量' })
    expect(hintQuery('甲乙放量', [{ s: 0, e: 2 }], 4)).toEqual({ start: 2, q: '放量' })
    expect(hintQuery('放量 ', [], 3)).toEqual({ start: 3, q: '' })
    expect(hintQuery('放量突破', [], 2)).toEqual({ start: 0, q: '放量' })      // 光标在中间:只取光标前
  })
})

describe('触发字 [ / 【:一列全部特征', () => {
  const st = state([
    chart('AAA', [
      fb('f-pc-1', [line([{ atom: '放量突破' }], ['step'])]),
      fb('f-pc-2', [line([{ atom: '持续阴跌' }], ['plateau'])]),
      fb('f-pc-3', [line([{ atom: '缩量' }], ['x'])], { pattern: 'q' }),            // 只在 q 用到
      fb('f-pc-4', [line([{ atom: '持续阴跌' }], ['plateau'])]),
      fb('f-pc-5', [line(['放量之后回落'], ['step'])]),
    ]),
  ], [{ id: 'w-pc-1', name: '放量阳线' }])
  const pool = pool0(st)

  it('光标前是触发字加接着打的字才算;隔着标点、空白、主动引用,或触发字在主动引用里的不算', () => {
    expect(triggerQuery('出现在[', [], 4)).toEqual({ start: 3, q: '' })
    expect(triggerQuery('出现在【', [], 4)).toEqual({ start: 3, q: '' })
    expect(triggerQuery('[', [], 1)).toEqual({ start: 0, q: '' })
    expect(triggerQuery('出现在[放量', [], 6)).toEqual({ start: 3, q: '放量' })
    expect(triggerQuery('出现在[放量 突破', [], 9)).toBeNull()                  // 触发字后打了空白
    expect(triggerQuery('出现在放量', [], 5)).toBeNull()                        // 没有触发字
    expect(triggerQuery('出现在[放量', [], 3)).toBeNull()                       // 光标在触发字前
    expect(triggerQuery('甲[乙放量', [{ s: 0, e: 3 }], 5)).toBeNull()           // 触发字在主动引用里
    expect(triggerQuery('[甲乙放量', [{ s: 1, e: 3 }], 5)).toBeNull()           // 隔着主动引用
  })
  it('刚打完触发字:全部特征一列(不含整行),先按这个 pattern 用到没有、再按处数排;不挂 node 也列', () => {
    expect(pick(triggerHints(pool, ctx(['step']), ''))).toEqual([['feature', '持续阴跌', 2], ['feature', '放量突破', 1],
                                                                 ['feature', '缩量', 1], ['feature', '放量阳线', 0]])
  })
  it('接着打的字拿来筛(含着就算),筛中的那一段记下;名字被它包含的另列在前头;都没有为空', () => {
    const got = triggerHints(pool, ctx(['step']), '量')
    expect(pick(got)).toEqual([['feature', '放量突破', 1], ['feature', '缩量', 1], ['feature', '放量阳线', 0]])
    expect(got.map(i => i.match)).toEqual([[1, 2], [1, 2], [1, 2]])
    expect(pick(triggerHints(pool, ctx(['step']), '阳线'))).toEqual([['feature', '放量阳线', 0]])
    // 名字就是打的这几个字的特征照常列(挑了把触发字换掉),不另列成看得见已有的
    expect(pick(triggerHints(pool, ctx(['step']), '放量阳线'))).toEqual([['feature', '放量阳线', 0]])
    expect(pick(triggerHints(pool, ctx(['step']), '不缩量'))).toEqual([['contained', '缩量', 1]])
    expect(triggerHints(pool, ctx(['step']), '派发')).toEqual([])
  })
  it('不限条数', () => {
    const many = state([chart('AAA', Array.from({ length: HINT_MAX + 5 }, (_, k) =>
      fb(`f-pc-${k + 1}`, [line([{ atom: `说法${k}` }], ['step'])])))])
    expect(triggerHints(pool0(many), ctx(['step']), '')).toHaveLength(HINT_MAX + 5)
  })
})

describe('原话里的特征名', () => {
  const feats = [{ id: 'w-1', name: '放量' }, { id: 'w-2', name: '平台交界放量', definition: '交界那几根放量' },
                 { id: 'w-3', name: '派发', definition: '机构出货\n都要有：……' }, { id: 'w-4', name: '空定义', definition: '  ' }]
  it('字和名字一字不差的各处都认,带上那个特征的定义(没写、只有空白为 null)', () => {
    expect(featureMarks(['疑似派发，之后放量'], feats)).toEqual([
      { s: 2, e: 4, name: '派发', definition: '机构出货\n都要有：……', state: 'auto_matched', former: false, text: '派发' },
      { s: 7, e: 9, name: '放量', definition: null, state: 'auto_matched', former: false, text: '放量' },
    ])
    expect(featureMarks(['空定义'], feats)).toEqual([{ s: 0, e: 3, name: '空定义', definition: null, state: 'auto_matched',
                                                       former: false, text: '空定义' }])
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
      .toEqual([{ s: 0, e: 2, name: '放量', definition: '量比放大', state: 'auto_matched', former: false, text: '放量' }])
  })
  it('给了名字历史:写着旧名的主动引用认到现在那个特征、标出 former 与写下的字;不给时认不出、不画线', () => {
    const fs = [{ id: 'w-5', name: '企稳' }]
    expect(featureMarks([{ atom: '稳定' }, '了'], fs, 'feedback', { 稳定: ['w-5'] }))
      .toEqual([{ s: 0, e: 2, name: '企稳', definition: null, state: 'marked', former: true, text: '稳定' }])
    expect(featureMarks([{ atom: '稳定' }, '了'], fs)).toEqual([])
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

describe('反馈的来源三分(同后端 feature_checks.feedback_source)', () => {
  // 他自己挑的 picked、题带出的作答 asked(答「是」「不是」都算)、盲看标记 blind:来源各记各的,都算反馈一边;
  // 答「不是」的作答是他的反馈,整行能共享,答「是」的只能复制
  const st = state([chart('AAA', [
    fb('f-pc-1', [line([{ atom: '放量' }, '不够'])]),
    fb('f-pc-2', [line([{ atom: '放量' }, '还是不够'])], { source: 'asked', answer: 'neg', question: 'q-pc-1' }),
    fb('f-pc-3', [line([{ atom: '放量' }, '够了'])], { source: 'asked', answer: 'pos', question: 'q-pc-2' }),
    fb('f-pc-4', [line([{ atom: '放量' }, '盲看'])], { source: 'random', answer: 'neg' }),
  ])])
  it('各处的来源与能不能共享', () => {
    const pool = pool0(st)
    expect(pool.features.find(e => e.text === '放量')!.places.map(p => [p.id, p.source])).toEqual([
      ['f-pc-1', 'picked'], ['f-pc-2', 'asked'], ['f-pc-3', 'asked'], ['f-pc-4', 'blind']])
    expect(pool.lines.find(e => e.text === '放量还是不够')!.line).toMatchObject({ share: true, from: 'f-pc-2' })
    expect(pool.lines.find(e => e.text === '放量够了')!.line).toMatchObject({ share: false, from: 'f-pc-3' })
  })
})
