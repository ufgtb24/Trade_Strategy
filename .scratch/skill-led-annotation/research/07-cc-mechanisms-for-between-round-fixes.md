# 07 研究：cc 能怎样在两轮之间自动修（机制、本机坑、重放旧轮次）

票：`.scratch/skill-led-annotation/issues/07-cc-mechanisms-for-between-round-fixes.md`。只报事实，不提方案。

## 先说清楚

- **做了什么**：把 Claude Code（下称 cc）里可能用来「一轮结束时自动记一条」「用户标注期间在后台修」的六类机制，逐条对官方文档查了能做什么、做不到什么、怎么触发；再把本机以前实测过的坑、今天在本机只读看到的设置摆在旁边；然后读本项目的规矩、标注后端与 annotation-round 脚本的代码，以及 `outputs/annotation_rounds/new_step/` 下的 4 轮定格，看能不能在不碰真标注的前提下重放旧轮次。
- **说明什么**：每种机制的边界（会不会在没人看着时停下、能不能碰本机文件、什么时候被清掉），以及重放旧轮次时哪些材料还在、哪些已经没了。
- **不说明什么**：今天没有起任何后台会话、定时任务或钩子，没有起后端，所以下面凡是「会怎样」的句子，要么是文档说的，要么是以前在本机测过的，要么是读代码推出来的，都标了出处；cc 2.1.345（本机现版本）上没有重测任何一条。

## 证据怎么标

| 标记 | 意思 |
|---|---|
| 【原文】 | 2026-12-14 用 WebFetch 读的官方文档，括号里是页面与节名。WebFetch 返回的是经模型处理的页面文字，要求了逐字引用，但不是原始字节 |
| 【转述】 | 来自派出去的 claude-code-guide 代理的汇总，本会话没有逐字核过 |
| 【旧实测】 | 本机以前测过的，写明日期与版本（记忆目录、`~/.claude/skills/env-note-keeper/notes/`）；那时版本比现在旧，没重测 |
| 【今日观察】 | 今天在本机只读查到的（设置、日志、目录、git） |
| 【读代码】 | 读本仓库代码或文档得出，没有实跑 |

文档页面简称：AV = `https://code.claude.com/docs/en/agent-view.md`，WT = `…/worktrees.md`，SA = `…/sub-agents.md`，ST = `…/scheduled-tasks.md`，DST = `…/desktop-scheduled-tasks.md`，RT = `…/routines.md`，HK = `…/hooks.md`，SK = `…/skills.md`，HL = `…/headless.md`，CD = `…/claude-directory.md`。

## 本机现状（今日观察）

- cc 版本 2.1.345；Claude Desktop 已装（`claude-desktop` 2.42304.0），今天 `ps` 里未见它的进程，`~/.claude/scheduled-tasks/` 不存在（没建过 Desktop 定时任务）。
- 用户级 `~/.claude/settings.json`：`worktree.baseRef: "head"`；`permissions.defaultMode: "bypassPermissions"`；`cleanupPeriodDays: 14`；钩子只有两条——`PreToolUse`（匹配 Bash/Write/Edit/MultiEdit/NotebookEdit）跑 `~/.claude/hooks/proxy-guard.py`，命中时返回 `permissionDecision: "ask"`；`Notification` 跑 `ghostty-notify.py`。没有 `Stop`、`SessionEnd` 钩子。
- 项目没有 `.claude/settings.json`（`.claude/settings.local.json` 只有 `outputStyle`），所以 `worktree.bgIsolation` 是默认值（开）。没有 `.worktreeinclude`。
- `git worktree list` 只有主目录一行；`.claude/worktrees/` 被 `.gitignore` 忽略，目前是空的。
- `~/.claude/jobs/` 里本仓库只有一条后台会话记录（2026-11-11，名为「界面」），其余是别的项目的。`~/.claude/daemon.log` 里别的项目的一个后台会话：2026-12-07 06:08Z `bg spawned 9e18577a (slash)`，状态在 06:25Z 变为 done，14:26Z `bg retire 9e18577a: settled, idle 8h`，随后 supervisor 空闲退出。那 8 小时里有没有终端 attach 着没查。

时间说明：笔记目录里的日期是笔记第一次提交进 git 的日期（试验日不晚于它），不是逐条的试验日。

## 一、六类机制

按「发起它的那个会话关掉以后还跑不跑」分两组（各条出处见下文各节）：

