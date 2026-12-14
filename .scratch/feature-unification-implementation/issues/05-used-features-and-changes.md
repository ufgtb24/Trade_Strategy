# 这个 pattern 用到哪些特征：必读范围、还没对到 node 的特征、上一轮以来的变化

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-05 @ worktree impl/05-used-features-and-changes
Blocked by: 04

## Purpose

让会话每轮只必读这个 pattern 用得上的特征，不会因为一句抱怨就去给它造 node，并且看得见上一轮以来用户退了哪些、改了哪个名字。

## Source

- spec `.scratch/feature-unification/spec.md`：第 10 节全节；第 3 节末「上一轮以来的变化」；第 11 节 R13、R14、R16（四项核对的来源）、R17；D24、D25、D29；Testing Decisions 测试接缝第 3 项「还没对到 node 的特征」「用到的算法」「变化求差」「四项核对」四条。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **「用到」是按此刻用在哪现算的，不存在特征上**。防的是：存下的作用域会过期、比关系粗；标成专用后第二个 pattern 看不到它，用户另起一个同义的名字。
- **两张清单不重复记**（用户原话「不重复记，用到样本那边就自动进」）：只在 feedback 里用到的特征由「每一句都有去处」管，不进「还没对到 node 的特征」。防的是：抱怨里提到的东西被当成 app 必须认出来的一段，会话给每句抱怨造一个 node。
- **依据不能是「是不是偏差说法」**：特征不再有这种身份，只看此刻用在哪。
- 认引用只用票 01 的规则；主动引用和自动匹配都算用到，退出的不算。
- D24 里 sample 来源对齐的方向标着「待验证 · 用户」：照原值做，在完成记录里列出，第一个 negative sample 出现时问。

## What to build

- 「特征 F 在 pattern P 里用到」的算法：P 的 mapping、P 的 pattern 定义、P 的 sample 的框与属性、P 的 sample 原话、P 的 feedback 五个来源。
- 摘要每轮带出用到的那些特征（连同定义），其余的会话用到才读（R14）。
- 「还没对到 node 的特征」的来源改成：sample 的框和属性里有的、positive sample 的原话里说到的、pattern 定义里用到的、mapping 写了的（R13）。
- 四项核对第 ①② 项的来源加上别的特征的定义、不认自己（R16、D24）。
- 回头看的触发改成「一个特征的定义里写到另一个有定义的特征，到第 2 处」（R17、D25）。
- 「上一轮以来的变化」多比：退出的增删、特征上自动匹配开关的变化、pattern 定义里引用的增删、特征的补建与删除；一次改名带出的各处原话改动归成一项，补建的只有名字的特征归成一项（D29）。
- 文字（随本票改）：`.claude/skills/annotation-round/` 里 `SKILL.md` 第 2、3 步、`references/checklist.md`、`references/market-behavior.md` 第 5、6 节的对应句；`.scratch/annotation-path2/spec.md` 6.14 第 3 步；`.scratch/feedback-atom-concept/spec.md` 第 5 节「上一轮以来的变化」、agent 默认 D33 那一句。

## Scope and exclusions

- 不改摘要按特征分组那一节（票 04）；不改处理清单与检查（票 06）。
- 改名、退出、补建这些动作本身在页面票里；本票只管读出变化，用构造的批次测。

## Acceptance criteria

- 五个来源各一例算成用到；只有退出的一处时不算用到。
- 只在 feedback 里用到的特征不进「还没对到 node 的特征」；给它加一个属性，或写进 pattern 定义，或写进 positive sample 的原话之后，它进。
- 在现有标注的拷贝上（补好特征记录后），那一节比今天多出的特征和 spec 第 10 节说的对得上（spec 说「稳定」「放量」会进，先重数）。
- 变化求差：构造一批改名（特征记录的名字加几处主动引用的字），报成一项「哪个特征从什么改成什么、换了几处」，不逐条报成原话改过；补建几条只有名字的特征报成一项；退出的增删、开关变化、pattern 定义里引用的增删各报得出。
- 四项核对第 ①② 项读到别的特征的定义、不认自己。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：必读范围和那一节清单是不是你要的；原因：第一轮改版报告就是你看它的地方，按报告做的改动要你在两轮之间同意，之前没有要返工的步骤。

## Validation responsibility

