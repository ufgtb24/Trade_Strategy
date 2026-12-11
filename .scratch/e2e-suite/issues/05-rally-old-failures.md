# 修掉「大涨段随机看图」页面测试的两例旧失败，删掉临时登记

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-12-11 写票：来自 Q01 路线 A（用户在与写规格的会话的对话里答「A」）。人审来源——界面那处改的是滚动位置的恢复，对不对由页面测试与单元测试判明，没有只有用户能判断的部分，不设人审闸。
