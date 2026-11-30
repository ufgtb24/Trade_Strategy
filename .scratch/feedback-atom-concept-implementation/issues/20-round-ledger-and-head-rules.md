# 会话读行首的规矩与账本新写法

Status: ready-for-agent
Progress: done
Claimed: 2026-11-26 parallel-tickets ticket-20 @ worktree impl/20-round-ledger-and-head-rules
Blocked by: 19

## Purpose

会话照你挂的 node、拨的头、标的时段去读每句话，切法当考题而不当规则，否认、现象时段不被读成别的意思；每个读法和去处都记在账本里，下一轮照着读。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 12 节「读行首的规矩」全部（含一行既挂 node 又挂现象时段、现象时段、端点类别、否认、逐天题不放宽、只拨不写、同一原子两种样子、提议认法转 `write-detector`、会话还要猜的三处）；「读市场行为的规矩」开头一条的取段次序（行首那几档）；「红线 7 的『字面』」；「账本」；「两轮之间」里口头给切法；第 8 节末条；第 13 节「会话照结构读」表的会话规矩各行；「agent 默认」D23、D24（账本那一半）、D26、D34；Testing Decisions 第 3 条（账本）。
- 行首研究 `round-side.md` 第 2 节、第 4 节、第 6 节、第 7 节是细则出处（只供执行者查，产出不引用）。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)、[票 08](../../feedback-atom-concept/issues/08-cut-statement-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **读行首的规矩照第 12 节「读行首的规矩」各条写进 skill**（细则出处见 Source）。其中硬的几条和它们防的事：
  - 行首没动的那一头不表态切法、也不认可 app。防的是：「没动」被当成认可（第 2 节）。
  - 切法记录是这一次形状的考题，不是规则，不进 app 的条件（第 0 节）。防的是：GOVX 那种日期被当规则推错。
  - 一行既挂 node 又挂现象时段时原子怎么读（你 2026-11-20 定）。防的是：你为了让两个原子各读各的段被迫拆行，忘了拆时「耗时较久」被按几天读。
  - 现象时段不当切法，那条猜测规矩对它停用。防的是：你明说不表态的时段被记成你的切法。
  - 否认只读作「这里根本不该有」，问清之前不单凭它改认法。防的是：会话拿意思没说清的否认直接改认法。
  - 同一原子下几处是两种样子时出反方向题，会话不自己拆组或合并；逐天题不放宽。防的是：会话替你定「是不是同一件事」；QBTS 那句套到 CAPR 推错方向。
- **读市场行为的取段次序**补上行首那几档，照第 12 节「读市场行为的规矩」首条；04 写的退路形式改成完整次序。
- **账本**照第 12 节「账本」：条件行能记原子、切法记录、读哪一段、特征的哪一条；会话认出的标明会话认出；你的陈述不抄进账本。只经 `ledger.py` 写，校验以 `.scratch/annotation-round-scripts/spec.md` 为准。防的是：会话的读法被记成你的。
- 两轮之间你口头给切法时，先请你去页面上拨（第 12 节「两轮之间」）。
- 看图工具的通用读数开关照 D26，不认走势。

## What to build

- skill 各步写进上面这些规矩（出处理清单、出题、改 mapping、改版报告、两轮之间）。
- `ledger.py` 与 `references/ledger.md`：新的条件行写法（原子、切法记录、读哪一段、`<node>.cut` 分行、`--choice` 的取值、node 改名对应）。
- `look.py` 的通用读数开关。

## Scope and exclusions

- 不加 K1～K5 与报告新节（21）；不改摘要（19）。

## Acceptance criteria

- 账本测试（`tests/path2_web/test_annotation_ledger.py`）：每种新写法写得进、读得出；格式不对的照现行校验拒；各一过一不过。
- `look.py` 开关的测试：只出三样通用读数，输出里没有任何具体走势的名字。
- 第 12 节「读行首的规矩」各条、第 13 节「会话照结构读」表里靠会话规矩的各行，在 skill 里有对应文字，完成记录逐条列出在哪一步。
- 「上线时同步改」分给本票的条目改好：`references/ledger.md`、`references/between-rounds.md`（口头给切法）；`.scratch/annotation-round-scripts/spec.md`「会话账本写入模块」那句（04 已加，这里补上指向行首部分）；旧 spec 6.13「会话侧」里归类改读行与行首的其余部分。旧 spec 改后的新文字列进完成记录。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- `未安排人审：这些规矩是不是你要的读法；原因：第一轮新写法的改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意`

## Validation responsibility

- 本票是家、都不收口，状态保持未验证。各条的前置照 spec 各自「验之前」（`NM-1` 是全部，其余是「其余全部」）；验得了靠本票写进 skill 的对应规矩（完成记录逐条列出在哪一步）和 21 报告里的对应几节；怎么判照各条「怎么判」。谁验：
  - `AF-V2`：第一条既挂 node 又挂现象时段的反馈进入一轮时；
  - `AF-V4`：你第一次拨了跟着买点日走、参数定死的那头时；
  - `AF-V5`：第一段盖住 node 大半、两头和 app 不同的现象时段进入一轮时；
  - `AF-V9`：第一行只拨不写的切法进入一轮时；
  - `AF-V12`：第一次否认的那段在新一版被并进更大的同名事件时；
  - `NM-1`：第一轮用到新行首、新定义写法的 annotation-round 起。
- `AF-V1`、`AF-V6`、`AF-V10`：参与。

## 完成记录

- **合回**：`impl/20-round-ledger-and-head-rules` 用 `--no-ff` 合进 `annotation-path2`，合并提交 `a9c0fa7`。测过的代码版本是 `a6d2286`（已把调度分支 `999b2f5` 合进来）。
- **做了什么**
  - **账本新写法**（`path2_web/annotation/ledger.py`，命令行外壳 `.claude/skills/annotation-round/scripts/ledger.py`）。条件行上能另记四样，每样一句固定句，只能由各自的子命令写，自由文字里手拼一律拒写，用户原话里的同样字样不算：
    - 出自原子（`atom`，`出自原子「<原子的字>」[，会话读出|用户定是 <特征编号>「<特征名>」<段> <n>[ / 口径 <m>]]`）：原子逐字照标注，要出现在这一行 `from` 的某条记录上；对着特征的哪一条缺省写「会话读出」；
    - 对着切法记录（`cutref`，`对着切法记录 <编号>（<node>）、…`）：只记编号和 node，不抄用户拨的日期；
    - 读哪一段（`reads`，`读哪一段：<node>、…[（出自 <记录编号>/<行号>、…）]`）：node 写法与（给了 app 时）在不在 app 里都核，出自的行要存在、那条记录要在这一行的 `from` 里；
    - node 改名（`rename`，`node 改名：<旧名> → <新名>`）：给了 app 时新名要在、旧名不能还在；`renames()` 按记下的先后走到现在的名字，改回去（A→B 之后 B→A）照记、按后记的算；判重按现在的对应比。
    - 切法题（`cut`）：新起的行 `where` 必须是 `<node>.cut`（一个 node 一行；`--new` 的 where 已有同名行时仍先提示接着写那一行，`none` 除外；老账本里切法写在别的行上的照接）；`--choice` 加了 `intended`、`casual`、`to:<node>`、`separate`、`prevail:<编号>`、`absent`、`merge`、`text_dates`；`--end start|end` 写明作答说的是哪一头；`--cuts` 在同一次写入里接一句「对着切法记录」。`Decision` 多一个 `end` 字段。
    - 识别：`atom_sources`、`cut_refs`、`reads`、`renames_in`、`renames`、`current_node`。
  - **`look.py --generic`**：只出一段日期的三样通用读数（根数、起点到最高的涨幅、平均量对前一段的倍数），不跑 app、不出 K 线表，app 那一格写什么都不跑。读行情同 `bars_only`（训练段副本、截到训练段末日，两者现在共用 `_train_bars`）。
  - **skill**：新 reference `references/line-heads.md`（读行首的规矩）；`SKILL.md` 第 2～5、7～9 步、红线 7、「转给别的 skill」「对用户怎么说」接上；`references/ledger.md` 加「行首上的几样」、回答表的切法题新作答、反方向题与认法的记法；`references/checklist.md`「先怀疑切法」对有切法记录的形状、「出题」加行首切法题、反方向题、提议认法；`references/market-behavior.md` 第 1 节第 1 条换成完整取段次序；`references/reading-feedback.md`、`references/between-rounds.md`（口头给切法）、`references/writing-app.md`（读行首那段、改名记账）。
- **规矩逐条在哪**（验收第 3 条；「line-heads」指 `references/line-heads.md`）

  | 规矩（spec 第 12 节「读行首的规矩」等） | 在 skill 里 |
  |---|---|
  | 行首没动的头不表态切法、不认可 app，原子按这一版 / 有切法记录按记录读 | line-heads 第 2 节；SKILL 开头「一行一行写的反馈与样本，还要读行首」、第 2 步 |
  | 动过的头是这一次形状的考题；先对照定过的认法，落在待问题上当答案、相反的问是不是有意；有切法记录的不再问「这几根归哪段」；对齐之前不打下游补丁、量门槛时不参与 | line-heads 第 1、3 节；checklist「先怀疑切法」开头、「出题」行首切法题第 1 行；SKILL 第 3、5 步 |
  | 切法记录是考题不是规则、不进 app 的条件 | line-heads 第 1 节；SKILL 第 5 步、第 9 步；writing-app 第 3 节第 4 条 |
  | 一行既挂 node 又挂现象时段：默认按现象时段，整段长短与量的原子按 node；每个原子按哪段读写进报告，拿不准并进那一处的题 | line-heads 第 5 节；SKILL 第 2、7 步 |
  | 现象时段不当切法，猜测规矩对它停用，会话起疑时题里写明 | line-heads 第 6 节；checklist「先怀疑切法」开头 |
  | 每一头是谁定的（四种）；跟着买点日不当切错考题；参数定死的转 `write-detector`、不写成改一个数 | line-heads 第 4 节；SKILL 第 2、5 步、「转给别的 skill」、「对用户怎么说」 |
  | 否认只读作「这里根本不该有」；被并进更大同名事件时用到才问、问清之前单列；报告逐条列；原子按否认时见到的段读；不当逐天判断的依据 | line-heads 第 7 节；SKILL 第 3、4、7 步；checklist「一份清单」、「出题」行首切法题末行 |
  | 逐天题不放宽 | line-heads 第 9 节；SKILL 第 4 步 |
  | 只拨不写的一行：放进考题，不替他编规则，提议认法时请他用自己的话 | line-heads 第 9、11 节；SKILL 第 3 步 |
  | 同一原子两种样子：出反方向题，不自己拆组或合并 | line-heads 第 9 节；checklist「出题」反方向题；ledger.md 回答表 |
  | 提议一句认法、转 `write-detector`（D23 的节奏、第一次给切法写代价、转过去后重量门槛） | line-heads 第 11 节；checklist「出题」提议认法；SKILL 第 5、7、9 步、「转给别的 skill」 |
  | 会话还要猜的只剩三处 | line-heads 第 12 节 |
  | 这一处当前版已不买时见到的段来自哪一样 | line-heads 第 10 节；SKILL 第 7 步 |
  | 读市场行为的取段次序（「读市场行为的规矩」首条） | market-behavior 第 1 节第 1 条 |
  | 红线 7 的「字面」 | SKILL 红线 7；line-heads 第 10 节 |
  | 账本（原子、切法记录、读哪一段、特征的哪一条、会话认出的标会话读出、改名、切法题按 node 分行、陈述不抄进账本） | ledger.md「行首上的几样」与回答表；line-heads 第 13 节；SKILL 第 8 步 |
  | 两轮之间口头给切法先请他去页面上拨 | between-rounds 开头与第 3 步「口头给切法」 |
  | 第 8 节末条（正样本 note、盲看理由每句、每个原子有去处） | reading-feedback 第 1 节末段；line-heads 第 13 节 |
  | 第 13 节「会话照结构读」：f-pc-92（读错 node） | 会话那一半：SKILL 第 5 步、writing-app 第 3 节第 4 条、ledger.md「读哪一段」；脚本那一半（K3）归 21 |
  | 同上：JZ（按 app 切法量） | reading-feedback 第 3 节、line-heads 第 3 节第 5 条（`--generic` 量他的段、并排写）；脚本那一半归 21 |
  | 同上：GOVX「坐实派发」 | reading-feedback 第 1 节、checklist「一份清单」；按原子核的脚本归 21 |
  | 同上：现象时段盖住阶跃大半 / 只拨不写 / 「持续放量」两种样子 | line-heads 第 6 节 / 第 9 节 / 第 9 节与 checklist 反方向题 |
  | D26 通用读数开关 | `look.py --generic`；SKILL 第 2 步；line-heads 第 3 节 |

- **旧 spec 与脚本 spec 改后的新文字**
  - `.scratch/annotation-path2/spec.md` 6.13「会话侧」，「分流」一条末句改为：「新加条件的初始门槛按用户那句话的字面意思取，不按反馈那几天的实测值取（一行一行写的反馈上，字面 = 原子的字 + 这一处的原话 + 这一处行首给的那段，同一个原子在不同处不默认同一个门槛）；」
  - 同节「归类」一条开头改为：「归类只看 `note`、点出的 node（一行一行写的记录看各行的原话、原子与行首，以及切法记录，见下一条）和用户的定义：……」
  - 同节新加一条：「一行一行写的记录（反馈、正样本 note 带 `lines`）按行读：归段、拟条件、出题以「原子 + 所在行的原话」为单位，条件判这一行行首给的那段；行首挂的 node 没动的头不表态切法、也不认可 app，拨过的头是用户这一次形状的切法（考题，不是规则、不进 app 的条件），现象时段不当切法，否认只读作「这里根本不该有」，一行既挂 node 又挂现象时段时原子默认按现象时段读、整段长短与量的原子按 node 读，同一原子几处是两种样子时出反方向题、会话不自己拆组或合并，逐天题仍只引这一处的话；细则见 `.scratch/feedback-atom-concept/spec.md` 第 12 节「读行首的规矩」，读市场行为的取段次序见同节「读市场行为的规矩」首条；账本条件行另记出自哪个原子、对着哪几份切法记录、读哪一段、node 改名（同节「账本」）；」
  - `.scratch/annotation-round-scripts/spec.md`「会话账本写入模块」新加一条：「**条件行记行首上的几样**（一行一行写的反馈与样本推出的条件：出自哪个原子、对着哪几份切法记录、读哪一段、node 改名时旧名到新名的对应；切法题按 `<node>.cut` 分行、作答的取值）：出自 `.scratch/feedback-atom-concept/spec.md` 第 12 节「读行首的规矩」「账本」；写法见 `ledger.md`「行首上的几样」与「每种回答怎么记」。用户的陈述（拨的日期、写的话）留在标注里，账本只记编号、行号、node 名和原子的字；会话认出的标会话读出。」
- **验证**
  - 账本测试 `tests/path2_web/test_annotation_ledger.py`（203 项）：四种新写法和切法题十种作答各写得进、认得回来；写法不对、对不上标注或 app、手拼的各一例拒写且原文件逐字不变；命令行的 `atom`、`cutref`、`reads`、`cut --cuts`、`rename` 经 `read_annotations` 读临时标注目录。
  - `look.py --generic` 测试 `tests/path2_web/test_annotation_look_generic.py`（5 项）：三样读数的口径与缺数据时的说法；开关打开时 app 写 `new_step` 也不跑 app，输出只有表头和三行，里面没有 app 名、new_step 的 node 名、「阶跃」「平台」「派发」「突破」「回踩」。
  - 真数据只读核对（不进例子文件）：改前（`e9c1915`）与改后，new_step 真账本 23 行逐行识别出的固定句、引特征条目、读法，除 `Decision` 多出的 `end=None` 外逐字相同；三轮真 round 文件（2026-11-16-1、2026-11-16-2、2026-11-19-1）的摘要指纹相同。`--generic` 在 JZ 上：按 01-05→01-13 是 7 根，按 01-04→01-11 是 6 根，和 spec 第 13 节的例子对得上。
  - 读方核对（grep `decisions(`、`CUT_ANSWERS`、`.value`，扫了 `path2_web/` 与 skill 的 `scripts/`）：`revision.py`、`round_checks.py`、`feature_checks.py`、`feature_write.py`、`round_state.py`、`plan_marks.py` 里读切法题作答或 `Decision` 的地方，都不按 `change` / `keep` 分支（只读 `kind`、`quote`、`date`），新作答不会被丢掉或报错。
  - 全量：调度分支合进来后照清单跑 `run_suite.py run`，2354 项全部跑到，只有清单里已登记的已知失败（3 个文件）；没有新登记的已知失败，没有没跑的测试。改动文件里 grep `docs/research` 在新加的行里为 0。
  - 独立审查（mattpocock-skills code-review，固定点 `9cc825e`）两份报告在 `evidence/20/`。按报告改了：单说「时段」、「两头的陈述」改成规范说法；checklist 与旧 spec 6.13 的「归类的依据」补上一行一行写的记录；改名的读法写进 line-heads 第 13 节，拆分、另起按日期判、判不出再问（原来 ledger.md 指向一处空的出题）；「拨过的头和定过的认法相反」那道题改成不推荐；反方向题「看不准」的记法写清不拆不并；作答键 `text` 改名 `text_dates`；测试 docstring 的旧措辞；补三个 docstring；编号正则共用机器名一段；`look.py` 两处读行情合成一个。审查后自查又补了一处：已有 `none` 行时 `cut --new --where none` 会绕过 `<node>.cut` 的检查，改成照样拒并补一例；另补「原子的字带成对「」也认得回来」一例。没改的坏味道与理由：`reads` 与 `readings` 名字近（子命令照固定句「读哪一段」起名，改名要动命令行与文档，收益小）；`record_rename` 的 `new_row`（`new` 已是新名）；`to:` / `prevail:` 字符串作答（命令行取值本来就是字符串，写和读各一处）；条目写法「段 n / 口径 m」拼三处（和现有 `Cite.part` 同样写法）；作答清单散在几份文档里（文档要列给会话看，校验只在 `_cut_answer` 一处）。范围蔓延一条（`cut --end`）保留：它是 D24「`--choice` 加几种取值」里「差一根无所谓」那种作答必需的。
- **我定的默认（detail，待验证 · 检查）**
  - D24 的作答取值与句中措辞：见上；`merge` 句中写「否认的那段并进前一次就对了」，不写成重新解释否认的意思。
  - D26 三样读数的口径：涨幅按收盘、以起点前一根的收盘为底（第一根的涨跌算在里面，和 app 阶跃涨幅同一种口径），最高取段内最高收盘；前一段取紧挨着起点之前、同样根数的一段，不够有几根取几根并写明。核过：JZ 两种切法的根数与 spec 例子一致。
  - 改名判重按现在的对应比、改回去照记（原实现拒记「绕回」，会让改回去记不进）。
- **改了的共享机制**：`ledger.py` 的固定句开头多了「出自原子「」「对着切法记录 」「读哪一段：」「node 改名：」四个（自由文字里出现即拒写）；`Decision` 多 `end` 字段；`cut_sentence` / `record_cut` 签名多了 `end`、`cuts`、`cut_records`、`app_nodes`；`record_cut` 新起行要求 `<node>.cut`；`look.py` 多 `--generic`。核了用到它们的未开始票（12、21、22、23）：没有条文因此变假，不改。
- **交给后续的**
  - 21：K3 的脚本核对可读 `reads()`；改版报告新节建好后，line-heads 第 5、7、10、11 节里「写进第 7 步你补写的那一节里这一处的条目」那几件（每个原子按哪段读、被并进的否认、见到的段来自哪一样、第一次给切法的代价）可挪进新节；`renames()` 现在只有会话读摘要「账本」一节时用到，代码里还没有读方。
  - 11（还没合回）：本票的否认、补认读法照 spec 写，没写块怎么对上补认（[Q02](../questions/Q02-add-cut-block-match.md) 的哪条路线都不改本票文字）；11 合回时核一次 line-heads 第 7 节与它的否认、补认写法。
- 未安排人审：这些规矩是不是你要的读法；原因：第一轮新写法的改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意
- 未安排人审：行首切法题、反方向题、提议认法的选项与「不推荐」的那几种（checklist.md「出题」）；原因：问法只在你答题时看得出顺不顺手，第一轮出到这几种题时一并看

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
- 暂停 2026-11-26（parallel-tickets，暂停实施）：做到 worktree `impl/20-round-ledger-and-head-rules` 提交 `4c5ef67`：`path2_web/annotation/ledger.py` 加了四种条件行写法（出自原子、对着切法记录、读哪一段、node 改名）与切法题的新作答（`--choice` 新取值、`--end`、`--cuts`，新起的切法行要写成 `<node>.cut`），命令行 `scripts/ledger.py` 加了 `atom`、`cutref`、`reads`、`rename` 子命令，只做过导入与一句冒烟，还没写测试；没做完：账本测试、`look.py` 通用读数开关与测试、skill 各步的读行首规矩（打算新加一份 reference 并在 SKILL 各步、`checklist.md`「先怀疑切法」、`market-behavior.md` 第 1 节第 1 条、`between-rounds.md`、`reading-feedback.md` 就地改写）、`references/ledger.md`、上线时同步改的几处、审查与合回；改前的真数据只读基线（真账本逐行识别结果、三轮 round 文件摘要指纹）存在会话 scratchpad，不在仓库里，恢复时若已丢失就在 `e9c1915` 上重跑一次；没有未提交的大文件；恢复：在该 worktree 从「写账本测试」接着做。
- 恢复 2026-11-30（parallel-tickets）：ticket-20 继续
