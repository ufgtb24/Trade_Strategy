// pattern 定义的读写与草稿(票 17;src/annotate/model.ts 的 patternLines、withDefinitionLines、patternValue,
// src/annotate/patternDefinition.ts;规格 `.scratch/feature-unification/spec.md` 第 3 节「pattern 定义里的主动引用」,后端
// store.py「退出、自动匹配开关、pattern 定义里的引用」):
// - 读:存了带引用的各行就是它,没存的由纯文字按换行拆(空行为空的原话);
// - 写:纯文字由各行连出,有原子或退出才带 definition_lines(每行只有 body),连出空串就拿掉定义;其余键照旧;
// - 草稿:按存下的打开;字没改时各行原样存(首尾空白、空行照留),字改过时去掉首尾空白(落在去掉那一截里的标记不要);
//   要存的和存下的一样就不写。
import { describe, it, expect } from 'vitest'
import { patternLines, patternValue, withDefinitionLines, type AnnPattern } from '../src/annotate/model'
import { definitionDraft, definitionToSave, sameDefinition } from '../src/annotate/patternDefinition'
import { draftText, type DraftLine } from '../src/annotate/draftLines'

const MARKED: AnnPattern = {
  name: 'p', definition: '右侧站上新平台\n\n大涨幅，放量', flags: [{ feature: 'w-pc-1', mapping_row: 1 }],
  definition_lines: [{ body: ['右侧', { atom: '站上新平台' }] }, { body: [] }, { body: ['大涨幅，', { exit: '放量' }] }],
}

describe('读写', () => {
  it('读:带引用的各行原样(拷一份);纯文字按换行拆;没有定义为空', () => {
    expect(patternLines(MARKED)).toEqual(MARKED.definition_lines)
    expect(patternLines(MARKED)).not.toBe(MARKED.definition_lines)
    expect(patternLines({ name: 'p', definition: 'a\n\nb' })).toEqual([{ body: ['a'] }, { body: [] }, { body: ['b'] }])
    expect(patternLines({ name: 'p' })).toEqual([])
  })
  it('写:纯文字由各行连出;有标记才带 definition_lines;连出空串拿掉定义;flags 照旧;键序同后端', () => {
    const plain = withDefinitionLines(MARKED, [{ body: ['右侧站上新平台'] }])
    expect(plain).toEqual({ name: 'p', definition: '右侧站上新平台', flags: [{ feature: 'w-pc-1', mapping_row: 1 }] })
    expect(withDefinitionLines(MARKED, [{ body: [] }])).toEqual({ name: 'p', flags: [{ feature: 'w-pc-1', mapping_row: 1 }] })
    expect(Object.keys(patternValue(MARKED))).toEqual(['name', 'definition', 'flags', 'definition_lines'])
    expect(patternValue(withDefinitionLines(MARKED, patternLines(MARKED)))).toEqual(patternValue(MARKED))
  })
})

describe('草稿', () => {
  const lines = (p: AnnPattern): DraftLine[] => definitionDraft(p)
  it('打开:各行的字、原子、退出;没写定义一行空的', () => {
    const d = lines(MARKED)
    expect(draftText(d)).toBe(MARKED.definition)
    expect(d[0].atoms).toEqual([{ s: 2, e: 7 }])
    expect(d[2].exits).toEqual([{ s: 4, e: 6 }])
    expect(definitionDraft({ name: 'q' })).toEqual([{ text: '', nodes: [] }])
  })
  it('字没改:各行原样存(空行、首尾空白照留),和存下的一样', () => {
    const p: AnnPattern = { name: 'p', definition: ' 首尾有空白 \n' }
    expect(definitionToSave(lines(p), p.definition!)).toEqual([{ body: [' 首尾有空白 '] }, { body: [] }])
    expect(sameDefinition(p, definitionToSave(lines(p), p.definition!))).toBe(true)
    expect(sameDefinition(MARKED, definitionToSave(lines(MARKED), MARKED.definition!))).toBe(true)
  })
  it('字改过:开头末尾只有空白的行不要,第一行开头、最后一行末尾的空白去掉,标记跟着挪', () => {
    const d: DraftLine[] = [{ text: ' ', nodes: [] }, { text: '  右侧站上新平台', nodes: [], atoms: [{ s: 4, e: 9 }] },
                            { text: '放量  ', nodes: [], exits: [{ s: 0, e: 2 }] }, { text: '', nodes: [] }]
    expect(definitionToSave(d, '别的')).toEqual([{ body: ['右侧', { atom: '站上新平台' }] }, { body: [{ exit: '放量' }] }])
    expect(definitionToSave([{ text: '  ', nodes: [] }], '别的')).toEqual([])
  })
})
