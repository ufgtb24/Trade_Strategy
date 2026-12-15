# 去掉处理清单与改版报告的代码；事实核对改核题与说明

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-15 parallel-tickets ticket-21 @ worktree impl/21-retire-checklist-and-report
Blocked by: 06, 07, 09, 10, 15

## Purpose

旧流程的处理清单与改版报告从代码里拿掉；它们算的、新流程还要用的数留成命令；出题前的事实核对改成核对要上页面的题与贴在旁边的说明，「交给他的事实错了」这一类照旧有人管。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§3.3；§6.3 第一句；§6.4（处理清单的标记与核对、改版报告的生成去掉或改写）；§4.3「完整记录照旧落盘」与交还那几句的「改了几处」；§3.1 挑图来源「新一版变了的买点」；§6.1 表 D 类。
- 前置的缘故：处理清单的标记现在还被账本挂「不再作数」、回不来的写法核对、开头判断读着，09 与 07 先把它们改成不读清单，本票才删得掉。
- D30。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第一节第 3 行。

## Inherited Direction

- 共用执行边界全部。
- **核不过的那道题不上页面，修正后再上**（§3.3）。防 D 类：他照着错的前提做选择。
- **事实核对代理照留**，不低于 opus（共用边界 11）。
- **去掉的每项检查**，它防的错在新流程里由谁管要写明（照 §6.1 表）；没处管的不删、开问题文件。防：删检查时把它防的错一起丢掉。
- **完整记录照旧落盘**（§4.3：重放和找毛病代理要读）：改版报告去掉，一轮的完整记录仍要有。

## What to build

- 删处理清单的标记模块与依赖它的检查；删改版报告的生成，保留完整记录落盘所需的部分。
- 改版报告里新流程还要用的计算留成命令：新一版相对上一版变了的买点（§3.1 挑图来源之一）；这一轮改了几处（交还那几句）；样本结论翻转按原因拆开（app 改的 / 他改标注造成的，交还那几句）。
- 出题前的核对改成：摆题、贴说明之前要有事实核对结果，核对对象是待上页面的题与说明；核不过的不上页面。
- 事实核对代理定义与 `references/agents.md` 里它那一段改核对象。
- 测试同步删改。

## Scope and exclusions

- 逐天判读代理在 11；`checklist.md`、`report.md` 两份说明已由 02 删。

## Acceptance criteria

- [ ] 代码与 skill 里找不到处理清单标记、改版报告生成的现行调用。
- [ ] 测试：没有事实核对结果时摆题命令拒摆；核对报了问题的那道题不上页面，修正后再核能上。
- [ ] 留下的两条命令在旧 4 轮副本上给出的「变了的买点」「改了几处」与改前改版报告里的对应数逐项一致。
- [ ] 去掉的每项检查与「它防的错现在由哪里管」列成表进完成记录。
- [ ] 重放（04）旧 4 轮：不同之处都能由删掉的项解释。
- [ ] 无人审：全部可机检。

## Validation responsibility

