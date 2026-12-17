// 悬停说明覆盖检查的扫描器(tests/tip-text.coverage.spec.ts 用):规则说明见那个文件的开头。
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

export const ROOT = join(__dirname, '..')
export const SRC = join(ROOT, 'src')
const REPO = join(ROOT, '..')

export const FIX = '固定说明写成 bi(en, zh) 并在显示处 tipText(...);数据(用户写的字、日期、后端原样报错)用 rawTip(...)。'
  + '中文版里的术语写词表第一名称(R7),标点用全角(R8)。规矩见 .claude/rules/ui-tip-bilingual.md'

// ─── R7 用的术语对照:从两份词表的词头机械取出 ───
// 词头 `**名1 / 名2 / …**：`,第一个是规范名;顿号并列的词头(`upheld、cleared、unjudged / 还算、不算、还没评`)按位置一一对应。
// 只收「第一名称是英文、别名含中文」的:中文版里写了中文别名,按翻译规则 1 应写英文第一名称。
const GLOSSARIES = ['path2/GLOSSARY.md', 'path2_web/GLOSSARY.md']

/** 不收的别名:同时是普通词,正常的说明里会照普通意思写,收了误报多 */
const NOT_TERMS = new Set([
  '突破',   // bo;「第一次突破它」是普通动词
  '峰',     // pk;单字,会命中「峰值」「高峰」
  '问题',   // issue;「没问题」是普通说法
  '还算',   // upheld;普通说法,且 upheld 的说明本身用它解释
  '不算',   // cleared;「这几个字在这里不算」等普通说法很多
  '不像',   // off_pattern;「不像以前那样」是普通说法
  '认可',   // agree;是「默认可见」的子串,普通意思「同意」也常用
])

/** 词表里没有、回顾里犯过的:不在任何词头里,机械取不到 */
const EXTRA_TERMS: ReadonlyArray<[string, string, string]> = [
  ['节点', 'node', 'node 的词头里没有「节点」,手补这一条'],
]

export interface TermHit { first: string; where: string }

/** 别名 → 第一名称与出处;长的别名排前(「正样本日」先于「正样本」先于「样本」) */
export function loadTerms(): Array<[string, TermHit]> {
  const out = new Map<string, TermHit>()
  const ident = /^[A-Za-z][A-Za-z0-9_ ]*$/
  const han = /[\u4e00-\u9fff]/
  for (const g of GLOSSARIES) {
    readFileSync(join(REPO, g), 'utf8').split('\n').forEach((line, i) => {
      const m = /^\*\*(.+?)\*\*[：:]/.exec(line)
      if (!m) return
      const groups = m[1].split(' / ').map(x => x.split('、').map(y => y.trim()))
      const firsts = groups[0]
      for (const grp of groups.slice(1)) {
        if (grp.length !== firsts.length) continue
        grp.forEach((alias, k) => {
          if (ident.test(firsts[k]) && han.test(alias) && !NOT_TERMS.has(alias)) {
            out.set(alias, { first: firsts[k], where: `${g}:${i + 1}` })
          }
        })
      }
    })
  }
  for (const [alias, first, why] of EXTRA_TERMS) out.set(alias, { first, where: why })
  return [...out.entries()].sort((a, b) => b[0].length - a[0].length)
}

const TERMS = loadTerms()

// ─── 取 bi(en, zh) 的中文版:两个参数都是字符串字面量(可用 + 连接)才取得到;嵌套模板字面量的取不到,跳过 ───
const LIT = String.raw`(?:'(?:\\.|[^\\'\n])*'|"(?:\\.|[^\\"\n])*"|` + '`' + String.raw`(?:\\.|[^\\` + '`' + String.raw`])*` + '`)'
const ARG = String.raw`${LIT}(?:\s*\+\s*${LIT})*`
const BI_CALL = new RegExp(String.raw`\bbi\(\s*(${ARG})\s*,\s*(${ARG})\s*,?\s*\)`, 'g')
const LIT_ONE = new RegExp(LIT, 'g')

/** 一个参数里各段字面量的内容连起来;模板插值 ${…} 换成 X(它是数据,不查) */
function litText(arg: string): string {
  return [...arg.matchAll(LIT_ONE)].map(m => m[0].slice(1, -1)).join('').replace(/\$\{[^}]*\}/g, 'X')
}

const CJK = /[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]/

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
export function violations(path: string, src: string, terms: Array<[string, TermHit]> = TERMS): string[] {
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
  // R7、R8 查 bi(en, zh) 的中文版
  for (const m of s.matchAll(BI_CALL)) {
    const line = lineOf(s, m.index!)
    const zh = litText(m[2])
    // R7:词表词条的中文别名,应写第一名称(英文)
    let rest = zh
    for (const [alias, t] of terms) {
      if (!rest.includes(alias)) continue
      add(line, 'R7', `「${alias}」应写 ${t.first}(${t.where}):${zh}`)
      rest = rest.split(alias).join('\0'.repeat(alias.length))
    }
    // R8:半角 , . : ; ? ! ( ) 挨着中文(紧挨,或隔一个空格后是中文);前面是 + 的是按键名(Shift+,),不算
    for (let i = 0; i < zh.length; i++) {
      if (!',.:;?!()'.includes(zh[i]) || zh[i - 1] === '+') continue
      const prev = zh[i - 1] ?? '', next = zh[i + 1] ?? '', next2 = zh[i + 2] ?? ''
      if (CJK.test(prev) || CJK.test(next) || (next === ' ' && CJK.test(next2))) {
        add(line, 'R8', `半角「${zh[i]}」应写全角:…${zh.slice(Math.max(0, i - 12), i + 12)}…`)
      }
    }
  }
  return out
}

