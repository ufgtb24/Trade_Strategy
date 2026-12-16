/**
 * 页头「下一步」一格(next)的纯函数:当前 pattern 的一轮现在第几步、该谁、还有几道题没答,以及悬停说明。
 * 不碰网络和界面;状态在 stores/progress.ts,界面在 components/TopBar.vue。
 *
 * 用户眼里一轮是四步(spec §1.2;步名照词表命名规则统一用动词,该谁由 you / skill 说):
 *   1 look 看图(you)→ 2 ask 出题中(skill)→ 3 answer 答题(you)→ 4 revise 改版中(skill)→ 回到 1。
 * 第几步由后端 GET /progress 只读投影(后端 path2_web/annotation/round_step.py:会话记了开轮就进第 2 步,记了「出题完」
 * 进第 3 步、记了「答题完」进第 4 步,交还回到第 1 步);没有轮次目录、这个 pattern 没跑过、没选 pattern,都是第 1 步。
 * 第 2 步开头会话把两轮之间待合的工具修改说给他、等他回「好」:这段时间后端带 waiting(会话记下的、在等他回话的那份
 * 说明),仍是第 2 步 ask,该谁换成 you,悬停换成该他在会话里回话(WAITING_TIP);他回了话、会话往下走,回到该 skill。
 * 显示哪个 pattern 的(stores/progress.ts 的 shownPattern):当前 pattern 有轮在走就是它;它在第 1 步(或没选 pattern)
 * 而别的 pattern 有轮在走,显示那个,并在格里写出它的名字,免得他停在别的 pattern 上时以为没事可做。
 * 没答的题数照答题那一块(questions 页)同一个判法(annotate/questions.ts 的 openQuestions),只数显示的那个 pattern 的。
 * 悬停写这一步做什么、做完怎么告诉会话、还能做什么及各适合什么情况(spec §1.4,四种别的做法每一步都写)。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'

export const TOTAL_STEPS = 4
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

/** 每一步做什么、做完怎么告诉会话。 */
const STEP_TIP: Record<StepNo, Bi> = {
  1: bi('step 1 of 4, yours: look at the new version of the app on the charts; questions still waiting can be answered '
        + 'any time on the questions page; marking the charts is optional. When done: to start the next round, say so in '
        + 'the session (e.g. "new round")',
        '第 1 步，共 4 步，该你：在图上看 app 的新一版；还摆着的题随时能在 questions 页答；在图上标是可选的。'
        + '做完：想开下一轮，在会话里说一句（如「新一轮」）'),
  2: bi("step 2 of 4, the skill's: annotation-round is asking — it merges the tool fixes, writes down what you said in "
        + 'the session, freezes the round, reads everything in, picks charts and puts the questions on the questions page. '
        + 'When done: it says in the session how many questions there are and about how long they take. Meanwhile you '
        + 'can look at the charts as usual',
        '第 2 步，共 4 步，该 skill：annotation-round 在出题——合工具修改、记下你在会话里说的话、定格、读齐、挑图、'
        + '把题摆到 questions 页。做完：它在会话里说一共几道、大约多久。这时你照常看图'),
  3: bi('step 3 of 4, yours: answer the questions on the questions page; how many you answer is up to you. When done: '
        + 'say "done" in the session, or "revise now" if you answered only part of them',
        '第 3 步，共 4 步，该你：在 questions 页答题，答多少你定。做完：在会话里说一句「答完了」；只答了一部分也可以说「先改吧」'),
  4: bi("step 4 of 4, the skill's: annotation-round is revising — it changes the app by the questions you answered "
        + 'and the changes you marked yourself, then hands back in a few lines in the session. When done: back to step 1; '
        + 'refresh the page to see the new version. Meanwhile you can look at the charts as usual; questions not '
        + 'answered yet can still be answered and are used in the next round',
        '第 4 步，共 4 步，该 skill：annotation-round 在改版——照你答了的题和你自己标的改动改 app，然后在会话里用几句话交还。'
        + '做完：回到第 1 步，刷新页面看新一版。这时你照常看图；没答的题照样能答，下一轮拿去改'),
}

