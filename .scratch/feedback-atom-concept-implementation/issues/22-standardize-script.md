# 旧反馈标准化的一次性脚本

Status: ready-for-agent
Progress: in-progress
Blocked by: 11, 21
Claimed: 2026-11-30 parallel-tickets ticket-22 @ worktree impl/22-standardize-script

## Purpose

把已有的旧反馈一次换成新写法的那个写入口子先造好、测透：只加结构、原话逐字不变，表做好后你又改过的记录绝写不回去。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 16 节全部（「写入脚本」「写什么、不写什么」「行首怎么挂」「账本与会话侧」）；第 0 节「会话对 `annotations/` 只读」的第三个例外；第 4 节末条；「agent 默认」D35～D41；Testing Decisions 第 7 条与第 3 条「旧反馈标准化那一批」；「验证契约」`MG-1`；「上线时同步改」里 annotation-round 与项目 `CLAUDE.md` 的临时例外。
- 决定票：[票 09 旧反馈换成新写法：谁来写](../../feedback-atom-concept/issues/09-old-feedback-standardize.md)。

## Inherited Direction

- 共用执行边界全部。
- **写什么、不写什么照第 16 节那张表，表外一律拒。** 防的是：原话里的日期没说是切法还是现象位置，会话写成哪一样都等于替你声明。
- **块里四样和面板加 node 时取到的必须一样**：用 09、11 那份取法与例子文件，做不到共用时同一组测试例两边都过。防的是：两套取法悄悄分家，换过去的块和你以后在面板上加的块绑的不是同一组事件。
- **写前逐条核、任何一条不过整批不写；写后用 `read_annotations` 重放再核**，核哪些照第 16 节「写入脚本」。防的是：表做好后你又在页面上改了某条，脚本照旧表写回去冲掉你的新改动；会话借标准化改了别的东西。
- **默认只预览，带 `--write` 才写成一批**，经存储现成的保存路径、和页面同一个校验；不另做撤回。
- **会话侧算法照 D40，是长期代码，不随脚本删**。防的是：下一轮把这一批结构改动当成你改了意见，重新翻译或重问答过的题。
- 脚本名、表的两份格式与存放位置照 D39 默认（表不放 `annotations/`）。
- **一次性口子**：本票加上 `SKILL.md` 红线 4 的临时例外、`references/between-rounds.md` 一次性的一步、项目 `CLAUDE.md` 与 `store.py` 模块说明里的第三个例外；23 用完连同脚本和它的测试一起删。防的是：一次性的口子一直开着，以后被拿来改你的标注。所以本票排在最后做、紧挨着 23（见拆分总览「共享文件，不同时跑」）。

## What to build

- annotation-round 脚本目录里的一次性标准化脚本（和写特征定义的脚本分开），读 D39 的 JSON 表。
- 它的测试（随脚本一起删）。
- D40 的会话侧算法（长期保留）与它的测试。
- 上面那几处临时例外的文字。

## Scope and exclusions

- 不出给你的表、不出题、不真写（23）。只在临时标注目录上写；不在真标注上跑这个脚本，连预览也留到 23。

## Acceptance criteria

- Testing Decisions 第 7 条所列放与拒每一项各一例（临时标注目录），含「块里四样逐键相同」。
- Testing Decisions 第 3 条「旧反馈标准化那一批」三项各一例。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检；23 里你过表才写。

## Validation responsibility

- `MG-1`：参与（写前写后的核对实现了它的前四样）；家在 23。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