- **不依赖发起它的会话**：后台会话（`claude --bg` 等）、从 shell 起的 `claude -p`、Desktop 本地定时任务、云端定时任务。
- **要发起它的会话一直开着**：后台子代理、会话内定时任务（`/loop`、CronCreate）。会话开着、只是在等用户回话时，它们照样在跑；会话被 `/bg` 转成后台会话后，`/loop` 和后台子代理会跟过去。
- 钩子不属于哪一组：它挂在别的会话的事件上（回合结束、会话结束等），自己不是一个会话。

### 1. 后台会话（`claude --bg`、`/bg`、agent view）

**能做到**
- 从 shell 起一个带初始任务的后台会话：`claude --bg "<任务>"`，任务是位置参数；`--bg` 和 `-p` 一起用会在建会话前被拒。【原文 AV「Dispatch an agent from your shell」】
- supervisor 托管后台会话，关掉 agent view 或终端后会话继续跑。【原文 AV「The supervisor process」/【转述】「Running without a terminal」】
- 改文件前，会话先挪进 `.claude/worktrees/` 下自己的 worktree；项目设置 `worktree.bgIsolation: "none"` 可关掉。【原文 AV「How file edits are isolated」】
- 在自己挪进的 worktree 里改了代码的后台会话，结束前「commits without asking, and pushes the branch when the repository has a remote」；草稿 PR「opens one when the task calls for it」；从不推 `main`/`master`、不强推、不合并；「Your git instructions take precedence: if the task, `CLAUDE.md`, or memory says you handle committing or pushing yourself, Claude leaves git to you」。版本表 v2.1.198 那一行的写法是「opens a draft pull request when it finishes instead of asking first」。【原文 AV 同节、Version history v2.1.198】
- 本项目 CLAUDE.md「后台 agent 交付约定」：只在后台 agent 为任务建了独立 worktree 时适用，做完 commit、push 分支到 origin、只报分支名，禁止用任何方式开 PR。【读代码（读 CLAUDE.md）】
- 会话需要人、完成、失败时发通知，并触发 `Notification` 钩子（类型 `agent_needs_input` / `agent_completed`）；文档写的是「While agent view is open」。【原文 AV「Read session state」、v2.1.198】

**做不到 / 会停下**
- 碰到权限确认框时：行变成 `Needs input`，进程继续跑着等；在 peek 面板里回复「doesn't answer it」，必须 attach 进去答。【原文 AV「Peek and reply」「The supervisor process」】
- 本机的 `proxy-guard.py` 命中时返回 `ask`，后台会话里命中它的命令会因此停在等人确认。【今日观察 + 推断，未实测】
- 结束或等你回话、且没人 attach 约一小时后，supervisor 停掉进程，对话留在磁盘上，下次 attach 或回复时接着；`Ctrl+T` 可钉住不停。【原文 AV「The supervisor process」】本机日志里见过一条闲置 8 小时后才「retire」的（见「本机现状」），那段时间有没有终端 attach、`retire` 和文档说的「停进程」是不是同一件事，都没查。【今日观察】
- 在没信任过的目录、又弹不出信任框的地方（如脚本里）跑 `claude --bg`，会报 `Workspace not trusted` 退出。【原文 AV，v2.1.281】
- 会话是本机的：睡眠后保留，关机就停；在 agent view 里删会话会连同它建的 worktree 一起删。【原文 AV「Limitations」】
- 从另一个 cc 会话的 Bash 工具里起 `claude --bg`：文档没写。今天也没测（任务约束禁止起后台会话）。【原文：未找到】

**权限模式**
- `/bg` 或 `←` 转后台：保留会话原来的权限模式。`claude --bg` 或从 shell 里开的 agent view 派出：「starts the way a new `claude` session in that directory would」。【原文 AV「Permission mode」】本机用户设置是 `bypassPermissions`，所以新派出的后台会话按理会是这个模式。【推断，未实测】

**本机以前测过的坑**
- 2026-09-15（v2.1.272）：按需拉起的 daemon 要 `claude daemon stop --any` 才停得掉；被 `/bg` 转后台的会话进程挂在 daemon 下，在它里面停 daemon 等于杀掉自己；daemon 常驻一个「备用会话」（约 250MB），文档没提、无开关。【旧实测，记忆 `reference_claude_daemon_bg_sessions.md`】文档现在也写了 `claude daemon stop --any`。【转述】
- 笔记 2026-09-03 首次提交（版本没记）：后台会话从主目录起，写文件被拒后自建 `.claude/worktrees/<新名>`，基线是主目录当前分支的 HEAD；从 `.claude/worktrees/<wt>` 里起，判为已隔离、原地写；从手工 `git worktree add` 的兄弟目录起，**不算已隔离**，会再建一个 worktree。【旧实测，`agent-view-worktree-lineage.md`】
  - 和文档的出入（不判谁对）：文档 v2.1.251 一行写「In a background session that hasn't moved into a worktree, Claude and the subagents it spawns can edit files inside a linked git worktree」；AV 还写到「when the session started inside a worktree that already existed」这种情形会话不自己挪。【原文 AV】