- `FU-V10`：家是票 13，本票交付每轮定格时数得出「特征在原话里被复用了几处」的摘要。

## 完成记录

2026-12-06 ticket-05。合回：`41c4b61f8e02d24b89b2b314bb9b2fc6b31300cc`（分支 `impl/05-used-features-and-changes`；全量测过的提交 `8458eeb18d3b80eed1df7763c8c9410fd20a3027`，之后只改了 `.scratch` 下的证据）。证据在 `evidence/05/`：`real_copy_check.py` + `real_copy_result.txt`（真标注拷贝上核数）、`test-runs.md`、`review-standards.md` / `review-spec.md`（独立审查）。

**做了什么**
- 「用到」现算：`path2_web/annotation/feature_checks.py` 新加 `used_features(state, pattern, m, *, history)`，按五个来源算（mapping 写了的、样本收的框直接框或记了属性的、pattern 定义、样本原话、feedback 原话里的引用；认引用经票 01 的 `mentions()`、退出的不算、写着旧名的主动引用照名字历史认），返回每个特征各来源几处。`node_list` / `unmapped_of` / `unmapped_features` 给出「还没对到 node 的特征」：来源里有 mapping、框与属性、pattern 定义、正样本原话之一，且 mapping 没对到 node 的；只在 feedback 原话（含盲看标记）、negative sample 原话里用到的不进。不存任何东西在特征上。
- 摘要「定义」一节（`revision._digest_definitions`）：列全部用到的特征，各写「用在：mapping、框 n 个、pattern 定义 n 处、positive sample 原话 n 处、feedback 原话 n 处……」与定义原文，分三组：对到 node 的、还没对到 node 的、只在 feedback 原话 / negative sample 原话里用到的；开头一句写明每轮都读、别的特征用到才读（R14）。「按特征分组」一节对这些特征写「见上」，那一节的逻辑没动（票 04 的范围）。
- 轮次检查（处理清单漏项、自查）的「还没对到 node 的特征」改经 `unmapped_features`，传定格时的名字历史，和摘要逐个相同（R13）；删了原来的另一份实现 `round_checks._unmapped`。
- 四项核对（`four_checks`）第 ① 项加上别的特征的定义里写到它的各行，四段写法的写明在哪一段第几条（出处行算它挂的那一条），它自己的定义不认、退出的不算；①② 认用户原话时照名字历史认旧名主动引用（新参数 `history`，`scripts/feature_check.py` 传 `read_annotations` 的名字历史）。
- 回头看的触发（R17、D25）：只改 `references/market-behavior.md` 第 6 节文字，会话从「按特征分组」里记录种类是特征定义的各处数；没写程序（今天 0 处）。
- 「上一轮以来的变化」（`path2_web/annotation/changes.py`，D29）多比：特征新建（带名字）、删除（带原来的名字）、改名（`name`，带 `places`：这个 pattern 里 feedback 原话 / sample 原话 / pattern 定义各一起换了几处）、自动匹配开关（新建时就关着的也报）、行里的退出增删（主动引用退出、恢复各只报一项，不另报原子增删）、文字之外的退出增删（反馈与样本的 `note_exits`、特征的 `definition_exits`）、pattern 定义里引用与退出的增删（样本的 `note_exits`、pattern 的 `definition_lines` 不再当字段报）。改名先换进旧状态再比（新函数 `renamed_old`，逐处配对：只有新状态里同一处写着新名的原子、或改名后又退出的那一处才算换的；先退出的、盲看标记里的、改名后另标的同样的字都不算）。摘要渲染：改名一项一行加一句细节，新建的只有名字的特征（没写定义、别的也没改）并成一行，其余各写一句。
- 文字：skill、两份 spec 见下「改了的现行文字」。

