/**
 * `rename` 按钮各处共用的悬停两版:名字加定义的那一块(./FeatureNameDef.vue)的 `rename` 与它点不了时的原因;侧栏 feedback 页
 * 特征组组头的 `rename`(./FeedbackPage.vue)同用 RENAME_TIP 与同名的有几条时的原因。改名确认(./FeatureRename.vue)里的
 * 悬停在它自己那里。
 */
import { bi } from '../i18n/tipText'

/** `rename`:改的是这个特征在各处的名字(规格 `.scratch/feature-edit-complete/spec.md` D10:和框面板的 ⇄ 分得开) */
export const RENAME_TIP = bi('rename: change the 特征名 of this 特征 everywhere: its boxes and attributes on every chart, and '
  + 'the 主动引用 of it in feedback, samples and pattern 定义, change together; shows the counts first and asks; can be undone',
'rename：在各处改这个特征的特征名：所有图上它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字一起换；'
  + '先报处数再确认；可撤')
/** `rename`,对着还没有特征记录的说法(草稿里刚标、还没存;D6) */
export const RENAME_UNRECORDED_TIP = bi('rename: no 特征 has these words yet (marked in an open draft, not saved): only these '
  + 'words in the open drafts change; no 特征 is made, and there is no undo. If you are writing its 定义 here, the 定义 is '
  + 'saved first, which makes the 特征, and that 特征 is renamed',
'rename：还没有叫这几个字的特征（在开着的草稿里刚标、还没存）：只换开着的草稿里的这几处字，不建特征，也没有 undo。'
  + '正在这里写它的定义时，定义先存下、建出这个特征，改的是这个特征')
/** `rename` 点不了:同名的特征有几条(两台机器各建了一条) */
export const RENAME_TWO_TIP = bi('rename: off — more than one 特征 has this name; rename one of them on the features page',
                                 'rename：点不了——叫这个名字的特征不止一个；到 features 页给其中一个改名')
/** `rename` 点不了:早先存下、却没建上特征记录的主动引用(D6b) */
export const RENAME_STORED_TIP = bi('rename: off — these words are marked in a saved record, but no 特征 was made for them; '
  + 'save that record once more to make the 特征, then rename it',
'rename：点不了——存下的记录里标着这几个字，却还没建出特征；把那条记录再存一次、建出特征后再改名')
/** `rename` 点不了:开着的草稿里已经没有标着这几个字、又没接上特征的地方 */
export const RENAME_ABSENT_TIP = bi('rename: off — no open draft has these words marked without a 特征',
                                    'rename：点不了——开着的草稿里没有标着这几个字、又没接上特征的地方')
