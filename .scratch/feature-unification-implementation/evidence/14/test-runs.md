# 票 14 的测试运行记录

代码版本：审查修正后的 `f766f6a`（之后的 `7cc0846` 只加了 `evidence/14/` 下两份审查报告）。下面的类型检查、构建、单测、e2e、全量都在 `7cc0846` 的工作区上跑，跑时工作区和这个提交一字不差，只多一个不入库的临时 playwright 配置。调度分支 `annotation-path2` 从本票的起点 `d29ad28` 之后没有前进，合进来是空的。

## 环境

- worktree 的 `.venv`：`uv sync` 在线时镜像源返回 403（构建本项目要的 hatchling 取不到），改用 `uv sync --offline`，从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci --prefer-offline`。
- e2e 临时配置 `playwright.tmp14.config.ts`（不入库）：系统 Chrome、空闲端口 5314、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在临时标注目录上，`PATH2_E2E_PYTHON` 指向本 worktree 的 `.venv/bin/python`。页面发往 `apiBase` 的请求全部由 `routeTo` 转给临时后端；没连平常开着的 8001、5171。

## 类型检查与构建

- `npx vue-tsc --noEmit -p tsconfig.json`：没有输出，通过。
- `npm run build`（含类型检查）：`✓ built in 6.40s`，只有原有的分块体积提醒。

## 前端单测（vitest）

- 审查修正前全量 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run`：182 个文件、2634 条全过。
- 审查修正后：本票改到的 10 个文件 318 条全过（`annotate.atom-peek`、`annotate.exits`、`annotate.hints`、`components.atom-peek`、`components.lines-editor-places`、`components.feedback-page`、`annotate.feedback-groups`、`components.lines-editor-exits`、`components.lines-editor-hints`、`tip-text.coverage`）；全量里的 vitest 一项也过（见下）。
- 本票改的测试文件：`annotate.atom-peek.spec.ts`（重写成按特征）、`components.atom-peek.spec.ts`（加「按特征」一条）、`components.lines-editor-places.spec.ts`（自动匹配上的字也能 `places` / `locate`，提示列表只有自动匹配的特征也能点）、`components.feedback-page.spec.ts`（只靠自动匹配的组有 `places`、写着旧名的照样翻到）、`annotate.exits.spec.ts`（只读的几处也画自动匹配）、`annotate.hints.spec.ts`（去掉已删的 `marked`、`peek`）。

## e2e（临时后端加临时标注目录）

审查修正后的最终一轮，`--workers=1`，24 个文件 99 条全过：

| 文件 | 条数 |
|---|---|
| `feature-peek.spec.ts`（新） | 3 |
| `feedback-atom-peek.spec.ts` | 4 |
| `feedback-exit-one-place.spec.ts` | 6 |
| `feedback-feature-groups.spec.ts` | 3 |
| `feedback-atom-to-text.spec.ts` | 4 |
| `feature-hints.spec.ts` | 3 |
| `feedback-hints.spec.ts` | 4 |
| `feedback-featurize.spec.ts` | 5 |
| `sample-note.spec.ts` | 8 |
| `annotate-boxes.spec.ts`、`annotate-samples.spec.ts`、`feature-page-tidy.spec.ts`、`feedback-atoms.spec.ts`、`feedback-groups.spec.ts`、`feedback.spec.ts`、`annotate-feature-definition.spec.ts`、`annotate-direct-links.spec.ts`、`band-cuts.spec.ts`、`feedback-cuts.spec.ts`、`feedback-deny-add.spec.ts`、`feedback-lines.spec.ts`、`feedback-panel-keep.spec.ts`、`feedback-stretch.spec.ts`、`tip-lang.spec.ts` | 其余 59 |

挑法：原话编辑器三处宿主（`feedback`、`sample`、`cut`）、提示列表、起名、对照窗入口、侧栏分组用到的 e2e 全部跑（票 13 那 24 个文件，加本票新的 `feature-peek.spec.ts`）。票 13 那组里的 `columns.spec.ts` 另跑：`--grep-invert "scan 档扫描列表"` 排掉直接请求平常后端 8001 的那一条（它不走临时后端，测 scan 档翻页，不经过本票改的代码），其余 6 条全过（同一份代码）。

审查修正前的一轮（同一组文件，代码在 `2aa463f`）：92 条过、1 条失败、3 条因同文件串行没跑。失败的是 `sample-note.spec.ts`「行首的 add：…拖一段给日期」：在主图上拖出的那一段比期望早一天（`03-10→03-11`，期望 `03-11→03-15`），是拖动落点的问题，和对照窗、`places`、`locate` 无关；同一份代码上单独重跑 `sample-note.spec.ts` 8 条全过，最终一轮也过。

`feature-peek.spec.ts` 另用 `PATH2_E2E_SHOTS` 跑了一次，截图 `feature-peek-auto.png`（翻到只靠自动匹配引用的 AAPL 那一处：画线、图上标 step 那段）、`feature-peek-blind.png`（盲看标记上退掉后照列在窗里，页头 `2/5`）。

## 全量（合回前）

`PT_TICKET=14 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（`7cc0846`）：2605 条收齐、跑完，`final: known=5 ok=210`，只剩清单里登记过的已知失败（数据缺 pkl 三条、`throwback_v4` 四条、`test_self_contained` 一条），没有新登记。

## 研究目录自查

`git diff --name-only d29ad28 HEAD` 列出的文件里 grep `docs/research`：代码、测试、词表、说明书都没有；命中的只有 `.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md` 里原有的研究出处，本票改动的行里没有（`git diff` 的增删行里 0 处）。
