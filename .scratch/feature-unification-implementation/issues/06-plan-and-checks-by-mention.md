# 处理清单与轮次检查按特征与引用

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-06 @ worktree impl/06-plan-and-checks-by-mention
Blocked by: 04

## Purpose

系统认上的每一处引用，会话都得在处理清单里交代去处；会话凭自己的理解加出来的引用过不了检查；pattern 定义带上引用之后，会话代写和核对都不会把引用弄丢。

## Source

- spec `.scratch/feature-unification/spec.md`：第 11 节 R5（清单一侧）、R6、R7、R9、R18；第 12 节「会话不自己加」「退出生效」；D23、D27、D28；Testing Decisions 测试接缝第 3 项「检查」一条、第 4 项。
- 现状：「每一句都有去处」的单位是句和原子；清单里的编号是 `atom:<记录>/<行>/<第几个>`、组是 `atom-group:<字>`；出局核对逐字比 pattern 定义原话。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **会话不自己加引用**：清单、报告里写「某条记录引用了某特征」时，这一处必须在票 01 的规则认出的清单里。会话觉得一段字面不同的话说的是某个特征，可以写「我觉得这句说的是 X，但没算成引用它」。防的是：会话凭自己的理解把两样东西连起来，用户在页面上看不到这条线。
- **去处的单位是句和引用**：主动引用、自动匹配都要有去处，退出的不算；只管这条检查今天管的记录（feedback、盲看标记、positive sample），pattern 定义、特征定义、框的 note 里的引用不要去处（D28）。
- **用户分开的两个特征，会话不自己合**：反方向题的对象是同一个特征的各处引用。
- **D27 先重数**：清单里旧写法（`atom:`、`atom-group:`）的存量 2026-12-06 是 0。仍是 0 就不留旧写法；不是 0 就归 `owned`，开问题文件，照 D27 接到特征上、照旧读得出。
- pattern 定义的纯文字是出局核对的依据，带引用的那份只是多一层标注：比之前先压回纯文字（D23）。

## What to build

- 「每一句都有去处」按引用核；清单里一处引用的编号照旧按「记录 / 行 / 第几个」，自动匹配的处也有编号；组键换成特征编号（R5、R6）。
- 新检查：清单里写的引用不在认出的清单里就拦；「我觉得……但没算成引用它」放行（R9）。
- 按组处理与升级、反方向题：对象从同一个原子换成同一个特征的各处引用（R7）。
- pattern 定义带引用后：出局核对先压回纯文字再逐字比；会话代写 pattern 定义的脚本原样保留没动到的引用；比两版定义同理（R18）。
- 文字（随本票改）：`.claude/skills/annotation-round/references/checklist.md`（三段清单、升级、出题、存下清单、K1）、`references/between-rounds.md` 里代写 pattern 定义的一步、`scripts/check.py` 的说明；`.scratch/feedback-atom-concept/spec.md` 第 12 节 K1 的单位与「按组处理与升级」、第 13 节拦放表里写原子的三行、Solution 与 User Stories 里「每个原子有去处」各句、agent 默认 D15、D17、D24、D40。

## Scope and exclusions

- 账本与 `scripts/ledger.py` 在票 07；读整句、报告怎么写在票 08。
- pattern 定义里标字的页面在票 17；本票用存储里构造的带引用的 pattern 定义来测。
- 四项核对第 ④ 项、框对 node、行首各条不动。

## Acceptance criteria

- 「每一句都有去处」：一处自动匹配没有去处被拦，给了去处通过；退出的一处不要去处；pattern 定义、特征定义、框的 note 里的引用不要去处。
- 没接上的主动引用（还没有特征记录的、旧名查不到的）没有特征编号，但照样要有去处：按处编号给，不走特征组；漏了被拦（一例）。
- 清单里写了一处认出的清单里没有的引用，被拦；写「我觉得这句说的是 X，但没算成引用它」，放行。
- 用特征组一次覆盖组里各处的写法通过；同一个特征的几处引用落在不同 node 上时，反方向题照出。
- pattern 定义带引用时：出局核对照纯文字比、结论和不带引用时一样；代写脚本改其中一句后，别处的引用原样在，存储不拒收；比两版定义不把「多了一处引用」报成字改了。
- D27 的重数结果写进完成记录；不是 0 时问题文件已开。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- `FU-V9`：家是票 12，本票交付反方向题对着同一个特征的各处引用出。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。

