// 只读显示的一段纯文字里的各处引用(src/annotate/textMentions.ts;规格 .scratch/feature-unification/spec.md 第 2 节五种
// 文字那张表的后两行、第 4 节末、D11、D35):
// - 特征定义:别的特征的名字是自动匹配、它自己的名字不认;definition_exits 里的那一处是退出,别处同样的字照认;点自动
//   匹配上的字加一项、点退出拿掉对到它上面的项,别的项(含对不上的)原样留着;定义的字不动;
// - 框的 note:只有自动匹配;
// - 位置是 JS 下标(字里有 UTF-16 占两格的字时照样对得上),各段连起来就是整段字。
import { describe, it, expect } from 'vitest'
import { boxNoteSegs, definitionExitsToggled, definitionSegs, type TextSeg } from '../src/annotate/textMentions'
import type { AnnFeature } from '../src/annotate/model'

const STEADY: AnnFeature = { id: 'w-pc-1', name: '稳定' }
const PLAT: AnnFeature = { id: 'w-pc-2', name: '站上新平台', definition: '稳定到一个比之前稳定价位更高的价位' }
const DUMP: AnnFeature = { id: 'w-pc-3', name: '派发', definition: '机构派发离场\n都要有：\n1. 派发时常见放量\n  出处：f-pc-9「派发」' }
const VOL: AnnFeature = { id: 'w-pc-4', name: '放量', definition: '成交量比前几天大' }
const ALL = [STEADY, PLAT, DUMP, VOL]

const marks = (segs: TextSeg[]) => segs.filter(g => g.kind !== 'text').map(g => `${g.kind}:${g.text}@${g.s}`)
const joined = (segs: TextSeg[]) => segs.map(g => g.text).join('')

describe('特征定义切成的各段', () => {
  it('站上新平台的定义写到「稳定」两处:两处都是自动匹配、没定义(虚线);各段连起来就是定义', () => {
    const segs = definitionSegs(PLAT, ALL)
    expect(marks(segs)).toEqual(['auto_matched:稳定@0', 'auto_matched:稳定@8'])
    expect(segs.filter(g => g.kind !== 'text').every(g => g.name === '稳定' && !g.defined)).toBe(true)
    expect(joined(segs)).toBe(PLAT.definition)
  })

  it('它自己的名字一处都不认(派发的定义里写了 3 次派发);别的特征的名字照认,有定义的画实线', () => {
    const segs = definitionSegs(DUMP, ALL)
    expect(marks(segs)).toEqual(['auto_matched:放量@20'])
    expect(segs.find(g => g.kind === 'auto_matched')!.defined).toBe(true)
    expect(joined(segs)).toBe(DUMP.definition)
  })

  it('同名的几条里有一条是主人自己时这个名字不认;自动匹配关着的不认;取能对上的最长名字', () => {
    const twin: AnnFeature = { id: 'w-upc-9', name: '派发' }
    expect(marks(definitionSegs(DUMP, [...ALL, twin]))).toEqual(['auto_matched:放量@20'])
    expect(marks(definitionSegs(PLAT, [{ ...STEADY, auto_match: false }, PLAT]))).toEqual([])
    const f: AnnFeature = { id: 'w-pc-5', name: '平台', definition: '前期持续放量之后' }
    expect(marks(definitionSegs(f, [...ALL, f, { id: 'w-pc-6', name: '持续放量' }]))).toEqual(['auto_matched:持续放量@2'])
  })

  it('没有定义:一段都没有', () => {
    expect(definitionSegs(STEADY, ALL)).toEqual([])
  })
})

