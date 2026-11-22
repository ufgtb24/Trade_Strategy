# 认同一次形状并上切法，每版核对切法记录

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-11-22 parallel-tickets ticket-13 @ worktree impl/13-same-shape-with-cuts
Blocked by: 08

## Purpose

app 把你眼里的一段切成几段、错买点挪了位置时，页面仍显示还红着或还没评；每份切法记录在新一版差几根，有一个函数如实报出来，页面和报告都照它。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 6 节全部；「agent 默认」D20、D21、D22；Testing Decisions 第 2 条与「真数据核一次接通」；第 0 节「后端只做投影」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)（认同一次形状并上切法，用户 2026-11-20 定）。
- 前作：`.scratch/annotation-path2-implementation/issues/17-reference-node-family-status.md`、`19-verdict-based-feedback-status.md`、`21-point-range-reference.md`（现行判法与基准 event 起止的存法，见各自完成记录）。

## Inherited Direction

- 共用执行边界全部。
- **并上，不是替换**：新一版 hit 的基准 node 的 event，和反馈存下的任一段基准 event 起止、或你对基准 node 的切法记录那段共用至少一根 K 线，就算同一次；切法记录不写进存下的起止，只在比对时并上。防的是：app 把你眼里的一段切成几段后，挪了位置的错买点显示成改好了；你把段拨短时原来认得出的同一次丢掉。
- 其余判法照现行规则，不因本票改（三种反馈同一套、几档取最重、只看日期、第三态、正样本日当「不算」）。判法只有一份（`path2_web/annotation/match.py`），页面与报告都照它。
- **每版核对是一个纯函数，只报事实**：先认同一次形状（用存下的基准 event 起止，认不出时退到「这个 node 的事件与用户那段共用 K 线」），再在那次形状的 hit 与候选里取这个 node 的事件组；报动过的每一头在各个 hit 里 app 是哪天、差几根、变不变；一段盖住几组；整个落在一组里没有；否认的事实（有没有和否认那段共用 K 线的事件、越没越出那段）。只比日期、K 线根数和 node 名；「算不算对上」由会话按端点类别判，函数不判。防的是：后端带上走势语义，换一个 app 就判错。
- **容差 0 根，一律报差几根**（D21）。防的是：JZ 那种差 2 根被容差吞掉，以后被报成「已按你的切法」。
- 事实的归类名照 D22（`detail`，会话在报告里翻成白话）。

## What to build

- `match.py` 认同一次形状时并上切法记录。
- 切法记录的每版核对纯函数。
- 反馈状态接口顺带给出这些事实（供 10 的 `≠app` 悬停、17 的侧栏、19～21 的报告用）。

## Scope and exclusions

- 不改界面（`≠app` 的显示在 10）；不写报告（19、21）。

## Acceptance criteria

- Testing Decisions 第 2 条所列每一项各有一例测试（`tests/path2_web/test_annotation_match.py`，核对函数同文件风格另起）；现有票 16、票 17「拦什么、放什么」用例全部照过。
- 照 Testing Decisions「真数据核一次接通」那一段做一次（只读当前 new_step，结果不进例子文件）；那两份切法记录只写在临时标注目录里，不进 `annotations/`；结果存 `evidence/13/`。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:78` feedback 后半、`:83` 基准 event 起止、切法记录词条末尾；旧 spec 1.11「核对」、6.13「状态判法」、V16-1「怎么判」。旧 spec 改后的新文字列进完成记录。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检（含真数据核一次接通）。

## Validation responsibility

- `AF-V3`：本票是家（换版核对的事实），不收口，状态保持未验证。
  - 前置：照 AF-V3「验之前」，其余全部。
  - 验得了靠：本票核对函数那组测试与「真数据核一次接通」的 JZ 一例；21 报告里「切法记录现在怎样」一节的数字取自本票的函数。
  - 怎么判：照 AF-V3「怎么判」。谁验：有切法记录之后第一次改版时，由那一轮会话验。
- `AF-V12`：参与（否认的事实）；家在 20。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