**验收逐条**
- 五个来源各一例算成用到、只有退出的一处不算、自动匹配关着没标的字不算：`test_used_features_five_sources_each`、`test_used_features_exit_and_auto_match_off_do_not_count`；写着旧名的主动引用照名字历史算：`test_used_features_reads_former_names_of_marked_words`。
- 只在 feedback 原话里用到的不进「还没对到 node 的特征」，加属性 / 写进 pattern 定义 / 写进 positive sample 原话之后进：`test_feedback_only_feature_joins_the_list_once_used_elsewhere`（三种各一例）；摘要和检查同一个口径：`test_plan_unmapped_features_follow_where_they_are_used`（摘要列的和检查要的逐个相同，漏写其中一个被拦）。
- 真标注拷贝（325 个批次文件，输入身份 sha256 `5cf7a7452e53f89cd401527d52bee45abac5fafbb08cb67517c08b95b65ad204`，同票 04），补建 9 条只有名字的特征记录之后重数：今天的口径是 触底放量、底部平稳、新平台有很长下影线；新口径多出恰好「稳定」（positive sample 原话 2 处）和「放量」（pattern 定义 1 处），一个没少——和 spec 第 10 节说的对上。只在 feedback 原话里用到的 9 个（派发、阶跃阶段涨幅过大、大阴线、回吐比例太大、持续阴跌、阶跃上涨耗时较久、持续放量、进入平台以来已经经历大幅上涨、连续阴线）在第三组、不在清单里。
- 变化求差：构造一批改名报成一项、写明从什么改成什么与换了几处，不逐条报原话改过（短行不被拆成一删一加），盲看标记里的旧名不换不数，同一条记录另改的字照报：`test_rename_is_one_item_with_places_and_other_edits_still_reported`；先退出再改名、改名后再退出、改名后另标同样的字：`test_rename_pairs_place_by_place`；补建几条只有名字的特征各报 added、摘要里并成一行：`test_new_name_only_and_removed_features_and_auto_match`、`test_round_digest_reports_rename_new_features_exit_and_switch`；退出的增删、开关、pattern 定义里引用的增删：`test_exits_in_lines_outside_text_and_pattern_definition_marks`、`test_new_feature_with_auto_match_off_reports_the_switch`；走真存储（写批次、截到定格读）一例：`test_changes_read_back_from_stored_batches`。真标注拷贝上把「持续阴跌」改名（11 处主动引用一起换），求差只有一项 `name`、places 合计 11。
- 四项核对第 ①② 项读到别的特征的定义、不认自己：`test_four_checks_lists_other_feature_definitions_not_its_own`，命令行新建特征那条路：`test_cli_four_for_a_feature_not_created_yet`。
- 相关测试没有新增失败；合回前全量（两次，第二次在 `8458eeb`，含合进的票 07）只剩登记过的已知失败，没有未跑的、没有新登记的（`test-runs.md`）。改动文件新增的行里 grep `docs/research`：代码、测试、skill、spec 0 行；只有两份审查报告提到这个词（在描述 grep 结果）。两份 spec 里原有的研究目录引用没动。
- 未安排人审：照票面那一行，交第一轮改版报告。

**验证契约**：`FU-V10` 的家是票 13；本票交付摘要「定义」一节每个用到的特征带「用在：feedback 原话 n 处、positive sample 原话 n 处……」，每轮定格时数得出特征在原话里被复用了几处（真标注拷贝上：持续阴跌 feedback 原话 11 处、派发 7、阶跃阶段涨幅过大 7、回吐比例太大 4、持续放量 4、稳定 positive sample 原话 2 + feedback 原话 2，其余 1～2 处）。

**照原值做、交用户的（D24「待验证 · 用户」）**：「被引用的特征」和四项核对第 ② 项一样读全部 sample，negative sample 里的引用照 D20 单列、不进任何次数；「每一句都有去处」仍不收 negative sample。照原值做，第一个 negative sample 出现时问（今天 0 个）。

**未安排人审：** 必读范围和那一节清单是不是你要的；原因：第一轮改版报告就是你看它的地方，按报告做的改动要你在两轮之间同意，之前没有要返工的步骤。连同下面三个口径一起看：
- 框上属性标「否」也算这个 pattern 用到它（沿用原来的口径：你在这个 pattern 的样本上看过它）；
- 盲看标记原话里的引用算 feedback 这一来源（盲看标记是这个 pattern 的反馈记录），只在那里出现的特征不进清单；
- 只在 negative sample 原话里用到的特征归「只在 feedback / negative sample 原话里用到」那一组，不进清单（spec 第 10 节只列了 positive sample 原话）。

