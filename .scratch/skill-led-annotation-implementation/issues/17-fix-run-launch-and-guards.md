# 起修的运行与护栏：碰不到真标注和开着的页面

Status: needs-info
Progress: not-started
Blocked by: 02, 03, 16

## Purpose

交还后自动在自己的 worktree、标注副本上起一次无人值守的修，不用他调、不把他拉回开发，并且碰不到他的真标注和开着的页面。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.4「一个单独的项目 skill，由一次无人值守的命令行运行……」「谁起」；§5.5 全节（含拦 / 放例子）；§5.3「annotation-round 起修的运行时把这一轮对话记录的位置交给它」；§9 修的 worktree 里标注复制、不软链；用户故事 60、62、63。
- D22（锁）、D24、D27；SL-V6 实施部分中的钩子与批次清单。
- 决策期实测：`.scratch/skill-led-annotation/scripts/06-launch-test.md`（只读参考，共用边界 6）。

## Inherited Direction

- 共用执行边界全部。
- **三道护栏不靠 skill 文字自觉**（§5.5，修的运行没人看着、权限全放行，worktree 隔离拦不住脚本和重定向）：
  1. 修的 worktree 里 `annotations` 是一份副本、不是软链；配置里的标注目录按代码所在的 worktree 解析，脚本照默认配置写也只写进副本；
  2. 起运行时注入一个钩子，命令里出现主目录标注目录的路径就拒；
  3. 运行前后各记一次真标注的批次清单，多了或变了任何一个，这一批修改全部不进，下一轮开头告诉他是哪几个批次，删不删由他定。
  防：他亲手做的标注被改掉。
- **同一个钩子拒掉 `run_path2_web.py` 和停掉页面端口上进程的命令**；要起页面只起临时后端、随机端口、临时标注目录（§5.5）。防：打断他开着的页面。
- **同一时刻只跑一个**（锁，D22）。防：两个运行改同一批文件。
- **脱离发起它的会话起**（D27）；SL-V6 不过时改 `systemd-run --user`。
- **不用要人在场的机制**（§5.4）；被拒的调用当成这一条修不了，由 20 的文字定，钩子由本票给。
- **不碰代理节点和网络出口**（§5.5、共用边界 4），写进注入给运行的指令。
- **不改用户级钩子**（`~/.claude/hooks/proxy-guard.py`），只给这次运行注入它自己的设置。

## What to build

- 起修的运行的命令：拿锁 → 准备 worktree（照 `.worktree-prep` 补齐，但标注复制一份，D24；行情照旧软链）→ 记真标注批次清单 → 注入钩子 → 脱离起 `claude -p --worktree` 跑修的模块（名字照 D22 候选；20 合回前用一个占位 skill 验）→ 结束后比批次清单 → 放锁。这一轮对话记录的位置作为参数交给它。
- 「补起」：annotation-round 每次被调起，有没修完的条目、又没有运行在跑，就补起一次（§5.4，兜住运行被注销、关机杀掉）。
- 钩子：按命令文字拦 / 放。
- 批次清单前后比对：变了的这一批标成不进，记下是哪几个批次（写进毛病记录，供下一轮开头说）。
- skill 文字：annotation-round 交还时、两轮之间记下一条毛病后起它，每次被调起时补起（16 那份「工具出毛病时」与 SKILL.md 相应一行）。

## Scope and exclusions

- 修的模块本身在 20；合并在 19；找毛病代理在 18。
- 关掉终端标签页的实测在 26（agent 关不了标签页）。

## Acceptance criteria

- [ ] 钩子单测，照 §5.5 的例子：拦——命令里写到主目录的标注目录；跑 `run_path2_web.py`；杀 8001 / 5171 端口上的进程。放——在修的 worktree 里试跑写定义脚本（写进副本）；起页面测试用的临时后端。
- [ ] 批次清单：测试里把「真标注目录」换成临时目录，运行中往里加一个文件 → 这一批标成不进、报出那个批次。
- [ ] 用占位 skill 真起一次：脱离发起的会话跑完、在自己的 worktree 提交、锁放掉；同时起第二个被锁挡住；锁里的进程不在了视为解锁。
- [ ] 修的 worktree 里 `annotations` 不是软链，内容与起运行时的真标注一致；真标注批次清单前后一致。
- [ ] 无人审：全部可机检。

