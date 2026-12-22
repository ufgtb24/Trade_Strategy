/**
 * 页头流程导航与流程面板的纯函数:当前 pattern 第几轮、现在是两轮之间还是一轮走到哪一步、该谁、还有几道题没答、记下几条工具毛病、
 * 几条在等他看图或等他定,面板里
 * 每一步的完整说明与这一轮(或上一轮)的数,以及别的 pattern 有轮在走时通知区那一块要说的。不碰网络和界面;状态在
 * stores/progress.ts,界面在 components/FlowNav.vue、components/FlowPanel.vue。
 *
 * 用户眼里一轮是三步(步名照词表命名规则统一用动词,该谁由 you / skill 说):
 *   ask 出题中(skill)→ answer 答题(you)→ revise 改版中(skill)。
 * 两轮之间是 look 看图(you):它不是一轮里的步(没有轮在走;后面几步里照样能看图),和三步分开显示。记录里的编号 look 是
 * 第 1 步、ask / answer / revise 是第 2～4 步(StepNo,同后端);给用户看的只写名字,不写第几步。
 * 第几步由后端 GET /progress 只读投影(后端 path2_web/annotation/round_step.py:会话记了开轮就进第 2 步,记了「出题完」
 * 进第 3 步、记了「答题完」进第 4 步,交还回到第 1 步);后端没列的 pattern、没选 pattern,都是第 1 步。
 * 第 2 步开头会话曾把待合的工具修改说给他、等他回「好」(后台修停用后没有命令再写这个记号):这段时间后端带 waiting(会话记下的、在等他回话的那份
 * 说明),仍是第 2 步 ask,该谁换成 you,悬停与面板那一行换成该他在会话里回话(WAITING_TEXT);他回了话、会话往下走,
 * 回到该 skill。
 *
 * - 第几轮(round N):后端的 ordinal(旧流程走完的轮一起数;停在 look 时是即将开的那一轮)。后端没列的 pattern、没选
 *   pattern 一轮都没走过,按 1;列了却不带 ordinal(还没更新的后端)不显示。
 * - 导航只说当前 pattern(页头下拉里那个)。别的 pattern 有轮在走(不在第 1 步)时由通知区的 other 一块说
 *   (otherRounds),导航不改说别的 pattern:换 pattern 会改新放的 sample 归谁,长度也就固定。
 * - 没答的题数照答题那一块(questions 页)同一个判法(annotate/questions.ts 的 openQuestions),只数当前 pattern 的。
 * - 记下、还没处理的工具毛病几条(页面上写 tool_noted)取 /progress 顶层 fixes.fixing,是哪几条取 fix_items.fixing,列在面板的 tool_noted 节
 *   (FixItem);在维修窗口里等他看图、等他定的几条(tool_needs_you,排在它前面)取 fixes.waiting 与 fix_items.waiting,列在
 *   tool_needs_you 节。两个数不重叠,导航上为 0 都不显示,后端没带也当 0。数不出、读不出的毛病记录(fixes_problems)不显示。
 * - 每一步的悬停只一句:步名、该谁、做什么,点一下看完整说明;当前一步的悬停末尾接上后端报的读不出的记录、不止一轮
 *   开着。完整说明(做什么、做完怎么告诉会话,STEP_TEXT、WAITING_TEXT)与几种别的做法(OTHER_WAYS)在流程面板的
 *   steps 节。
 * - 面板 numbers 节的数(flowNumbers)与 changed 的悬停(changedTip),见各自的说明。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'
import type { Question } from './questions'

export type StepNo = 1 | 2 | 3 | 4
export type StepName = 'look' | 'ask' | 'answer' | 'revise'
export type StepWho = 'you' | 'skill'

/** 后端 GET /progress 里一个 pattern 的那一项(形状见后端 api.py 的 progress_read)。 */
export interface PatternProgress {
  step: StepNo
  round: string | null
  last: 'asked' | 'answered' | 'revised' | null
  /** 在等他回话的那份工具修改说明(第 2 步里该他);不在等为 null。旧后端没有这个字段,按不在等算。 */
  waiting?: string | null
  /** 第几轮(从 1 数,旧流程走完的轮也算;停在第 1 步时是即将开的那一轮)。旧后端没有这个字段,不显示。 */
  ordinal?: number
  /** 流程面板里的数说的是哪一轮:有开着的轮就是它,没有是最后一个 round 文件,一个都没有为 null。旧后端没有,按 null。 */
  numbers_round?: string | null
  /** numbers_round 是第几轮(数法同 ordinal) */
  numbers_ordinal?: number | null
  /** numbers_round 那一轮改了几处(交还时存下的;还没交还、交还时没存的为 null) */
  changed?: number | null
  problems: string[]
  problems_bi: Bi[]
}

