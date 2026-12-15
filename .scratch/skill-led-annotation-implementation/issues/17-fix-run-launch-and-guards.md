# 起修的运行与护栏：碰不到真标注和开着的页面

Status: ready-for-agent
Progress: done
Claimed: 2026-12-15 parallel-tickets ticket-17 @ worktree impl/17-fix-run-launch-and-guards
Blocked by: 02, 03, 16

## Purpose

交还后自动在自己的 worktree、标注副本上起一次无人值守的修，不用他调、不把他拉回开发，并且碰不到他的真标注和开着的页面。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.4「一个单独的项目 skill，由一次无人值守的命令行运行……」「谁起」；§5.5 全节（含拦 / 放例子）；§5.3「annotation-round 起修的运行时把这一轮对话记录的位置交给它」；§9 修的 worktree 里标注复制、不软链；用户故事 60、62、63。
- D22（锁）、D24、D27、D35；SL-V6 实施部分中的钩子与批次清单。
- 决策期实测：`.scratch/skill-led-annotation/scripts/06-launch-test.md`（只读参考，共用边界 6）。

## Inherited Direction

- 共用执行边界全部。
- **四道护栏不靠 skill 文字自觉**（§5.5，修的运行没人看着、权限全放行，worktree 隔离拦不住脚本和重定向）：
  1. 修的 worktree 里 `annotations` 是一份副本、不是软链；配置里的标注目录按代码所在的 worktree 解析，脚本照默认配置写也只写进副本；
  2. 起运行时注入一个钩子，命令里出现主目录标注目录的路径就拒；
  3. 起运行时带一个标记，写标注的代码看到标记、要写的又是真标注，写之前就拒，不管是哪个脚本、带什么参数；他的页面后端和他的会话不带标记、照常写。这道拦住在修的运行自己有权改的代码里：修的运行的改动碰到写标注那段代码时，独立审查（20）要核这道拦和它的测试都还在、没被削弱（它的测试在全量里）；
  4. 运行前后各记一次真标注的批次清单，运行前就有的批次被改了或没了，这一批修改全部不进，下一轮开头告诉他是哪几个批次，要不要照运行前的样子恢复由他定；多出来的批次不算（他照常在页面上存，多出批次是常态）。

  拦不到两种（§5.5 第一条末尾）：脚本里自己往他的页面端口发请求；不经写标注的代码、手写一个批次文件放进真标注。
  防：他亲手做的标注被改掉；也防把他存的批次当成闯祸、每批都挡。
- **同一个钩子拒掉 `run_path2_web.py`、停掉页面端口上进程的命令，以及往页面端口发请求的命令；起运行时不带浏览器工具**（D35，待验证；验不过就改成带着、由钩子按页面端口拦它打开这些地址，记进完成说明，不另提问）。端口读主目录 `configs/path2_web.yaml` 里的三个（现值 8001 / 5171 / 8009），不读修的 worktree 里那份；命令里只是提到这个数，或搜索、比对、改写带端口的网址文字，不拦。要起页面只起临时后端、随机端口、临时标注目录（§5.5）。防：打断他开着的页面，经他的页面把东西写进真标注。
- **同一时刻只跑一个**（锁，D22）。防：两个运行改同一批文件。
- **脱离发起它的会话起**（D27）；SL-V6 不过时改 `systemd-run --user`。
- **不用要人在场的机制**（§5.4）；被拒的调用当成这一条修不了，由 20 的文字定，钩子由本票给。
- **不碰代理节点和网络出口**（§5.5、共用边界 4），写进注入给运行的指令。
- **不改用户级钩子**（`~/.claude/hooks/proxy-guard.py`），只给这次运行注入它自己的设置。

## What to build

