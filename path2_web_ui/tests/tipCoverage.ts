// 悬停说明覆盖检查的扫描器(tests/tip-text.coverage.spec.ts 用):规则说明见那个文件的开头。
import { readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

export const ROOT = join(__dirname, '..')
export const SRC = join(ROOT, 'src')

export const FIX = '固定说明写成 bi(en, zh) 并在显示处 tipText(...);数据(用户写的字、日期、后端原样报错)用 rawTip(...)。'
  + '规矩见 .claude/rules/ui-tip-bilingual.md'

export function walk(dir: string): string[] {
  const out: string[] = []
  for (const name of readdirSync(dir)) {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) out.push(...walk(p))
    else if (/\.(vue|ts)$/.test(name) && !/\.d\.ts$/.test(name)) out.push(p)
  }
  return out.sort()
}

const lineOf = (text: string, idx: number): number => text.slice(0, idx).split('\n').length

/** 模板部分:第一个 <template 到最后一个 </template>(含嵌套的 <template v-if>);去掉 HTML 注释,保留换行以便报行号。 */
function templateOf(src: string): { text: string; offset: number } | null {
  const a = src.indexOf('<template')
  const b = src.lastIndexOf('</template>')
  if (a < 0 || b < a) return null
  const raw = src.slice(a, b)
  return { text: raw.replace(/<!--[\s\S]*?-->/g, m => m.replace(/[^\n]/g, ' ')), offset: a }
}

/** 脚本部分(.ts 整个文件;.vue 的 <script> 块):注释行(// 、/* 、* 开头)抹成空白,保留换行与列。 */
function scriptOf(path: string, src: string): string {
  let text = src
  if (path.endsWith('.vue')) {
    const t = templateOf(src)
    if (t) text = src.slice(0, t.offset) + src.slice(t.offset, t.offset + t.text.length).replace(/[^\n]/g, ' ')
      + src.slice(t.offset + t.text.length)
    text = text.replace(/<style[\s\S]*?<\/style>/g, m => m.replace(/[^\n]/g, ' '))
  }
  text = text.replace(/\/\*[\s\S]*?\*\//g, m => m.replace(/[^\n]/g, ' '))
  return text.split('\n').map(l => (/^\s*\/\//.test(l) ? '' : l)).join('\n')
}

const BOUND_OK = /\b(tipText|rawTip)\(/

/** 一个文件里的全部违规,每条 `行号 规则 片段` */
export function violations(path: string, src: string): string[] {
  const out: string[] = []
  const add = (line: number, rule: string, frag: string) =>
    out.push(`${line} ${rule} ${frag.replace(/\s+/g, ' ').slice(0, 140)}`)

  if (path.endsWith('.vue')) {
    const t = templateOf(src)
    if (t) {
      const base = lineOf(src, t.offset) - 1
      // R1:静态 title(前面不是 : . - 或字母,排除 :title、v-bind:title、data-title)
      for (const m of t.text.matchAll(/(?<![\w:.-])title\s*=\s*("([^"]*)"|'([^']*)')/g)) {
        if ((m[2] ?? m[3] ?? '').trim()) add(base + lineOf(t.text, m.index!), 'R1', m[0])
      }
      // R2:绑定的 title
      for (const m of t.text.matchAll(/(?<![\w.-])(?::|v-bind:)title\s*=\s*("([^"]*)"|'([^']*)')/g)) {
        if (!BOUND_OK.test(m[2] ?? m[3] ?? '')) add(base + lineOf(t.text, m.index!), 'R2', m[0])
      }
      // R3:说明类 prop 写成静态字符串
      for (const m of t.text.matchAll(/(?<![\w:.-])(tips?|close-tip|open-tip|closeTip|openTip)\s*=\s*["']/g)) {
        add(base + lineOf(t.text, m.index!), 'R3', m[0])
      }
    }
  }

  const s = scriptOf(path, src)
  // R4:命令式 title(`.title =`,不含 == / ===;setAttribute('title', …)):看到行尾
  for (const m of s.matchAll(/\.title\s*=(?!=)([^\n]*)|setAttribute\(\s*['"]title['"]\s*,([^\n]*)/g)) {
    if (!BOUND_OK.test(m[1] ?? m[2] ?? '')) add(lineOf(s, m.index!), 'R4', m[0])
  }
  // R5:bi( 的字面空串参数
  for (const m of s.matchAll(/\bbi\(\s*(['"`])\1\s*,|\bbi\([^()]*?,\s*(['"`])\2\s*\)/g)) {
    add(lineOf(s, m.index!), 'R5', m[0])
  }
  // R6:rawTip( 的参数是字面量
  for (const m of s.matchAll(/\brawTip\(\s*['"`]/g)) add(lineOf(s, m.index!), 'R6', m[0])
  return out
}

