# 正样本 note 接新编辑器，盲看记录接得上

Status: ready-for-agent
Progress: in-progress
Blocked by: 10, 16
Claimed: 2026-11-30 parallel-tickets ticket-18 @ worktree impl/18-sample-note-editor

## Purpose

正样本里写的「稳定了」和反馈里的同一件事连得上；正样本上拨的切法和反馈里的是同一份；以后造盲看作答时直接装这个编辑器。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 8 节；第 1 节「一个组件三处用」；第 5 节正样本、盲看记录的 `lines`；第 14 节第 4 条（`owned`）；「agent 默认」D14、D15、D16；Testing Decisions 第 6 条「正样本 note 用新编辑器、拨的进同一份切法记录」；Out of Scope「盲看作答界面本身」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)（正样本 note 接新编辑器，取代票 08 里「这一版不接」）。

## Inherited Direction

- 共用执行边界全部。
- **正样本 note 能嵌原子、挑整行、挂 node**；挂的 node 和反馈里一样可拨，拨出的进同一份切法记录，范围不受样本日限（D15）。**不挂现象时段**：「依据在哪几天」由成员框给，它已是这个用处，而且管着不越过样本日。
- **正样本、盲看里挑整行是复制、不共享**（D14）：盲看作答创建后不能改，共享的「各处一起改」改不动它；issue 只用在反馈上。
- **盲看作答界面本身不在本 spec**（旧 spec 6.5 第二段），本票只保证编辑器组件和存储接得上。造它时要定的「旧 spec 6.5 作答时不画 app 的 band 和 hit 跨度」与「行首默认显示 app 切的起止」的冲突、以及 D16（行首能拨到的范围不越过露出来的日子），都留到那时，本票在完成记录里写明留着。
- 正样本面板换成新编辑器是动到你已有东西的一条（第 14 节），上线时在交付说明里告诉你。

## What to build

- 正样本面板（`selection` 页）的 note 换成新编辑器与行首（无现象时段）。
- 一个装着编辑器、对着盲看记录的组件级测试，证明能接上、存进去后改不了。

## Scope and exclusions

- 不造盲看作答界面与抽样。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：正样本 note 里嵌原子、挑整行（复制，不出 `all` / `only this`）、挂 node 并拨；拨出的切法记录与反馈里同一 node、相交的那份是同一份；派生的 `note` 正确；没有现象时段按钮。
- 组件级测试：编辑器装在盲看记录上能写一次；再改被存储拒（08 的规则）。
- 「上线时同步改」分给本票的条目改好：`path2_web` 行首词条末尾加正样本、盲看那句；旧 spec 5.5 `selection` 页 `note`、6.5「抽样」加有切法记录的股票、「存储」加盲看记录的 `lines`。旧 spec 改后的新文字列进完成记录。
- 交付说明里告诉你正样本面板换成了新编辑器（第 14 节）。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：正样本面板顺不顺手；原因：存下的东西由测试核对，用起来不顺只改界面；23 那张表你会逐行看到换过去的正样本 note`

## Validation responsibility

- 无单独的一条；它是 `AF-V1` 等的前置（「界面与存储全部」）。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