- 同一笔记：后台会话改主目录的闸只拦 Edit/Write 工具，Bash 重定向能静默写进主目录。【旧实测】文档现在写的是：会写主目录的 Edit/Write/NotebookEdit、工作目录落在主目录的 Bash、文本里看得出把 git 指向主目录的命令都会被拦；但「Without git: the command writes files there, such as with `cp` or a shell redirect」以及脚本里的 git 仍能碰到主目录。【原文 WT「How Claude Code enforces isolation」】
- 同一笔记：同一个 worktree 里塞多个后台会话，都被判「已隔离」，全在同一份工作树上写。【旧实测】
- 笔记 2026-08-03 首次提交（版本没记）：后台会话所在的 worktree 被删后，会话还能对话但改不了文件、Stop 钩子报 ENOENT、调 skill 报 `Unknown skill`（skill 列表是启动时的快照）；`/cd` 到有效目录可恢复。【旧实测，`agent-view-worktree-recovery.md`】

**触发**：只能由人（agent view、`claude --bg`、`/bg`、`←`）或别的程序在 shell 里起；cc 没有「用户在网页上标完了」这种触发。【原文 AV 只列了这几种入口】

### 2. worktree 隔离

**能做到**
- `claude --worktree <名>` / `-w`：在仓库根的 `.claude/worktrees/<名>/` 建 worktree，新分支 `worktree-<名>`；交互运行要求目录已受信任，`claude -p --worktree` 跳过信任检查。【原文 WT「Start Claude in a worktree」】
- 会话中途 `EnterWorktree`；挪到 `.claude/worktrees/` 之外要用户批准，只有 `bypassPermissions` 跳过这一问。【原文 WT「Ask Claude to create a worktree」】
- 基线：`worktree.baseRef` 默认 `"fresh"`（远端默认分支），`"head"` 是当前所在 worktree 的 HEAD；子代理 worktree 用同一个基线。本机设的是 `"head"`。【原文 WT「Choose the base branch」「Isolate subagents with worktrees」；今日观察】
- 隔离中的会话（含它派的子代理）：拦住写主目录的 Edit/Write、工作目录在主目录的 Bash/Monitor、文本里看得出的 git 重定向；`cp`、shell 重定向、脚本里的 git 拦不住。【原文 WT「How Claude Code enforces isolation」】
- `.worktreeinclude` 能把被忽略的文件复制进 cc 自建的 worktree（`--worktree`、子代理、Desktop）；用 `WorktreeCreate` 钩子替换建法时它不生效。【原文 WT「Copy gitignored files into worktrees」「Non-git version control」】

**做不到 / 会被清掉**
- 交互会话退出：干净的、没起名的 worktree 连分支自动删；有改动的问你留不留；被忽略的文件不算改动，退出时可能丢。`-p` 运行没有退出提示，不清理。【原文 WT「Clean up worktrees」】
- 子代理与后台会话的 worktree：超过 `cleanupPeriodDays`（本机 14 天）后被定期清扫删掉，除非里面有改动、未跟踪文件或没推送的提交；被忽略的文件同样不算。【原文 WT「Clean up subagent and background-session worktrees」；今日观察】
- 子代理在自己的 worktree 里：说明文件取自主会话，worktree 根目录的 `CLAUDE.md` 和 `.claude/rules/` 不加载。【原文 WT「Isolate subagents with worktrees」】
- 钩子路径：进 worktree 后 `${CLAUDE_PROJECT_DIR}` 仍指会话启动的目录，钩子输入里的 `cwd` 才跟着 worktree。【原文 WT 同页 NOTE】
- worktree 与主目录共享 `.git`、项目级插件、「don't ask again」的权限批准；worktree 根没有 `.claude/skills` 时读主目录的 skill。本项目 `.claude/skills/annotation-round/`、`.claude/agents/` 受 git 管理，所以 worktree 里用的是它自己分支上的那份。【原文 WT「What worktrees share」；今日观察 `git ls-files`】

