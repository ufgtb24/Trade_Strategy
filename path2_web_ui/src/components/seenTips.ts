/**
 * 「看得见已有的」(规格 `.scratch/feature-unification/spec.md` 第 7 节,D6)各处共用的悬停两版:原话编辑器的提示列表、
 * 选中要标的字时工具行下面的那几条(只是信息)用 SEEN_KIND_TIP;给框起名、加属性时(点它就是用它)用 NAMING_KIND_TIP;
 * 特征名的定义写在 defTip(起名的候选按钮同样用它)。右边两个数的悬停在 SeenCounts.vue。
 */
import { bi, type Bi } from '../i18n/tipText'
import type { HintItem } from '../annotate/hints'

/** 看得见已有的那一条为什么列出来:same_name 同名、contained 名字被包含 */
export type SeenKind = NonNullable<HintItem['seen']>

export const SEEN_KIND_TIP: Record<SeenKind, Bi> = {
  same_name: bi('same_name: a 特征 with this very name already exists, so these words already are a 引用 of it (same name, '
    + 'same 特征); marking them makes a 主动引用 of it, not a new 特征. Shown so you see it; not put in',
  'same_name：已经有叫这个名字的特征，这几个字就是引用它（同名就是同一个特征）；标成特征也是标成它，不会另起一个。'
    + '只让你看见，不插入'),
  contained: bi('contained: these words contain the name of this existing 特征. Words with a longer name are a different '
    + '特征; to say this one, write its name on its own. Shown so you see it; not put in',
  'contained：这几个字里含着这个已有特征的名字。名字不同就是另一个特征；要说的就是它，就单独写它的名字。只让你看见，不插入'),
}

export const NAMING_KIND_TIP: Record<SeenKind, Bi> = {
  same_name: bi('same_name: a 特征 with this very name already exists; using this name uses it (same name, same 特征)',
                'same_name：已经有叫这个名字的特征；用这个名字就是用它（同名就是同一个特征）'),
  contained: bi('contained: the name you typed contains the name of this existing 特征. A different name is a different 特征',
                'contained：你敲的名字里含着这个已有特征的名字。名字不同就是另一个特征'),
}

/** 一个特征的定义原文(用户的字,两版原样);没有写一句 */
export const defTip = (def: string | null | undefined): Bi =>
  (def?.trim() ? bi(`definition: ${def}`, `definition：${def}`) : bi('no 定义 yet', '还没有定义'))
