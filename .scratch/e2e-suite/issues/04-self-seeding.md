# 默认不跑的 10 个页面测试改成自带小扫描，进默认跑和清单

Status: ready-for-agent
Progress: in-progress
Blocked by: 03
Claimed: 2026-12-11 parallel-tickets ticket-04 @ worktree impl/04-self-seeding

本文件中所有项目内路径均相对 repo root。

## Purpose

副图缩放、拖动、悬停十字线、K 线滚轮、按 Shift 配对反馈、扫描对话框这些图上和界面上的交互，重新有页面测试测着：改到相关代码时自动挑中。

## Source

- spec `.scratch/e2e-suite/spec.md`：「现状」里 B 类、D 类的分类；「一、隔离」I2、I3；「三、e2e 清单」C1、C2（清单与同步检查）；「五、B、D 类改成自带小扫描」F1～F4（用户 2026-12-11 的决定）；「各票共用的执行边界」。
- 票 01 的完成记录：标签 `@history-scan`、`@full-scan`，开关 `PATH2_E2E_ALL=1`，`useBackend` / `startBackend` 与 `Backend.base`、`Backend.outputs`；「只按代码核对、没实跑的」里关于 D 类与扫描进度流的那两条。
- 票 03 的完成记录：`.test-suite-e2e` 的单元写法、盯着的路径怎么得出、同步检查。
- 涉及的文件（都在 `path2_web_ui/e2e/`）：B 类 `kline-ctrl-wheel-right-anchor`、`shift-pair-feedback`、`subchart-band-zoom`、`subchart-scroll-drag`、`subchart-tooltip-crosshair`、`subchart-blankclick-yaxis`；D 类 `dev-ui-replication`、`flow`、`symbol-search`、`scan-dialog`（都是 `.spec.ts`）。

## Inherited Direction

- **改成自己先扫一两只股票再开图，改完进自动跑**（用户 2026-12-11 定，spec「五」）。这改了原来「要真扫描结果的单独标出、不自动跑」：原来的前提是手动还能跑，现在 B 类写死的扫描已不存在，D 类每次整池扫描。
- **种子扫描小**（F1）：不在界面上发起整池扫描。防的是每次几分钟的整池扫描，以及 app 被改后看不出是种子坏了还是界面坏了。
- **`scan-dialog` 仍在界面上测扫描对话框，只把范围填小**（F2）。
- **过时的断言按现状改，像真毛病的先问**（F3）。防的是为了让测试通过而把界面的毛病改成「期望」。
- **测试只打在自己的临时后端上**（spec I2）：不碰用户的前后端与 `configs/path2_web.yaml`。
- 共用执行边界全部。

## What to build

- 10 个文件各自在自己的临时后端上经接口现扫少数几只股票作种子（F1）；B 类找满足本文件需要的 `bottom_burst` 命中，种子没有命中时报清楚原因。
- `scan-dialog`：在对话框里填小范围发起扫描，取消、删扫描照旧在界面上做（F2）。
- 过时的断言照 F3 处理；文件头注释写清现在的前提（种子怎么来、测的是什么）。
- 以后要守的理由写进代码（本票做完后 spec 与票只是当时的记录，见 `docs/agents/issue-tracker.md`「Artifact boundaries」）：种子为什么只扫几只（整池扫描每次几分钟）、没命中为什么要报清楚（app 改了时分得清是种子坏了还是界面坏了）、`scan-dialog` 为什么在对话框里填股票代码。写在共用的种子辅助函数的说明里，各文件头注释指向它；没抽共用函数就写在各文件头注释里。
- 去掉 `@history-scan`、`@full-scan`；`.test-suite-e2e` 里这 10 个文件从不跑的注释挪成自动跑的单元（F4）：清单的生成部分由 `scripts/e2e_suite_manifest.py` 从代码推出，去掉标签后重跑它即可，不手挪；同步检查照旧通过。两个标签都不再用到时，连同 `ports.ts`、`playwright.config.ts`、`annotateHelpers.ts` 里关于它们的说明与 `PATH2_E2E_ALL`、生成脚本里管标签的部分（`SKIP_TAGS`、`skip_tag`、写「不跑」注释那段）和 `tests/test_e2e_suite_manifest.py` 的 `test_tagged_spec_becomes_skip_comment` 一起删掉；还有用到的就留着。
- `dev-ui-replication` 跑通后重拍它的截图基线（`e2e/dev-ui-replication.spec.ts-snapshots/`）。

