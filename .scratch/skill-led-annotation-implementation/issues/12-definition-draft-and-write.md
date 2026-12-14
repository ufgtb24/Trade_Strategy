# 写进定义：起草题、他点「好」就写、会话代写的批次带标记、出处逐字核

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-12 @ worktree impl/12-definition-draft-and-write
Blocked by: 01, 03, 05

## Purpose

「这个 pattern 该怎样」的话只住在定义里：写进去之前他看得到新句、被换掉的旧句、出处原话和会话加的字，点「好」才写、当轮就能用；事后看得出哪条是他写的、哪条是会话起草他同意的。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§2.5 全节（含规则二与拦 / 放例子）；§2.2 第 1 住处；§7.1「定义上看得出出处」；用户故事 44～46。
- D11、D16、D32。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第二节「红线 4：写定义只在两轮之间」那行。

## Inherited Direction

- 共用执行边界全部；脚本只在标注副本上跑（01 的参数）。
- **只经现有的写定义脚本写，他点「好」才写**；起草题摆新句、被换掉的旧句、每处出处原话与标出的「会话加」的字；同一次谈话的几处合成一道题（§2.5）。防：定义写错了平时看不出，app 和核对都照着错的定义走。
- **写的时机放开到开着的轮**：答题那一步点了「好」，同一轮改版中写（D32，`owned`，25 上线前告诉他）。
- **会话代写的批次带「会话代写、他点了好」的标记**，连同起草题编号；改了什么的计算据此把它和他自己的改动分开（D16，`owned`）。防 C 类：会话的话被下一轮当成他的新改动读回来。
- **规则二**：每处出处原话写之前到它所在处逐字找到——页面上写的到标注里找，对话里说的到这次对话的记录里找（03 的共用函数）；只在写入当时核（D11）；出处日期写说这话的那天，不写记账那天。
- **写定义脚本原样带上引用与退出**（现有，防 Q 类），不改这部分。
- 新批次标记两台读得了、旧批次重放逐键不变（共用边界 10）。

## What to build

- 起草题题型：新句、旧句、每处出处原话、标出会话加的字；作答「好 / 不好」可附一句话（照 05 的接口加题型）。
- 两个写定义脚本：接受起草题编号；写前核规则二；写的批次带标记；去掉「只在两轮之间」的时机限制。
- 改了什么（`changes.py` 一带）把会话代写的批次和他自己的改动分开列。
- 页面上的定义显示每条出处：他写的 / 会话起草他同意的；已有条目照 D16 认，认不出的按他写的算。
- `references/between-rounds.md` 里写定义那段改成新做法。

## Scope and exclusions

- 一句话该不该写进定义、挂在哪个特征下、盖不盖旧句由 13 判；迁移时要起草的句子由 23 出。

## Acceptance criteria

- [ ] 规则二（标注副本上）：起草句里有他没说过的字却没标「会话加」→ 拒；出处原话在标注和这次对话记录里都找不到 → 拒；他点了「好」、出处逐字找得到、会话加的字都标了 → 写成。
- [ ] 写进的批次带标记；改了什么把它单列、不算他的改动；页面上那条显示会话起草（e2e，临时后端）。
- [ ] 开着的轮里也能写（不再被时机限制拦）。
- [ ] 现有标注副本重放逐键不变；旧版代码读到带标记的批次时的行为按共用边界 10 写明。
- [ ] 无人审：他对每一句点「好」是流程本身；D16、D32 的告知在 25。

## Validation responsibility

- 无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）；D16、D32 的「上线前告诉他」照 spec 放在 25。

## 完成记录

合回提交 `87f260b8`（本票分支尖 `70ffcd0d`）。全量与页面测试挑选在 `771b2a03` 上跑（调度分支到 `e6edd6f1` 已合进来，含票 08）；之后一个提交只改测试文件（页面测试挑选逼出的）与证据，照规矩只重跑了改到的和导入它们的测试文件。证据在 `evidence/12/`：`compat.md`（副本重放逐键不变、旧代码读到新东西、规则二在现有定义上的表现、标记出现以前的会话代写批次）与它用的 `compat.py`、`rule2_calib.py`、`legacy.py`；`review-standards.md` / `review-spec.md`（两轴审查原文，处理见下）；`tests.md`。

**做了什么**

