# 票 15 两台机器兼容核对（共用边界 10，2026-12-14）

做了什么：用本票代码在一个临时轮次目录里写出本票新加的四样东西，再分别用新代码、旧代码（本票分叉点 `f43f5ecc` 的
`path2_web`，`git archive` 解到 scratchpad，`PYTHONPATH` 指过去；`compat.py` 在 stderr 打出实际导入的是哪份，每次都核过）
去读（新代码在本票分支 `2d4cc887` 上，结束记录文件名带写的机器名之后重跑过，结果同下表）。round 文件是主目录 `outputs/annotation_rounds/new_step/2026-12-11-1.json` 的只读拷贝加上 `backlog` 键；账本是临时
目录里的一份空会话段。真标注、真账本、主目录轮次目录都没写。

说明什么：旧代码读到这四样，三样明确报错或原样忽略、不会读成别的意思；结束记录在旧代码里报成读不出的文件，但那道已结束
的题在旧代码的页面上仍显示为没结束（同时页头 `unreadable 1` 标出读不出的文件）。不说明什么：没有在 upc 上真跑。

本票不改标注批次的写法（store.py 没动），现有标注重放逐键不变这一条不涉及。

| 写了什么 | 新代码 | 旧代码 |
|---|---|---|
| 一条结束记录 `new_step/questions/2026-12-14-q-pc-1.pc.end.json`（q-pc-1 由 q-pc-2 接替） | 题里只剩 q-pc-2、q-pc-3，q-pc-1 挪进已结束（replaced） | 三道题都列出；读不出的文件里写 `文件名不是「日期-题号.json」`，页面答题那一块的 `unreadable` 标出它 |
| 一条 `counted` 毛病（积压数连着涨） | 照读，来源 counted | 不读这一条，报 `来源不在 ('said', 'moved_out', 'spotted') 里:'counted'` |
| round 文件的 `backlog` 键 | 照读 | `load_round` 照读，多出的键不看（旧代码没有积压数这件事，不涉及读错） |
| 账本里带 `question`、`feedback` 的待办 | 照读 | 整个会话段读不了：`session.user.todos 每一条要写成 {id, what, quote, when, at}` |

剩下的一处：另一台机器没更新代码时，这台结束了的题在那台页面上仍摆着（带 `unreadable` 提示）。他在那台答了，回答记录
照存，更新代码后新代码把它当已结束的题的作答，不影响别的。没有改存法（把结束写进题文件本身要改 05 钉下的题文件格式、
题文件不再只写一次）。

跑法：

```
python compat.py write <临时目录>                                  # 本票代码写
.venv/bin/python compat.py read <临时目录>                         # 新代码读
PYTHONPATH=<旧代码解出的目录> .venv/bin/python compat.py read <临时目录>   # 旧代码读
```