## Validation responsibility

- SL-V6 实施部分交证据（钩子、批次清单、真起一次）；关标签页实测在 26，收口在 20。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：毛病记录多了第四种来源 `counted`（开轮脚本数出来的：积压数连着两轮涨、待办过期两轮），`quotes` 里是脚本写的一句说明、没有对话记录出处；同一个 `place` 没修完时不重记。起修的运行挑条目、读来源时把它算进去。
- 待决 2026-12-14（parallel-tickets，ticket-19）：见 [Q02](../questions/Q02-fix-run-batch-guard-vs-page-answers.md)
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：（1）修的分支名用 `tool_fixes.FIX_BRANCH`（`annotation-tool-fixes`，远端 `origin`）。（2）批次清单变了的那一批交给开头说明：`tool_fixes.brief(..., tainted=[Tainted(batches=<多了或变了的批次名>, commits=<那一次运行交出的提交>)])`；存在哪由本票定（等 Q02 定下护栏挡什么），并接进命令 `tool_fixes.py brief`——现在命令里没有入口，19 的「批次清单变了的那一批单列」只到函数层面。brief 把它记进说明记录，之后那些提交一直不合。（3）修的运行正在跑时，把它起的时刻传 `brief(..., running_since=...)`（从锁里读）：它跑起之后才改成 fixed 的还没比过批次清单，这次不合；没接上时，跑到一半已改成 fixed 的会被列进说明、可能被合进去。（4）毛病记录目录里多了 `.brief` 文件（说明记录）；读条目只认 `.bug`，锁文件别用 `.bug`、`.brief` 扩展名。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：「工具出毛病时」是 `.claude/skills/annotation-round/references/tool-bugs.md`，第 6 节「起修的运行」只写了「票 17 补」，由本票写全；SKILL.md「第 4 步 改版中」第 9 条已指向它。毛病记录来源 `moved_out` 多了两种没挪的：`moved_out: false` 不带 `deferral`（会话绕过去照常做了，`move_out.py --not-moved`），`moved_out: false` 带 `deferral: true`（上一轮挪出去、这一轮回来又出毛病，或上一轮已改成问他、这一轮又出毛病，改成问他一道 `deferral` 题）；提前结束记一条 place 为「整轮」、`moved_out: true` 的。三种都要起修。开头说明里带内部词、没进说明的那一句由 `tool_fixes.brief` 自己记成 `counted`（round `<P>/开轮前`），会话不再另记。
- 2026-12-14 07 合回时补（parallel-tickets，ticket-07，合回 bd9bdb40）：「开着的轮」只在 `path2_web/annotation/round_step.py` 的 `closing` / `open_rounds` 认（round 文件在、`.handback.md` 与旧流程 `.report.md` 都没有），合、撤、挪出去、定格都照它；开轮记号 `<P>/opened.yaml`（他说开轮之后、定格之前记）不算开着的轮，起修的运行与合工具修改照常放行。`references/resume.md`「开头判断」里「没修完的毛病由票 17 接一行」的占位留着，接法同 19 那一行：`round_checks.opening` 的判断依据第一行现由 `_tool_fix_line`（`tool_fixes.status_line`）给出，`round_state.py` 传主目录（`tool_bugs.main_checkout`）。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：毛病记录里类（category）为「误盖」的条目，是 SL-V3 退路的开关。
  - 会话照 `references/sentence-landing.md` 第 4 节记下它。之后 `attach.py` 见到它（状态不是 unfounded），就提醒「凡新话碰到已有的话一律出题」。
  - 修的运行、修的模块不自行把它标成 unfounded，也不改它的类。只有他说那次判得对、不算误盖，才标成不是毛病。
  - 修它的做法照 SL-V3「不过」那条：判法改成一律出题，回到决定票重定，不是把开关关掉。