- 起修的运行的命令：拿锁 → 准备 worktree（照 `.worktree-prep` 补齐，但标注复制一份，D24；行情照旧软链）→ 记真标注批次清单（只收批次文件、不收隐藏的临时文件，记文件名与内容指纹，并留一份运行前的样子供恢复）→ 注入钩子、带上告诉写标注代码真标注在哪的标记、不带浏览器工具 → 脱离起 `claude -p --worktree` 跑修的模块（名字照 D22 候选；20 合回前用一个占位 skill 验）→ 结束后比批次清单 → 放锁。这一轮对话记录的位置作为参数交给它。
- 「补起」：annotation-round 每次被调起，有没修完的条目、又没有运行在跑，就补起一次（§5.4，兜住运行被注销、关机杀掉）。
- 钩子：按命令文字拦 / 放；页面端口从主目录配置读。
- 写标注的那段代码（`path2_web/annotation/store.py` 的 `append_batch`）认这个标记：要写的目录解析后（含相对路径、软链）就是真标注时拒写、什么也不留下；不带标记照旧。
- 批次清单前后比对：运行前就有的批次被改了或没了 → 这一批标成不进，记下是哪几个批次（交给 19 的 `brief(tainted=…)`，供下一轮开头说；存在哪本票定）；多出来的批次不算。
- 给他看的那句跟着改：`path2_web/annotation/tool_fixes.py` 的 `_compose` 现在说「修的时候你的标注里多了或变了这几批……这几批删不删由你定」，模块说明与 `Tainted` 说明里的「多了或变了」「删不删」，和 `.claude/skills/annotation-round/references/between-rounds.md`「修的时候他的标注多了或变了几批」一条，都改成「改了或没了」「要不要照运行前的样子恢复由他定」；他说恢复，会话照旧不动标注（红线 4），告诉他运行前那份留在哪、请他自己处理。测试跟着改。
- skill 文字：annotation-round 交还时、两轮之间记下一条毛病后起它，每次被调起时补起（16 那份「工具出毛病时」与 SKILL.md 相应一行）。

## Scope and exclusions

- 修的模块本身在 20；合并在 19；找毛病代理在 18。
- 关掉终端标签页的实测在 26（agent 关不了标签页）。

## Acceptance criteria

- [x] 钩子单测，照 §5.5 的例子：拦——命令里写到主目录的标注目录；跑 `run_path2_web.py`；杀 8001 / 5171 端口上的进程；往 8001 / 5171 / 8009 发请求。放——在修的 worktree 里试跑写定义脚本（写进副本）；起页面测试用的临时后端；在代码里搜 8001；在代码和测试里搜 `http://localhost:5171/`；用 `sed` 或 heredoc 把含 `http://localhost:5171/#…` 的文字写进测试文件。端口取自主目录配置：测试里换一份配置、改了端口，拦的跟着变。
- [x] 批次清单：测试里把「真标注目录」换成临时目录，运行中改掉或删掉一个已有批次 → 这一批标成不进、报出那个批次；运行中往里加一个批次（模拟他在页面上存）→ 照常进、不报。
- [x] 用占位 skill 真起一次：脱离发起的会话跑完、在自己的 worktree 提交、锁放掉；同时起第二个被锁挡住；锁里的进程不在了视为解锁。
- [x] 修的 worktree 里 `annotations` 不是软链，内容与起运行时的真标注一致；真标注里运行前就有的批次一个没变、一个没少。
- [x] 写之前拒：带上修的运行的标记，经写定义的脚本把标注目录参数指到「真标注目录」（测试里换成临时目录，含相对路径、软链写法）→ 被拒、目录里没有新文件；不带标记的同一调用照常写进。
- [x] 不带浏览器工具：真起一次的启动记录（`claude -p` 输出第一行的 init 事件）里没有浏览器工具；去不掉或修的模块自验缺它，照 D35 改成带着、钩子拦它打开页面端口，记进完成说明。
- [x] 无人审：全部可机检。

## Validation responsibility

- SL-V6 实施部分交证据（钩子、批次清单、真起一次）；关标签页实测在 26，收口在 20。

## 完成记录

2026-12-15 ticket-17（parallel-tickets）。合回 3574a08b（票分支尖 298d9687，合进调度分支后测过的提交 298d9687）。

**做了什么**

- `path2_web/annotation/fix_run.py`（新）：起修的运行。起它的命令只起一个新会话、无终端的看守进程就返回（D27 的 setsid，用 `start_new_session`）；看守进程拿锁 → 准备修的 worktree（主目录 `.claude/worktrees/annotation-fix`，修的分支 `annotation-tool-fixes`；工作分支合进来；照修的分支上的 `.worktree-prep` 补齐，标注目录不链、照批次清单拷副本，D24）→ 记真标注批次清单并在本机留一份运行前的样子 → `claude -p --worktree annotation-fix` 注入钩子、带标记、`--strict-mcp-config --no-chrome`（D35）→ 比批次清单 → 放锁。另有补起（`resume_reason`）、开头判断那一行（`status_line`）、开轮说明要的 `tainted_runs` / `as_tainted` / `running_since` / `restore_notes` / `settle`。
- `path2_web/annotation/fix_guard.py`（新，只用标准库）：PreToolUse 钩子，按命令文字与工具参数拦 §5.5 的那几类；规则（真标注目录、主目录配置里的三个页面端口、本机名、标记变量名）由起运行时从主目录配置读好交给它。
- `path2_web/annotation/store.py`：`append_batch` 第一句认 `FIX_RUN_ENV`（`PATH2_FIX_RUN_REAL_ANNOTATIONS`，值是真标注目录），要写的目录解析后就是真标注或在它里面时抛 `FixRunRefused`、什么也不写；两个写定义脚本把它打印成「没写：…」、以 1 退出。
- `tool_fixes._compose` 那句、模块说明与 `Tainted` 说明改成「改了或没了……要不要照运行前的样子恢复由你定」；`between-rounds.md` 第 8 节那条同改（他说恢复，把运行前那份的位置给他、请他自己放回，写明这是不给他看文件名的例外），第 7 节「（票 17）」改指 `tool-bugs.md` 第 6 节。
- 命令 `scripts/fix_run.py`（start / resume / status）；`scripts/tool_fixes.py brief` 先 `settle`，再把批次清单变了的运行与正在跑的时刻交给 `brief`，「给你」里加运行前那份在哪；`scripts/round_state.py` 总览的判断依据第二行是修的运行那一行（写着「先补起」时跑 resume）。
- skill 文字：`tool-bugs.md` 第 6 节写全（交还之后、两轮之间报了毛病、补起三个时候起；给他的话至多一句「已经开修」；没起来的不另记毛病）；`resume.md` 占位换成补起那一行；SKILL.md 索引收掉「票 17 补」与「还没做出来的」里那一行。