/** 每一步的名字与该谁。 */
export const STEPS: Record<StepNo, { name: StepName; who: StepWho }> = {
  1: { name: 'look', who: 'you' },
  2: { name: 'ask', who: 'skill' },
  3: { name: 'answer', who: 'you' },
  4: { name: 'revise', who: 'skill' },
}

/** 流程面板 steps 节一行的说明(完整说明在面板里,导航上每步的悬停只留一句 STEP_BRIEF):does 做什么,done 做完怎么
 *  告诉会话(连同「这时你照常看图」)。does 分几段时,段与段之间是跳到 questions 页的按钮(只有 answer 那步分两段)。 */
export interface StepText {
  does: readonly Bi[]
  done: Bi
}

/** 每一步做什么、做完怎么告诉会话(面板 steps 节)。 */
export const STEP_TEXT: Record<StepNo, StepText> = {
  1: { does: [bi('look at the new version of the app on the charts; questions still waiting can be answered any time on '
                 + 'the questions page; marking the charts is optional: see "At any time" below.',
                 '在图上看 app 的新一版；还摆着的题随时能在 questions 页答；在图上标是可选的，见下面「任何时候都能做」。')],
       done: bi('to start the next round, say so in the session (e.g. "new round")',
                '想开下一轮，在会话里说一句（如「新一轮」）') },
  2: { does: [bi('annotation-round is asking — it writes down what you said in the session, freezes the round, reads '
                 + 'everything in, picks charts and puts the questions on the questions page.',
                 'annotation-round 在出题——记下你在会话里说的话、定格、读齐、挑图、把题摆到 questions 页。')],
       done: bi('it says in the session how many questions there are and about how long they take. Meanwhile you can '
                + 'look at the charts as usual',
                '它在会话里说一共几道、大约多久。这时你照常看图') },
  3: { does: [bi('answer the questions on the ', '在 '),
              bi(' page; how many you answer is up to you.', ' 页答题，答多少你定。')],
       done: bi('say "done" in the session, or "revise now" if you answered only part of them',
                '在会话里说一句「答完了」；只答了一部分也可以说「先改吧」') },
  4: { does: [bi('annotation-round is revising — it changes the app by the questions you answered and the changes you '
                 + 'marked yourself before the round started, then hands back in a few lines in the session.',
                 'annotation-round 在改版——照你答了的题和开轮前你自己标的改动改 app，然后在会话里用几句话交还。')],
       done: bi('back to look; refresh the page to see the new version. Meanwhile you can look at the charts as usual; '
                + 'questions not answered yet can still be answered and are used in the next round',
                '回到 look，刷新页面看新一版。这时你照常看图；没答的题照样能答，下一轮拿去改') },
}

/** 第 2 步里等他对待合的工具修改回话时(该他)。 */
export const WAITING_TEXT: StepText = {
  does: [bi('annotation-round has told you in the session where the tool fixes stand and is waiting for your reply '
            + 'before it goes on asking.',
            'annotation-round 在会话里说了工具修改的情况，等你回话再接着出题。')],
  done: bi('reply "ok" in the session, or say which ones you do not want. Meanwhile you can look at the charts as usual',
           '在会话里回「好」，或说哪条不要。这时你照常看图'),
}

/** 面板一行里 done 前面的那几个字。 */
export const DONE_LABEL = bi(' When done: ', '做完：')