- 存储（`path2_web/annotation/store.py`，模块说明「会话代写的批次」）：批次文件顶层可带 `drafted: {question}`——会话代写、他点了「好」，连同起草题题号。只认一条改 pattern 定义或特征定义、不删、题号写法对的批次，别的拒收（`bad_drafted`）；`append_batch(..., drafted=)` 写它；状态里有才出 `drafted`（每批 batch、question、kind、id、before、after）；`batch_changes` 带上它。回答记录的 value 多 `approve` / `reject`（起草题点「好 / 不好」）。配置键 `drafted_legacy`（批次名列表）把标记出现以前会话代写的批次认作会话代写（题号为空）。
- 起草题（`path2_web/annotation/questions.py` 题型 `draft`；`path2_web/annotation/draft.py` 一处的形状、摆给他看的几处、规则二、写的时候的核对）：
  - 一道题几处，一处改一个 pattern 定义或特征定义；摆给他看的 pieces：pattern 定义按行比，特征定义按条比；新建特征、旧写法第一次改成四段写法的，旧全文一处、新版每条一处，各带这一条的出处与会话加。
  - 规则二：出处原话逐字找得到（页面上写的 `f-` / `s-` / `r-` 记录、`对话 <他说的那天>「…」` 到对话记录里找并核日期、账本、`旧定义「…」`），新句里他没说过的字（连着不到 2 个字出现在原话里）都标了会话加，会话加的字在新句里找得到；pattern 定义有改动（删字也算）就要有出处；特征定义另过 `feature_write.check_definition` 全部核对。摆题前核一遍（不过不摆），写的时候再核一遍（以这一遍为准，D11）。
  - 写的时候（`draft.write_problems`）：同一道题里别的几处（已经照这道题写进去的除外）起草之后没改过、也过得了规则二，才写这一处。只核这两样：另一处有冲突或没同步到的修改、过不了存储的白名单，或两条命令之间他又在页面上改了，仍会只写进一处（between-rounds.md 写明先请他在页面上处理，再接着写剩下的）。
- 两个写定义脚本：写必须带 `--question`（他在页面上点了 `approve` 的起草题；对话里说「好」不算，skill 文字写明请他去页面上点），只写题里那一版，起草之后定义又改过不写，写过了不重写；写的批次带标记；不再看轮次（D32）。新参数 `--transcript`、`--mapping`（pattern 定义那个脚本也加了）、`--rounds-dir`；文本文件带 `--question` 时可以不给。写特征定义不再提示「账本接着写」（新账本没有这种记法），改为增删条目时报「这是这个特征会话代写里第几次增删条目」（数带标记、增删过条目的批次），第三次起提醒回头看释义。
- 摆题命令：`questions.py place <P> --type draft --draft <yaml> [--transcript …] [--mapping …]`，摆之前过规则二。
- 改了什么（`changes.pattern_changes`，GET /annotations/changes 同一个函数）：会话代写的每一批单列一项 kind `drafted`（id 题号、batch、target、of、items），不算他的改动；同一个定义他先改、会话写、他又改的，他的两段照报。
- 定义逐行出处（新模块 `path2_web/annotation/authorship.py`；GET /annotations 带 `drafted_lines`，有才出）：会话代写的行带题号；他后来改了字的那一行算他写的。
- 页面：答题那一块摆起草题（每处 `pattern` / `feature` / `new_feature` 加名字，`old` / `new`，会话加的字加双下划线，`source`；`approve` 推荐、排第一，`reject`、`drop` / `later`，不看图就答得了）；features 页、selection 页的特征定义（`DefinitionField`）有会话起草的行时一行一块、那几行标 `drafted`，悬停说是哪道起草题；pattern 页 definition 下面一行 `drafted` 列会话起草的行号（字在编辑器里，不再列一遍）。没标的：定义浮窗（`DefinitionPanel`，点引用打开的那个）照旧整段显示。
- skill 文字：`references/between-rounds.md` 第 4 节「写进定义」改成新做法（起草、起草题的 YAML 与摆题命令、读回 `approve` / `reject`、写的步骤），第 5 节末条改成数带标记的批次；`references/questions.md` 只改一句（起草题的摆法与读回指到 between-rounds.md）；SKILL.md 改说明索引里 between-rounds.md 一行、删「还没做出来的」里 12 一行。

