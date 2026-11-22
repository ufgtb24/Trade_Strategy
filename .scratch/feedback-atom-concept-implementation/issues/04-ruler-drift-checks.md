# 让尺子量偏露出来，会话照定义认市场行为

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-04 @ worktree impl/04-ruler-drift-checks
Blocked by: 02

## Purpose

app 的量和你的判定悄悄分家、或定义一改用它的条件就找不到时，每轮都有一道检查把它摆到你面前，会话认市场行为也只照你写下的定义去认。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 12 节「让尺子量偏露出来的三件」「读市场行为的规矩」（含「增删条目时的四项核对」、你在页面上直接改了字或释义时的处理）；第 10 节「尺子」「两把尺子不一致时听谁的」；第 12 节「摘要」里「名字出现在 pattern 定义、反馈或正样本 note 里的特征（含改名前后两个名字）」；第 12 节检查表 K6；第 13 节「会话认市场行为」表；「agent 默认」D29～D33；Testing Decisions 第 3 条（被点名的特征、K6）。
- 决定票：[票 04](../../feedback-atom-concept/issues/04-concept-scope.md)、[票 01](../../feedback-atom-concept/issues/01-dist-reading-and-list.md)。概念属性研究第 5 节是四项核对的细则出处（`docs/research/2026-11-21_concept-attributes/final_report.md`，只供执行者查，产出不引用）。

## Inherited Direction

- 共用执行边界全部。
- **不等新编辑器**（第 10 节「先后」）：本票不读、不要求行首、`lines`、原子。**读市场行为的取段次序在行首做出来之前只写退路形式**：范围取原话里的日期，没有就取这一处整个 hit，一律截到当天（`MB-V1`「何时验」）；行首那几档（现象时段 > 补认 > 否认时见到的段 > 挂的 node 的段）由 20 补上。
- **账本条件行写明对的是哪个特征的哪一条**（「派发第 1 种」「派发第 1 种的口径 1」），所有作用都能记。防的是：定义改了，四项核对找不到用它的条件（`no_dump` 那行现在不引任何条目）。账本只经现成的 `ledger.py` 写，校验规则以 `.scratch/annotation-round-scripts/spec.md` 为准。
- **例图当考题跑**：拿 app 现在的字段判，算的该认出、不算的不该认出，对不上就列出来。防的是：app 的量和你的判定悄悄分家。
- **两把尺子不一致时**（D30，`owned`）：按符合你裁决的那把下结论，app 读数并排写进报告、标明「app 现在量的是另一把」，分歧交两轮之间问你，不拿 app 读数覆盖。要改这条先问你。
- **四项核对：能列的交脚本，判断留会话；对所有特征都做。** 第 ④ 项框与属性的翻转按作用机械判宽窄（加有一种就算变宽、加都要有变窄、加辅证或反证不变、改口径在例图上跑一次）。
- 后果不挂在市场行为上，按 pattern、按那一种说；把握程度、对立读法不进定义；会话读出的归属只标「会话读出」，不记成你的（第 12 节）。
- D32（某一种够线、当天又有反证时照常认、写明稳住迹象）标「待验证 · 用户」：照它写，不自行改；你哪天在够线处说「稳住了、不算」再改。

## What to build

- `ledger.py`：条件行能引某个特征的某一条（写法由执行者定、列进完成记录）。
- 四项核对的列清单脚本：给一个特征和一次增删（哪条、什么作用），列出 ① 用到它的 pattern 定义与账本条件行、② 提到它的你的原话、③ 用到它的 pattern 的正样本、④ 框与属性按作用的宽窄翻转。
- 例图考题脚本：对某特征定义里的每张例图，用当前 app 跑一遍、按引这个特征条目的条件判，列出该认没认、不该认却认了的。
- K6：提到某个特征名、却没引它任何条目的 mapping 说明与账本条件行，列出来。
- 摘要里列出名字出现在 pattern 定义、反馈或正样本 note 里的特征，含改名前后两个名字。
- skill：读市场行为的规矩（退路形式的取段次序、逐种都报、辅证成立没够线、够线又有反证、一种都找不到出开放题、后果按 pattern 说）；改版报告「你这里的派发，会话认成了第 n 种」逐处写、两把尺子并排；02 写的特征定义那一步接上四项核对；页面上直接改了字或释义时的处理（D29）。
- skill 定格那一步加一句指针：每轮定格时对照 `.scratch/feedback-atom-concept/spec.md`「验证契约」的触发条件，触发了的核一遍写进改版报告；全部核完后由最后核完的那一轮删掉这句。
- `references/ledger.md` 加引特征条目的条件行写法；`.scratch/annotation-round-scripts/spec.md`「会话账本写入模块」加一句指向本 spec 第 12 节。

