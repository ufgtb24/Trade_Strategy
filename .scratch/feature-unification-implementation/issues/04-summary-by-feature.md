# 会话摘要按特征分组

Status: ready-for-agent
Progress: done
Blocked by: 01, 02, 03
Claimed: 2026-12-06 parallel-tickets ticket-04 @ worktree impl/04-summary-by-feature

## Purpose

会话读标注时，同一个特征在框上、反馈里、定义里的各处排在一起，并且分得清哪些是用户亲手标的、哪些是系统替他认上的、各写在哪种记录里。

## Source

- spec `.scratch/feature-unification/spec.md`：第 9 节默认读法表、「规则的字面必须带上记录种类」「三种次数互不相加」、两条「对不上」；第 11 节 R1、R2、R12、R16（「被引用的特征」也读 negative sample 那一半）、R20；第 12 节「退出生效」「默认读法带记录种类」；第 6 节「写着旧名的残留主动引用」会话这一侧；D16（摘要里列出重名）、D20；Testing Decisions 测试接缝第 3 项前三条。
- 现状：摘要有「按原子分组」和「被点名的特征」两节，后者只读 pattern 定义、feedback note、positive sample note。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **某句引用了哪个特征，只以票 01 的规则认出的为准**，本票不另写认法。退出、自动匹配开关取票 02 存下的，名字历史取票 03 的。
- **每一处引用都带着它写在哪种记录里**；pattern 定义、特征定义、框的 note 三种不进任何次数。防的是：pattern 定义里的「站上新平台」被读成不该买的原因，方向反了、app 照跑。
- **三种次数互不相加**：样本上有它（框、属性）、因它失败（feedback 原话里的引用）、sample 原话里说到。防的是：只在抱怨里出现的特征被当成正样本的共同点；「没有 X」被数成有 X；同一处既有属性又有原话时数两遍。
- **会话对 `annotations/` 只读**，不替用户建特征记录。
- **过渡状态要照常读得出**：票 10 合回、用户做过第一次保存之前，真标注里现有的原子都是「主动引用、却没有特征记录」。摘要把它们单列一栏、按字成组、逐处照列，不报错。票 10 之后这一栏只在晚同步、查不到的情形下出现（第 6 节「原样显示成没接上」）。
- 机制通用，代码里不出现具体特征的名字。

## What to build

- 摘要里「按原子分组」「被点名的特征」并成一节「按特征分组」：
  - 每个被引用的特征一组，带出定义（有的话）；
  - 组里每一处写明：哪条记录、记录种类、主动引用还是自动匹配、写的是旧名的标出；
  - 退出的各处、自动匹配关着的特征没标的字不出现；
  - 只认现名，残留的旧名主动引用照名字历史认。
- 读五种文字；特征定义里的不认自己。negative sample 的原话、盲看标记里的原话里的引用单列，不进任何次数（D20）。
- 三种次数各算各的。
- 两种对不上各列一小节：positive sample 的原话说到、它的框和属性里却没有的特征；一句原话引用了 X、而 X 的定义把这一天列为不算的。
- 还没有特征记录的主动引用单列一栏；重名的特征列出（D16）。
- 输出和脚本说明里的词：说那样东西的换成「特征」，说原话里那一处的换成「引用」，「被点名的特征」换成「被引用的特征」。
- 文字（随本票改）：`.claude/skills/annotation-round/` 里描述这几节摘要的各处（`SKILL.md` 第 2 步、`references/reading-feedback.md` 第 1 节、`references/market-behavior.md` 开头与第 1 节的对应句）；`.scratch/feedback-atom-concept/spec.md` 第 12 节「摘要多出的」；`.scratch/annotation-path2/spec.md` 6.13 会话侧、6.14 第 2 步里说摘要的句子。

## Scope and exclusions

- 「用到」的算法、「还没对到 node 的特征」、必读范围、「上一轮以来的变化」在票 05。
- 处理清单、轮次检查在票 06；账本在票 07；读整句的规矩在票 08。
- 框对 node、属性对 where、行首与现象时段、切法记录各条不动（spec 第 11 节开头列的那一串）。

