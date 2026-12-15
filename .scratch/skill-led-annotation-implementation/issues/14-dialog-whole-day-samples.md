# 对话里对整天说的判断算样本

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-15 parallel-tickets ticket-14 @ worktree impl/14-dialog-whole-day-samples
Blocked by: 08, 13

## Purpose

他在对话里说「这天就该买」「这天整个不该买」，和在页面上放的样本一样算数，页面上看得出它来自对话。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§2.3 最后两条（只有对整天下判断才对得上正样本、负样本）；用户故事 49。
- D13。

## Inherited Direction

- 共用执行边界全部。
- **D13 是 `owned`**：会动他的样本集合，记之前一句话告诉他（写进 skill 文字）；这种做法 25 上线前告诉他。
- **记成「用户说的」、带原话**（08 的形状）；会话不写标注目录（§0）。防：会话改掉他手标的东西。
- **只有对整天下的判断才记成这种**（§2.3）。防：会话把「放量够了」这类只担保一个特征的话升格成整天该买。
- 对照、反馈状态把它和页面样本同样算（`pos_sample` 沿用）。

## What to build

- 账本里一种整天判断的值（正 / 负，带原话、时刻）。
- 后端把它和页面样本一起交给对照与反馈状态。
- 页面上显示成样本、看得出来自对话。
- skill 文字：13 那份「他说的一句话落到哪」里一两句。

## Scope and exclusions

- 判一句话是不是对整天说的，由 13 的粒度落地管。

## Acceptance criteria

- [ ] 账本副本上记一条「这天就该买」：对照里它算正样本；反馈状态照算。
- [ ] e2e（临时后端）：页面上显示成样本、标出来自对话。
- [ ] 页面上同一天又放了样本时不重复计。
- [ ] 未安排人审：来自对话的样子他认不认得出；原因：上线后由 SL-V2 看；D13 的做法 25 告诉他。

## Validation responsibility

- 无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）；D13 的告知照 spec 放在 25。
- 2026-12-14 05 合回时补（parallel-tickets，ticket-05）：答题那一块里答「是」的作答（反馈、`source: asked`、`answer: pos`）现在不算他的反馈、不算盲看标记、也不算样本（特征分组里单列；`references/questions.md` 读回表写「不当成他放的正样本」）。它算不算对整天的判断按 D13 在本票定，定了连 `references/questions.md` 读回表「是」那一行一起改。
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：一处的种类在 `ledger.PLACE_KINDS`；加整天判断要同时改 `place_key`、`_check_value`，以及 `references/ledger.md`「他说的：一处的值」那张表。对照与反馈状态从账本取值的入口是 `ledger.status_inputs`（现在给原因标签与他说的逐天判断两样），要多给一样正样本日。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：说明在 `.claude/skills/annotation-round/references/sentence-landing.md`，给本票留的节是「6. 对整天的判断」。
  - 那一节现在写着「对话里说的怎么记成样本：票 14 补；补上之前，请他在页面上放样本」。
  - 第 1 节粒度表最后一行指向它；判一句话是不是对整天说的，在第 1 节。
  - SKILL.md 说明索引那一行的状态写着「对话里对整天的判断票 14 补」，做完改那一格。
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：规则一只挂在 `ledger.say` 写 `days` 那一处，核法在 `ledger._rule_one`：他打的字取自 `verbatim.WORDS`，原话逐字落在里面，再看题或消息有没有点到那天。整天判断若要同样的「必须是他对这一天说的」核对，可以照这个写法接，不要并进 `days`。账本多了 `by_session.overruled`；`PLACE_KINDS` 加新种类时，`_user_problems` 的校验跟着认。
