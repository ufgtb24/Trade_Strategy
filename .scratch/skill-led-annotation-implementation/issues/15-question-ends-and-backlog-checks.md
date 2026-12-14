# 题怎么结束、反馈不悄悄挂着、积压怎么盯

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-15 @ worktree impl/15-question-ends-and-backlog-checks
Blocked by: 03, 06, 08

## Purpose

他的题只在他答了、他说不问了 / 先放着、他后来的话盖掉了时才结束；每条还在买的反馈交还时必有去处；没答的题、待办、挪出去的处一轮轮涨了会被看见。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§4.2 全节（脚本算的第四种、题换图、没答的那一处不改、还在买的反馈必有去处、走完时的检查、拦 / 放例子）；§4.5；§4.6；§4.7「挡掉他的正样本时也成题」；§1.5「按设计不碰的反馈不计连着两轮」；用户故事 19～22、55、56。
- D8、D9、D10、D31、D34。

## Inherited Direction

- 共用执行边界全部。
- **skill 不凭自己的判断关题**（§4.2）。防 B 类：会话觉得「不要紧了」就放掉他的题（11-18 那次第 2 轮报告末 4 道方向题，流程里没有一步去读，丢了）。
- **逐天题问的那天这一版已不买，由脚本算**：题自然没了，交还时报天数（§4.2）。
- **题举的图这一版变了**，题照留、由会话换成看得出差别的图；处处看不出差别的照摆并注明「这一版这里已不买，你这句以后碰到时按哪种」（§4.2）。防：app 一改题就悄悄消失。
- **没答的题牵涉的那一处这一轮不改**，照上一版（§4.2）。防：skill 先按自己的读法改了，题留着也等于替他答了。
- **还在买的反馈必有去处**：四样缺一样自动成题；连着两轮改了还在买的成题（D8）；只做一件事的一轮里按设计不碰的不计（D31）。
- **会话定的数值上限挡掉他的正样本时成题**（§4.7、D34）。
- 这些是管「记下什么、判成什么」的检查（§5.7 的分类，标记由 20 统一加）。
- **跨轮计数**（D9）写进轮次文件，任一数连着两轮涨记成一条毛病（03 的命令）；**待办**到期那轮开头做掉或成题，过期两轮记成毛病（§4.6、D10）。

## What to build

- 走完时的检查（§4.2 末）：每道提过的题要么还摆着没答、要么有一种结束方式带依据（他的原话或脚本算出的）；每处挪出去的都进了下一轮要做的事；每条还在买的反馈都有去处。
- 脚本算的结束（逐天题那天已不买）与交还用的天数。
- 自动成题：还在买却没有去处的、连着两轮改了还在买的、会话上限挡掉正样本的（用 06 的题型）。
- 「没答的那一处这一轮不改」的检查：比改版前后，碰到没答题那一处的改动报出来。
- 每轮开头的累积计数（§4.5、D9）写进轮次文件；连着两轮涨的记成毛病；待办到期列出、过期两轮记成毛病。
- 交还那几句里归本票的数：还剩几道题没答、其中几处等答了再改、这轮做了哪几条待办、会话定的数值上限有没有新加或改了的（§4.3、§4.7）。
- skill 文字：05 那份「题与回答」里补上题怎么结束、换图；SKILL.md 走完那一步一行。

## Scope and exclusions

- 前两种结束在 05；被他的话盖掉而结束的判法在 13；挪出去本身在 16。

## Acceptance criteria

- [x] §4.2 的拦 / 放例子各一条测试（临时轮次目录与账本副本上构造）：第 2 轮报告末 4 道方向题下一轮没摆出也没有结束方式 → 拦；会话照自己的读法改了「支撑不稳」而那道题还挂着 → 拦；他点「先放着」→ 进待办、带原话、题撤下；CAPR 2025-12-15 这一版不再买 → 题没了、计入天数；一条反馈没改、没题、没待办、没挪出去 → 拦。
- [x] 只做一件事的一轮里按设计不碰的反馈不计「连着两轮」。
- [x] 计数连着两轮涨、待办过期两轮，各记成一条毛病。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无收口；为 SL-V4 交付每轮开头的计数（上线后看，票外）。

## 完成记录

合回提交 `7772cc4c`（本票分支尖 `a29c435b`）。全量与页面测试挑选在 `2d4cc887` 上跑（调度分支到 `8956e902` 已合进来，含票 12）。证据在 `evidence/15/`：`review-standards.md` / `review-spec.md`（两轴审查原文与处理）、`compat.md` 与它用的 `compat.py`（两台机器兼容）、`replay.md`（04 的重放，旧 4 轮）、`tests.md`（全量、页面测试挑选、相关测试）。

