// 特征记录与主动引用的纯函数(annotate/featureRecords.ts;规格 `.scratch/feature-unification/spec.md` 第 4、5 节):
// - 保存时补建:被主动引用、却没有特征记录的说法各建一条只有名字的;现在叫、还在的特征以前叫过的不建;只被已删的特征
//   叫过的,这次亲手新标的照建、已经存着的不建;退出的、首尾带空白的不建;这一批里改名、删掉的同样算;盲看标记、样本、
//   pattern 定义里带引用的行也算;补建后再算一遍为空;预留的序号不够时多出的留给下一次;
// - 每个特征被主动引用的处数(merge 看它):一处 = 一条记录,盲看标记里的、照名字历史认的旧名也算,退出的不算;
// - 主动引用的字指的特征、能不能新建;定义面板里写定义写到哪(definitionTarget);自动匹配开关的写操作(同名的一起开);
// - 升级时的同名:只算有框、属性或定义的特征;
// - 特征存进操作的值带着开关与定义里的退出(改名、改定义不丢)。
import { describe, it, expect } from 'vitest'
import {
  autoMatchOps, backfillNames, backfillOps, definitionTarget, featuresOfWord, markedPlaces, upgradeSameName, wordIsNew,
} from '../src/annotate/featureRecords'
import { applyOps, featureValue, type AnnFeature, type AnnLine, type AnnOp, type AnnRead, type NameHistory } from '../src/annotate/model'

const noteOf = (lines: AnnLine[]) => lines.map(l => l.body.map(e => (typeof e === 'string' ? e : 'atom' in e ? e.atom : e.exit)).join('')).join('\n')
const fb = (id: string, lines: AnnLine[], extra: Record<string, unknown> = {}) =>
  ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines, ...extra }) as any
const fbOp = (r: AnnRead, id: string, lines: AnnLine[]): AnnOp => {
  const old = r.state.charts.flatMap(c => c.feedback ?? []).find(f => f.id === id)
  return { kind: 'feedback', id, base: old ? 'r0' : null, value: { ...(old ?? fb(id, [])), symbol: 'AAA', lines, note: noteOf(lines) } }
}

function read(feedback: any[], features: AnnFeature[] = [], extra: Partial<AnnRead> = {}, more: Record<string, unknown> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features, patterns: [{ name: 'p' }],
             charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback }], ...more } as any,
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, feedback: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 }, ...extra,
  } as AnnRead
}
/** 一批随便的保存(画一个不带特征的框),不碰任何原话 */
const touch: AnnOp = { kind: 'box', id: 'b-pc-19', base: null,
                              value: { id: 'b-pc-19', symbol: 'AAA', feature: null, start: '2025-01-02', end: '2025-01-03' } }

