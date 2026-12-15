# 几样判断改读现在的值

Status: ready-for-agent
Progress: done
Claimed: 2026-12-15 parallel-tickets ticket-09 @ worktree impl/09-judgments-read-current-values
Blocked by: 08

## Purpose

他改口之后，升级题、还作不作数、回不来的写法、读法过时这几样判断按他现在的话走，不再翻全部历史、只认最早一句或全部句子。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§2.7 全部各条；§6.4「靠翻账本历史算的几样判断去掉或改写」。
- D33。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第二节：「不再作数先问你、脚本把关」「回不来的写法要有他明说」。

## Inherited Direction

- 共用执行边界全部。
- **「还作不作数」是一个现在的值**，带他的原话、脚本核（11-18 用户定照留），能撤回。防：现在同意之后撤不回。
- **回不来的写法只看定义里有没有他明说「这样就算这次失败」**（`path2/GLOSSARY.md:198`），不再翻账本里的出局核对句。防 J 类：暂时利空写成出局。
- **出处那句定义被改了，只标「要重译」**，下一轮重译，不每轮重复报同一句旧读法过时。
- **node 改名时把引旧名的地方一并换成新名**，不留改名链。
- **找他以前提到某特征的话，在三个住处现在的话里找**（定义、他在页面上写的、账本里「用户说的」与待办），不翻全部历史。
- D33 是 `detail`，由重放核；§2.7 里旧 4 轮没有数据的几条由本票的单元测试核（待验证 · 检查）。

## What to build

照 §2.7 逐条改写判断与存法：

- 某条反馈的升级题怎么答过：每条反馈一个现在的答法；
- 某条反馈还作不作数：一个现在的值，能撤回；
- 回不来的写法有没有他的话撑着：只看定义；
- 条件的译法：每条一个现在的值，出处那句改了标成要重译；
- node 改名：引旧名处一并换；
- 切法题答了什么、对着哪份切法记录、哪句已写进定义：存成有结构的值；
- 旧反馈换成新写法那一批：不再记账本，要比「答题之后他的反馈改没改过」直接拿标注的批次比；
- 增删特征定义条目前找他以前的话：在三个住处现在的话里找。

`references/ledger.md` 里相应几段跟着改。

## Scope and exclusions

- 账本形状在 08；题的结束检查在 15；迁移真账本在 23、25。

## Acceptance criteria

- [x] §2.7 每条至少一个测试：他先说 A、后改口 B，判断按 B 走。
- [x] 「还作不作数」：同意后能撤回，撤回后按撤回走；没带他原话的写不进。
- [x] 定义里删掉「这样就算这次失败」那句后，回不来的写法不再被认可。
- [x] 重放（04）旧 4 轮：每处不同都能由「改读现在的值」解释，逐项写进完成记录；§2.7 各条里旧 4 轮没有数据的（至少「还作不作数」「node 改名」），重放报「一样」不算核过，完成记录逐条写明由哪条单元测试核（D33 的待验证由重放与这些测试合起来核）。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无。

## 完成记录

合回提交 `91547351`（本票分支尖 `aaf0ebdb`）。代码定在 `c643e832`；合进调度分支后的 `95c2fad2` 上跑了全量与页面测试挑选（调度分支自认领以来只动了 `.scratch/` 下的票与 spec），之后只加了证据文件。证据在 `evidence/09/`：两份审查报告、重放结果（只列哪轮哪步不一样，不含内容）。

**做了什么（照 §2.7 逐条）**

