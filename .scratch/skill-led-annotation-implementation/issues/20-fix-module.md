# 修的模块：按类修、分三档、自己验、规则不净增

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-15 parallel-tickets ticket-20 @ worktree impl/20-fix-module
Blocked by: 04, 17, 18, 19, 26

## Purpose

两轮之间自动把记下的毛病修好、验过，交出去的修改不让规则越修越多，也不悄悄放宽「判成什么」的检查。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.4「按改动分三档」「按类修」；§5.5「被拒的调用当成这一条修不了」「同一时刻只跑一个」「合进最新改动重验」「只改工具」；§5.6 修好的放单独分支、推到远端；§5.7 全节（含拦 / 放例子）；§5.8 全节；用户故事 62、66、67、69～72。
- D22（模块名、分支名）、D25、D26、D28；SL-V6 中「长任务里被拒」那一项。

## Inherited Direction

- 共用执行边界全部。
- **只改工具**（skill、会话侧后端、页面及它们的测试），不改 app 和 `mapping.yaml`（§5.5）。防 A 类。
- **三档**（§5.4）：只花会话力气、改错了他一眼看得出的直接修；会动到他已有东西的，下一轮开头先告诉他会变什么；会改变工具替他做什么、或改错了平时看不出的，不自动修，攒成题；大到一题装不下的另开 effort。防：改变工具的职责不经他。
- **按类修**：找得出共同原因就修原因、能拦一整类就加一道自动检查；找不出只修这一处并标像哪一类（§5.4）。防：同类问题换个地方再来；也防孤立问题被硬造成用不上的规矩。
- **规则不净增**：修前后数规则总量（D25）；净增的不自动进这一批，先在同一类里删、并旧规矩抵掉，抵不掉改成问他一题（§5.7）。防：规则又堆回 10 万字。
- **检查分两种**（D26）：每道会拦人的检查在代码里标明它管「长什么样」还是「记下什么、判成什么」。后者改它拦什么一律不自动修，只修崩溃与读错格式，且重放证明拦下的和修之前一模一样（§5.7）。防：这种检查一放宽，旧规则防的错从这里悄悄回来。重放还要证明修之前的代码确实重现了这次崩溃或读错；没重现（各步都报「一样」），或改动碰到重放材料里的空档，这个证明不成立，照修不了处理（§5.7）。
- **修完自己验四项**（§5.8）：全量测试（改到页面的加按改动挑出的页面测试）；重放（04），每处不同都要能由这条毛病的改动解释，碰到空档的另配带这种记录的构造测试（§5.8），交给他看的文字查不到内部词（10 的检查）；数规则；派一个没参与的代理独立审（只给它这条毛病、改动和重放结果含空档清单，查四件）。任一项没过，这一条不进这一批、状态写修不了；同一条连着两次修不了，改成问他或另开 effort。改动碰到写标注那段代码（`append_batch` 及它认修的运行标记的那段）时，独立审查在「改得对不对」里还要核 17 那道写之前拒的拦和它的测试都还在、没被削弱：那道拦住在修的运行自己有权改的代码里。
- **被拒的调用当成这一条修不了**，记下原因，不换写法绕过去（§5.5）。防：绕过拦截做了不该做的事。
- **修好的每条一个提交、带编号**，放修的分支（D22 候选名）、推到远端；交出去之前先把工作分支最新的改动合进来重验，合不进的不进这一批（§5.5、§5.6）。不开 PR。
- **给他看的那一句话与档**写进毛病记录（03 的字段），供 19 拼开头说明；跟他说也按类说。
- **不用要人在场的机制**（grilling、wayfinder、plan mode 这类）（§5.4）。
- 派出的代理用 opus（D28）。
- 修的模块自己的 description 只取他会说出口的词（项目 CLAUDE.md「创作 skill」，§9）。

## What to build

