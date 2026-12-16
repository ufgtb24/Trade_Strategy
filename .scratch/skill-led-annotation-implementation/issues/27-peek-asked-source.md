# 对照窗把答题带出的反馈说成「你自己挑的」：改成认得出来路

Status: ready-for-agent
Progress: in-progress
Blocked by: none
Claimed: 2026-12-16 parallel-tickets ticket-27 @ worktree impl/27-peek-asked-source

## Purpose

他在对照窗里翻看一个特征被引用的各处时，分得清哪条反馈是他自己挑的、哪条是答题时答「不是」带出来的，不把 skill 挑来问的日子当成自己挑的。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：D14（答「不是」的连同范围与那句话作为一条反馈，带来源标记，区别于他自己挑的 `picked`）；§6.1 表 C 类（会话把自己的读法记成他的）。
- 25 完成记录「交给别处的」第 1 条；出处 `evidence/25/words.md` 第五节第 8 条。

## Inherited Direction

- 共用执行边界（拆分总览「各票共用的执行边界」）第 1～4、9～12、16 条；第 2 条里「25 之前不写真账本」一句已过时，真账本照旧只经脚本写。
- **一轮进行中不换规矩**（§0）：合回前确认没有开着的轮（页头 `next` 一格不在第 2～4 步，或开头判断说没开轮）；有就等交还之后再合。防：一轮前后按两套规矩做。
- **不新起页面上的词**：用页面上已有的 `asked`（侧栏反馈页同一来路的标签，25 上线前给他过目过）。要起新词就停下开问题文件（§7.2 新词是 `owned`）。
- 悬停中英两版照 `.claude/rules/ui-tip-bilingual.md`；同一句英文照已有译法（侧栏反馈页 `asked` 的悬停）。

## What to build

- 对照窗（点 `places` 打开的那个）里，来源是 `asked` 的反馈那一处，种类标签与悬停写成它的真实来路（`asked`：来自答题，你在 questions 页答了 no 的那道题），不再写「feedback：你自己挑的」。他自己挑的反馈、盲看标记、样本照旧。
- 现在的归类在 `path2_web_ui/src/annotate/atomPeek.ts`（`allPlaces` 只分盲看与 feedback），标签与悬停在 `path2_web_ui/src/components/AtomPeek.vue` 的 `KIND_TIP`。

## Scope and exclusions

- 只改对照窗。别处已经分得清来路的（侧栏反馈页、四项核对的分组）不动。

## Acceptance criteria

- [ ] 前端单元测试：一条 `source: asked` 的反馈在对照窗里归成 `asked`，悬停两版都写来自答题；`picked` 的反馈、盲看标记、样本的种类与悬停不变。
- [ ] `tip-text.coverage.spec.ts` 过；按改动挑出的页面测试与全量合回前各跑一次。
- [ ] 未安排人审：对照窗里这个标签他看不看得懂；原因：用的是他 25 上线前过目过的词，只在页面上显示、没有东西建在它上面，用的时候看。

## Validation responsibility

- 无验证契约条目。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写（没有 build-on point，记成未安排人审）；照用户级 CLAUDE.md 直接发布。