**做了什么**

- 题的结束记录（`path2_web/annotation/questions.py` 末节「题的结束」）：给还摆着的题写一条 `<P>/questions/<本机日期>-<题号>.<机器名>.end.json`（带写的机器名，两台同一天结束同一道题不撞名），三种：`superseded`（他后来的话盖掉：原话、他说的日子、出处）、`unbought`（逐天题那天这一版不再买：股票、日子、轮）、`replaced`（换图：接替的题号）。一道题只结束一次；`replaced` 写前核接替题问的是同一件事（同题型、晚于它摆、两道都贴着图，该不该买的题同股票同毛病，选择题「关于哪件事」一字不差）。读题时有结束记录的挪进 `Reading.ended`，不再算摆着。
- 积压与去处（新模块 `path2_web/annotation/backlog.py`，模块说明写全了口径）：
  - 交还前的检查 `check`：先把这一版不再买那天的逐天题写成 `unbought`，再核七项——开轮时摆着的题都还摆着、答了或有结束记录（读不出的题文件也拦）；点了「先放着」的进了待办；每条还在买的他的反馈有去处（这一轮改了、牵涉它的题没答、有管它的待办、这一轮挪出去了、他对它的升级题答了接受或当天看不出），没有的拦、要摆 `orphan`；连着两轮改了还在买的要有 `escalation`；这一轮改动挡掉的正样本要有 `collision`；没答的题（逐天题除外）牵涉的反馈，账本里引它的条件或读法在题摆出之后改了的拦；挪出去的那一处记的轮次要是 `<P>/<round 名>`。不拦、列进「要做的」：题举的图这一版变了（换图）、没答的题牵涉的反馈买点跟着别的改动变了、到期还没做的待办。全过时带交还那几句存成 `<R>.handback.md`（已存过的不覆盖）。
  - 交还那几句里的数：还剩几道没答、牵涉哪几条反馈、这一版不再买的几天、这一轮做掉的待办、会话定的数值上限新加或改了的、挪出去几处。
  - 「这一轮改了哪条反馈」按账本认：定格前原样 `<R>.mapping-before.yaml` 与现在的 mapping 里，会话段条件、读法引到这条反馈（`from`、`lines`）的有变化（不看 `at`、原因标签）。
  - 「题对到哪条反馈」按位置认：题贴着的那天落在反馈的股票和起止里。
  - 他的反馈 = `store.own_feedback`（他挑的、答「不是」的作答），减去他说过不再作数的（账本 `counts <反馈> = no`）。
- 定格（`ledger.freeze_round`、`freeze.py`）：round 文件多 `backlog` 键（定格时刻、只做一件事的一轮做什么、还摆着的题、待办、到期的、过期两轮的、上一轮挪出去回来的、八个数，数不了为 null），打印到期的待办、回来的那几处、各数；数连着两轮涨、待办过期两轮，各记一条 `counted` 毛病（同一件没修完不重记）。「连着两轮以上没改好的反馈」只数他写下那条之后定格的轮（按各轮快照截标注看那时有没有它）。`--single-task cut|tuning` 记下只做一件事的一轮（旧流程处理清单的 `@only` 也认）。定格时还摆着的题贴着的股票也跑买点；快照与上一轮恰好一样的新一轮也存定格前原样（重跑照旧不存）。
- 毛病记录（`tool_bugs.py`）：第四种来源 `counted`（开轮脚本数出来的，`record_counted`）。
- 账本（`ledger.py`）：待办可带 `question`（「先放着」的那道题）、`feedback`（管哪几条反馈）；`ledger.py todo add --question --feedback`。
- 命令：`check.py handback <R> [--text 文件]`；`question_end.py superseded|replaced`（superseded 的原话在对话记录或标注那条记录里逐字找得到才写）。
- 05 合回时补的对齐：反馈来源三分（他的反馈 `own_feedback`、盲看标记 `blind_mark`、答「是」的作答）在 `revision.py`（`feedback_kind`）、`round_checks.py`、`standardized.py`、`feature_checks.py`（按特征分组里作答自成一格 `asked`，单列、不进因它失败）、前端 `annotate/hints.ts`（`feedbackSource`）一起改。
- `round_checks.only_round` 改成公开名；开头判断「新开一轮（只改切法）」给的定格命令带 `--single-task cut`。
- skill 文字：`references/questions.md` 补题怎么结束（四种）、换图、交还前的检查（拦什么、怎么办）、只做一件事的一轮；`SKILL.md` 第 4 步走完那一行改成 `check.py handback`、索引一行、删「还没做出来的」里 15 一行，另在「只做一件事的一轮」第一条补了半句「定格时带 `--single-task cut` / `tuning`」（共用边界 13 的擦边：只调参的一轮没有开头判断给命令，会话读到 questions.md 时已经定格完，不写在这里 D31 对调参轮不生效）；`references/ledger.md` 待办命令的用法行加两个参数（这条命令唯一的用法表）。