**本项目已有的规矩**【读代码（读文档）】
- 项目 CLAUDE.md「在 git worktree 里开发」：开 worktree 后先跑 `worktree_prep.sh` 按 `.worktree-prep` 补齐；`datasets/` 共用一份；各 worktree 自己 `uv sync` 建 `.venv`，不借主目录的（会悄悄导入主目录代码）；`outputs/` 不共用；删除用 `git worktree remove --force`。
- `.worktree-prep` 只有三条：`link datasets`、`link annotations`、一条提醒 `uv sync` 的 `run`。所以**准备过的 worktree 里，`annotations` 是指向主目录真标注的软链**；`outputs/annotation_rounds/` 不在清单里，worktree 里没有各轮的 round 文件。
- `~/.claude/skills/worktree-prep`：照清单建软链、核对忽略规则；`link` 的忽略规则要写成不带末尾斜杠的形式；worktree 读自己分支上的清单。
- `docs/agents/implementation-tickets.md`「Execution in linked worktrees」：每张实施票在自己的 worktree 里跑，位置是主目录旁边的 `<仓库目录>-<票文件名>`、分支 `impl/<票文件名>`、显式从落地分支的最新提交切出；**工具为会话建的别的 worktree「stays untouched and unadopted」**；认领、完成记录只在主目录改；合回前先把基线分支合进来跑一次全量，审查修完后用 `--no-ff` 合回，然后删 worktree。CLAUDE.md「实施票走自己的合并规则」：这一步由执行者完成，取代「推分支、报分支名、等我合并」。
- 由上两条：cc 自建的 worktree（`.claude/worktrees/<名>`、分支 `worktree-<名>`、不会自动跑 `worktree_prep.sh`）和实施票规矩要的 worktree（`<仓库>-<票>`、`impl/<票>`）位置、分支名都不同。【读代码】
- cc 自建、又没跑过准备脚本的 worktree 里，没有 `datasets`、`annotations` 两个软链，也没有 `.venv`（项目没有 `.worktreeinclude`，没配 `WorktreeCreate` 钩子）。【读代码 + 原文 WT「Set up the worktree environment」】

### 3. 子代理（Agent 工具）

**能做到**
- 后台子代理与主会话并行；结果作为完成通知在之后的回合送达。【原文 SA「Lifetime」/【转述】】
- `.claude/agents/*.md` 前置字段含 `tools`、`model`、`permissionMode`、`background`、`isolation: worktree`、`hooks` 等。【原文 SA、CD「Frontmatter fields by file」】
- `SendMessage` 按 id 或名字续一个子代理，保留它全部历史；被用户手动停掉的不再续。【原文 SA「SendMessage」】
- fork（`subagent_type: "fork"`）继承主会话全部上下文，只回最终结果，模型锁死为主会话的。【原文 SA「Fork the current conversation」；旧实测 2026-07-26，记忆 `reference_fork_subagent_context.md`】

**做不到**
- 「Subagents work within a single session.」主会话退出时正在跑的后台子代理怎样：文档没写。【原文 SA】用户级 parallel-tickets skill 写的是「关掉窗口，所有后台 agent 都会终止」（skill 文字，不是 cc 文档）。【读代码】
- 后台子代理的权限确认框会冒到主会话里等人答；只有 `dontAsk` 自动拒。【原文 SA】
- 本机旧坑：会话中途新建 `.claude/agents/` 定义，有时认不出、有时几分钟后认出；先于定义派出的子代理调不起新类型（可用列表是派出时的快照）；内置自带模型的类型不传 `model` 会落到更低档。【旧实测 2026-12-12/14，记忆 `reference_claude_agents_dir_hotload.md`】
- 本机旧坑：用 `SendMessage` 回 Workflow 里的子代理会续出一个同 id 的副本并发改文件。【旧实测 2026-10-29，记忆 `feedback_no_sendmessage_to_workflow_agents.md`】
- 本机旧事：teammate 把测试放后台跑，完成通知没唤醒它，空等 42 分钟。【旧实测 2026-11-13，记忆 `feedback_dev_review_loop_speed.md`】

### 4. 定时任务

