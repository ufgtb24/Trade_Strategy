# 进度一格与续跑：现在第几步、该谁做什么，断了从哪接

Status: ready-for-agent
Progress: in-progress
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

- [ ] 单测与 vitest：各步写进去后，页头显示对的步、该谁、题数；没开轮显示第 1 步。
- [ ] 开头判断（临时轮次目录上构造）：没有开着的轮 → 新开；定格了、题没摆完 → 续跑从出题接；题摆好等他答 → 停在答题；改版做到一半 → 续跑从改版接；交还过 → 新开。判断不读改版报告与处理清单。
- [ ] e2e（临时后端）：切几步，页头跟着变；悬停中英两版齐。
- [ ] 未安排人审：说法看不看得懂；原因：步名 25 上线前由他过目（D2），其余写法上线后由 SL-V2 看（两轮之间只开着页面时知不知道下一步）。

## Validation responsibility

- 无收口；为 SL-V2 的进度一项交付量得了的东西。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写；步名的过目照 spec D2「上线前他过目」放在 25。
- 2026-12-14 发布后、开工前修订：开头判断与续跑原本没有票接（02 只写说明、21 只删），并进本票。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：开轮时还摆着的题与各积压数写在 round 文件的 `backlog` 键（`open_questions`、`counts.open_questions` 等，格式见 `path2_web/annotation/backlog.py` 模块说明「开轮的积压数」）；页头「下一步」一格要的没答题数是此刻的数，照旧用 `questions.unanswered`，已结束的题（`Reading.ended`）不算。第 4 步走完的命令现在是 `check.py handback <R>`，全过并带 `--text` 时存 `<R>.handback.md`，开头判断「这一轮走完了没有」可以认它。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：回答记录多了 value `wrong`（说明上的「不对」，question 是说明编号 `x-…`），不是题的作答：数没答的题照前端 `annotate/questions.ts` 的 `openQuestions` / `answeredKeys`（已跳过 wrong），自己从回答记录数时要跳过它。答题那一块里还摆着的题下面会画贴在它旁的说明（`components/RemarkItem.vue`），不是题。
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：开头判断里「两轮之间待合的修改」那一行用 `path2_web/annotation/tool_fixes.py` 的 `status_line(repo, rounds_dir)`（等撤几条、最近一份还没回话的说明、还在修几条；会话命令 `tool_fixes.py status`），接进开头判断后把 `references/resume.md` 里「由票 19、17 各接一行」的占位改掉。开着的轮的认法在 `tool_fixes.open_rounds`（任一 pattern 有 round 文件、同名 `.handback.md` 与 `.report.md` 都没有；16 确认提前结束的一轮也存 `.handback.md`），本票的合、撤照它拒；步的存法定下后别让两边各认各的。另：`revision._unfinished_rounds`（定格时拦「还有没走完的一轮」）仍只认 `.report.md`，新流程第一轮交还（只有 `.handback.md`）之后再定格会被拦。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：提前结束的一轮（`move_out.end_early`）也存 `<R>.handback.md`、没有 `.report.md`，这一轮就此交还、回到第 1 步；开头判断、续跑与定格的「没走完」（`revision._unfinished_rounds`、`round_checks` 的开头判断、`round_state.py` 的总览）现在只认 `.report.md`，改按新流程判时把有 `.handback.md` 的当走完，否则提前结束之后下一轮定格被拦（与 19 登记的同一处）。挪出去的命令只在开着的轮里收（`move_out._open_round`：round 文件在、没有 `.handback.md` 与 `.report.md`），「这一步」有了存法后，开着的轮的认法统一到它。只做一件事的一轮与提前结束的一轮之后，上一轮的 `backlog.carried` 接着列回来（`backlog._carried`），开头判断里「上一轮挪出去的回来了」照定格打印的读。
