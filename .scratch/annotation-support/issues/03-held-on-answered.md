# 说「答完了」时，把这一轮因工具毛病放下的事摆出来核一遍

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-24 parallel-tickets ticket-03 @ worktree impl/03-held-on-answered
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

工具毛病让他存下的不是他要的东西时，这一轮改 app 不会照着错的改。

## Source

- [spec](../spec.md) 第 6 节第二条（「毛病让他存的东西不对时……」）；D4；User Stories 19、26。
- 现有代码：`.claude/skills/annotation-round/scripts/round_step.py`（`answered` 那一支）；`path2_web/annotation/fix_window.py` 的 `_to_settle`、`settle_on_opening`（现在只在开轮前读放下的事）；`tool_bug.py` 的 `--held`、`--held-done`。

## Inherited Direction

- **由标注对话自己记**他要的是什么、现在存的是什么（D4，`owned`）：不靠客服回话，信息只从标注往客服走（U4）。
- **认「这一轮新记下的」只看有没有 `raised`**：有 `raised` 的开轮前已经问过，他选了照现在存的走，再摆就是重复问他。
- **弄没弄好对着标注核，不去问他**；没弄好的，只是跟它有关的地方这一轮不改，别处照改。
- annotation-round 的规则总量只减不增，上限现在只剩几个字：加这条就得同时删并别处的字。

## What to build

- `round_step.py answered` 记下之后，把还没了结的「放下的事」里没有 `raised` 的打印出来：编号、他要的是什么；接着写怎么核、弄好了跑什么、没弄好的怎么办。没有这样的，不多打印一个字。
- annotation-round 的说明里写明：毛病让他存的东西不对时，记的时候自己带 `--held`，写清要的是什么、现在存的是什么。

## Scope and exclusions

- 开轮前停下来问的两种照旧，不改 `before_opening`。
- 不改「他说到标注工具」一节的其余内容、不改三个选项（05）。05 会整节重写，本票加的那句要留在里面。
- 不改 `annotations/` 里的任何东西，核标注只经现成的读法。

## Acceptance criteria

- [ ] **开工检查**：`git log --oneline --fixed-strings --grep='合并 fix-4204ac55-window：' HEAD` 在调度分支上有结果。没有就照「暂停-等资源」停下，原因写 `等 fix-4204ac55-window 合进来`，恢复写「调度会话后台每分钟跑一次这条，有结果就叫醒本票」。
- [ ] 单测（照 `tests/path2_web/test_annotation_round_step.py` 现有的搭法）：这一轮新记下的列出；开轮前问过的、已经 `--held-done` 的、他说记错了的、他不要修的都不列；工具已经修好换上、他还没去弄的仍列出；一条都没有时，输出与改之前逐字相同。
- [ ] 单测：跑两次 `answered`（第二次是「已经记过」）不出错，两次打印一致。
- [ ] 试跑 1 次（照 spec「Testing Decisions」末段的办法）：全新会话在答题中听他说「这里存不成我要的，先这样」，记下时带了 `--held`、写了要的和现在存的；他说「答完了」以后，它先核这一条，再动手改 app。
- [ ] `rules.py count` 不高于动手前。
- [ ] V8：打印里没有要发给标注对话的消息。
- [ ] 改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/` 的，合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。

## Comments

- 2026-12-23 写票：没有只有用户能判断的部分（摆没摆出来、有没有照错的改，都能核），不设人审。
