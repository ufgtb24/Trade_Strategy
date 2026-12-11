# 副图族底线的悬停摘要按屏幕位置翻转，图靠下时不超出屏幕

Status: ready-for-agent
Progress: done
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

## 完成记录

合回：`ca97eff5`（`--no-ff` 合 `impl/06-family-line-tip` 尖 `8aeea8a1`）。证据在 `.scratch/e2e-suite/evidence/06/`。

- **改了什么**：副图族底线的悬停摘要改用和记号提示框同一套按屏幕位置翻转的定位。`path2_web_ui/src/render/chart.ts` 的 `buildSubOption` 里，把记号提示原有的三项定位设置（`confine: false`、`makeViewportAwarePosition` 定位函数、`max-height` 加滚动的样式）抽成局部对象 `viewportPlacement`，记号提示和族底线提示共用同一份；记号提示的取值逐项不变。摘要内容、族底线画法、可点行为都没动。两个定位函数的说明补了一句「族底线摘要也用它」。
- **页面测试**：`path2_web_ui/e2e/subchart-tooltip-crosshair.spec.ts` 加「族底线摘要」一例（文件从 6 例变 7 例）。做法：从 ECharts 读出族底线各段与其余会响应鼠标的系列图形的范围，挑出族底线上没被记号盖住、在副图可见范围与屏幕里的点，最靠下的先试；用真实鼠标停上去，按提示框文字（族摘要以 `start:` 开头、含 `members:`）认出族摘要；先确认这一点低到摘要框照默认放在鼠标下方会出屏（否则判失败，免得测不到翻转），再断言摘要框整个在屏幕里。
  - 改动前（`574de181` 上的 chart.ts）：失败。窗口高 720 像素，悬停点 y=682，摘要框顶 622、底 770、高 148，底边超出 50 像素（`before-fix.log`）。
  - 改动后（`14895524`）：整个文件 7 例全过，同一悬停点上摘要框顶 526、底 674，翻到了鼠标上方（`after-fix.log`）；审查修正后（`23cc7e3f`）再跑一次，结果相同。
- **前端单元测试**：`path2_web_ui/tests/render.fold-rows.spec.ts` 加一条：族底线提示的 `confine` 关着、和记号用同一个定位函数、鼠标靠近屏幕底边时定位结果翻到鼠标上方。在旧 chart.ts 上失败（`confine` 是 undefined），新代码通过。
- **审查**（`code-review-standards.md`、`code-review-spec.md`）：Spec 轴没有发现。Standards 轴 6 条都是判断题，改了 3 条：变量 `hit` 改名 `familyHover`（避开词表里的 hit）、两个定位函数的说明补族底线、新写的说明文字统一说「屏幕」。不改 3 条：主图记号提示里同样的三项是原有代码，票面不改别的系列的提示；文件里旧的三处找提示框写法返回的东西不同，并起来要改旧断言；ECharts 没有公开接口给出每个数据项图形的范围，这一例挑点时只能读它的内部模型，挑中后靠真实鼠标与提示框文字确认，接口变了会明确失败、不会悄悄通过。
- **测试**（把 `annotation-path2` 的 `15aad9ae` 合进来后，`92111a7b` 上）：
  - 全量 `.test-suite`：known=5 ok=199，全是已登记的旧失败；页面测试清单的同步检查通过（`fullsuite.log`）。
  - 按改动挑出的页面测试：合进来的删 app 提交让它挑中全部 56 个单元，known=1 ok=54 conflict?=1，用时 409 秒（`e2e-selected.log`）。conflict? 那个是 `e2e-feedback`：`:641` 例在并行阶段读到的鼠标样式还没变（得到 crosshair，期望 ew-resize），单独重跑 10 例全过。清单里 `serial cmd:e2e-feedback` 已写明它在 CPU 忙时会这样；这次它在本跑器里是单独跑的，但机器上另有作业（开跑时空闲核 19.9/28）。与本票改动无关，没改清单。
  - 没有新登记的已知失败，没有未跑的测试。
- **清单**：新加的是一例，不是新文件，页面测试清单的单元和盯着的路径不变，没有重跑生成脚本。
- **改了的共享机制与先前结论**：`buildSubOption` 里的提示定位设置成了记号与族底线共用的一份，行为上只有族底线变了。Q02 里「族底线摘要用 ECharts 默认定位、副图靠下时出屏」不再成立；e2e 文件说明里「族底线用默认定位」那句已改。用到它的未开始票：本批没有（07 在做，它按文件数计页面测试，56 个不变），不用改条文。
- **环境**：worktree 里 `uv sync` 连清华镜像得到 403，改用 `uv sync --offline` 从本机缓存建 `.venv`，没碰代理。
- **局限**：新例只查了竖直方向（这次的毛病就在竖直方向）；主图的记号提示仍是自己那份同样的三项设置，没并成一份。
- 未安排人审：无（摘要框在不在屏幕里由页面测试判明）。

## Comments

- 2026-12-11 写票：来自 Q02 路线 A（用户在调度会话里答「A」）。人审来源——摘要框在不在屏幕里由页面测试判明，没有只有用户能判断的部分，不设人审闸。前置票 04：它正在改同一个 spec 文件。