describe('特征定义里逐处退出', () => {
  it('点第一处「稳定」:清单加一项(那一行、第 0 处);第一处是退出、第二处照认;再点退出恢复成没有清单', () => {
    const first = definitionSegs(PLAT, ALL).find(g => g.kind === 'auto_matched')!
    const exits = definitionExitsToggled(PLAT, first)
    expect(exits).toEqual([{ line: PLAT.definition, line_nth: 0, text: '稳定', nth: 0 }])
    const after = definitionSegs({ ...PLAT, definition_exits: exits }, ALL)
    expect(marks(after)).toEqual(['exit:稳定@0', 'auto_matched:稳定@8'])
    expect(after[0].name).toBe('稳定')
    expect(joined(after)).toBe(PLAT.definition)
    expect(definitionExitsToggled({ ...PLAT, definition_exits: exits }, after[0])).toEqual([])
  })

  it('点的是普通字:清单不变', () => {
    const exits = [{ line: PLAT.definition!, line_nth: 0, text: '稳定', nth: 1 }]
    expect(definitionExitsToggled({ ...PLAT, definition_exits: exits }, { kind: 'text', s: 2, e: 4 })).toEqual(exits)
  })

  it('点第二处:记成这一行里第 1 次出现;一字不差的几行里点后一行:记 line_nth', () => {
    const second = definitionSegs(PLAT, ALL).filter(g => g.kind === 'auto_matched')[1]
    expect(definitionExitsToggled(PLAT, second)).toEqual([{ line: PLAT.definition, line_nth: 0, text: '稳定', nth: 1 }])
    const f: AnnFeature = { id: 'w-pc-7', name: '底部', definition: '释义\n要稳定\n要稳定' }
    const last = definitionSegs(f, [...ALL, f]).filter(g => g.kind === 'auto_matched')[1]
    const exits = definitionExitsToggled(f, last)
    expect(exits).toEqual([{ line: '要稳定', line_nth: 1, text: '稳定', nth: 0 }])
    expect(marks(definitionSegs({ ...f, definition_exits: exits }, [...ALL, f]))).toEqual(['auto_matched:稳定@4', 'exit:稳定@8'])
  })

  it('字里有占两格的字(😀):位置照 JS 下标切,退出落在点的那一处', () => {
    const f: AnnFeature = { id: 'w-pc-8', name: '表情', definition: '😀稳定，再稳定' }
    const segs = definitionSegs(f, [...ALL, f])
    expect(marks(segs)).toEqual(['auto_matched:稳定@2', 'auto_matched:稳定@6'])
    const exits = definitionExitsToggled(f, segs[3])
    expect(marks(definitionSegs({ ...f, definition_exits: exits }, [...ALL, f]))).toEqual(['auto_matched:稳定@2', 'exit:稳定@6'])
  })

  it('对不上定义的项(那一行改掉了)原样留着、读时跳过;退出的字现在没有特征叫它时 name 为 null,照样能点恢复', () => {
    const stale = { line: '早就删掉的一行', line_nth: 0, text: '稳定', nth: 0 }
    const f = { ...PLAT, definition_exits: [stale] }
    const first = definitionSegs(f, ALL).find(g => g.kind === 'auto_matched')!
    const exits = definitionExitsToggled(f, first)
    expect(exits).toEqual([stale, { line: PLAT.definition, line_nth: 0, text: '稳定', nth: 0 }])
    const renamed = definitionSegs({ ...PLAT, definition_exits: exits }, [{ ...STEADY, name: '企稳' }, PLAT])
    expect(marks(renamed)).toEqual(['exit:稳定@0'])
    expect(renamed[0].name).toBeNull()
    expect(definitionExitsToggled({ ...PLAT, definition_exits: exits }, renamed[0])).toEqual([stale])
  })
})

describe('框的 note 切成的各段', () => {
  it('「放量不够」:放量是自动匹配(有定义,实线);没有退出', () => {
    const segs = boxNoteSegs('放量不够', ALL)
    expect(marks(segs)).toEqual(['auto_matched:放量@0'])
    expect(segs[0]).toMatchObject({ name: '放量', defined: true })
    expect(joined(segs)).toBe('放量不够')
  })

  it('没有对上的字、空 note:没有画线的段', () => {
    expect(marks(boxNoteSegs('量不够', ALL))).toEqual([])
    expect(boxNoteSegs('', ALL)).toEqual([])
  })
})