## Acceptance criteria

- 摘要按特征分组，主动引用与自动匹配分开列，每处带记录种类；退出的一处、自动匹配关着的特征没标的字不出现（各一例）。
- 五种文字各一例；特征定义写到自己的不出现；negative sample 与盲看标记里的引用单列、不进次数。
- 三种次数各自对；同一个特征既在框上又在 feedback 里又在 sample 原话里时，三个数各是各的；pattern 定义、特征定义、框的 note 里的引用不进任何一个。
- 两种对不上各一例列得出。
- 残留的旧名主动引用进现在那个特征的组并标出；旧名指向不止一个或查不到的列在没接上一栏。
- 在现有标注的拷贝上跑：现有的主动引用全部列在「还没有特征记录」一栏、处数对（spec 量的是 9 个说法 36 处，先重数）；feedback 原话与 pattern 定义里的自动匹配进各自特征的组并标成自动匹配（spec 量的是 8 处与 2 处，先重数）；派发的定义写到自己的不出现。再在拷贝上给这些说法各补一条只有名字的特征记录后重跑：那一栏空了，各处进了各自特征的组。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：摘要按特征分组后读起来是不是你要的；原因：第一轮改版报告就是你看它的地方，按报告做的改动要你在两轮之间同意，之前没有要返工的步骤。

## Validation responsibility

- `FU-V7`（会话照记录种类读）：本票交付它要的摘要，家是票 08。

## 完成记录

2026-12-06 ticket-04。合回：`1f534cf9c6282df081cc391ef1e4cb5f775eaa01`（分支 `impl/04-summary-by-feature`；全量测过的提交 `f24283277831d669d470814bf42ddbe2403919d2`，之后只改了 `.scratch` 下的证据文字）。证据在 `evidence/04/`：`real_copy_check.py` + `real_copy_result.txt`（真标注拷贝上核数）、`test-runs.md`、`review-standards.md` / `review-spec.md`（独立审查）。

**做了什么**
- 会话摘要里「被点名的特征」「按原子分组」两节并成一节「按特征分组」，放在「定义」之后（原来「被点名的特征」的位置）。
  - 计算在 `path2_web/annotation/feature_checks.py` 的 `by_feature(state, pattern, *, history, dates)`：读五种文字，经票 01 的 `mentions()` 认引用（不另写认法），名字历史原样取 `read_annotations` 的 `name_history.by_name`。返回各特征组（三种次数、定义、各处）、没接上的主动引用（按字成组）、两种对不上、重名。底下一层 `mention_places` 给出每一处（记录、记录种类与来源、第几行、第几个主动引用、状态、现名还是旧名），票 05～07 可以直接用。
  - 渲染在 `path2_web/annotation/revision.py` 的 `_digest_features`，只凭 `state` 也能调（没比时状态写「没比」），真标注拷贝上就是这样调的。
  - 删掉 `feature_checks.named_features`、`Named`、`_pattern_texts` 和 `revision._digest_named`、`_digest_atom_groups`。
- 每组写：三种次数（样本上有它按框数、因它失败按 feedback 条数并带还在买几条、sample 原话里说到按 sample 数）；定义原文；主动引用和自动匹配分开列的各处，每处带记录种类、哪条记录、第几行（主动引用写是这一行第几个主动引用，编号同 `heads.line_atoms`，即处理清单 `atom:<记录>/<行>/<第几个>` 现在的编号）、这一行的字，feedback 原话另写行首与状态；negative sample 原话、盲看标记原话里的另列一栏、不进次数（D20、R16）。
- 组之后：没接上的主动引用（按字成组，写明是还没有特征记录还是旧名指向不止一个，组头带 feedback 还在买几条）；带行首的 feedback 里一处引用都没有的行（按行成组，沿用原「按原子分组」里这一半，升级和处理清单仍按这些组名说话）；两种对不上；重名的特征（D16）。有 feedback 还在买的组排前。

