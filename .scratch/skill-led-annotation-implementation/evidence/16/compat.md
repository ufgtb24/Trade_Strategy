# 票 16：两台机器都读得了（共用边界 10）

做法：用本票代码（分支 impl/16-tool-bug-move-out，代码同 97fe9d56）在临时轮次目录里走一遍「挪出去一处 → 下一轮这一处回来了又要挪」（`compat_make.py`，借 `test_the_place_comes_back_next_round_and_a_second_move_becomes_a_question` 的步骤），把产出的轮次目录拷出；再分别用基线代码（主目录 annotation-path2 的 d2cba747，不含本票）和本票代码读它（`compat_read.py`）。

跑法：

```
OUT=<临时目录>/rounds PYTHONPATH=<worktree> uv run pytest -q -p no:cacheprovider --rootdir=. compat_make.py   # 在 worktree 里
uv run python compat_read.py <临时目录>/rounds                                                            # 主目录、worktree 各跑一次
```

结果（2026-12-14）：

| 读的东西 | 基线代码 | 本票代码 |
|---|---|---|
| 挪出去的那一处旁注（说明种类 `deferred`） | 报成读不出：`kind 应为 read_as / remark,实为 'deferred'(另一台机器的代码更新?先更新这台)`，页面上落进 `unreadable` | 读成已过期的旁注（下一轮已定格） |
| 挪出去的毛病（`moved_out: true`） | 照常读 | 照常读 |
| 第二次、改成问他的那条（`moved_out: false`、`deferral: true`） | 不报错，读成一条没挪的毛病（不认 `deferral`，开头说明里不分「改成问你的」与「绕过去照常做的」） | 读出 `deferral` |

结论：

- 旁注：用了新功能之后，旧代码报错、不读错，合边界 10。
- 毛病记录的 `deferral`：旧代码读得了、不报错，只少了「改成问你」这层意思。毛病记录只有会话侧（开头说明、修的模块）读，页面不读；两台机器上跑会话的那台要更新代码才分得开这两种。
- 没用新功能时（没有挪出去过）本票不往轮次目录多写任何文件，旧代码读到的与以前一样。
- 本票不写标注批次，现有标注批次重放不受影响。