describe('保存时补建', () => {
  const r0 = () => read([
    fb('f-pc-1', [{ body: ['平台上', { atom: '持续阴跌' }] }, { body: [{ atom: '稳定' }, '了'] }]),
    fb('f-pc-2', [{ body: [{ atom: '持续阴跌' }, { atom: '放量' }] }]),
    fb('f-pc-3', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg' }),     // 盲看标记里的也算
  ], [{ id: 'w-pc-1', name: '放量' }])

  it('每个被主动引用、没有特征叫它的说法各一条,按第一次出现的先后;有特征叫它的不建;ops 为空时不建', () => {
    expect(backfillNames(r0(), [touch])).toEqual(['持续阴跌', '稳定', '连续阴线'])
    expect(backfillNames(r0(), [])).toEqual([])
  })

  it('写操作:用预留的序号建只有名字的特征;预留不够时多出的留给下一次;补建后再算一遍为空', () => {
    const ops = backfillOps(r0(), [touch], [30, 31])
    expect(ops).toEqual([
      { kind: 'feature', id: 'w-pc-30', base: null, value: { id: 'w-pc-30', name: '持续阴跌' } },
      { kind: 'feature', id: 'w-pc-31', base: null, value: { id: 'w-pc-31', name: '稳定' } },
    ])
    expect(backfillOps(r0(), [touch], [])).toEqual([])
    const all = backfillOps(r0(), [touch], [30, 31, 32])
    const after = applyOps(r0(), [touch, ...all])
    expect(backfillNames(after, [touch])).toEqual([])
    expect(after.next_seq).toBe(33)
  })

  it('退出的主动引用不算(行里的、盲看标记的 note_exits);首尾带空白的不建', () => {
    const r = read([
      fb('f-pc-1', [{ body: [{ exit: '持续阴跌', prior: 'atom' }, '了'] }]),
      fb('f-pc-2', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg',
        note_exits: [{ line: '连续阴线', line_nth: 0, text: '连续阴线', nth: 0 }] }),
      fb('f-pc-3', [{ body: [{ atom: ' 稳定' }] }]),
    ])
    expect(backfillNames(r, [touch])).toEqual([])
  })

  it('样本、pattern 定义里带引用的行也算', () => {
    const r = read([], [], {}, {
      patterns: [{ name: 'p', definition: '要有站上新平台', definition_lines: [{ body: ['要有', { atom: '站上新平台' }] }] }],
      charts: [{ symbol: 'AAA', boxes: [], feedback: [], samples: [
        { id: 's-pc-1', date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [], note: '稳定了',
          lines: [{ body: [{ atom: '稳定' }, '了'] }] }] }],
    })
    expect(backfillNames(r, [touch])).toEqual(['稳定', '站上新平台'])
  })

  describe('名字历史', () => {
    // 「企稳」改名前叫「稳定」(还在);「阴线」是已删特征的名字;「回吐」既被已删的叫过、也被还在的「回吐过半」叫过
    const history: NameHistory = {
      features: [{ id: 'w-pc-1', former_names: ['稳定', '回吐'] }, { id: 'w-pc-2', former_names: ['阴线', '回吐'], deleted: true }],
      by_name: { 稳定: ['w-pc-1'] },
    }
    const base = (feedback: any[]) => read(feedback, [{ id: 'w-pc-1', name: '企稳' }], { name_history: history })

    it('还在的特征改名前叫过的不建(已经存着的、这次新标的都不建),哪怕已删的也叫过', () => {
      const r = base([fb('f-pc-1', [{ body: [{ atom: '稳定' }, { atom: '回吐' }] }])])
      expect(backfillNames(r, [touch])).toEqual([])
      expect(backfillNames(r, [fbOp(r, 'f-pc-9', [{ body: [{ atom: '稳定' }] }])])).toEqual([])
    })

    it('只被已删的特征叫过:已经存着的不建,这次亲手新标的照建;同一条记录里多标了一处也算新标', () => {
      const r = base([fb('f-pc-1', [{ body: [{ atom: '阴线' }] }], { source: 'random', answer: 'neg' }),
                      fb('f-pc-2', [{ body: [{ atom: '阴线' }] }])])
      expect(backfillNames(r, [touch])).toEqual([])
      expect(backfillNames(r, [fbOp(r, 'f-pc-9', [{ body: [{ atom: '阴线' }] }])])).toEqual(['阴线'])
      expect(backfillNames(r, [fbOp(r, 'f-pc-2', [{ body: [{ atom: '阴线' }, '又', { atom: '阴线' }] }])])).toEqual(['阴线'])
      expect(backfillNames(r, [fbOp(r, 'f-pc-2', [{ body: [{ atom: '阴线' }, '改了'] }])])).toEqual([])   // 没多标
    })

    it('这一批里改了名的,旧名当「还在的特征以前叫过」;这一批里删掉的,名字当「已删的叫过」', () => {
      const r = read([fb('f-pc-1', [{ body: [{ atom: '横盘' }, { atom: '缩量' }] }])],
                     [{ id: 'w-pc-5', name: '横盘' }, { id: 'w-pc-6', name: '缩量' }])
      const rename: AnnOp = { kind: 'feature', id: 'w-pc-5', base: 'r', value: { id: 'w-pc-5', name: '盘整' } }
      const drop: AnnOp = { kind: 'feature', id: 'w-pc-6', base: 'r', value: null }
      expect(backfillNames(r, [rename, drop])).toEqual([])
    })

    it('名字历史里已删、这一批又放回来的(拆回合并):算还在', () => {
      const r = read([fb('f-pc-1', [{ body: [{ atom: '阴线' }] }])], [], { name_history: history })
      const back: AnnOp = { kind: 'feature', id: 'w-pc-2', base: 'r', value: { id: 'w-pc-2', name: '大阴线' } }
      expect(backfillNames(r, [back])).toEqual([])
    })
  })
})

