# 去掉处理清单与改版报告的代码；事实核对改核题与说明

Status: ready-for-agent
Progress: done
Claimed: 2026-12-15 parallel-tickets ticket-21 @ worktree impl/21-retire-checklist-and-report
Blocked by: 06, 07, 09, 10, 15

## Purpose

旧流程的处理清单与改版报告从代码里拿掉；它们算的、新流程还要用的数留成命令；出题前的事实核对改成核对要上页面的题与贴在旁边的说明，「交给他的事实错了」这一类照旧有人管。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§3.3；§6.3 第一句；§6.4（处理清单的标记与核对、改版报告的生成去掉或改写）；§4.3「完整记录照旧落盘」与交还那几句的「改了几处」；§3.1 挑图来源「新一版变了的买点」；§6.1 表 D 类。
- 前置的缘故：处理清单的标记现在还被账本挂「不再作数」、回不来的写法核对、开头判断读着，09 与 07 先把它们改成不读清单，本票才删得掉。
- D30。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第一节第 3 行。

## Inherited Direction

- 共用执行边界全部。
- **核不过的那道题不上页面，修正后再上**（§3.3）。防 D 类：他照着错的前提做选择。
- **事实核对代理照留**，不低于 opus（共用边界 11）。
- **去掉的每项检查**，它防的错在新流程里由谁管要写明（照 §6.1 表）；没处管的不删、开问题文件。防：删检查时把它防的错一起丢掉。
- **完整记录照旧落盘**（§4.3：重放和找毛病代理要读）：改版报告去掉，一轮的完整记录仍要有。

## What to build

- 删处理清单的标记模块与依赖它的检查；删改版报告的生成，保留完整记录落盘所需的部分。
- 改版报告里新流程还要用的计算留成命令：新一版相对上一版变了的买点（§3.1 挑图来源之一）；这一轮改了几处（交还那几句）；样本结论翻转按原因拆开（app 改的 / 他改标注造成的，交还那几句）。
- 出题前的核对改成：摆题、贴说明之前要有事实核对结果，核对对象是待上页面的题与说明；核不过的不上页面。
- 事实核对代理定义与 `references/agents.md` 里它那一段改核对象。
- 测试同步删改。

## Scope and exclusions

- 逐天判读代理在 11；`checklist.md`、`report.md` 两份说明已由 02 删。

## Acceptance criteria

- [x] 代码与 skill 里找不到处理清单标记、改版报告生成的现行调用。
- [x] 测试：没有事实核对结果时摆题命令拒摆；核对报了问题的那道题不上页面，修正后再核能上。
- [x] 留下的两条命令在旧 4 轮副本上给出的「变了的买点」「改了几处」与改前改版报告里的对应数逐项一致。（2 轮逐项一致；11-16 两轮新旧都算不出、核不了，见完成记录与「未安排人审」）
- [x] 去掉的每项检查与「它防的错现在由哪里管」列成表进完成记录。
- [x] 重放（04）旧 4 轮：不同之处都能由删掉的项解释。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无。

## 完成记录

2026-12-15 ticket-21（parallel-tickets）。合回 74625992（票分支尖 a582bfd6，合进调度分支后测过的提交 368461a0；之后的 a07f3c8c、86ba5531、de39e739 只加证据）。认领后调度分支前进过票 17、14 的合回，分别在 5f535d12、5ae123cf 合进来、在其上测；之后调度分支又多了票 26 的合回与完成记录、Q03、票 20 的认领（都只在 `.scratch/` 下），在 08d3a50c、a582bfd6 合进来，没重测。证据在 `evidence/21/`。

**做了什么**

