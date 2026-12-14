# 修掉「大涨段随机看图」页面测试的两例旧失败，删掉临时登记

Status: ready-for-agent
Progress: done
Claimed: 2026-12-11 parallel-tickets ticket-05 @ worktree impl/05-rally-old-failures
Blocked by: 03

本文件中所有项目内路径均相对 repo root。

## Purpose

`annotate-rally-random.spec.ts` 不再整个文件登记为已知失败，同文件另外三例（rally 页点一行开图、random 抽图、切档后找图清单的页签和滚动位置还在）重新有保护；顺带修好扫描列表切档回来滚动位置往回缩的界面毛病。

## Source

- 问题 `.scratch/e2e-suite/questions/Q01-rally-partial-known.md`：路线 A（用户 2026-12-11 选定）。
- spec `.scratch/e2e-suite/spec.md`：「三、e2e 清单」C3；「各票共用的执行边界」。
- 票 02 的 `.scratch/e2e-suite/evidence/02/inventory.md`：二.1 的表与说明 ①（ENOBUFS）、②（滚动位置差 4 px），诊断在同目录 `raw/diag/`（`git-status-size.txt`、`scroll.log`）与 `scripts/diag-rally.spec.ts`。
- 票 03 的完成记录：`.test-suite-e2e` 里这个文件的临时登记。
- 代码：`path2_web_ui/e2e/annotate-rally-random.spec.ts`（「看过什么一律不记、random 页不落盘」用 `execSync` 读 `git status --porcelain --ignored --untracked-files=all`；「切到前三档再回 scan 档：扫描列表的滚动位置还在」）；`path2_web_ui/src/components/SidebarResultList.vue`（虚拟滚动按 `ROW_H = 26` 估算行高）。

## Inherited Direction

- **修掉这两例，而不是改 test-suite 按用例登记或整个文件登记了事**（用户 2026-12-11 选 Q01 路线 A）。防的是同文件另外三例被已知失败盖住、改坏了报不出来。
- **测试那例只改测试，保留它要核对的事**：看图过程不往磁盘写东西（仓库、临时后端的标注与输出目录、浏览器存储都不变）。防的是为了不报错把核对本身削弱。
- **界面那例改产品代码**：扫描列表按实际行高算，切回 scan 档时滚动位置不往回缩。这是用户平时用得到的界面行为。
- 共用执行边界全部。

## What to build

- 「看过什么一律不记」：读 git status 不再超出缓冲区（放大缓冲区，或只读它要核对的目录，执行者定），核对的范围不缩小；仓库里有 `.venv`、`node_modules` 时照样能跑。
- 扫描列表（`SidebarResultList.vue`）：虚拟滚动用的行高与实际渲染的行高一致（按实际量出，而不是换一个写死的数，免得换字体或换机器又对不上，执行者定），列表被 `v-show` 藏起再显示后，滚动位置与藏起前一致；长列表同样成立。
- 前端单元测试补一条：藏起再显示后滚动位置不变（含行数多的列表）。
- 删掉 `.test-suite-e2e` 里 `annotate-rally-random` 的临时已知失败登记。

## Scope and exclusions

- 不修同文件「random 抽图」那例的竞态（票 02 二.2：读图太早；清单的跑法会把并行时没过的文件单独重跑），除非修这两例时顺手就能修，修了在完成记录里说明。
- 不改扫描列表的其他行为（排序、筛选、样式）。
- 不改 test-suite skill。

## Acceptance criteria

- `annotate-rally-random.spec.ts` 的 5 例：`--workers=1` 单跑全过；照清单（`run_suite.py --manifest .test-suite-e2e run --only <这个文件的单元>`）跑也全过。
- 「切到前三档再回 scan 档」那例：滚到底后切走再切回，位置与切走前相同（原来 217 对 213）；新加的前端单元测试覆盖一份行数多的列表。
- 「看过什么一律不记」那例：在仓库有 `.venv`、`node_modules` 的 worktree 里通过；核对的目录与原来相同（在完成记录里列出改前改后读的范围）。
- `.test-suite-e2e` 里不再有这个文件的已知失败登记；`run_suite.py --manifest .test-suite-e2e run` 不报这个文件的 `known:`。
- 页面测试按改动挑出的、前端单元测试与 `.test-suite` 全量照实施票规则跑。

## 完成记录

2026-12-11 ticket-05。合回：fbc2ea91（`--no-ff` 合 `impl/05-rally-old-failures` 尖 1ad870b6；测过的代码是 16fc8814，之后只合进了 `.scratch/` 与 `CLAUDE.md` 的改动）。证据在 `.scratch/e2e-suite/evidence/05/`。

**看图不落盘那例（现 `annotate-rally-random.spec.ts:206`）**：只改测试，核对的事不变（仓库文件、临时后端的标注与输出目录、浏览器存储都不变）。
- 改法（执行者定的两条都用了）：`git status --porcelain --ignored --untracked-files=all` 改成在 git 那一侧用路径排除，不再读完再滤；缓冲区放宽到 64 MiB。
- 改前读的范围：整个仓库的上述输出，读完按 7 条路径开头的规则滤掉 `.venv/`、`.pytest_cache/`、`.playwright-mcp/`、`path2_web_ui/node_modules/`、`path2_web_ui/test-results/`、`path2_web_ui/playwright-report/` 和任意一层的 `__pycache__/`。
- 改后读的范围：同一条命令，排除的正是这 7 处（`':(exclude)…'` 与 `':(exclude,glob)**/__pycache__/**'`）。
- 对照（`raw/scope-diff.txt`，脚本 `scripts/scope_diff.mjs`）：改后读到的是改前的子集，多出 0 行。少掉的只有文件名带中文、被 git 加了引号的 `.venv` 与 `test-results` 下的文件（本 worktree 8 行，主目录 4 行）：旧规则按路径开头匹配，碰到引号就漏，文件头本来就写明这些不算。
- 输出大小：本 worktree 385 字节，主目录约 276 KB（几乎全是共用数据目录 `datasets/pkls_until_20251231` 的 5768 行，会越来越多，所以缓冲区仍放宽）。