/** 导航上每步的悬停里做什么那一句(前面的步名、该谁由 stepTip 照导航上的写法加);完整说明点一下在面板里看。 */
const STEP_BRIEF: Record<StepNo, Bi> = {
  1: bi('between rounds; look at the new version of the app on the charts', '两轮之间；在图上看 app 的新一版'),
  2: bi('annotation-round is asking', 'annotation-round 在出题'),
  3: bi('answer the questions on the questions page', '在 questions 页答题'),
  4: bi('annotation-round is revising', 'annotation-round 在改版'),
}
const WAITING_BRIEF = bi('annotation-round is waiting for your reply in the session about the tool fixes',
                         'annotation-round 在会话里等你对工具修改回话')
const CLICK_FOR_PANEL = bi('; click to see the whole description', '；点一下看完整说明')

/** 几种别的做法与各适合什么情况(面板 steps 节末尾),分两行:在图上标的(下次开轮时读进去)、在会话里说的(当场就办,不等开轮)。 */
export const OTHER_WAYS = bi(
  'At any time: you see a problem the skill did not ask about → write feedback on the chart yourself; the app does not '
  + 'buy where you think it should → place a positive sample. They are read in when the next round starts.\n'
  + 'In the session: you disagree with a day the skill judged → say so to change it; the tool or the skill gets in your '
  + 'way → just say what is wrong; it gets fixed, and you are called to look when it is ready.',
  '任何时候都能做：skill 没问到的毛病你看见了 → 自己在图上写 feedback；app 没买、你觉得该买 → 放 positive sample。'
  + '下次开轮时读进去。\n'
  + '在会话里说：skill 判的某天你不同意 → 说一句改掉；工具或 skill 不顺手 → 直接说哪里不对，就会去修，改好了叫你看。')

/** /progress 顶层 fixes:fixing 是记下、还没修好的条数(页面上写 tool_noted);waiting 是在维修窗口里等他看图、等他定的条数
 *  (页面上写 tool_needs_you;旧后端没有)。两个数不重叠。 */
export interface ToolFixes {
  fixing: number
  waiting?: number
}

/** 工具毛病的来源(后端 path2_web/annotation/tool_bugs.py 的 SOURCES)。 */
export type FixSource = 'said' | 'moved_out' | 'spotted' | 'counted'

/** 面板 tool_noted、tool_needs_you 两节列的一条工具毛病(形状见后端 fix_window.py 的 page_items)。 */
export interface FixItem {
  source: FixSource
  /** 显示的那句:它说的事(多为他的原话) */
  text: string
  /** text 是记的哪件事那一句时,它原来说的事;否则为 null */
  quote?: string | null
  /** 让他多花了什么;没写为 null */
  cost: string | null
  /** 先不修的(他说了不急,或问过他、他还没应):没在修,他说要修才修。只有 fixing 里的会带;仍算在 tool_noted 的条数里 */
  aside?: boolean
  /** 停着的大件(拆成几步做、没做完、现在没有人在做):他说接着做才做。也只有 fixing 里的会带,不和 aside 一起带 */
  paused?: boolean
}
/** 等他做什么:look 改好了等他看图,answer 有不止一种改法等他定 */
export type FixWaits = 'look' | 'answer'
export interface WaitingItem extends FixItem { waits: FixWaits }
export interface FixItems {
  fixing: FixItem[]
  waiting: WaitingItem[]
}
export const NO_FIX_ITEMS: FixItems = { fixing: [], waiting: [] }

/** 每种来源的悬停。 */
const FIX_SOURCE_TIP: Record<FixSource, Bi> = {
  said: bi('said: you pointed it out in the session', 'said：你在会话里指出的'),
  moved_out: bi('moved_out: a place the session hit the problem at during a round and put off or worked around; the line '
                + 'says why',
                'moved_out：一轮里会话碰到毛病、往后挪或绕过去的一处；后面写的是为什么'),
  spotted: bi('spotted: you did not call it a problem; found afterwards in the session transcript, from what you said',
              'spotted：你没说它是毛病，是事后翻会话记录、从你的话里找出来的'),
  counted: bi('counted: found by a count when a round opened', 'counted：开轮时数出来的'),
}

