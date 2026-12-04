/**
 * 悬停说明的中英两版(顶栏 `tip: en | zh` 切换)。只管悬停说明这一类文字:按钮、字段名、表头、占位提示等别的界面文字不随之改变。
 *
 * - 固定说明写成 `bi(en, zh)`,一路以 Bi 传到显示那一刻才 `tipText()` 取当前语言:模板、computed 读 tipLang 自然响应;
 *   ECharts 的 formatter 在悬停时调、命令式的 el.title 在 mousemove 时赋值,也都拿到当前语言,切换后下一次悬停即生效。
 *   不要把取好语言的字符串缓存起来。没有说明时用 null,不要写 `bi('', '')`。
 * - 悬停里显示的是数据(用户写的字、日期、node 名、后端原样透传的报错)时用 `rawTip()` 标出来,两种语言一样。
 * - 数据外面套固定句子的,用带插值的 `bi(...)`,或 `biJoin` 把 Bi 与数据串拼起来。
 * - 语言记在 localStorage(这是设置,不是浏览记录),只在 setTipLang 改值时写;读到坏值、没有值都回落 en。
 * 自动检查见 tests/tip-text.coverage.spec.ts(模板里的 title、说明类 prop、命令式 title 都必须经 tipText / rawTip)。
 */
import { ref, type Ref } from 'vue'

export type TipLang = 'en' | 'zh'

/** 一条悬停说明的两版 */
export interface Bi { readonly en: string; readonly zh: string }

const STORAGE_KEY = 'path2_web_ui.tip_lang.v1'

function loadLang(): TipLang {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    return v === 'zh' ? 'zh' : 'en'
  } catch {
    return 'en'
  }
}

/** 当前悬停说明的语言(模块级,render/ 与 annotate/ 下的纯函数和 ECharts formatter 也读它);默认 en */
export const tipLang: Ref<TipLang> = ref(loadLang())

/** 用户切换语言:改值并记进 localStorage(写失败静默);值没变时什么都不做。 */
export function setTipLang(l: TipLang): void {
  if (tipLang.value === l) return
  tipLang.value = l
  try { localStorage.setItem(STORAGE_KEY, l) } catch { /* 存不了就只在这一页有效 */ }
}

/** 一条悬停说明的两版;任一版为空串即抛错(开发期错误:没有说明时用 null)。 */
export function bi(en: string, zh: string): Bi {
  if (!en || !zh) throw new Error(`bi(): both versions are required (en=${JSON.stringify(en)}, zh=${JSON.stringify(zh)})`)
  return { en, zh }
}

function isBi(x: unknown): x is Bi {
  return typeof x === 'object' && x !== null && typeof (x as Bi).en === 'string' && typeof (x as Bi).zh === 'string'
}

/** 取当前语言的那一版;null / undefined → ''。传进普通字符串即抛错:固定说明用 bi(en, zh),数据用 rawTip()。 */
export function tipText(b: Bi | null | undefined): string {
  if (b === null || b === undefined) return ''
  if (!isBi(b)) {
    throw new Error(`tipText() takes bi(en, zh), got ${JSON.stringify(b)}; for data use rawTip()`)
  }
  return tipLang.value === 'zh' ? b.zh : b.en
}

/** 标出「这是数据、不翻译」(用户写的字、后端原样透传的报错等);null / undefined → ''。 */
export function rawTip(s: string | null | undefined): string {
  return s ?? ''
}

/**
 * 把几段拼成一条说明:Bi 各取各的语言,string 是数据(两版相同),null 跳过;sep 同理(默认不加分隔)。
 * 拼出来两版都是空串时仍返回 { en: '', zh: '' }(调用方要「没有说明」时自己判空返回 null)。
 */
export function biJoin(parts: ReadonlyArray<Bi | string | null>, sep: Bi | string = ''): Bi {
  const kept = parts.filter((p): p is Bi | string => p !== null)
  const pick = (p: Bi | string, l: TipLang): string => (typeof p === 'string' ? p : p[l])
  return {
    en: kept.map(p => pick(p, 'en')).join(pick(sep, 'en')),
    zh: kept.map(p => pick(p, 'zh')).join(pick(sep, 'zh')),
  }
}