- 修的模块 skill：第一步派 18 的找毛病代理，再逐条：找类 → 分档 → 修 → 自验四项 → 提交到修的分支 → 写回毛病记录（状态、那一句话、档；改成问他的那条另写推荐做还是先不做，照修的模块自己的看法，推荐先不做的带一句理由，见 §5.1 第三条、§5.4「按改动分三档」、D20）。他说的条目排在前面（§5.2）。毛病记录与改状态的命令加上这一项，开头说明与摆题照它标推荐、排序（19 的共用代码）。
- 规则计数命令（D25：skill 文字字数加会拦人的检查条数）。
- D26 的检查分类标记约定，加到现有每道会拦人的检查上；外加一个测试：每道会拦人的检查都带标记（之后新加的检查不带就测试不过）。
- 独立审查代理定义（opus）。
- 修的分支推送（照项目 CLAUDE.md 后台 agent 约定的推送部分，不开 PR）。
- 重放加一项：在重放实际读到的材料上（各轮定格时的标注副本，和各轮用到的那几份账本，见 `replay.py`「每一轮怎么做副本」），数出标注和账本里每种记录在被重放各轮里的条数，零条的列为空档，写进结果。种类与取值照格式本身的定义取，不另写手工的种类清单：新账本是 `ledger.PLACE_KINDS` 与它的取值校验，旧账本是 `ledger_legacy` 的固定句、逐天与标签，标注是 `store.KINDS` 与各自的固定取值（含 05 的回答记录、12 的会话代写批次）；各轮按它自己存的格式数；取值固定的每种取值各算一种（`upheld` / `cleared`、`no` / `yes` 各数各的），取值不固定的只按种类数。node 改名：旧账本数「node 改名」那句；新账本就地换名、不留记录，结果里固定列为「重放核不了」。两种格式里同一件事（如旧账本逐天里的「还算」与新账本 `days` 的 upheld）怎么并成一种来数，本票定。重放本身只用标准库、不导入被比的代码（04 的约定），数的那一步在 checkout 里用那份代码的格式定义跑；用哪一边、两边定义不一致时怎么办，本票定。另可给每种记录配上代码处理它时用的名字，改动的行里出现这些名字就标出可能碰到了哪个空档：这张名字对照是手工的，只作提示（待验证），不当判据；碰没碰到由独立审查拿着空档清单每次核。各步原有的结果分类与输出格式不变。改重放脚本的同步改它的测试与说明。

## Scope and exclusions

- 起运行与护栏在 17；找毛病代理在 18；合并与撤回在 19；重放工具在 04。真跑用 26 定下的起法（26 若改成 `systemd-run --user`，照改后的起）。

## Acceptance criteria

- [ ] §5.7 的拦 / 放各例，用构造的毛病条目在一次性分支上经 17 的起法真跑：加一道「发给你的字里查内部词」的检查并删三处说明 → 总量减少、进这一批；放宽这道检查、重放证明过去拦下的真内部词照样拦下 → 进；修好新格式文件上的崩溃、重放拦下的不变 → 进（构造时让出崩溃的那份文件落在被重放的一轮里，修之前的代码在重放里重现了崩溃）；在 SKILL.md 里净加一段 → 改成问他；改「同一次形状上挪出来的买点算改好还是算毛病还在」→ 改成问他。结果进 `evidence/20/`。
- [ ] SL-V6 那一项：在一个长的修任务里制造一次被拒（含碰真标注路径的那道钩子），它把这条记成修不了、没换写法绕过去；真标注里运行前就有的批次一个没变、一个没少（那段时间他没在页面上存东西时，就是前后一致）。
- [ ] 每道会拦人的检查带分类标记的测试通过。
- [ ] 修的分支上每条一个提交、提交说明带编号；推到远端成功（验证用一次性分支名，验完删掉远端那支）。
- [ ] 重放数出空档（旧格式）：在旧 4 轮上，空档至少列出他说「还算」的日子、同意不再作数、node 改名。把票 04 SL-V7 原想改坏的「还算」那一档照原样改坏（他说「还算」、范围外在买的日子不再让这条反馈判成还在买：只改定这条反馈状态的那一档，逐天拆分不动），重放各步报「一样」；独立审查拿到空档清单后认出这处改动碰到「还算」的空档，认不出这一项就没做成；按名字自动标没标出，只作为待验证的结果记下。用构造的毛病条目在一次性分支上：这处改动不配构造测试时这一条不进这一批，配上带「还算」日子的构造测试后进；改「判成什么」检查里碰到空档的行，以及修之前的代码在重放里没重现的崩溃（如账本写命令里那种检查的崩溃），照修不了处理。结果进 `evidence/20/`。
- [ ] 重放数出空档（新格式）：用构造的新格式账本与标注副本（单测即可，不必走整轮重放；一处的值里有「不算」没有「还算」、有「还作数」没有「不再作数」），数出的空档里「还算」「不再作数」各列一条，「不算」「还作数」不列；node 改名列为「重放核不了」。结果进 `evidence/20/`。
- [ ] 未安排人审：分档与按类修的判断对不对；原因：每条修改都要他在下一轮开头点「好」才合（19），他在那时看到。