## 完成记录

2026-12-06 ticket-06。合回：`fddfddb336e8e29ae59262b9156816c86d6ed90a`（分支 `impl/06-plan-and-checks-by-mention`；全量测过的提交 `4c4aa516a488633eae1cb28db9f5ce6f351ba7a3`，之后只改了 `.scratch` 下的测试记录）。证据在 `evidence/06/`：`real_copy_check.py` + `real_copy_result.txt`（真标注、真清单拷贝上核数，含 D27 重数）、`test-runs.md`、`review-standards.md` / `review-spec.md`（独立审查，末尾各有一节「处理」）。

**做了什么**
- 处理清单的编号（`plan_marks`）：一处引用写 `mention:<记录编号>/<行号>/<第几处>`，「第几处」在一行里按位置数全部没退出的引用（主动引用连同没接上特征的、自动匹配的），和摘要、报告里的号是同一个；`feature-group:<特征编号>` 一次覆盖这一轮里这个特征在 feedback（全部来源）、盲看标记、positive sample 原话里的全部各处；升级写 `escalate:<组名>`，特征组的组名就是特征编号。旧的 `atom:` / `atom-group:` / `escalate:atom:` 拒收并说明换成哪种（D27 重数是 0，不留旧写法）。
- K1「每一句都有去处」按引用核（`round_checks._sentence_needs`）：每处主动引用（含没接上的）、自动匹配各要一个去处，退出的不要；一行去掉引用后还剩字的另要 `text:`（自动匹配认出的字算引用，不算引用之外的字；退出的字算普通的字）；旧写法 note 里认出的引用同样逐处要。pattern 定义、特征定义、框的 note 不在要逐句核的记录里，里面的引用不要去处。
- R9：清单里 `mention:` 指的那一处不在认出的清单里、或 `feature-group:` 指的特征这一轮在要逐句核的记录里一处都没被引用，拦下，说明里给出「我觉得这句说的是 X，但没算成引用它」、那一句照普通的字给去处的写法；照这样写的放行。审查后补上报告一侧：走完（finish）时报告草稿里写的这两种编号同一个核法（`report_mention_problems`；编号只取 ASCII 字母数字与 `/` `-` `_`，后面紧跟的汉字不算进去，`mention:<…>`、`mention:…` 这种说明写法不算编号）。只用话写、不带编号的「某条记录引用了某特征」机器查不出，由会话照 checklist 交代。
- 按组处理与升级（`heads.group_places`，升级、标准化时的旧 issue 对应、改版报告「各组现在」、摘要都用它）：一行里每处接上了特征的引用进以特征编号为名的组（一处同时在几组；重名的几条特征并成一组、组名取第一条的编号）；一行里没有接上特征的引用（没有引用，或只有没接上的主动引用）按这一行成组；旧写法照旧按 issue。「接受」的豁免判「这一组所在行改过」之前，答题那一轮的状态先换进改名（票 05 的 `changes.renamed_old`），改名一起换的字不算改过。
- 反方向题（R7）：摘要「按特征分组」里一个特征的各处挂的 node 不同时点出「各处挂的 node 不同：`step`（f-… 第 1 行、…）；`new_plat`（…）。看图是不是同一件事；是两种样子就进第二段出反方向题，不自己拆开或合并」；checklist 的出题一节照它写。做成摘要提示，不做阻断检查。
- 摘要与报告：「逐行的行首」每行列各处引用（号、主动引用或自动匹配、接上的特征）与引用之外的字；「没有原子的行」换成「按行成组的行」（同 `group_places` 的行组）；改版报告「会话读出、没记成你的」的第一项换成「每处引用按哪段读」。
- R18：新模块 `path2_web/annotation/pattern_write.py`（`rewrite`），skill 脚本 `write_definition.py` 改用它：新的纯文字换进去，没动到的主动引用、退出按位置带过去（先按行对齐，重复的行按次序配；改了的几行再按字对齐，标记的字整个落在没改的那一段里才带），落在改了的字上的逐处列在预览里（`--write` 之前告诉用户）；一处都不剩时不带 `definition_lines`；新文字里有回车符时一处都不带。纯文字和现在一样就是没有变化、不写。出局核对本来就读纯文字 `definition`、比两版（票 05 的 `pattern_changes`）只比纯文字，各加测试钉住。
- 文字：skill、两份 spec 见下「改了的现行文字」。