describe('被主动引用的处数', () => {
  it('一处 = 一条记录;盲看标记、照名字历史认的旧名也算;退出的、自动匹配的不算', () => {
    const r = read([
      fb('f-pc-1', [{ body: [{ atom: '企稳' }, { atom: '企稳' }] }]),
      fb('f-pc-2', [{ body: [{ atom: '稳定' }] }], { source: 'random', answer: 'neg' }),
      fb('f-pc-3', [{ body: [{ exit: '企稳', prior: 'atom' }, '企稳'] }]),
      fb('f-pc-4', [{ body: [{ atom: '放量' }] }]),
    ], [{ id: 'w-pc-1', name: '企稳' }, { id: 'w-pc-2', name: '放量' }, { id: 'w-pc-3', name: '横盘' }],
    { name_history: { features: [{ id: 'w-pc-1', former_names: ['稳定'] }], by_name: { 稳定: ['w-pc-1'] } } })
    expect(Object.fromEntries(markedPlaces(r))).toEqual({ 'w-pc-1': 2, 'w-pc-2': 1 })
  })
})

describe('主动引用的字指的特征、能不能新建', () => {
  const history: NameHistory = { features: [{ id: 'w-pc-1', former_names: ['稳定'] },
                                             { id: 'w-pc-9', former_names: ['阴线'], deleted: true }],
                                 by_name: { 稳定: ['w-pc-1'] } }
  const r = read([], [{ id: 'w-pc-1', name: '企稳' }, { id: 'w-pc-2', name: '放量' }, { id: 'w-upc-2', name: '放量' }],
                 { name_history: history })
  it('同名的几条一起;没有同名时照名字历史;都没有为空', () => {
    expect(featuresOfWord(r, '放量').map(f => f.id)).toEqual(['w-pc-2', 'w-upc-2'])
    expect(featuresOfWord(r, '稳定').map(f => f.id)).toEqual(['w-pc-1'])
    expect(featuresOfWord(r, '阴线')).toEqual([])
  })
  it('能新建:没有特征现在叫它、也没有哪个特征以前叫过它', () => {
    expect([wordIsNew(r, '横盘'), wordIsNew(r, '放量'), wordIsNew(r, '稳定'), wordIsNew(r, '阴线'), wordIsNew(r, ' 横盘')])
      .toEqual([true, false, false, false, false])
  })
})