| §2.7 那一条 | 改成读什么 | 先说 A、后改口 B 的测试 |
|---|---|---|
| 升级题怎么答过 | 一处的值 `escalation <反馈编号>`：每条反馈一个现在的答法。题问的是一组时，组里每条反馈各记一处，`say` 拒组名。旧账本按组名记的照读。轮次检查的豁免（`round_checks._answers`）和交还前的检查（`backlog`）都只读现在的值；反馈编号的答法对它所在的每一组都算数 | `test_annotation_current_values.py`：`test_escalation_answer_is_one_current_value_per_feedback`、`test_escalation_answer_is_recorded_per_feedback_not_per_group`、`test_backlog_destination_follows_the_later_escalation_answer`；`test_annotation_round_checks.py::test_escalation_follows_his_later_answer_in_the_new_ledger` |
| 还作不作数 | `counts <反馈编号>` 现在的值，原话必给。`redefined` 标签只在他现在说着 `no` 时作数（`ledger.tags_now`，页面状态、轮次检查、交还检查、摘要共用）；记 `yes` 或 `unsay` 时连标签一并拿掉 | `test_counts_withdrawn_after_consent_makes_the_feedback_count_again`、`test_counts_removed_by_unsay_also_stops_redefined`、`test_a_stored_redefined_without_his_current_no_does_not_count`、`test_counts_needs_his_words`；轮次检查 `test_finish_redefined_needs_consent_in_the_ledger`、`test_escalation_redefined_without_his_words_still_counts` |
| 回不来的写法有没有他的话撑着 | 只认 pattern 定义里现在还有的那句（`round_checks.definition_supports`，比法并进 `retranslate.in_definition`）。出局清单里写 `ledger <where>` 的一律撑不住 | `test_outbound_definition_sentence_removed_no_longer_supports`（句子在定义里时撑得住，删掉后撑不住）、`test_outbound_ledger_never_supports` |
| 条件的译法、读法与「要重译」 | 摘要和改版报告里的条件、原因标签、他说的、待办，都读账本现在的值。新模块 `retranslate.py` 现算「要重译」，不存标记：pattern 定义那句不在了；特征条目的字和记下时的指纹对不上，或条目没了；读法那一行的字改了。摘要里「要重译」一节代替原来每组的「读法过时」，重记一次就不再报。特征条目的指纹由 `set_condition` 在给了特征清单时自动记 | `test_condition_reading_a_changed_pattern_sentence_needs_retranslation_once`、`test_condition_reading_a_changed_feature_item_needs_retranslation`、`test_reading_of_a_changed_line_needs_retranslation_once`；摘要一节 `test_annotation_round_checks.py::test_digest_numbers_old_note_lines_and_flags_stale_readings`、`test_digest_flags_stale_readings_on_samples` |
| node 改名 | 账本就地换名（08 的 `rename_node`），不存改名对照。标注里的行首、切法记录照存的名字读：挂着现在 app 里已没有的名字的行，K3 不核（`_checkable`），由会话照 line-heads.md 第 13 节按日期判 | `test_rename_twice_leaves_only_the_current_name`（a→b→c 后只剩 c，没有 a、b）、`test_annotation_round_checks.py::test_k3_reads_line_heads_as_stored_after_a_rename`（纯改名不拦） |
| 切法题答了什么、对着哪份切法记录、哪句已写进定义 | 选了改切法的记成带 `single_task: cut` 的待办，开头判断、清单 `@only cut`、走完都读它（`round_checks.pending_cuts`）。旧账本 `<node>.cut` 的 pending 行转过来就是这种待办。对着哪份切法记录是条件的 `cuts`（08）；哪句已写进定义看会话代写批次（12） | `test_cut_answer_is_a_structured_todo_and_the_opening_follows_it`（记了判只改切法，拿掉就不判）；轮次检查 `test_opening_pending_cut_change_opens_a_cut_only_round`、`test_cut_only_round_plan_passes_plan_and_finish` |
| 旧反馈换成新写法那一批 | 账本不再记。配置 `standardized_batches`（批次、对照表、日期）点名是哪一批，比法直接用标注批次（`standardized.batches_between` / `prior_state`）。`configs/path2_web.yaml` 写进了真实那一批。点名的批次不在标注目录里时，当作没有 | 这一条没有「改口」的形状，改由测试核「只认配置点名的、账本里记着那句也不认」：`test_escalation_answer_on_old_issue_carries_over_to_the_new_group` 等四条、`test_annotation_revision.py::test_standardize_batch_is_one_change_and_not_a_rewrite`、`test_annotation_api.py::test_changes_fold_the_standardize_batch_into_one_item`（含批次不在目录时照常） |
| 增删特征条目前找他以前的话 | 四项核对 ② 读 `attach.entries` / `in_scope`（定义、页面上写的、账本里他说的与待办），另加旧账本待迁移那一组。K6、考题、出处核对读条件现在的值；`feature_write` 的「账本 <P> <日期>「…」」出处读 `ledger.user_quotes`，日期按本机日期，同对话出处 | `test_four_checks_list_only_his_current_words_in_the_ledger`（segment 从 A 改 B 只列 B；待办加了再拿掉就不列）、`test_ledger_source_date_is_the_local_day_he_said_it` |

