// 悬停说明必须中英两版:扫 src/ 下全部 .vue 与 .ts 源码,找没经 tipText() / rawTip() 的悬停说明(每个文件一条用例)。
// 规则(违反即失败,报错里写明改法):
//   R1 .vue 模板里不得有非空的静态 title="…";
//   R2 每个 :title / v-bind:title 的表达式必须含 tipText( 或 rawTip(;
//   R3 说明类 prop(tip / tips / close-tip / open-tip)不得写成静态字符串,必须 `:` 绑定 Bi;
//   R4 `.title =` 赋值与 setAttribute('title', …) 的右边必须含 tipText( 或 rawTip(;
//   R5 bi( 的参数不得是字面空串(没有说明时用 null);
//   R6 rawTip( 的参数不得是字符串字面量或模板字面量(固定句子写成 bi(en, zh);纯数据的拼接放进具名函数或变量再传)。
// 下面两条查 bi(en, zh) 的中文版,只查得到两个参数都是字符串字面量(可用 + 连接)的调用,模板插值 ${…} 当数据跳过:
//   R7 不得出现词表词条的中文别名、而该词条第一名称是英文的(写「反馈」应写 feedback);对照从两份 GLOSSARY.md 的词头
//      机械取出,同时是普通词、误报多的别名不收,词表里没有的「节点」→ node 手补(见 tipCoverage.ts 的 NOT_TERMS、EXTRA_TERMS);
//   R8 半角 , . : ; ? ! ( ) 不得挨着中文(紧挨,或隔一个空格后是中文);前面是 + 的按键名(Shift+,)不算。
// ECharts 悬停框里的说明句子扫不出来,由各自的测试切到 zh 断言(如 render.compare-layer、render.feedback-strip)。
import { readFileSync } from 'node:fs'
import { relative } from 'node:path'
import { describe, expect, it } from 'vitest'
import { FIX, ROOT, SRC, loadTerms, violations, walk } from './tipCoverage'

describe('悬停说明都有中英两版(tipText / rawTip 覆盖检查)', () => {
  it('扫描器自身:各规则抓得到、放得过', () => {
    const vue = `<template>
  <a title="x" data-title="y" :title="foo" class="k"/>
  <b :title="tipText(A)" v-bind:title="rawTip(d)" title="" />
  <!-- <c title="in a comment" /> -->
  <C tip="static" :tip="B" close-tip="x" />
</template>
<script setup lang="ts">
// el.title = nope
el.title = over ? tipText(X) : ''
if (el.title !== t) el.title = t
const a = bi('', 'zh')
const b = bi(\`en \${x}\`, '')
const ok = bi('en', 'zh')
rawTip('literal'); rawTip(\`t \${x}\`); rawTip(name)
</script>`
    const v = violations('x.vue', vue).map(l => l.split(' ').slice(0, 2).join(' '))
    expect(v).toEqual(['2 R1', '2 R2', '5 R3', '5 R3', '10 R4', '11 R5', '12 R5', '14 R6', '14 R6'])
  })

  it('扫描器自身:中文版的术语(R7)与标点(R8)抓得到、放得过', () => {
    const terms = new Map(loadTerms())
    expect(terms.get('反馈')?.first).toBe('feedback')
    expect(terms.get('正样本日')?.first).toBe('pos_sample')
    expect(terms.get('还没评')?.first).toBe('unjudged')
    expect(terms.get('节点')?.first).toBe('node')
    expect(terms.has('不算')).toBe(false)
    const ts = `const a = bi('x', '给这个买点写反馈')
const b = bi('x', '这个 buy point 的 feedback,下一句')
const c = bi('x', '点' +
  '节点切显隐;放一个正样本日')
const d = bi('x', \`第 \${n.toFixed(1)} 根:这几个字在这里不算\`)
const e = bi('x', '按 Shift+, 熄灭（换股票）；1.5 倍、node:burst、mapping.yaml')
const f = bi('x', 'label：解释(括号)')
// const g = bi('x', '注释里的反馈')
`
    // 每条取「行号 规则 被点名的词或标点」;同一行里的先后不管
    const v = violations('x.ts', ts).map(l => `${l.split(' ').slice(0, 2).join(' ')} ${/「(.+?)」/.exec(l)?.[1]}`)
    expect(v.sort()).toEqual([
      '1 R7 买点', '1 R7 反馈',        // 「反馈」→ feedback、「买点」→ buy point
      '2 R8 ,',                        // 英文词后的半角逗号,后面隔一个空格是中文
      '3 R7 正样本日', '3 R7 节点', '3 R8 ;',   // + 连接的字面量也查;「正样本日」整个算一条,不再报「正样本」「样本」
      '5 R8 :',                        // 模板字面量里插值以外的部分也查;「不算」不收,不报
      '7 R8 (', '7 R8 )',              // 第 6 行的按键名 Shift+,、数字、node:burst、文件名都放过;第 8 行注释不查
    ].sort())
  })

  const files = walk(SRC)
  it.each(files.map(f => [relative(ROOT, f), f]))('%s', (_rel, f) => {
    const v = violations(f, readFileSync(f, 'utf8'))
    expect(v, `${FIX}\n${v.join('\n')}`).toEqual([])
  })
})