- 删：
  - 处理清单的标记（`plan_marks.py`）、出题前的检查（`before_asking.py`），连同只为逐天判读文件留的那几样（11 的 Comment）；
  - 改版报告的生成（`revision_report` 与各节、遗留题、升级、`standardized.issue_map`）；
  - `round_checks.py` 里的出局清单、处理清单漏项（K1～K3、K6 的去处）、走完（K4、K5）、更正后的核对；
  - `check.py` 的 `legacy`、`escalation`、`outbound`、`plan`（含 `--before-answers`）、`finish`、`amend`、`factcheck-stamp`，只留 `selfcheck`、`handback`；
  - 开头判断与 `round_state.py` 里讲清单与报告的话（清单第一行、`@only cut`、问他有没有把报告交给他、打印的清单 / 报告两行）。
- 只做一件事的一轮只认定格时记的 `single_task`（`Round.only_round`；`ledger.freeze_round` 核取值改用 `backlog.SINGLE_TASKS`）。
- `note_lines.py`：读法指纹（`line_mark`）与旧 note 的行从 `plan_marks` 原样挪来，`retranslate` 改用它；算法不变，账本里已存的指纹对得上（有测试）。
- 留成命令 `scripts/version_diff.py <R> [--only …]`（`path2_web/annotation/version_diff.py`）：
  - ① 他的反馈这一版状态变了的，条数就是交还那几句的「改了几处」；
  - ② ③ ④ 变了的买点（挑图来源之一）；
  - ⑤ ⑥ 样本结论翻转，按原因拆成「app 改的」和「你改标注造成的」；
  - 切法记录各一行「你给了 n 处，这一版对上 m 处，上一版 k 处」；
  - 定格时还没有 app 的一轮出第一版；可预期的错打印「算不出：」、退出 1。
- 事实核对改核题与说明（`path2_web/annotation/factcheck.py`）：
  - 会话先把要上页面的题或说明写成稿（`questions.py … --hold`、`remarks.py write|remark … --hold`），核对员照稿写结果，会话再带着结果摆（`questions.py --from 稿 --factcheck 结果`、`remarks.py post`）；`questions.place`、`remarks.write` 多一个 `factcheck` 参数，闸在这两处。
  - 要核的：该不该买题、选择题（`fix` 除外）、`read_as`、`remark`；不核：逐天题、起草题、`fix`、`deferred`。
  - 结果里对这一份有「错 / 撑不住 / 口径没写清」的拒；同一个目录里没交上来的结果对这一份报了问题的也拒（不能只交说对的那份）。没有放行开关，不同意就照红线 10 挪出去。
  - 代理定义 `.claude/agents/annotation-fact-check.md` 重写成核稿；`references/agents.md` 事实核对一段重写，加「摆题、贴说明被拒时」表；`questions.md`、`remarks.md`、`tool-bugs.md` 各改一句；`move_out` 给的 deferral 摆题命令带 `--hold`；`scripts/factcheck.py show` 给核对员看稿。
- 交还前检查的「要做的（不拦）」加一条：原因标签和现在的状态对不上的反馈（`backlog._tag_mismatch`）。自查：还没对到 node 的特征照列、不拦。
- 摘要（`round_digest`）：去掉遗留题、升级两节与 `mention:` 号；会话代写的那批写成「会话代写（起草题 `q-…`）：哪个定义」（12 的 Comment）。
- 接上 14 留的对话样本：`start_round` 定格跑 app 的股票并进对话样本所在的股票；摘要与 version_diff 的反馈状态把对话里对整天说的判断当正样本日（`ledger.merge_samples`）。测试 `test_dialog_whole_day_samples_count_like_page_samples`。
- `replay.py`：加 `diff`、`diff.original` 两步；「算不出」算空（两边都没走到实质内容）。
- SKILL.md 改三处，因为两条新命令要在用到的那一步点名：第 5 步一句（摆题、贴说明之前派核对员）、挑图来源加 version_diff、交还的「改了几处」指向它。另外删掉「还没做出来的」表，说明索引里 agents.md 那行改成「现行」。`write-detector/SKILL.md` 改两句（转来的分叉交回由它摆成题；交回后它改 app、交还）。
- 页面测试：五个 spec 摆题、贴说明改经 `e2e/factchecked.py`，它替核对员写一份「核过、对的」再摆。

**去掉的检查与它防的错现在由谁管**（类别照 spec §6.1 表）