## Scope and exclusions

- 不写派发的内容，不改 `no_dump` 或 new_step 的条件（这些在两轮之间做，spec Out of Scope）。不碰行首、原子相关的摘要与检查（19～21）。

## Acceptance criteria

- 账本测试（`tests/path2_web/test_annotation_ledger.py` 的做法）：引条目的条件行写得进、读得出；引了不存在的特征或条目时照现行校验拒。
- K6 一过一不过：构造 `no_dump` 那种说明写着「机构已经派发获利」、条件行不引任何一条的情形，被列出；引了一条的不列。
- 例图考题：构造的 app 字段对一张「算」的例图认不出、对一张「不算」的认出了，两处都列出；都对上时不列。
- 四项核对第 ④ 项四种作用各一例，宽窄判得对；①～③ 在构造的标注上列得全。
- 摘要「被点名的特征」：改名前后两个名字都找得到。
- 第 13 节「会话认市场行为」表里能由脚本判的行各一例；其余各行在 skill 里有对应文字，完成记录列出在哪一步。
- 「上线时同步改」分给本票的条目改好。后端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- `MB-V2`：本票是家，不收口，状态保持未验证。
  - 前置：照 MB-V2「验之前」，第一步全部。
  - 验得了靠：本票写进 skill 的「你这里的派发，会话认成了第 n 种」逐处写、两把尺子并排那条规矩。
  - 怎么判：照 MB-V2「怎么判」（逐次记纠正、归五类）。谁验：每次报告这样写、你回话时由轮次会话记。
- `MB-V4`：本票是家，不收口，状态保持未验证。
  - 前置：照 MB-V4「验之前」，第一步全部。
  - 验得了靠：本票四项核对清单脚本的那组测试。
  - 怎么判：照 MB-V4「怎么判」。谁验：每次增删跑完核对后由轮次会话记。
- `MB-V1`、`MB-V5`：参与（例图考题、被点名的特征是它们的输入）。

## 完成记录

