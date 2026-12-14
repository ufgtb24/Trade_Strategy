# cc 能怎样在两轮之间自动修

Type: research (AFK)
Class: fact —— 有查得到的答案：cc 的文档和本机实测过的坑
Status: resolved
Claimed: 2026-12-14 建图会话派出的研究子代理

## Question

### Purpose

两轮之间的修补要靠 Claude Code 现成的机制跑起来；这张票弄清哪些机制可用、本机实测过哪些坑，供票「两轮之间怎么修工具」选做法。

### 要查的

1. cc 里能用来「一轮结束时自动记一条」「用户标注期间在后台修」的机制：后台会话（`claude --bg`、agent view）、worktree 隔离、子代理、定时任务、钩子（会话结束、回合结束时触发）、skill 里固定写一步。每种写明：能做到什么、做不到什么、触发条件、文档出处；哪些在本机实测过（见记忆里的 `reference_claude_daemon_bg_sessions.md`、`reference_claude_agents_dir_hotload.md` 等）、哪些只有文档。
2. 本项目已有的相关规矩：项目 `CLAUDE.md`「后台 agent」「实施票走自己的合并规则」「在 git worktree 里开发」各节，`docs/agents/implementation-tickets.md` 的执行与合回，`~/.claude/skills/worktree-prep`。
3. 能不能在不碰真标注的前提下重放旧轮次：`configs/path2_web.yaml` 的 `annotation_dir` 等配置能不能指到一份标注副本、临时后端怎么起；`outputs/annotation_rounds/new_step/` 下已有的 4 轮定格能不能当重放素材（定格文件里存了什么、重放还缺什么）。

### 做法与约束

- cc 的事实先查文档（可派 claude-code-guide 代理），写明哪些是文档说的、哪些实测过；不凭记忆下结论。
- 只读：不改 cc 设置、钩子与项目配置，不起停用户开着的服务，不碰 `annotations/`。要试的只在 scratchpad 或 `.scratch/skill-led-annotation/scripts/` 里做临时实验、做完删掉临时产物。
- 不碰代理节点与网络出口配置；查网页遇到要换出口的情况就停下报告。
- 结论写进 `.scratch/skill-led-annotation/research/07-cc-mechanisms-for-between-round-fixes.md`，脚本和原始输出放 `.scratch/skill-led-annotation/scripts/`，文件名以 `07-` 开头。
- 只报事实，不提方案。

## Answer

倾向：只报事实，不提方案。

cc 的机制按「发起它的会话关掉后还跑不跑」分两组：后台会话、从 shell 起的 `claude -p`、Desktop 本地定时任务、云端定时任务不依赖发起它的会话，后台子代理和会话内定时任务则要那个会话一直开着；其中后台会话碰到权限确认会停在原地等人，Desktop 任务要应用开着、电脑醒着，云端任务每次从 GitHub 重新克隆、拿不到本机的标注和行情，而钩子只有回合结束、会话结束这类事件，没有「一轮走完」的事件，本机也没配。worktree 只隔开代码、隔不开标注：本项目准备 worktree 时把 `annotations` 软链到真标注；函数层和现有测试都能把标注目录换成临时目录，命令行这一层缺改指参数的是定格脚本和两个写定义脚本，另有 e2e 用的只认临时标注目录的后端。4 轮定格能当重放素材：旧版买点都在，定格时的标注能从完整副本按批次序号读回，改之前的 app 代码 4 轮都在 git 里找到了对应提交，训练段行情副本的指纹 4 轮和现在一致；缺的是当时的框架和 skill 版本没记，以及第 1～3 轮的对话已按 14 天期限从本机删掉、用户的回答只剩清单和账本里记下的（第 4 轮的对话 12 月下旬也会删）。另有一处和地图不一致：map.md 说第 5 轮已定格、原样留着，实际上用户 12-14 当场让会话撤掉了，文件已删、账本已还原。每条的出处和证据等级（文档原文、代理转述、本机旧实测、今日观察、读代码）见 [research/07-cc-mechanisms-for-between-round-fixes.md](../research/07-cc-mechanisms-for-between-round-fixes.md)。