| 去掉的 | 防的错 | 现在谁管 |
|---|---|---|
| 遗留题（上一份报告「下一轮要问你的」逐条要进第二段） | B | 题不随报告走：摆在答题那一块、跨轮常驻；交还前检查第 1 项（每道提过的题有着落）、第 2 项（「先放着」进了待办） |
| 升级（最近两份报告都没改好的组进第二段，含按旧 issue 的豁免） | B | 交还前检查第 4 项（连着两轮改了还在买的反馈要有 escalation 题，D8，按反馈认）；升级题答了接受 / 当天看不出算去处（第 3 项） |
| 处理清单漏项：每条反馈都要有去处 | B | 交还前检查第 3 项（还在买的每条有去处；不买了的不再要，照 §6.1 B 行） |
| 处理清单漏项：和 app 相反的样本要有去处 | B、G | 这一轮挡掉的正样本：交还前检查第 5 项（collision 题）。本来就相反的、负样本被买：只报不拦，摘要「样本」一节相反的排前，version_diff ⑤ ⑥ 报翻转（02 去向表 RP07） |
| 处理清单漏项：定格前的待办、抽看答「不是」要有去处 | B | 待办在账本里不会丢，到期的列进「要做的」、开轮积压数；抽看已改成题（05），答「不是」进他的反馈，由第 3 项管 |
| 第二段每条要有回答或 `@defer`；走完时 `@defer` 的条要落进报告「下一轮要问你的」 | B | 题在页面上跨轮常驻，没答的留着；交还前检查第 1 项（每道提过的题有着落）、第 2 项（「先放着」进了待办） |
| 清单阶段：定格时有改切法待办就要写 `@only cut`，写了就要有这种待办 | K | 15 的 Comment 定「只留定格的记法」：开头判断按待办（`round_checks.pending_cuts`）给出带 `--single-task cut` 的定格命令，`ledger.freeze_round` 核取值；他反对只做一件事时照他（§1.5），所以定格本身不拦 |
| 清单阶段：定格前 mapping 原样的会话段读不出要报 | O | 交还前检查读它比「这一轮改了哪条」，读不出照常报错；自查核现在的 mapping 与会话段 |
| K1：每句、每处引用、每份切法记录、每段现象时段要有去处 | B、C | 调度定：改成逐条反馈的去处（第 3 项），由 §6.1 B 行那几处管 |
| K2 前一半：同一条边界两头对不上要问 | K | 只报：摘要「每次形状的切法汇总」写两两重叠 / 相接 / 空档几根；改切法走只做一件事的一轮与 write-detector |
| K2 后一半：正样本冲突候选要有去处 | B | 只报：摘要「正样本冲突候选」一节；这一轮挡掉的正样本由第 5 项成题 |
| K3：新写的条件读的段要在推出它那行挂的 node 里 | E | 没有机检了；读法规则（§3.6）与贴在旁边的「读成 X」（他能点「不对」）管 |
| K4：报告要有切法记录、现象时段、会话读出三节 | G | 切法记录：version_diff 切法一节；会话读出：「读成 X」说明（10）；现象时段落点只在摘要里给会话，不再单列给他 |
| K5：当考题的切法记录写明现在对上没有 | G | version_diff 切法一节对每份切法记录都给「这一版对上 m 处」 |
| K6：提到特征名却没引它的条件要有去处 | E2 | 只报：摘要那一节与特征的四项核对照列 |
| 出局清单核对（回不来的写法要有他的话撑着） | J | 调度定：随清单删；由 SKILL「改 app」（能回来是默认）、writing-app 第 11 节、§4.7 管 |
| 出题前的事实核对（核清单的条：每条有结果、摘要值对得上、每处「错 / 撑不住 / 口径没写清」有处理行；app 改过之后才发现缺的可写 `@unchecked`） | D | 本票的闸：核要上页面的题与说明，结果要对得上这一份的指纹，报了问题的不上，处理就是改稿重核或挪出去；没有 `@unchecked` 那种豁免，摆之前必核 |
| 逐天题的「按字面读」判读在不在、按哪一版判 | C、F | 11：`days.py apply` 的版本指纹与 `count` |
| 自查：还没对到 node 的特征要在清单里写明 | E2 | 照列不拦（调度同意），会话照读齐的输入说得出这一轮拿它做什么 |
| 走完：会话段里的快照是这一轮定格那份、mapping 与会话段没问题 | A、O | 快照在定格那一步写，写不进就不定格（`ledger.freeze_round` / `snapshot_problem`）；之后会话段只经账本脚本写；mapping 与会话段由自查核 |
| 走完：逐天题的回答都已记进逐天判断 | B | 结构上保证：页面上答的逐天题就是他对那一天的判断（`ledger.user_verdicts` 页面与对话取晚的），对话里答的经 `ledger.py say days` 记（规则一核原话）；交还前检查把他判过那一天算作这道题答过 |
| 走完：原因标签与状态对得上 | G | 调度定：交还前检查「要做的（不拦）」照列（`backlog._tag_mismatch`，有测试），连同 SKILL 第 4 步第 6 条（记账：还在买的各挂一个原因标签）、`references/ledger.md`「原因标签」 |
| 走完：每个 redefined 有他现在说着「不再作数」 | C | 结构上保证：redefined 跟着 `counts` 现在的值（09 的 `ledger.tags_now`）；旧账本挂它仍要同意记录（`ledger_legacy.set_tag`） |
| 走完：`@only cut` 那一轮的改切法待办要拿掉 | K | 不再拦：待办还在时，下一轮开头判断再开一轮只改切法 |
| 走完：报告无待填、几节都在、序号与编号对得上、补写的各节无内部编号 | N | 随报告删（§6.1 N「不再有报告」）；交还那几句查内部词（交还前检查第 8 项） |
| 更正后的核对（amend） | N | 随报告删 |
| 摘要的 `mention:` / `line:` / `cite:` 号 | — | 随清单删，没有防的错要接 |

