// 侧栏 feedback 页按特征分组(annotate/feedback.ts 的 groupsOf、feedbackGroups、sortFeedbackGroups、groupCount、
// wordGroupKey;`.scratch/feature-unification/spec.md` 第 8 节)与图上记号悬停的共享处数(sharedPlaces):
// - 一处的原话里引用了两个特征 → 同时在两组;同一个特征在一条里引用了两次只算一处;主动引用和自动匹配都算,
//   只靠自动匹配引用它的那几处记在 autoOnly 里;退出的不算;
// - 只有自动匹配、没有主动引用的特征也成组;自动匹配关着就没有;
// - 写着旧名的主动引用照名字历史认到现在的特征,进它的组;同名的两条特征是一组;字面不同的特征仍分两组;
// - 还没接上特征的主动引用按它的字成组(和补建之后那个特征的组同名);
// - 没有引用的一行:共享的按共享标识成组(几处一组),不共享的按「反馈编号/第几行」自成一组;只有行首、没写字的一行、
//   只有退出的一行也算;
// - 旧反馈一个旧 issue 一组(组名是 issue 值,不带的是反馈编号),组上带 note 与点出的 node;note 里写到特征名也照旧;
// - 一处还红着(状态 matched),它所在的每一组都把它算进 matched;
// - 组的次序照现行规则(有朱红的组在前……),一处在几组里,几组都按它排。
import { describe, it, expect } from 'vitest'
import {
  feedbackGroups, groupCount, groupsOf, sharedPlaces, sortFeedbackGroups, wordGroupKey, type FeedbackRow, type FeedbackStatusOf,
  type GroupRefs,
} from '../src/annotate/feedback'
import { exitPart, lineText, type AnnFeedback, type AnnLine } from '../src/annotate/model'

const fb = (id: string, extra: Partial<AnnFeedback> = {}): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
  source: 'picked', note: 'x', ...extra })