/** 一条的悬停:它原来说的事(显示的那句不是它时),让他多花了什么(记的时候没写就说没记:悬停空着像坏了)。 */
export function fixItemTip(x: FixItem): Bi {
  return biJoin([x.quote ? bi(`noted as: ${x.quote}\n`, `原话：${x.quote}\n`) : null,
                 x.cost ? bi(`cost: ${x.cost}`, `代价：${x.cost}`) : bi('cost: not recorded', '代价：没记')])
}

/** 记下的里没有人在做、要他说了才动的两种:aside 先不修的(他说了不急,或问过他、他还没应),paused 停着的大件。 */
export type FixHeld = 'aside' | 'paused'
const heldOf = (x: FixItem): FixHeld | null => (x.aside ? 'aside' : x.paused ? 'paused' : null)
/** 这两种在行首写的词,代替来源:不标出来,会以为已经有人在做。 */
const HELD_WORD: Record<FixHeld, string> = { aside: 'not_fixing', paused: 'paused' }
/** 两种各怎么让它动起来(面板 tool_noted 节里写出来,也是那一行行首的悬停)。 */
export const HELD_TODO: Record<FixHeld, Bi> = {
  aside: bi('not_fixing: nobody is fixing this one; it gets fixed only when you say so. To have it fixed, say so in the '
            + 'annotation session',
            'not_fixing：这处没在修，你说要修才修。想修，在标注对话里说一声就去修'),
  paused: bi('paused: a big one, done in several steps; not all of them are done and nobody is working on it now. To go on '
             + 'with it, say so in the annotation session',
             'paused：这件大，分成几步做，还没做完，先停着。想接着做，在标注对话里说一声'),
}
/** 记下的几条里有这两种的哪几种(aside 在前)。 */
export const heldIn = (items: readonly FixItem[]): FixHeld[] =>
  (['aside', 'paused'] as const).filter(k => items.some(x => heldOf(x) === k))
/** tool_noted 节一行的行首:写什么词、它的悬停。 */
export function notedLead(x: FixItem): { word: string; tip: Bi } {
  const held = heldOf(x)
  return held ? { word: HELD_WORD[held], tip: HELD_TODO[held] } : { word: x.source, tip: FIX_SOURCE_TIP[x.source] }
}

const GOING = bi('being fixed or queued; once fixed they move to tool_needs_you for you to look at',
                 '在修或排着，改好了会挪到 tool_needs_you，等你看')
/** 要他说了才动的两种以外、不用他管的那几条现在怎样(面板 tool_noted 节里写出来,也接在节名的悬停里);一条都没有为 null。 */
export function goingText(items: readonly FixItem[]): Bi | null {
  const rest = items.filter(x => !heldOf(x)).length
  if (!rest) return null
  return biJoin([rest < items.length ? bi('the others are ', '其余的') : null, GOING])
}

/** tool_noted 的悬停(导航与面板 tool_noted 节共用):要他说了才动的两种各几处,其余的不用他管。旧后端没带清单时当作都不用他管。 */
export function notedTip(items: readonly FixItem[]): Bi {
  const count = (k: FixHeld) => items.filter(x => heldOf(x) === k).length
  const aside = count('aside'), paused = count('paused'), held = aside + paused
  const going = items.length ? goingText(items) : GOING
  return biJoin([
    bi('tool_noted: problems of the annotation tool written down and not fixed yet', 'tool_noted：记下、还没修好的标注工具毛病'),
    held ? bi('. ', '。') : bi(', ', '，'),
    aside ? bi(`not_fixing: ${aside}, fixed only when you say so`, `not_fixing 的 ${aside} 处没在修，你说一声才修`) : null,
    aside && paused ? bi('; ', '；') : null,
    paused ? bi(`paused: ${paused}, goes on only when you say so`, `paused 的 ${paused} 处停着，你说一声才接着做`) : null,
    held && going ? bi('; ', '；') : null,
    going,
    bi('. When something else in the tool is wrong, just say so in the annotation session',
       '。又碰到哪里不对，在标注对话里直接说就行'),
  ])
}

/** 等他的两种在页面上写的词:look 写 fixed(改好了,等他看图),answer 写 undecided(等他定)。不照写后端的 look / answer:
 *  和流程的步名 look、answer 同字,会读成去看图、去 questions 页答题。 */