**验收**

1. 代码与 skill 里找不到处理清单标记、改版报告生成的现行调用：过。grep 剩下的只有：`replay.py` 的旧步骤（有意留给旧代码那一边跑）；`round_step` 认 `.report.md` 在不在（07：迁移前不能去）；文档字符串里说「不再」的；`path2_web/GLOSSARY.md` 与 SKILL description（归 25，见下）。
2. 没有事实核对结果时摆题命令拒摆；核对报了问题的那道题不上页面，修正后再核能上：过（`tests/path2_web/test_annotation_factcheck.py` 8 例；questions、remarks、move_out、api 测试跟着改）。
3. 两条命令对改前改版报告逐项一致：2 轮逐项一致，2 轮新旧都算不出、核不了。11-19-1、12-11-1 两轮，① ～ ⑥ 逐行一样（① 只差段首那句随待填去掉的半句）；有实质内容的是两轮的 ① 和 11-19-1 的 ② ③ ④，样本翻转两边都「没有翻转」。11-16 两轮两边都算不出（mapping 没写基准 node）。4 轮都没有切法记录，切法那一节与样本翻转靠构造测试。见 `evidence/21/replay-explained.md`。
4. 去掉的每项检查与现在谁管：上表。
5. 重放旧 4 轮（A = ae4d3d26，B = a07f3c8c）：111 处不一样，逐类都由删掉的项解释；前三轮的例图考题两边都没走到实质内容，不算核过。本票碰到的空档（对话样本、切法记录、样本翻转、`@only`、核对结果、交还前检查）各配了构造测试，列在 `replay-explained.md`。
6. 无人审：上面都可机检。

**测试**

- 全量（`run_suite.py run`，368461a0）：2886 个测试，222 个单元 ok、5 个清单里登记过的已知失败，退出码 0。
- 页面测试：`select_tests.py --manifest .test-suite-e2e --run` 挑中全部 64 个（改了 `path2_web/`），63 个 ok、1 个登记过的已知失败（`e2e-miss-detection-walkthrough`），退出码 0。
- 没有新登记的已知失败。

