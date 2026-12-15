# 进度一格与续跑：现在第几步、该谁做什么，断了从哪接

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-07 @ worktree impl/07-progress-cell
Blocked by: 05

## Purpose

他两轮之间只开着页面，也知道现在到哪一步、下一步谁做什么、自己还能做什么；会话断了或被压缩后，照磁盘上记的这一步接着走，不凭印象。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§1.2 四步、次序与「开着的轮」；§1.4 别的做法写进悬停；§7.1「进度显示」；§6.1 表 P 类（续跑照磁盘状态判）；用户故事 2、4。
- D2；`path2_web/GLOSSARY.md:103`（「下一步」那一格）。

## Inherited Direction

- 共用执行边界全部。
- **落在页头已设计、还没做的「下一步」一格**，不另起一套（§7.1）。
- **步数按他的感受算**，不显示内部步骤号与内部词（§1.2）。防：他不知道现在该谁做什么。
- **D2 是 `owned`、待用户过目**：照候选名做，25 上线前给他看；`blind`、`review` 不做，词表里 `review` 词条不动（D2）。
- **续跑照磁盘状态判**，不凭会话记得什么（§6.1 P 类）。防：压缩后凭印象做事。
- **一轮只定格一次**（§0，脚本拦）照旧。

## What to build

- 一轮现在在哪一步的存法（轮次目录，两台都看得到）与会话侧命令：开轮、出题完、答题完、改版完、交还时写；没开轮时是第 1 步「看图」。
- 开头判断与续跑改按新流程判：新开还是续跑、续跑从哪一步接、先做什么；读这一步的记录与答题那一块（05），不再读上一份改版报告与处理清单。两轮之间待合的修改、没修完的毛病由 19、17 各往开头判断里接一行。
- 后端只读投影；页头那一格写 `step k/4`、步名、该谁、没答的题数；悬停写这一步做什么、做完怎么告诉会话、还能做什么及各适合什么情况（§1.4 的三种别的做法）。
- skill 文字：02 骨架里写到各步的地方调这条命令；`resume.md` 里命令名与结论的认法（一两行）。

## Scope and exclusions

- 不改页头其余的格子；会话每条消息开头那句白话由 02 写。
- 删旧开头判断里只为处理清单、改版报告服务的部分归 21；本票只让开头判断不再依赖它们。

## Acceptance criteria

- [x] 单测与 vitest：各步写进去后，页头显示对的步、该谁、题数；没开轮显示第 1 步。
- [x] 开头判断（临时轮次目录上构造）：没有开着的轮 → 新开；定格了、题没摆完 → 续跑从出题接；题摆好等他答 → 停在答题；改版做到一半 → 续跑从改版接；交还过 → 新开。判断不读改版报告与处理清单。
- [x] e2e（临时后端）：切几步，页头跟着变；悬停中英两版齐。
- [x] 未安排人审：说法看不看得懂；原因：步名 25 上线前由他过目（D2），其余写法上线后由 SL-V2 看（两轮之间只开着页面时知不知道下一步）。

## Validation responsibility

- 无收口；为 SL-V2 的进度一项交付量得了的东西。

## 完成记录

合回提交 `bd9bdb40`（本票分支尖 `6f30d871`）。全量与页面测试挑选在 `0b06a593`（调度分支 `caa76db5` 合进来之后）上跑；之后加了 `.scratch/` 下的证据，并在 `297faee9` 给 SKILL.md 四处半句标上防的类，为此在 `297faee9` 上重跑了全量（结果见 `tests.md`）；页面测试只挑 `path2_web/`、前端等路径，SKILL.md 不在其中，没重跑。证据在 `evidence/07/`：`tests.md`（测试结果）、`compat.md` 与 `compat.py`（两台机器兼容核对，脚本是当时命令的留底）、`review-standards.md` / `review-spec.md`（两轴代码审查）。

**做了什么**

- 步的存法与「开着的轮」的唯一认法：新模块 `path2_web/annotation/round_step.py`（格式写在模块说明）。
  - 开着的轮 = round 文件在、同名的交还记录 `.handback.md` 与旧流程的 `.report.md` 都没有（`closing` / `open_rounds`）；合工具修改（`tool_fixes.open_rounds`）、挪出去（`move_out._open_round`）、定格拦没走完的一轮（`revision._unfinished_rounds`）、开头判断与轮次总览（`round_checks`、`round_state.py`）都改用它。只有交还记录的一轮（照常交还、提前结束）现在算走完，下一轮定格不再被拦（19、16 登记的那一处）。
  - 四步：没有开着的轮、没记开轮 → 第 1 步；记了开轮还没定格、或定格了没记过别的 → 第 2 步；记了 `asked` → 第 3 步；`answered` / `revised` → 第 4 步；交还 → 第 1 步。
  - 两种记录，都不以 `.json` 结尾、不放日期打头的子目录：开轮记号 `<轮次目录>/<P>/opened.yaml`（按 pattern 存，定格前没有 round 文件；三个出口：定格写下 round 文件时 `revision.start_round` 去掉、定格没做成提前结束时 `move_out.end_early` 去掉、他改主意时命令 `cancel` 去掉；兜底：早于最后一轮交还的记号不作数）；一轮的记号 `<R>.steps.yaml`（`marks: [{mark, at, machine}]`，只往前记，可跳过，往回记拒）。开轮记号不算开着的轮（之后还要合工具修改、定格）。
