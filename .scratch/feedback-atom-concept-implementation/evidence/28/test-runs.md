# 票 28 测试记录

代码版本：开工基线 2c824cd（调度分支 annotation-path2 上本票认领那一提交；本票做完时调度分支没有前进，不用合）。本 worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

## e2e 的环境

- 端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8128、前端 5228（`git update-index --skip-worktree`，不提交）；用户开着的标注工具在 8001 / 5171，没碰。e2e 一律临时后端加临时标注目录（`e2e/annotateHelpers.ts` 的 `startBackend`），没写 `annotations/`。全量前端口改回 8001 / 5171、取消 skip-worktree。
- 浏览器：同票 26，本机没有 playwright 1.60.0 自带的 chromium，用系统 Chrome：暂存目录里一份临时配置，照搬项目的 `playwright.config.ts`，只加 `use.channel: 'chrome'`、`outputDir` 放暂存目录、`reuseExistingServer: false`。
- 命令：`PT_TICKET=28 PATH2_E2E_PYTHON=<worktree>/.venv/bin/python npx playwright test -c <暂存目录>/pw-chrome.config.mts <spec…> --workers=1 --reporter=line`。

## 结果

| 命令 | 版本 | 结果 |
|---|---|---|
| 后端 `uv run pytest tests/path2_web -k "annotation or revision or changes or round"` | 0676fe5 前后 | 先 1 败（`revision.py` 按原子分组那一处漏传 `day`），补上后 917 过 |
| 前端单测整套 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | bce1efb | 164 个文件、2365 例全过（中途 `takeSpan` 先停等待再按等待认块，认不到块，改成按捕获的那份等待认） |
| `npm run build`（`vue-tsc -b && vite build`） | bce1efb | 通过 |
| e2e sample-note | 0fe45bc 前后 | 第 8 例先因预置编号写死撞号失败，改成按 `next_seq` 取号后 8 过 |
| e2e 17 个 spec（票 26 那 16 个：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates、band-cuts、tip-lang；名字过滤多带进了 shift-pair-feedback） | 0fe45bc | 63 过、1 败、4 没跑（16.9 分钟）。票 26 那 16 个全过（61 例 + 本票新加 2 例）。败的是 shift-pair-feedback 场景 1：等历史扫描列表里 `2026-07-11 15:39:23` 那一行超时——它要本机 outputs 里那份扫描和固定端口上的后端，和标注、补认无关，也不在票 26 的基线集里；同一文件后 4 例串行没跑 |
| e2e sample-note（审查修改之后：第 6 例预置补认记下 A 的样本日） | 8435960 的上一提交（审查修改） | 8 过 |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | 审查修改之后 | 39 个单元，`final: ok=39`，`complete=true` |
| 全量 `run_suite.py run` | 8435960 的上一提交（审查修改） | `final: known=5 ok=206`，`complete=true`；只剩清单里登记过的已知失败 |
| `git grep -n -E '两边都没有 ?(ref\|基准 event 起止)?也算' -- path2_web path2_web_ui/src .scratch/annotation-path2` | 审查修改之后 | 空（另用宽一点的 `两边都没有.{0,12}也算` 查 path2_web、path2_web_ui、tests、.scratch/annotation-path2，也空） |
| 改动新加的行里 grep `docs/research` | 审查修改之后 | 只有两份审查报告里「没有引用 docs/research」的陈述，代码、测试、注释、文档 0 处 |

## 改了的现有断言（行为有意改变）

- `tests/path2_web/test_annotation_heads.py`：`block_hits_cut` / `block_cuts` / `block_cut` 多一个参数（这一行所在记录的样本日）；「两边都没有 ref 也算」那条翻面（不带样本日时对不上）；新加样本日认、拿掉重挂、同一次形状共用三例与 `record_day`。
- `path2_web_ui/tests/annotate.head-cuts.spec.ts`：`sameAdd` / `blockHasCut` / `cutsOfLines` 多一个参数；两边都没有 ref 那条翻面；新加按样本日认一例。
- `path2_web_ui/tests/stores.band-cut.spec.ts`：点补认日期后等的那一份按补认自己的 ref 记（原来记块的 ref）。
- `path2_web_ui/tests/stores.sample-note.spec.ts`：新补的补认带 `sample_date`；新加一组「补认按形状或样本日认」（3 例）。
- `path2_web_ui/e2e/sample-note.spec.ts`：第 5 例补认带 `sample_date`；第 6 例预置补认记下 A 的样本日（在 B 上按同一次形状认）；新加第 7、8 例。
