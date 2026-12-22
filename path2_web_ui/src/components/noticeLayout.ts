/**
 * 页头通知区的分类、合并与撤销那一行的截短(纯函数;画法与开关见 NoticeArea.vue)。
 *
 * 九种提示按「要不要用户动手」分四类:
 * - rejected(被拒,最急):save rejected。加粗框的小块,一出来自己展开原因的下拉;小块留到点 ok;
 * - status(一直成立的状态):标注读不到(annotations)、数据指纹不符(data_fingerprint)。小块,不带 ok、没有下拉,
 *   悬停写原因,条件消失自己走;
 * - list(看一眼点掉的清单):conflict、same_name、url。小块只写种类和条数,点开是下拉,明细和 ok 在里面;
 * - undo(撤销那一行):deleted、to text(连同 rename、to current)、merge 三种「最近一次」,同一时刻至多一种。
 *   摊开一行,固定在通知区最右、tip 左边;永远不收进下拉、也不自己消失。
 * 另有三种小块不在这九种里:page(页面载入以后前端文件又换过新的,page outdated,归 status:刷新就没了);扫描块的 dormant_drafts(休眠的 Working Copy 草稿,下拉里逐个 restore / discard,
 * 归 list);other(别的 pattern 有轮在走,不在第 1 步:other <名字> <步名> ▾,名字是用户起的、浅灰底;不止一个时写
 * 名字排在最前的那个,下拉里全列、写「切到它才看得到它的全貌」;点它不切 pattern,只开下拉),自成一类,只在标注块。
 *
 * 宽度不够时依次压(fitNotices 的 level,0 起):
 * 1. 小块(被拒、状态、清单、other)合成一个 notices N ▾(N 是合进去的块数),下拉里全列;被拒那块在里面时,
 *    合成的这块照样自己展开(autoOpen)。撤销那一行永远不进合并块;
 * 2. 撤销那一行截短说明:先截名字(names short,再 hidden,连同处数这类说明一起收进悬停),最后连种类词也收进
 *    悬停(kindShown false);undo、ok 永远露在外面,位置不变。
 * 页头高度只看宽度、不看来了几条通知:压到哪一步由页头实测的宽度定(NoticeArea.vue),这里只给每一步长什么样。
 */
import { bi, type Bi } from '../i18n/tipText'

/** 通知区里的一种小块(撤销那一行不是小块) */
export type ChipKind = 'save' | 'page' | 'annotations' | 'fingerprint' | 'conflict' | 'same_name' | 'url' | 'other'
  | 'dormant_drafts'
/** 九种提示,外加 page、dormant_drafts、other 三种小块 */
export type NoticeKind = ChipKind | 'deleted' | 'to_text' | 'merge'
export type NoticeClass = 'rejected' | 'status' | 'list' | 'other' | 'undo'

/** 每种提示落在哪一类 */
export const NOTICE_CLASS: Readonly<Record<NoticeKind, NoticeClass>> = {
  save: 'rejected',
  page: 'status',
  annotations: 'status',
  fingerprint: 'status',
  conflict: 'list',
  same_name: 'list',
  url: 'list',
  dormant_drafts: 'list',
  other: 'other',
  deleted: 'undo',
  to_text: 'undo',
  merge: 'undo',
}

/** 小块从左到右的先后:被拒最前,其次状态、清单、other(撤销那一行另在最右) */
const CHIP_ORDER: readonly ChipKind[] = ['save', 'page', 'annotations', 'fingerprint', 'conflict', 'same_name', 'url',
  'dormant_drafts', 'other']

export interface NoticeChip {
  kind: ChipKind
  /** 小块上写的数:被拒的原因数、清单的条数;状态小块不写数,为 null */
  count: number | null
  /** 状态小块写的取值(page outdated,annotations unavailable / load_failed,data_fingerprint mismatched),other 写的步名;
   *  别的为 undefined */
  value?: string
  /** 用户起的名字(other 写的 pattern 名,浅灰底);别的为 undefined */
  name?: string
}

