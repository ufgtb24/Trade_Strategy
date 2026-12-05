# 票 27 测试记录

代码版本：开工基线 87a35a3（调度分支 annotation-path2 上本票认领那一提交）。本 worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

## e2e 的环境

- 端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8127、前端 5227（`git update-index --skip-worktree`，不提交）；开跑前两个端口都空着。用户开着的标注工具在 8001 / 5171，没碰。e2e 一律临时后端加临时标注目录（`e2e/annotateHelpers.ts` 的 `startBackend`），没写 `annotations/`。全量前端口改回 8001 / 5171、取消 skip-worktree。
- 浏览器：同票 26，本机没有 playwright 自带的 chromium，用系统 Chrome：暂存目录里一份临时配置，照搬项目的 `playwright.config.ts`，只加 `use.channel: 'chrome'`、把 `outputDir` 放到暂存目录。
- 命令：`PT_TICKET=27 PATH2_E2E_PYTHON=<worktree>/.venv/bin/python PATH2_E2E_SHOTS=<暂存目录>/shots npx playwright test -c <暂存目录>/pw-chrome.config.mts <spec…> --workers=1 --reporter=line`。

## 结果

| 命令 | 版本 | 结果 |
|---|---|---|
| `npx vue-tsc -b` | 42de69c（只改了源码） | 只剩测试文件里引用已删字段的报错，改测试后清零 |
| 前端单测整套 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | 7560233 | 164 个文件、2361 例全过 |
| e2e feedback-stretch、feedback（过滤串写成 `feedback.spec.ts`，顺带匹配进 shift-pair-feedback） | ce4e128 前的工作区 | feedback-stretch 第 3 例、feedback 第 641 行那例失败（下述），跑到 shift-pair-feedback 时手动停掉（不在本票范围，也不在票 26 跑过的 16 个 spec 里） |
| e2e feedback-stretch、feedback（路径写全） | ab08074 | 14 例全过（2.2 分钟） |
| e2e 16 个 spec（`--workers=1`，同票 26 那一组）：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates、band-cuts、tip-lang | ab08074 | 61 例全过（6.2 分钟）。全过，所以没有另跑基线比对 |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | 7cd3196 | 挑中整套前端单测（`unseen: path2_web/GLOSSARY.md`，没有测试读它），`final: ok=1` |
| 全量 `run_suite.py run`（已合进调度分支 5d42474） | fd5716f | `collected=2444 ran=2444 complete=true`，`final: known=5 ok=206`；失败的全是清单里登记过的已知失败（throwback_v4 四例、self_contained、两例缺 `datasets/pkls/AA.pkl`、一例缺 `ACUT.pkl`），后端 `tests/path2_web` 除登记的 tbseg 一例外全过、没改断言 |
| `npm run build`（`vue-tsc -b && vite build`） | fd5716f | 通过 |
| `git grep -n -E 'to stretch\|toStretch\|转成现象时段\|转成时段' -- path2_web_ui/src path2_web/GLOSSARY.md .scratch/annotation-path2/manual.md` | 9a51412 | 空 |
| 本票新加的行里 grep `docs/research` | 9a51412 | 0 处（旧 spec 原有 12 处引用，本票没加） |

第一轮 e2e 的两处失败都是测试本身要跟着改：feedback 第 690 行断言面板键列 `['issues', 'nodes', 'lines']`，现在多了 `stretch`；feedback-stretch 第 3 例在替代路径那一行打的字和第 1 例存过的一整行同字，提示列表弹出来接走了 Enter，面板没关——换成一句没写过的话（ab08074）。

## 改了的现有断言（行为有意改变）

- `tests/components/FeedbackPanel.spec.ts`：面板键列四处多了 `stretch`；新加 `feedback-nodes` 一行只有 node 按钮、紧接其后是行名 `stretch` 与只含 `+stretch` 的 `feedback-stretch-row`；行名悬停中英两版。
- `tests/stores.feedback-stretch.spec.ts`：「to stretch」一组（5 例）换成一例：拨过的块、存下重开的块上没有 `toStretch`，store 上没有 `toStretchHead`；Backspace 撤回那一头、再 `+stretch` 拖一段，存后那份切法记录删掉、现象时段在另起的第二行。
- `tests/stores.sample-note.spec.ts`：去掉对 `toStretch` 的两行（正样本不挂现象时段那句照留）。
- `tests/components.lines-editor-tips.spec.ts`、`tests/annotate.cut-bars.spec.ts`、`tests/stores.band-cut.spec.ts`：去掉已删的 `toStretch` 字段。
- e2e：`feedback.spec.ts` 那一例 `nodes` 一行按钮种类改成只有 `feedback-node`，另加 stretch 一行紧接其下的断言（DOM 相邻与上下位置）；第 690 行键列多 `stretch`。`feedback-stretch.spec.ts` 第 3 例改写（文件头写明覆盖什么）。