08 留下的旧格式读法照 Comments 的清单逐个换掉：`round_checks`、`revision`、`feature_checks`、`feature_write`、`standardized`、`draft.ledger_rows`（改名 `ledger_of`，返回会话段原样）、`questions.py`、`write_definition.py`、`write_feature_definition.py`。提示里的 `ledger.py reads` 换成了 `ledger.py cond <where> --segment … / --lines …`。

说明书跟着改了 `references/ledger.md`（升级题按反馈、还作不作数能撤回、`--single-task cut`、要重译、node 改名后标注里的旧名），是在 11 改过的 `say` 段现在的字上接着改的；另改 `line-heads.md` 第 13 节、`digest.md`、`reading-feedback.md`，以及 SKILL.md 改切法那一行。

**细节上的决定（D33 是 detail，由重放与测试核）**

- 旧格式账本在摘要里只列转出的现在的值：条件没有新写的理由时写「（没写）」，旧流水文字不再列。另起一句说明账本是旧格式、待迁移那一组有几句、逐句去处用 `ledger.py convert` 看。
- 「要重译」现算，不存标记。旧账本转来的条件没有指纹：特征条目改了字报不出，只报得出条目没了（23 迁移时补，见下面的留言）。
- 待办的 `single_task` 只收 `cut`。调参的一轮不由待办触发，开头判断也没有那一支，所以不留 `tuning`（审查指出写得进去却没人读）。
- 轮次检查（升级、清单、走完）只读账本里的值，不读页面上的作答；摘要和改版报告读定格那一刻的页面值，取晚的那个。
- 标准化那一批由配置点名，先例是 `drafted_legacy`。批次本身不带「这是标准化那一批」的记号，账本又不再记它，只剩配置这一个住处。

**验收**

1. §2.7 每条至少一个测试：见上表。
2. 「还作不作数」能撤回、撤回后照撤回走、没原话写不进：上表第二行四条。
3. 定义里删掉「这样就算这次失败」那句，回不来的写法就不再被认可：`test_outbound_definition_sentence_removed_no_longer_supports`。
4. 重放旧 4 轮（04 的工具，A = 认领提交 `4bc1c179`，B = `a9c6238f`）：18 处不一样，逐项解释如下。完整对比只存在会话临时目录（含他的原话），入库的是 `evidence/09/replay-a9c6238f.md`（只列哪轮哪步、差几行）。之后 `c643e832` 只改了 K3 认 node 的集合，`--round 2026-12-11-1` 对 `a9c6238f` 重放，处处一样（`evidence/09/replay-12-11-1-a9c6238f-vs-c643e832.md`）。
   - **改版报告（`report`、`report.original`，11-16-1 与 11-16-2，共 4 处）**：两边报同一个错（那两轮的 mapping 没写基准 node），只是回溯里的行号变了。代码挪行，和判断无关。
   - **摘要（11-16-2、11-19-1、12-11-1，3 处）**，全是改读现在的值：
     - 「账本」一节的条件从旧账本的逐行流水换成每个 where 一条现在的值，按 where 排序，理由写「（没写）」。几种行不再列成条件，改去别处：`plateau.step_short`（not_worth）、`plateau.today`（noted）、两条 `where: none`。
     - 各反馈下的「账本：」行跟着变成「（没写）」。
     - 原因标签按编号排序。
     - 12-11-1 多出「他说的」三处：旧账本按组名记的升级题答法（i-pc-1、i-pc-3 换个译法，i-pc-2 去图上标）。
     - 11-19-1 多出待办 t-1：旧账本 `plateau.no_overhead` 的 pending 行。
     - 12-11-1「提到了特征却没引」不再读账本的自由文字，`plateau.new_calm` 那条没了（它只在流水文字里提到派发）；`plateau.no_dump` 还因 mapping 说明在列。
     - 三轮都多了一句「账本是旧格式」的提示。
   - **出局清单核对（11-19-1、12-11-1，退出码与输出共 4 处）**：`plateau.no_dump` 原来由账本那一行撑着（「用户明说这样就算这次失败」），现在只认定义，撑不住，要进第二段问他。这是旧轮次里唯一一处判断从通过翻成不通过，正是 §2.7「不再翻账本里的出局核对句」。
   - **处理清单漏项（出题前、出题后）与走完（11-19-1、12-11-1，6 处）**：同一件事的连带，多一项「出局清单 `plateau.no_dump` 没有去处」，计数各 +1。
   - **开头判断（走完后，12-11-1，1 处）**：「账本里有待实施的改切法：plateau.cut」变成「待办 t-1」。读的是 `single_task: cut` 的待办，结论不变（新开一轮只改切法）。
   - **另：第二次完整重放（同样的 A、B，留在会话临时目录）多报了 4 处定格的 round 文件 `backlog.at`，差 7～8 秒**。`backlog.at` 是定格时的墙钟时刻，两边在不同的秒跑完就不一样；第三次同样的 A、B（入库那份）四轮都一样。这是重放工具没抹平墙钟时刻，和本票无关（给 24 留言）。
   - **旧 4 轮没有数据的几条**（Q01：同意不再作数、node 改名、他说「还算」的日子、出局核对的固定句除 no_dump 外、升级题按反馈记）重放报「一样」不算核过，由上表的单元测试核：还作不作数是第二行四条加轮次检查两条；node 改名是 `test_rename_twice_leaves_only_the_current_name` 与 `test_k3_reads_line_heads_as_stored_after_a_rename`；升级题按反馈记、要重译、改切法待办、四项核对只列现在的话，各见上表。