| | 会话内（`/loop`、CronCreate） | Desktop 本地定时任务 | 云端定时任务（原 routines） |
|---|---|---|---|
| 在哪跑 | 本机，本会话里 | 本机，每次起一个新会话 | Anthropic 云端（或自托管环境） |
| 要什么开着 | 会话在跑且空闲时才触发，关终端或会话退出就停；`/bg` 转后台会带过去 | Desktop 应用开着、电脑醒着；睡过了就跳过，醒来补跑最近一次（只看 7 天内） | 不要本机 |
| 能不能读本机文件 | 能 | 能；默认就在所选目录的当前状态上跑（含未提交改动），可在 Edit 里勾 Worktree | 不能，每次从 GitHub 重新克隆；改动放在 `claude/` 开头的分支上 |
| 最短间隔 | 1 分钟 | 让 Claude 设 1 分钟，表单 1 小时 | 1 小时 |
| 期限 | 循环任务建后 30 天过期（v2.1.330 前是 7 天）；不补错过的触发；一个会话最多 50 个；`--resume` 恢复（有例外） | 应用里一直在，提示词存 `~/.claude/scheduled-tasks/<名>/SKILL.md` | 研究预览 |
| 权限确认 | 跟会话 | 每个任务各设；卡在确认上要去那次运行的会话里答 | 默认 auto 模式 |

出处：【原文 ST「Compare scheduling options」「Recurring task expiry」「Limitations」；原文 DST「How scheduled tasks run」「Missed runs」「Permissions for scheduled tasks」；原文 RT「Each repository is cloned at the start of a run. Claude creates `claude/`-prefixed branches for its changes.」】
- 会话内定时触发时，带 `disable-model-invocation: true` 的 skill 不执行、只当普通文字；annotation-round 没有这一项。【原文 ST、SK；今日观察】
- Desktop 的 Linux 版是 beta，「What's not in the Linux beta yet」里没列定时任务。【原文 `…/desktop-linux.md`】本机没建过、没测过。【今日观察】
- 本项目的 `annotations/`、`datasets/`、`outputs/` 都被 git 忽略，云端克隆里没有它们。【今日观察 + 原文 RT】

### 5. 钩子

**能做到**
- 事件共 35 个，含 `Stop`、`SubagentStop`、`SessionStart`、`SessionEnd`、`PreCompact`、`UserPromptSubmit`、`Notification`、`TaskCompleted`、`TeammateIdle`、`WorktreeCreate`/`WorktreeRemove` 等。【转述，HK「When it fires」】
- `Stop`（每个回合结束）：输入除公共字段（`session_id`、`transcript_path`、`cwd`、`permission_mode` 等）外有 `stop_hook_active`、`last_assistant_message`（最后一条回复的文字）、`background_tasks`、`session_crons`；能用 `decision: "block"` 或退出码 2 让 Claude 接着干，或用 `additionalContext` 再给一条指令；连续续 8 次后强制结束（可调）。【原文 HK「Stop input」「Stop decision control」】
- `SessionEnd`：原因 `clear`、`resume`、`logout`、`prompt_input_exit`、`other`；拦不住会话结束，JSON 输出被丢弃；默认 1.5 秒，可用单个钩子的 `timeout` 抬到最多 60 秒，或用 `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` 改。【原文 HK「SessionEnd」「SessionEnd input」】
- `async: true` 的命令钩子在后台跑不挡 Claude；`-p` 收尾时会杀掉还在跑的；「If your hook's work must outlive a `claude -p` session, start a fully detached process from it」；`asyncRewake` 退出码 2 能唤醒空闲会话。【原文 HK「Run hooks in the background」】
- `type: "agent"` 钩子：起一个子代理（Read、Grep、Glob 等工具），最多 50 回合，返回 `{ok: true/false}`；跑在 `dontAsk` 模式；实验性；默认 60 秒。【原文 HK】
- 声明位置：用户/项目/本地设置、托管设置、插件、skill 前置、子代理前置。skill 前置里的钩子在 skill 被调起后才生效，退出会话或 `/clear`、`/resume` 时移除，`once: true` 跑成功一次就移除；子代理前置里的只在它运行时生效，`Stop` 会变成 `SubagentStop`。设置里的钩子在子代理里也跑。【原文 HK「Hooks in skills and agents」/【转述】位置列表】

**做不到 / 没写**
- 事件表里没有「某个 skill 跑完」「一轮走完」这种事件；挨得最近的是 `Stop`（每个回合结束都触发）、`SessionEnd`（会话结束）、`SubagentStop`（子代理结束）、`TaskCompleted`（任务表里一项被标完成）。【转述，HK「When it fires」】
- 从钩子里起 `claude -p` 或 `claude --bg`：文档没写，只给了「起一个完全脱离的进程」这句。【原文 HK：未找到】
- 后台会话里钩子怎么跑：文档没有专门的句子。【原文 HK：未找到】