**本票自己定的（detail）**
- 别的特征的定义只列在四项核对第 ①项，不在 ② 重列。原值（票面验收字面）：「第 ①② 项读到」；新值：只进 ①；理由：R16「现在」一栏把 ①② 的来源当成一个池子，同样的行在 ② 重列没有增量，① 和 pattern 定义并列、写明那个特征的哪一段第几条更好用。
- 合并（改成已有的名字）带出的原话改字不归成一项，照常逐条报，被并的特征报一项删除：D29 只说改名，合并的去向从状态里不一定读得出（Q01）。后果：票 16 上线后，一次合并会在「上一轮以来的变化」里逐条报原话改过、issue 一节标「内容改过」；目前没有票接这件事，交用户看第一次出现时要不要另开。
- `all to text` 若把主动引用存成普通的字（不是带 prior 的退出；存法归票 10），同一轮里先改名再 `all to text` 的那几处配不上，会照报原话改字；改名逐处配对的说明里写明了按元素配。
- 「上一轮以来的变化」里的改名换字也用在了摘要 issue 一节的「内容改过」和改版报告的「改写过的反馈」（超出 D29 的字面，方向一致：改名不当成用户改写了反馈）。
- 「新建的只有名字的特征」并成一行的判据：新建、没定义、别的什么都没变（开关开着、没有退出）；不区分页面补建和画框新建（补建是票 10 的事，摘要不写页面怎么建的）。
- 回头看的触发不写程序（D25 说是会话规则；今天 0 处）。

**审查**（两份报告在 `evidence/05/`）
- 已修：改名逐处配对（审查实测出先退出再改名会多数、凭空报原话改字；我又补了改名后再退出的那一半）；新建就关着自动匹配的照报开关；摘要输出与 skill 里不写还没实现的页面补建；`pattern_changes`、`feature_changes` 过时或指错的说明；删掉没用的常量；摘要「定义」一节与检查同经 `unmapped_of`，删掉只转手的 `round_checks._unmapped`；`changes._marks` 改名 `_mark_counts`（和 `feature_checks._marks` 不再同名），`on_list` / `ON_LIST` 改名 `node_list` / `NODE_LIST_SOURCES`。
- 没改的坏味道，各一句理由：(state, history) 一起传——两个参数，调用方都要明确给名字历史，另起类型只多一层；`_state_history_at` 与 `_state_at` 并存——前者多取名字历史，后者的五处调用不需要它；「先换进改名」有三个调用点——`pattern_changes` 要数处数，另两处只要换过的旧状态，共用同一个 `renamed_old`，改版报告那条路传进已换过的旧状态时 places 为空，那条路只读样本项，说明里写明了；`_part_at` 读 `Definition` 的字段——只给四项核对显示用，挪进 `feature_definition.py` 会和同时在做的票 07 改同一个文件；`exit_added` / `exit_removed` 沿用存储里的 `exit` 键（词表 `_Avoid_: exit` 说的是出局，不是这个内部标识）；「只在 feedback 里用到的不进清单」在几处说明里重复——各给不同的读者（代码、会话、两份 spec）。
- 规格审查的 (b)：四项核对 ①② 照名字历史认旧名主动引用——与 R1「残留的旧名主动引用照改名记录认」一致，留着。

**改了的共享机制，核过的未开始票**
- 改了的：`changes.pattern_changes`（`GET /annotations/changes` 同一个函数，页面现在不读）多出特征新建、删除、改名、开关、退出、pattern 定义引用这几种条目，样本的 `note_exits`、pattern 的 `definition_lines` 不再当字段报；新函数 `changes.renamed_old`；`feature_checks.used_features` / `node_list` / `unmapped_of` / `unmapped_features`；`four_checks` 多了 `history` 参数；`round_checks._unmapped` 删掉；摘要「定义」一节的格式；改版报告的旧状态先换进改名。
- 核了未开始的票 06、08～19：没有哪一条因此变得不对。13 写「『用到』的算法和票 05 是同一个定义」照旧成立（后端有 `used_features`，页面那边怎么取归 13）；17 的「会话摘要（票 04）里这个 pattern 不再因这一处用到『放量』」照旧成立（「定义」一节同样不再列它）。

**spec 在认领之后没有改过**（认领到合回之间调度分支上只有票 07 的提交，没动 feature-unification spec）。