5. 无人审：上面都是机检。

**测试**：全量（`run_suite.py run`，`95c2fad2`）ok=217，known=5（都是登记过的旧失败：共用数据缺 pkl、throwback_v4 算法期望、self_contained grep）。页面测试照 `.test-suite-e2e` 挑出全部，在 `95c2fad2` 上 ok=62，known=1（`e2e-miss-detection-walkthrough`：夹具读的 pkl 在共用数据里没有，登记过）。

**审查**（`evidence/09/review-standards.md`、`review-spec.md`）。已修：
- K3 纯改名误拦；
- 账本出处日期按 UTC 比；
- `single_task` 的 `tuning` 写得进去却没人读；
- 几处说明过时（`feature_write`、`round_checks` 的 K3 与开头判断）；
- 定义原句比法重复两份，并成 `retranslate.in_definition`；
- `_cond_text` 改用 `CITE_USES`；
- 补了 docstring。

没改的坏味道及理由：
- `feature_checks._Cite` 与 `ledger_legacy.Cite` 形状相近，但一个读新形状、一个读旧固定句，旧的随 21、23 退场；
- `item_text` 与 `ledger_legacy._feature_item` 一个取字、一个校验并规范写法，输出不同；
- 「读成现在的值」有几处适配（revision、feature_checks、round_checks、status_inputs），各自要的东西不同（页面值取不取、要不要标签与逐天）；
- 读路径上手拼 `counts {fid}` 这类键：`place_key` 带校验、遇到怪编号会抛错，读路径不该抛；
- `item_mark` 转发 `line_mark`：留一个特征条目语义的名字，存法改了只动一处。

**改了的共享机制与先前结论**（未开始票已逐张核过，改不成假的条文只留言，见 Comments）：
- 账本：`escalation` 的对象改成反馈编号（`say` 拒组名）；`tags_now`；待办可带 `single_task: cut`；条件读特征条目可带 `mark`；`user_quotes`、`to_migrate_words`、`single_tasks`。
- `convert_legacy` 给 `<node>.cut` 的 pending 行带 `single_task: cut`。
- `round_checks`：升级豁免、出局核对、K3、清单与走完的待办编号写法（新账本 `pending:<待办编号>`，旧账本的 pending 行仍是 `pending:<where>`）、`pending_cuts`。
- `standardized` 改由配置点名，新配置键 `standardized_batches`。
- `draft.ledger_rows` 改名 `ledger_of`。
- `plan_marks` 模块说明里 `@out … ledger <where>` 和 `pending:` 两行。
- 新模块 `retranslate.py`。