**审查的处理**（`review-standards.md`、`review-spec.md`，处理写在两份末尾）

- 修了：闸连没交上来的结果一起看；题的稿与摆题经 `questions.checked_content` 同一口径算指纹；摘要里会话代写那批的写法；`ledger_legacy` 拒法的理由；交还前检查共用 `_status`；`factchecked.py` 不再借测试辅助；去掉说开发经过的措辞、补文档字符串。
- 交给 25：SKILL description 还提处理清单与改版报告；`path2_web/GLOSSARY.md` 第 85、95、99、111 行。
- 别的判断题照留，理由写在证据里。

**留给别处的**

- 14 留给本票的调用点：`round_checks.py` 那四处都在删掉的清单 / 走完检查里，随之删；`revision.py` 摘要那处接了（`round_digest` 并好再交给各节），报告生成那几处随报告删，其中 ① 的反馈状态留在 version_diff，接了；`start_round` 的股票集合接了。
- 没接对话样本的（23、24 知道就行）：
  - version_diff ⑤ ⑥ 的翻转只看页面样本：对话样本的改动算不算「你改标注造成的」要先定口径；
  - 摘要的「样本」「正样本冲突候选」两节（`heads.pos_conflicts`，14 已列）；
  - 自查的 look.py 冒烟只挑页面上的正样本：那是冒烟，不是对照，有意不接。
- `_tag_mismatch` 的 unjudged、lost 两支没有构造测试（只照列不拦；重放不走交还前检查）。

**自己定的（待验证）**

- 核对员每组至多 3 份稿，一份稿最多重核一次，重核还报问题的照「不同意」办（待验证 · 检查）。
- 稿的指纹取 kind、pattern、content 去掉 rank、round（只改排第几、哪一轮摆的不用重核；待验证 · 检查）。
- 「算不出」算空：重放里两边都「算不出」时报「两边都没走到实质内容」（待验证 · 检查）。

未安排人审：「改了几处」= 他的反馈这一版状态变了的条数（调度定）；原因：与 02 去向表 RP03 对法不同，RP03 对的是会话写的「这一版按清单做了什么」，那是会话的话、算不出来，所以验收第 3 条只对 version_diff ① 和改版报告同一节的数。
未安排人审：验收第 3 条在 11-16 两轮上没核过；原因：那两轮的 mapping 没写基准 node，新旧都算不出，旧轮里也没有切法记录、样本翻转，这几节只有构造测试。
未安排人审：K1 逐句去处改成逐条反馈的去处（调度定 A）；原因：spec §6.1 B 行只列逐条；他写的一句不见了而整条反馈还有去处时，没有检查会拦。
未安排人审：K2、K3、K6 与和 app 相反的样本改成只报不拦，现象时段的落点不再单列给他；原因：spec §6.4 去掉清单的核对，§6.1 对应各行的新防法不是机检。
未安排人审：出局清单随清单删（调度定 A）；原因：J 类靠 SKILL「改 app」、writing-app 第 11 节、§4.7。
未安排人审：还没对到 node 的特征照列不拦（调度同意）；原因：原来靠在清单里写明「这一轮不对它」放行，清单那个出口没了，再拦只会逼会话乱对 node。
未安排人审：原因标签与状态对不上改成照列（调度定 A）；原因：原来走完时拦，现在只列进交还前检查的「要做的」。
未安排人审：逐天题、起草题免核；原因：逐天题的事实由脚本算、判读归 11，起草题摆的是他的原话与会话加的字（规则二）；`--text` 里会话另写的事实没人核。
未安排人审：只改切法一轮走完时改切法待办还在不再拦；原因：下一轮开头判断按待办再开一轮只改切法，不会丢，但会多走一轮。

**本票改了的共享机制**

