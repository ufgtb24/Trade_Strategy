# 票 10 测试记录

代码版本按各项写在表里：5f3b15a 合进调度分支 annotation-path2（到 1c0e6cf，无冲突）后跑了后端测试与全套 e2e；审查后改到 f8cff76，再照 advisor 核对改「认可按记录自己的见到的段判」到 86997ee，这两次之后重跑了 vitest、vue-tsc 与反馈相关的 e2e。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8090、前端 5190（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑，5190 上的 vite 核过是本 worktree 起的（进程工作目录 `…-10-head-endpoint-cuts/path2_web_ui`）；合回前已改回原值并取消 skip-worktree。e2e 只用临时后端加临时标注目录，没碰 8001 / 5171。

## 结果

| 命令 | 开工前基线 | 改后 |
|---|---|---|
| `npx vitest run`（path2_web_ui），86997ee | — | 144 个文件、1974 例全过（新加 `annotate.head-cuts`、`stores.feedback-cuts`；`stores.feedback`、`components.feedback-clicks`、`components/FeedbackPanel` 跟着面板多一个 `cuts` 键、一天的段两头分开写改了期望） |
| `npx vue-tsc --noEmit`，86997ee | — | 0 错误 |
| `uv run pytest -q tests/path2_web tests/scripts`，合进调度分支后（5f3b15a + 1c0e6cf） | — | 1321 过、2 跳过、1 失败：`test_serialize_tbseg_walked_from_container`（读本机没有的 `datasets/pkls/ACUT.pkl`，前几张票记过）。本票没改后端代码 |
| e2e 15 个文件（下列），`--workers=4`；基线在开工前的 d84aaf4，改后在合进调度分支后（5f3b15a + 1c0e6cf） | 前 14 个文件共 47 例：40 过、3 失败（`columns.spec.ts:428`、`feedback.spec.ts:486` 悬停偶发、`shift-pair-feedback.spec.ts:119` 读不到扫描历史）、4 例没跑（shift-pair-feedback 串行的后几例） | 加上新的 `feedback-cuts.spec.ts` 共 52 例：46 过、2 失败（`columns.spec.ts:428`、`shift-pair-feedback.spec.ts:119`，都是基线就失败的）、4 例没跑（同基线）。没有新增失败 |
| 审查后（f8cff76）再跑 `feedback-cuts`、`feedback-lines`、`feedback-panel-keep`、`feedback.spec`（命中的文件含 shift-pair-feedback） | — | 26 例：21 过、1 失败（`shift-pair-feedback.spec.ts:119`，基线就失败）、4 例没跑（同基线） |
| 改认可的判法后（86997ee）再跑 `feedback-cuts`、`feedback-lines`、`feedback-panel-keep`、`feedback-verdicts` | — | 12 例全过 |
| 再合进调度分支（票 19 合回后，到 a7599ba）后：`pytest tests/path2_web tests/scripts`、`vitest`、e2e `feedback-cuts` + `feedback-lines` | — | 后端 1345 过、2 跳过、1 失败（同上 tbseg）；vitest 1974 例全过；e2e 8 例全过 |
| 本 diff 新加的行里 grep `docs/research` | — | 0 处。改动文件里命中的只有旧 spec `.scratch/annotation-path2/spec.md` 原有的 12 行 |

e2e 的文件参数：`annotate-direct-links annotate-feature-definition annotate-compare annotate-grouping annotate-boxes columns annotate-ref-peaks feedback-panel-keep feedback-verdicts feedback.spec shift-copy-dates annotate-samples scan-tier feedback-lines`（`feedback.spec` 按子串也命中 `shift-pair-feedback.spec.ts`，基线与改后同样），改后另加 `feedback-cuts`。

## 新 e2e `feedback-cuts.spec.ts`（串行 5 例，临时后端 + 临时标注目录）

new_step 对 W底（CRNC，基准 node step），bb_v1 对 bb测（AMTX，基准 node burst；一个 hit 里有三个 bo）。日子由 `e2e/headShapesOf.py` 从后端取出的四样现挑：一族至少三个 hit、阶跃相同、新平台终点各不相同。

1. 没点日期就滚，日期不动；点了再滚、↑↓ 一格一根交易日；Shift+↑ 与 Shift+滚轮一格 5 根；←/→ 日期不动、竖线不走；空格出 `agree`；Backspace 回到没动；起点拨了又拨回 app 那天。存下一份切法记录，只带拨过的终点，`seen`、`app_ver`、`ref` 照块。`≠app` 的悬停：写前按眼前这一版，存后状态接口的 `cuts` 给了这一份的核对事实，`tagTitle(check.ends)` 与写前的悬停一字不差，重开面板显示的也是它。截图 `feedback-cuts-panel.png`。
2. 另一条反馈（同一族另一个买点日）挂 step：块上显示的就是那一份；再拨起点存下，存储里只有一份，两条反馈重开显示一致。
3. 删第二条反馈：切法记录还在；提示条 `deleted` 那一行写 `annotated cut kept`，悬停写 1 份。
4. 整族面板挂 new_plat：终点写 `…`；第一次拨从这一族第一个买点日那一段的终点起往后一根；存下的切法记录 `seen` 是块的各段、不带起点。
5. bb_v1 的 bo（点事件）：块上一个日子，`×3`；拨第一组后点 `×3` 换到第二组，日期回到第二组 app 那天，再拨；存下的只有第二组那一份，起止都是拨到的那天（第一组那份草稿不再挂在行首上，不存）。

调 e2e 时踩到一处真 bug：日期的状态类名用了裸的 `app`，撞上页面根 `App.vue` 的 `.app { display: grid; height: 100vh }`，没动的日期被撑成一整屏高、面板跑出视口。类名改成 `is-app` / `is-agree` / `is-moved`。
