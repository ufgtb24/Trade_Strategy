# 票 12 测试运行记录

前端命令都在 `path2_web_ui/` 里跑；vitest 带 `VITE_API_BASE=http://127.0.0.1:9`。e2e 一律用临时后端加临时标注目录（`e2e/` 的 startBackend，机器名 `e2e`），后端 Python 用这个 worktree 自己的 `.venv`（`PATH2_E2E_PYTHON`），前端起在没人用的 5312 端口、不复用开着的前端、用系统 Chrome（不入库的临时 playwright 配置，收尾已删），不连平常开着的标注工具（8001 / 5171）。

## 审查前（提交 d04aebb）

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| vitest 全部（181 个文件） | 2603 条全过 |
| `select_tests.py --run`（挑中整套 vitest；`unseen` 只有 `path2_web/GLOSSARY.md`，没有测试读它） | 过 |
| e2e：`feedback-feature-groups`（新）、`feedback-groups` | 7 条全过 |
| e2e：`feedback-atom-peek`、`feedback-atom-to-text`、`feedback-exit-one-place`、`feedback-featurize`、`feature-page-tidy`、`feedback-verdicts`、`annotate-feature-definition`、`feedback-atoms`、`feedback-hints` | 第一遍 31 过、1 败、1 没跑：`feedback-exit-one-place` 的「共享的一行上退出后保存」照旧去按行成的组里找那一处，而那一行「放量不够」写着例子标注里的特征名「放量」，现在按特征成组——是测试的期望过时，改成到 `feature:放量` 组里找 |
| e2e：`feedback-exit-one-place`（改后）、`feedback`、`feedback-lines`、`sample-note`、`feedback-cuts`、`feedback-deny-add`、`feedback-stretch`、`feedback-panel-keep`、`annotate-samples`、`annotate-boxes`、`annotate-grouping`、`columns`（排掉直接对 8001 发 `POST /scan` 的那一条） | 57 过、1 败：`annotate-samples` 第一条在画框时 echarts 还没准备好（`convertToPixel` 读到 undefined），和侧栏无关；单独重跑这个文件 2 条全过 |
| 现有标注拷贝上的侧栏核对（`sidebar_on_copy.spec.ts`，结果 `sidebar_on_copy.json`） | 过：补建前后各组名字、处数、只靠自动匹配的处数都一样，补建后各组都接上了特征 |

## 审查后修正（提交 b9232ca）

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| vitest 全部 | 181 个文件、2604 条全过 |
| `npm run build` | 过（只有包体大小的老提示） |
| e2e：`feedback-feature-groups`、`feedback-groups`、`feedback-atom-peek`、`feedback-atom-to-text`、`feedback-exit-one-place`、`feedback-featurize`、`feature-page-tidy` | 30 条全过 |

## 合回前全量（提交 b9232ca；调度分支 annotation-path2 在分叉之后没有新提交，不用并进来）

`PT_TICKET=12 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`：收集 2604 条、全部跑完（complete=true），210 个单元过，5 个单元是已登记的已知失败（缺共用行情 pkl 的三条、throwback_v4 的四条、`test_no_breakoutstrategy_imports_in_path2`），没有新失败。记录在 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261207T004742-2091525.json`。

没跑的：`columns.spec.ts` 的「左栏收着时,scan 档扫描列表的 PageUp / PageDown 照样换图」（直接对 `localhost:8001` 发 `POST /scan`，为不碰用户的工具不跑）、`shift-pair-feedback.spec.ts`（写死端口 5171）；两处都不经过本票改的代码。

## 截图

- `feature-groups-sidebar.png`：新 e2e 的侧栏——`feature 持续放量`（一处主动引用、一处 `auto`）、`feature 派发`（只靠自动匹配）、P3 两行各一个 `line` 组（第一行只有退出的「派发」）、`feature 放量`（只有自动匹配的特征，没有 `places`）。W底 没有 app，行底都是浅黄、状态 `null`。
- `feedback-groups-sidebar.png`：例子标注 + new_step 跑出状态时的侧栏（`feature` 组、`line` 组、朱红与浅蓝行）。
- `feedback-groups-collapsed.png`：collapse all 之后选中一处，两个特征组都描粗边。

## 研究目录自查

改动文件里新增的行 grep `docs/research` 只命中两份审查报告里转述「研究目录自查」这一条的话，不是对研究目录的引用。`.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md` 里原有的命中不是本票加的。