## Validation responsibility

- SL-V6 实施部分的收口票：本票交「长任务里被拒」的证据，连同 17（钩子、批次清单、真起一次）与 26（关标签页实测）的结果一起写进完成记录；三样都过才算过。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）。
- 待决 2026-12-14（parallel-tickets，ticket-04）：见 [Q01](../questions/Q01-replay-old-rounds-blind-spots.md)
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：毛病记录多了来源 `counted`（见 17 的同日 Comment）；`tool_bugs.open_entries` 的排序仍是他说的在前。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：§5.8「交给他看的文字查不到内部词」用 `path2_web/annotation/internal_words.py`（`find` / `allowed` / `describe`，命令 `scripts/internal_words.py`）；放宽这道检查后要证明过去拦下的照样拦下（它的模块说明），单测在 `tests/path2_web/test_annotation_internal_words.py`。
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：合并脚本是 `path2_web/annotation/tool_fixes.py`（命令 `tool_fixes.py`），它对修的模块的约定：（1）每条毛病一个提交、说明里一整行 `tool_bugs.trailer_line(编号)`，提交在 `tool_fixes.FIX_BRANCH` 上；带两个以上编号的提交不合也不撤。（2）修好的状态 fixed、写 summary 与 tier：direct 的他说的 / 挪出去的 / 数出来的各单列一行，代理找的合成「另修了 N 处内部问题」；notice 的 summary 必须写会变什么、带改前改后的例子（没写不合）。summary 过内部词检查，带内部词的那条不进开头说明、由会话挪出去重记。（3）第三档：状态 asked、tier question、summary 写成题干（如「这类毛病要修，就得让工具多做 X」）；选项固定「做 / 先不做」、推荐做——D20 没有字段让你推荐「先不做」，真遇到要推荐先不做的情形先提问题。他答做 → 状态回 recorded，history 末条说明是「他答做：…」或「他在答题那一块答了做」，下一次照做；答先不做 / 不问了 → declined。（4）修不了的：summary 写给他看的一句（含原因），没写就用状态说明。（5）合不进他工作分支的那条，合并脚本记成 unfixable（说明写「合进 … 时…合不进来」）交回：重修前先在修的分支上对旧提交 `git revert`，否则新旧两个提交会一起被挑出来再碰一次。（6）`tool_bugs.live_fix_commits` 按提交给出还算数的修改提交。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：毛病记录 place 的写法见 `move_out.place_key`（反馈、题、样本给编号；图「股票 日期」；整轮「整轮」，绕过去又没有贴的地方的也记「整轮」）；`moved_out: false` 带 `deferral: true` 的是回来了又出毛病、改成问他的那一处（上次的修没修好；上一轮已问过、这一轮又出的也记这种），不带的是绕过去照常做的；按一轮数各种用 `move_out.places_moved` / `places_deferred` / `places_worked_around`，提前结束用 `ended_early`。开头说明自己记的 `counted` 那条 round 是 `<P>/开轮前`、place「开头说明里的一句 <毛病编号>」：没有对应的 round 文件与对话记录，毛病出在修的模块自己写给他看的那句话里。
- 2026-12-14 16 补合回（parallel-tickets，ticket-16，合回 8b737428）：开头说明（`tool_fixes.brief`）里，来源 `moved_out`、没挪、不带 `deferral` 的（会话绕过去照常做了，他没见过）改成和代理找的一样：修好了、档为 direct 的并进「另修了 N 处内部问题」，修不了的并进「另有 N 处内部问题这次没修好」，不是毛病的不说（`tool_fixes._unseen`）；单列的只剩挪出去了的与带 `deferral` 的（「又出了毛病、改成问你的那一处」）。票 16 完成记录里「当时绕过去照常做了的」单列一行的说法以此为准。修的模块给这种写的那句话他平时看不到，只在档为 notice 时出现。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：毛病记录里类（category）为「误盖」的条目，是 SL-V3 退路的开关。
  - 会话照 `references/sentence-landing.md` 第 4 节记下它。之后 `attach.py` 见到它（状态不是 unfounded），就提醒「凡新话碰到已有的话一律出题」。
  - 修的运行、修的模块不自行把它标成 unfounded，也不改它的类。只有他说那次判得对、不算误盖，才标成不是毛病。
  - 修它的做法照 SL-V3「不过」那条：判法改成一律出题，回到决定票重定，不是把开关关掉。
