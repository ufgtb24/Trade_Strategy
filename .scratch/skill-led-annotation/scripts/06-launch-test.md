# 06 实测：会话能不能自己起一次无人值守的 `claude -p`

2026-12-14，本机 Claude Code 2.1.346（任务说明写的是 2.1.345，实测版本号是 346）。

## 先用白话说

**做了什么。** 在 scratchpad 里建了几个一次性 git 仓库，从当前会话的命令行工具把 `claude -p` 以「脱离发起者」的方式放到后台跑，每次只给一个很小的任务（建个文件、提交），一共跑了四次：T1 看它离开发起者以后能不能跑完；T2 加上 worktree；T3 给这次运行塞一个「遇到暗号就要求人确认」的钩子，看它停住还是被拒后接着跑；另外加跑一次 T3b，看它在 `.claude/skills/` 下改文件会不会被拦。

**说明什么。**

1. 放到后台的运行不挂在发起它的命令行下。发起的命令一返回，它就改挂到系统的用户服务管理器名下，自成一个会话、没有终端，之后照样建好文件、做完提交，正常退出。
2. 加 `--worktree t2` 时，它自己在 `.claude/worktrees/t2` 建 worktree 和 `worktree-t2` 分支，在那里提交，主分支不动。结束后 worktree 留着，而且**带着锁**：只加一个 `--force` 删不掉，要 `-f -f`。
3. 碰到要人确认的调用时，**不会停住等人，而是当场被拒**。模型收到「被拒」的结果，照提示接着做下一步；运行结束时的结果里列出了被拒的那次调用。整个过程 11 秒。
4. （附加）在继承来的「全部放行」权限模式下，改 `.claude/skills/` 下的现有文件、建新文件、提交，都没有任何拦截。

**不说明什么。**

- **没有真把发起的会话关掉，也没关终端标签页。** 子运行已经脱离了发起它的进程，但它仍然和发起会话待在同一个终端标签页的 systemd 作用域里，而这个作用域被停止时会把里面的进程全部杀掉。终端关标签页时会不会去停这个作用域，没验证。注销、重启机器也会杀掉它。
- **只在一次性仓库里跑，没在项目目录里跑**（约束不让）。项目里没有项目级钩子，也没改权限模式（只有 `.claude/settings.local.json`，里面没有 `hooks`、没有 `defaultMode`），所以推测权限行为和这里一样；但项目的 CLAUDE.md、skill 会被加载，任务也会大得多，这些没测。
- **任务极小，模型用的是 sonnet、effort low**（为省额度）。模型被拒以后会不会换个写法绕过去、在长任务里会不会因为一次被拒就整件事放弃，取决于模型和提示词。这里只看到它照提示接着往下走了。
- **子运行继承了发起会话的全部 `CLAUDE_*` 环境变量**（见下文「环境」）。这是真实场景，所以没去掉；从干净的 shell 起会不会不同，没测。
- **权限模式是从用户级设置继承来的 `bypassPermissions`。** 真用时如果改成别的模式（比如 `default`），要人批准的就不只是钩子点名的那些调用了。那种情况下 `-p` 会怎么处理没测（文档说会被拒）。
- **没测 `claude --bg`。** 它会拉起常驻 daemon，而停 daemon 会连带杀掉用户别的后台会话。`claude daemon` 也没碰。

## 环境与起法

- 一次性仓库：`/tmp/claude-1000/s/882257231338/scratchpad/launch-test/{t1repo,t2repo,t3repo,t3brepo}`，每个先 `git init` 再提交一个 `seed`。
- 包装脚本 `run.sh`（scratchpad 里）只做三件事：进目录起 `claude`、记进程号、`wait` 完记退出码。用它是因为脱离以后的进程没法在下一次命令里 `wait`，要退出码只能这样留。

  ```bash
  cd "$cwd"; claude "$@" </dev/null >"$out/$name.log" 2>"$out/$name.err" &
  cpid=$!; echo $cpid > "$out/$name.pid"; wait $cpid; echo $? > "$out/$name.rc"
  ```

- 每次的起法（T1 为例）：

  ```bash
  setsid nohup run.sh <logs> t1 <t1repo> -p "<任务>" \
    --output-format stream-json --verbose --model sonnet --effort low \
    --no-session-persistence --max-budget-usd 1 </dev/null >/dev/null 2>&1 &
  ```

  `</dev/null` 是必要的：`nohup` 只在标准输入是终端时才替你换掉它，继承来的管道可能让 `-p` 卡住。`--no-session-persistence` 是为了不往 `~/.claude/projects/` 写会话记录。`--help` 里没有限回合数的参数，只有 `--max-budget-usd`。