**本机**
- `claude -p --settings <json>` 每次运行注入自己的钩子（`InstructionsLoaded`）记日志，2026-12-11 在 2.1.337 上跑通过。【旧实测，`claude-md-dynamic-loading.md` 与其探针脚本】
- 现有两条钩子见「本机现状」；没有回合结束、会话结束的钩子。【今日观察】

### 6. skill 里固定写一步

- annotation-round 现在就是固定步骤（第 0～9 步），答案唯一的步骤由脚本做，脚本末行固定一句「规则：重读……」。红线第 10 条：检查不过、且认为是检查脚本本身错了，「停下，用业务话告诉用户，等脚本修好，不自己放行」；`check.py` 之外的脚本自身报错同样停下。SKILL.md 没有前置钩子。【读代码】
- cc 监视 skill 目录，改、增、删 `.claude/skills/` 下的文件「picks up the change within the current session」。【原文 SK】也就是说主目录的 skill 文件在一轮中途被改（例如合回），正在跑的那一轮会读到新文字。【推断，未实测】（和上面「worktree 删后 `Unknown skill`」那条旧实测是不同场景。）
- `context: fork`：skill 在一个看不到对话的子代理里跑，默认后台；`!` 加反引号的命令在 skill 内容交给 Claude 之前执行，失败则整次调用中止。【原文 SK「Run skills in a subagent」「Dynamic context injection」】
- `-p` 里用户调起的 skill 能用（提示词以 `/skill名` 开头），只加载第一个。【原文 HL、SK】
- 做不到的：skill 里写的步骤是给模型读的文字，cc 不替它强制执行。文档原话是对 CLAUDE.md 和 rules 说的——「rules are guidance that Claude Code doesn't enforce. For enforced behavior use hooks or permissions」，`settings.json` 里的「are enforced whether Claude follows them or not」【原文 CD】；skill 正文属于同一类文字【推断】。annotation-round 里真正不靠模型自觉的，是它调的脚本的输出（检查不过就打印「没通过」），走不走下一步仍由模型照文字决定。【读代码】

### 附：`claude -p`（一次性无人值守运行）

票没单列，但上面几类都会碰到它：不能和 `--bg` 合用；`--worktree` 可用、跳过信任检查、结束不清理；没设权限模式时 v2.1.302 起是 Manual（要批准的调用被拒）——本机用户设置写了 `bypassPermissions`，按理会用它【推断】；`--permission-prompts none` 把所有要人答的都拒掉并拿掉 AskUserQuestion；结束前最多等后台子代理 10 分钟；不加 `--bare` 会照常加载钩子、skill、CLAUDE.md。【原文 HL】本机以前从脚本里起过 `claude -p`（2026-12-11，2.1.337）。【旧实测】

## 二、能不能在不碰真标注的前提下重放旧轮次

### 1. 标注目录能不能指到副本【读代码】

- `configs/path2_web.yaml` 的 `annotation_dir: annotations`，相对路径按**代码所在仓库的根**解析（`path2_web/config.py` 的 `repo_path`）。配置文件路径写死为 `<仓库根>/configs/path2_web.yaml`，没有环境变量能换。
- 后端：`create_app(config_override=…)` 让配置只在内存里覆盖、不写回文件；`path2_web/main.py` 用的是默认配置。
- 已有的临时后端 `path2_web_ui/e2e/annotationBackend.py <端口> <标注目录> <机器名> [<mapping 目录>]`：标注目录必须已存在、且不能是真标注目录或在它里面（按解析后的真实路径比，worktree 里的软链也会被认出）；扫描输出写在标注目录旁的 `outputs/`；机器名由参数给。e2e 的 `startBackend` 在临时目录里建空标注目录、随机端口起它，`routeTo` 把页面的请求转过去并核对机器名是 `e2e`。今天没起过它。
- `scripts/path2/run_path2_web.py` 按配置里的端口（8001 / 5171）起前后端，起之前会把占着这两个端口的进程先 SIGTERM、再 SIGKILL。worktree 里配置没改端口就跑它，会杀掉用户开着的服务。
- annotation-round 脚本（盘点见 `scripts/07-script-redirect-survey.out.txt`）：只有 `check.py`、`round_state.py` 接受 `--annotation-dir`；`round_state.py`、`pool_sample.py` 接受 `--rounds-dir`；其余脚本读默认配置。**两个写标注的脚本 `write_definition.py`、`write_feature_definition.py` 没有改标注目录的参数**，写进默认配置指向的目录；`freeze.py` 定格时读默认配置的标注、把新快照写进它所在仓库的 `path2_apps/<app>/mapping.yaml`，round 文件写到给定路径。
- 由上两段：在准备过的 worktree 里，「默认配置指向的目录」就是软链过去的真标注。
- 命令行之下的函数层可以改指：`revision.start_round`、`ledger.freeze_round` 收 `cfg`、`registry` 参数，`look.py`、`giveback.py`、`feature_check.py`、两个写定义脚本里的函数也收 `cfg`；试跑用的 `--apps-pkg`、`--mapping` 参数另有几处（见盘点）。现有测试已经这样用：`tests/path2_web/test_annotation_revision.py`、`test_annotation_ledger.py` 用临时标注目录的 `cfg` 和自建 registry 调 `start_round`、`freeze_round`，`test_pattern_write.py`、`test_feature_write.py` 用 `tmp_path` 下的标注目录写批次。所以命令行这一层缺改指参数的，是 `freeze.py` 和两个写定义脚本；其余缺 `--annotation-dir` 的脚本不写标注（`ledger.py` 写 mapping 的会话段，`pool_sample.py` 往轮次目录的 `pool/` 里记抽看，它有 `--rounds-dir`）。
- 读某次定格时的标注状态：`read_annotations(cfg, as_of={机器名: 序号})` 只重放序号不超过它的批次（`path2_web/annotation/store.py`）。批次文件名是 `<机器名>-<时间戳>-<序号>.json`，只增不改，所以只要有一份完整副本，任一轮定格时的状态都能读出来。

