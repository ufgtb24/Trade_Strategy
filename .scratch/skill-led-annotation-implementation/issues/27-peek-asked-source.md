# 对照窗把答题带出的反馈说成「你自己挑的」：改成认得出来路

Status: ready-for-agent
Progress: done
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

- [x] 前端单元测试：一条 `source: asked` 的反馈在对照窗里归成 `asked`，悬停两版都写来自答题；`picked` 的反馈、盲看标记、样本的种类与悬停不变。
- [x] `tip-text.coverage.spec.ts` 过；按改动挑出的页面测试与全量合回前各跑一次。
- [ ] 未安排人审：对照窗里这个标签他看不看得懂；原因：用的是他 25 上线前过目过的词，只在页面上显示、没有东西建在它上面，用的时候看。

## Validation responsibility

- 无验证契约条目。

## 完成记录

合回 `b8f296ff`（票分支 `impl/27-peek-asked-source`：`5b726008` 实现与测试、`b2d9540b` 照审查改、`3fc0c3c3` 合进调度分支）。证据在 `evidence/27/`（两份审查报告，各自末尾写了怎么处理）。

### 做了什么

- 对照窗里来源是 asked 的那一处，种类归成 `asked`（`peek-meta` 的 `data-kind="asked"`，另带 `data-answer` 为 pos / neg）。股票与日期的悬停按答案写：
  - 答 no 的：照侧栏反馈页 `asked` 悬停的前半句，中英两版逐字相同（「asked：来自答题——你在 questions 页答了 no 的那道题」）；去掉侧栏那句「照常改」的尾巴，因为对照窗只读。
  - 答 yes 的：同样写法换成 yes（「asked：来自答题——你在 questions 页答了 yes 的那道题」）。票面只写了 no 那句，但答 yes 的作答附的一句里自动匹配到特征时同样会在窗里出现，原来也被写成「你自己挑的」；用的字都是页面上已有的 `asked`、`yes`、`questions`，没起新词。
- 他自己挑的反馈、盲看标记、样本的种类与悬停不变。
- 状态行：只写他的反馈（annotate/model.ts 的 isOwnFeedback：自己挑的，与答 no 的作答），同侧栏那一处。答 yes 的作答原来在当前 pattern 下挂一行「status null：状态还没取到」，而后端的反馈状态本来就不列它（`path2_web/api.py` 只取 own_feedback），那行是错的，现在不写。
- `annotate/atomPeek.ts` 的 PeekPlace 多了 `own`（照 isOwnFeedback 算）与 `answer`（只有 asked 有），PeekKind 多了 `asked`。没有未开始的票用到对照窗，不用改别的票。

### 测试

- 单元测试：`tests/annotate.atom-peek.spec.ts` 加一条（asked 答 no / 答 yes 都归成 asked、带答案，是不是他的反馈照 isOwnFeedback，别的几处与改动前逐项相同）；`tests/components.atom-peek.spec.ts` 加一条（feedback、sample、blind、asked 答 no、asked 答 yes 五种逐处断言种类、答案、状态，悬停种类句中英两版都断言，别的种类句不出现）。
- `vue-tsc -b` 过；按改动挑出的 vitest 单元（含 `tip-text.coverage.spec.ts`）过。
- 全量：在 `bc24bcb1`（第一次合进调度分支）与 `3fc0c3c3`（调度分支又前进后重合，新进来的是 28 改的 annotation-round 的 SKILL.md 与 references，有测试读）各跑一次，都是 ok 225、known 5（都是清单里已登记的已知失败，与本票无关）。
- 页面测试：`select_tests.py --manifest .test-suite-e2e --run` 在 `bc24bcb1` 跑一次，挑中 64 个，ok 63、known 1（`e2e-miss-detection-walkthrough`，已登记：共用数据里没有 `datasets/pkls/`）。之后重合进来的两处不在页面测试盯的路径里，没重跑。页面测试照清单的跑法起临时后端，没碰用户开着的页面。

### 合回前的检查

- 没有开着的轮：合回前在主目录只读跑 annotation-round 的 `round_state.py` 总览，new_step 的四轮都已交还，结论是「新开一轮」。
- 没写真标注、没往共用位置写东西；worktree 里只有被忽略的依赖与编译产物，随 worktree 删掉。

### 审查（`evidence/27/review-standards.md`、`review-spec.md`）

- 规范一轴没有硬违规。改了：状态判断改由 isOwnFeedback 算出的 `own` 决定（原来在组件里把它的条件重写了一遍）；模块说明里「feedback」一词两义处改清楚。没改两条坏味道：
  - 答 no 那句与侧栏反馈页的句子重复：抽共用常量要改侧栏的 FeedbackPage.vue，本票只改对照窗；两处一致由悬停双语规则第 5 条管着。
  - `answer` 可选、取不到按 no：asked 恒写 answer，`?? 'neg'` 只为类型；照现有 `judgment?` 的写法。
- 需求一轴：补了各种类悬停的测试；答 yes 的不写状态、答 yes 那句、`data-answer` 三处保留，理由见上和报告末尾。点了 `other` 的作答也写「答了 no」，与侧栏一致，不改。

### 人审

- 未安排人审：对照窗里这个标签他看不看得懂（票面原样）。另外答 yes 那句是新句子，他没过目过；同样只在页面上显示、没有东西建在它上面，用的时候看。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写（没有 build-on point，记成未安排人审）；照用户级 CLAUDE.md 直接发布。