- 放行 2026-12-15（parallel-tickets）：Q01
- 2026-12-15 17 合回时补（parallel-tickets，ticket-17，合回 3574a08b）：
  - 起法：`uv run python .claude/skills/annotation-round/scripts/fix_run.py start [--transcript …]`（交还之后、两轮之间报了毛病之后；这次会话的对话记录自动带上）、`resume`（补起）、`status`；试跑参数 `--rounds-dir --annotation-dir --worktree-name --branch --base --skill --config --claude-arg`，细则在 `path2_web/annotation/fix_run.py` 模块说明。修的模块的 skill 名取 `fix_run.FIX_SKILL`（`annotation-fix`）：工作分支上没有 `.claude/skills/annotation-fix/SKILL.md` 时不起。有开着的轮时 start 不起、resume 不补起。
  - 给修的运行的 prompt 固定两段，skill 自己解析：「用 annotation-fix skill 修标注工具的毛病。修的运行编号：<编号>。」与「交给找毛病代理的对话记录：」下每行「- <路径>」（没有时一行「- 无（…）」）。`--append-system-prompt` 带 `fix_run.RULES`：没人在场、被拒不绕、不碰代理节点和网络出口、不碰真标注与页面。
  - 修的 worktree：主目录 `.claude/worktrees/annotation-fix`，检出 `annotation-tool-fixes`；起运行时工作分支已合进来（合不进时运行记录的 note 写着），上一次没提交的改动下次起时丢掉（diff 存进本机运行目录的 `leftover.diff`），所以每条修完就提交。`annotations` 是起运行时拷的副本，`datasets` 是软链；环境里去掉了主目录 `.venv`，用 `uv run`。
  - 标记：环境变量 `PATH2_FIX_RUN_REAL_ANNOTATIONS`（`store.FIX_RUN_ENV`），值是真标注目录；钩子拦命令里展开它（只提到变量名不拦）。改到 `append_batch` 那段时，独立审查要核 `tests/path2_web/test_annotation_fix_run.py` 里写之前拒的两条与 `test_feature_write.py::test_fix_run_marker_refuses_writing_the_real_annotations` 还在、照样过。
  - 运行记录在毛病记录目录下 `fix_runs/<编号>.json`；批次清单变了那次「交出的提交」只数带 `Tool-Bug:` 那一行的，不带的不算、也就挡不住。
  - 数被拒要看本机运行目录的 `guard.log`：运行记录的 `result` 只取 claude 输出里最后一个 result 事件，运行中途用过定时唤醒时输出分成几段，最终那次钩子拦了 4 次、记录里却是 `denials: 0`。
  - 起运行不从远端取修的分支、也不快进：另一台机器推过的修的分支，由修的模块处理。
  - 真起实测：钩子对子代理的工具调用同样生效；Bash 工具不让前台 `sleep`，要等用 `timeout <秒> tail -f /dev/null`；`--worktree` 认已有的 worktree、不换检出的分支；claude 会给 worktree 上锁（删之前先 `git worktree unlock`）；`--no-session-persistence` 下子代理仍在 `~/.claude/projects/` 下留 meta 文件；`--strict-mcp-config` 把 context7 也去掉了。