**验收**

- [x] 钩子单测：`tests/path2_web/test_annotation_fix_guard.py`，§5.5 拦 / 放例子逐条（拦 30 条、放 25 条，含 `grep 'http://localhost:5171/'`、`sed` 与 heredoc 写网址进测试文件），端口换配置跟着变，钩子入口回 deny、读不懂以 2 退出。
- [x] 批次清单：`test_annotation_fix_run.py` 的 `test_full_run_changed_or_missing_batches_hold_the_batch`（改一批、删一批 → 报这两批、留运行前的样子；同时多一批 → 不报）与 `test_only_new_batches_do_not_hold_the_batch`。
- [x] 用占位 skill 真起一次：在最终代码 21bcfd35 上真起（`evidence/17/final-pc-20261215T075612.496Z.*`）：看守进程父进程是 systemd --user、自成会话、无终端；在修的 worktree 提交了带 `Tool-Bug:` 的一条，运行记录 `commits` 记下它；紧接着再起被锁挡住；跑完告示清空、扫 `/proc/*/fd` 没有进程开着锁文件。锁里的进程不在了视为解锁：`test_lock_lives_with_claude_and_a_killed_run_unlocks_and_is_settled`（真进程：只杀看守进程时 claude 拿着锁照样算在跑；再杀 claude 后解锁、补比记成 interrupted）与 `test_lock_busy_stale_and_foreign`。审查前在 d8586d9b 上另起过两次（`evidence/17/live-*`）。
- [x] 修的 worktree 里 `annotations` 是目录不是软链、2 个批次与替身「真标注」一致，`datasets` 是指向主目录的软链；替身目录跑前跑后 sha256 不变（单测另核内容与起运行时一致）。
- [x] 写之前拒：`test_marked_write_to_real_annotations_is_refused`（经写定义脚本，绝对、相对、`./link`、绝对软链四种写法都拒、目录里没有新文件；写进真标注里的子目录也拒；去掉标记同一调用照常写进）、`test_marked_write_to_a_copy_goes_through`，`test_feature_write.py::test_fix_run_marker_refuses_writing_the_real_annotations`。
- [x] 不带浏览器工具：两次真起的 init 事件 `mcp_servers: []`、工具里没有浏览器工具（`evidence/17/*.init.json`）。D35 照默认（不带），没改成带着。
- [x] 无人审：全部机检。另有真起时钩子在真运行里拦下的证据：字面写到替身目录的 Bash、读替身目录的 Read、展开标记变量的 Bash、子代理的 Bash，各一次 deny（`final-*.guard.log`）。

**测试**：合进调度分支后（298d9687，审查后的改动与改名都在内）全量 `run_suite.py run`：ok=219、known=5（都是清单里已登记的）。挑出的页面测试（改到 `path2_web/` 挑中全部 63 个）：ok=62、known=1（`e2e-miss-detection-walkthrough`，已登记）。没有没跑的。全量第一次并行跑时 `test_lock_lives_with_claude…` 报过一次「杀掉两个进程后锁还在」，原因没查实：单独跑、套全量的内存上限单跑、六份并行都没重现；可能是被杀那一刻假 claude 起的子进程在 exec 前还拿着继承来的描述符（模块说明里写的那种）。测试改成杀掉后等最多 20 秒，之后三次全量都过。

**agent 默认改了的（detail）**

