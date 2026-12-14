# 毛病记录：记下工具的毛病，原话逐字找得到才记

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-03 @ worktree impl/03-tool-bug-record
Blocked by: none

## Purpose

给「工具出毛病不让标注停下」打底：所有 pattern 共用一份毛病记录，两台机器都看得到；记进去的每条找得到他的原话或报错，annotation-round 和修的模块都经脚本读写。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.2 全节（含凭据关与拦 / 放例子）；§5.3（谁写哪种）；§5.6「已生效不存在记录里」；§5.4 三档（记录里要存档）；Testing Decisions 接缝 5。
- D11、D20、D22（提交说明带毛病编号的约定）。

## Inherited Direction

- 共用执行边界全部。
- **放在随 Syncthing 同步、不进 git 的轮次目录里**（D20），两台都读得到。防：一台写出另一台看不到。
- **一律经脚本写，只有一份**：毛病记录在主目录的轮次目录里；脚本从任何 worktree 调用（修的运行就在自己的 worktree 里，直接改主目录的文件会被拦，§5.2）都写主目录那一份，不写 worktree 自己的 `outputs/`。
- **「已生效」不存进记录**，每台机器按自己的工作分支里有没有那条修改的提交来认。防：pc 上合了，upc 读到同步过来的「已生效」却还在跑旧版。
- **他说的照字面记、不过凭据关**；找毛病代理写的必须过凭据关：原话在对话记录里逐字找得到才记（§5.2）。防：凭空反思出泛泛的建议、修一次加一条规则。
- **逐字找原话做成一个共用函数**：12 的出处核对（规则二）也用它。只在写入当时查（D11：cc 定期清理旧对话记录）。

## What to build

- 毛病记录的位置与格式（D20）：一条一个文件；字段照 §5.2（哪一轮哪一步、原话或报错、这一处挪出去没有、让他多花了什么、像哪一类、现在到哪了），另含给他看的一句话与档（§5.4 三档，修的模块写，19 拼下一轮开头的说明用）。状态只取 §5.2 列的几种。
- 命令行：
  - annotation-round 记两种：他说的；挪出去的（带为什么挪）；
  - 找毛病代理记一种：带原话在对话记录里的位置，过凭据关；
  - 修的模块改状态、写那一句话与档；
  - 读：列出没修完的、某条详情、按状态筛。
- 写入先写临时名再改名；两台同时各写一条不会写坏（§0 两台机器）。
- 逐字找原话：在一份 cc 对话记录里找一段原话，报找到的位置；找不到、转述走样都报不过。
- 「已生效」怎么认：给一条毛病编号，看某分支里有没有带这个编号的提交（D22 的提交说明约定）。

## Scope and exclusions

- 不做修的运行、找毛病代理、合并（17～20），不写 annotation-round 何时记（16）。

## Acceptance criteria

- [x] 临时轮次目录上：三种来源各记一条，读出字段齐全；他说的不查原话也能记。
- [x] 代理写的：引一句对话记录里没有的原话被拒；改一个字被拒；逐字的通过（§5.2 的拦 / 放例子各一条测试）。
- [x] 逐字查找用一份留存对话记录的节选做夹具（不超过 1 MB，只留需要的几段），测找得到 / 找不到 / 转述走样（接缝 5）。
- [x] 状态只能按 §5.2 的取值改；写坏的文件（半截、格式错）读的时候报出来，不让整份记录读不出。
- [x] 临时 git 仓库里：带编号的提交在分支上时认成生效，反向提交撤掉后认成不生效。
- [x] 临时 git 仓库加一个链接 worktree：从 worktree 里调用写入命令，写进的是主目录那份毛病记录，worktree 自己的 `outputs/` 下没有新文件。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无收口；为 SL-V8（18）、SL-V6（17、20）打前提。

## 完成记录

- 合回：5f390218（`--no-ff` 合进 `annotation-path2`，票分支尖 d0de8e2f）。测试过的提交 d643d10f（已含合回前的调度分支，合回时调度分支没再前进）。
- 证据：`.scratch/skill-led-annotation-implementation/evidence/03/`——`tests.md`（验收项与测试的对应、全量与页面测试结果）、`review-standards.md`、`review-spec.md`（code-review 两份独立审查原文）。

### 做了什么

