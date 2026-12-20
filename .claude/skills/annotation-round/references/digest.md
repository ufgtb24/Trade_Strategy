# 读齐输入

第 2 步定格之后、挑图之前读。

## 这一轮的输入

就是 SKILL.md「读齐输入」列的那几样。他自己标的在下面的摘要里；两轮之间答了的题用 `questions.py answers` 读；对话里记下的值、到期的待办用 `ledger.py <P> show` 读；上一轮挪出去、这一轮回来的由定格打印（怎么办见 [tool-bugs.md](tool-bugs.md)「回来的那一处」）。

会话代写、他点了「好」的定义批次和他自己的改动分开读：防把你写的当成他的新改动读回来。

## 摘要

```bash
uv run python -c "from path2_web.annotation.revision import round_digest; print(round_digest('<P>', '<R>'))"
```

它给你读，不原样贴给他：里面满是编号和内部字段。「还没对到 node 的特征」不收只在反馈原话里提到的：抱怨里提到的东西不当成 app 必须认出来的一段，不为它造 node。

## 看图

先读 app 现状：`path2_apps/<app>/dag_spec.py`（开头的说明与全部 where）、`params.yaml`。然后逐处看图上实际认出了什么——每条反馈的每一处、每张和 app 相反的样本：

```bash
uv run python .claude/skills/annotation-round/scripts/look.py <app> <股票> <起> <止>
```

它用现在的 app 跑这只股票，列出这段日期里每个买点的各段起止、每条 where 的实测值与门槛、没成买点的候选卡在哪条 where，以及那几天的 K 线（`--fields` 另列事件上的全部字段；`--generic` 只出这段日期的通用读数、不跑 app，按他给的段量时用）。反馈的每一处用它标的那段日期，相反的样本用样本日前后几天。候选那张表是空的，或某一行 where 全过却没买，转 `diagnose-event`。

量一段涨幅被吃掉几成（派发这类市场行为的手工尺子）用 `giveback.py <app> <股票> <当天> --node <node>`，他原话写了日期的加 `--his <起> <止>`。段只从 app 当天的买点和候选里取，不手填：手填的段量出的数对不上 app 认的那一段。

看图得出的结论随手记进 `<R 去掉 .json>.notes.md`（round 文件旁；scratchpad 随会话、重启丢掉），每条带出处：哪条命令、哪只股票哪天、哪个候选。压缩后据它复核，不凭印象接着用一个数。

## 读完的标志

SKILL.md 第 2 步「读齐输入」的标志之外，还要：

- 有逐行的行首、切法记录时：每份切法记录都用 `look.py` 看过改之前怎么切，说得出「他要的、app 的、差在哪」；每段现象时段说得出落在哪；每一行的每处引用说得出按哪一段读；每个否认、补认说得出这一版怎样。
- 摘要「按特征分组」里反馈原话、样本原话、pattern 定义的每处引用，说得出读成了什么（照记录种类的默认读法，还是被外面的字改成了缺、过头、不是在说这一处，[reading-feedback.md](reading-feedback.md)）。
- 摘要「上一轮以来的变化」里有他在页面上增删、改了的特征定义条目时：每个改了的特征都照 [market-behavior.md](market-behavior.md) 第 5 节跑过四项核对（照删旧加新），列出来的每项说得出这一轮拿它做什么。
