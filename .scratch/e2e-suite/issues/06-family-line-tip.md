# 副图族底线的悬停摘要按屏幕位置翻转，图靠下时不超出屏幕

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-11 parallel-tickets ticket-06 @ worktree impl/06-family-line-tip
Blocked by: 04

本文件中所有项目内路径均相对 repo root。

## Purpose

副图靠近屏幕底边时，鼠标停在族底线上弹出的摘要框也整个在屏幕里，和同一处记号的提示框一样看得全。

## Source

- 问题 `.scratch/e2e-suite/questions/Q02-family-line-tip-offscreen.md`：现象、实测（窗口高 720 像素，摘要框底边在 770 像素）、路线 A（用户 2026-12-11 选定）。
- spec `.scratch/e2e-suite/spec.md`：票表；「各票共用的执行边界」。
- 代码：`path2_web_ui/src/render/chart.ts` 里副图族底线那个系列的提示设置（2026-11-06 提交 aa145397 加的，只有 `show` 与 `formatter`）；同一文件里记号提示框按屏幕位置翻转的那套定位；页面测试 `path2_web_ui/e2e/subchart-tooltip-crosshair.spec.ts`（票 04 已改成自带种子扫描）。

## Inherited Direction

- **族底线的摘要用和记号一样的按屏幕位置翻转的定位**（用户 2026-12-11 选 Q02 路线 A）。防的是摘要框靠下时被切掉；同类毛病记号那边修过、有测试防它回来，这次是新加的族底线没跟上。
- 只改定位，不改摘要的内容、族底线的画法与可点的行为。
- 共用执行边界全部。

## What to build

- 族底线系列的提示改用记号那套按屏幕位置翻转的定位（复用同一个定位函数，而不是另写一份）。
- `subchart-tooltip-crosshair.spec.ts` 加一例：图靠近屏幕底边时用真实鼠标停在族底线上（避开盖在上面的记号），摘要框整个在屏幕里。
- 能用前端单元测试表达的（族底线系列带上了这套定位），补一条。

## Scope and exclusions

- 不改别的系列的提示；不改副图的布局。
- 页面测试清单若因新加的那一例要更新，照 `CLAUDE.md` 测试一条的说明重跑生成脚本，不手改清单。

## Acceptance criteria

- 新加的那例在改动前失败（摘要框底边超出窗口）、改动后通过，两次结果写进完成记录（含窗口高与摘要框底边的像素）。
- `subchart-tooltip-crosshair.spec.ts` 其余各例照旧通过。
- 页面测试按 `CLAUDE.md` 测试一条的规矩跑：开发中只跑这个文件，合回前跑按改动挑出的那一批；前端单元测试与 `.test-suite` 全量照实施票规则跑。

## Comments

- 2026-12-11 写票：来自 Q02 路线 A（用户在调度会话里答「A」）。人审来源——摘要框在不在屏幕里由页面测试判明，没有只有用户能判断的部分，不设人审闸。前置票 04：它正在改同一个 spec 文件。