- `path2_web/annotation/verbatim.py`：逐字找原话的共用函数 `check_quote(对话记录们, 引文, scope)`，报找到的位置（对话记录、会话编号、行号、uuid、时刻、那一行里哪部分字）。原话只在他自己打的字里找（他发的消息、会话正忙时他打的排队消息、选择题里他自己打的字）；报错只在工具输出里找。去掉空白后逐字比。
- `path2_web/annotation/tool_bugs.py`：毛病记录。主目录 `outputs/annotation_rounds/_tool_bugs/` 下一条一个 `<编号>.bug`（JSON）；三种来源各一个写入函数（他说的不核原话；挪出去的带那一处与为什么挪；找毛病代理的过凭据关、缺「多花了什么」也拒，原因一起报、一条不写）；改状态追加历史；读时坏文件、冲突副本逐个报出；`effective_ids` 按分支上带 `Tool-Bug: <编号>` 整行、没被 `git revert` 撤掉的提交认生效；`main_checkout` 问 git 找主目录，从任何 worktree 调用都写主目录那一份。
- `.claude/skills/annotation-round/scripts/tool_bug.py`：命令行外壳，子命令 `said`、`moved`、`spotted`、`update`、`list`、`show`、`effective`、`find-quote`。
- `round_state.py` 的总览、`round_checks.py` 找改名前各轮的那一处，跳过毛病记录目录。
- `.test-suite-e2e`：`e2e-annotate-rally-random` 改成单独跑（见下「测试」）。

### 验收

全部可机检，对应的测试见 `evidence/03/tests.md`；`test_annotation_verbatim.py`、`test_annotation_tool_bugs.py` 共 49 条通过。
- [x] 临时轮次目录上三种来源各记一条、字段齐全；他说的不查原话也能记。
- [x] 代理写的：引对话记录里没有的原话被拒、改一个字被拒、逐字的通过（§5.2 拦 / 放例子各一条）。
- [x] 逐字查找用留存对话记录的节选做夹具（31.7 KB + 8.8 KB），测找得到 / 找不到 / 转述走样。
- [x] 状态只能按取值改；写坏的文件（半截、格式错、格式版本更新、冲突副本）读时逐个报出，其余照读。
- [x] 临时 git 仓库：带编号的提交在分支上认成生效，反向提交撤掉后认成不生效（另测了撤回再撤回、挑一条、整支合进）。
- [x] 临时 git 仓库加链接 worktree：从 worktree 调用写入命令，写进主目录那份，worktree 自己没有 `outputs/`。
- [x] 无人审。

### 测试

- 全量（d643d10f）：退出码 0，`collected=2625 ran=2625 complete=true`，`final: known=5 ok=203`；5 条 known 都是清单里早登记的。
- 按改动挑出的页面测试（d643d10f，改到 `path2_web/` 挑中全部 56 个单元）：`final: known=1 ok=55`，known 是清单里已登记的 `e2e-miss-detection-walkthrough`（缺共用数据）。
- 合回前更早的一遍页面测试（提交 6d429134）里，`e2e-annotate-rally-random` 并行时一例数值不符（「random 图窗不超过 250 根」读到 322，不是超时），单独重跑通过（`conflict?`）。原因没查明；照 test-suite「清单跟着结果调整」给它加了 `serial`。本票没改页面与接口路由。
- 没有未跑的测试。

### 改了的共享机制（核对过未开始的 12、16、17、18、19、20，没有条文因此变假）

- `path2_web/annotation/round_checks.py`、`.claude/skills/annotation-round/scripts/round_state.py`、`.test-suite-e2e`：共用边界第 14 条没把它们列给 03。前两处只多跳过一个目录名，`round_checks.py` 列给了 07、08、09、15、16、21，那几张票开工时合并即可。
- 还没更新代码的那台机器读到毛病记录目录：总览会多一行「各轮目录里有 _tool_bugs……pattern 改过名?」，下面不列文件（扩展名不是 .json），开头判断的结论不受影响。
- 真主目录的 `outputs/annotation_rounds/` 本票没写过：合回前仍只有 `new_step`、`.stfolder`。

### 给后续票的登记（本票不改 skill 文字）