**验收**

1. §4.2 的拦 / 放例子（`tests/path2_web/test_annotation_backlog.py`，临时轮次目录与账本副本）：第 2 轮报告末 4 道方向题没摆出也没结束 → 拦（`test_lost_questions_from_the_opening_are_stopped`；模拟法是删题文件，只在文字里问、从没摆上页面的这道检查查不出）；会话照自己的读法改了「支撑不稳」而那道题还挂着 → 拦，他答了放（`test_changing_the_place_of_an_unanswered_question_is_stopped`，读法题与 orphan 题各一遍）；「先放着」→ 要待办、带原话、题撤下（`test_later_goes_into_a_todo_and_leaves_the_page`）；CAPR 那种逐天题那天不再买 → 题结束、计入天数（`test_a_day_no_longer_bought_ends_its_question_but_a_charted_reading_question_stays`，逐天题题型还没有，测试里拿 buy 顶替）；一条反馈没改、没题、没待办、没挪出去 → 拦，五种去处任一放（`test_feedback_still_bought_needs_somewhere_to_go`）。通过。
2. 只做一件事的一轮里按设计不碰的反馈不计「连着两轮」：`test_escalation_after_two_changed_rounds_and_only_rounds_are_skipped`（定格记法、清单记法各一遍）、`test_stuck_feedback_skips_untouched_feedback_in_an_only_round`。通过。
3. 计数连着两轮涨、待办过期两轮各记一条毛病：`test_rising_counts_and_overdue_todos_become_one_bug_each`。通过。
4. 无人审：全部机检。
5. 共用边界 10（`compat.md`）：旧代码读到 `counted` 毛病、带链接的待办都报错不读；round 文件的 `backlog` 键旧代码不看；结束记录在旧代码里报成读不出的文件（页面 `unreadable` 标出），那道题在没更新代码的机器上仍显示为没结束。本票不改标注批次。
6. 重放（`replay.md`）：旧 4 轮在分叉点与本票代码上各跑一遍，不同都由定格多出的积压几行、round 文件多出的 `backlog` 键、报错栈里的行号解释；摘要、升级、出局、清单与自检逐项相同（来源三分对齐在旧数据上没有影响）。

**改了的共享机制（给后续票）**

- 题目录里多了结束记录文件；`questions.read` 的 `Reading.ended`；`end_question`、`end_problems`；常数 `DAY_TYPES`（逐天题的题型，现在为空，票 11 加）。
- round 文件 `backlog` 键（格式见 `backlog.py` 模块说明「开轮的积压数」）；`<R>.handback.md`；`ledger.freeze_round` 的 `single_task` 参数。
- 毛病记录来源 `counted`；待办键 `question`、`feedback`。
- `revision.start_round` 的 `backlog` 参数；`revision.feedback_kind`；`round_checks.only_round`。
- `write_round_snapshot`：新一轮快照与上一轮相同时也存定格前原样。

**agent 默认与自己定的**

- D8 `ESCALATE_AFTER = 2`、D9 八个数与 `RISING_ROUNDS = 2`、D10 `OVERDUE_ROUNDS = 2`：照默认，待验证 · 检查（SL-V4 上线后看）。`STUCK_ROUNDS = 2`（「连着两轮以上没改好」的条数）同。
- 页面上贴的说明条数（D9 之一）：说明还没有存法，恒为 null，交给票 10。
- `after <一句话>` 的待办：没有机器判得了的到期，每轮开头都列进到期、永不算过期（会话自己判做没做）。
- 比先后：两边都到秒直接比；有一边只有日期（旧 round 文件没有 `backlog.at`）时按天比，同一天按往多报的方向取。
- 会话定的数值上限 = 会话段条件里带门槛、门槛不由样本定（`by` 空）、也不读定义里句子（`reads` 空）的。
- 只做一件事的一轮：连着两轮里，这种轮没改它的跳过、不断开（D31）；「必有去处」整项不查见下面「未安排人审」。
- 结果题（`orphan`、`escalation`、`collision`）同样受「没答的那一处不改」管，只有逐天题免（审查后改）。
- 未安排人审：只做一件事的一轮整项不查「必有去处」——D31 只说不计「连着两轮」，这是对它的引申（§1.5 这种轮不新加题，缺去处的办法正是摆 `orphan`，两条只能取一）。对错只有他判得了。
- 未安排人审：反馈的第五种去处——他对这条的升级题答了「接受」或「当天看不出」（账本 `escalation <反馈>` 为 accept / hindsight），交还时不再要求去处、不再摆 `orphan`。spec 只列四种；加它是为了不把他答过的题每轮再问一遍。对错只有他判得了。

