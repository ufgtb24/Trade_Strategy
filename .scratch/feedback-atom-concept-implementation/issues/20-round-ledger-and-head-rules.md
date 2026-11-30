# 会话读行首的规矩与账本新写法

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
- 暂停 2026-11-26（parallel-tickets，暂停实施）：做到 worktree `impl/20-round-ledger-and-head-rules` 提交 `4c5ef67`：`path2_web/annotation/ledger.py` 加了四种条件行写法（出自原子、对着切法记录、读哪一段、node 改名）与切法题的新作答（`--choice` 新取值、`--end`、`--cuts`，新起的切法行要写成 `<node>.cut`），命令行 `scripts/ledger.py` 加了 `atom`、`cutref`、`reads`、`rename` 子命令，只做过导入与一句冒烟，还没写测试；没做完：账本测试、`look.py` 通用读数开关与测试、skill 各步的读行首规矩（打算新加一份 reference 并在 SKILL 各步、`checklist.md`「先怀疑切法」、`market-behavior.md` 第 1 节第 1 条、`between-rounds.md`、`reading-feedback.md` 就地改写）、`references/ledger.md`、上线时同步改的几处、审查与合回；改前的真数据只读基线（真账本逐行识别结果、三轮 round 文件摘要指纹）存在会话 scratchpad，不在仓库里，恢复时若已丢失就在 `e9c1915` 上重跑一次；没有未提交的大文件；恢复：在该 worktree 从「写账本测试」接着做。
- 恢复 2026-11-30（parallel-tickets）：ticket-20 继续