**验收逐条**
- 自动匹配没有去处被拦、给了通过；退出的不要；pattern 定义、特征定义、框的 note 里的引用不要：`test_k1_auto_matched_mention_needs_a_place_too`、`test_k1_exits_and_other_records_need_no_mention_places`。
- 没接上的主动引用逐处给、漏了被拦：`test_k1_unlinked_mentions_need_places_one_by_one`。
- 写了认出的清单里没有的引用被拦，「我觉得……但没算成引用它」放行：`test_k1_session_does_not_add_mentions`；对不上的几种说明（多写一处、没有那一行、没被引用的特征组、不存在的特征）：`test_k1_feature_group_covers_every_place_in_the_round`；报告一侧：`test_finish_report_mentions_must_be_recognized`。
- 特征组一次覆盖组里各处：`test_k1_feature_group_covers_every_place_in_the_round`（两条反馈、正样本，主动引用和自动匹配）；同一个特征几处落在不同 node 上时反方向题照出：`test_digest_points_out_places_of_one_feature_on_different_nodes`（摘要点出；出题本身是会话照 checklist 做，机检的是摘要这一半）。GOVX：`test_k1_govx_mentions_and_the_words_outside_them`。升级按特征组：`test_escalation_counts_by_feature_group`、`test_escalation_lines_with_only_unlinked_mentions_group_by_line`、`test_escalation_group_exemption_reads_the_group_lines`（含改名不算改过）。旧编号拒收：`test_atom_tokens_no_longer_accepted`。
- pattern 定义带引用：出局核对照纯文字比、结论和不带引用时一样：`test_outbound_definition_with_mentions_compares_plain_text`（带、不带引用两种参数）；代写改其中一句后别处的引用原样在、存储不拒收（经真 `append_batch` 写进临时标注目录、读回后认引用照样认出）：`test_cli_rewrites_one_sentence_and_keeps_the_rest`，另有 `test_untouched_marks_are_carried_and_touched_ones_dropped`、`test_lines_added_deleted_and_repeated`、`test_cli_dropped_marks_listed_and_same_text_is_no_change`；比两版不把多一处引用报成字改了：`test_comparing_two_versions_does_not_read_a_new_mention_as_changed_words`。
- D27 重数：0，不开问题。三份处理清单（拷贝的 sha256：`new_step/2026-11-16-1.plan.md` `7c70b38bcf6f77b3dcd908458766e519a67e3abe7eb7b6353d76c28214e64b81`、`2026-11-16-2.plan.md` `7b63a6baea083e8a5219b07aa874d21ccb29985f738ab4bf8cb3224a935f38c7`、`2026-11-19-1.plan.md` `d98c3aa5c87a0fdd2411d86d897a03e5769b55b13e78b8c7b41a0f65c0e83d9f`）里 `atom:`、`atom-group:`、`escalate:atom` 都是 0 处；账本 `path2_apps/new_step/mapping.yaml`（sha256 `6ae5f35900003ac56ac55d7fa691f788435f33695265e6677e7dde7d8307bce3`）里连同「出自原子」也是 0 处。11-16 的两份清单没有出局清单块、解析不过，改动之前的 `plan_marks` 同样不过（脚本逐份对照），与本票无关；升级认「答题那一轮」时本来就跳过读不出的清单。
- 真标注拷贝（输入身份 sha256 `5cf7a7452e53f89cd401527d52bee45abac5fafbb08cb67517c08b95b65ad204`，325 个文件，同票 04、05）：今天 36 处主动引用（9 个说法）都还没有特征记录、8 处自动匹配（派发 7、底部平稳 1）；原来 9 个原子组的 31 处（反馈 × 行）在新分组里一处不丢（那几行按行成组，同一行另有派发的同时在派发组）。补建 9 条只有名字的特征（模拟票 10 之后）再算：原来每个原子组的各处都在同名特征的组里，K1 要的 44 处引用去处都能用 `feature-group:` 一次覆盖。
- 相关测试没有新增失败；合回前全量只剩登记过的已知失败，没有未跑的、没有新登记的（`test-runs.md`）。改动文件新增的行里 grep `docs/research` 为 0；两份 spec 里原有的研究目录引用没动。
- 无人审：全部机检，没有人审闸。

**验证契约**：`FU-V9` 的家是票 12；本票交付反方向题对着同一个特征的各处引用出——摘要点出「各处挂的 node 不同」，checklist 写明照它出题、不自己拆开或合并。没在真标注上数今天有没有这样的组。