**验收逐条**
- 按特征分组、主动引用与自动匹配分开列、每处带记录种类；退出的一处、自动匹配关着的特征没标的字不出现：`test_by_feature_leaves_out_exits_and_unmarked_words_when_auto_match_is_off`；摘要一级 `test_digest_groups_by_feature_by_current_name_and_k6`。
- 五种文字各一例、特征定义写到自己的不出现、negative sample 与盲看标记里的单列不进次数：`test_by_feature_reads_five_kinds_and_counts_three_ways_apart`、渲染一例 `test_digest_feature_section_lists_kinds_asides_mismatches_and_duplicates`。
- 三种次数各自对：同一个特征既在 positive sample 收的框上、又在 feedback 原话里、又在 positive sample 原话里，三个数各是 1；pattern 定义、特征定义、框的 note 里的不进任何一个（同上第一例）。
- 两种对不上各一例：`test_by_feature_lists_two_kinds_of_mismatch`（含属性「否」不当成有、只给起点的例图按交易日算、取不到交易日列成核不了、记录在起点之前就完了的不列）。
- 残留的旧名主动引用进现在那个特征的组并标出；旧名指向不止一个、或查不到的列在没接上一栏：`test_by_feature_reads_former_names_by_history_only_for_marked_words`；摘要一级那例另验了定格之后再改名不影响这一轮（名字历史也截到定格）。
- 真标注拷贝（325 个批次文件，输入身份 sha256 `5cf7a7452e53f89cd401527d52bee45abac5fafbb08cb67517c08b95b65ad204`）上重数，和 spec 量的一致：
  - 补建之前：没接上一栏 9 个说法、36 处（feedback 原话 34、positive sample 原话 2），全是主动引用；feedback 原话里的自动匹配 8 处（派发 7、底部平稳 1）、pattern 定义里 2 处（站上新平台、放量），都在各自特征的组里、标成自动匹配；派发的定义写到它自己的一处都不出现；第二种对不上正好 3 处（CAPR f-pc-104、IXHL f-pc-94、IZM f-pc-101）。
  - 给 9 个说法各补一条只有名字的特征记录后：那一栏空了，36 处主动引用进了各自特征的组；特征定义里的自动匹配是 9 处（放量 4、持续阴跌 2、稳定 2、回吐比例太大 1，和 `FU-V5` 写的特征定义一项相同）；第一种对不上列出 RGTI s-pc-47、CAPR s-pc-105 两处说到「稳定」的 positive sample。
- 相关测试没有新增失败；合回前全量（两次，第二次在 f242832）只剩登记过的已知失败，没有未跑的测试，没有新登记的已知失败；改动文件里新增的行 grep `docs/research` 为空。

**验证契约**：`FU-V7` 的家是票 08，本票交付它要的摘要（每处带记录种类、pattern 定义里的两处在各自组里、JZ f-pc-108 的「底部平稳」是自动匹配一处）。

**未安排人审：** 摘要按特征分组后读起来是不是你要的；原因：第一轮改版报告就是你看它的地方，按报告做的改动要你在两轮之间同意，之前没有要返工的步骤。连同下面四个读法上的取舍一起看：
- 特征定义读全部特征的（特征跨 pattern 共用），不只这个 pattern 用到的；
- 框的 note 只读这个 pattern 的 sample 收的框；
- 「样本上有它」只数 positive sample 收的框（防的是只在抱怨里出现的特征被当成 positive sample 的共同点），属性标「否」的另列成没有，只在 negative sample 收的框里有它的另列、不进次数；
- 第二种对不上只看进次数的两种原话（feedback、positive sample），feedback 按它的 start～end 和例图比；盲看标记、negative sample 的原话照 D20 整句读，不在这里列。

**本票自己定的（detail）**
- 「还没有特征记录」那一栏在摘要里叫「没接上的主动引用」：它同时收旧名认不出的（Q01 定案后，盲看标记里写着被并掉特征名字的也永久落在这里），各组组头写明是哪一种（「还没有特征记录，或叫过这个名字的特征已删」/「旧名，指向不止一个特征」）。
- 只给了起点的「不算」例图沿用 `example_days`（OPEN_DAYS 个交易日），交易日取 round 文件里这只股票的；取不出日子时列成「核不了」，不悄悄跳过；记录在例图起点之前就完了的不列。
- 主动引用的序号写成「第几个主动引用」（R20），编号和处理清单现行的 `atom:` 编号一致。