**验收**

1. 规则二：`tests/path2_web/test_annotation_draft.py`——没标会话加的字拒（「之内」「大半」）、标了放；单个碰巧相同的字不算说过；只删字也要出处；出处在标注和对话记录里都找不到拒、逐字找到却不是那天说的拒、页面上写的找得到放；特征定义每条只拿自己的出处比；写的时候对话记录没了照拦；他点了「好」、出处找得到、会话加都标了写成。另在真标注副本上拿两条现有特征定义过了一遍（`compat.md` 第 3 节）。通过。
2. 带标记、改了什么单列、页面显示会话起草：`test_write_while_a_round_is_open_marks_the_batch`、`test_changes_list_drafted_batches_apart_from_his_edits`、`test_line_authors_follow_later_edits`；e2e `questions-draft.spec.ts`（临时后端：摆两处的起草题 → 点 approve → 两个脚本带标记写 → 改了什么只有两项 drafted → pattern 页列出会话起草的行号、放量 5 行里 4 行标 drafted）。通过。
3. 开着的轮里也能写：`test_write_while_a_round_is_open_marks_the_batch`（轮次目录里有定格了还没交还的一轮）。通过。
4. 副本重放逐键不变、旧代码的行为（`compat.md` 第 1、2 节）：346 个批次的真标注副本，新旧代码读出整个结果的 sha256 相同（`f359bd55…`）。旧代码（分叉点 `c95a09f1`）读到带标记的批次、`approve` 回答记录都整个目录报错并点名那个批次文件（不读错、不悄悄少读）；起草题在旧代码的题目清单里报成读不出的文件「题型 'draft' 这份代码不认识」，其余题照常。没用新功能时写出的批次与以前一样。
5. 无人审：他对每一处点「好」是流程本身；D16、D32 的告知在 25。

**改了的共享机制（给后续票）**

- 写定义脚本只认他点了 `approve` 的起草题：任何直接 `--write` 的调用都不行了（本票已改 e2e 辅助 `path2_web_ui/e2e/patternDefinitionOf.py`）。测试里搭起草题用 `tests/path2_web/draft_helpers.py`；`patternDefinitionOf.py` 按路径载入它（环境里另有叫 `tests` 的包），按改动挑测试的脚本多半看不见这条依赖：改 `draft_helpers.py` 时连 `pattern-definition-mentions.spec.ts` 一起跑。
- store：批次顶层 `drafted`、状态 `drafted`、`append_batch` 的 `drafted` 参数、拒收码 `bad_drafted`、回答记录 value `approve` / `reject`、配置键 `drafted_legacy`。
- questions：题型 `draft`（字段 topic、parts、可选 transcripts、text、round）；`find`、`unapproved`、`draft_part`。
- feature_write：出处多了 `s-` / `r-` 记录与 `对话 <日期>「…」` 两种；`source_problems` 公开；`check_definition` 多 `transcripts` 参数。
- changes：kind `drafted` 的项。摘要（`revision.round_digest`）的「上一轮以来的变化」按通用写法把它写成一行「drafted `q-…`：`definition`」——分开了，但看不出改了哪个定义（revision.py 不归本票，见给 21 的条文）。
- api：GET /annotations 的 `drafted_lines`。
- 账本（08）读到起草题的作答：`page_values` 按题号列成 `answer <题号>` = approve / reject（`ledger.py show` 看得到），不进反馈状态，旧格式、新格式会话段都不报错（`test_ledger_shows_draft_answers_as_page_values_and_ignores_them_for_status`）。会话用 `ledger.py say answer <起草题> --value approve` 会被拒（按选择题核取值），与「只认页面上点的」一致。
- 账本：「已写进定义」不再记进账本（标注里的标记就是记录）；「第三次增删条目」改数带标记的批次。核「账本 …」出处的 `draft.ledger_rows`（原 `write_feature_definition._ledger` 挪来）与 `feature_write._ledger_quotes` 仍只读旧格式会话段：新格式账本上读成空，这种出处一律找不到、拦下（不会放错）；08 列的旧格式读者之一，见给 09、23 的条文。

**agent 默认与自己定的**

