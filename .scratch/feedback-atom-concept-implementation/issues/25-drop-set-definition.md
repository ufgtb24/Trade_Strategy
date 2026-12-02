# 删掉没人调用的旧写定义函数

Status: ready-for-agent
Progress: done
Claimed: 2026-12-02 parallel-tickets ticket-25 @ worktree impl/25-drop-set-definition
Blocked by: none

## Purpose

特征定义在页面上只剩一条写法（随时能改）。代码里不再留着一个「定义写下就不能改」的旧写法和钉着它的测试，免得以后读代码的会话以为定义定下就不能改，或者把这条已经作废的路接回去。

## Source

- 票 01 完成记录：store 只追加了 `editDefinition`，旧的 `setDefinition` 原样留着、界面已经不调它；`tests/stores.annotation.spec.ts`「定义只在还空着时写得进去」仍钉着它的旧行为；去留由调度会话定。票 01 的审查 `evidence/01/review-spec.md`、`review-standards.md` 同样指出了它。
- 决定票 [05](../../feedback-atom-concept/issues/05-concept-list-home.md) 第 1 件事：特征定义在页面上能改，「写下就不能改」换掉。
- 用户 2026-12-02 在调度会话里说「开张小票删掉没人调用的 setDefinition」。

## Inherited Direction

- 共用执行边界全部。
- **只删不改**：`editDefinition` 和定义格（`path2_web_ui/src/components/DefinitionField.vue`）的行为一点不动。防的是：顺手「把两个写法合成一个」，改掉正在用的那条。

## What to build

- 删掉 `path2_web_ui/src/stores/annotation.ts` 里的 `setDefinition`（连同它上面那行注释）和 store 返回对象里的这一项。
- 删掉 `path2_web_ui/tests/stores.annotation.spec.ts` 里「定义只在还空着时写得进去」那一例。

## Scope and exclusions

- 不改 `editDefinition`、定义格、后端与会话侧。
- 不动 `.scratch/` 与 `docs/research/` 里提到它的历史文字。

## Acceptance criteria

- `git grep setDefinition -- ':!.scratch' ':!docs/research'` 为空。
- 前端构建（`npm run build`，含 `vue-tsc` 类型检查）通过。
- 前端单测全过，其中定义格改定义的现有测试 `tests/components.definition-field.spec.ts` 照旧过；改定义的 e2e `e2e/annotate-feature-definition.spec.ts`（临时后端 + 临时标注目录）比基线没有新增失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## 完成记录

- **合回**：`impl/25-drop-set-definition` 用 `--no-ff` 合进 `annotation-path2`，合并提交 `22abcce3`。测过的版本 `ca294e7e`（全量、e2e 在这一版上跑；构建在最终版 `3fd728a5` 上重跑过），其后的提交只改 `.scratch/` 下本票的证据。拿合回锁时调度分支停在 `90850853`（本票的认领提交），是本票分支的祖先。
- **做成的样子**（只动前端 `path2_web_ui/`；`editDefinition`、定义格 `DefinitionField.vue`、后端与会话侧都没动）：
  - `src/stores/annotation.ts`：删掉 `setDefinition`（连同它上面那行注释）和 store 返回对象里的这一项。「── 词表 ──」一节下其余函数照旧；它用过的 `baseOf`、`featureValue` 别处还在用。
  - `tests/stores.annotation.spec.ts`：删掉「定义只在还空着时写得进去」一例。改定义仍由 `tests/components.definition-field.spec.ts` 和 e2e `e2e/annotate-feature-definition.spec.ts` 钉着。
- **票面两个文件之外改的（审查修复，只改注释、不动行为）**：规范轴审查指出组件文件头还写着定义「写下就不再改」，和现行行为相反，正是本票 Purpose 要防的误读（读代码的会话以为定义定下就不能改）；照「规范违反：修掉」改了，同样过时的另一处一并改：
  - `src/components/BoxPanel.vue` 文件头：原文「定义:这个词还没有定义时留一格写,写下就不再改(意思变了另起一个词);」→ 新文「定义:还空着时留一格写,写下后点 ✎ 随时能改(格与写之前的提示见 DefinitionField.vue);」
  - `src/components/FeaturesPanel.vue` 文件头：原文「定义:还空着时留一格写,写下就不再改。」→ 新文「定义:还空着时留一格写,写下后点 ✎ 随时能改(见 DefinitionField.vue)。」
  - 在 `path2_web_ui/src` 里 grep「不再改」「就不改」「不能改」，与定义有关的只有这两处，没有别的残留。
- **验收对照**：
  - 「`git grep setDefinition`（排除 `.scratch` 与研究目录）为空」：空。
  - 「前端构建（`npm run build`，含 `vue-tsc` 类型检查）通过」：通过（`01f6980c`、最终版 `3fd728a5` 各一次）。
  - 「前端单测全过，其中 `tests/components.definition-field.spec.ts` 照旧过」：160 个文件、2204 例全过。
  - 「改定义的 e2e `e2e/annotate-feature-definition.spec.ts`（临时后端 + 临时标注目录）比基线没有新增失败」：1 例通过（端口临时改 8125 / 5225，跑完改回、取消 skip-worktree）。
  - 「改动文件里 grep 研究目录为空」：空（证据里也不写它的字面路径）。
  - 全量（`run_suite.py run`，`ca294e7e`）：collected=2421、ran=2421、complete=true；只有清单里已登记的 6 例已知失败（`test_throwback_v4` 四例、`test_self_contained` 一例、`test_serialize_tbseg` 一例），没有新登记的已知失败，没有未跑的。命令与结果在 `evidence/25/test-runs.md`。
- **审查**：code-review 两轴报告在 `evidence/25/review-standards.md`、`evidence/25/review-spec.md`。需求轴 0 条；规范轴 diff 内 0 条、坏味道 0 条，diff 外一处过时注释已按上面修掉。
- **改到的共享机制**：annotation store 的返回对象少了 `setDefinition`。核过未开始的票：本批实施票里提到它的只有已完成的 01 和本票，没有条文因此变假，不改别的票。先前结论没有被改。
- 人审：无。新起的名字：无。新上的界面固定文字：无。写到共享位置的：无（e2e 只写临时标注目录，测试结束自己删掉）。

## Comments

- 2026-12-02 调度会话：由票 01 留给调度会话定的去留新开，用户 2026-12-02 说「开张小票删掉没人调用的 setDefinition」。人审：无，全部可机检（写自建议）。核过上游票 01 的 `未安排人审：`（定义格多行显示与新提示读起来顺不顺）：本票不改定义格的显示与提示，不建在它上面。不是任何票的前置。