- 会话侧命令 `.claude/skills/annotation-round/scripts/round_step.py`：`opened <P>`、`asked <R>`、`answered <R>`、`revised <R>`、`cancel <P>`、`show <P>`。
- 开头判断与续跑（`round_checks.opening` / `resume`）改按新流程判：续跑照记的步给结论（第 2 步出题中带这一轮已摆几道、第 3 步答题带这个 pattern 还有几道没答、第 4 步改版中带 app 改没改过、`revised` 后只差交还前的检查），不再读处理清单与改版报告的内容；还没到改版 app 却改过或建出来了，结论末尾点出来；新开的结论照 SKILL 第 2 步的先后（先记开轮、办待合的工具修改、记话，再定格，定格后挑图时才看没标过的股票）；判断依据第一行接上 `tool_fixes.status_line`（19 要的那一行；`round_state.py` 取主目录的 git，同 `tool_fixes.py`）。结论里残留的旧步号去掉了号（「清单第一行写明……」「改版中和 app 一起修」），讲清单的话留给 21。
- 后端 `GET /progress`（只读投影，`{patterns: {<P>: {step, round, last, problems, problems_bi}}}`）；`.claude/rules/ui-tip-bilingual.md` 的 `_bi` 字段清单加了它。
- 页面：顶栏新一组 `next`：`step k/4`、步名（`look` / `asking` / `answer` / `revising`）、该谁（`you` / `skill`）、`questions n`（这个 pattern 还没答的题，判法同 questions 页签）；悬停写这一步做什么、做完怎么告诉会话、还能做什么（中英两版）。当前 pattern 没有轮在走、别的 pattern 有时，显示那个并写出它的名字（浅灰底、自然字体）。窗口重新拿到焦点时重取；取失败写 `load_failed`。`annotate/progress.ts`（纯函数）、`stores/progress.ts`、`components/TopBar.vue`。
- skill 文字：`references/resume.md` 重写开头判断的认法、新加「记下走到哪」（五条命令）、19 的占位换成实有的那一行（17 的占位照留）；SKILL.md 在开头判断给出新开、开轮消息发出、他说答完了、记完账四处各加半句「记一笔」，删了「一轮四步」里我先前加的一句总说明，索引里删 07 那一行、resume.md 那行状态改为现行；README 删「页头一格还在做」、说明那一格写什么；`freeze.py` 开头的旧步号改成第 2 步；包说明加 `round_step` 一条。
- e2e `path2_web_ui/e2e/progress-cell.spec.ts`；`dev-ui-replication` 三张截图基准随顶栏多出的一格重生成（差异只在顶栏那一格）；`.test-suite-e2e` 重写。

**验收**

1. 单测与 vitest：`tests/path2_web/test_annotation_round_step.py`（四步、开轮记号三个出口与兜底、只往前记、拒的各种情况、写坏不覆盖、几轮开着、开着的轮各处同一认法、命令行、`/progress`）；`path2_web_ui/tests/components/TopBar.next.spec.ts`（各步显示对的步、步名、该谁、题数；没跑过 / 没选 pattern 显示第 1 步；别的 pattern 有轮在走时显示它与名字；悬停两版；焦点重取；取失败）。
2. 开头判断（临时轮次目录）：`test_annotation_round_checks.py` 的 `test_opening_follows_recorded_step`（没有开着的轮 → 新开；定格了题没摆完 → 续跑第 2 步；记了出题完 → 停在第 3 步；记了答题完 → 续跑第 4 步；交还 → 新开），`test_resume_follows_recorded_step`（各步结论与依据、改版前 app 改过），`test_freeze_clears_the_opening_mark`；处理清单与报告草稿写成读不出的样子，结论不变（不读它们）。
3. e2e（临时后端）：没开轮 → 1/4 look you；记开轮 → 2/4 asking skill；定格、摆一道题 → 仍 2/4、questions 1；记出题完 → 3/4 answer you；记答题完 → 4/4 revising skill；交还 → 1/4；悬停 en / zh 两版齐。
4. 未安排人审：照票面（见下）。
5. 共用边界 10（两台机器）：`compat.md`。旧代码（分叉点 3b4d270a）见到 `opened.yaml`、`<R>.steps.yaml` 不当 round 文件、不报错、不当开着的轮；新代码读现有 4 轮与旧代码一致（都走完、第 1 步）。本票没往标注里加记录，标注批次重放不涉及。
6. 测试：全量 ok=214、known=5（都已登记）；页面测试挑中全部 62 个，ok=61、known=1（已登记）。主目录轮次目录只读跑开头判断：新开（只改切法），第 1 步。

