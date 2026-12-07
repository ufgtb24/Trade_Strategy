# 票 11 测试运行记录

前端命令都在 `path2_web_ui/` 里跑；vitest 带 `VITE_API_BASE=http://127.0.0.1:9`。e2e 一律用临时后端加临时标注目录（`e2e/` 的 startBackend，机器名 `e2e`，测试 mapping 手写），前端起在没人用的 5311 端口、用系统 Chrome（不入库的临时 playwright 配置，收尾已删），不连平常开着的标注工具（8001 / 5171）。

## 审查前（提交 56d01f1）

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| `select_tests.py --run`（挑相关，只挑中整套 vitest） | 过 |
| `npm run build` | 过（只有包体大小的老提示） |
| e2e：`annotate-boxes`、`annotate-samples`、`annotate-feature-definition`、`annotate-grouping`、`feedback-featurize`、`feedback-atom-to-text`、`feature-page-tidy`（`--workers=1`） | 22 条全过 |

## 审查后修正（提交 f975d02）

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| vitest：`annotate.feature-used-by`、`components.features-delete`、`components.features-mentions`、`components.features-collapse`、`components.delete-undo-hints`、`tip-text.coverage` | 6 个文件、189 条全过 |
| e2e：`feature-page-tidy`、`feedback-featurize`（`--workers=1`） | 9 条全过；截图重出 |
| `npm run build` | 过 |

## 合回前全量（提交 f975d02；调度分支 annotation-path2 在分叉之后没有新提交，不用并进来）

`PT_TICKET=11 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`：收集 2604 条、全部跑完（complete=true），210 个单元过，5 个单元是已登记的已知失败（缺共用行情 pkl 的三条、throwback_v4 的四条、`test_no_breakoutstrategy_imports_in_path2`），没有新失败。记录在 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T233156-1996867.json`。

## 最终代码上的 e2e（代码同 f975d02）

`e2e/` 里凡碰到特征页（`annotation-tab-features`、`merge-select`、`usage`、`feature-delete`）或删除提示条（`notice-undo`）的文件，连同前面跑过的，一起在最终代码上跑（`--workers=1`）：`annotate-boxes`、`annotate-samples`、`annotate-feature-definition`、`annotate-grouping`、`feedback-featurize`、`feedback-atom-to-text`、`feature-page-tidy`、`feedback-cuts`、`feedback`、`columns`，43 条全过。没跑的一条：`columns.spec.ts` 的「左栏收着时,scan 档扫描列表的 PageUp / PageDown 照样换图」（`--grep-invert` 排掉）：它直接对 `localhost:8001`（用户平常的后端）发 `POST /scan`，为不碰用户的工具不跑；它不经过本票改的代码（票 10 同样没跑它）。

## 截图

- `features-segments.png`：特征页三段（`box / attr ×2`、`words ×3`、`empty ×1`），`delete` 只在 empty 段那一条上。
- `deleted-feature-notice.png`：删掉空着的特征后图上方的 `deleted feature <名字> undo ok`。

## 研究目录自查

改动文件里新增的行 grep `docs/research` 为空。`.scratch/annotation-path2/spec.md` 本来就有 12 处，改前改后都是 12 处，不是本票加的。