### 2. 4 轮定格里存了什么【今日观察 + 读代码】

| 轮 | round 文件 | 格式 | 股票数 | 快照（各机器批次到第几号） | 上一轮快照 | 旁边的文件 |
|---|---|---|---|---|---|---|
| 2026-11-16-1 | 243 KB | `/1` | 13 | pc 299 | 无 | mapping-before、plan、report |
| 2026-11-16-2 | 246 KB | `/1` | 13 | pc 299 | pc 299 | mapping-before、plan、report |
| 2026-11-19-1 | 427 KB | `/2` | 19 | pc 321 | pc 299 | mapping-before、plan、report、after |
| 2026-12-11-1 | 4.5 MB | `/2` | 24 | pc 323、upc 21 | pc 321 | mapping-before、plan、report |

- round 文件的字段：`format`、`pattern`、`app_id`、`app_ver`、`prev`、`snapshot`（`seen` 各机器批次序号、`samples` 正样本编号、`at` 日期）、`buys`（每只股票：`families`、`dates`、`reference`、`hits`、`ref_spans`、`node_spans`、`node_names`）、`unavailable`。**里面没有标注内容本身**，只有批次序号；标注要靠上一节的 `as_of` 从完整副本里读回。现行代码两种格式都认（`revision.py` 的 `ROUND_FORMATS`）。
- `buys` 是改之前那一版 app 在这些股票上的买点与事件，是「旧版对照」本身；它是用训练段副本（配置的 `view_dataset_dir`，`path2_web/app_run.py` 的 `load_bars`）跑出来的。
- 行情：round 文件本身不记行情指纹，但每个标注批次保存时记了训练段副本的指纹。`scripts/07-round-data-fingerprint.py` 按 4 轮的快照截出当时的批次、只读出这两项：4 轮截出的批次（299、299、321、344 批）记的都是同一个指纹 `40508e77…`，和本机现在副本的指纹一致（`consistent: True`）。输出见 `scripts/07-round-data-fingerprint.out.txt`。由此看训练段副本从第 1 轮之前到现在没换过【推断：批次指纹记的是保存那一刻，不是定格那一刻】。
- 改之前的 app 代码能不能找回：`scripts/07-app-ver-by-commit.py` 只读 git 对象、照 `path2_web/app_version.py` 的算法算每个提交的指纹（工作区那份和官方函数算的一致），**4 轮都对上了**：11-16-1 ↔ `6534f682`/`4cf856c6`；11-16-2 ↔ `9b2a5e6b`；11-19-1 ↔ `e0a6c9cc` 到 `a0c1ad86` 之间各提交；12-11-1 ↔ `3a52b878` 到现在 HEAD（app 包从 11-20 起没再变）。输出见 `scripts/07-app-ver-by-commit.out.txt`。
  - 这个指纹只覆盖 `path2_apps/new_step/` 下的 `.py` 和 `params.yaml`，不覆盖框架 `path2/`、会话侧代码 `path2_web/annotation/`、skill 文字。那些在每轮时是什么样，round 文件里没记，只能按时间去 git 里找；第 3 轮没有专门的提交；app 指纹在 11-20 的 `3a52b878`（「研究： node 时段 解耦」）这一提交处变成第 4 轮定格时那个值，第 3 轮对 app 的改动大概落在这里【推断】。