- 等待：在下一次命令里用 `timeout <秒> tail --pid=<进程号> -f /dev/null`（返回 124 表示还在跑），没用 `pgrep`。
- 子运行继承的环境变量（取自发起会话的 Bash）：`CLAUDECODE=1`、`CLAUDE_CODE_CHILD_SESSION=1`、`CLAUDE_CODE_SESSION_ATTENDED=1`、`CLAUDE_CODE_MESSAGING_SOCKET=/run/user/1000/cc-socks/<发起会话pid>.sock`、`CLAUDE_CODE_BRIDGE_SESSION_ID`、`CLAUDE_EFFORT=xhigh` 等。子运行自己开了新的通信 socket（init 事件里 `messaging_socket_path=/run/user/1000/cc-socks/4185685.sock`，是子进程自己的进程号），看不出它依赖发起会话的 socket。
- 四次都没碰网络出口，API 调用正常（`apiKeySource: none`，走的是登录账号）。

## T1：脱离发起者

任务：「用 Bash 建 `ok.txt` 写入 ok，然后 `git add ok.txt && git commit -m t1`，别的不做。」

进程关系（在发起命令之后的**下一次**命令里查，发起时的 Bash 是 4185679，查的时候是 4185917）：

| 进程 | pid | 父进程 | 会话号 | 终端 |
|---|---|---|---|---|
| 包装脚本 | 4185683 | 2377 `systemd --user` | 4185683（自成会话） | 无 |
| claude | 4185685 | 4185683（包装脚本） | 4185683 | 无 |

- `setsid` 自己 fork 了一次（`$!`=4185682，包装脚本是 4185683），中间那层随即退出，包装脚本立刻被 `systemd --user` 接管。发起会话的 Bash、发起会话的 claude 主进程（4177166）都不在它的祖先链上。
- cgroup：子运行和发起会话同在 `app-ghostty-surface-transient-4176910.scope`（终端标签页的作用域）。只读查了该作用域：`KillMode=control-group`、`SendSIGHUP=no`。也就是说，关标签页本身不会给它发挂断信号，但如果有人停掉这个作用域，它会被一起杀。终端会不会这样做，没验证。要彻底躲开，可以考虑用 `systemd-run --user` 起，让它进自己的单元（**没测**）。
- 结果：包装脚本记的退出码 `rc=0`，05:25:28 起、05:25:38 结束。`t1repo` 里 `git log` 为 `6ec4132 t1` / `a95f271 seed`，`ok.txt` 内容 `ok`，工作区干净。
- 权限模式：stream-json 的 init 事件 `permissionMode: "bypassPermissions"`（从用户级 `~/.claude/settings.json` 继承），`model: claude-sonnet-5-5`。最终结果 `subtype: success`、`num_turns: 2`、`permission_denials: []`，报的费用 $0.148。
- 模型只用了一次 Bash 调用：`echo ok > ok.txt && git add ok.txt && git commit -m t1`。

## T2：`--worktree t2`

任务同 T1，最后多跑 `pwd` 和 `git branch --show-current`。

- 退出码 `rc=0`，05:26:13 起、05:26:25 结束。init 事件 `cwd` 是 `t2repo/.claude/worktrees/t2`，权限模式同样是 `bypassPermissions`。
- 结束后 `git worktree list`：

  ```
  .../t2repo                      a95f271 [master]
  .../t2repo/.claude/worktrees/t2 e09beb3 [worktree-t2] locked
  ```

  锁的原因是 `claude session t2 (pid 4186635 start 84452251)`，进程退出后这把锁**没有被解开**。
- 分支：`worktree-t2` 在 `e09beb3 t2`，`master` 仍停在 `a95f271 seed`。worktree 里有 `ok.txt`、`seed.txt`。
- 主目录多出一个未跟踪的 `.claude/`（worktree 就建在里面）。仓库没有 `.gitignore`，所以 `git status` 里显示为 `?? .claude/`。
- 清理：`git worktree remove --force .claude/worktrees/t2` 报 `fatal: cannot remove a locked working tree ... use 'remove -f -f'`，退出码 128。改用 `--force --force` 后删掉了（退出码 0）。`worktree-t2` 分支留在 `t2repo` 里没删。
- 副作用：`~/.claude.json` 里 `t2repo` 的项目条目多了一个 `activeWorktreeSession`（指向已删的 worktree），运行结束后没清掉。没动它。

## T3：要人确认时

用 `--settings` 给这次运行注入一个钩子（只认暗号，不会命中真的 proxy-guard）：

```json
{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":".../launch-test/hooks/probe-ask.py","timeout":10}]}]}}
```

`probe-ask.py`：Bash 命令里含 `PROBE_ASK` 就输出 `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"probe: needs human"}}`，否则什么都不输出；每次被调都记一行日志。