- 16（annotation-round 记两种）：`tool_bug.py said --round --step --quote…`；`tool_bug.py moved --round --step --place <那一处的键> --reason <为什么挪> (--quote|--error)…`。`place` 是调用方定的稳定键，第二次被挪出去按 `list --place` 认。
- 18（找毛病代理）：`tool_bug.py spotted --round --step --transcript <对话记录>… (--quote|--error)… --cost …`；拒写打印「没记：」加每条原因、退出码 1；先试可用 `find-quote`。
- 20（修的模块）：`list --open` 取没修完的；`update <编号> --status … [--note] [--summary] [--tier] [--category]`；提交说明里放 `tool_bugs.trailer_line(编号)` 生成的整行 `Tool-Bug: <编号>`；`tool_bugs.unfixable_streak` 数连着几次修不了。
- 19（合并与撤回）：`tool_bugs.effective_ids(主目录, 分支)` 或 `tool_bug.py effective <编号>`；撤回用 `git revert <修它的那个提交>`（默认说明里的「This reverts commit <完整提交号>」是认法的依据）。
- 17（批次清单变了的那一批）：记录格式里没有不属于单条毛病的位置。可行的写法：把这一批的条目各改成 `unfixable`、`--note` 写明是哪几个批次；或 17 在毛病记录目录里另放自己的文件（读记录时不认 `.bug` 以外的文件）。由 17 定。
- 12（规则二）：对话记录这一半用 `verbatim.check_quote`；标注里的字要同一尺度时两边先过 `verbatim.squeeze` 再比。

### 新起的名字（25 上线前给用户过目；都只在记录文件与命令里，不上界面）

目录 `_tool_bugs`、扩展名 `.bug`；来源 `said` / `moved_out` / `spotted`；状态 `recorded` / `fixed` / `declined` / `asked` / `unfixable` / `unfounded`；档 `direct` / `notice` / `question`；提交说明行 `Tool-Bug: <编号>`；编号 `<机器名>-<UTC 时刻到毫秒>`；命令 `tool_bug.py`。

### cc 定的默认（D20 的格式是接口，别的票读写它；其余 detail，都待验证 · 检查，18 的 SL-V8 会在真对话记录上用到凭据关）

- 记录格式：见 `tool_bugs.py` 模块说明的字段表，带 `schema: 1`，格式版本比代码新时读者报错不读错。
- 哪些字算他的原话：他发的消息（origin 为 human）、排队消息、选择题里他自己打的字（不等于任何选项标签的答案与附的 notes）。不算：注入、队友消息、任务通知、压缩摘要、会话的话、工具输出、他点选的选项标签。
- 比较时去掉全部空白，标点、全半角、大小写不放宽。
- 去掉空白后不到 4 个字、又不是整段的引文不认（防「的」「干啥」这种到处都有的字充当出处）。Spec 审查指出这条没被要求；保留，理由同上，代理多引几个字即可。
- 没修完 = `recorded`，加只修不了过一次的 `unfixable`；连着两次修不了的不再算（不论之后改成 `asked` 还是停在 `unfixable` 另开 effort），免得补起修的运行时一次次碰它。
- 撤掉整个合并提交认不出，只认对修它的那个提交做的 `git revert`。
- 位置随条目存下：对话记录路径、会话编号、行号、uuid、时刻、哪部分字；写它的机器记在条目的 `machine`。

### 审查（code-review，两份报告原文在 evidence/03/）

已修：`where`→`part`（撞词表 where）、来源 `found`→`spotted` 与位置键 `found`→`locations`（一名两格）、`not_bug`→`unfounded`、档改名词；模块说明只写现状（去掉「写定义也共用它」）；补说明；去掉只给测试用的 `contains`；引文截断只留 `tool_bugs.clip` 一份；`round_state.py` 的别名统一成 `BUGS_DIR`；排队消息算他的原话；没修完含修不了一次的。
没修及理由：
- 拒绝工具调用时附的话没算进原话：本机对话记录里 6 处「the user said:」后面全是 cc 自己的套话（「The user wants to clarify these questions…」），不是他打的字，算进去会把套话当原话。
- `_write_new` 与 `store._write_new` 相似：后者是 store 的私有函数、名字撞了就报错，这里要换下一毫秒重试；借用它会绑死 store 的内部。
- 子命令分发的 if 链与 `verb` 表（Repeated Switches）：各只一处，argparse 子命令的常见写法。
- 条目是裸 dict（Primitive Obsession）：两台机器之间传的是 JSON，和 store 的批次同一写法；形状在读时统一核。
- 两处扫描各补一行跳过（Shotgun Surgery）：是两段各自独立的扫描，共用同一个常量。

### 验证契约

无收口；为 SL-V8（18）、SL-V6（17、20）打前提。没有拿计数当判据的地方，不用重数。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
