# 票 07 测试结果

在 `0b06a5932b054fe479641be1b4f6499de52a0d34`（本票分支合进调度分支 `annotation-path2` 的 `caa76db5` 之后，工作区干净）上跑。

## 全量（`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`）

collected=2934、ran=2934、complete=true；final: ok=214 个单元、known=5 个单元（8 条，全是清单里已登记的旧失败：共用数据里没有 `datasets/pkls/` 的三条、throwback_v4 的四条、test_self_contained 一条），没有新失败。运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T224131-3004997.json`。

## 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`）

改到 `path2_web/`，挑中全部 62 个单元：ok=61、known=1（`e2e-miss-detection-walkthrough`，清单已登记：共用数据里没有 `datasets/pkls/`）。wall 406.5 秒。运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T224248-3020608.json`。

## 开发中、审阅修完单跑的

- `tests/path2_web/test_annotation_round_step.py`、`test_annotation_round_checks.py`、`test_annotation_move_out.py`、`test_annotation_revision.py`、`test_annotation_tool_fixes.py`、`test_annotation_replay.py`、`tests/test_e2e_suite_manifest.py`：通过。
- vitest：`tests/components/TopBar.next.spec.ts`、`TopBar.spec.ts`、`TopBar.mode.spec.ts`、`tip-text.coverage.spec.ts`：通过。
- e2e：`progress-cell.spec.ts`（新）、`dev-ui-replication.spec.ts`（三张截图基准重生成，差异只在顶栏多出的 next 一格，见重生成前的 diff 图）、`columns.spec.ts`、`tip-lang.spec.ts`、`annotate-open-by-symbol.spec.ts`、`annotate-rally-random.spec.ts`：通过。

## 主目录轮次目录的只读核对

`uv run python .claude/skills/annotation-round/scripts/round_state.py --pattern new_step --rounds-dir <主目录>/outputs/annotation_rounds`（只读）：旧 4 轮都只有 `.report.md`，认作走完；结论是新开一轮（账本里有待实施的改切法，只改切法）；`round_step.py show new_step` 给第 1 步。没有写主目录的轮次目录。

## 审查后给 SKILL.md 标类之后重跑的全量

`297faee9`（只比上面多改了 SKILL.md 四处半句的类别字母）：collected=2934、ran=2934、complete=true；final: ok=214、known=5（同上）。运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T225526-3059633.json`。页面测试清单 `.test-suite-e2e` 不盯 `.claude/skills/`，没重跑。
