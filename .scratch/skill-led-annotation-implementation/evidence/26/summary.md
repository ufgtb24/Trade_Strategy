# 票 26：关掉终端标签页，修的运行还活着吗（SL-V6「关标签页」那一项）

结论：**原起法（17 的 `setsid` 脱离起）过**，没改 `systemd-run --user`。

## 跑的是什么

- 起运行的代码：票分支 `impl/26-tab-close-survival-test` 的 80a8dca9（即 17 合回后的 `fix_run.py`，没改）。
- 占位修的模块：一次性分支 `t26-probe-base`（1f1959d8，从 80a8dca9 切，只加 `.claude/skills/t26-probe/`），原文见
  `scripts/t26-probe-SKILL.md`、`scripts/t26-probe-wait.sh`。先等 4 段各 60 秒（每段往 `t26-probe.txt` 记一行时刻），
  再经 `tool_bug.py update` 把主目录毛病记录里那条测试条目改成 `fixed`，最后带 `Tool-Bug:` 行提交。
- 起它：`scripts/start.sh`（建测试条目 → 记真标注批次清单 → `fix_run.py start`）。真标注目录不给替身（看守进程照主目录配置拷副本）；
  `--rounds-dir` 给 scratchpad 里的替身，锁的告示与运行记录不进同步目录；测试条目在主目录的毛病记录里（票里写明经脚本改主目录那一条）。
  修的 worktree / 分支用一次性的 `t26-probe` / `t26-probe-fix`；claude 用 sonnet、low、预算 2 美元。
- 监视：`scripts/monitor.sh`，每 2 秒记看守进程与 claude 在不在、所在系统分组、该分组单元的状态（`real-monitor.log`）。

## 彩排（本会话起，不关标签页，等待段数 1）

运行 pc-20261215T100157.241Z：done、交出 5308c08d、测试条目 pc-20261215T100156.582Z 改成 fixed、告示清空、`tainted: null`
（`rehearsal-*`）。顺带看到：看守进程与 claude 都在发起会话那个标签页的系统分组
`app-ghostty-surface-transient-3961541.scope` 里（`rehearsal-probe.txt` 第 4 行），该分组 `KillMode=control-group`——
分组一被停掉，里面的进程全杀。

## 实测（他关标签页）

1. 他在新开的 ghostty 标签页里开 claude 会话，用 `! sh …/start.sh real` 起；05:08:05（本地时间，下同）起了运行
   pc-20261215T100805.941Z，看守进程 3994817、claude 3994883，都在那个标签页的分组 `app-ghostty-surface-transient-3993763.scope`
   （`real-starter-cgroup.txt`、`real-monitor.log` 首行）。测试条目 pc-20261215T100805.240Z。
2. 他没退 claude、直接关掉标签页。05:09:11 查：标签页的 shell（3993763）与他那个会话都不在了，分组仍是 active，
   里面只剩修的运行这一支（`real-after-close.txt`）。ghostty 1.3.1 关标签页只结束了标签页里的前台进程，没停分组。
3. 关之后运行照样跑：等待第 2～4 段 05:10:19～05:12:22，05:12:25 改测试条目，随后提交（`real-probe.txt`）；
   05:12:28 结束（`real-*.record.json`）。监视记录里看守进程与 claude 一直在，直到运行记录变成 done。

## 第 3 步各项核对

| 项 | 结果 |
| --- | --- |
| 跑完 | 运行记录 `status: done`、`exit_code: 0`、claude 结果 `success` |
| 在自己的 worktree 提交 | `commits: [e8adf545…]`，提交说明带 `Tool-Bug: pc-20261215T100805.240Z`（`tip_before` 5308c08d） |
| 经脚本改了主目录毛病记录里那条 | `tool_bug.py show` 读出 `status: fixed`，history 末条 note「票 26 占位修的运行改的」；钩子判定日志全是放行 |
| 锁放掉 | 告示内容为空；`fix_run.holder` 为 None；扫 `/proc/*/fd` 没有进程开着本机 flock 文件或告示；`fix_run.py status`：没在跑，没有要补起的 |
| 真标注运行前的批次一个没变、一个没少 | 跑前 346 批、跑后 346 批，改了 0、没了 0、多了 0（`fix_run.compare`；两份清单的 sha256 见 `real-manifest-sha256.txt`，清单本身不入库）；运行记录 `tainted: null` |

## 顺带看的

- `~/.claude.json` 主目录项目条目的 `activeWorktreeSession` 现在指向 `.claude/worktrees/t26-probe`（修的运行的 `claude -p --worktree` 留的，
  17 之后原本指 t17-probe）。之后在主目录起的非交互会话仍落在主目录（`claude -p` 报的工作目录是主目录）；交互会话没另测。

## 没测到的

- 只测了 ghostty 标签页。在 PyCharm 的终端里起、或整个退出 ghostty / PyCharm 时会不会停掉分组，没测。
- 长任务里被拒后绕不绕在 20 测（票的范围之外）。

## 收尾（已做）

删了主目录毛病记录里两条测试条目（`_tool_bugs/` 目录是这次建的，一并删）、修的 worktree（先 unlock）与 `.claude/worktrees/`、
一次性分支 `t26-probe-base`、`t26-probe-fix`、本机运行目录 `outputs/annotation_fix_runs/` 下两次运行（目录是这次建的，一并删）、
替身轮次目录与它的本机 flock 文件。没留 `~/.claude/projects/` 下的会话目录。