**扫描结果列表滚动位置（`SidebarResultList.vue`）**：只改行高这一处，排序、筛选、样式没动。
- 虚拟滚动不再用写死的 26，改用量出的行高：量第二条数据行（只有一行时量那一行；不量补白行、探索对照行），量出 0（藏起、还没渲染）保留上次的值，量到之前按 26 估。上下补白、可视行区间、PageUp / PageDown 跟随都用它。
- 为什么量第二行：Chrome 里表格边框是合并的，紧跟在补白行后面的那一行少分到半条边框，是 26.5 px，别的行 27 px。量第一行时（30c4a15c），500 行的列表滚到底切走再切回，位置从 13150 缩到 12909，少 241 px；诊断先跑出这个，才改成量第二行（`raw/diag-long-list-first-row.log`）。
- 剩下的半像素：上方有补白行时，内容总高比「行数 × 行高」少 0.5 px；藏起时上方没有补白，总高只会更高，不会截短滚动位置。
- 真实浏览器长列表诊断（`raw/diag-long-list.log`，跑在 bbfd93d6 的组件代码上；脚本 `scripts/diag-long-list.spec.ts`）：500 行，设备像素比 1 与 1.25，滚到中间（6000）与滚到底（13392），切到 annotate 再切回，位置都不变。12 行的 e2e 那例原来 217 对 213，现在通过。
- 顺带看到、未查原因：诊断时给页面根元素设 CSS `zoom: 1.1`，滚到底时一行数据都没渲染。前端代码里没有给任何元素设 CSS `zoom`，浏览器自带的缩放也不走这条路（像素比 1.25 那组正常），本票不管。

**前端单元测试** `path2_web_ui/tests/components/SidebarResultList.virtual-scroll.spec.ts`：500 行，滚到中间、滚到底两例，照 Chrome 的样子假装行高（27 px，紧跟补白行的 26.5 px），核对藏起时的内容总高容得下原来的滚动位置、再显示后渲染区间不变。
- 现代码通过；改前代码（写死 26）「底部」那例红，「中间」那例过（改前只截短离底不到差额的位置，中间本来不受影响）；量第一行的写法两例都红（`raw/unit-test-three-way.log`）。
- `vue-tsc --noEmit`（含 `tests/`）没有报错。

**清单** `.test-suite-e2e`：删掉手写部分 `annotate-rally-random` 的临时已知失败登记，上方注释留给仍在的 miss-detection 那条；生成部分没动（`tests/test_e2e_suite_manifest.py` 通过）。

**验收与测试**（都在有 `.venv`、`node_modules` 的本 worktree 里）：
- `--workers=1` 单跑整个文件：5 passed（`raw/accept-direct-workers1.log`）；`run_suite.py --manifest .test-suite-e2e run --only cmd:e2e-annotate-rally-random`：ok（`raw/accept-run-suite-only.log`）。
- 按改动挑出的页面测试跑了三遍，挑中的 46 个单元就是清单的全部单元，等于全跑：第一遍 ok=44、known=1、`feedback-verdicts` 报 conflict?（300 s 时限内只输出了开头一行，单独重跑 10.6 s 通过，`raw/e2e-feedback-verdicts-alone.log`；与本票改动无关的代码路径）；合回前两遍（调度分支前进过一次）都是 ok=45、known=1（只剩 miss-detection），不报这个文件的 `known:`。
- `.test-suite` 全量合回前两遍：known=5、ok=199（`raw/full-suite-merge*.log`）。
- 「random 抽图」那例的竞态（票 02 二.2）没动，这几遍都通过。

**代码审查**（`review-standards.md`、`review-spec.md`）：没有硬违规与缺做。改了测试常量名、测试文件头用词，删了组件注释里的「jsdom」；测试里的「数据行」判法与组件的选择器写在两处不改：测试的假排版是照浏览器独立建模的。

**共享机制**：改了 `.test-suite-e2e` 手写部分（与票 04 约定只动这一条）和扫描结果列表的滚动行为。用到它们的未开始票：无（01～03 已完成，04 进行中）。

**其他**：建 `.venv` 时清华镜像回 403，改用 `uv sync --offline` 从本机缓存装成。共享位置只写了 test-suite 的日志缓存（`~/.cache/test-suite/`）；worktree 里的 `path2_web_ui/test-results/` 是被忽略的测试产物，随 worktree 删掉。没有未安排人审的项。

## Comments

- 2026-12-11 写票：来自 Q01 路线 A（用户在与写规格的会话的对话里答「A」）。人审来源——界面那处改的是滚动位置的恢复，对不对由页面测试与单元测试判明，没有只有用户能判断的部分，不设人审闸。
