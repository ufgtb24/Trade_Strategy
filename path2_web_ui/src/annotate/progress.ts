/**
 * 页头流程导航与流程面板的纯函数:当前 pattern 第几轮、现在是两轮之间还是一轮走到哪一步、该谁、还有几道题没答,面板里
 * 每一步的完整说明与这一轮(或上一轮)的数,以及别的 pattern 有轮在走时通知区那一块要说的。不碰网络和界面;状态在
 * stores/progress.ts,界面在 components/FlowNav.vue、components/FlowPanel.vue。
 *
 * 用户眼里一轮是三步(步名照词表命名规则统一用动词,该谁由 you / skill 说):
 *   ask 出题中(skill)→ answer 答题(you)→ revise 改版中(skill)。
 * 两轮之间是 look 看图(you):它不是一轮里的步(没有轮在走;后面几步里照样能看图),和三步分开显示。记录里的编号 look 是
 * 第 1 步、ask / answer / revise 是第 2～4 步(StepNo,同后端);给用户看的只写名字,不写第几步。
 * 第几步由后端 GET /progress 只读投影(后端 path2_web/annotation/round_step.py:会话记了开轮就进第 2 步,记了「出题完」
 * 进第 3 步、记了「答题完」进第 4 步,交还回到第 1 步);后端没列的 pattern、没选 pattern,都是第 1 步。
 *
 * - 第几轮(round N):后端的 ordinal(旧流程走完的轮一起数;停在 look 时是即将开的那一轮)。后端没列的 pattern、没选
 *   pattern 一轮都没走过,按 1;列了却不带 ordinal(还没更新的后端)不显示。
 * - 导航只说当前 pattern(页头下拉里那个)。别的 pattern 有轮在走(不在第 1 步)时由通知区的 other 一块说
 *   (otherRounds),导航不改说别的 pattern:换 pattern 会改新放的 sample 归谁,长度也就固定。
 * - 没答的题数照答题那一块(questions 页)同一个判法(annotate/questions.ts 的 openQuestions),只数当前 pattern 的。
 * - 标注工具的毛病不在这里:页头那两个按钮与维修看板见 annotate/repairs.ts。
 * - 每一步的悬停只一句:步名、该谁、做什么,点一下看完整说明;当前一步的悬停末尾接上后端报的读不出的记录、不止一轮
 *   开着。完整说明(做什么、做完怎么告诉会话,STEP_TEXT)与几种别的做法(OTHER_WAYS)在流程面板的
 *   steps 节。
 * - 当前 pattern 还没有 app(AppState 的 no_app,判法见 stores/appLink.ts 的 noApp):没有新一版可看、写不了 feedback,各步的
 *   悬停、完整说明和几种别的做法换一套(look 先标、ask 只问方向题、revise 做第一版);步名、该谁、第几轮不变。按有没有 app
 *   分,不按是不是第 1 轮:new_step 的 app 早于它的第 1 轮。还没选 pattern(unsorted)时只有 look 换成「先选一个」。
 * - 面板 numbers 节的数(flowNumbers)与 changed 的悬停(changedTip),见各自的说明。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { questionRows, rowKey, type Question } from './questions'

export type StepNo = 1 | 2 | 3 | 4
export type StepName = 'look' | 'ask' | 'answer' | 'revise'
export type StepWho = 'you' | 'skill'

/** 后端 GET /progress 里一个 pattern 的那一项(形状见后端 api.py 的 progress_read)。 */
export interface PatternProgress {
  step: StepNo
  round: string | null
  last: 'asked' | 'answered' | 'revised' | null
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
       done: bi('to start the next round, say so in the annotation session (e.g. "new round")',
                '想开下一轮，在标注对话里说一句（如「新一轮」）') },
  2: { does: [bi('annotation-round is asking — it writes down what you said in the session, freezes the round, reads '
                 + 'everything in, picks charts and puts the questions on the questions page.',
                 'annotation-round 在出题——记下你在会话里说的话、定格、读齐、挑图、把题摆到 questions 页。')],
       done: bi('it says in the session how many questions there are and about how long they take. Meanwhile you can '
                + 'look at the charts as usual',
                '它在会话里说一共几道、大约多久。这时你照常看图') },
  3: { does: [bi('answer the questions on the ', '在 '),
              bi(' page; how many you answer is up to you.', ' 页答题，答多少你定。')],
       done: bi('say "done" in the annotation session, or "revise now" if you answered only part of them',
                '在标注对话里说一句「答完了」；只答了一部分也可以说「先改吧」') },
  4: { does: [bi('annotation-round is revising — it changes the app by the questions you answered and the changes you '
                 + 'marked yourself before the round started, then hands back in a few lines in the session.',
                 'annotation-round 在改版——照你答了的题和开轮前你自己标的改动改 app，然后在会话里用几句话交还。')],
       done: bi('back to look; refresh the page to see the new version. Meanwhile you can look at the charts as usual; '
                + 'questions not answered yet can still be answered and are used in the next round',
                '回到 look，刷新页面看新一版。这时你照常看图；没答的题照样能答，下一轮拿去改') },
}