**本票自己定的（detail）**
- 编号的名字 `mention:` / `feature-group:`；「第几处」统一按位置数全部没退出的引用（没接上的主动引用也占号），摘要、清单、报告同一个号。
- 引用之外的字不含自动匹配认出的字（那几个字已作为一处引用要去处）；旧写法 note 里认出的引用同样逐处要去处（行号照 note 的行）。
- 只有没接上的主动引用的行按行成组（否则这一行在升级里没有组、会漏数）；重名的几条特征并成一组、组名取第一条的编号，K1 写其中任一条的 `feature-group:` 都算。
- `feature-group:` 覆盖的范围是这一轮要逐句核的记录（feedback 全部来源、盲看标记、positive sample）。
- R9 的拦截落在编号上（清单和报告）；不带编号、只用话写的说法查不出。
- 反方向题做成摘要提示、不做阻断检查：是不是两种样子要看图，程序判不了。
- 改名不作废升级的「接受」豁免（超出票面；方向同 D29：改名不是用户改写了反馈）。
- 代写定义：落在改了的字上的标记不带（不按字查表补回别处），改后的字照认引用的规则现认；一处不剩时不带 `definition_lines`；新文字有回车符时一处不带。
- 真标注核数用补建 9 条只有名字的特征模拟票 10 之后的状态（只在拷贝上）。

**审查**（两份报告与处理在 `evidence/06/`）
- 已修：R9 补上报告一侧（见上；最初取编号时只排除一串标点，编号后面紧跟汉字会被吞进去误拦，合回前收紧成只收 ASCII 字母数字与 `/` `-` `_`，测试放行一半加了这几种写法）；D27 重数补数账本、改动之前的解析对照改由脚本自己算；认引用的 `features`、`history` 在 `group_places`、`issue_map`、`_digest_lines` 改成必传（漏传不再悄悄全按行成组）；`round_checks.record_places` 改名 `places_by_record`（和 `feature_checks.record_places` 不再同名）、参数 `record_mentions` 改名 `by_record`；round_checks 里五处「取这一行的引用」收成 `_line_places`；mention: 的核对抽成清单与报告共用的 `_mention_problem`，连写两次的调用随之去掉；`plan_marks` 说明里会过时的「清单里没有这种存量」删掉；revision 说明与前端三处说明不再说分组同侧栏，前端测试去掉对已改名后端测试的引用、标题不再说和会话侧相同；证据脚本补 docstring、不再从给人看的文案里解析数据。
- 没改的坏味道，各一句理由：三处「先推记录种类再取引用」——各取各的那一份记录，抽出来只省一行；两套引用的说法——一份给检查的报错、一份给摘要，格式不同；features 与 history 成对传——它们就是 `mentions()` 认引用的输入，并成一个类型要改到票 01、04 的共用接口；组的种类靠 `n is None` 认——这是 `group_places` 说明里写明的输出约定；`"mention"` 等前缀是字面量——和 `line` / `text` / `stretch` 一样，只有要在别处拼的 `feature-group` 有常量；`_line_outside`——把取一行的字和去引用两步合起来，三处调用。
- 规格审查的 (b)：改名不作废豁免、`standardized.issue_map` 多透传特征清单与名字历史（拆票文档写它「不动」，按特征分组要用），照留。