- `questions.place(…, factcheck=None)`、`remarks.write(…, factcheck=None)`：该核的题、说明不带核对结果一律拒。命令行：`questions.py` 先 `--hold` 写稿、再 `--from 稿 --factcheck 结果`；`remarks.py write|remark --hold`，然后 `post`。轮次目录多一个 `<P>/factcheck/`（稿 `*.json`、结果 `*.md`）。
- `check.py` 只剩 `selfcheck`、`handback`；`revision` 不再有 `revision_report`、`legacy_questions`、`escalations`、`previous_report`；`standardized.issue_map` 删了；`plan_marks`、`before_asking` 两个模块删了，`line_mark` 在 `note_lines`。
- `backlog.SINGLE_TASKS`；`Round.only_round` 只认定格时的 `single_task`。交还前检查的 `todo` 多原因标签那一条。
- 新命令 `version_diff.py`；重放多 `diff`、`diff.original` 两步，`HOLLOW_HEADS` 多「算不出」。
- 先前结论里改了的：15 的 Comment 说 `only_round` 另认清单的 `@only`，现在不认了；16 的 Comment 说 `check.py` 两句提示，`handback` 那句保留，清单那几句随子命令删。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 02 合回时补（parallel-tickets，ticket-02，调度同意）：「样本结论翻转按原因拆开」也留成命令。出处：`.scratch/annotation-path2/spec.md` 1.12「只报不拦」（2026-11-09 他定，拍板层）「下一版把结论翻转分开报『app 改动造成的』和『你改标注造成的』……让你看得见 compare 是怎么变绿的」；新 spec §4.3 与采用表都没列，02 把用意落进 SKILL.md「交还」，计算现在在改版报告生成里。另：`check.py selfcheck` 的「还没对到 node 的特征」一项读 `.plan.md` 的覆盖，删清单标记时要给它换判据（见 02 完成记录）。
- 2026-12-14 05 合回时补（parallel-tickets，ticket-05）：处理清单与改版报告的代码（`revision.py`、`round_checks.py`）仍按 `source == "picked"` 认他的反馈，题带出的作答（`source: asked`）在那边当盲看标记读（详见票 15 的同日 Comment）；留成命令的数若要数他的反馈，用 `store.own_feedback`，不照搬 `== "picked"`。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：`changes.pattern_changes` 多了 kind `drafted` 的项（会话代写的一批：id 题号、batch、target、of、items），不算他的改动。`revision.round_digest` 的「上一轮以来的变化」照通用写法把它写成一行「drafted `q-…`：`definition`」，看不出改了哪个定义；改 revision.py 时写成「会话代写（起草题 q-…）：pattern X / 特征 Y 的定义」，留成命令的「这一轮改了几处」也不把它算成他的改动。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：只做一件事的一轮现在定格时记（`freeze.py --single-task cut|tuning`，round 文件 `backlog.single_task`）；`backlog.Round.only_round` 另外仍认处理清单的 `@only`（经 `round_checks.only_round`），开头判断「新开一轮（只改切法）」那句也还提清单开头写 `@only cut`，`ledger.freeze_round` 核 `--single-task` 取值用的是 `plan_marks.ONLY_KINDS`。删处理清单时把这三处一起处理，只留定格的记法。走完时的检查已由 `check.py handback` 接手「每条还在买的反馈有去处」（原来靠处理清单「每一句都有去处」兜着）。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：贴在页面上的说明存在 `<轮次目录>/<P>/remarks/`（读 `remarks.read`；写只经 `scripts/remarks.py write` / `remark`，落文件只在 `remarks.write` 一处）。事实核对要核的「说明」就是这些，核不过不上页面的闸接在 `remarks.write`（或命令）里。交还那几句的内部词已由 `check.py handback --text` 查（`backlog.check` 第 8 项）。
- 2026-12-14 19 合回时补（parallel-tickets，ticket-19）：删改版报告时，定格拦「还有没走完的一轮」的判法（`revision._unfinished_rounds`，现在只认 `.report.md`）要改成认交还记录 `.handback.md`，和 `tool_fixes.open_rounds` 同一认法（07 若先改步的存法就照 07）。
- 2026-12-14 16 合回时补（parallel-tickets，ticket-16）：`check.py` 两句检查不过的提示改成「漏做的补上重跑；检查本身错了用 `move_out.py` 挪出去，其余照常走」，删清单的检查时保留这层说法、不加放行开关（16 有测试核参数）。交还前的检查多了第 9～11 项（回来的那一处有着落、第二次要有 `deferral` 题、挪出去的反馈这一轮不准改），挪出去的那一处免第 2、5 项；交还那几句里「几处挪到下一轮」仍由 `check.py handback` 报，「这一轮补做了什么」由会话写一句、没有计数。删改版报告时：定格的「没走完」改认 `.handback.md`（19 已登记），提前结束的一轮同样只有 `.handback.md`；`move_out._open_round` 也认 `.report.md`，一并去掉那半句。
- 2026-12-14 07 合回时补（parallel-tickets，ticket-07，合回 bd9bdb40）：`revision._unfinished_rounds`、开头判断、总览、`move_out`、`tool_fixes` 已统一认 `round_step.closing`（交还记录或旧流程 `.report.md` 在即走完）——上面 19、16 登记的那一处已做；`.report.md` 的存在性判断在旧 4 轮迁移之前不能去掉（主目录 4 轮都只有它）。续跑（`round_checks.resume`）已不读处理清单（不再调 `before_asking.presence_problems`），本票不用再改它；开头判断里剩下讲清单与报告的话（「清单第一行写明……」「清单开头写 `<!-- @only cut -->`」「问用户：上一次我有没有把改版报告交给你」）、`round_state.py` 打印的处理清单 / 报告两行仍归本票（旧步号已由 07 去掉）。round 文件按名字认（`round_step.round_paths`）与按内容认（`round_files` / `_unfinished_rounds`）还各有一份，删清单时可一起看要不要收成一份。
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：逐天判读已换成新流程，见 `references/agents.md`「逐天判读」一节与 `scripts/days.py`，不再产出 `<stem>.unjudged.md`。为此 11 已改掉 agents.md 里只讲逐天判读的几处：开头一句，「答题之后才发现缺核对」里半句，并删掉「出题前的检查拦下时」表里逐天判读那一行。事实核对那几段没动。旧清单流程里只为逐天判读留的代码，新流程已不用，删清单时一并去掉：`before_asking.asked_unjudged`、`unjudged_path`、`parse_unjudged`、`unjudged_problems`，`round_checks.py` 里调 `unjudged_problems` 的那一处，`plan_marks.unjudged_token` 与 `unjudged:<反馈编号>` 记号。
- 2026-12-15 09 合回时补（parallel-tickets，ticket-09）：
  - 前置里「回不来的写法核对不读清单」只做了一半。脱开清单与账本的是「撑不撑得住」：`round_checks.definition_supports` 只认 pattern 定义里现在还有的那句，`ledger <where>` 一律撑不住。出局清单里有哪几处回不来的写法，仍然只从 `.plan.md` 的 `@outbound` 块读，09 没给它另找住处。删清单时二选一：这道检查随清单一起去掉（spec 新流程里没有机检的出局核对，J 类靠 SKILL「能回来是默认」与 §4.7 的问题兜着），或者另定一个住处。
  - 「账本挂不再作数」已不读清单：`ledger.set_tag` 与 `tags_now` 只看 `counts` 现在的值。只剩 `plan_marks` 的 `@redefined` 还在算「第二段这条答了没有」。
  - 开头判断认改切法，读的是待办上的 `single_task: cut`（`round_checks.pending_cuts`），不读清单。清单、走完里的待办编号，新账本写 `pending:<待办编号>`，旧账本的 pending 行照旧写 `pending:<where>`（`round_checks._todo_tokens`），随清单一起删。
  - `retranslate.item_mark` 与读法的指纹仍借用 `plan_marks.line_mark`。删 `plan_marks` 时把这个函数挪到别处，算法不能变：账本里已存的指纹要对得上。