/** 小块上的种类词(程序固定文字) */
const CHIP_KEY: Readonly<Record<ChipKind, string>> = {
  save: 'save rejected', page: 'page', annotations: 'annotations', fingerprint: 'data_fingerprint', conflict: 'conflict',
  same_name: 'same_name', url: 'url', other: 'other', dormant_drafts: 'dormant_drafts',
}

/** 有没有下拉:状态小块没有(只有悬停),其余都有 */
export function hasDropdown(kind: ChipKind): boolean {
  return NOTICE_CLASS[kind] !== 'status'
}

/** 会不会自己展开:只有被拒 */
export function autoOpens(kind: ChipKind): boolean {
  return NOTICE_CLASS[kind] === 'rejected'
}

/** 小块上的字拆成三段:种类词、用户起的名字(画成浅灰底;没有为 null)、其余(条数、取值或步名;有下拉且 caret 时
 *  末尾带 ▾)。三段之间各空一格。 */
export function chipPieces(c: NoticeChip, caret: boolean): { key: string; name: string | null; rest: string } {
  const rest: string[] = []
  if (c.value !== undefined) rest.push(c.value)
  else if (c.count !== null) rest.push(String(c.count))
  if (caret && hasDropdown(c.kind)) rest.push('▾')
  return { key: CHIP_KEY[c.kind], name: c.name ?? null, rest: rest.join(' ') }
}

/** 三段连成一行纯文字(空的段不写) */
function joinPieces(p: { key: string; name: string | null; rest: string }): string {
  return [p.key, p.name, p.rest].filter(x => x).join(' ')
}

/** 一种通知的头一行:种类词,后面是名字、条数或取值(合成的 notices N 下拉里每一节的头一行) */
export function chipHead(c: NoticeChip): string {
  return joinPieces(chipPieces(c, false))
}

/** 小块上的字:头一行的字,有下拉的末尾带 ▾ */
export function chipLabel(c: NoticeChip): string {
  return joinPieces(chipPieces(c, true))
}

/** 按类排好先后 */
function sortChips(chips: readonly NoticeChip[]): NoticeChip[] {
  return [...chips].sort((a, b) => CHIP_ORDER.indexOf(a.kind) - CHIP_ORDER.indexOf(b.kind))
}

/** 眼下有哪些通知(从各 store 读出的数,NoticeArea.vue 填) */
export interface NoticeSnapshot {
  /** 在扫描块:只显示扫描的通知(dormant_drafts);标注的通知不显示,切回标注块还在 */
  scanBlock: boolean
  /** 被拒的原因数;没有被拒为 null */
  saveReasons: number | null
  /** 页面载入以后前端文件又换过新的(stores/progress.ts 的 pageOutdated) */
  pageOutdated: boolean
  /** 标注读不到时的状态 */
  annotations: 'unavailable' | 'load_failed' | null
  fingerprintMismatch: boolean
  conflicts: number
  /** same_name 的特征数;没有或看过为 null */
  sameName: number | null
  /** 直达链接没跟成 */
  url: boolean
  dormantDrafts: number
  /** 别的 pattern 有轮在走时,小块上写的那个(名字排在最前的)与它走到的那一步的步名;没有为 null */
  otherRound: { pattern: string; stepName: string } | null
}

/** 这一块(标注 / 扫描)此刻要摆的小块,按先后排好。撤销那一行另由组件摆在最右(只在标注块)。 */
export function noticeChips(s: NoticeSnapshot): NoticeChip[] {
  if (s.scanBlock) return s.dormantDrafts ? [{ kind: 'dormant_drafts', count: s.dormantDrafts }] : []
  const out: NoticeChip[] = []
  if (s.saveReasons !== null) out.push({ kind: 'save', count: s.saveReasons })
  if (s.pageOutdated) out.push({ kind: 'page', count: null, value: 'outdated' })
  if (s.annotations) out.push({ kind: 'annotations', count: null, value: s.annotations })
  if (s.fingerprintMismatch) out.push({ kind: 'fingerprint', count: null, value: 'mismatched' })
  if (s.conflicts) out.push({ kind: 'conflict', count: s.conflicts })
  if (s.sameName !== null) out.push({ kind: 'same_name', count: s.sameName })
  if (s.url) out.push({ kind: 'url', count: 1 })
  if (s.otherRound) out.push({ kind: 'other', count: null, name: s.otherRound.pattern, value: s.otherRound.stepName })
  return sortChips(out)
}

