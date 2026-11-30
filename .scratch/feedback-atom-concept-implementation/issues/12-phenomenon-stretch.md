# 现象时段与 `dates` / `to stretch`

Status: ready-for-agent
Progress: in-progress
Blocked by: 10
Claimed: 2026-11-30 parallel-tickets ticket-12 @ worktree impl/12-phenomenon-stretch

## Purpose

派发这种横跨几段的事，你能说「现象出在这几天」而不表态切法；收起日期也不会把你的切法悄悄变成位置。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「两种槽」里的现象时段、「起一行」里点现象时段按钮后在主图上拖一段（点一根 = 一天）与「到当天」、「两个控件」、「图上」里现象时段画在主图顶上；第 1 节「按键」Esc 第二档（退出「等你在图上拖一段」）；第 5 节现象时段的存法；「agent 默认」D5（`+stretch`、`dates`、`to stretch`）、D7；Testing Decisions 第 6 条 `to stretch`、`dates`、Esc 三档。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **现象时段对任何 node 怎么切都不表态**，每行 0～1 段，终点可以是「到当天」。防的是：切法和现象位置混在一处、会话又要猜。
- **两个控件各管一件事**：`dates` 只管显示 / 收起行首里 node 的日期，会话不读；`to stretch` 把拨出的段搬成这一行的现象时段，并撤回那份切法。防的是：一个开关兼两义时，收起日期会把切法悄悄变成位置。
- Esc 接进 07 的逐层机制：先退出「等你在图上拖一段」，再关面板。
- 一行既挂 node 又挂现象时段时，原子按哪段读的悬停照 D7（会话怎么读在 20）。

## What to build

- `+stretch` 按钮 → 等你在主图上拖一段（点一根 = 一天）→ 存进这一行；终点可设「到当天」；画在主图顶上。
- `dates`、`to stretch` 两个控件。

## Scope and exclusions

- 正样本不挂现象时段（18 照第 8 节）。会话读现象时段的规矩在 20。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：点 `+stretch` → 拖一段 → 存；点一根 = 一天；「到当天」存成起点加到当天；刷新后原样，主图顶上画着。
- e2e：等你拖一段时按 Esc 只退出等待、面板还开着；再按 Esc 才关面板。
- e2e：`to stretch` 后这一行多了现象时段、那份切法记录撤回了；`dates` 切换前后存下的记录除显示开关外逐键不变。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.13「node 按钮」里现象时段的部分；说明书「反馈」一节现象时段的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5、D7）列进完成记录给你过目。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：现象时段画得清不清楚、两个控件好不好分；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V2`、`AF-V5`：参与（现象时段是它们的输入）；家在 20。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