**留给别的票**（摘要那两节改名后，这些现行文字已不对，按分工表归它们）
- `.claude/skills/annotation-round/references/ledger.md:96`「逐字照摘要「按原子分组」抄」：票 07（「行首上的几样」在它的文字清单里）。
- `references/reading-feedback.md:45～48`「盯名字认得准不准」一段：票 08 删（D26）。票面写的是 reading-feedback 第 1 节，实际说摘要的那一句在第 2 节（第 35 行），已改；market-behavior 第 1 节里没有说摘要的句子，只改了开头那句。
- `.scratch/annotation-path2/spec.md:1064`（作答面板画线那句「会话找「被点名的特征」」）与 `.scratch/feedback-atom-concept/spec.md:152`（第 1 节「提示」同一句）：票 13；`.scratch/annotation-path2/spec.md:1099`（侧栏「分法与组名同会话侧摘要的「按原子分组」」）：票 12；`.scratch/feedback-atom-concept/spec.md:453`（Testing Decisions）：票 19；同文件 D13「会话照摘要里「被点名的特征」找名字」：票 13。
- 四项核对第 ①② 项仍用旧的读法读 feedback、sample 原话、不传名字历史，和 `mention_places` 走同一批文字：票 05（来源）、06 可改用 `mention_places`。
- 票 08 的试读要「给现有的原子各补一条只有名字的特征记录，跑摘要」：`evidence/04/real_copy_check.py` 第 3 步就是这样做的，可照搬。
- 引了已删的 `named_features`、不能再重跑的过程脚本：`evidence/01/named_detail.py`、`.scratch/feature-unification/scripts/01-named-now.py`、`.scratch/feedback-atom-concept-implementation/evidence/04/realcheck.py`（已关票的证据与研究脚本，没改）。

**改了的现行文字**（新文字）
- `.claude/skills/annotation-round/SKILL.md` 第 2 步：摘要清单里「被点名的特征（……）」换成「按特征分组（见下）」；新加一段写「按特征分组」每组写什么、组之后有什么；「另有四节」改成「另有三节」、删去「按原子分组」一条；「话里碰到「被点名的特征」里定义是四段写法的那几个」改成「话里碰到「按特征分组」里定义是四段写法的特征」；做完的标志里「那四节」改「那三节」。
- `references/reading-feedback.md` 第 35 行：「摘要「被点名的特征」给了定义原文」→「摘要「按特征分组」给了被引用的特征的定义原文」。
- `references/market-behavior.md` 开头：「摘要「被点名的特征」一节列出这一轮话里出现了名字的特征」→「摘要「按特征分组」一节列出这一轮被引用的特征」。
- `.scratch/feedback-atom-concept/spec.md` 第 12 节「摘要（每轮读齐输入）多出的」：去掉「按原子分组的一节」「名字出现在 pattern 定义、反馈或正样本 note 里的特征（含改名前后两个名字，会话按两个名字都找）」，加上「按特征分组的一节（`.scratch/feature-unification/spec.md` 第 9 节、第 11 节 R1、R2、R12：五种文字里每个被引用的特征一组，只认现在的名字、主动引用写着旧名的照名字历史认；三种次数各算各的；主动引用与自动匹配分开列、每处带记录种类；没接上的主动引用按字单列；带行首的反馈里没有引用的行按行成组；两种对不上；重名的特征）」。
- `.scratch/annotation-path2/spec.md`：
  - 6.13 会话侧「读」：去掉「按原子分组」，末尾加「原话里的引用由每轮摘要的「按特征分组」读齐（`.scratch/feature-unification/spec.md` 第 9 节、第 11 节 R1、R2、R12：五种文字、每处带记录种类、三种次数各算各的、两种对不上），带行首的反馈里没有引用的行在那一节末尾按行成组；」；
  - 6.13 检查「会话读齐新写法」：去掉「按原子分组」和「（真标注上的摘要逐字不变）」（按特征分组一节在旧写法的标注上也出）；
  - 6.13 检查「会话侧的特征核对」：「摘要列出被点名的特征（……）」→「摘要按特征分组（五种文字各一例、特征定义写到自己的不出现、退出的一处与自动匹配关着的特征没标的字不出现、主动引用与自动匹配分开列、三种次数各自对、负样本与盲看标记原话里的单列、写着旧名的主动引用照名字历史认、没接上的按字单列、两种对不上、重名的并成一组）」；
  - 6.14 第 2 步：「名字出现在 pattern 定义、反馈 note 或正样本 note 里的特征（……）」→「按特征分组（这个 pattern 的 feedback 原话、sample 原话、pattern 定义、全部特征的定义、样本收的框的 note 里每个被引用的特征一组，和页面画线同一条认法；三种次数各算各的；主动引用与自动匹配分开列、每处带记录种类；没画框、没对到 node 的也带定义原文；没接上的主动引用按字单列；两种对不上；见 `.scratch/feature-unification/spec.md` 第 9 节、第 11 节 R1、R2、R12）」，并去掉后半「按原子分组的一节」。
