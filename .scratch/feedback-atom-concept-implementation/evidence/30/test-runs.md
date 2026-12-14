# 票 30 测试记录

## e2e 的环境

- 端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8093、前端 5193（`git update-index --skip-worktree`，不提交）；用户开着的标注工具在 8001 / 5171，没碰。e2e 一律临时后端加临时标注目录（`e2e/annotateHelpers.ts` 的 `startBackend`），没写 `annotations/`。全量前端口改回 8001 / 5171、取消 skip-worktree。
- 浏览器：同票 26、28、29，用系统 Chrome：暂存目录里一份临时配置，照搬项目的 `playwright.config.ts`，`@playwright/test` 按 worktree 里 `node_modules` 的绝对路径引入，只加 `use.channel: 'chrome'`、`outputDir` 放暂存目录、`reuseExistingServer: false`。
- 命令：`PT_TICKET=30 PATH2_E2E_PYTHON=<worktree>/.venv/bin/python npx playwright test -c <暂存目录>/pw-chrome.config.mts <spec…> --workers=1 --reporter=line`。

## 跑过的

| 跑了什么 | 代码 | 结果 |
| --- | --- | --- |
| 前端单测 annotate.atom-peek、render.peek-chart、components.atom-peek、components.lines-editor-places（新）与改到的 floating-panel、esc-layers、feedback-page、FeedbackPanel | 02247a4 | 全过 |
| e2e feedback-atom-peek（新） | 7c264df | 第一遍：翻到另一只股票时小图重挂、测试读图的小工具拿到空的图（测试的毛病，改成取不到时为空、接着等）；看截图发现窄带上的横杠铺满整条（类目轴写了 `min: 'dataMin'`，按窄带上的数据缩成各段那一截），修掉并在单测里加一条；之后 4 过 |
| e2e 回归：票 29 那 17 个 spec 加本票的 feedback-atom-peek | 6eb8a08 | 70 过。按名字筛的 `feedback.spec.ts` 顺带把 shift-pair-feedback 也收了进来（它要一份历史扫描文件，第 1 例在打开扫描那一步就超时、其余 4 例没跑；票 29 同样不带它），不在这一组里 |
| 代码审查之后 e2e feedback-atom-peek、feedback-hints、feedback-stretch、feedback-atoms、sample-note、feedback-atom-to-text、feedback-panel-keep | c5b5356 | 29 过（3.0 分钟） |
| 原话浅灰底只包住字之后 e2e feedback-atom-peek（重截两张图） | fbae27b | 4 过 |
| 前端单测全部（`VITE_API_BASE=http://127.0.0.1:9 npx vitest run`） | fbae27b | 169 个文件 2432 例全过 |
| 前端构建 `npm run build`（含 vue-tsc） | fbae27b | 通过 |
| 全量 `run_suite.py run`（调度分支 8e04930 没前进，合进来无改动） | fbae27b | `ok=206 known=5`，没有新失败 |
| 改动新加的行里 grep `docs/research` | fbae27b | 只在两份审查报告「没有引用它」的陈述里 |

## 截图

- `peek-over-subchart.png`：反馈面板开着（B，挂了 step、打了半行、拨了一头），从 `places 4` 打开对照窗，默认盖在副图那一带，主图 K 线露着；窗里是 AAPL 那一处：页头、原话、窄带上的 step 与现象时段、虚线框是这一处的日子（e2e feedback-atom-peek 第 1 例）。
- `peek-enlarged.png`：侧栏组头 `places` 打开后拖页头挪上去、拖右下角拖大之后（第 3 例）。