**代码审查**（两份报告在 `evidence/07/`）

改了：问题句两版只写一处（`round_step.Status.problems_bi`，后端直接用）、中文全角标点、「读不出（读不出…）」重复；`record` 机器名不合格抛 `ValueError` 写进说明、`steps_path` 补说明、`progress.ts` 去掉还没发生的「上线前他过目」；单轮取步收成 `status_of`（续跑、总览都用它）；机器名用 `config.MACHINE_PATTERN`；`-1` 当「读不出」改成 `None`；一轮的记号与步号同名（step）改成 `mark` / `marks`；会话用的步名与该谁收进 `round_step.STEP_WORDS`；删了只有证据脚本用的 `Status.to_dict`；弯撇号改直撇号。Spec 轴：记一笔写到各步发生的那一条里（SKILL.md 四处各半句，见上；共用边界 13 说「至多一两行」，票面要求「写到各步的地方」，照票面）；新开的结论改按第 2 步的先后；开轮之后、定格之前页头显示第 2 步（新加开轮记号，见上）；当前 pattern 没有轮在走时显示别的 pattern 的轮（见上）。

没改（坏味道，写理由）：`stores/progress.ts` 的取数、请求计数、焦点重取照 `stores/questions.ts` 的写法——两处各管各的接口，抽一个共用的取数器只为省十几行，换来两个 store 共用一套生命周期，不划算。round 文件的认法（按名字 / 按内容）仍有几份：`round_step` 按名字认、`revision._unfinished_rounds` 与 `round_checks.round_files` 按内容认（revision 的测试用 `r1.json` 这类名字），正常运行时一致；收成一份要动 revision / round_checks 的测试口径，归 21 删清单时一起看。步名词性不一（`look` / `answer` 是动词、`asking` / `revising` 是进行时）：D2 的 `owned` 候选，照用，25 给他过目时一并说。悬停「还能做」写了四种（比 spec §1.4 多「工具或 skill 不顺手 → 说『这里不对』」），与 SKILL.md「他还能做什么」一致，照留。

**改了的共享机制与先前结论（给后续票）**

- 「开着的轮」只在 `round_step.closing` / `open_rounds` 认；`.report.md` 的存在性判断在旧 4 轮迁移之前不能去掉（主目录 4 轮都只有它）。`revision._unfinished_rounds` 已认交还记录（19、16 登记给 07 / 21 的那一处已做）。
- 续跑不再读处理清单（`before_asking.presence_problems` 不再被续跑调用）；开头判断里剩下讲清单的话（「清单第一行写明……」「清单开头写 `@only cut`」「问用户：上一次我有没有把改版报告交给你」）与 `round_state.py` 打印的处理清单 / 报告两行留给 21。
- 开头判断与续跑的输出变了（结论措辞、多一行「工具修改:」读的是 checkout 所在仓库主目录的 git）：本票没跑 04 的重放；预计 `open`、`state.frozen`、`state.planned` 几步会比出不同，原因就是这几处输出改了，由 24 核。重放按 `<stem>.` 把这一轮的会话文件在 `outbound` 之前拷进去，`later` 里没有 `.handback.md` 与 `.steps.yaml`：重放新流程的一轮时，`state.planned` 会读到这一轮最后的记号和交还记录（旧 4 轮没有这两种文件，不受影响）。
- 新的磁盘接口（两台机器共用）：`<P>/opened.yaml`、`<P>/<R>.steps.yaml`；`round_step.py` 命令；`GET /progress`。
- 核对了用到这些的未开始票 17、21、24、25：条文仍成立；合回时在 17、21、24、25 的 Comments 末尾各补一条口径（17：开着的轮的认法、开轮记号不算开着的轮、resume.md 里 17 的占位怎么接；21：已统一的那一处、`.report.md` 不能先删、剩下归 21 的清单说法；24：重放预计的不同与 `later` 缺的两种文件；25：新词与两条未安排人审、第四种「还能做」），没改条文。

**agent 默认**

- D2（`owned`）：步名、该谁照候选做；`blind`、`review` 没做，词表没动。
- 实施中自己定的（不是决策）：开轮记号按 pattern 存、早于最后一轮交还不作数（兜底，防出口漏一处时交还后跳回第 2 步）；当前 pattern 没有轮在走时取名字排在最前、有轮在走的别的 pattern。

