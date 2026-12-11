# e2e 不碰用户开着的前端和后端，系统 Chrome 配置进库

Status: ready-for-agent
Progress: done
Claimed: 2026-12-11 parallel-tickets ticket-01 @ worktree impl/01-isolation
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

任何 worktree 在任何时候跑 e2e，测的都是自己的代码、写的都是临时目录，用户的标注工具开着也不受影响，执行者不再手改端口、不再各写临时配置。

## Source

- spec `.scratch/e2e-suite/spec.md`：「目的」方向 2；「现状」的「端口与后端」（含不经 routeTo 的 spec 分类表）与「执行者现在的变通做法」；「一、隔离」I1～I6；「各票共用的执行边界」。
- 现有代码：`path2_web_ui/playwright.config.ts`、`path2_web_ui/e2e/ports.ts`、`path2_web_ui/e2e/annotateHelpers.ts`（`freePort`、`startBackend`、`routeTo`）、`path2_web_ui/e2e/annotationBackend.py`、`path2_web_ui/e2e/smallScan.ts`。

## Inherited Direction

- **前端端口每次运行自动选空闲的，不复用别人的前端**（用户 2026-12-11 定）。防的是跑到别的 worktree 或用户工具里的代码上。
- **用系统 Chrome 的配置进库**（用户 2026-12-11 定）。本机没有 Playwright 自带的 chromium。
- **默认碰不到用户的后端**（I2）。防的是在用户真在用的后端上建扫描、删扫描（`scan-dialog` 会删）、写标注、改 `configs/path2_web.yaml`；原来只有用 `routeTo` 的 spec 有这层保护。
- **要后端的 spec 各起各的临时后端**（I2，写规格时选的起点，可换，换了在完成记录里写明）。防的是共用一个后端时「拿历史第一条」、往历史里塞夹具、核对仓库状态的几个 spec 互相干扰。
- **要真扫描结果的 spec 单独标出、不自动跑**（用户 2026-12-11 定，I3）。按 spec 的分类是 B 类（写死的历史扫描已不存在）和 D 类（每次整池扫描）共 10 个文件，用户点名的三个都在里面。
- 共用执行边界全部。

## What to build

- 端口：每次 `playwright test` 在主进程里选一个空闲端口起本 worktree 的前端开发服务（`reuseExistingServer` 不再为真），经环境变量传给各 worker；`ports.ts` 不再读 `configs/path2_web.yaml`。
- 默认后端地址：前端的 `VITE_API_BASE` 指向一个没有服务的地址（同前端单测的 `http://127.0.0.1:9`），没转走的请求直接失败。
- spec 侧：A、C、D 三类（C 类含 `columns.spec.ts` 第 428 行那一例）改成自己起临时后端（`startBackend` + `routeTo`），测试代码里直接发给后端的请求也发给它；`miss-detection-walkthrough` 的夹具写进它那个临时后端的扫描目录，不再写仓库的 `outputs/`。B、D 两类打上标签、默认不跑，显式打开才跑；D 类显式打开时也只打在临时后端上。
- 浏览器：`playwright.config.ts` 用 `channel: 'chrome'`；输出目录每次运行各用各的。
- 文档：`ports.ts`、`playwright.config.ts`、`annotateHelpers.ts` 的模块说明写清现在的端口与后端来路、B、D 类为什么默认不跑、怎么显式打开；各 spec 头注释里「后端须外部启动」「端口由 configs/path2_web.yaml 决定」这类已不成立的前提改掉。

## Scope and exclusions

- 不建 test-suite 清单（票 03），不做提速（后写的提速票），不全跑清点（票 02）；本票只跑验收需要的那部分。
- 不改产品代码（`path2_web/`、`path2_web_ui/src/`），除非隔离本身非改不可（例如临时后端需要一个现在没有的启动参数），改了在完成记录里说明。
- B、D 类不在本票里改写成自带小扫描，只打标签（怎么处理见 spec「待定」）；D 类不必在本票里跑通。
- A、C、D 类只改到「跑在自己的临时后端上」为止；因过时或别的原因仍不过的，不在本票修。
- 截图基线（`e2e/dev-ui-replication.spec.ts-snapshots/`，D 类）：本票不重拍。

## Acceptance criteria