- 无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 02 合回时补（parallel-tickets，ticket-02，调度同意）：「样本结论翻转按原因拆开」也留成命令。出处：`.scratch/annotation-path2/spec.md` 1.12「只报不拦」（2026-11-09 他定，拍板层）「下一版把结论翻转分开报『app 改动造成的』和『你改标注造成的』……让你看得见 compare 是怎么变绿的」；新 spec §4.3 与采用表都没列，02 把用意落进 SKILL.md「交还」，计算现在在改版报告生成里。另：`check.py selfcheck` 的「还没对到 node 的特征」一项读 `.plan.md` 的覆盖，删清单标记时要给它换判据（见 02 完成记录）。
- 2026-12-14 05 合回时补（parallel-tickets，ticket-05）：处理清单与改版报告的代码（`revision.py`、`round_checks.py`）仍按 `source == "picked"` 认他的反馈，题带出的作答（`source: asked`）在那边当盲看标记读（详见票 15 的同日 Comment）；留成命令的数若要数他的反馈，用 `store.own_feedback`，不照搬 `== "picked"`。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：`changes.pattern_changes` 多了 kind `drafted` 的项（会话代写的一批：id 题号、batch、target、of、items），不算他的改动。`revision.round_digest` 的「上一轮以来的变化」照通用写法把它写成一行「drafted `q-…`：`definition`」，看不出改了哪个定义；改 revision.py 时写成「会话代写（起草题 q-…）：pattern X / 特征 Y 的定义」，留成命令的「这一轮改了几处」也不把它算成他的改动。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：只做一件事的一轮现在定格时记（`freeze.py --single-task cut|tuning`，round 文件 `backlog.single_task`）；`backlog.Round.only_round` 另外仍认处理清单的 `@only`（经 `round_checks.only_round`），开头判断「新开一轮（只改切法）」那句也还提清单开头写 `@only cut`，`ledger.freeze_round` 核 `--single-task` 取值用的是 `plan_marks.ONLY_KINDS`。删处理清单时把这三处一起处理，只留定格的记法。走完时的检查已由 `check.py handback` 接手「每条还在买的反馈有去处」（原来靠处理清单「每一句都有去处」兜着）。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：贴在页面上的说明存在 `<轮次目录>/<P>/remarks/`（读 `remarks.read`；写只经 `scripts/remarks.py write` / `remark`，落文件只在 `remarks.write` 一处）。事实核对要核的「说明」就是这些，核不过不上页面的闸接在 `remarks.write`（或命令）里。交还那几句的内部词已由 `check.py handback --text` 查（`backlog.check` 第 8 项）。
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：删改版报告时，定格拦「还有没走完的一轮」的判法（`revision._unfinished_rounds`，现在只认 `.report.md`）要改成认交还记录 `.handback.md`，和 `tool_fixes.open_rounds` 同一认法（07 若先改步的存法就照 07）。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：`check.py` 两句检查不过的提示改成「漏做的补上重跑；检查本身错了用 `move_out.py` 挪出去，其余照常走」，删清单的检查时保留这层说法、不加放行开关（16 有测试核参数）。交还前的检查多了第 9～11 项（回来的那一处有着落、第二次要有 `deferral` 题、挪出去的反馈这一轮不准改），挪出去的那一处免第 2、5 项；交还那几句里「几处挪到下一轮」仍由 `check.py handback` 报，「这一轮补做了什么」由会话写一句、没有计数。删改版报告时：定格的「没走完」改认 `.handback.md`（19 已登记），提前结束的一轮同样只有 `.handback.md`；`move_out._open_round` 也认 `.report.md`，一并去掉那半句。
- 2026-12-14 07 合回时补（parallel-tickets，ticket-07，合回 bd9bdb40）：`revision._unfinished_rounds`、开头判断、总览、`move_out`、`tool_fixes` 已统一认 `round_step.closing`（交还记录或旧流程 `.report.md` 在即走完）——上面 19、16 登记的那一处已做；`.report.md` 的存在性判断在旧 4 轮迁移之前不能去掉（主目录 4 轮都只有它）。续跑（`round_checks.resume`）已不读处理清单（不再调 `before_asking.presence_problems`），本票不用再改它；开头判断里剩下讲清单与报告的话（「清单第一行写明……」「清单开头写 `<!-- @only cut -->`」「问用户：上一次我有没有把改版报告交给你」）、`round_state.py` 打印的处理清单 / 报告两行仍归本票（旧步号已由 07 去掉）。round 文件按名字认（`round_step.round_paths`）与按内容认（`round_files` / `_unfinished_rounds`）还各有一份，删清单时可一起看要不要收成一份。
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：逐天判读已换成新流程，见 `references/agents.md`「逐天判读」一节与 `scripts/days.py`，不再产出 `<stem>.unjudged.md`。为此 11 已改掉 agents.md 里只讲逐天判读的几处：开头一句，「答题之后才发现缺核对」里半句，并删掉「出题前的检查拦下时」表里逐天判读那一行。事实核对那几段没动。旧清单流程里只为逐天判读留的代码，新流程已不用，删清单时一并去掉：`before_asking.asked_unjudged`、`unjudged_path`、`parse_unjudged`、`unjudged_problems`，`round_checks.py` 里调 `unjudged_problems` 的那一处，`plan_marks.unjudged_token` 与 `unjudged:<反馈编号>` 记号。
- 2026-12-15 09 合回时补（parallel-tickets，ticket-09）：
  - 前置里「回不来的写法核对不读清单」只做了一半。脱开清单与账本的是「撑不撑得住」：`round_checks.definition_supports` 只认 pattern 定义里现在还有的那句，`ledger <where>` 一律撑不住。出局清单里有哪几处回不来的写法，仍然只从 `.plan.md` 的 `@outbound` 块读，09 没给它另找住处。删清单时二选一：这道检查随清单一起去掉（spec 新流程里没有机检的出局核对，J 类靠 SKILL「能回来是默认」与 §4.7 的问题兜着），或者另定一个住处。
  - 「账本挂不再作数」已不读清单：`ledger.set_tag` 与 `tags_now` 只看 `counts` 现在的值。只剩 `plan_marks` 的 `@redefined` 还在算「第二段这条答了没有」。
  - 开头判断认改切法，读的是待办上的 `single_task: cut`（`round_checks.pending_cuts`），不读清单。清单、走完里的待办编号，新账本写 `pending:<待办编号>`，旧账本的 pending 行照旧写 `pending:<where>`（`round_checks._todo_tokens`），随清单一起删。
  - `retranslate.item_mark` 与读法的指纹仍借用 `plan_marks.line_mark`。删 `plan_marks` 时把这个函数挪到别处，算法不能变：账本里已存的指纹要对得上。