/** 撤销那一行这一步露出哪几段;undo、ok 不在其中,永远露着 */
export interface UndoParts {
  /** 名字(特征名、样本、框的起止这类):全写、截短成省略号、收进悬停 */
  names: 'full' | 'short' | 'hidden'
  /** 名字之外的说明(places n、+2 boxes、box×n · attr×n、auto_match、annotated cut kept 等)露不露 */
  detailsShown: boolean
  /** 种类词(deleted、rename、to text、to current、merge,以及 deleted 后面删的是什么)露不露 */
  kindShown: boolean
}

/** 撤销那一行有几处收进了悬停:有就要把整行说明写进悬停 */
export function undoTruncated(p: UndoParts): boolean {
  return p.names !== 'full' || !p.detailsShown || !p.kindShown
}

/** 合成的那一块 */
export interface MergedChip {
  /** 合进去的小块(按先后),下拉里全列;块数就是它的长度 */
  chips: NoticeChip[]
  /** 被拒那块在里面:合成的这块照样自己展开 */
  autoOpen: boolean
}

export interface NoticeFit {
  /** 合成的那一块;没合并(或没有小块)时为 null,小块各自一块 */
  merged: MergedChip | null
  undo: UndoParts
}

/** 压法一共几步(level 取 0 … FIT_LEVELS - 1;0 是不压) */
export const FIT_LEVELS = 5
/** 从这一步起小块合成 notices N */
export const MERGE_LEVEL = 1

const UNDO_BY_LEVEL: readonly UndoParts[] = [
  { names: 'full', detailsShown: true, kindShown: true },     // 0 不压
  { names: 'full', detailsShown: true, kindShown: true },     // 1 只合并小块
  { names: 'short', detailsShown: true, kindShown: true },    // 2 名字截短
  { names: 'hidden', detailsShown: false, kindShown: true },  // 3 名字与说明收进悬停
  { names: 'hidden', detailsShown: false, kindShown: false }, // 4 种类词也收进悬停,只剩 undo ok
]

/** 撤销那一行在第 level 步露出哪几段 */
export function undoParts(level: number): UndoParts {
  return UNDO_BY_LEVEL[clampLevel(level)]
}

function clampLevel(level: number): number {
  return Math.max(0, Math.min(FIT_LEVELS - 1, Math.floor(level)))
}

/** 第 level 步的样子:MERGE_LEVEL 起小块合成 notices N,再往后截撤销那一行(见模块说明)。 */
export function fitNotices(chips: readonly NoticeChip[], level: number): NoticeFit {
  const lv = clampLevel(level)
  const undo = undoParts(lv)
  if (lv < MERGE_LEVEL || !chips.length) return { merged: null, undo }
  const sorted = sortChips(chips)
  return { merged: { chips: sorted, autoOpen: sorted.some(c => autoOpens(c.kind)) }, undo }
}

/** notices N ▾ 的字 */
export function mergedLabel(m: MergedChip): string {
  return `notices ${m.chips.length} ▾`
}

/** notices N ▾ 的悬停 */
export function mergedTip(m: MergedChip): Bi {
  const kinds = m.chips.map(c => CHIP_KEY[c.kind]).join(', ')
  const n = m.chips.length
  return bi(`notices: ${n} folded together because the page header is too narrow (${kinds}); click to list them`,
            `notices：页头放不下，${n} 块合在一起（${kinds}）；点开全列出来`)
}