- 用户在轮中的回答：落在 `.plan.md`（第 3、4 轮用 `<!-- @answer N: … -->` 标记，分别 5 条、4 条；第 1 轮是正文里的「用户选：…」）和账本（`path2_apps/new_step/mapping.yaml` 的 `session` 段，受 git 管理，历史可查）里。
- 轮中的完整对话：本机 `cleanupPeriodDays` 是 14，会话记录过期即删（【原文 CD「Cleaned up automatically」】）。现存最早的一份是 12-04 的；第 1～3 轮（11-16、11-19）的对话本机已经没有；第 4 轮（12-11）的对话还在（`918b8520…`、`50576bd9…`，Syncthing 的 `.stversions` 里也有 8 份 12-08 以来的旧版），按 14 天会在 12 月下旬过期。`~/.claude/projects/` 由 Syncthing 同步，笔记 `chat-sync-syncthing.md` 写的文件版本设置是「Trash Can / 30 天」：本机回收站里没有第 1～3 轮的对话；upc 的回收站里有没有没查。【今日观察】
- round 文件放在主目录的 `outputs/annotation_rounds/new_step/`，这个目录由 Syncthing 同步（有 `.stfolder`）。`start_round` 在 round 文件所在目录里发现这个 pattern 还有没出报告的一轮就拒绝定格；4 轮都有报告。【读代码；今日观察】

### 3. 第 5 轮的实际状态（和 map.md 写的不一样）【今日观察】

- map.md「Notes」写：已定格的第 5 轮 `outputs/annotation_rounds/new_step/2026-12-14-1.json`「原样留着、不续跑」。
- 磁盘上没有这个文件。会话记录 `918b8520…` 显示：2026-12-14 06:03（UTC）开了这一轮并定格，06:18:36 用户说「我打算撤销这一轮标注，还原一下」，06:18:53 会话执行了 `git checkout -- path2_apps/new_step/mapping.yaml` 并删掉 `2026-12-14-1.json`、`.mapping-before.yaml`、`.plan.md`、`.factcheck.1.md` 四份，回复里说「Syncthing 会把删除同步到 upc」「你的标注这一轮从头到尾没碰过」。
- map.md 的最后修改时间是 2026-12-14 07:38（UTC），晚于撤销约 80 分钟，内容仍写第 5 轮已定格。
- 现在跑开头判断会得出「新开一轮（只改切法）」（撤销那条回复里的说法）；账本里 `plateau.cut` 那条 pending 还在。

## 三、没查到或有出入的地方

- 从一个 cc 会话的 Bash 里起 `claude --bg`、从钩子里起 `claude -p`/`--bg`：文档都没写，今天按约束没测。
- 后台会话从手工建的兄弟 worktree 起时会不会再建一个 worktree：旧实测（笔记 09-03 首次提交）说会，文档（v2.1.251 一行、AV 正文）的说法偏向不会，没重测。
- 后台会话空闲多久被收：文档约一小时；本机日志里有一条闲置 8 小时后 `retire` 的，当时有没有 attach 没查，所以不算矛盾，只是没核清。
- 主会话退出时后台子代理怎样：文档没写。
- Desktop 本地定时任务在 Linux beta 上能不能用：文档没说不能，本机没试。
- 钩子事件全表、声明位置全表、`claude daemon stop --any` 的文档出处来自 claude-code-guide 的汇总，没有逐字核。

## 四、研究副产品

无：本票没有量任何东西对照及格线，`docs/feature_candidates.md` 不登记。

## 文件

- `scripts/07-script-redirect-survey.sh` 与 `.out.txt`：只 grep 源码，盘点各脚本能不能把标注目录、轮次目录、mapping 指到别处。
- `scripts/07-app-ver-by-commit.py` 与 `.out.txt`：只读 git 对象，算各提交的 app 指纹并和 4 个 round 文件比。
- `scripts/07-round-data-fingerprint.py` 与 `.out.txt`：经 `read_annotations` 按各轮快照截出批次，只报行情指纹两项，不打印标注内容。

查网页时有一次 WebFetch 报 `Socket is closed`，原样重试一次成功，没有换网络出口。
