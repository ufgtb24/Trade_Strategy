// 侧栏 feedback 页按原子分组(annotate/feedback.ts 的 groupsOf、feedbackGroups、sortFeedbackGroups、groupCount;
// 原子反馈 spec 第 4 节「分组键只用原子」、第 7 节)与图上记号悬停的共享处数(sharedPlaces):
// - 一处的原话里有两个原子 → 同时在两组;同一个原子在一条里用了两次只算一处;
// - 没有原子的一行:共享的按共享标识成组(几处一组),不共享的按「反馈编号/第几行」自成一组;只有行首、没写字的一行也算;
// - 旧反馈一个旧 issue 一组(组名是 issue 值,不带的是反馈编号),组上带 note 与点出的 node;
// - 一处还红着(状态 matched),它所在的每一组都把它算进 matched;
// - 组名与分法同会话侧 path2_web/annotation/heads.py 的 group_places(同一个例子见
//   tests/path2_web/test_annotation_heads.py 的 test_group_places_by_atom_shared_line_and_old_issue);
// - 组的次序照现行规则(有朱红的组在前……),一处在几组里,几组都按它排。
import { describe, it, expect } from 'vitest'
import {
  feedbackGroups, groupCount, groupsOf, sharedPlaces, sortFeedbackGroups, type FeedbackRow, type FeedbackStatusOf,
} from '../src/annotate/feedback'
import type { AnnFeedback, AnnLine } from '../src/annotate/model'

const fb = (id: string, extra: Partial<AnnFeedback> = {}): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
  source: 'picked', note: 'x', ...extra })
