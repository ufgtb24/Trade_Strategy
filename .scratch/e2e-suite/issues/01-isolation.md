# e2e 不碰用户开着的前端和后端，系统 Chrome 配置进库

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-12-11 写票：人审来源——本票没有只有用户能判断的部分（是否隔离由上面的桩与进程核对机器判明），不设人审闸。