/** 第 2 步里等他对待合的工具修改回话时(该他)。 */
const WAITING_TIP = bi("step 2 of 4, yours: annotation-round has told you in the session what the tool fixes change and "
                       + 'is waiting for your reply before it goes on asking. When done: reply "ok" in the session, or '
                       + 'say which ones you do not want. Meanwhile you can look at the charts as usual',
                       '第 2 步，共 4 步，该你：annotation-round 在会话里说了工具修改会改什么，等你回话再接着出题。'
                       + '做完：在会话里回「好」，或说哪条不要。这时你照常看图')

/** 每一步都写的几种别的做法与适合的情况(spec §1.4)。 */
const OTHER_WAYS = bi(
  'You can also: you see a problem the skill did not ask about → write feedback on the chart yourself; the app does '
  + 'not buy where you think it should → place a positive sample; you disagree with a day the skill judged → say so in '
  + 'the session to change it; the tool or the skill gets in your way → say "this is wrong here" in the session and it '
  + 'is recorded to be fixed',
  '还能做：skill 没问到的毛病你看见了 → 自己在图上写 feedback；app 没买、你觉得该买 → 放 positive sample；'
  + 'skill 判的某天你不同意 → 在会话里说一句改掉；工具或 skill 不顺手 → 在会话里说「这里不对」，会被记下开修')

const NOTE = bi('Note: ', '注意：')
const COUNT_TIP = bi('questions of this pattern waiting for your answer on the questions page',
                     '这个 pattern 在 questions 页还没答的题')
const OTHER_TIP = (p: string) => bi(`this is pattern ${p}: the current pattern has no round going, ${p} has`,
                                    `这是 pattern ${p} 的：当前 pattern 没有轮在走，${p} 有`)
const OTHER_NAME_TIP = bi('the pattern whose round is going (the current pattern has none)',
                          '有轮在走的 pattern（当前 pattern 没有）')

/** 页头那一格要显示的东西。other:显示的不是当前 pattern 时,显示的那个 pattern 的名字(否则为 null)。 */
export interface NextCell {
  step: StepNo
  name: StepName
  who: StepWho
  open: number
  other: string | null
  tip: Bi
  countTip: Bi
  otherTip: Bi
}

/** 显示哪个 pattern 的:当前 pattern 有轮在走(第 2～4 步)就是它;它在第 1 步或没选 pattern,而别的 pattern 有轮在走,
 *  取名字排在最前的那个;都没有就是当前 pattern(可能为 null)。 */
export function shownPattern(current: string | null, all: Record<string, PatternProgress>): string | null {
  if (current !== null && (all[current]?.step ?? 1) > 1) return current
  return Object.keys(all).sort().find(p => p !== current && all[p].step > 1) ?? current
}

/** 那一格:progress 是后端给显示的那个 pattern 的一项(没有就是第 1 步),open 是它还没答的题数,other 是它不是当前
 *  pattern 时它的名字。第 2 步在等他回话(waiting)时该 you、悬停换成 WAITING_TIP。后端报了读不出的记录、不止一轮
 *  开着时,原因接在悬停末尾。 */
export function nextCell(progress: PatternProgress | null | undefined, open: number,
                         other: string | null = null): NextCell {
  const step: StepNo = progress?.step ?? 1
  const waiting = step === 2 && !!progress?.waiting
  const notes = (progress?.problems_bi ?? []).map(p => biJoin([NOTE, p]))
  const head = other === null ? [] : [OTHER_TIP(other)]
  const body = waiting ? WAITING_TIP : STEP_TIP[step]
  return { step, name: STEPS[step].name, who: waiting ? 'you' : STEPS[step].who, open, other,
           tip: biJoin([...head, body, OTHER_WAYS, ...notes], '\n'), countTip: COUNT_TIP, otherTip: OTHER_NAME_TIP }
}
