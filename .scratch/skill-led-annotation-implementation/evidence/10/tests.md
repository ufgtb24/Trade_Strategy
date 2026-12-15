# 票 10 测试记录（2026-12-14）

代码：本票分支 `4716217c`（调度分支到 `aecaf7b0` 已合进来，含票 15）。工作区干净。

## 全量（`run_suite.py run`）

退出码 0；收集 2862 例、跑 2862 例（`complete=true`），211 个单元通过，5 个单元只剩已登记的已知失败（共 8 例：
`datasets/pkls/` 不在共用数据里 3 例、`test_throwback_v4` 4 例、`test_self_contained` 1 例），没有新失败。
记录：`~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T193910-2447688.json`。

## 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`）

改到接口层，挑中全部 60 个单元（含新的 `cmd:e2e-remarks`）。退出码 0：59 个通过，1 个已知失败
（`cmd:e2e-miss-detection-walkthrough`，夹具读不到 `datasets/pkls/`）。
记录：`~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T194004-2461462.json`。

前一遍（`de54ab7b`，合进调度分支之后、审查后最后几处改动之前）里 `cmd:e2e-feedback-verdicts` 在 7 路并行时跑满
5 分钟超时，跑器单独重跑通过（`conflict?`），本票手动单独再跑一次 5 秒通过；找不出和谁撞，清单里给它加了 `serial`
（`4716217c`）。

## 开发中跑过的单个文件

- `tests/path2_web/test_annotation_remarks.py`、`test_annotation_internal_words.py`、`test_annotation_questions.py`、
  `test_annotation_draft.py`、`test_annotation_backlog.py`、`test_annotation_api.py`、`test_annotation_store.py`：通过。
- 前端 `tests/annotate.remarks.spec.ts`、`tests/annotate.questions.spec.ts`、`tests/tip-text.coverage.spec.ts`：通过；
  `vue-tsc -b` 无报错。
- 页面测试 `e2e/remarks.spec.ts`：通过；截图（`PATH2_E2E_SHOTS`）`remarks.png`、`remark-beside-feedback.png`、
  `remark-wrong-on.png`。