- **合回**：`impl/04-ruler-drift-checks` 用 `--no-ff` 合进 `annotation-path2`，合并提交 `b451dbf`。测过的代码版本是 `d79b224`；之后两个提交只改了测试记录和旧 spec 一句措辞，代码逐字相同。认领后调度分支没有前进，不用先合进来。
- **做了什么**
  - **账本引条目**（`path2_web/annotation/ledger.py`，命令行 `scripts/ledger.py cite`）。条件行上多一句固定句，写法由本票定：
    - 格式：`引特征条目（会话读出）：<特征编号>「<特征名>」<段> <n>[ / 口径 <m>]，拿来挡|拿来要求`。
    - 用户在题里答了「这条条件是第 n 种」的，加 `--user`，括号里写「用户定」。
    - 段是都要有、有一种就算、辅证、反证，四种作用都能引，口径也能引。认的是编号，名字只给人看。
    - `--use block` 是这一条成立就不买，如 `no_dump`；`--use require` 是这一条成立才买。四项核对和例图考题都靠它分。
    - 写的时候核对特征和条目在现在的定义里有没有。没有、定义不是四段写法、用法写错，都拒写，原文件不动，并列出现有的几条。后来那一条被删了，这句照样留着。
    - 这句只能由 `cite` 写：标志「引特征条目（」加进了固定句表，自由文字里写它就拒。用户原话里出现同样的字不算引用。
    - mapping 的形状没动，条件行仍是 where、from、state 三个键。
    - 公开函数：`cite_sentence`、`record_cite`、`cites`、`parse_part`、`find_feature`。命令行 `main` 多一个 `cfg` 参数，`cite` 只经 `read_annotations` 读特征。
  - **特征核对模块**（新）：`path2_web/annotation/feature_checks.py`，纯计算，对所有特征一样，代码里不出现派发。
    - `named_features`：被点名的特征。
    - `unlinked_mentions`：K6。
    - `four_checks`、`changes_from_definitions`、`width`：四项核对。
    - `exam`、`deciders`、`judge`：例图考题。口径都写在模块说明里。
  - **命令行**（新）：`.claude/skills/annotation-round/scripts/feature_check.py`，只读。
    - `four <特征> --draft <草稿>`：和现在存着的定义求差。
    - `four <特征> --add / --remove / --reword / --measure`：你在页面上改过之后，照「上一轮以来的变化」写出改动来跑。
    - 还没建的特征照 `--draft` 跑：草稿当定义，全部条目算新加。派发第一次写进定义时就是这种情况。
    - `exam <特征> [--pattern] [--open-days]`。
  - **摘要**（`revision.round_digest`）多两节。
    - 「被点名的特征」：名字出现在 pattern 定义、反馈 note 或正样本 note 里的特征，带定义原文。「定义」一节已经列过的写见上。以前叫过别的名字的，几个名字都找；以前的名字取同一目录里更早各轮 round 文件的快照，再加上一轮定格时的。
    - 「提到特征名、没引它任何一条的条件」：K6。
  - **处理清单漏项**（`round_checks.check_plan`、`plan_marks`）：K6 的每一处都要有去处，编号写 `cite:<where>/<特征编号>`，放哪一段由会话定。这是对 D24 的扩展。K6 按定格时的 mapping 和账本算，和摘要同一个口径。
  - **skill**
    - 新加 `references/market-behavior.md`，六节：认是哪一种、两把尺子不一致时听谁的、改版报告里逐处写、账本引条目与例图当考题、增删条目时的四项核对、什么时候回头重看。
    - `SKILL.md`：
      - 第 1 步加验证契约的指针；
      - 第 2 步写摘要新的两节，读到四段写法的特征时转 market-behavior；
      - 第 3 步把 K6 那一节放进清单；
      - 第 6 步改了引着条目的条件就重跑考题；
      - 第 7 步加一节「会话认成了哪一种」，「下一轮要问你的」收两把尺子的分歧；
      - 第 8 步用 `cite` 记引用；
      - 脚本输出表加「读不出」一行。
    - `references/between-rounds.md` 第 5 步：第 6 条接上四项核对命令，新建的特征也照草稿跑；第 4 条写完后跑例图考题，记一笔四项核对报出几处、用户据此改了或确认几处（`MB-V4`）。
    - `references/checklist.md`：
      - 「上一轮以来的变化里必须问的」特征定义那一项，补上你在页面上直接改的处理（D29）：照删旧加新跑四项核对，列出要问的进第二段，什么都没列出的只在报告里提一句；写的不是四段写法的，提议照你的字改写，原文留作出处。
      - 「存下清单」加 `cite:` 编号。
    - `references/ledger.md`：「条件：每条一行」下加「引特征条目」一小节，「每种回答怎么记」加一行。
