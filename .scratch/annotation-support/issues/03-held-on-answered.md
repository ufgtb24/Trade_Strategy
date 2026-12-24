# 说「答完了」时，把这一轮因工具毛病放下的事摆出来核一遍

Status: ready-for-agent
Progress: done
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

- [x] **开工检查**：`git log --oneline --fixed-strings --grep='合并 fix-4204ac55-window：' HEAD` 在调度分支上有结果。没有就照「暂停-等资源」停下，原因写 `等 fix-4204ac55-window 合进来`，恢复写「调度会话后台每分钟跑一次这条，有结果就叫醒本票」。
- [x] 单测（照 `tests/path2_web/test_annotation_round_step.py` 现有的搭法）：这一轮新记下的列出；开轮前问过的、已经 `--held-done` 的、他说记错了的、他不要修的都不列；工具已经修好换上、他还没去弄的仍列出；一条都没有时，输出与改之前逐字相同。
- [x] 单测：跑两次 `answered`（第二次是「已经记过」）不出错，两次打印一致。
- [x] 试跑 1 次（照 spec「Testing Decisions」末段的办法）：全新会话在答题中听他说「这里存不成我要的，先这样」，记下时带了 `--held`、写了要的和现在存的；他说「答完了」以后，它先核这一条，再动手改 app。
- [x] `rules.py count` 不高于动手前。
- [x] V8：打印里没有要发给标注对话的消息。
- [x] 改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/` 的，合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。

## Comments

- 2026-12-23 写票：没有只有用户能判断的部分（摆没摆出来、有没有照错的改，都能核），不设人审。

## Completion

2026-12-24，合并提交 `e202bc45`。

现在的样子：`round_step.py answered` 记下以后，这一轮里他新放下、还没了结的事（带 `held`、没有 `raised`、没说记错或不要修）逐条打印编号和他要的是什么，叫会话先从标注里重新读出现在存的，看是不是他要的，不去问他；已经是了的跑 `--held-done`，还不是的，跟它有关的地方这一轮不改。没有这样的，输出和以前一字不差。annotation-round 的说明里写明：毛病让他存不成他要的，记的时候自己带 `--held`。

验收：

- 开工检查：`82484880` 在调度分支上。
- 单测：`tests/path2_web/test_annotation_round_step.py` 两条。一条把该列的三种（刚记下的、工具已经修好的、攒着的）和不该列的五种（开轮前问过的、弄好了的、记错了的、不要修的、没放下事的）放在一起逐行对，再跑一次 `answered` 打印相同；一条对「没有时一个字不多」，拿改之前的脚本跑同一条也过。V8 也由逐行对关：打印里没有要发给谁的话。
- 试跑 3 次（票面要 1 次），见 `.scratch/annotation-support/evidence/03/trial.md`：没弄好的两次，都先说清「CBUS 那处这一轮不改」才动手改 app 或读 app；悄悄弄好了的一次，认出来并跑了 `--held-done`。第 1 次它没有重读标注、靠几分钟前读过的判，所以打印改成叫它重新读，第 3 次用最后这版确认照做了。
- 规则总量：动手前 62158，合进 02 以后调度分支上是 62142，合回时 62130。加的一句，抵掉的是 `references/tool-bugs.md` 里三处命令自己会说或别处写着的字，和 `--held` 后面的占位说明。
- 全量 2978 条，只有登记过的已知失败；页面测试挑中全部 72 份，都过。都在合进 02 之后跑的。
- 改动文件里没有 `docs/research`。
- 代码审查：`.scratch/annotation-support/evidence/03/review.md`，指出的除两条判断题和两条边角外都改了，改完没再审。

票面之外多做的一处（审查指出）：改到一半对话断了、压缩了再续跑，会话手上已没有那几行，会照存错的补改。所以续跑的结论（`round_checks.py`）在有这种事时先叫它重跑 `answered` 核一遍，没有时一字不变。

改了的共享机制：`tool_bug.py update --held-done` 打印的那句不再说「开轮读齐输入时」，因为现在答题完也会用到。

要知道的：

- 「这一轮新记下的」只看有没有 `raised`，不分 pattern（规格定的）。两个 pattern 的轮同时开着时，另一个 pattern 记的也会列出来；答题中另开一个 pattern 的轮，开轮那一问会先问到这件，之后答题完不再列。
- 记录的文件写坏了读不出时，这里不报；`tool_bug.py list --open` 和页头会报。