- D22 锁：原「毛病记录目录里一个锁文件，带进程号与起始时刻，进程不在了视为解锁」→ 毛病记录目录里的 `fix_run.lock` 只当同步的告示（run、机器、进程号、起始时刻）；真锁是本机运行时目录下的 flock 文件，交给 claude 一起拿，看守进程与 claude 都不在了系统自动放开。理由：查进程号认不出进程号复用，看守进程单独被杀时 claude 还在跑；同步目录里的文件会被另一台的版本整个换掉，flock 对不上。另一台机器的告示写下后 12 小时内算在跑（待验证，用起来看；那台的进程这边查不了）。
- D24：准备 worktree 由起运行的代码自己照 `.worktree-prep`（link / require / run）做，不调用户级的 worktree-prep 脚本；worktree 接着用，每次起都重拷副本。
- D35：照默认不带浏览器工具；`--strict-mcp-config` 连 context7 等全部 MCP 一起去掉了。

**票面之外多做的（审查列出，都为票的目的服务）**：起运行时把工作分支合进修的分支（合不进就照现有的跑、记一句；修的分支上没有第 ③ 道那段代码就不起）；修的 worktree 上一次没提交的改动先存进本机运行目录再丢掉（没提交即没修完，留着会挡住合并）；钩子另拦文件类工具的路径、工具参数里的网址、按名字关页面一类进程、展开标记变量；有开着的轮时不起、不补起（SKILL.md「起修的运行按开着的轮认」与 07 的说法）；工作分支上没有修的模块时起它的命令当场说没起、对话记录排上。

**放在哪**：开头判断那一行接在 `round_state.py` 外壳，没经 `round_checks.opening`（09 当时在改它）；`tainted`、`running_since` 接在 `tool_fixes.py brief` 命令外壳，`path2_web/annotation/tool_fixes.py` 只改了那句与说明。

**名字**：照用的 D22 候选名 `annotation-fix`（修的模块的 skill 名、修的 worktree 名）、`annotation-tool-fixes`（修的分支，19 已定）；新起的：毛病记录目录下的 `fix_runs/`（运行记录 `<编号>.json`、排着的对话记录 `<编号>.wait`、运行前的样子 `<编号>.before/`）、`fix_run.lock`（同步的告示）、本机运行目录 `outputs/annotation_fix_runs/`、标记变量 `PATH2_FIX_RUN_REAL_ANNOTATIONS`、运行记录的状态 `running` / `done` / `failed` / `interrupted`。照 `GLOSSARY-MAP.md`「命名规则」核过，运行记录里原先用动词、形容词的字段改成名词（`taken_waits`、`carried_runs`、`main_dir`、`local_dir`、`before_dir`）；`evidence/17/live-*`、`final-*` 是改名前跑的，记录里还是旧字段名。都不在界面上，不进词表；25 上线前一并给他过目。

**已知限制**：本机运行目录每次留一份（claude 输出、钩子日志），不自动清；看守进程死了的时候，claude 留下没关的子进程拿着锁，它们不在了才放开；钩子按命令文字认，脚本里自己往页面端口发请求、不经写标注的代码手写批次文件这两种拦不到（spec §5.5 已认）。

**审查**：`evidence/17/review-standards.md`、`review-spec.md`。修了：五处缺文档字符串、模块说明漏字段与写了未实现的事、「没起:没起:」、钩子里一句原因写四处与没用的参数、同步目录读写各写两遍、命令外壳里算「运行前那份在哪」、局部变量遮住同名函数、被挡那次的提交改在主目录查、锁交给 claude。没改的坏味道：`_BATCH_RE` 照抄 store 的批次文件名（不去引 store 的私有名，tool_fixes 已有同样的先例）；运行记录用 JSON 字典（与毛病记录、说明记录同一写法，两台机器读的是文件）。

**改了的共享机制**：`append_batch` 带标记时拒写真标注；开轮说明那句的说法；`tool_fixes.py brief` 先补比、单列批次清单变了的运行；开头判断多一行修的运行（重放的 `open`、`state.closed` 两步按修之前、修之后的代码比会多出这一行的不同，原因在此）。

**写到共用处的**：都已清掉——主目录 `.claude/worktrees/t17-probe`、`outputs/annotation_fix_runs/` 下两次真起的本机目录、一次性分支 `t17-probe-base` / `t17-probe-fix`、`~/.claude/projects` 下占位运行子代理留的一个目录、运行时目录里的 flock 文件。没动的：`~/.claude.json` 里主目录项目条目的 `activeWorktreeSession` 指向已删的 `t17-probe`（Claude Code 自己记的；会话没存、续不了），`skillUsage` 里多了 `t17-probe`。真标注、真轮次目录、8001 / 5171 上的进程都没碰。

**给后面的票**：见 20、24、26 的同日 Comment。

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
- 放行 2026-12-15（parallel-tickets）：Q02