- 代码说明顺手改的：`round_checks.py` 两处不再指向已删的「按原子分组」；`mentions.py` 说明里「今天的调用方不给 history」改成按特征分组会给。

**spec 在认领之后改过**（Q01 落实，6f85ff9）：重核了本票引的条款——第 0 节新红线（两台标注始终一致、不为改名合并另存记录）、第 5 节补建分新标与已存、第 6 节旧名残留照退路、D16 改成「会话摘要里列出重名，照前提不会出现」。本票的实现与这些新文字相符：名字历史照 `by_name` 原样用、被删特征叫过的名字落在没接上一栏、重名照列；只把说明里「两台机器各建了一条」的说法改成中性的「重名的几条」。

**审查**（两份报告在 `evidence/04/`）
- 已修：口径说明与 `Place` 说明用「第几个主动引用」（R20）；固定文字里统一用 positive sample / negative sample / feedback；`counted_as` 的取值、记录来源、引用状态改用常量；抽出 `_day_ref` 去掉三处重复的链接写法；`_place_line` 改按 `counted_as` 判要不要写行首与状态；反馈编号的变量不再叫 `fid`；没接上的组头带还在买并按状态排序；第二种对不上的小节标题带上记录种类；`mentions.py` 说明里 history 的调用方；只给起点的例图取不出交易日时列成核不了。
- 没改的坏味道，各一句理由：`ByFeature.unlinked`、`duplicates` 留成元组（两三个字段的对，`ByFeature` 说明里写明了形状，另起类型只多一层）；渲染的几个私有函数之间一起传 `ctx_link`、`now`、`cuts`（`_digest_features` 里的闭包已收拢，再起一个上下文对象只服务三个私有函数）；`_PLACE_KIND` 与 `counted_as` / `aside` 分开（前者是显示用的说法，后者是算不算次数，两件事）。

**改了的共享机制，核过的未开始票**
- 改了的：`feature_checks.named_features` 删掉，换成 `by_feature` / `mention_places`；摘要两节换成一节；`round_digest` 给这一节传名字历史与交易日。
- 核了未开始的票 05～19：没有哪一条因此变得不对。05 写的「不改摘要按特征分组那一节（票 04）」照旧成立；06、07 的组键与账本都按特征编号，`by_feature` 的组带着编号。

**新起的名字**：都是会话侧代码的内部字段与摘要里给会话读的小节名，不上界面、不进词表——`Record`、`Place`、`FeatureGroup`、`Unboxed`、`ExcludedDay`、`ByFeature`；`counted_as` 取 `failed` / `said`，记录来源 `picked` / `blind` / `pos` / `neg`，`aside`；小节「按特征分组」「没接上的主动引用」「没有引用的行」「对不上：……」「重名的特征」。

**写到共享位置的**：无。真标注只拷到会话暂存区读和写，拷贝与临时脚本已删；真标注目录跑之前、之后都是 325 个文件。

**人审**：无闸；上面一条「未安排人审」交用户在第一轮改版报告里看。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
