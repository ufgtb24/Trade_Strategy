# 开轮后等他对工具修改回「好」时，页头和会话开头说该他

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-16 parallel-tickets ticket-29 @ worktree impl/29-header-wait-for-tool-fix-ok
Blocked by: none

## Purpose

开轮后会话把两轮之间修好的工具改动说给他、等他回「好」的那段时间，页头和会话每条消息的开头都写着该他做什么，他不会以为在等 skill 而干等。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§1.2「次序」（开轮 → 先把待合的工具修改说给他、他回「好」后合进来 → 记话、定格……）与每条消息开头写该谁做什么；§7.1「进度显示」（写这一步该谁做什么、做完怎么告诉会话）；D2（`owned`：四步名与显示）。
- 现在的判法：`path2_web/annotation/round_step.py`（会话记了开轮就算第 2 步，该谁取自 `path2_web_ui/src/annotate/progress.ts` 的 `STEPS`，第 2 步固定是 `skill`）；SKILL.md 第 2 步第 1 条（先撤他说过不对的、跑 `tool_fixes.py brief`、他回「好」后 `apply`）。
- 25 完成记录「交给别处的」第 3 条；出处 `evidence/25/tell.md` ①-10 第 1 条。

## Inherited Direction

- 共用执行边界第 1～4、9～12、16 条；第 2 条里「25 之前不写真账本」一句已过时。
- **四步名与步数不动**：`look` / `ask` / `answer` / `revise` 是他 2026-12-15 过目定的（25 完成记录「新词」）。改它们要开问题文件。防：他学会的词又变。
- **不新起页面上的词**：用页面上已有的 `you` / `skill` 与悬停说明；要起新词就停下开问题文件（§7.2 新词是 `owned`）。
- **后端只做投影**（项目 CLAUDE.md 代码地图 path2_web 的边界红线）：等他回话这件事由会话侧记下，后端只读出来给页面，不自己推断。
- **两台机器都读得了**（共用执行边界第 10 条）：会话侧新记的东西，旧代码读到时报错或忽略，不读错成别的步。
- **一轮进行中不换规矩**（§0）：合回前确认没有开着的轮；有就等交还之后再合。

## What to build

- 开轮后，有待合的工具修改、会话已经把说明发给他、他还没回话时：页头 `next` 一格的该谁写 `you`，悬停写这时该他做什么（在会话里回「好」，或说哪条不要），会话那条消息的开头一句也写该他回话。他回话、会话往下走之后，回到现在的样子（第 2 步、该 `skill`）。没有待合的工具修改时一切照旧。
- 记法、清法、显示在第几步由执行者定，写进 `round_step.py` 与 SKILL.md 第 2 步第 1 条；页面照 `progress.ts` 现有的写法加这一种情形。

## Scope and exclusions

- 只管开轮时等工具修改这一段；别的步该谁不动。

## Acceptance criteria

- [ ] 会话侧单元测试：记了「等他回话」之后读出该他；他回话后（合了、或说了不要）回到该 skill；没有待合修改时不记。
- [ ] 前端单元测试：这种情形下页头显示该 `you`、悬停两版写着在会话里回「好」或说哪条不要；其余步照旧（`TopBar.next.spec.ts` 照过）。
- [ ] 页面测试 `progress-cell.spec.ts` 加上这一种情形；按改动挑出的页面测试与全量合回前各跑一次。
- [ ] 旧代码读到新记的东西不读错（照共用执行边界第 10 条写进验收：拿现在的代码读一次，报错或照旧显示第 2 步该 skill）。
- [ ] 未安排人审：等他时页头悬停与会话开头那句的说法看不看得懂；原因：只经页面与会话显示，改字不用重做别的，用的时候看（SL-V2「两轮之间只开着页面时知不知道下一步」那一项）。

## Validation responsibility

- 无验证契约条目；用的时候并进 SL-V2 的进度一项看。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写（没有 build-on point，记成未安排人审）；照用户级 CLAUDE.md 直接发布。和 28 都改 SKILL.md，不同时跑（不是技术前置）。