**界面新词（25 上线前给用户过目，共用边界 7）**：顶栏一组 `next`（词表 `path2_web/GLOSSARY.md` 「下一步」一格已有的键）；取值 `step k/4`、`look` / `asking` / `answer` / `revising`、`you` / `skill`、`questions n`、`load_failed`；数据字段 `opened.yaml` 的 `at` / `machine`，`<R>.steps.yaml` 的 `marks` / `mark`（`asked` / `answered` / `revised`），`/progress` 的 `step` / `round` / `last`。会话侧命令名 `opened` / `asked` / `answered` / `revised` / `cancel` / `show`。

**局限**

- 页头只在页面打开和窗口重新拿到焦点时重取，不轮询。
- 会话漏记一笔时页头停在上一步；没有加「没记就拦」的检查（改拦什么要问用户），靠 SKILL.md 各步的半句与 resume.md。
- 「工具修改:」那一行读 git；读不出时只写一行原因，不拦开头判断。
- 记了开轮之后会话断了、或他没回话就走了，又没人跑 `cancel`：页头一直写 `step 2/4 asking skill`，直到下一次开头判断（依据里有「开轮已记」那一行，照新开的做法接着走）或他改主意时去掉。

**写到共享位置的**：主目录本票票文件，17、21、24、25 的 Comments。真标注、主目录轮次目录、`datasets/` 没写；兼容核对的轮次目录副本与旧代码在 scratchpad。

未安排人审：说法看不看得懂；原因：步名 25 上线前由他过目（D2），其余写法上线后由 SL-V2 看（两轮之间只开着页面时知不知道下一步）。
未安排人审：当前 pattern 没有轮在走、别的 pattern 有时，页头显示那个 pattern 的轮并写出它的名字（为用户故事 2「两轮之间只开着页面时也知道下一步」定的页面行为，对不对只有他判断得了）；原因：25 上线时告诉他，上线后由 SL-V2 看。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写；步名的过目照 spec D2「上线前他过目」放在 25。
- 2026-12-14 发布后、开工前修订：开头判断与续跑原本没有票接（02 只写说明、21 只删），并进本票。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：开轮时还摆着的题与各积压数写在 round 文件的 `backlog` 键（`open_questions`、`counts.open_questions` 等，格式见 `path2_web/annotation/backlog.py` 模块说明「开轮的积压数」）；页头「下一步」一格要的没答题数是此刻的数，照旧用 `questions.unanswered`，已结束的题（`Reading.ended`）不算。第 4 步走完的命令现在是 `check.py handback <R>`，全过并带 `--text` 时存 `<R>.handback.md`，开头判断「这一轮走完了没有」可以认它。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：回答记录多了 value `wrong`（说明上的「不对」，question 是说明编号 `x-…`），不是题的作答：数没答的题照前端 `annotate/questions.ts` 的 `openQuestions` / `answeredKeys`（已跳过 wrong），自己从回答记录数时要跳过它。答题那一块里还摆着的题下面会画贴在它旁的说明（`components/RemarkItem.vue`），不是题。
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：开头判断里「两轮之间待合的修改」那一行用 `path2_web/annotation/tool_fixes.py` 的 `status_line(repo, rounds_dir)`（等撤几条、最近一份还没回话的说明、还在修几条；会话命令 `tool_fixes.py status`），接进开头判断后把 `references/resume.md` 里「由票 19、17 各接一行」的占位改掉。开着的轮的认法在 `tool_fixes.open_rounds`（任一 pattern 有 round 文件、同名 `.handback.md` 与 `.report.md` 都没有；16 确认提前结束的一轮也存 `.handback.md`），本票的合、撤照它拒；步的存法定下后别让两边各认各的。另：`revision._unfinished_rounds`（定格时拦「还有没走完的一轮」）仍只认 `.report.md`，新流程第一轮交还（只有 `.handback.md`）之后再定格会被拦。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：提前结束的一轮（`move_out.end_early`）也存 `<R>.handback.md`、没有 `.report.md`，这一轮就此交还、回到第 1 步；开头判断、续跑与定格的「没走完」（`revision._unfinished_rounds`、`round_checks` 的开头判断、`round_state.py` 的总览）现在只认 `.report.md`，改按新流程判时把有 `.handback.md` 的当走完，否则提前结束之后下一轮定格被拦（与 19 登记的同一处）。挪出去的命令只在开着的轮里收（`move_out._open_round`：round 文件在、没有 `.handback.md` 与 `.report.md`），「这一步」有了存法后，开着的轮的认法统一到它。只做一件事的一轮与提前结束的一轮之后，上一轮的 `backlog.carried` 接着列回来（`backlog._carried`），开头判断里「上一轮挪出去的回来了」照定格打印的读。
- 2026-12-14 完成（parallel-tickets，ticket-07）：合回 bd9bdb40，完成记录见上。