export const WAITS_WORD: Record<FixWaits, string> = { look: 'fixed', answer: 'undecided' }
/** 两种各要他做什么(面板 tool_needs_you 节里写出来,也是那一行 fixed / undecided 的悬停)。 */
export const WAITS_TODO: Record<FixWaits, Bi> = {
  look: bi('fixed: changed but not in use yet, so refreshing now does not get it. Look at the screenshots in the '
           + '「修标注工具」 window; if they are right, say "ok" there, no need to wait for the tests. It goes in by itself '
           + 'after the tests pass; refresh then',
           'fixed：改好了、还没换上，现在刷新也没有。到「修标注工具」窗口看截图，看着对就回「好」，不用等测试；测试过了它自己换上，'
           + '那时再刷新'),
  answer: bi('undecided: there is more than one way to change it and you decide. Say in the 「修标注工具」 window which one you want',
             'undecided：有不止一种改法，等你定。到「修标注工具」窗口里说要哪种'),
}
/** 等他的几条里有哪几种(look 在前)。 */
export const waitsIn = (items: readonly WaitingItem[]): FixWaits[] =>
  (['look', 'answer'] as const).filter(k => items.some(x => x.waits === k))

/** tool_needs_you 的悬停(导航与面板 tool_needs_you 节共用):几处在等他,两种各几处。 */
export function waitingTip(n: number, items: readonly WaitingItem[]): Bi {
  const count = (k: FixWaits) => items.filter(x => x.waits === k).length
  const look = count('look'), answer = count('answer')
  return biJoin([
    bi(`tool_needs_you: problems of the annotation tool waiting for you in the 「修标注工具」 window: ${n}`,
       `tool_needs_you：标注工具有 ${n} 处在「修标注工具」窗口里等你`),
    look ? bi(`\n${look} fixed, waiting for you to look at the screenshots`, `\n${look} 处改好了，等你看截图`) : null,
    answer ? bi(`\n${answer} waiting for you to say which way to change it`, `\n${answer} 处有不止一种改法，等你定`) : null,
  ])
}

/** 后端 GET /progress 的整份(形状见后端 api.py 的 progress_read);旧后端没有 fixes。 */
export interface ProgressRead {
  patterns: Record<string, PatternProgress>
  fixes?: ToolFixes
  /** 是哪几条;旧后端没有 */
  fix_items?: Partial<FixItems>
  fixes_problems?: string[]
  fixes_problems_bi?: Bi[]
  /** 后端那份代码里前端文件最新的修改时刻(秒);读不出为 null,旧后端没有 */
  page_changed?: number | null
}

const NOTE = bi('Note: ', '注意：')

/** 一步该谁:第 2 步在等他对工具修改回话(waiting)时该 you,其余照 STEPS。 */
function whoOf(no: StepNo, waiting: boolean): StepWho {
  return no === 2 && waiting ? 'you' : STEPS[no].who
}

/** 导航上的一步。 */
export interface FlowStep {
  no: StepNo
  name: StepName
  who: StepWho
  /** 是不是当前一步(加黑框和底部粗线) */
  current: boolean
  /** 导航上的悬停:一句话(当前一步末尾另接后端报的问题) */
  tip: Bi
  /** 面板 steps 节这一行的完整说明 */
  text: StepText
}

/** 页头流程导航(pattern 下拉之后的部分)要显示的东西。 */
export interface FlowNav {
  /** 第几轮(两轮之间是即将开的那一轮);后端列了这个 pattern 却没带 ordinal 时为 null(不写数字) */
  ordinal: number | null
  /** 有轮在走(ask、answer、revise);否则是两轮之间(look) */
  inRound: boolean
  step: StepNo
  steps: FlowStep[]
  /** 当前 pattern 还没答的题数(questions N) */
  open: number
  /** 记下、还没处理的工具毛病几条,为 0 不显示 */
  noted: number
  /** 在等他看图、等他定的工具毛病几条,为 0 不显示 */
  toolWaiting: number
}