const withLines = (id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback =>
  fb(id, { lines, note: lines.map(l => lineText(l)).join('\n'), ...extra })
const row = (symbol: string, f: AnnFeedback): FeedbackRow => ({ symbol, feedback: f })
const st = (status: 'matched' | 'unjudged' | 'unmatched', red = status === 'matched'): FeedbackStatusOf =>
  ({ status, tag: null, red, reason: null })
/** 组 → [组名, 种类, 各处编号] */
const shape = (gs: ReturnType<typeof feedbackGroups>) => gs.map(g => [g.key, g.kind, g.rows.map(r => r.feedback.id)])

/** 特征:持续放量 w-1、回吐过半 w-2、派发 w-3;w-4「企稳」以前叫「稳定」 */
const REFS: GroupRefs = {
  features: [{ id: 'w-1', name: '持续放量' }, { id: 'w-2', name: '回吐过半' }, { id: 'w-3', name: '派发' },
             { id: 'w-4', name: '企稳' }],
  history: { 稳定: ['w-4'] },
}
const NONE: GroupRefs = { features: [] }

describe('一条反馈落进哪几组(groupsOf)', () => {
  it('一处引用两个特征:两组,按原话里出现的先后;组上是特征名与特征编号,不带 node(行首各处各管各的)', () => {
    const f = withLines('f-pc-1', [
      { body: [{ atom: '持续放量' }, '之后回吐过半'], nodes: [{ node: 'step', seen: [], ver: 'v1' }] }])
    expect(groupsOf(f, REFS)).toEqual([
      { kind: 'feature', key: 'feature:持续放量', text: '持续放量', fids: ['w-1'], nodes: [], marked: true, former: false },
      { kind: 'feature', key: 'feature:回吐过半', text: '回吐过半', fids: ['w-2'], nodes: [], marked: false, former: false }])
  })

  it('同一个特征在一条里引用了两次(同一行或两行,一处标了一处没标):只进一次,算主动引用;有引用的行不再按行成组', () => {
    const f = withLines('f-pc-2', [
      { body: ['持续放量，又', { atom: '持续放量' }] },
      { body: ['另一行，持续放量'], issue: 'i-pc-7' }])
    expect(groupsOf(f, REFS).map(g => [g.key, g.marked])).toEqual([['feature:持续放量', true]])
  })

  it('退出的不算:只有退出的一行按行成组;同一行别处没退的照算', () => {
    const f = withLines('f-pc-3', [
      { body: [exitPart('派发')] },
      { body: [exitPart('派发'), '后又派发'] },
      { body: [exitPart('持续放量', 'atom')] }])
    expect(groupsOf(f, REFS).map(g => [g.key, g.kind])).toEqual([
      ['f-pc-3/1', 'line'], ['feature:派发', 'feature'], ['f-pc-3/3', 'line']])
  })

  it('写着旧名的主动引用进现在那个特征的组、标出 former;没接上特征的主动引用按它的字成组(fids 为空);只是普通字的旧名不算', () => {
    const f = withLines('f-pc-4', [{ body: [{ atom: '稳定' }, '，', { atom: '大阴线' }, '，稳定'] }])
    expect(groupsOf(f, REFS)).toEqual([
      { kind: 'feature', key: 'feature:企稳', text: '企稳', fids: ['w-4'], nodes: [], marked: true, former: true },
      { kind: 'feature', key: 'feature:大阴线', text: '大阴线', fids: [], nodes: [], marked: true, former: false }])
  })

  it('同名的两条特征(两台机器各建了一条)是一组,两个编号都在;自动匹配关着的不算', () => {
    const refs: GroupRefs = { features: [{ id: 'w-1', name: '放量' }, { id: 'w-9', name: ' 放量' },
                                         { id: 'w-3', name: '派发', auto_match: false }] }
    const f = withLines('f-pc-5', [{ body: ['放量', { atom: '放量' }, '后派发'] }])
    expect(groupsOf(f, refs)).toEqual([
      { kind: 'feature', key: 'feature:放量', text: '放量', fids: ['w-1', 'w-9'], nodes: [], marked: true, former: false }])
  })

  it('没有引用的一行:共享的按共享标识,不共享的按「编号/第几行」(从 1 起);只有行首没写字的也算一行', () => {
    const f = withLines('f-pc-6', [
      { body: ['阶跃太短'], issue: 'i-pc-9' },
      { body: [], nodes: [{ node: 'plateau', seen: [], ver: 'v1' }] },
      { body: ['平台太宽'] }])
    expect(groupsOf(f, REFS)).toEqual([
      { kind: 'line', key: 'i-pc-9', text: '阶跃太短', fids: [], nodes: [], marked: false, former: false },
      { kind: 'line', key: 'f-pc-6/2', text: '', fids: [], nodes: [], marked: false, former: false },
      { kind: 'line', key: 'f-pc-6/3', text: '平台太宽', fids: [], nodes: [], marked: false, former: false }])
  })

  it('旧反馈:一个旧 issue 一组(组名 issue 值,不带的是编号),带 note 与点出的 node;note 里写到特征名也照旧', () => {
    expect(groupsOf(fb('f-pc-7', { note: '派发后追高', nodes: ['step'], issue: 'i-pc-1' }), REFS))
      .toEqual([{ kind: 'issue', key: 'i-pc-1', text: '派发后追高', fids: [], nodes: ['step'], marked: false, former: false }])
    expect(groupsOf(fb('f-pc-8', { note: '太晚' }), REFS))
      .toEqual([{ kind: 'issue', key: 'f-pc-8', text: '太晚', fids: [], nodes: [], marked: false, former: false }])
    expect(groupsOf(fb('f-pc-9', { note: '空行', lines: [] }), REFS).map(g => g.key)).toEqual(['f-pc-9'])   // lines 为空按旧形状
  })
})

describe('按特征分组(feedbackGroups)', () => {
  it('一处引用两个特征同时在两组、自动匹配的处记在 autoOnly、没有引用的行按行成组、旧 issue 一组', () => {
    const rows = [
      row('AAA', withLines('f-pc-1', [
        { body: [{ atom: '持续放量' }, '、回吐过半，坐实派发'] },
        { body: ['没有引用'], issue: 'i-pc-9' }, { body: ['也没有，不共享'] }])),
      row('AAA', withLines('f-pc-2', [{ body: ['没有引用'], issue: 'i-pc-9' }, { body: [{ atom: '回吐过半' }] }])),
      row('BBB', fb('f-pc-3', { note: '旧的', issue: 'i-pc-1' })),
      row('BBB', fb('f-pc-4', { note: '旧的', issue: 'i-pc-1' })),
      row('CCC', fb('f-pc-5', { note: '旧的，一处' })),
    ]
    const gs = feedbackGroups(rows, REFS)
    expect(shape(gs)).toEqual([
      ['feature:持续放量', 'feature', ['f-pc-1']],
      ['feature:回吐过半', 'feature', ['f-pc-1', 'f-pc-2']],
      ['feature:派发', 'feature', ['f-pc-1']],
      ['i-pc-9', 'line', ['f-pc-1', 'f-pc-2']],
      ['f-pc-1/3', 'line', ['f-pc-1']],
      ['i-pc-1', 'issue', ['f-pc-3', 'f-pc-4']],
      ['f-pc-5', 'issue', ['f-pc-5']]])
    expect(gs.map(g => g.autoOnly)).toEqual([[], ['f-pc-1'], ['f-pc-1'], [], [], [], []])
    expect(gs.map(g => g.former)).toEqual([[], [], [], [], [], [], []])
  })

  it('写着旧名的主动引用:那几处记在 former 里(和写着现名的同一组)', () => {
    const rows = [row('AAA', withLines('f-pc-1', [{ body: [{ atom: '稳定' }] }])),
                  row('BBB', withLines('f-pc-2', [{ body: [{ atom: '企稳' }] }]))]
    const [g] = feedbackGroups(rows, REFS)
    expect([g.key, g.rows.map(r => r.feedback.id), g.former]).toEqual(['feature:企稳', ['f-pc-1', 'f-pc-2'], ['f-pc-1']])
  })

  it('只有自动匹配、没有主动引用的特征也成组;自动匹配关着就没有这一组;退出的那处不进组', () => {
    const rows = [
      row('AAA', withLines('f-pc-1', [{ body: ['放量后派发'] }])),
      row('BBB', withLines('f-pc-2', [{ body: ['又是派发'] }])),
      row('CCC', withLines('f-pc-3', [{ body: [exitPart('派发'), '不算'] }])),
    ]
    expect(shape(feedbackGroups(rows, REFS))).toEqual([
      ['feature:派发', 'feature', ['f-pc-1', 'f-pc-2']], ['f-pc-3/1', 'line', ['f-pc-3']]])
    expect(feedbackGroups(rows, REFS)[0].autoOnly).toEqual(['f-pc-1', 'f-pc-2'])
    const off: GroupRefs = { features: REFS.features.map(f => (f.id === 'w-3' ? { ...f, auto_match: false } : f)) }
    expect(shape(feedbackGroups(rows, off))).toEqual([
      ['f-pc-1/1', 'line', ['f-pc-1']], ['f-pc-2/1', 'line', ['f-pc-2']], ['f-pc-3/1', 'line', ['f-pc-3']]])
  })

  it('同一特征挂在不同 node、不同日期范围上仍是一组;字面不同的特征分两组(不合并);没接上的字按字成组', () => {
    const rows = [
      row('AAA', withLines('f-pc-1', [{ body: [{ atom: '持续放量' }], nodes: [{ node: 'step', seen: [], ver: 'v1' }] }])),
      row('BBB', withLines('f-pc-2', [{ body: [{ atom: '持续放量' }], nodes: [{ node: 'plateau', seen: [], ver: 'v1' },
                                                                         { node: 'step', seen: [], ver: 'v1' }],
                                        stretch: { start: '2025-01-02', end: '2025-01-03' } }])),
      row('CCC', withLines('f-pc-3', [{ body: ['今天持续放量'] }])),
      row('CCC', withLines('f-pc-4', [{ body: [{ atom: '一直放量' }] }])),
    ]
    expect(shape(feedbackGroups(rows, REFS))).toEqual([
      ['feature:持续放量', 'feature', ['f-pc-1', 'f-pc-2', 'f-pc-3']],
      ['feature:一直放量', 'feature', ['f-pc-4']]])
  })

  it('补建之前(没有特征)主动引用按字成组,补建之后组名不变', () => {
    const rows = [row('AAA', withLines('f-pc-1', [{ body: [{ atom: '持续阴跌' }] }]))]
    const before = feedbackGroups(rows, NONE)
    const after = feedbackGroups(rows, { features: [{ id: 'w-7', name: '持续阴跌' }] })
    expect([before[0].key, before[0].fids, after[0].key, after[0].fids])
      .toEqual(['feature:持续阴跌', [], 'feature:持续阴跌', ['w-7']])
  })
})

describe('原话里的一个主动引用落进哪一组(wordGroupKey,locate 用)', () => {
  it('现在的名字、旧名都到现在那个特征的组;没接上的按字', () => {
    expect(wordGroupKey(REFS, '持续放量')).toBe('feature:持续放量')
    expect(wordGroupKey(REFS, '稳定')).toBe('feature:企稳')
    expect(wordGroupKey(REFS, '大阴线')).toBe('feature:大阴线')
  })
})

describe('组头的计数与组的次序', () => {
  // f-pc-1 两个特征、还红着;f-pc-2 只有第一个、改好了;f-pc-3 第二个(自动匹配)、还没评;f-pc-4 没有引用的一行、改好了
  const rows = [
    row('AAA', withLines('f-pc-4', [{ body: ['阶跃太短'] }])),
    row('BBB', withLines('f-pc-1', [{ body: [{ atom: '持续放量' }] }, { body: ['又', { atom: '回吐过半' }] }])),
    row('CCC', withLines('f-pc-2', [{ body: [{ atom: '持续放量' }] }])),
    row('DDD', withLines('f-pc-3', [{ body: ['回吐过半'] }])),
  ]
  const status = { 'f-pc-1': st('matched'), 'f-pc-2': st('unmatched'), 'f-pc-3': st('unjudged'), 'f-pc-4': st('unmatched') }

  it('一处还红着,它所在的每一组都算它「还在买」;还没评的分开数;自动匹配的处一样算', () => {
    const gs = feedbackGroups(rows, REFS)
    const by = (k: string) => gs.find(g => g.key === k)!
    expect([by('feature:持续放量'), by('feature:回吐过半'), by('f-pc-4/1')].map(g =>
      [g.rows.length, groupCount(g, 'matched', status), groupCount(g, 'unjudged', status)]))
      .toEqual([[2, 1, 0], [2, 1, 1], [1, 0, 0]])
    expect(groupCount(by('feature:持续放量'), 'matched', {})).toBe(0)   // 状态还没取到:不算
  })

  it('次序:有朱红的组在前(一处在两组里,两组都靠它排前),其次有 unjudged 的,其余在后;组内朱红那处排第一;不改入参', () => {
    const before = rows.map(r => r.feedback.id)
    const gs = sortFeedbackGroups(rows, status, REFS)
    expect(shape(gs)).toEqual([
      ['feature:持续放量', 'feature', ['f-pc-1', 'f-pc-2']],
      ['feature:回吐过半', 'feature', ['f-pc-1', 'f-pc-3']],
      ['f-pc-4/1', 'line', ['f-pc-4']]])
    expect(rows.map(r => r.feedback.id)).toEqual(before)
    // 没有状态时按股票、日期、编号:AAA 的 f-pc-4 那一行在前
    expect(sortFeedbackGroups(rows, {}, REFS).map(g => g.key)).toEqual(['f-pc-4/1', 'feature:持续放量', 'feature:回吐过半'])
  })
})

describe('和几处共享(sharedPlaces,图上记号悬停的 shared: n places)', () => {
  it('旧形状数它的 issue;一行一行写的数它共享得最多的那一行;引用了同一个特征不算共享;不共享为 1', () => {
    const rows = [
      row('AAA', fb('f-pc-1', { note: '追高', issue: 'i-pc-1' })),
      row('BBB', fb('f-pc-2', { note: '追高', issue: 'i-pc-1' })),
      row('BBB', fb('f-pc-3', { note: '太晚' })),
      row('AAA', withLines('f-pc-4', [{ body: ['阶跃太短'], issue: 'i-pc-9' }, { body: ['别的'], issue: 'i-pc-8' }])),
      row('BBB', withLines('f-pc-5', [{ body: ['阶跃太短'], issue: 'i-pc-9' }])),
      row('CCC', withLines('f-pc-6', [{ body: ['阶跃太短'], issue: 'i-pc-9' }, { body: ['别的'], issue: 'i-pc-8' }])),
      row('CCC', withLines('f-pc-7', [{ body: [{ atom: '持续放量' }] }])),
      row('DDD', withLines('f-pc-8', [{ body: [{ atom: '持续放量' }] }])),
    ]
    expect(sharedPlaces(rows)).toEqual({
      'f-pc-1': 2, 'f-pc-2': 2, 'f-pc-3': 1, 'f-pc-4': 3, 'f-pc-5': 3, 'f-pc-6': 3, 'f-pc-7': 1, 'f-pc-8': 1 })
  })
})