/** 当前 pattern 的 app 有没有:没有时各步的说明换一套;unsorted 是还没选 pattern,只有 look 那步换。 */
export type AppState = 'app' | 'no_app' | 'unsorted'

/** 还没有 app 的 pattern 各步的说明;answer 那步和平常一样。开轮要说的那句带上 pattern 的名字,照着打就行(annotation-round
 *  的触发词里有「做 app」,改这句要一起改)。 */
const stepTextNoApp = (pattern: string): Record<StepNo, StepText> => ({
  ...STEP_TEXT,
  1: { does: [bi('there is no app yet, so there is no new version to look at. Mark first: place positive samples on the '
                 + 'charts and draw boxes around their parts, or write the 定义 on the pattern page in the right column. '
                 + 'Questions still waiting can be answered any time on the questions page.',
                 '还没有 app，没有新一版可看，先标起来：在图上放 positive sample、画框标出它的各段，或在右栏 pattern 页写定义。'
                 + '还摆着的题随时能在 questions 页答。')],
       done: bi(`say "${pattern} make app" in the annotation session; if there is no annotation session yet, open a new `
                + 'session in this project and say it there',
                `在标注对话里说「${pattern} 做 app」；还没有标注对话，就在这个项目里新开一个会话说`) },
  2: { does: [bi('annotation-round reads your samples, boxes and 定义, and first keeps a copy of what you have marked so far '
                 + '(what you mark later goes to the next round). It puts a question on the questions page only where '
                 + 'something can be read in two ways that would lead to different apps.',
                 'annotation-round 读你的 sample、框和定义，先把你此刻标的存一份（之后再标的归下一轮）。只有哪里有两种理解、会做出'
                 + '不同的 app 时，才出题摆到 questions 页。')],
       done: bi('it says in the session how many questions there are and about how long answering them takes; if there are '
                + 'none, it goes straight on to make the app and you need not say anything',
                '它在会话里说一共几道、答完大约多久；一道都没有就直接去做 app，不用你说什么') },
  4: { does: [bi('annotation-round makes the first version of the app by your samples, boxes, 定义 and the questions you '
                 + 'answered, then hands back in a few lines in the session.',
                 'annotation-round 照你的 sample、框、定义和答了的题做第一版 app，然后在会话里用几句话交还。')],
       done: bi('back to look; refresh the page. Now there is an app: in compare you can see which days it buys and write '
                + 'feedback. Questions not answered yet can still be answered and are used in the next round',
                '回到 look，刷新页面。这时有了 app：能在 compare 里看它买了哪几天、写 feedback。没答的题照样能答，下一轮拿去改') },
})

