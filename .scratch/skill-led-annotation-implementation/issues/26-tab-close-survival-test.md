# 关掉终端标签页，修的运行还活着吗（SL-V6 实测，人来做）

Status: ready-for-human
Progress: not-started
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
