/**
 * 标注工具的毛病:每件轮到谁动、去哪个窗口(后端 GET /repairs,形状见后端 path2_web/annotation/fix_jump.py 的 page)。维修看板
 * (components/RepairBoard.vue)和标注页头的 needs you N(components/RepairsNav.vue)读同一份,件数不会两样。归哪一组、写什么话由后端定,
 * 这里只有形状、页头用的词和几个小算法。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'

/** 轮到谁动:yours 等他 / going 不用他管 / held 他说了才修 / landed 今天换上的 */
export type RepairGroupKey = 'yours' | 'going' | 'held' | 'landed'

/** 去哪个窗口。how:jump 去得成 / tab 去得成,到了要他自己点标签 / closed 没开着 / elsewhere 在另一台机器上 / unknown 查不到窗口 */
export interface Seat {
  /** 对话编号;没开着的客服、另一台机器上的为 null */
  session: string | null
  /** 那个窗口现在的名字 */
  name: string
  how: 'jump' | 'tab' | 'closed' | 'elsewhere' | 'unknown'
  /** 要他做的一句;不用他做什么为 null */
  say: Bi | null
  /** 给他粘贴的一行 */
  paste: string | null
}

export interface RepairRow {
  /** 状态(后端 fix_window.py 的 PLACES);word 是看板上的叫法 */
  kind: string
  /** 短编号,看板上写成 #63;从记下到修好不变,他照着跟会话说「修 63」 */
  no: number
  word: string
  /** 哪件事;quote 是它原来说的事(text 就是它的为 null) */
  text: string
  quote: string | null
  /** 哪天记下的(这台电脑的日子,如 12-23;不是今年的带年份) */
  noted: string
  /** 为什么停在这一步 */
  why: string
  /** 没有要去的(在另一台修、换上了)为 null */
  to: Seat | null
  /** 维修窗口给他看这件时的正文(改了什么、现在怎样、图的链接),点开那一行显示;没给他看过、又在改的为 null */
  shown: string | null
}

/** 本机发图小服务的链接(~/.claude/bin/imglink.py):只有它当图显示,别处的地址照字写,看板不替谁去取外面的东西 */
const IMAGE = /(https?:\/\/(?:127\.0\.0\.1|localhost)(?::\d+)?\/\S+?\.(?:png|jpe?g|gif|webp))/i
/** 正文拆成一段字、一张图…,照原来的先后;字里的换行留着 */
export const shownParts = (text: string): { text?: string; image?: string }[] =>
  text.split(IMAGE).map((x, i) => (i % 2 ? { image: x } : { text: x.replace(/^\n+|\s+$/g, '') })).filter(p => p.image || p.text)

export interface RepairGroup { group: RepairGroupKey; name: string; rows: RepairRow[] }

/** GET /repairs 的整份;problems 是读不出的毛病记录,不在哪一组里 */
export interface RepairsRead { groups: RepairGroup[]; problems: string[] }

/** 等他的几种在页头单子里写的词和悬停。不用 look、answer:和流程的步名同字,会读成去看图、去 questions 页答题。 */
export const YOURS_WORD: Record<string, { word: string; tip: Bi }> = {
  review: { word: 'review', tip: bi('review: it is changed; look at the screenshots there and say "ok" if they are right. It goes in only after that',
                                    'review：改好了，到那边看截图，看着对就回「好」，它才换上') },
  decide: { word: 'decide', tip: bi('decide: there is more than one way to change it; say there which one you want',
                                    'decide：有不止一种改法，到那边说要哪种') },
  dialog: { word: 'dialog', tip: bi('dialog: a dialog is open in that window; it goes on only after you click through it',
                                    'dialog：那个窗口弹着一个框，你点完它才接着做') },
  big_asks: { word: 'decide', tip: bi('decide: the big one stopped half way and has something for you to decide',
                                      'decide：那件大的做到一半，有事等你定') },
  reply: { word: 'reply', tip: bi('reply: that session is waiting for a word from you', 'reply：那个对话在等你回一句') },
  stalled: { word: 'stalled', tip: bi('stalled: you said to fix it, but nobody is on it now; say so in 「客服」',
                                      'stalled：你说过要修，现在却没有人在做，去「客服」说一声') },
}
/** 还没更新的页面遇到新的状态:照后端的叫法写 */
export const yoursWord = (r: RepairRow): { word: string; tip: Bi } =>
  YOURS_WORD[r.kind] ?? { word: r.word, tip: bi('the board says what it is waiting for', '在等什么，看板上写着') }

/** 维修看板那一页;各处都开在同一个标签页里(BOARD_TAB) */
export const BOARD_URL = '/board.html'
export const BOARD_TAB = 'path2_repair_board'
/** 从页头 needs you 过来的带着它:等他看图的几行一打开就展开着 */
export const LOOK_HASH = '#look'
/** 等他看图、看板上有得看的(维修窗口存了正文的) */
export const toLook = (rows: readonly RepairRow[]): RepairRow[] => rows.filter(r => r.kind === 'review' && r.shown)

export const rowsOf = (groups: readonly RepairGroup[], key: RepairGroupKey): RepairRow[] =>
  groups.find(g => g.group === key)?.rows ?? []

/** 这几件牵涉的窗口,一个窗口一项:只有一个时页头点了直接去 */
export function seatsOf(rows: readonly RepairRow[]): Seat[] {
  const out = new Map<string, Seat>()
  for (const { to } of rows) if (to) out.set(to.session ?? `${to.how} ${to.name}`, to)
  return [...out.values()]
}

/** 点之前就知道去不成的,不用问后端,直接写怎么办 */
export const canGo = (s: Seat): boolean => s.session !== null && (s.how === 'jump' || s.how === 'tab')

/** 点了去,后端说看板上已经没有哪一件在它那里(同时重取,单子随即换成新的) */
export const MOVED_ON = bi('not switched: this one has just changed; the list below is up to date', '没切过去：这一件刚变了，下面已经是新的')
/** 问后端没问成的缘由:它答了的照它说的写(后端的报错,只有一版),没应答的(why 为 null)写没应答 */
export const whyFailed = (why: string | null): Bi =>
  bi(why ?? 'the backend of the annotation tool did not answer', why ?? '标注工具的后端没应答')
/** 点了去,没问成后端 */
export const notReached = (why: string | null): Bi => biJoin([bi('not switched: ', '没切过去：'), whyFailed(why)])