/** 还没选 pattern 时各步的说明:一轮是对一个 pattern 走的,先选。 */
const STEP_TEXT_UNSORTED: Record<StepNo, StepText> = {
  ...STEP_TEXT,
  1: { does: [bi('no pattern is chosen yet, and a round is about one pattern: pick one in the drop-down on the left, or '
                 + 'click + new to make one.',
                 '还没选 pattern，而一轮只对一个 pattern 走：在左边的下拉里选一个，或点 + new 新建一个。')],
       done: bi('this panel then says what to do next for that pattern', '这里就会换成那个 pattern 接下来该做什么') },
}
/** 各步的完整说明;pattern 是当前 pattern 的名字(只有 no_app 用)。 */
export function stepTexts(app: AppState, pattern = ''): Record<StepNo, StepText> {
  return app === 'no_app' ? stepTextNoApp(pattern) : app === 'unsorted' ? STEP_TEXT_UNSORTED : STEP_TEXT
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
/** 还没有 app、还没选 pattern 时的那一句。 */
const STEP_BRIEFS: Record<AppState, Record<StepNo, Bi>> = {
  app: STEP_BRIEF,
  no_app: {
    ...STEP_BRIEF,
    1: bi('no app yet; mark the charts first', '还没有 app；先在图上标'),
    2: bi('annotation-round reads your annotation and asks if it has to', 'annotation-round 读你标的，有要问的才出题'),
    4: bi('annotation-round makes the first version of the app', 'annotation-round 做第一版 app'),
  },
  unsorted: { ...STEP_BRIEF, 1: bi('no pattern chosen yet; pick one on the left first', '还没选 pattern；先在左边选一个') },
}
const CLICK_FOR_PANEL = bi('; click to see the whole description', '；点一下看完整说明')

/** 几种别的做法的最后一行:在客服说的,有没有 app 都一样。 */
const SUPPORT_WAY = bi(
  'In the 「客服」 window: the tool or the skill gets in your way, or you want to know why it works this way → say so; it '
  + 'finds the cause and asks you: fix now, hold and fix several together, or drop it. To open it, type /annotation-support, '
  + 'whatever step you are at and in any session (typed in the annotation session, it pops up as a separate window). You can '
  + 'say these in the annotation session too: they are passed on to 「客服」 if it is open; if not, they are kept until it is '
  + 'open and then brought to you. If you said "fix it", you are not asked again: it is arranged for repair directly.',
  '在「客服」窗口说：工具或 skill 不顺手、想问为什么这样 → 直接说，它查出原因，问你现在修、先攒着，还是撤销。要打开它，打 '
  + '/annotation-support，走到哪一步、在哪个对话里打都行（在标注对话里打，另弹一个窗口）。这些在标注对话里说了也行：「客服」开着就转给它；'
  + '没开着先存着，等它开了再拿给你。说了「修」的不再问你，直接安排去修。')

/** 几种别的做法与各适合什么情况(面板 steps 节末尾),分三行:在图上标的(下次开轮时读进去);在标注对话里说的、在客服说的(当场就办,
 *  不等开轮)。 */
export const OTHER_WAYS = biJoin([bi(
  'At any time: the app gets something wrong and the skill did not ask about it → write feedback on the chart yourself; '
  + 'the app does not buy where you think it should → place a positive sample. They are read in when the next round '
  + 'starts.\n'
  + 'In the annotation session: you disagree with a day the skill judged → say so to change it.\n',
  '任何时候都能做：app 哪里不对、skill 没问到 → 自己在图上写 feedback；app 没买、你觉得该买 → 放 positive sample。'
  + '下次开轮时读进去。\n'
  + '在标注对话里说：skill 判的某天你不同意 → 说一句改掉。\n'), SUPPORT_WAY])

/** 还没有 app 时的几种别的做法:feedback 挑的是 app 的买点,这时写不了。 */
export const OTHER_WAYS_NO_APP = biJoin([bi(
  'At any time: go on placing samples and drawing boxes; they are read in when the next round starts. Feedback can be '
  + 'written only once there is an app.\n'
  + 'In the annotation session: what this pattern or a 特征 should be like → say so whenever you like.\n',
  '任何时候都能做：接着放 sample、画框，下次开轮时读进去。feedback 要等有了 app 才能写。\n'
  + '在标注对话里说：这个 pattern 或某个特征该怎样 → 随时说。\n'), SUPPORT_WAY])

/** 后端 GET /progress 的整份(形状见后端 api.py 的 progress_read)。 */
export interface ProgressRead {
  patterns: Record<string, PatternProgress>
  /** 后端那份代码里前端文件最新的修改时刻(秒);读不出为 null,旧后端没有 */
  page_changed?: number | null
}

const NOTE = bi('Note: ', '注意：')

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
  /** 没有轮在走时怎么开这一轮(round N 的悬停) */
  start: Bi
  /** 几种别的做法(面板 steps 节末尾) */
  ways: Bi
  /** 当前 pattern 还没答的题数(questions N) */
  open: number
}

/** 一步的悬停:一句话说步名、该谁、做什么,提示点一下看完整说明;notes 接在末尾(只给当前一步)。 */
function stepTip(no: StepNo, brief: Bi, notes: Bi[]): Bi {
  const label = `${STEPS[no].name}(${STEPS[no].who})`
  const head = bi(`${label}: `, `${label}：`)
  return biJoin([biJoin([head, brief, CLICK_FOR_PANEL]), ...notes], '\n')
}