- **验收对照**（命令与结果见 `evidence/04/test-runs.md`）
  - 账本：
    - 引条目的行写得进、读得出：`test_cite_written_and_read_back_on_an_existing_row`，四种作用、口径都引了一遍；`test_cite_on_a_new_row_needs_where_and_head`；`test_cite_answered_by_the_user_says_so`。
    - 引不存在的特征、条目、口径拒写：`test_cite_of_missing_feature_or_item_refused`，六例，原文件逐字不变。
    - 固定句只能由 `cite` 写：`test_cite_mark_only_from_its_own_command`。
    - 命令行经 `read_annotations` 读：`test_ledger_cli_cite_reads_features_from_annotations`。
  - K6 一过一不过：
    - `test_k6_lists_no_dump_note_and_row_without_a_cite`：「机构已经派发获利」的说明和那一行都列出。
    - `test_k6_passes_once_the_row_cites_an_item`：引了一条的不列。
    - `test_k6_ignores_uncitable_features_noted_rows_and_mapped_node_notes`。
    - 清单漏项：`test_plan_check_needs_a_place_for_each_k6_item`。
  - 例图考题：
    - `test_exam_lists_missed_and_wrong_examples`：「算」的认不出、「不算」的认出了，两处都列出。
    - `test_exam_all_matched_lists_nothing`：都对上时一张都不列。
    - 另有：`test_exam_without_events_is_unknown_not_ok`（没事件判不了）、`test_exam_combines_must_and_one_kind_like_the_definition`、`test_exam_uses_require_rows_and_skips_rows_citing_only_side_items`、`test_exam_reports_a_where_not_in_the_app`。
  - 四项核对：
    - 第 ④ 项四种作用各一例，加上删与加互为反向：`test_four_checks_width_by_role`，7 例。辅证、反证「不变」的前提不成立时列出来：`test_four_checks_same_needs_no_in_app_row_citing_that_role`。
    - ①～③ 在构造的标注上列得全：`test_four_checks_lists_uses_words_and_samples`、`test_four_checks_samples_follow_width_times_use`。
    - 原地改字当删一加一：`test_changes_from_definitions`。
    - 命令行：`test_cli_four_with_a_draft`、`test_cli_four_for_a_feature_not_created_yet`。
  - 摘要「被点名的特征」改名前后两个名字都找得到：
    - `test_named_features_find_both_names_after_a_rename`：三个名字。
    - `test_digest_lists_named_features_with_both_names_and_k6`：摘要两节。
    - `test_digest_finds_names_from_rounds_before_the_last_one`：改名早于上一轮定格。
  - 第 13 节「会话认市场行为」表：

    | 那一行 | 落在哪 |
    |---|---|
    | GOVX 几种都对得上 | `market-behavior.md` 第 1 节表「几种同在」，第 3 节逐处写 |
    | IXHL 07-25 辅证成立没够线 | 第 1 节表第二行 |
    | 条目里「几天之内」「大半」没标会话加 | 归票 02 的 K7 与你确认时把关，本票不重做 |
    | `no_dump` 不引派发任何一条 | 脚本判：K6，测试见上 |
    | LUMN 两把尺子 | 第 2 节，例子就是这一处 |
    | 够线又有反证 | 第 1 节表第三行，标着待验证 |

  - 「上线时同步改」分给本票的几条都改了：`references/ledger.md` 引条目的写法；第 12 节读市场行为的规矩，退路形式；`.scratch/annotation-round-scripts/spec.md`「会话账本写入模块」加一句；旧 spec 6.14 第 2 步加被点名的特征那一项；旧 spec 6.13「检查」补一句。旧 spec 改后的新文字给你看一眼：
    - 6.14 第 2 步插进两段：「名字出现在 pattern 定义、反馈 note 或正样本 note 里的特征（以前各轮定格时叫别的名字的，改名前后的名字都找；没画框、没对到 node 的也带定义原文）」，以及「提到特征名却没引它任何一条的 mapping 说明与账本条件行」。
    - 6.13「检查」新加一条：「会话侧的特征核对：账本条件行引特征的某一条写得进、读得出，引了不存在的特征或条目拒写；摘要列出被点名的特征（改名前后两个名字都找得到）和提到特征名却没引它任何一条的条件（一处列出、引了一条的不列；列出的每一处在处理清单里要有去处）；增删条目时的四项核对，框与属性的宽窄四种作用各一例、其余三项在构造的标注上列得全；例图考题对一张「算」的认不出、对一张「不算」的认出了都列出，都对上时不列；」
    - 6.13「说明书」没补：本票不改页面，没有你要学的新用法。
  - 后端单测：2100 通过、2 跳过、6 失败。6 个失败都和本票无关，见 `test-runs.md`：一个是本机缺 `datasets/pkls/ACUT.pkl`，五个在 `path2/`，本票没动那里。改动文件的新增行里 grep `docs/research` 为 0 处。
- **真数据只读核对**（脚本 `evidence/04/realcheck.py`）：
  - 做法：把真标注读进内存，加一个带 7 张例图的假「派发」，在真的 new_step mapping 上跑。
  - K6 只列出 `no_dump`（说明和账本行）和 `new_calm`（账本里只是提到「派发作废」）。`step_vol` 那几条没出现。
  - 例图考题：内存里让 `no_dump` 引第 1 种之后，7 张里对不上 2 张：TNXP 2024-12-17 起「算」却没认出，CAPR 2025-12-05「不算」却认出了。IZM 那天 plateau 上没有事件，判不了。
  - 这只说明工具在真数据上接通了，不是 `MB-V5` 回归。回归归票外第 1 件事。
