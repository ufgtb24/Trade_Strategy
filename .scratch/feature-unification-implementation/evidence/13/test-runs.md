# 票 13 的测试运行记录

代码版本：审查修正后的 `cc70939`（下面的类型检查、构建、单测、e2e 都在它的工作区上跑，跑时工作区和这个提交一字不差，只多一个不入库的临时 playwright 配置）。全量在 `60c723e` 上跑，它比 `cc70939` 只多 `evidence/13/` 下三个对照文件。调度分支 `annotation-path2` 从本票的起点 `f23c1b2` 之后没有前进，所以合进来是空的。

## 类型检查与构建

- `npx vue-tsc --noEmit -p tsconfig.json`：没有输出，通过。
- `npm run build`（含类型检查）：`✓ built in 6.74s`，只有原有的分块体积提醒。

## 前端单测（vitest）

- `VITE_API_BASE=http://127.0.0.1:9 npx vitest run`：182 个文件、2630 条全过。
- 本票改的测试文件：`annotate.hints.spec.ts` 44 条、`components.lines-editor-hints.spec.ts` 22 条、`components.box-naming.spec.ts`（新）8 条、`components.lines-editor-places.spec.ts` 6 条，另有 `annotate.atom-peek.spec.ts`、`annotate.exits.spec.ts`、`components.lines-editor-exits.spec.ts`、`annotate.model.spec.ts` 跟着改了入参或删了 `rankSuggestions` 的测试。

## e2e（临时后端加临时标注目录）

临时配置：系统 Chrome、空闲端口 5313、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在临时标注目录上，Python 用本 worktree 的 `.venv`。没连平常开着的 8001、5171。

| 文件 | 条数 | 结果 |
|---|---|---|
| `feature-hints.spec.ts`（新） | 3 | 全过 |
| `feedback-hints.spec.ts` | 4 | 全过 |
| `feedback-atom-peek.spec.ts` | 4 | 全过 |
| `feedback-atom-to-text.spec.ts` | 4 | 全过 |
| `feedback-featurize.spec.ts` | 5 | 全过 |
| `sample-note.spec.ts` | 8 | 全过 |
| `annotate-boxes.spec.ts` | 4 | 全过 |
| `annotate-samples.spec.ts` | 2 | 全过 |
| `feature-page-tidy.spec.ts` | 4 | 全过 |
| `feedback-atoms.spec.ts` | 3 | 全过 |
| `feedback-groups.spec.ts` | 4 | 全过 |
| `feedback-exit-one-place.spec.ts` | 6 | 全过 |
| `feedback-feature-groups.spec.ts` | 3 | 全过 |
| `feedback.spec.ts` | 10 | 全过 |
| `annotate-feature-definition.spec.ts` | 2 | 全过 |

| `annotate-direct-links.spec.ts` | 2 | 全过 |
| `band-cuts.spec.ts` | 5 | 全过 |
| `columns.spec.ts` | 6 | 过，另 1 条没跑成（见下） |
| `feedback-cuts.spec.ts` | 5 | 全过 |
| `feedback-deny-add.spec.ts` | 6 | 全过 |
| `feedback-lines.spec.ts` | 3 | 全过 |
| `feedback-panel-keep.spec.ts` | 3 | 全过 |
| `feedback-stretch.spec.ts` | 4 | 全过 |
| `tip-lang.spec.ts` | 2 | 全过 |

共 24 个文件 102 条过（`--workers=1`）。挑法：原话编辑器有三处宿主（`FeedbackPanel.vue` 的 `feedback`，盲看也用它；`SamplePanel.vue` 的 `sample`；`CutPanel.vue` 的 `cut`），用到这三个前缀加编辑器 testid 的 e2e、用到提示列表、框起名、加属性、对照窗入口的 e2e，全部跑了。审查修正之前那一轮里 `feedback-featurize`、`sample-note` 各有一条失败：选中能标的字时「看得见已有的」浮在工具行上，盖住了 `to feature`；改成列在工具行下面之后全过（提交 `c5846c9`）。

没跑成的一条：`columns.spec.ts`「左栏收着时，scan 档扫描列表的 PageUp / PageDown 照样换图」。它不走临时后端，按 `configs/path2_web.yaml` 直接请求平常的后端（8001），没有扫描时还会发起一次扫描。这次 8001 上没有服务，第一个读请求就被拒绝（`ECONNREFUSED`），什么都没读到、没写；之后没有重跑它。它测的是 scan 档的翻页，不经过原话编辑器和提示，和本票无关。

## 全量（合回前）

`PT_TICKET=13 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`：2604 条收齐、跑完，`final: known=5 ok=210`，只剩清单里登记过的已知失败（数据缺 pkl 三条、`throwback_v4` 四条、`test_self_contained` 一条），没有新登记。

## 研究目录自查

`git diff --name-only f23c1b2 HEAD` 列出的 34 个文件里 grep `docs/research`：代码、测试、说明书、词表都没有；命中的只有两份 `.scratch` spec 里原有的研究出处（本票没加），和审查报告里记「grep 过、没有结果」的那一句。
