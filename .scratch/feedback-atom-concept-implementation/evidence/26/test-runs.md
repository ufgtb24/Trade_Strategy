# 票 26 测试记录

代码版本：开工基线 bc64df4a（调度分支 annotation-path2 上本票认领那一提交）。本 worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

## e2e 的环境

- 端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8126、前端 5226（`git update-index --skip-worktree`，不提交）；开跑前两个端口都空着。用户开着的标注工具在 8001 / 5171，没碰。e2e 一律临时后端加临时标注目录（`e2e/annotateHelpers.ts` 的 `startBackend`），没写 `annotations/`。全量前端口改回 8001 / 5171、取消 skip-worktree。
- 浏览器：本机 `~/.cache/ms-playwright` 里已经没有 playwright 1.60.0 自带的 chromium（第一次跑报 `Executable doesn't exist .../chromium_headless_shell-1223/...`），没有下载，改用系统 Chrome：暂存目录里一份临时配置 `pw-chrome.config.mts`，照搬项目的 `playwright.config.ts`，只加 `use.channel: 'chrome'`、把 `outputDir` 放到暂存目录。之前各票的 e2e 是在 playwright 自带的 chromium 上跑的，这次换了浏览器。
- 命令：`PT_TICKET=26 PATH2_E2E_PYTHON=<worktree>/.venv/bin/python PATH2_E2E_SHOTS=<暂存目录>/shots npx playwright test -c <暂存目录>/pw-chrome.config.mts <spec…> --workers=1 --reporter=line`。

## 结果

| 命令 | 版本 | 结果 |
|---|---|---|
| e2e 三个改到的 spec（feedback-deny-add、band-cuts、sample-note） | ccfe94c | 13 过、1 败、3 没跑：band-cuts 第 2 例「存下的切法记录画成虚线、一直画」多了一条虚线——第 5 例用的补认预置写在 beforeAll，前几例的 compare 也画出了它。改成第 5 例开头才预置（c187d5c） |
| band-cuts 单独 | c187d5c | 5 过 |
| e2e 16 个 spec（`--workers=1`）：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates、band-cuts、tip-lang | c187d5c | 61 例全过（6.0 分钟）。全过，所以没有另跑基线比对 |
| sample-note 单独（加了截图 sample-note-add.png） | 1cefc15 | 6 过 |
| e2e feedback-deny-add、band-cuts、sample-note、tip-lang（审查修改之后） | 357eec0 | 19 例全过 |
| 前端单测整套 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | 审查修改中途 | 164 个文件、2365 例全过 |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | c187d5c | 挑中整套前端单测与后端 path2_web 等 35 个单元，`final: ok=35`，`complete=true` |
| `npm run build`（`vue-tsc -b && vite build`） | ccfe94c | 通过 |
| `npx vue-tsc -b` | 357eec0 | 0 错误 |
| `git grep -n -E '还该有另一次\|one more' -- path2_web path2_web_ui/src .claude/skills/annotation-round` | 357eec0 | 空 |
| 改动文件新加的行里 grep `docs/research` | 357eec0 | 0 处 |

## 改了的现有断言（行为有意改变）

- `tests/stores.feedback-deny-add.spec.ts`「没有事件的块(none)不能否认」：`add: { on: false }` 改成 `add: null`（否认那一半不变）。「补认」一组（7 例）换成「反馈面板上不新补,已存着的照样显示、能点掉、能重拖日期」一组（6 例）：没存补认时两种块都没有 add、点也不记；none 块上已存的显示、重拖、Esc、训练段末日、存回同一份；有事件的块上已存的显示、点掉、点回、点掉后存只删它；等着时关面板；补认日期与拨过的相交存不了；删反馈时已存补认算留着的切法记录。
- `tests/stores.band-cut.spec.ts` 第 1 例：块上 `add` 改回 `null`。「补认（同反馈行首）」一组改成「band 上不新补,同一次形状上已存着的照样显示」（11 例）：新补都换成预置已存补认后点日期重拖。
- `tests/stores.sample-note.spec.ts`：新加「补认:只在正样本的 none 块上新补」一组（4 例）；Esc 逐层退那例改用没买到那天的 none 块。
- `tests/components/FeedbackPanel.spec.ts` 两例：有事件的块按钮只剩 `dates`、`deny`；none 块没有 `add`，悬停只写没有事件。
- `tests/components.lines-editor-tips.spec.ts`：`add` 悬停新文字（中英各核一次）。
- `tests/components.lines-editor-blind.spec.ts`：新加一例，盲看宿主上有事件的块和 none 块都没有 `add`。
- e2e：`feedback-deny-add` 第 2、3、6 例，`band-cuts` 第 3、5 例，`sample-note` 第 5 例改写、第 6 例新加（各文件头写明覆盖什么）。