**未安排人审**：无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 待决 2026-12-14（parallel-tickets，ticket-04）：见 [Q01](../questions/Q01-replay-old-rounds-blind-spots.md)
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：
  - 新账本在 `path2_web/annotation/ledger.py`（形状见模块说明），旧格式的识别在 `ledger_legacy.py`。下面这些代码还只读旧格式会话段（`conditions` / `tags` / `verdicts` 与固定句），在新格式账本上会悄悄读成空、不报错；本票改读现在的值时一并改，最迟在 23 迁移落盘之前：`round_checks.py`（逐天判断与原因标签约 329、564、1459、1474、1572、1812 行；条件行约 586、853、1236、1416、1487、1517 行；约 1267、1274 行两处提示「用 ledger.py reads」，这个子命令已没有，新的是 `ledger.py cond <where> --segment … --lines …`）、`revision.py`（约 1295、1670、1910、2598 行）、`feature_checks.py`（引条目、四项、考题，约 524 行）、`feature_write.py`（decisions）、`standardized.py`（`/annotations/changes` 的标准化）、`.claude/skills/annotation-round/scripts/feature_check.py`、`write_feature_definition.py`（约 63 行）。
  - 08 已做、本票直接用：`counts <反馈>` 一处的值（no / yes，撤回就写 yes，带原话）；`ledger.set_tag(…, "redefined")` 要求这条反馈现在的 `counts` 是 no；`escalation <组>` 一处一个现在的答法；`ledger.rename_node` 把账本里引旧名的地方就地换掉、不留改名链。
  - 缺口：标注里写着的旧 node 名（行首、切法记录）账本改不了，新格式又不留改名链；`line-heads.md` 第 13 节「读的时候：账本里记了 node 改名的……顺着它对到现在的名字再读」那段还是旧账本的做法；`writing-app.md` 第 3 节第 8 条也写着「行首、切法记录存的仍是旧名」。读标注时旧名怎么对到新名，本票定。
  - 条件（`by_session.conditions` 每条一个现在的值）里还没有「出处那句改了、要重译」的标记，本票加。
  - `references/ledger.md` 的「他说的：一处的值」「条件」「原因标签」「node 改名」几节是 08 写的现状，本票改判断时跟着改。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：「哪句已写进定义」不用存进账本：会话代写的批次在标注里带标记（store「会话代写的批次」），状态 `drafted`、`authorship.line_authors`、改了什么的 kind `drafted` 项就能回答；「第三次增删条目」也改数带标记的批次（`write_feature_definition.py` 报）。核「账本 …」出处的两处仍只读旧格式会话段：`draft.ledger_rows`（原 `write_feature_definition._ledger`）与 `feature_write._ledger_quotes`；新格式账本上读成空，这种出处一律找不到、拦下。改读现在的值时一并改（23 迁移后起草要用，见 23 的同日 Comment）。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：§2.7 末条「增删特征定义条目前找他以前提到这个特征的话：在三个住处现在的话里找」可直接用 `path2_web/annotation/attach.py`。
  - `entries(state, pattern, session=…, values=ledger.now(…), questions=…)` 列出当下有效的全部句子：定义、他在页面上写的、账本里他说的与待办，各带挂在哪个特征下。
  - `in_scope(…, [特征编号])` 取点名那个特征的；四项核对 ② 改读它即可。
  - `feature_checks._records` 已改名为公开的 `user_texts`。
  - 账本一处的值多了可带的 `features`（会话判的挂哪）。
- 放行 2026-12-15（parallel-tickets）：Q01
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：`references/ledger.md` 里 `say` 那一段已由 11 改过：`days` 要带凭据（`--transcript`，会话里答逐天题的再加 `--question`；规则一），`answer <逐天题号>` 只收 drop / later，「你判的逐天」改成经 `days.py apply` 记。09 改相应几段时照现在的字接着改，别覆盖这几处。账本新加的 `by_session.overruled` 存的是 skill 判过、被他在对话里改掉的那几天，不是他的话。
