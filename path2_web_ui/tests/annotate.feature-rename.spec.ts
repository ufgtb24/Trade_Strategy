// 特征改名一次改全(src/annotate/featureRename.ts;规格 `.scratch/feature-unification/spec.md` 第 6 节「改名一次改全」「只换
// 主动引用里面的字」「改名前报两个数」,第 13 节「把『稳定』改名『企稳』」一行,D12、D17):
// - 改名前报的数:会换的按 feedback、sample、pattern 定义分开数,盲看标记里不动的单独数;没标、写着现在名字的(自动匹配上它的)
//   另数,其中标不了的(盲看标记、特征定义、框的 note、没分行的旧写法)单独数;一处 = 一处引用;长名字盖住的、退出的、特征定义
//   不认自己的都不算;
// - 改名这一批:特征记录的名字,能改的记录(含 pattern 定义,票 17)里主动引用它的字(现在的名字、照名字历史认到它的旧名)换成
//   新名字;引用外面的字、没标的同样的字(pattern 定义里没标的也是)、退出的、特征定义、盲看标记逐字不变;共享的一行各处一起换;
//   note、pattern 定义的纯文字重连;
// - 先把能标的标上:那几处同一批标成主动引用、跟着换,数相应变;标不了的照旧;
// - 新名字:去掉首尾空白,空的、和原来一样的、别的特征现在叫的(name_taken)都不改;
// - 撤销:原话逐字换回、特征名改回;原来的名字已被别的特征叫着时撤销点不了;
// - 同名的两条:改的是这一条,那个名字别的特征还叫着,写着它的字不换;
// - 写着旧名的主动引用一键换成现名(D14):只换能改的记录里照名字历史认到它的旧名,盲看标记、别的字不动;处数分能换的与
//   盲看标记里的;撤销逐字换回、特征名不动。
// 套用 model.ts 的乐观重放(applyOps)核对写出去的值;后端的校验在 e2e/feature-rename.spec.ts 里真存一遍。
import { describe, it, expect } from 'vitest'
import { undoToTextOps } from '../src/annotate/atomToText'
import {
  currentNameOps, currentNameRecord, formerPlaces, formerWords, renameBackOps, renameCounts, renameOps, renameProblem, renameRecord,
  undoBlocked,
} from '../src/annotate/featureRename'
import { recordMentionLines } from '../src/annotate/exits'
import { mentions } from '../src/annotate/mentions'
import {
  applyOps, linesNote, type AnnFeedback, type AnnLine, type AnnRead, type AnnSample,
} from '../src/annotate/model'

const W = 'w-pc-1'
const BLOCK = { node: 'step', seen: [['2025-01-06', '2025-01-08']] as [string, string][], ver: 'v1' }