/** 没有轮在走时怎么开这一轮(roundLabelTip 用),和 look 那步写的说法一致。 */
function startOf(app: AppState, pattern: string): Bi {
  if (app === 'unsorted') return bi('pick a pattern first', '先选一个 pattern')
  return app === 'no_app'
    ? bi(`say "${pattern} make app" in the annotation session to start it`, `在标注对话里说一句「${pattern} 做 app」就开始`)
    : bi('say "new round" in the annotation session to start it', '在标注对话里说一句「新一轮」就开始')
}

/** 导航:progress 是后端给当前 pattern 的那一项(后端没列、没选 pattern 为 undefined / null:第 1 步、第 1 轮),
 *  open 是它还没答的题数,app 是它有没有 app(没有时各步的说明换一套),pattern 是它的名字。
 *  后端报了读不出的记录、不止一轮开着时,原因接在当前一步的悬停末尾。 */
export function flowNav(progress: PatternProgress | null | undefined, open: number, app: AppState = 'app',
                        pattern = ''): FlowNav {
  const texts = stepTexts(app, pattern)
  const step: StepNo = progress?.step ?? 1
  const notes = (progress?.problems_bi ?? []).map(p => biJoin([NOTE, p]))
  const steps = ([1, 2, 3, 4] as const).map(no => ({
    no, name: STEPS[no].name, who: STEPS[no].who, current: no === step,
    tip: stepTip(no, STEP_BRIEFS[app][no], no === step ? notes : []),
    text: texts[no],
  }))
  const ordinal = progress ? (typeof progress.ordinal === 'number' ? progress.ordinal : null) : 1
  return { ordinal, inRound: step > 1, step, steps, start: startOf(app, pattern),
           ways: app === 'no_app' ? OTHER_WAYS_NO_APP : OTHER_WAYS, open }
}

/** 一轮那一段开头的字(导航、面板同):在走的是 round N,两轮之间写即将开的 next round N;没有数字时只写前面的字。 */
export function roundLabel(nav: Pick<FlowNav, 'ordinal' | 'inRound'>): string {
  return [nav.inRound ? 'round' : 'next round', nav.ordinal].filter(x => x !== null).join(' ')
}

/** roundLabel 的悬停:这一轮开没开始、怎么开,一轮从哪到哪。 */
export function roundLabelTip(nav: Pick<FlowNav, 'ordinal' | 'inRound' | 'start'>): Bi {
  const label = roundLabel(nav)
  return nav.inRound
    ? bi(`${label}: in progress; a round runs from ask to revise, then it is back to look. Rounds are counted from 1 `
         + '(rounds of the old flow count too)',
         `${label}：正在走；一轮从 ask 到 revise，走完回到 look。从 1 数（旧流程走完的轮也算）`)
    : biJoin([bi(`${label}: not started; `, `${label}：还没开始；`), nav.start,
              bi('. A round runs from ask to revise; rounds are counted from 1 (rounds of the old flow count too)',
                 '。一轮从 ask 到 revise；从 1 数（旧流程走完的轮也算）')])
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
    return { pattern: p, step, name: STEPS[step].name, who: STEPS[step].who }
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

/** 面板里的数(前端算;只数 pattern 这个 pattern 的题,别的 pattern 的同名轮不算;照清单上的行数,逐天题一条反馈算一道、算在最新
 *  摆的那一天的轮里):
 *  - 摆了几道:all 里 round 等于 numbers_round 的题;还剩几道:其中仍在 shown 里的;答了几道:两者之差。shown 是还摆着的题
 *    (stores/questions.ts 的 shown,即 annotate/questions.ts 的 openQuestions:标注里有作答、在对话里答过的、逐天题在页面上
 *    对那一天说过的,都算答了),所以答没答的判法只有那一处。
 *  - 两轮之间摆的题不带 round,另起一行写摆了几道、还剩几道。
 *  - 更早几轮摆的题(round 不是 numbers_round)还没答的另数:它们也在 questions N 里,不数就和导航上的题数对不上。
 *  - progress 是后端给这个 pattern 的那一项;后端没列(一轮都没走过)、旧后端没带 numbers_round,都按 numbers_round 为
 *    null,只有两轮之间那一行。开着的轮:后端的 round(开着的那一轮)就是 numbers_round。 */
export function flowNumbers(progress: PatternProgress | null | undefined, pattern: string | null,
                            all: readonly Question[], shown: readonly Question[]): FlowNumbers {
  const asked = questionRows(all.filter(q => pattern !== null && q.pattern === pattern)).map(r => r.question)
  const left = new Set(shown.map(rowKey))
  const open = asked.filter(q => left.has(rowKey(q)))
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