**改了的现行文字**（新文字）
- `.claude/skills/annotation-round/SKILL.md`：
  - 第 2 步摘要清单里「定义（pattern 与特征的原文、各特征对到哪个 node、没对到的）」→「定义（pattern 定义原文；这个 pattern 用到的特征，各带用在哪几处、定义原文、对到哪个 node，分对到 node 的、还没对到 node 的、只在 feedback 和 negative sample 原话里用到的三组，见下）」；
  - 第 2 步新加一段：「『定义』一节列的是这个 pattern 此刻用到的特征：mapping 写了的、样本收的框与属性里有的（属性标『否』也算）、pattern 定义 / sample 原话 / feedback 原话里引用了的（主动引用和自动匹配都算，退出的不算）。这些每轮都读，连同定义；别的特征（只在别的特征的定义、框的 note 里被引用的，或这个 pattern 根本没用到的）用到才读。『用到』是按此刻用在哪现算的，不存在特征上：用户今天把一个特征画成框、写进原话，下一轮它就在这一节里。其中『还没对到 node 的特征』只收框与属性里有的、positive sample 原话或 pattern 定义里引用了的；只在 feedback 原话里用到的另列一组，不进那张清单，由原话的每一句都有去处管（第 3 步）——抱怨里提到的东西不当成 app 必须认出来的一段，不为它造 node。」；
  - 第 2 步「按特征分组」每组写的「定义原文」：「（『定义』一节列过的——这个 pattern 用到的——写见上；只在别的特征的定义、框的 note 里被引用的，只在这里看得到定义）」（原来是「没画框的市场行为只在这里看得到定义」，本票之后不对了）；
  - 第 2 步新加一段：「『上一轮以来的变化』还比特征本身：新建的只有名字的特征（没写定义）并成一行、删掉的特征、改名（一次改名一项：从什么改成什么、这个 pattern 里一起换了几处主动引用，那几处不再逐条报成原话改过）、自动匹配开关、退出的增删（原话行里的、特征定义与盲看标记这类文字之外的）、pattern 定义里引用的增删。」；
  - 第 3 步摘要清单里「还没对到 node 的特征」后加「（只在 feedback 原话里用到的不在这一项）」；
  - 第 6 步自查那一句（超出票面所列，因「用到」的意思变宽了）：「核对摘要『还没对到 node 的特征』那张清单里的都对到了 node（或清单第二、三段写明这一轮不对；只在 feedback 原话里用到的不在其列）」。
- `references/checklist.md`：
  - 三段表第一段「还没对到 node 的新特征」括注改为「（摘要『定义』一节那张清单：框与属性里有的、positive sample 原话或 pattern 定义里引用了的；只在 feedback 原话里用到的不在其列；打算对到哪一块，或新加哪一块）」；
  - 「上一轮以来的变化里必须问的」pattern 定义那条末尾加「只是在定义里标了字、退出了字，或改名一起换了字的，文字没变，不算这一种；」；
  - 新加一条「**上一轮以来的变化里不出题的**：特征改名（一项写明从什么改成什么、一起换了几处）、新建的只有名字的特征、删掉的特征、自动匹配开关、退出的增删、pattern 定义里引用的增删。照新的认法读：退出的那一处、自动匹配关着的特征没标的字从此不算引用它，新标的引用从此算；清单里哪一条靠的引用因此不算了、或改指了别的特征，在那一条里写明。pattern 定义里新标或退出的引用会让那个特征进出摘要『定义』一节的清单，照这一轮的清单处理。」
- `references/market-behavior.md`：
  - 第 5 节第 1 项：「**用到它的 pattern 定义、别的特征的定义、mapping 与账本条件行**：……别的特征的定义写到它的（脚本写明在那个特征的哪一段第几条；它自己的定义写到自己的不列），问『那个特征的这一条照样成立吗』。……」；
  - 第 6 节：「一个特征的定义里写到另一个有定义的特征，到第 2 处（全部特征一起数；摘要『按特征分组』里记录种类是特征定义、被引用的那个特征写了定义的各处）：把这几处摆给用户，提议另开一次讨论，回头看要不要把一个套进另一个，这一轮不自己改。」