/** 一步的悬停:一句话说步名、该谁、做什么,提示点一下看完整说明;notes 接在末尾(只给当前一步)。 */
function stepTip(no: StepNo, waiting: boolean, notes: Bi[]): Bi {
  const label = `${STEPS[no].name}(${whoOf(no, waiting)})`
  const head = bi(`${label}: `, `${label}：`)
  return biJoin([biJoin([head, no === 2 && waiting ? WAITING_BRIEF : STEP_BRIEF[no], CLICK_FOR_PANEL]), ...notes], '\n')
}

/** 导航:progress 是后端给当前 pattern 的那一项(后端没列、没选 pattern 为 undefined / null:第 1 步、第 1 轮),
 *  open 是它还没答的题数,fixes 是 /progress 顶层那一项(旧后端没有)。第 2 步在等他回话(waiting)时 ask 写 you、
 *  悬停与面板那一行换成等回话的说法。后端报了读不出的记录、不止一轮开着时,原因接在当前一步的悬停末尾。 */
export function flowNav(progress: PatternProgress | null | undefined, open: number,
                        fixes?: ToolFixes | null): FlowNav {
  const step: StepNo = progress?.step ?? 1
  const waiting = step === 2 && !!progress?.waiting
  const notes = (progress?.problems_bi ?? []).map(p => biJoin([NOTE, p]))
  const steps = ([1, 2, 3, 4] as const).map(no => ({
    no, name: STEPS[no].name, who: whoOf(no, waiting), current: no === step,
    tip: stepTip(no, waiting, no === step ? notes : []),
    text: no === 2 && waiting ? WAITING_TEXT : STEP_TEXT[no],
  }))
  const ordinal = progress ? (typeof progress.ordinal === 'number' ? progress.ordinal : null) : 1
  return { ordinal, inRound: step > 1, step, steps, open, noted: fixes?.fixing ?? 0, toolWaiting: fixes?.waiting ?? 0 }
}

/** 一轮那一段开头的字(导航、面板同):在走的是 round N,两轮之间写即将开的 next round N;没有数字时只写前面的字。 */
export function roundLabel(nav: Pick<FlowNav, 'ordinal' | 'inRound'>): string {
  return [nav.inRound ? 'round' : 'next round', nav.ordinal].filter(x => x !== null).join(' ')
}

/** roundLabel 的悬停:这一轮开没开始、怎么开,一轮从哪到哪。 */
export function roundLabelTip(nav: Pick<FlowNav, 'ordinal' | 'inRound'>): Bi {
  const label = roundLabel(nav)
  return nav.inRound
    ? bi(`${label}: in progress; a round runs from ask to revise, then it is back to look. Rounds are counted from 1 `
         + '(rounds of the old flow count too)',
         `${label}：正在走；一轮从 ask 到 revise，走完回到 look。从 1 数（旧流程走完的轮也算）`)
    : bi(`${label}: not started; say "new round" in the session to start it. A round runs from ask to revise; rounds are `
         + 'counted from 1 (rounds of the old flow count too)',
         `${label}：还没开始；在会话里说一句「新一轮」就开始。一轮从 ask 到 revise；从 1 数（旧流程走完的轮也算）`)
}

/** 别的 pattern 的一轮(通知区 other 一块)。 */
export interface OtherRound {
  pattern: string
  step: StepNo
  name: StepName
  who: StepWho
}

/** 当前 pattern 以外、有轮在走(不在第 1 步)的 pattern,按名字排;没有为空。第一个是 other 小块上写的那个。 */
export function otherRounds(current: string | null, all: Record<string, PatternProgress>): OtherRound[] {
  return Object.keys(all).sort().filter(p => p !== current && all[p].step > 1).map(p => {
    const step = all[p].step
    return { pattern: p, step, name: STEPS[step].name, who: whoOf(step, !!all[p].waiting) }
  })
}

/** 流程面板 numbers 节里一轮的数。 */
export interface RoundNumbers {
  /** 哪一轮(后端的 numbers_round) */
  round: string
  /** 第几轮(后端的 numbers_ordinal;旧后端没带为 null) */
  ordinal: number | null
  /** 摆了几道、答了几道、还剩几道 */
  asked: number
  answered: number
  open: number
  /** 改了几处;没有这个数为 null(原因见 changedTip) */
  changed: number | null
  /** 是已经交还的上一轮(没有开着的轮时);否则是开着的这一轮 */
  handedBack: boolean
}

