# skill 文字跟上交还前检查：反馈的第五种去处、只做一件事的一轮不查去处、索引里的票号残句

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-16 parallel-tickets ticket-28 @ worktree impl/28-skill-text-destinations
Blocked by: none

## Purpose

会话照 annotation-round 的文字做事时和交还前检查的判法一致：检查放行的反馈不会被会话多出一道题，只做一件事的一轮不会被会话按普通轮去找去处。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§4.2「还在买的反馈必有去处」；§1.5 与 D31（只做一件事的一轮）。
- 交还前检查现在的判法：`path2_web/annotation/backlog.py` 模块说明第 3 条（五种去处，第五种是他对升级题现在的答法为接受 / 当天看不出，`STANDING`；只做一件事的一轮这一项不查）。
- 15 完成记录的两条「未安排人审」（第五种去处、只做一件事的一轮整项不查）；25 完成记录「交给别处的」第 2 条；出处 `evidence/25/tell.md` ①-10 第 5、8 条。

## Inherited Direction

- 共用执行边界第 1～4、6、11、12、16 条。
- **一轮进行中不换规矩**（§0）：合回前确认没有开着的轮；有就等交还之后再合。防：一轮前后按两套规矩做。
- **只改字、不改判法**：照代码现在的判法写，不动检查本身。两处判法（第五种去处、只做一件事的一轮整项不查）是 15 定的、还没经他审，这张票不替他定，只让文字和代码一致。
- **规则不净增**：改写现有句子，不加新规矩；每条留下的规矩照旧标它防的类（§6.1）。

## What to build

1. `.claude/skills/annotation-round/SKILL.md` 第 4 步第 7 条「每条还在买的反馈都有去处」：写全五种，并写明只做一件事的一轮这一项不查。
2. `.claude/skills/annotation-round/references/questions.md`「交还前的检查」表里还在买的反馈那一行：同上。
3. SKILL.md「说明索引」状态列：去掉「各节细则票 16 填」「票 22 删去说不出防什么的条款」这类票号残句，写成现在的状态。

## Scope and exclusions

- 不改检查代码、不改别的 references；不改 description。

## Acceptance criteria

- [ ] 两处文字与 `backlog.py` 模块说明第 3 条的判法逐项对得上（五种去处、只做一件事的一轮不查）。
- [ ] `grep -n "票 [0-9]" .claude/skills/annotation-round/SKILL.md` 为空。
- [ ] 规则总量不增加：`uv run python .claude/skills/annotation-fix/scripts/rules.py compare <开工时的提交>` 报的总量不涨；涨了的每处在完成记录里说明为什么省不掉。
- [ ] 全量测试合回前跑一次。
- [ ] 未安排人审：无（他不读 skill 文字；判法本身的人审是 15 的两条，不在本票）。

## Validation responsibility

- 无验证契约条目。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写；照用户级 CLAUDE.md 直接发布。和 29 都改 SKILL.md，不同时跑（不是技术前置）。