- 用户的标注工具开着时（或在它的端口上有别的进程），在本票 worktree 里跑一组原来就用 `routeTo` 的 spec，和 A 类全部、C 类全部：原来就用 `routeTo` 的与 A 类都通过；C 类每个文件要么通过，要么失败原因与用户的后端无关（写进完成记录）；D 类不在验收里跑；前端进程的工作目录是本 worktree（按进程号查）。
- 在一个把本 worktree 的 `configs/path2_web.yaml` 端口临时指向记录用桩（桩在那两个端口上监听、记下收到的每个请求）的环境里跑上面几组：桩收到的请求为 0。核对完把配置改回、桩按进程号关掉。
- 同时开两条 `playwright test`（不同的 spec 组，`--workers` ≥ 2）：两边都通过，前端端口不同，输出目录互不清掉。
- 跑完 `git status --porcelain` 与跑之前一致；`annotations/` 与主目录 `outputs/` 的修改时间没有变化；系统临时目录里本次运行建的目录已删。
- 默认的 `npx playwright test --list` 不含 B、D 类；显式打开后列得出来。D 类的代码里不再有发往 `configs/path2_web.yaml` 端口的地址（按代码核对）。
- 不再需要任何不入库的临时配置：验收的全部命令只用库里的 `playwright.config.ts`，命令原样写进完成记录。
- 前端单测与 `.test-suite` 全量照实施票规则跑。

## 完成记录

合回：215a09af（`--no-ff` 合入 `impl/01-isolation`，分支尖 1cfada2f）。全量与定稿验收跑在 ccc6ab57 上；之后只加了 `.scratch/` 下的证据（`git diff --quiet ccc6ab57 HEAD -- . ':!.scratch' ':!docs' ':(exclude,glob)*.md'` 成立）。没改产品代码（`path2_web/`、`path2_web_ui/src/` 无改动）。

### 做了什么

- **端口与地址**（`path2_web_ui/e2e/ports.ts`）：不再读 `configs/path2_web.yaml`。`playwright test` 主进程里同步选一个空闲端口当前端端口，连同运行编号、本次运行的临时目录经环境变量（`PATH2_E2E_FRONTEND_PORT`、`PATH2_E2E_RUN_ID`、`PATH2_E2E_TMP`）传给 worker，worker 里读不到就报错。`apiBase` 改为没有服务的 `http://127.0.0.1:9`（同前端单测；先实测过 Chrome 下 `page.route` 能转走发往 9 号端口的请求，含 EventSource），前端的 `VITE_API_BASE` 就是它。
- **配置**（`path2_web_ui/playwright.config.ts`）：`reuseExistingServer: false`；`channel: 'chrome'`；`outputDir` 每次运行一个 `test-results/<运行编号>/`，HTML 报告（`--reporter=html` 时）在 `playwright-report/<运行编号>/`（放进 outputDir 里 Playwright 报冲突）；浏览器的 `TMPDIR` 放进本次运行的临时目录（系统 Chrome 会在 `/tmp` 留下 `com.google.Chrome.chrome_chrome_url_fetcher_.*` 目录不删）；`globalTeardown`（`e2e/globalTeardown.ts`）在整次运行结束后按记下的进程组号关掉 afterAll 没跑到的临时后端，再删本次运行的临时目录。
- **默认不跑的两类**：B 类 6 个文件打 `@history-scan`，D 类 4 个文件打 `@full-scan`，配置的 `grepInvert` 默认排除；`PATH2_E2E_ALL=1` 时不排除，再用 `--grep` 挑。命令行的 `--grep`/`--grep-invert` 在 Playwright 1.60 里叠加在配置之上，打不开它们。
- **临时后端**（`e2e/annotateHelpers.ts`）：`startBackend` 的目录建在本次运行的临时目录里、进程自成进程组并记下进程号；`stopBackend` 整组 SIGKILL 后删目录（温和地关时，后端会把手上的大涨段清单算完，在目录删掉之后又写回缓存，实测留下过目录）；新增 `useBackend(setup?)`：本文件或所在 describe 共用一个临时后端、每个测试的页面先 `routeTo`（侧栏条目用页面自己的初始值）；`Backend` 加 `outputs`（扫描输出目录）。
- **A、C、D 类改成各起各的临时后端**：A 类 3 个（`smallScan.ts` 改为在给定后端上现扫，不再另删）；C 类 `annotate-open-by-symbol`、`annotate-rally-random`（看图不落盘那例的快照改看临时后端目录）、`miss-detection-walkthrough`（夹具脚本改为从参数接收扫描输出目录、写进临时后端；四张截图改写进测试结果目录——原来写进仓库 `docs/superpowers/e2e_screenshots/`，既没入库也没被忽略；「入口 E」的两个临时目录改建在本次运行的临时目录里并用完删掉）、`columns.spec.ts` 第 428 行那一例（包进一个 describe，自起后端）；D 类 4 个（`scan-dialog` 的 `fetch` 改发给临时后端）。
- **注释**：各 spec 头注释里「后端须外部启动」「端口由 configs/path2_web.yaml 决定」「localhost:8000」等已不成立的前提改掉；B 类头注释写明写死的扫描已不存在、本文件不起后端、默认不跑。