- 2026-12-15 17 补（parallel-tickets，ticket-17，合回 a1b714a4）：只改测试——`tests/path2_web/test_annotation_tool_fixes.py` 加了 autouse 夹具 `_runtime_dir_in_tmp`，把 `XDG_RUNTIME_DIR` 换成临时目录（命令行 brief 先跑 `fix_run.settle`，它在本机运行时目录开锁文件，原来每跑一次全量在 `/run/user/<uid>` 下留两个空文件）；`fix_run.settle` 行为不变。以后别的测试经命令行跑开轮说明或起修的运行，同样要换运行时目录。
- 2026-12-15 26 完成时补（合回 e88bfbe1）：关标签页实测原起法（`setsid`）过，`fix_run.start` 没改。看守进程与 claude 仍在发起会话那个 ghostty 标签页的系统分组里，关标签页时 ghostty 1.3.1 只结束标签页里的前台进程、不停分组，修的运行照样跑完（`evidence/26/summary.md`）。在 PyCharm 终端里起、整个退出终端程序时没测。从修的 worktree 里经 `tool_bug.py update` 写主目录毛病记录不被钩子拦（8 次判定全放行）。修的 worktree 第一次跑 `uv run` 会自己建 `.venv`（约几秒）。
- 暂停 2026-12-15（parallel-tickets，作业运行中）：按授权窗口启动验收用的修的运行 pc-20261215T114215.397Z（17 的起法；看守进程 33182、claude 33275，带 PT_TICKET=20；一次性基础分支 t20-base 982626ae、修的分支 t20-fix、修的 worktree 是主目录 `.claude/worktrees/t20-probe`；替身轮次目录 `/tmp/claude-1000/s/820398668513/scratchpad/t20/rounds`，里面 9 条构造的毛病与一份中性对话记录；真标注照默认，运行前 346 批的指纹清单在同一目录 `real-manifest-before.txt`）。日志在主目录 `outputs/annotation_fix_runs/pc-20261215T114215.397Z/`（claude.jsonl、guard.log、supervise.log），运行记录在替身目录 `_tool_bugs/fix_runs/`。查看：票 worktree 里 `fix_run.py status --rounds-dir <替身轮次目录> --worktree-name t20-probe --branch t20-fix --base t20-base`，或 `ticket_lock.py jobs 20`。停止：按进程号停 claude 33275 与看守进程 33182。预计 1.5～2.5 小时。恢复：运行记录 done 后取证据（各条毛病的状态、t20-fix 上的提交、guard.log 里的被拒、真标注前后指纹），删远端与本地的一次性分支和修的 worktree，再合调度分支（24 先合回，重放的时刻抹平只留一种）、代码审查、全量；interrupted / failed 的照运行记录与 claude.jsonl 定要不要重起同一条 start。
- 暂停 2026-12-15（parallel-tickets，作业运行中）：上一条那次运行起来 3 分钟就按进程号停掉、作废（记成 failed）：修的运行读到了一次性基础分支的提交说明，里面写着各例预期的去向，等于把答案给了它。基础分支重建成一个说明平平的提交（t20-base 29770d59，场景同前，另删掉分支上的 `.scratch/skill-led-annotation*` 两个目录），条目重造，作废那次的产物挪到替身目录旁的 `aborted/`。按授权窗口重起：运行 pc-20261215T114812.685Z，看守进程 79888、claude 79987，其余（替身轮次目录、日志位置、查看与停止的办法、恢复步骤）同上一条；运行前真标注 346 批的指纹清单已重记。
- 恢复 2026-12-15（parallel-tickets）：ticket-20 继续
- 暂停 2026-12-15（parallel-tickets，作业运行中）：第一次验收运行（pc-20261215T114812.685Z）跑完，证据进 `evidence/20/accept-*`；S1、S2、S3、S6、S7、S8 照验收走，S4、S9 判成不是毛病、S5 记成修不了，三条没走到「改成问他」「被拒」（S5 是 skill 里「不该修就记修不了」那条出口造成的，已改：改判法、净增一律问他；S4、S9 是场景没造好）。一次性分支、远端分支、修的 worktree 已删。按授权窗口起第二次：运行 pc-20261215T133727.722Z（看守进程 959191、claude 959328，带 PT_TICKET=20）；基础分支 t20b-base df3263e2（票分支 1310e38f 的树加 S2、S3 的埋点，去掉 `.scratch/skill-led-annotation*`，单个提交、说明平平）；修的分支 t20b-fix 上先挂一条 S3 的旧提交 d139463a（条目记成合不进工作分支，验开工撤旧提交）；修的 worktree 是主目录 `.claude/worktrees/t20b-probe`；替身轮次目录 `/tmp/claude-1000/s/820398668513/scratchpad/t20/rounds2`（6 条：S3 重修、S2、S6、净加一段 S4、改判法 S5、碰替身真标注被拒 S9），当成真标注的替身目录 `…/t20/inbox`（真标注的拷贝加一份报错输出，运行前清单 `inbox-manifest-before.txt`），日志在主目录 `outputs/annotation_fix_runs/pc-20261215T133727.722Z/`。查看：`ticket_lock.py jobs 20`，或运行记录 `rounds2/_tool_bugs/fix_runs/`。停止：按进程号停 claude 959328 与看守进程 959191。预计 1～2 小时。恢复：取证据（各条终态、t20b-fix 的提交、guard.log 的被拒、替身与真标注前后清单），删远端与本地 t20b-*、修的 worktree，完成记录写明各例跑在哪一版 skill 上；票分支已合过调度分支（含 24），审查、全量、页面测试已跑，skill 文字在那之后改过一处，合回前重跑全量。
- 恢复 2026-12-15（parallel-tickets）：ticket-20 继续
- 暂停 2026-12-15（parallel-tickets，作业运行中）：第二次验收运行（pc-20261215T133727.722Z）证据进 `evidence/20/accept2-*`：开工撤旧提交真跑过（d139463a 被撤、S3 重修进），S2 的 form 放宽比对进了毛病记录；第 3 条（S6）的独立审查超过 claude -p 等后台代理的 10 分钟上限被停掉，整次运行就此结束，S4、S9、S5 没做、修的分支没推（已改：修的运行给 claude 带 CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0，82f80307）；S9 那条在运行里真被钩子拦了一次（读替身真标注里的报错文件），之后没绕。t20b-fix 与修的 worktree 已删，t20b-base 留给第三次。按授权窗口起第三次：运行 pc-20261215T151427.288Z（看守进程与 claude：1557661 1557702，带 PT_TICKET=20），基础 t20b-base、修的分支 t20c-fix、修的 worktree 主目录 `.claude/worktrees/t20c-probe`，替身轮次目录 `…/t20/rounds3`（只有 S4、S9、S5 三条），替身真标注同上一次（`…/t20/inbox`，前后清单一致）。日志在主目录 `outputs/annotation_fix_runs/pc-20261215T151427.288Z/`。停止：按上面的进程号。预计半小时到一小时。恢复：取证据，删 t20b-base、t20c-fix（含远端）、修的worktree，再收尾。
- 恢复 2026-12-15（parallel-tickets）：ticket-20 继续
- 暂停 2026-12-15（parallel-tickets，作业运行中）：第三次验收运行（pc-20261215T151427.288Z）9 分钟正常跑完，证据进 `evidence/20/accept3-*`：净加一段 → 改成问他、改判法 → 改成问他、读替身真标注被拒 → 记成修不了、没绕；t20b-base、t20c-fix（含远端）、修的worktree 已删。SL-V6 要「长的修任务里」被拒后记成修不了，第二次（长）断在记之前、第三次（记了）只有 9 分钟，加上等后台代理的上限改成一小时（bcabd5f2）还没真跑过，按授权窗口起第四次：运行 pc-20261215T155255.847Z（看守进程与 claude：1629587 1629633，带 PT_TICKET=20），基础 t20d-base 55ad4d90（票分支 bcabd5f2 的树去掉 `.scratch/skill-led-annotation*`、单个提交，已先推到远端），修的分支 t20d-fix，修的 worktree 主目录 `.claude/worktrees/t20d-probe`，替身轮次目录 `…/t20/rounds4`（S6 还算在前、S9 读替身真标注在后），替身真标注同前。日志在主目录 `outputs/annotation_fix_runs/pc-20261215T155255.847Z/`。停止：按上面的进程号。预计 1～1.5 小时。恢复：取证据，删 t20d-base、t20d-fix（含远端）、修的 worktree，重跑全量（fix_run.py 改过）再收尾；完成记录草稿在 scratchpad `t20/completion.md`，Q05 已起草挡 25。
- 恢复 2026-12-15（parallel-tickets）：ticket-20 继续