## Scope and exclusions

- 不改产品代码（`path2_web/`、`path2_web_ui/src/`）；像界面毛病的照 F3 提问，不在本票修。
- 不改这 10 个文件以外的 spec，除非抽出共用的种子扫描辅助函数（放 `e2e/` 下的辅助文件）。
- 不做提速；不改清单里别的单元的参数。

## Acceptance criteria

- 默认的 `npx playwright test --list` 列出这 10 个文件；不加任何开关。
- 这 10 个文件用 `--workers=1` 跑一遍、用清单的跑法（`run_suite.py --manifest .test-suite-e2e run --only <这 10 个单元>`）跑一遍：都通过，或个别用例已登记为已知失败（写明原因）、已写成问题；两遍的用时写进完成记录。
- 每个文件的种子扫描范围（哪个 pattern、几只股票、日期段）与单文件用时写进完成记录；没有一个文件在界面上发起整池扫描（按代码核对：扫描请求里都带股票代码筛选）。
- 跑完 `git status --porcelain` 与跑前一致，主目录 `annotations/`、`outputs/` 没有变化（照票 01 的核对办法）。
- 按 F3 改过的每条断言在完成记录里列出：原来期望什么、改成什么、依据（提交或代码说明）。
- `.test-suite-e2e` 的同步检查通过；全量照实施票规则跑。

## Comments

- 2026-12-11 写票：用户在对话里答「好」，同意另开这张票（spec「五」）。人审来源——本票没有只有用户能判断的部分：断言改得对不对按 F3 有依据才改、没依据的写成问题问用户，不设人审闸。前置票 03：清单由票 03 先建，本票再把这 10 个文件挪进去，避免两张票同时改清单。
- 2026-12-11 票 03 合回（51c4a8e3）后照它的做法改了「What to build」里挪单元与标签退役那一条：清单生成部分由脚本推出，标签退役时生成脚本与同步检查里管标签的部分一起删。
- 暂停 2026-12-11（parallel-tickets，等独占）：10 个文件改成自带种子扫描、去掉两个标签、清单重新生成（56 个单元）、独立审查已照改，已把调度分支合进来（3f209a8f，分支尖 773590af）并跑过全量 known=5 ok=199；只差要整台机器空着的三遍页面测试，共约 10 分钟：① 这 10 个文件单进程跑一遍计时（约 3 分钟）；② 照清单 `run_suite.py --manifest .test-suite-e2e run --only` 这 10 个单元计时（约 1 分钟）；③ 合回前按改动挑出的那一批（改了 playwright.config.ts、ports.ts，挑中全部 56 个单元，约 5 分钟）；连同跑前跑后的 git status 与主目录 annotations/、outputs/ 核对；恢复：收到「机器已空出」后在 worktree /home/yu/PycharmProjects/Trade_Strategy-04-self-seeding 依次带 PT_TICKET=04 放后台跑这三遍，核对后写完成记录、合回
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时验收 11:21 开跑，PID 1760564（PT_TICKET=04，setsid 自成会话），worktree /home/yu/PycharmProjects/Trade_Strategy-04-self-seeding，代码 416aca5b 之前的分支尖 773590af；脚本 `.scratch/e2e-suite/evidence/04/acceptance/run.sh` 依次跑 ① 10 个文件单进程、② 照清单 --only 这 10 个单元、③ 按改动挑出的全部 56 个单元，前后各存一份 git status 与主目录 annotations/、outputs/ 清单；日志都在同一目录（workers1.log、manifest-only10.log、selected.log），跑完写 finished；查看：`ls .scratch/e2e-suite/evidence/04/acceptance/`、`kill -0 1760564`；停止：`kill -TERM -1760564`（整组）；续跑：中断了就在机器空着时在 worktree 根目录重跑 `PT_TICKET=04 sh .scratch/e2e-suite/evidence/04/acceptance/run.sh`；预计约 10 分钟
- 恢复 2026-12-11（parallel-tickets）：ticket-04 继续