- `scripts/feature_check.py` 说明：four 列出「用到它的 pattern 定义、别的特征的定义（不认它自己的）、mapping 与账本条件行……写着旧名的主动引用照名字历史认。」
- `.scratch/annotation-path2/spec.md`：
  - 6.13 会话侧「读」末尾加「这个 pattern 用到的特征（mapping、样本的框与属性、pattern 定义、sample 原话、feedback 原话五个来源里出现过的，按此刻用在哪现算）每轮必读、连同定义由摘要『定义』一节带出，其余特征用到才读（`.scratch/feature-unification/spec.md` 第 10 节、R14）；」；
  - 6.13 检查「会话读齐新写法」的变化求差一句加「特征的新建与删除、自动匹配开关、退出的增删、pattern 定义里引用的增删也各报出一项，一次改名只报一项、写明一起换了几处（先退出的、盲看标记里的不算换的），」；
  - 6.13 检查「会话侧的特征核对」加「『定义』一节与轮次检查的『还没对到 node 的特征』同一个口径（用到的五个来源各一例、只有退出的一处不算，只在 feedback 原话里用到的不进，加一个属性、写进 pattern 定义或 positive sample 原话后进）」，四项核对那句末尾加「第 ① 项读到别的特征的定义、不认它自己的」；
  - 6.14 第 2 步：「pattern 定义与特征定义」→「pattern 定义与这个 pattern 用到的特征的定义（mapping、样本的框与属性、pattern 定义、sample 原话、feedback 原话里出现过的，主动引用和自动匹配都算、退出的不算，按此刻用在哪现算、不存在特征上；会话每轮必读这些，其余特征用到才读；各带用在哪几处，分对到 node 的、还没对到 node 的、只在 feedback 与 negative sample 原话里用到的三组；见 `.scratch/feature-unification/spec.md` 第 10 节）」，「上一轮以来的变化」那句末尾加「还比特征的新建与删除（补建的只有名字的特征并成一项）、改名（一次改名一项：哪个特征从什么改成什么、这个 pattern 里一起换了几处主动引用，带出的各处原话改动不逐条报）、自动匹配开关、退出的增删、pattern 定义里引用的增删（`.scratch/feature-unification/spec.md` 第 3 节、D29）」；
  - 6.14 第 3 步「还没对到 node 的新特征」→「还没对到 node 的新特征——样本的框和属性里有的、positive sample 原话里说到的、pattern 定义里用到的、mapping 写了的，只在 feedback 里用到的不进，由原话的每一句都有去处管，见 `.scratch/feature-unification/spec.md` 第 10 节」。
- `.scratch/feedback-atom-concept/spec.md`：
  - 第 5 节「上一轮以来的变化」末尾加「另比（`.scratch/feature-unification/spec.md` 第 3 节、D29）：退出的增删（行里的、文字之外的）、特征上自动匹配开关的变化、pattern 定义里引用的增删、特征的补建与删除；一次改名带出的各处原话改动归成一项（哪个特征从什么改成什么、换了几处），不逐条报成原话改过；补建的只有名字的特征归成一项。」；
  - agent 默认 D33 那一句：「一个特征的定义里写到另一个有定义的特征 2 处再重看嵌套（`.scratch/feature-unification/spec.md` D25，到了提议另开 effort）」。
- 代码说明随改：`feature_checks.py` 模块说明加「用到」一节、四项核对口径；`changes.py` 模块说明加「改名」「退出、自动匹配开关、pattern 定义里的引用」两节；`revision.py`、`round_checks.py` 相应几处。

**新起的名字**：都是会话侧代码的内部函数、字段与给会话读的摘要文字，不上界面、不进词表——`used_features`、`node_list`、`unmapped_of`、`unmapped_features`、`USE_SOURCES`、`NODE_LIST_SOURCES`（来源取 `mapping` / `box` / `pattern_definition` / `pos` / `neg` / `picked` / `blind`）、`renamed_old`；变化条目的 `change` 新取值 `added` / `removed`（特征）、`name`、`auto_match`、`exit_added`、`exit_removed`，新键 `places`、`in_line`、`prior`；摘要文字「用在：……」「只在 feedback 原话、negative sample 原话里用到的特征」「新建了 n 个只有名字的特征」。

**写到共享位置的**：无。真标注只拷到会话暂存区读和写，拷贝已删；真标注目录跑之前、之后都是 325 个文件。worktree 的 `uv sync` 因镜像 403 用了 `--offline`（`test-runs.md`）。

**人审**：无闸；上面的「未安排人审」交用户在第一轮改版报告里看。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