### 验收

验收命令全部在 `path2_web_ui/` 下、只用库里的 `playwright.config.ts`，没有任何不入库的临时配置：

1. 默认列表：`npx playwright test --list` → 183 例、46 个文件，不含 B、D 类；`PATH2_E2E_ALL=1 npx playwright test --list` → 229 例、56 个文件；`PATH2_E2E_ALL=1 npx playwright test --list --grep '@full-scan|@history-scan'` 列出 B、D 共 10 个文件 46 例。
2. 桩环境（代码 ccc6ab57）：用户的标注工具当时没开（`ss -ltnp` 查 5171、8001 都空着）；没去占这两个真实端口（占着会让用户这段时间起不了工具），用验收第 2 条的办法：把本 worktree 的 `configs/path2_web.yaml` 的 `frontend_port`、`backend_port` 临时改成 15171、18001，在这两个端口的 127.0.0.1 与 ::1 上起记录用桩（按 TCP 连接记，记下第一段字节）。阳性对照：`curl` 经 localhost、127.0.0.1、[::1] 各打一次，桩记下 3 条。然后跑：
   `PT_TICKET=01 npx playwright test e2e/feedback-atom-peek.spec.ts e2e/annotate-boxes.spec.ts e2e/annotate-compare.spec.ts e2e/scan-tier.spec.ts e2e/shift-copy-dates.spec.ts e2e/tip-lang.spec.ts e2e/feedback.spec.ts e2e/columns.spec.ts e2e/fold-rows.spec.ts e2e/hit-event-disambig.spec.ts e2e/sidebar-chart-focus.spec.ts e2e/annotate-open-by-symbol.spec.ts e2e/annotate-rally-random.spec.ts e2e/miss-detection-walkthrough.spec.ts --workers=2`
   - 结果：47 过、3 失败、1 按条件跳过、4 没跑到（2.6 分钟）。原来就用 `routeTo` 的 8 个文件（含唯一在页面侧直接用 `apiBase` 的 `feedback-atom-peek`）全过；A 类 3 个文件全过，其中 `sidebar-chart-focus` 第 2 例按条件跳过（这次小扫描里没有同一天叠着几次 hit 的股票），不算过也不算失败；C 类见下面「没过的」。
   - 桩：跑完仍是阳性对照那 3 条，本次运行 0 个连接。前端：按监听端口找进程号，开发服务在 45377 端口，工作目录 `/home/yu/PycharmProjects/Trade_Strategy-01-isolation/path2_web_ui`。
   - 跑后：worktree 的 `git status --porcelain` 与跑前一致；`--ignored` 的清单去掉本次测试结果目录后一致；主目录 `annotations/`、`outputs/` 的文件清单、大小、修改时间与两个目录本身的修改时间都不变；`/tmp` 顶层清单不变；没有残留的临时后端进程。之后把配置改回、按记下的进程号关掉桩，`git status` 干净。
   - 写死地址那部分桩看不到，按代码搜：定稿代码里 `path2_web_ui/e2e/` 与 `playwright.config.ts` 中 `localhost|:8000|8001|5171|5170` 只剩 `ports.ts` 的 `baseURL`（本次自选的前端端口）；D 类代码里没有 `apiBase`/`API_BASE`/配置端口。
3. 并发（代码 4419aecf，即审查修改之前；当时这份配置也指着桩，那次提交里误带的配置改动后来从分支里改写掉了）：同时开两条，`--workers=2`：
   - X：`e2e/fold-rows.spec.ts e2e/hit-event-disambig.spec.ts e2e/sidebar-chart-focus.spec.ts e2e/scan-tier.spec.ts e2e/tip-lang.spec.ts e2e/annotate-open-by-symbol.spec.ts` → 15 过、1 按条件跳过；
   - Y：`e2e/feedback-atom-peek.spec.ts e2e/annotate-boxes.spec.ts e2e/annotate-compare.spec.ts e2e/shift-copy-dates.spec.ts e2e/columns.spec.ts` → 19 过；
   - 前端端口 41693 与 43121，两个 `test-results/<运行编号>/` 都在、各有自己的 `.last-run.json`（passed）和截图；跑后 git status、主目录两处、`/tmp` 清单都不变；桩连接数不变。
