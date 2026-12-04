// 悬停说明必须中英两版:扫 src/ 下全部 .vue 与 .ts 源码,找没经 tipText() / rawTip() 的悬停说明(每个文件一条用例)。
// 规则(违反即失败,报错里写明改法):
//   R1 .vue 模板里不得有非空的静态 title="…";
//   R2 每个 :title / v-bind:title 的表达式必须含 tipText( 或 rawTip(;
//   R3 说明类 prop(tip / tips / close-tip / open-tip)不得写成静态字符串,必须 `:` 绑定 Bi;
//   R4 `.title =` 赋值与 setAttribute('title', …) 的右边必须含 tipText( 或 rawTip(;
//   R5 bi( 的参数不得是字面空串(没有说明时用 null);
//   R6 rawTip( 的参数不得是字符串字面量或模板字面量(固定句子写成 bi(en, zh);纯数据的拼接放进具名函数或变量再传)。
// ECharts 悬停框里的说明句子扫不出来,由各自的测试切到 zh 断言(如 render.compare-layer、render.feedback-strip)。
import { readFileSync } from 'node:fs'
import { relative } from 'node:path'
import { describe, expect, it } from 'vitest'
import { FIX, ROOT, SRC, violations, walk } from './tipCoverage'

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

  const files = walk(SRC)
  it.each(files.map(f => [relative(ROOT, f), f]))('%s', (_rel, f) => {
    const v = violations(f, readFileSync(f, 'utf8'))
    expect(v, `${FIX}\n${v.join('\n')}`).toEqual([])
  })
})
