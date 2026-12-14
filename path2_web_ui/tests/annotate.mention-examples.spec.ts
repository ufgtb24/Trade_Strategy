// 认引用的规则:前端 annotate/mentions.ts 的 mentions 逐例、逐处通过与后端 path2_web/annotation/mentions.py 共用的
// 例句表 tests/path2_web/fixtures/mention_examples.json(唯一的事实来源,不另抄答案;后端那一半见
// tests/path2_web/test_annotation_mentions.py,例句表覆盖哪几类也由那边核)。位置按字数,前面有 UTF-16 里占两个
// 单位的字的那一例照样要对上;utf16Offsets 把它换成文本区里的位置。
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { mentions, utf16Offsets } from '../src/annotate/mentions'

const FILE = resolve(__dirname, '../../tests/path2_web/fixtures/mention_examples.json')
const doc = JSON.parse(readFileSync(FILE, 'utf8'))

describe('mention_examples.json:逐处同后端', () => {
  for (const c of doc.cases as any[]) {
    it(`${c.no}-${c.name}`, () => {
      const got = mentions(c.body, c.kind, c.features, { owner: c.owner, history: c.history, exits: c.exits })
      expect(got, c.name).toEqual(c.expect)
    })
  }
})

describe('按字数的位置换成文本区里的位置', () => {
  it('占两个单位的字算一个字,换算时占两格', () => {
    const text = '𠀀放量'
    const [m] = mentions(text, 'feedback', [{ id: 'w-1', name: '放量' }])
    const at = utf16Offsets(text)
    expect([m.s, m.e]).toEqual([1, 3])
    expect(text.slice(at[m.s], at[m.e])).toBe('放量')
    expect(at).toEqual([0, 2, 3, 4])
  })
})