const withLines = (id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback =>
  fb(id, { lines, note: lines.map(l => l.body.map(e => (typeof e === 'string' ? e : e.atom)).join('')).join('\n'), ...extra })
const row = (symbol: string, f: AnnFeedback): FeedbackRow => ({ symbol, feedback: f })
const st = (status: 'matched' | 'unjudged' | 'unmatched', red = status === 'matched'): FeedbackStatusOf =>
  ({ status, tag: null, red, reason: null })
/** 组 → [组名, 种类, 各处编号] */
const shape = (gs: ReturnType<typeof feedbackGroups>) => gs.map(g => [g.key, g.kind, g.rows.map(r => r.feedback.id)])

describe('一条反馈落进哪几组(groupsOf)', () => {
  it('一处两个原子:两组,按原话里出现的先后;组上只有原子的字,不带 node(行首各处各管各的)', () => {
    const f = withLines('f-pc-1', [
      { body: [{ atom: '持续放量' }, '之后', { atom: '回吐过半' }], nodes: [{ node: 'step', seen: [], ver: 'v1' }] }])
    expect(groupsOf(f)).toEqual([
      { kind: 'atom', key: 'atom:持续放量', text: '持续放量', nodes: [] },
      { kind: 'atom', key: 'atom:回吐过半', text: '回吐过半', nodes: [] }])
  })

  it('同一个原子在一条里用了两次(同一行或两行):只进一次;有原子的行不再按行成组', () => {
    const f = withLines('f-pc-2', [
      { body: [{ atom: '持续放量' }, '，又', { atom: '持续放量' }] },
      { body: ['另一行，', { atom: '持续放量' }], issue: 'i-pc-7' }])
    expect(groupsOf(f).map(g => g.key)).toEqual(['atom:持续放量'])
  })

  it('没有原子的一行:共享的按共享标识,不共享的按「编号/第几行」(从 1 起);只有行首没写字的也算一行', () => {
    const f = withLines('f-pc-3', [
      { body: ['阶跃太短'], issue: 'i-pc-9' },
      { body: [], nodes: [{ node: 'plateau', seen: [], ver: 'v1' }] },
      { body: ['平台太宽'] }])
    expect(groupsOf(f)).toEqual([
      { kind: 'line', key: 'i-pc-9', text: '阶跃太短', nodes: [] },
      { kind: 'line', key: 'f-pc-3/2', text: '', nodes: [] },
      { kind: 'line', key: 'f-pc-3/3', text: '平台太宽', nodes: [] }])
  })

  it('旧反馈:一个旧 issue 一组(组名 issue 值,不带的是编号),带 note 与点出的 node', () => {
    expect(groupsOf(fb('f-pc-4', { note: '追高', nodes: ['step'], issue: 'i-pc-1' })))
      .toEqual([{ kind: 'issue', key: 'i-pc-1', text: '追高', nodes: ['step'] }])
    expect(groupsOf(fb('f-pc-5', { note: '太晚' }))).toEqual([{ kind: 'issue', key: 'f-pc-5', text: '太晚', nodes: [] }])
    expect(groupsOf(fb('f-pc-6', { note: '空行', lines: [] })).map(g => g.key)).toEqual(['f-pc-6'])   // lines 为空按旧形状
  })
})

describe('按原子分组(feedbackGroups)', () => {
  it('和会话侧同一个例子分出同样的组(heads.group_places)', () => {
    const rows = [
      row('AAA', withLines('f-pc-1', [
        { body: [{ atom: '持续阴跌' }, '、', { atom: '回吐比例过大' }, '，坐实派发'] },
        { body: ['没有原子'], issue: 'i-pc-9' }, { body: ['也没有，不共享'] }])),
      row('AAA', withLines('f-pc-2', [{ body: ['没有原子'], issue: 'i-pc-9' }, { body: [{ atom: '持续阴跌' }] }])),
      row('BBB', fb('f-pc-3', { note: '旧的', issue: 'i-pc-1' })),
      row('BBB', fb('f-pc-4', { note: '旧的', issue: 'i-pc-1' })),
      row('CCC', fb('f-pc-5', { note: '旧的，一处' })),
    ]
    expect(shape(feedbackGroups(rows))).toEqual([
      ['atom:持续阴跌', 'atom', ['f-pc-1', 'f-pc-2']],
      ['atom:回吐比例过大', 'atom', ['f-pc-1']],
      ['i-pc-9', 'line', ['f-pc-1', 'f-pc-2']],
      ['f-pc-1/3', 'line', ['f-pc-1']],
      ['i-pc-1', 'issue', ['f-pc-3', 'f-pc-4']],
      ['f-pc-5', 'issue', ['f-pc-5']]])
  })

  it('同一原子挂在不同 node、不同日期范围上仍是一组(不因多挂少挂 node 分成两组);字不同的原子分两组(不合并)', () => {
    const rows = [
      row('AAA', withLines('f-pc-1', [{ body: [{ atom: '持续放量' }], nodes: [{ node: 'step', seen: [], ver: 'v1' }] }])),
      row('BBB', withLines('f-pc-2', [{ body: [{ atom: '持续放量' }], nodes: [{ node: 'plateau', seen: [], ver: 'v1' },
                                                                         { node: 'step', seen: [], ver: 'v1' }],
                                        stretch: { start: '2025-01-02', end: '2025-01-03' } }])),
      row('CCC', withLines('f-pc-3', [{ body: ['今天', { atom: '持续放量' }] }])),
      row('CCC', withLines('f-pc-4', [{ body: [{ atom: '一直放量' }] }])),
    ]
    expect(shape(feedbackGroups(rows))).toEqual([
      ['atom:持续放量', 'atom', ['f-pc-1', 'f-pc-2', 'f-pc-3']],
      ['atom:一直放量', 'atom', ['f-pc-4']]])
  })
})

describe('组头的计数与组的次序', () => {
  // f-pc-1 两个原子、还红着;f-pc-2 只有第一个原子、改好了;f-pc-3 第二个原子、还没评;f-pc-4 不共享的一行、改好了
  const rows = [
    row('AAA', withLines('f-pc-4', [{ body: ['阶跃太短'] }])),
    row('BBB', withLines('f-pc-1', [{ body: [{ atom: '持续放量' }] }, { body: ['又', { atom: '回吐过半' }] }])),
    row('CCC', withLines('f-pc-2', [{ body: [{ atom: '持续放量' }] }])),
    row('DDD', withLines('f-pc-3', [{ body: [{ atom: '回吐过半' }] }])),
  ]
  const status = { 'f-pc-1': st('matched'), 'f-pc-2': st('unmatched'), 'f-pc-3': st('unjudged'), 'f-pc-4': st('unmatched') }

  it('一处还红着,它所在的每一组都算它「还在买」;还没评的分开数', () => {
    const gs = feedbackGroups(rows)
    const by = (k: string) => gs.find(g => g.key === k)!
    expect([by('atom:持续放量'), by('atom:回吐过半'), by('f-pc-4/1')].map(g =>
      [g.rows.length, groupCount(g, 'matched', status), groupCount(g, 'unjudged', status)]))
      .toEqual([[2, 1, 0], [2, 1, 1], [1, 0, 0]])
    expect(groupCount(by('atom:持续放量'), 'matched', {})).toBe(0)   // 状态还没取到:不算
  })

  it('次序:有朱红的组在前(一处在两组里,两组都靠它排前),其次有 unjudged 的,其余在后;组内朱红那处排第一;不改入参', () => {
    const before = rows.map(r => r.feedback.id)
    const gs = sortFeedbackGroups(rows, status)
    expect(shape(gs)).toEqual([
      ['atom:持续放量', 'atom', ['f-pc-1', 'f-pc-2']],
      ['atom:回吐过半', 'atom', ['f-pc-1', 'f-pc-3']],
      ['f-pc-4/1', 'line', ['f-pc-4']]])
    expect(rows.map(r => r.feedback.id)).toEqual(before)
    // 没有状态时按股票、日期、编号:AAA 的 f-pc-4 那一行在前
    expect(sortFeedbackGroups(rows, {}).map(g => g.key)).toEqual(['f-pc-4/1', 'atom:持续放量', 'atom:回吐过半'])
  })
})

describe('和几处共享(sharedPlaces,图上记号悬停的 shared: n places)', () => {
  it('旧形状数它的 issue;一行一行写的数它共享得最多的那一行;原子相同不算共享;不共享为 1', () => {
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