- **独立审查**：两份报告存在 `evidence/04/review-standards.md`、`review-spec.md`，文末写了处理。
  - Spec 一侧六条全改了：
    - D33 写进第 6 节；
    - K6 进清单漏项；
    - 改名按以前各轮都找；
    - 考题照「都要有 × 有一种就算」组合判；
    - 引用句标「会话读出 / 用户定」；
    - 第 2 节主语改对。
  - 规范一侧：去重复（`find_feature`、`parse_part`、`CITE_USES`），补 docstring，报告模板不写字段名，输出不带「K6」字样，`help=` 不写派发。
  - 没改的坏味道和理由：
    - 正则里写死四种作用：和 `feature_definition` 同一写法，作用名由词表定。
    - 试跑用的 `--mapping` 自己读 yaml：只读 notes、features、session，副本没有 app 模块，走不了 `_read_one`。
    - kind、use、verdict 用字串：取值各三四个，都在模块说明里列明。
    - 代码地图不另写：`exam` 和 `look.py` 一样，是会话侧的只读工具。
- **改到的共享机制**：
  - `ledger.py` 多一种固定句，固定句表加标志，命令行 `main(argv, cfg)`；
  - `revision.round_digest` 的节次：「定义」之后是「被点名的特征」，「账本」之后是 K6；
  - `plan_marks` 认 `cite:` 编号；
  - `round_checks.check_plan` 多一类该有去处的编号。
  - 核对过未开始的票 05、19、20、21、22，没有条文因此变假，不改票。
  - 给票 20 的位置：读市场行为取段次序的退路形式写在 `market-behavior.md` 第 1 节第 1 条，补行首那几档时改那一条。
- **新起的名字**：都是 skill 与脚本内部的，不进界面、不进词表。
  - 固定句「引特征条目（会话读出 / 用户定）」；
  - 子命令 `cite`，取值 `block` / `require`，开关 `--user`；
  - 清单编号 `cite:<where>/<特征编号>`；
  - 脚本 `feature_check.py`，子命令 `four` / `exam`；
  - reference `market-behavior.md`；
  - 摘要两节的标题、改版报告一节 `## 会话认成了哪一种`。
- **agent 默认**
  - D30（两把尺子按你的裁决下结论、app 读数并排，`owned`）、D32（够线又有反证照常认，标待验证 · 用户）都照原值写进 skill，没自行改，列在这里请你过目。
  - D29 写进 `checklist.md`。D33 写进 `market-behavior.md` 第 6 节；其中「原子复用观察期三轮」属原子那一块，不在本票。
  - D31（派发的默认尺子）是派发的内容，不在本票写。
- **本票自己定的默认（detail，待验证 · 检查）**
  - 只给了起点的例图查 20 个交易日。
  - K6 不看三类：定义不是四段写法的特征、noted / declined / not_worth 行、mapping 已把特征对到那个 node 的 node 说明。
  - 考题里同一天这个 node 上任一事件认出就算，输出写明是哪个事件。
- **局限**
  - 改名只追得到本目录里存着 round 文件的那几轮。换过工作目录、清过 `outputs` 的追不到。
  - K6 和四项核对只认现在的名字。
  - 只是提到名字的行（如 `new_calm`）每一轮都要在清单里占一条，现在没有一次标掉的办法。
  - 几个 node 共用一条事件流时，流里事件记的是先声明的那个 node。引到后声明的 node 的 where，考题会落到「判不了」。
- **没改的**：`SKILL.md` 的 `description` 没改，你会说的「派发的定义」「改一下 XX 的定义」票 02 已加，本票新加的都是一轮里的内部步骤。说明书没改，理由见上。
- **验证契约**：全部未验证。
  - `MB-V2`、`MB-V4` 的家在本票，不收口：
    - `MB-V2` 靠 `market-behavior.md` 第 3 节逐处写、两把尺子并排，你纠正时下一份报告按五类记一笔；
    - `MB-V4` 靠四项核对那组测试，每次跑完在账本记报出几处、你据此改了或确认几处。
  - `MB-V1`、`MB-V5` 参与：被点名的特征、例图考题是它们的输入。
  - 这几条都从派发写进定义之后才触发。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
