# 删掉没人调用的旧写定义函数

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-12-02 调度会话：由票 01 留给调度会话定的去留新开，用户 2026-12-02 说「开张小票删掉没人调用的 setDefinition」。人审：无，全部可机检（写自建议）。核过上游票 01 的 `未安排人审：`（定义格多行显示与新提示读起来顺不顺）：本票不改定义格的显示与提示，不建在它上面。不是任何票的前置。
