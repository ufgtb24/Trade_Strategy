# 副图 band 上的横杠，从 band 起切法记录

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-11-30 parallel-tickets ticket-14 @ worktree impl/14-band-cut-bars
Blocked by: 10

## Purpose

你在图上看得到自己说的段和 app 切的差在哪；离得远的那一头也拨得到；买对了、没买到、什么都不判的地方，也能直接在 band 上说切法，不必先写一句假的「买错了」。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「拨」里在副图 band 上拖端头、「图上」；第 3 节入口里「副图 band 上选中一个 event 直接拨（从 band 上起的可以写一句）」与「存什么」里从 band 上起的基准 event 起止；第 1 节「面板开着时不关面板」里 band 上拖当前行横杠端头那一种；「agent 默认」D3（抓端头的范围）、D19（`compare` 里一直画）；Testing Decisions 第 6 条「band 上拖端头」「副图 band 上起切法记录」。
- 决定票：[票 08](../../feedback-atom-concept/issues/08-cut-statement-scope.md)。

## Inherited Direction

- 共用执行边界全部（配色：靠冷暖与深浅分，不用中蓝填充——它已是没声明颜色的 node 的兜底色，会撞）。
- **你给一个 node 的段画成那个 node 的 band 顶上一条黑色带端头的横杠，动过的端头加粗**；相邻 node 的横杠上下对齐，重叠、空档看得见；`compare` 里各份切法记录一直画在各自 node 的 band 上，虚线、细一号，表示不在编辑。
- **从 band 上起切法记录**：选中一个 event 直接拨，可以写一句；这里有基准 node 的事件就存它的起止，没有就不存。防的是：只有反馈入口时，买对了、没买到、什么都不判、这一处已不买又没写过反馈的地方说不出切法。
- band 上按住当前行横杠的端头去拖时不关面板（接 07 的机制）。
- 同一次形状同一 node 只一份（08、10）：band 上起的和反馈行首里拨的是同一份。

## What to build

- 横杠的画法与拖端头；`compare` 里的虚线横杠。
- band 上选中 event 起切法记录（可带一句话）。

## Scope and exclusions

- 不改 band 本身的档位色与事件画法。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：行首拨过的段画成黑色横杠、动过的端头加粗；拖端头改了块上的日期、面板没关；`compare` 里虚线横杠常显。
- e2e：在 band 上选中一个 event 拨一头、写一句，存出不挂反馈的切法记录（基准 event 起止照规矩有或没有）；之后在一条反馈里挂同一 node、相交的段，显示的是这一份。
- 「上线时同步改」：旧 spec 6.13「node 按钮」里 band 的部分按本票改写，新文字列进完成记录。
- 配色色值写进代码常量；新上的固定文字（D5）列进完成记录给你过目。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：横杠在你眼里分不分得清、拖起来顺不顺手；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V8`：参与（band 上与行首显示同一份）；家在 08。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