/** 流程面板 numbers 节:一轮的数,两轮之间摆的题,更早几轮还没答的题。 */
export interface FlowNumbers {
  /** numbers_round 那一轮;一轮都没走过(numbers_round 为 null)时没有这一行 */
  round: RoundNumbers | null
  /** 两轮之间摆的题(不带 round,不算进哪一轮):摆了几道、还剩几道 */
  between: { asked: number; open: number }
  /** 更早几轮摆的、还没答的题(带着 round、却不是 numbers_round 那一轮的);为 0 不显示 */
  earlier: number
}

/** 面板里的数(前端算;只数 pattern 这个 pattern 的题,别的 pattern 的同名轮不算):
 *  - 摆了几道:all 里 round 等于 numbers_round 的题;还剩几道:其中仍在 shown 里的;答了几道:两者之差。shown 是还摆着的题
 *    (stores/questions.ts 的 shown,即 annotate/questions.ts 的 openQuestions:标注里有作答、在对话里答过的、逐天题在页面上
 *    对那一天说过的,都算答了),所以答没答的判法只有那一处。
 *  - 两轮之间摆的题不带 round,另起一行写摆了几道、还剩几道。
 *  - 更早几轮摆的题(round 不是 numbers_round)还没答的另数:它们也在 questions N 里,不数就和导航上的题数对不上。
 *  - progress 是后端给这个 pattern 的那一项;后端没列(一轮都没走过)、旧后端没带 numbers_round,都按 numbers_round 为
 *    null,只有两轮之间那一行。开着的轮:后端的 round(开着的那一轮)就是 numbers_round。 */
export function flowNumbers(progress: PatternProgress | null | undefined, pattern: string | null,
                            all: readonly Question[], shown: readonly Question[]): FlowNumbers {
  const mine = (qs: readonly Question[]) => qs.filter(q => pattern !== null && q.pattern === pattern)
  const asked = mine(all)
  const open = mine(shown)
  const numbersRound = progress?.numbers_round ?? null
  const count = (qs: Question[], f: (q: Question) => boolean) => qs.filter(f).length
  const inRound = (q: Question) => numbersRound !== null && q.round === numbersRound
  const between = (q: Question) => !q.round
  const round: RoundNumbers | null = numbersRound === null ? null : {
    round: numbersRound,
    ordinal: progress?.numbers_ordinal ?? null,
    asked: count(asked, inRound),
    answered: count(asked, inRound) - count(open, inRound),
    open: count(open, inRound),
    changed: progress?.changed ?? null,
    handedBack: !(progress?.round && progress.round === numbersRound),
  }
  return {
    round,
    between: { asked: count(asked, between), open: count(open, between) },
    earlier: count(open, q => !between(q) && !inRound(q)),
  }
}

const CHANGED_TIP = bi('changed: how many of your feedback changed state in this version — the count the session gave '
                       + 'when it handed the round back',
                       'changed：这一版里你的 feedback 状态变了几条，就是交还时会话说的那个数')
const CHANGED_OPEN_TIP = bi('changed: null — this round has not been handed back yet', 'changed：null——这一轮还没交还')
const CHANGED_UNSAVED_TIP = bi(
  'changed: null — no such count was saved when this round was handed back. That happens to: rounds of the old flow; '
  + 'the first round of a new pattern (there was no app yet when it was frozen, so no earlier version to compare with); '
  + 'rounds ended early; rounds handed back with code that does not save this count yet (e.g. on the machine whose code '
  + 'has not been updated)',
  'changed：null——这一轮交还时没存这个数。会这样的有：旧流程的轮；新 pattern 的第一轮（定格时还没有 app，没有上一版'
  + '可比）；提前结束的轮；用还不存这个数的代码交还的轮（比如在还没更新代码的那台机器上）')

/** 面板里 changed 那个数的悬停:有数时说它是什么;为 null 时说为什么没有,按开着的这一轮、已经交还的上一轮分开写。 */
export function changedTip(r: RoundNumbers): Bi {
  if (r.changed !== null) return CHANGED_TIP
  return r.handedBack ? CHANGED_UNSAVED_TIP : CHANGED_OPEN_TIP
}