4. 收尾清理另测：只跑 `--list` 后 `/tmp` 不变；`--reporter=list,html` 跑一组后报告落在 `playwright-report/<运行编号>/`、没有冲突报错。
5. 前端单测：`select_tests.py --run` 挑出 `cmd:vitest`，通过。全量：`run_suite.py run`（ccc6ab57）`final: known=5 ok=198`，没有新失败，已知失败都是清单里登记过的。

证据：`evidence/01/acceptance/`（桩与快照脚本、桩日志、开发服务进程记录、各组运行日志、跑前跑后状态的哈希、全量日志）；两份独立审查报告 `evidence/01/code-review-standards.md`、`code-review-spec.md`。

### 没过的（C 类，都与用户的后端无关：跑时桩收到 0 个连接）

- `annotate-rally-random` 第 3 例「看过什么一律不记」：`spawnSync /bin/sh ENOBUFS`。`git status --porcelain --ignored --untracked-files=all` 的输出在本 worktree 约 3.5 MB、主目录约 4.3 MB（主要是 `.venv/lib` 与 `node_modules` 下的被忽略文件），超过 Node `execSync` 默认 1 MiB 的缓冲区；在主目录同样会失败。
- `annotate-rally-random` 第 5 例「切到前三档再回 scan 档:扫描列表的滚动位置还在」：期望 217、实际 213，三次运行（两次在两个 worker 下、一次单进程单文件）都一样。原因没查明。这例在本票之前一直打在用户的后端上（规格推断那里的历史第一条过不了数据墙、跑不起来），没有旧底可比，留给票 02 判。
- `miss-detection-walkthrough`：夹具脚本读 `datasets/pkls/DGNX.pkl`，共用数据里没有 `datasets/pkls/`（与 `.test-suite` 里几条已知失败同因），准备步骤失败，入口 A 记为失败、B～E 没跑到。所以本票对它的改动（夹具写进临时后端、截图改路径、入口 E 的临时目录清理）只按代码核对过，没实跑；数据墙那一关（夹具没有 `data_until`）也没走到。

### 只按代码核对、没实跑的

- D 类 4 个文件改完没启动过，只列过。界面上发起的扫描，进度流（EventSource）经 `routeTo` 的 `route.fetch` 转发时会被缓冲到扫描结束才交给页面。
- `globalTeardown` 里「按进程号关掉 afterAll 没跑到的后端」那个分支没执行过（每次都是正常收尾）；删整个临时目录那一步每次都执行了。

### 改了的共用机制（给后面的票）

- `ports.ts` 的导出：`apiBase` 现在是没有服务的地址，测试里直接发给后端的请求要用 `Backend.base`；新增 `runId`、`outputDir`、`reportDir`、`runTmp`、`browserTmp`。
- 标签 `@history-scan`、`@full-scan` 与开关 `PATH2_E2E_ALL=1`。
- `stopBackend` 改为整组立即结束，所有用 `startBackend` 的 spec 都受影响（本票跑过的 8 个原来就用 `routeTo` 的文件都过）。
- `test-results/<运行编号>/`、`playwright-report/<运行编号>/` 不再自动清，会越积越多（都在 git 忽略里）；`--last-failed` 读不到上一次运行的结果（每次运行的 outputDir 不同）。
- 每个临时后端首次算大涨段清单约半分钟，`routeTo` 的 `route.fetch` 默认 30 秒超时；这次两个 worker 下没出现超时，更多 worker 下没试过。票 02 量多进程用时时留意。
- 本票开新 worktree 时 `uv sync` 联网报 403（清华源），`uv sync --offline` 用缓存装好。
- 核对未开始的票 02、03：没有条文因本票变得不成立，没改。

### 审查

code-review 两个子代理的意见已照改：函数说明补齐；`useBackend` 去掉 11 处都传同一个值的选项；B 类头注释改成现状；后端脚本名、进程号文件名、扫描输出目录各只在一处定义；`ports.ts`、`annotateHelpers.ts` 写明 B、D 两类为何默认不跑；HTML 报告目录移出 outputDir。没改的坏味道一条：「`ports.ts` 已不只装端口，名字对不上」——票与规格都按这个文件名指称它，改名要动十几个文件的导入、行为上没有收益。

### 与规格起点的差别

- 「各文件各起一个临时后端」照做（`columns.spec.ts` 里两组各一个）。
- 规格之外为 I6「跑完不留痕」加的：后端整组关、`globalTeardown`、浏览器临时目录、`miss-detection-walkthrough` 截图改路径与入口 E 清理。


## Comments

- 2026-12-11 写票：人审来源——本票没有只有用户能判断的部分（是否隔离由上面的桩与进程核对机器判明），不设人审闸。
