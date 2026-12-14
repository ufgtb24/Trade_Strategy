# 票 05 合回前的测试（2026-12-14）

都在调度分支 `annotation-path2`（`76943c4e`）合进来之后的提交 `83865d26`（工作区干净）上跑。

- 全量（`run_suite.py run`）：通过 206 个单元，已知失败 5 个单元
  （8 个测试），全是清单里登记过的（共用数据里没有 `datasets/pkls/`、throwback_v4 算法期望、path2 自包含 grep
  Markdown）；`test_e2e_suite_manifest.py::test_manifest_in_sync` 过，页面测试清单与代码同步。
- 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`；改到 `path2_web/`，挑中全部）：57 个单元，
  通过 55、已知失败 1（`e2e-miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`，清单已登记）、
  失败 1（`e2e-columns`）。
  - `e2e-columns` 的失败由本票造成：左栏找图清单多了 `questions` 页签，页签那一行自己的宽度（约 256px）超过空页的
    最少宽度 220，测试写死了空页露出 220。改成空页按「220 与页签那一行自己的宽度取大的」算（`eb17b32e`，只改测试
    文件），单跑 `e2e/columns.spec.ts` 7 个全过。
- vitest（`VITE_API_BASE=http://127.0.0.1:9 npx vitest run tests`）：198 个文件、2836 个测试通过；`npx vue-tsc -b` 无错。
- 本票的页面测试 `e2e/questions.spec.ts` 在上面的挑选里通过。
