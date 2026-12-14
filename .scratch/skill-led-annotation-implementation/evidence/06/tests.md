# 票 06 测试结果（2026-12-14）

全量与页面测试挑选都在 `f306fe5c543647897ef36b83e04f2e00f2ba1cad` 上跑（调度分支 `9ce76924` 合进来、合回前补了 skill 文字之后，工作区干净）。第一遍在 `ea12484c`（补 skill 文字之前）跑过，结果相同。

- 全量（`run_suite.py run`，清单 `.test-suite`）：完成，206 个单元通过、已知失败 5 个单元（`test_serialize_tbseg`、
  `test_throwback_v2`、`test_throwback_v4`、`bb_v1/test_bb_v1`、`test_self_contained`，都是清单里登记过的），
  收集 2730 个测试、全跑。记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T161111-1898685.json`（第一遍 `…T155832-1833066.json`）。
- 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`）：改到 `path2_web/`，挑中全部 58 个单元；
  57 个通过，已知失败 1 个（`e2e-miss-detection-walkthrough`，清单已登记）。其中 `e2e-questions-choice`（本票新加）、
  `e2e-questions`（票 05，断言没改，作回归）通过。记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261214T161208-1912316.json`（第一遍 `…T155932-1846767.json`）。
- 开发中另跑过：`tests/path2_web/test_annotation_questions.py`、`test_annotation_store.py`（252 个通过）；vitest
  `tests/annotate.questions.spec.ts`、`tests/tip-text.coverage.spec.ts`（178 个通过）；`vue-tsc --noEmit` 无错；
  读 skill 文字与清单的 `test_e2e_suite_manifest.py`、`test_code_version.py`、`test_annotation_replay.py`、
  `test_annotation_round_checks.py`（219 个通过）。
- 截图 `questions-choice-card.png`：`PATH2_E2E_SHOTS` 下 `e2e-questions-choice` 存的答题那一格（临时后端，
  scale=device），第一道带图的 reading 题点了不是推荐的那个选项、附话引用到特征「派发」「横盘」。