describe('定义面板里写定义写到哪', () => {
  const fs: AnnFeature[] = [{ id: 'w-pc-1', name: '企稳' }, { id: 'w-pc-2', name: '放量' },
                            { id: 'w-upc-2', name: '放量', definition: '量比放大' }, { id: 'w-pc-3', name: '缩量' }]
  const history = { 稳定: ['w-pc-1'], 阴线: ['w-pc-9'], 横走: ['w-pc-1', 'w-pc-3'] }
  const at = (word: string, fresh: string[] = []) => {
    const t = definitionTarget(fs, word, new Set(fresh), history)
    return t === null ? null : t.feature?.id ?? 'new'
  }
  it('现在的名字:那个特征,同名几条取写了定义的那条;名字历史恰好指向一个还在的:那个特征', () => {
    expect([at('企稳'), at('放量'), at('稳定')]).toEqual(['w-pc-1', 'w-upc-2', 'w-pc-1'])
  })
  it('新的:没被叫过、只被已删的叫过、这份草稿里选了另起新特征的旧名;现在的名字优先于选了另起', () => {
    expect([at('横盘'), at('阴线'), at('稳定', ['稳定']), at('企稳', ['企稳'])]).toEqual(['new', 'new', 'new', 'w-pc-1'])
  })
  it('认不准(以前叫过它的还在的特征不止一个)、空串、首尾带空白:为 null;不给名字历史时只看现在的名字', () => {
    expect([at('横走'), at(''), at(' 企稳')]).toEqual([null, null, null])
    expect(definitionTarget(fs, '稳定', new Set())).toEqual({ feature: null })
  })
})

describe('自动匹配开关', () => {
  const r = read([], [{ id: 'w-pc-1', name: '放量', definition: '量大', auto_match: false,
                        definition_exits: [{ line: '量大', line_nth: 0, text: '量大', nth: 0 }] },
                      { id: 'w-upc-1', name: '放量', auto_match: false }, { id: 'w-pc-2', name: '横盘' }])
  it('打开:同名的几条一起开,开关以外的键原样;已经开着的不写', () => {
    expect(autoMatchOps(r, ['w-pc-1'], true).map(o => o.value)).toEqual([
      { id: 'w-pc-1', name: '放量', definition: '量大', definition_exits: [{ line: '量大', line_nth: 0, text: '量大', nth: 0 }] },
      { id: 'w-upc-1', name: '放量' }])
    expect(autoMatchOps(r, ['w-pc-2'], true)).toEqual([])
  })
  it('关上:只关给的那几条;已经关着的不写', () => {
    expect(autoMatchOps(r, ['w-pc-2', 'w-pc-1'], false).map(o => o.value)).toEqual([{ id: 'w-pc-2', name: '横盘', auto_match: false }])
  })
})

describe('升级时的同名', () => {
  it('只算有框、属性或定义的特征;处数按记录;退出的不算', () => {
    const r = read([
      fb('f-pc-1', [{ body: [{ atom: '放量' }, { atom: '持续阴跌' }] }]),
      fb('f-pc-2', [{ body: [{ atom: '放量' }] }, { body: [{ atom: '横盘' }] }]),
      fb('f-pc-3', [{ body: [{ exit: '放量', prior: 'atom' }] }]),
    ], [{ id: 'w-pc-1', name: '放量' }, { id: 'w-pc-2', name: '持续阴跌' }, { id: 'w-pc-3', name: '横盘', definition: '窄幅' }])
    r.state.charts[0].boxes = [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-02', end: '2025-01-03' }]
    expect(upgradeSameName(r.state)).toEqual([{ fid: 'w-pc-1', name: '放量', places: 2 }, { fid: 'w-pc-3', name: '横盘', places: 1 }])
  })
})

describe('特征存进操作的值', () => {
  it('开关只存 false、定义里的退出跟着定义;改名、改定义经它都不丢;拿掉定义时退出一起拿掉', () => {
    const f: AnnFeature = { id: 'w-pc-1', name: '放量', definition: '量大', auto_match: false,
                            definition_exits: [{ line: '量大', line_nth: 0, text: '量大', nth: 0 }] }
    expect(Object.keys(featureValue(f))).toEqual(['id', 'name', 'definition', 'auto_match', 'definition_exits'])
    expect(featureValue({ ...f, name: '大量' })).toMatchObject({ name: '大量', auto_match: false })
    expect(featureValue({ ...f, definition: undefined })).toEqual({ id: 'w-pc-1', name: '放量', auto_match: false })
    expect(featureValue({ id: 'w-pc-2', name: '横盘' })).toEqual({ id: 'w-pc-2', name: '横盘' })
  })
})