- `MIN_RUN = 2`（连着至少 2 个字一起出现在原话里才算他说过）：待验证 · 检查。`compat.md` 第 3 节在两条现有特征定义上核过：派发（会话转述较多）拦下 12 处，全是会话换的说法或补的词；大涨转下跌（全是他的原话）零误拦。孤字「的」「地」会被拦，真用起来常拦虚词再放宽。
- D11：照做；另在摆题时先核一遍，免得他点了「好」才发现写不进去。
- D16：标记形状 `drafted: {question}`；旧批次本票不替他认，`drafted_legacy` 留空（认出的三批见下「写到共享位置的」与给 25 的条文）。
- D32：写定义脚本不看轮次。
- 自己定的：一道题几处，写之前核其余几处还写得了（审查后加，范围见上）；pattern 定义删字也要出处（审查后加）；新建特征、旧写法第一次改写时逐条摆（审查后加）。

**界面与数据的新词（25 上线前给用户过目，共用边界 7）**

- 页面固定文字：题型 `draft`；答法 `approve`、`reject`；起草题里的 `pattern`、`feature`、`new_feature`、`old`、`new`、`source`；定义上的 `drafted`。
- 数据：批次顶层 `drafted`（`question`）；状态 `drafted`；回答记录 value `approve` / `reject`；起草题 `topic`、`parts`（`target`、`name`、`feature`、`base`、`definition`、`pieces`（`at`、`old`、`new`、`sources`、`added`）、`sources`、`added`）、`transcripts`；GET /annotations 的 `drafted_lines`；改了什么的 kind `drafted`（`batch`、`target`、`of`、`items`）；配置键 `drafted_legacy`。

**审查的处理**

- Standards 修了：起草题的答法由 `agree` / `disagree` 改名 `approve` / `reject`（`agree` 已是切法记录的「认可」，一名两用）；要新建的特征由 `new` 改标 `new_feature`（同一张卡里 `new` 已是新句）；`questions.md` 的起草题一节移进 between-rounds.md、只留一句指针，SKILL.md 里 questions.md 那行复原（共用边界 13：只写票里点名的 references）；同一句英文悬停的两种中文译法统一；pattern 页 drafted 不再重复列整行字；`agreed()` 改名 `unapproved()`（点了为 None）；删掉没人用的常数；认特征的两份写法合一（脚本用 `draft.resolve`），对话记录的合并收进 `draft.transcripts_for`。
- Spec 修了：只删字也要出处；新建特征 / 旧写法第一次改写时逐条摆、带出处与会话加；between-rounds.md 第 3 步「不当他的新改动读回来」的类别改成 C；一道题几处，写第一处之前核其余几处（范围见「做了什么」）。
- 没改的坏味道及理由：
  - changes.py 里特征的循环两处：pattern_changes 多一个按批次切段的分支，合成一个要给 feature_changes 加只为它用的参数；
  - 前端 approve / reject / drop / later 的判断三处：各管存不存得了、存成什么、存进哪条接口，和选择题已有的写法一致；
  - draft.problems 一路传 state、history、ledger、transcripts：与 `feature_write.check_definition` 现有参数一致，捆成类型要动它；
  - draft.py 用 feature_write 的 `_entries`、`_wording`：同包共用一份拆条写法，改成公开名要动别的票也在碰的 feature_write；
  - `ledger_rows`、`session_transcripts`、`transcripts_for` 放在 draft.py：三个写定义 / 摆题脚本共用，放在用它们的模块里。
- Spec 轴没修、留给后续票的：摘要里会话代写那一项看不出改了哪个定义（见给 21 的条文）；旧批次的认定留给 25（D16 写的是迁移时认）。

**写到共享位置的**

- 标记出现以前会话代写的批次，照账本「已写进定义」行与写定义脚本的提交认出三批（`compat.md` 第 4 节）：`pc-20261117T092851.171Z-301`（pattern new_step）、`pc-20261202T100841.960Z-323`（特征 派发 w-pc-115）、`upc-20261212T100331.947Z-23`（特征 大涨转下跌 w-upc-126）。没写进配置，给 25 的条文里写明。
- 给 ticket-15（题的结束检查）发了消息：新题型 `draft`，`approve` / `reject` 都算答了，读回在 between-rounds.md 第 4 节。
- 主目录里只改了票文件（本票，以及 09、10、13、21、23、25 的 Comments）。真标注、真账本、轮次目录没写；写定义只在临时标注目录上试。
