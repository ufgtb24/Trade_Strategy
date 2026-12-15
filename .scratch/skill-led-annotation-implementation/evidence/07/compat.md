# 两台机器兼容核对（票 07）

做法：旧代码 = `git archive 3b4d270a`（本票分叉点）解到临时目录，新代码 = 本票分支（磁盘格式定稿后重跑）；同一份轮次目录副本（主目录 `outputs/annotation_rounds/new_step/` 顶层文件只读拷出），脚本 `compat.py`（`uv run python -I compat.py <代码根> <轮次目录副本> old|new`，脚本核对 path2_web 确实从给的代码根导入）。主目录轮次目录没写。新代码往轮次目录加的两种文件：开轮记号 `<pattern>/opened.yaml`、一轮的记号 `<pattern>/<R>.steps.yaml`，都不以 .json 结尾。

## 1. 现有 4 轮（只有 .report.md）

旧、新两份代码读法一致：没有读不出的 round 文件、没有开着的轮；新代码给第 1 步。

```
{
 "code": "/tmp/claude-1000/s/820398668513/scratchpad/t07compat/old",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": []
}
{
 "code": "/home/yu/PycharmProjects/Trade_Strategy-07-progress-cell",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": [],
 "round_step.status": {
  "step": 1,
  "round": null,
  "last": null,
  "opened_at": null,
  "unreadable": null,
  "several": []
 }
}
```

## 2. 记了开轮、还没定格（新代码写 opened.yaml）

记号内容：

```yaml
# 只经 annotation-round 的 round_step.py 写(path2_web/annotation/round_step.py)
schema: 1
pattern: new_step
at: <记的时刻>
machine: pc
```

旧代码不把它当 round 文件、不报错，也不当开着的轮（合工具修改、定格照常放行）；新代码给第 2 步。

```
{
 "code": "/tmp/claude-1000/s/820398668513/scratchpad/t07compat/old",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": []
}
{
 "code": "/home/yu/PycharmProjects/Trade_Strategy-07-progress-cell",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": [],
 "round_step.status": {
  "step": 2,
  "round": null,
  "last": null,
  "opened_at": "<记的时刻>",
  "unreadable": null,
  "several": []
 }
}
```

## 3. 新代码记了记号的一轮开着（2026-12-14-1.json 由 2026-12-11-1.json 拷成，新代码记 asked）

记号文件内容：

```yaml
# 只经 annotation-round 的 round_step.py 写(path2_web/annotation/round_step.py)
schema: 1
pattern: new_step
round: 2026-12-14-1
marks:
- mark: asked
  at: '2026-12-14T12:00:00Z'
  machine: pc
```

旧代码不把 .steps.yaml 当 round 文件（unreadable_rounds 为空）、不报错，开着的轮照旧认得；新代码给第 3 步。

```
{
 "code": "/tmp/claude-1000/s/820398668513/scratchpad/t07compat/old",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json",
  "2026-12-14-1.json"
 ],
 "tool_fixes.open_rounds": [
  "new_step/2026-12-14-1.json"
 ],
 "revision._unfinished_rounds": [
  "2026-12-14-1.json"
 ],
 "move_out._open_round": "new_step"
}
{
 "code": "/home/yu/PycharmProjects/Trade_Strategy-07-progress-cell",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json",
  "2026-12-14-1.json"
 ],
 "tool_fixes.open_rounds": [
  "new_step/2026-12-14-1.json"
 ],
 "revision._unfinished_rounds": [
  "2026-12-14-1.json"
 ],
 "move_out._open_round": "new_step",
 "round_step.status": {
  "step": 3,
  "round": "2026-12-14-1",
  "last": "asked",
  "opened_at": null,
  "unreadable": null,
  "several": []
 }
}
```

## 4. 这一轮只存了交还记录（照常交还或提前结束都只存它）

旧代码的 `revision._unfinished_rounds` 仍把它算没走完（定格会被拦，19、16 登记的那一处）；新代码与合工具修改、挪出去同一认法，算走完、回到第 1 步。

```
{
 "code": "/tmp/claude-1000/s/820398668513/scratchpad/t07compat/old",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json",
  "2026-12-14-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": [
  "2026-12-14-1.json"
 ],
 "move_out._open_round": "Refused: 这一轮已经交还(交还那几句 2026-12-14-1.handback.md 已存下):交还之后不再挪,下一轮照常做"
}
{
 "code": "/home/yu/PycharmProjects/Trade_Strategy-07-progress-cell",
 "unreadable_rounds": [],
 "round_files": [
  "2026-11-16-1.json",
  "2026-11-16-2.json",
  "2026-11-19-1.json",
  "2026-12-11-1.json",
  "2026-12-14-1.json"
 ],
 "tool_fixes.open_rounds": [],
 "revision._unfinished_rounds": [],
 "move_out._open_round": "Refused: 这一轮已经交还(交还那几句 2026-12-14-1.handback.md 已存下):交还之后不再挪,下一轮照常做",
 "round_step.status": {
  "step": 1,
  "round": null,
  "last": null,
  "opened_at": null,
  "unreadable": null,
  "several": []
 }
}
```