**界面与数据的新词（25 上线前给用户过目，共用边界 7）**

- 数据：结束方式 `superseded`、`unbought`、`replaced`（字段 `quote`、`said`、`record`、`locations`、`symbol`、`date`、`round`、`by`），文件后缀 `.end.json`；round 文件 `backlog`（`at`、`single_task`、`open_questions`、`todos`、`due`、`overdue`、`carried`、`counts`、`problem`；数 `open_questions`、`oldest_question_rounds`、`todos`、`oldest_todo_rounds`、`handback_chars`、`notes`、`moved_out`、`stuck_feedback`）；`<R>.handback.md`；毛病来源 `counted`；待办键 `question`、`feedback`；定格参数 `--single-task`（`cut`、`tuning`）。
- 命令：`check.py handback`、`question_end.py`。
- 页面：按特征分组里作答的来源 `asked`（与 `picked`、`blind` 并列）。

**审查的处理**

见 `evidence/15/review-standards.md`、`review-spec.md` 末节。修了：悬空引用、`only` 改名词 `single_task`、重复的题型名与排序函数、三分判断收成一处、`replaced` 核同一件事、挪出去的轮次写法、结果题不再免、交还时核挪出去。没修：`DAY_TYPES` 为空与 `notes` 为 null（交给 11、10）、`closed` 用三元组、用户故事 56 不做成检查（问不问要读定义里有没有他的话，脚本判不了）、题对到反馈只按位置（题格式是 05、06 钉下的接口）。

**写到共享位置的**

- 主目录里只改了票文件（本票，以及 07、11、13、16、17、19、20、21、23、25 的 Comments）。真标注、真账本、主目录轮次目录没写；兼容核对只读了主目录 `outputs/annotation_rounds/new_step/2026-12-11-1.json`、写在 scratchpad。
- 给 ticket-10 发了消息：开轮积压数里的说明条数留给它填（位置与口径）。票 10 在做，它的票文件没动；兜底写在给 25 的条文里。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 05 合回时补（parallel-tickets，ticket-05）：会话侧 `revision.py`、`round_checks.py`、`standardized.py` 仍按 `source == "picked"` 认他的反馈，05 加的题带出的作答（`source: asked`，store 模块说明「题带出的作答」）在那边当盲看标记读：答「不是」的那条不进 issue 一节、不进「每条反馈」的去处与状态；附了话的作答（答「是」「不是」都算）在「每一句都有去处」里被列成要给去处的盲看标记（实测处理清单摘要、改版报告与 `_single_note_ids` 照常出、不报错）。前端 `annotate/hints.ts` 的来源标签反过来把作答全记成 picked（能不能共享另按 `isOwnFeedback`）；两边一起对齐。`feature_checks.py` 的按特征分组里它们暂归单列、不进「因它失败」。做「每条还在买的反馈交还时必有去处」时按 `store.own_feedback`（他的反馈：picked 与答「不是」的）、`store.blind_mark`（盲看标记）、其余（答「是」的作答）三分，哪些计数把答「不是」的并进来、哪些分开逐处定（D14 的防：skill 挑来问的日子和他自己挑的混在一起）。
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：
  - 待办在新账本 `user.todos`，每条有 `id`、`what`、`quote`、`when`（`next` / `round <轮次>` / `after <一句话>`）、`at`；读用 `ledger.load(<mapping>).user["todos"]`。`after` 的没有机器可判的到期，本票定怎么算。
  - 会话在对话里替他记下的页面题作答（`answer <题号>` 一处的值）不会让页面上那道题变成「答了」：`questions.answers` 只读页面。结束检查要把 `ledger.now` 里的 `answer` 值也算上。
