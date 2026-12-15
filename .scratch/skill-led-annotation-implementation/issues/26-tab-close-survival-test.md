# 关掉终端标签页，修的运行还活着吗（SL-V6 实测，人来做）

Status: ready-for-human
Progress: in-progress
Claimed: 2026-12-15 ufgtb24 @ worktree impl/26-tab-close-survival-test
Blocked by: 17

## Purpose

确认会话起的修的运行不会因为他关掉那个会话或终端标签页被一起杀掉；被杀就趁 20 还没在这套起法上验东西之前换起法。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：SL-V6「怎么判」第一句与「不过」第一条；§5.4「会话从自己的命令行脱离地起它」。
- D27。
- 决策期实测：`.scratch/skill-led-annotation/scripts/06-launch-test.md`（只读参考：当时没测关标签页）。

## Inherited Direction

- 共用执行边界全部。
- **起法照 17**；不过照 SL-V6 改 `systemd-run --user`（D27），改完再测一遍。还不行，只靠「每次被调起时补起」那一路，修晚一轮生效（SL-V6「不过」）。
- **他只做关标签页这一下**：起运行、准备一个够长的占位任务、事后核对都由陪他的会话做。
- 不碰真标注（17 的护栏照开）；占位任务只在修的 worktree 里改东西、经脚本改主目录毛病记录里一条测试用的条目，测完删掉这条。

## What to build

1. 陪他的会话准备一条测试用的毛病条目和一个要跑几分钟的占位修任务。
2. 他在一个新开的终端标签页里开会话，照 17 的命令起修的运行；起来后他关掉那个会话和它的终端标签页。
3. 会话等运行结束，核对：它跑完了、在自己的 worktree 提交了、经脚本改了主目录毛病记录里那条的状态、锁放掉了、真标注里运行前就有的批次一个没变、一个没少（他关标签页那几分钟不在页面上存东西时，就是前后一致）。
4. 不过：改 17 的起法为 `systemd-run --user`（在本票的 worktree 里改、照常审查合回），再测一遍。

## Scope and exclusions

- 长任务里被拒后绕不绕在 20 测。

## Acceptance criteria

- [ ] 关掉标签页之后运行照样跑完，第 3 步各项核对都过；结果写明是原起法过，还是改 `systemd-run --user` 后过。
- [ ] 测试用的条目与占位任务的产物已删。
- [ ] 无人审闸：他亲手做的只是关标签页，结果机器核对。

## Validation responsibility

- 交 SL-V6 实施部分「关标签页」那一项；收口在 20。

## Comments

- 2026-12-14 发布后、开工前加票：原先放在 25，挪出来让失败尽早暴露、在 20 用这套起法真跑之前定下起法。`ready-for-human`，理由：agent 关不了终端标签页。按 `docs/agents/review-planning.md`「Adding tickets or prerequisites later」往上游走：17 没有 `未安排人审：` 行，不需补闸。
- 2026-12-15 17 合回时补（parallel-tickets，ticket-17，合回 3574a08b）：
  - 起法与试跑参数见 20 的同日 Comment。占位 skill 提交在一条一次性分支上、用 `--base` 指它，`--branch`、`--worktree-name` 也给一次性的，免得碰真的修的分支；17 用的占位与命令见 `evidence/17/final-probe-skill-and-commands.md`。占位任务要「跑几分钟」：claude 的 Bash 工具不让前台 `sleep`，用 `timeout <秒> tail -f /dev/null`。
  - 锁与运行记录落在 `--rounds-dir` 给的轮次目录下；修的运行里的脚本（如 `tool_bug.py update`）照默认写主目录的轮次目录。
  - 17 已在真起法上核过：看守进程的父进程是 systemd --user、自成会话、无终端（`evidence/17/final-*.summary.txt`），但它还在发起会话那个终端标签页的 systemd 作用域里，关标签页会不会连带停掉它要本票测。跑着时 `fix_run.py status` 写「在跑」；跑完运行记录 `status: done`、锁的告示清空。
  - 改 `systemd-run --user` 时改 `fix_run.start` 里起看守进程那一处。
  - 顺带看一眼：之后在主目录新开的会话是不是还落在主目录。Claude Code 在 `~/.claude.json` 主目录项目条目里留了指向修的 worktree 的 `activeWorktreeSession`（17 真起后留下、没动）。
  - 收尾：`git worktree unlock` 后 `git worktree remove --force`，删一次性分支与本机运行目录 `outputs/annotation_fix_runs/<编号>`。