function fb(id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback {
  return { id, pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
           source: 'picked', note: linesNote(lines), lines, ...extra }
}
function smp(id: string, lines: AnnLine[]): AnnSample {
  return { id, date: '2025-02-03', pattern: 'W底', judgment: 'pos', members: [], note: linesNote(lines), lines }
}

/**
 * 预置(照 spec 第 13 节那一行):特征「稳定」以前叫过「平稳」;
 * - f-pc-1、f-pc-2 共享一行「没有真的{稳定}」(f-pc-1 另有一行没标的「稳定」和一行退出了的「稳定」);
 * - f-pc-3 写着旧名 {平稳},另一行「底部稳定」(长名字盖住「稳定」);f-pc-4 是别的 pattern 的;
 * - 盲看标记 f-pc-9 里 {稳定} 和没标的「稳定」;旧写法(不分行)f-pc-5 里没标的「稳定」;
 * - 样本 s-pc-1 里 {稳定};特征「派发」的定义里没标的「稳定」;pattern 定义(W底)、框的 note 里各一处没标的「稳定」;
 * - pattern「其它」的定义里 {稳定}(带引用的定义,票 17)。
 */
function read(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: W, name: '稳定' }, { id: 'w-pc-2', name: '派发', definition: '高位不稳定的出货' },
                 { id: 'w-pc-3', name: '底部稳定' }],
      patterns: [{ name: 'W底', definition: '先稳定再突破' },
                 { name: '其它', definition: '回踩稳定', definition_lines: [{ body: ['回踩', { atom: '稳定' }] }] }],
      charts: [
        { symbol: 'AAA',
          boxes: [{ id: 'b-pc-1', feature: W, start: '2025-01-06', end: '2025-01-10', note: '这里稳定' }],
          samples: [smp('s-pc-1', [{ body: ['回踩后', { atom: '稳定' }] }])],
          feedback: [
            fb('f-pc-1', [{ body: ['没有真的', { atom: '稳定' }], nodes: [BLOCK], issue: 'i-1' },
                          { body: ['价格稳定了'] },
                          { body: [{ exit: '稳定' }, '不算'] }]),
            fb('f-pc-3', [{ body: ['写的是', { atom: '平稳' }] }, { body: ['底部稳定'] }]),
            { id: 'f-pc-5', pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06',
              target: 'point', source: 'picked', note: '旧的稳定', nodes: ['step'] },
            fb('f-pc-9', [{ body: [{ atom: '稳定' }, '，又稳定'] }], { source: 'random', answer: 'neg' }),
          ] },
        { symbol: 'BBB', boxes: [], samples: [],
          feedback: [fb('f-pc-2', [{ body: ['没有真的', { atom: '稳定' }], issue: 'i-1' }]),
                     fb('f-pc-4', [{ body: [{ atom: '稳定' }] }], { pattern: '其它' })] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    name_history: { features: [{ id: W, former_names: ['平稳'] }], by_name: { 平稳: [W] } },
    revs: { feature: { [W]: 'r0' }, feedback: { 'f-pc-1': 'r1', 'f-pc-2': 'r2', 'f-pc-3': 'r3', 'f-pc-4': 'r4' },
            sample: { 's-pc-1': 'r6' }, pattern: { 其它: 'r7' } },
    next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

const allFb = (r: AnnRead) => r.state.charts.flatMap(c => c.feedback ?? [])
const fbOf = (r: AnnRead, id: string) => allFb(r).find(f => f.id === id)!
const smpOf = (r: AnnRead, id: string) => r.state.charts.flatMap(c => c.samples).find(s => s.id === id)!
const nameOf = (r: AnnRead, id: string) => r.state.features.find(f => f.id === id)!.name
/** 改名后的读结果(名字历史跟上:改过的名字记进以前叫过的) */
function after(r: AnnRead, to: string, markFirst = false): AnnRead {
  const out = applyOps(r, renameOps(r, W, to, markFirst))
  return { ...out, name_history: { features: [{ id: W, former_names: ['平稳', '稳定'] }], by_name: { 平稳: [W], 稳定: [W] } } }
}
/** 一条反馈里算引用了某个特征的字(主动引用、自动匹配),按出现的先后 */
const counted = (r: AnnRead, f: AnnFeedback, fid: string) => recordMentionLines(f).flatMap(m =>
  mentions(m.body, 'feedback', r.state.features, { exits: m.exits, history: r.name_history?.by_name })
    .filter(x => x.state !== 'exited' && x.fids.includes(fid)).map(x => `${x.state}:${x.text}`))

describe('改名前报的数', () => {
  it('会换的按 feedback、sample、pattern 定义分开数(写着旧名的也算),盲看标记里的单独数;没标的另数,其中标不了的单独数', () => {
    expect(renameCounts(read(), W, false)).toEqual({
      feedback: 4,          // f-pc-1、f-pc-2 共享的一行各一处,f-pc-3 的 {平稳},别的 pattern 的 f-pc-4
      samples: 1,
      pattern_definition: 1, // 「其它」的定义里的 {稳定}
      blind_kept: 1,
      unmarked: 6,          // f-pc-1「价格稳定了」、W底 的定义(能标);盲看标记、旧写法、派发的定义、框的 note 各一处
      fixed: 4,
      markable: 2,
    })
  })
  it('先把能标的标上:能标的那几处加进会换的(pattern 定义里没标的也能标),没标的只剩标不了的', () => {
    expect(renameCounts(read(), W, true)).toEqual({ feedback: 5, samples: 1, pattern_definition: 2, blind_kept: 1, unmarked: 4,
                                                    fixed: 4, markable: 2 })
  })
  it('别的特征的定义里退掉的那一处(definition_exits,票 18)不算没标的', () => {
    const r = read()
    r.state.features[1] = { ...r.state.features[1], definition_exits: [{ line: '高位不稳定的出货', line_nth: 0, text: '稳定', nth: 0 }] }
    expect(renameCounts(r, W, false)).toMatchObject({ unmarked: 5, fixed: 3, markable: 2 })
  })
  it('自动匹配关着时没有没标的;特征不在时全是 0', () => {
    const r = read()
    r.state.features[0] = { ...r.state.features[0], auto_match: false }
    expect(renameCounts(r, W, false)).toMatchObject({ feedback: 4, unmarked: 0, fixed: 0, markable: 0 })
    expect(renameCounts(read(), 'w-pc-404', false)).toEqual({ feedback: 0, samples: 0, pattern_definition: 0, blind_kept: 0,
                                                              unmarked: 0, fixed: 0, markable: 0 })
  })
})

describe('新名字', () => {
  it('去掉首尾空白;空的、和原来一样的、别的特征现在叫的不改', () => {
    const st = read().state
    expect(renameProblem(st, W, ' 企稳 ')).toBeNull()
    expect(renameProblem(st, W, '  ')).toBe('empty')
    expect(renameProblem(st, W, ' 稳定')).toBe('same')
    expect(renameProblem(st, W, '派发')).toBe('name_taken')
    expect(renameOps(read(), W, '派发', false)).toEqual([])
    expect(renameRecord(read(), W, '稳定', false)).toBeNull()
  })
})

describe('改名这一批', () => {
  it('特征记录的名字与能改的记录里主动引用它的字一起换;note 跟着重连;共享的一行各处一样;行首、共享标识不动', () => {
    const r = read()
    const ops = renameOps(r, W, ' 企稳 ', false)
    expect(ops[0]).toEqual({ kind: 'feature', id: W, base: 'r0', value: { id: W, name: '企稳' } })
    expect(ops.slice(1).map(o => `${o.kind}:${o.id}`)).toEqual(['feedback:f-pc-1', 'feedback:f-pc-3', 'sample:s-pc-1',
                                                                 'feedback:f-pc-2', 'feedback:f-pc-4', 'pattern:其它'])
    expect(ops.at(-1)).toEqual({ kind: 'pattern', id: '其它', base: 'r7',
                                 value: { name: '其它', definition: '回踩企稳', definition_lines: [{ body: ['回踩', { atom: '企稳' }] }] } })
    const b = after(r, '企稳')
    expect(nameOf(b, W)).toBe('企稳')
    expect(fbOf(b, 'f-pc-1').lines![0]).toEqual({ body: ['没有真的', { atom: '企稳' }], nodes: [BLOCK], issue: 'i-1' })
    expect(fbOf(b, 'f-pc-2').lines![0].body).toEqual(fbOf(b, 'f-pc-1').lines![0].body)
    expect(fbOf(b, 'f-pc-1').note).toBe('没有真的企稳\n价格稳定了\n稳定不算')
    expect(fbOf(b, 'f-pc-3').lines![0].body).toEqual(['写的是', { atom: '企稳' }])
    expect(fbOf(b, 'f-pc-3').note).toBe('写的是企稳\n底部稳定')
    expect(smpOf(b, 's-pc-1').note).toBe('回踩后企稳')
    expect(fbOf(b, 'f-pc-4').note).toBe('企稳')
  })
  it('引用外面的字、没标的同样的字、退出的、特征定义、pattern 定义里没标的、框的 note、盲看标记、旧写法都逐字不变', () => {
    const r = read()
    const b = after(r, '企稳')
    expect(fbOf(b, 'f-pc-1').lines!.slice(1)).toEqual(fbOf(r, 'f-pc-1').lines!.slice(1))
    expect(fbOf(b, 'f-pc-9')).toEqual(fbOf(r, 'f-pc-9'))
    expect(fbOf(b, 'f-pc-5')).toEqual(fbOf(r, 'f-pc-5'))
    expect(b.state.features[1]).toEqual(r.state.features[1])
    expect(b.state.patterns[0]).toEqual(r.state.patterns[0])
    expect(b.state.patterns[1]).toEqual({ name: '其它', definition: '回踩企稳', definition_lines: [{ body: ['回踩', { atom: '企稳' }] }] })
    expect(b.state.charts[0].boxes).toEqual(r.state.charts[0].boxes)
  })
  it('改名后没标的「稳定」不再算它;盲看标记里写着旧名的主动引用照名字历史认到它', () => {
    const b = after(read(), '企稳')
    expect(counted(b, fbOf(b, 'f-pc-1'), W)).toEqual(['marked:企稳'])
    expect(counted(b, fbOf(b, 'f-pc-9'), W)).toEqual(['marked:稳定'])
  })
  it('先把能标的标上:那一处同一批标成主动引用、跟着换成新名字;标不了的照旧', () => {
    const r = read()
    const b = after(r, '企稳', true)
    expect(fbOf(b, 'f-pc-1').lines![1].body).toEqual(['价格', { atom: '企稳' }, '了'])
    expect(fbOf(b, 'f-pc-1').lines![2]).toEqual(fbOf(r, 'f-pc-1').lines![2])          // 退出的不标
    expect(fbOf(b, 'f-pc-3').lines![1].body).toEqual(['底部稳定'])                      // 长名字盖住的不标
    expect(fbOf(b, 'f-pc-9')).toEqual(fbOf(r, 'f-pc-9'))
    expect(counted(b, fbOf(b, 'f-pc-1'), W)).toEqual(['marked:企稳', 'marked:企稳'])
    // pattern 定义里没标的那一处也先标上、跟着换,纯文字跟着变
    expect(b.state.patterns[0]).toEqual({ name: 'W底', definition: '先企稳再突破',
                                          definition_lines: [{ body: ['先', { atom: '企稳' }, '再突破'] }] })
  })
})

describe('撤销', () => {
  it('马上撤:原话逐字换回,特征名改回原来的(先标上的那几处也回到没标)', () => {
    for (const markFirst of [false, true]) {
      const r = read()
      const rec = renameRecord(r, W, '企稳', markFirst)!
      expect(rec).toMatchObject({ atom: '稳定', to: '企稳', feature: W, n: markFirst ? 8 : 6 })
      const b = after(r, '企稳', markFirst)
      expect(undoBlocked(b.state, rec)).toBe(false)
      const back = applyOps(b, [...undoToTextOps(b, rec), ...renameBackOps(b, rec)])
      expect(back.state).toEqual(r.state)
    }
  })
  it('原来的名字已被别的特征叫着:撤销点不了;特征已不叫新名字时不改它的名字', () => {
    const r = read()
    const rec = renameRecord(r, W, '企稳', false)!
    const b = after(r, '企稳')
    b.state.features.push({ id: 'w-pc-9', name: '稳定' })
    expect(undoBlocked(b.state, rec)).toBe(true)
    const c = after(r, '企稳')
    c.state.features[0] = { ...c.state.features[0], name: '别的' }
    expect(renameBackOps(c, rec)).toEqual([])
  })
})

describe('同名的两条', () => {
  it('改的是这一条;那个名字别的特征还叫着,写着它的字不换,也不算断开', () => {
    const r = read()
    r.state.features.push({ id: 'w-upc-1', name: '稳定' })
    expect(renameCounts(r, W, false)).toEqual({ feedback: 1, samples: 0, pattern_definition: 0, blind_kept: 0, unmarked: 0,
                                                fixed: 0, markable: 0 })
    const b = applyOps(r, renameOps(r, W, '企稳', false))
    expect(nameOf(b, W)).toBe('企稳')
    expect(fbOf(b, 'f-pc-1')).toEqual(fbOf(r, 'f-pc-1'))
    expect(fbOf(b, 'f-pc-3').lines![0].body).toEqual(['写的是', { atom: '企稳' }])     // 只认到它的旧名照换
  })
})

describe('写着旧名的主动引用换成现名', () => {
  /** 「稳定」以前叫过「平稳」,盲看标记里另有一处写着 {平稳} */
  function withBlindOld(): AnnRead {
    const r = read()
    r.state.charts[0].feedback!.push(fb('f-pc-8', [{ body: ['看着像', { atom: '平稳' }] }], { source: 'random', answer: 'neg' }))
    return r
  }
  it('旧名的字、处数(能换的与盲看标记里的分开);现在的名字不算旧名', () => {
    const r = withBlindOld()
    expect(formerWords(r, W)).toEqual(['平稳'])
    expect(formerPlaces(r, W)).toEqual({ editable: 1, blind: 1 })
    expect(formerWords(r, 'w-pc-2')).toEqual([])
    expect(formerPlaces(r, 'w-pc-2')).toEqual({ editable: 0, blind: 0 })
  })
  it('一批只换能改的记录里的旧名;别的字、写着现名的、盲看标记逐字不变;撤销逐字换回,特征名不动', () => {
    const r = withBlindOld()
    const ops = currentNameOps(r, W)
    expect(ops.map(o => `${o.kind}:${o.id}`)).toEqual(['feedback:f-pc-3'])
    const out = applyOps(r, ops)
    expect(fbOf(out, 'f-pc-3').lines).toEqual([{ body: ['写的是', { atom: '稳定' }] }, { body: ['底部稳定'] }])
    expect(fbOf(out, 'f-pc-3').note).toBe('写的是稳定\n底部稳定')
    expect(fbOf(out, 'f-pc-8')).toEqual(fbOf(r, 'f-pc-8'))
    expect(nameOf(out, W)).toBe('稳定')
    const rec = currentNameRecord(r, W)!
    expect(rec).toMatchObject({ atom: '平稳', to: '稳定', former: true })
    expect(rec.feature).toBeUndefined()
    expect(undoBlocked(out.state, rec)).toBe(false)
    expect(renameBackOps(out, rec)).toEqual([])
    expect(fbOf(applyOps(out, undoToTextOps(out, rec)), 'f-pc-3')).toEqual(fbOf(r, 'f-pc-3'))
  })
  it('pattern 定义里写着旧名的主动引用也换成现名(一个定义算一处),纯文字跟着变;撤销逐字换回', () => {
    const r = withBlindOld()
    r.state.patterns[0] = { name: 'W底', definition: '先平稳再突破', definition_lines: [{ body: ['先', { atom: '平稳' }, '再突破'] }] }
    expect(formerPlaces(r, W)).toEqual({ editable: 2, blind: 1 })
    const ops = currentNameOps(r, W)
    expect(ops.map(o => `${o.kind}:${o.id}`)).toEqual(['feedback:f-pc-3', 'pattern:W底'])
    const out = applyOps(r, ops)
    expect(out.state.patterns[0]).toEqual({ name: 'W底', definition: '先稳定再突破',
                                            definition_lines: [{ body: ['先', { atom: '稳定' }, '再突破'] }] })
    const rec = currentNameRecord(r, W)!
    expect(applyOps(out, undoToTextOps(out, rec)).state.patterns[0]).toEqual(r.state.patterns[0])
  })
  it('一处能换的都没有:记录为 null、不写', () => {
    const r = read()
    const s = applyOps(r, currentNameOps(r, W))
    expect(currentNameRecord(s, W)).toBeNull()
    expect(currentNameOps(s, W)).toEqual([])
  })
})
