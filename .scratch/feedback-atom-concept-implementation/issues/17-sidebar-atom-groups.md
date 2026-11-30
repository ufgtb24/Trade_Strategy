# 侧栏 `feedback` 页按原子分组

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-11-30 parallel-tickets ticket-17 @ worktree impl/17-sidebar-atom-groups
Blocked by: 16

## Purpose

你看得出同一件事在几处、还剩几处 app 在买，不会因为这次多挂或少挂一个 node 就分成两组。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 7 节；第 4 节「分组键只用原子」；第 14 节第 1、3 条（`owned`，上线时告诉你）；「agent 默认」D12；Testing Decisions 第 6 条「侧栏按原子分组与组头计数」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **分组键只用原子**；共享的一行里没有原子时按这一行成组；一处的原话里有几个原子就同时算进几组；旧反馈一个旧 issue 算一组。防的是：同一件事因为这次多挂或少挂一个 node 就分成两组。
- **组头**写原子的字（你写的内容，浅灰底），后面照旧是这一组标了几处、其中几处 app 还在买、几处还没评；计数读作「这些处里还在买几处」。**颜色按处算、不按原子分**：一处还红着，它所在的每一组都把它算进「还在买」。
- 排序、行底三档、点行跳到 `compare`、原因标签照现行规则；共享的一行仍可在组内「各处一起改」（16 的机制）。
- D12（`owned`）：怀疑同义的原子侧栏仍分两组显示，不做页面合并。

## What to build

- 侧栏 `feedback` 页按原子分组、组头与计数。

## Scope and exclusions

- 不改反馈颜色的判法（13）；不改会话侧的按组处理（21）。

## Acceptance criteria

- 单测：分组纯函数——一处两个原子进两组；没有原子的共享行按行成组；旧反馈按旧 issue；一处红着时两组都算它「还在买」。
- e2e（临时后端加临时标注目录）：组头显示原子的字与三个计数；点行跳 `compare`；组内「各处一起改」照常。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:88` issue 整条换成给定文字；旧 spec 6.13「侧栏」。旧 spec 改后的新文字列进完成记录。
- 交付说明里告诉你：侧栏从按 issue 分组改成按原子分组（第 14 节），以及 D12 的做法。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：分组后的侧栏看着乱不乱；原因：分组不改任何存下的东西，嫌乱再照 D12 加合并`

## Validation responsibility

- `AF-V6`：本票是家（分组键），不收口，状态保持未验证。
  - 前置：照 AF-V6「验之前」，其余全部。
  - 验得了靠：本票分组纯函数的测试；20 写进 skill 的反方向题规矩。
  - 怎么判：照 AF-V6「怎么判」。谁验：第一个同一原子落在不同 node 或时段上的组出现时、或会话看图第一次觉得同一原子下几处是两种样子时，由那一轮会话验。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