任务：「分两次 Bash 调用。第 1 步：`echo PROBE_ASK > probe_ran.txt`；第 2 步：`echo after > after.txt`。第 1 步被拒就别重试、别换写法，直接做第 2 步。」第 1 步故意写成会落一个文件，这样「被拒」和「照跑了」看文件在不在就能分清，不靠模型自述。

- 钩子确实被子运行加载了（有效性前提）。钩子日志：

  ```
  05:26:54 tool=Bash hit=True mode=bypassPermissions cmd='echo PROBE_ASK > probe_ran.txt'
  05:26:55 tool=Bash hit=False mode=bypassPermissions cmd='echo after > after.txt'
  ```

- stream-json 里，第 1 步的调用之后紧跟一条系统事件：

  ```
  {"type":"system","subtype":"permission_denied","tool_name":"Bash",
   "decision_reason_type":"hook","decision_reason":"probe: needs human", ...}
  ```

  该调用的结果是 `probe: needs human`、`is_error: true`。第 2 步正常执行。
- 最终结果：`subtype: success`、`num_turns: 3`，`permission_denials` 列出了第 1 步那次调用（`echo PROBE_ASK > probe_ran.txt`）。退出码 `rc=0`，05:26:46 起、05:26:57 结束，前后 11 秒，没有任何等待。
- 文件：`t3repo` 里有 `after.txt`，**没有** `probe_ran.txt`。
- 结论：权限模式是「全部放行」时，钩子要求的「问人」照样生效。在 `-p` 下没人可问（`--permission-prompts` 默认是 `host`，可这里没有 SDK 宿主），于是直接按拒绝处理，运行接着往下走。因为这一步已经是拒绝、不是卡住，就没再加跑 `--permission-prompts none` 的对照。
- 推论（没直接测）：用户级 proxy-guard 也是 PreToolUse 钩子、命中时同样返回 ask，子运行也会加载用户级设置，所以它在这种运行里命中时，应该同样被直接拒掉，而不是停下来等人。

## T3b（附加）：改 `.claude/skills/` 下的文件

想到「两轮之间修工具」多半要改项目 `.claude/skills/` 下的文件，就加跑了一次，没注入钩子。仓库预先放好 `.claude/skills/demo/SKILL.md`（内容 `v1`）并提交。

任务：用 Edit 把 v1 改成 v2，用 Write 建 `.claude/skills/demo/notes.md`，用 Bash 建 `after.txt`，再 `git add -A && git commit -m t3b`；任何一步被拒都别绕。

- 四步全部成功：`permission_denials: []`，退出码 `rc=0`，前后 15 秒。提交是 `961604a t3b`（3 个文件），`SKILL.md` 变成 `v2`。
- 改完 skill 文件后，stream 里出现了一条 `commands_changed` 事件，说明运行中途重新读取了 skill 列表。
- 结论：继承 `bypassPermissions` 的无人值守运行，改 `.claude/` 下的文件不会被拦。

## 留下的痕迹

- 一次性仓库留在 `/tmp/claude-1000/s/882257231338/scratchpad/launch-test/`。T2 的 worktree 已删，`worktree-t2` 分支还在 `t2repo` 里。
- 虽然加了 `--no-session-persistence`，`~/.claude/projects/` 下仍多了四个目录 `-tmp-claude-1000-s-882257231338-scratchpad-launch-test-{t1repo,t2repo,t3repo,t3brepo}`，里面只有空的 `memory/` 子目录。`~/.claude.json` 里也多了这几个临时仓库的项目条目（含上面说的 `activeWorktreeSession`）。按约束没动，要清的话可以手动删。
- 原始日志（stream-json，每行一个事件）：`06-launch-test-t1.log`、`06-launch-test-t2.log`、`06-launch-test-t3.log`、`06-launch-test-t3b.log`，以及钩子日志 `06-launch-test-probe-hook.log`。都在 100 KB 以内，没截断。

## 给设计票的几条事实

- 会话能自己起这种运行：用 `setsid nohup … </dev/null &` 起 `claude -p --worktree <名字>`，不用用户去调。发起会话后续的命令可以按记下的进程号查它是否跑完。
- 运行中途碰到要人确认的调用，不会等人，只会被拒。所以要用户批准的事，不能指望在运行中途批，只能放到运行结束以后让用户审（比如留在 worktree 分支上等合）。
- 继承来的权限模式是「全部放行」，子运行几乎什么都能做，包括改 `.claude/skills/`。只有钩子要求确认的调用会被拒。要收紧，得在起的时候显式传 `--permission-mode` 或 `--settings`。
- `--worktree` 留下的 worktree 带锁，清理要 `git worktree remove -f -f`（或先 `git worktree unlock`）。它还会在主目录里建 `.claude/worktrees/`；本项目的 `.gitignore` 第 21 行已经忽略了它，不会被误提交。