**改了的共享机制，核过的未开始票**
- 改了的：`feature_checks.Place` 的 `nth` 换成 `n`（这一行第几处引用，自动匹配也占号）与 `at`（在这一行里的起点）；新函数 `feature_checks.record_places`、`outside_text`；删掉 `heads.line_atoms`、`heads.outside_text`；`heads.group_places` 的分法与签名（`features`、`history` 必传）；`standardized.issue_map` 签名（同上）；`plan_marks` 的编号（`mention_token`、`feature_group_token`、`escalate_token`；删掉 `atom_token`、`group_token`）；`round_checks` 新 `places_by_record`、`report_mention_problems`，`finish` 多核报告里的编号；摘要「逐行的行首」的格式、「按行成组的行」一节、「按特征分组」多一项「各处挂的 node 不同」；改版报告「会话读出、没记成你的」第一项；新模块 `pattern_write`；`write_definition.main(argv=None, cfg=None)`。前端只改说明与一条测试的标题，不改行为。
- 研究目录里用 `heads.line_atoms` 的脚本（`.scratch/feature-unification/scripts/01-named-now.py`、`01-ledger-atoms.py`）和按两个参数调 `standardized.issue_map` 的旧证据脚本（`.scratch/feedback-atom-concept-implementation/evidence/23/scripts/one_item_check.py`）不能照原样重跑了；没改它们。
- 核了未开始的票 08～19：没有哪一条因此变得不对。给后面的票的事实：12 写「没有引用的行按行成组」，会话侧另把只有没接上的主动引用的行也按行成组（Q01 之后被并掉的名字永久没接上），侧栏怎么处理由 12 定；12 会重写本票改过说明的 `annotate/feedback.ts`、`FeedbackPage.vue`、`annotate.feedback-groups.spec.ts`。17 引用「票 06 的代写脚本」照旧成立（`write_definition.py` + `pattern_write`）。08 在报告里写 `mention:` / `feature-group:` 编号时，走完会按定格时认出的引用核；原子反馈 spec 第 12 节「改版报告多出的」里的「每个原子按哪段读」（08 的范围）——报告这一项已改成「每处引用按哪段读」。19：skill 里余下的「原子」字样（SKILL.md 12 处、line-heads.md 等）本票没动。
- 过渡期：票 10 补建特征记录之前，真标注里的主动引用都没接上，K1 要逐处写 `mention:`（今天 36 处），升级里这些行按行成组；账本里升级题的回答按组名认（`round_checks._answers`），补建之前答在按行成组的组名（`f-…/<行>` 或共享标识）上的，补建后那几行进了特征组、组名换成特征编号，接不上、会重问一次（今天账本里的升级回答写的都是旧 issue 名 i-pc-1～3，经标准化时的旧 issue 对应按当时的特征现算到新组上，不受影响）；票 12 之前侧栏仍按原子成组，和会话侧的组名不同（前端说明已写明）。

**spec 在认领之后没有改过**（认领 `c29fe63` 之后调度分支上没有新提交）。

**改了的现行文字**
- `.claude/skills/annotation-round/references/checklist.md`：三段清单（每一句、每处引用都要去处；新加「会话不自己加引用」一条，清单和报告都算）；行首归段一条的单位换成「引用 + 所在行的原话」，第二段加「同一个特征的几处引用是两种样子（反方向题）」；分组的定义换成按特征；升级一节组名换成特征编号；升级题文字；反方向题一条改成对着同一个特征的各处引用；「存下清单」的编号写法（`mention:` / `feature-group:` / `text:`，旧写法被拒，`escalate:<组名>`）；K1 表那一行。
- `references/between-rounds.md` 第 4.2 步：代写 pattern 定义只写纯文字，没动到的引用和退出由脚本原样带上，落在改了的字上的在 `--write` 之前告诉用户；比较只比纯文字。
- `scripts/check.py` 说明：`plan`、`escalation`、`finish` 三处。
- `.scratch/feedback-atom-concept/spec.md`：Solution 第 8 条、User story 66、第 12 节 K1 表那一行与「K1 里『每一句、每处引用』按什么单位核」整段、「按组处理与升级」、第 13 节拦放表 GOVX 与持续放量两行、agent 默认 D15、D17、D24、D40。
- `.scratch/annotation-path2/spec.md`：6.13 检查「会话核新写法」（按引用与引用之外的字核、R9 拦与放、升级按特征组、pattern 定义带引用只比纯文字）；6.14 第 2 步「逐行的行首」（每处引用与引用之外的字）。
- 代码说明随改：`round_checks.py`、`plan_marks.py`、`heads.py`、`feature_checks.py`、`revision.py`、`standardized.py` 的模块与函数说明。

**新起的名字**：都是会话侧的编号、内部函数与给会话读的摘要文字，不上界面、不进词表——清单编号 `mention:`、`feature-group:`；`Place.n` / `Place.at`、`record_places`、`outside_text`、`places_by_record`、`report_mention_problems`、`pattern_write.rewrite` / `Mark` / `Rewrite` / `mark_lines`；摘要文字「按行成组的行」「各处挂的 node 不同」「每处引用按哪段读」。

**写到共享位置的**：无。真标注与各轮清单只拷到会话暂存区读和写，拷贝已删；真标注目录跑之前、之后都是 325 个文件。worktree 的 `uv sync` 因镜像 403 用了 `--offline`（`test-runs.md`）。
