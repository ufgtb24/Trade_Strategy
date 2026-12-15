# 「读成 X」说明、「不对」与发给他的字查内部词（过 SL-V5 上线前部分）

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-10 @ worktree impl/10-read-as-notes-and-internal-words
Blocked by: 06, 08

## Purpose

skill 多推了一步的读法贴在那道题或那条反馈旁，他一眼认出读错、点一下撤回；该问他的读法变成题，不会写成一句说明就生效；给他看的字里不混内部词。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§4.4 全节；§4.3「其余说明贴在页面上」与「发给他的文字先查内部词」；§7.1「『读成 X』说明」；用户故事 26～28；§6.1 表 N 类。
- D15（说明放轮次目录）、D19（「不对」的界面名）、D29；SL-V5。

## Inherited Direction

- 共用执行边界全部。
- **只写多推了一步的**，判据由脚本核：记下的和改的恰好是他点的那个选项的原文、恰好在那一处才省；碰到别的股票、别的反馈、别的条件的出处、定义，或推出一条通用的读法，都写（§4.4）。防：成批列着他读不动，真有风险的几句混在里面认不出。
- **两种情况改成题、由脚本核**：新读法和他自己标过的日子对不上；同一条反馈上两句处理互相打架（§4.4）。防：本该问他的写成一句说明，他没看到就生效了。
- **改之前不先给他看**，读错靠这一句和「不对」认出、撤回（票 03 第 3 条的保留部分，`.scratch/skill-led-annotation/issues/03-who-does-what-in-a-round.md`）。
- **「不对」由页面写进标注**（D14 的回答记录），下一轮撤回这一处。
- **内部词口径照 D29**：词表里的词与 node 名不算；反馈编号、特征编号、脚本名、内部字段名、步骤号算。这是管「长什么样」的检查（§5.7 的分类，标记由 20 统一加）。
- **SL-V5 盲核不给已知答案**：派的核对代理看不到 SL-V5 列出的那几份材料，也看不到本票与 spec 的这一条。

## What to build

- 说明的存法（轮次目录，D15）；会话侧写说明的命令，写前跑两项脚本核（省不省、要不要改成题）；页面把说明贴在题或反馈旁、带「不对」；读回「不对」、下一轮列出要撤回的那几处的命令。
- 内部词检查：一个检查函数与命令，供写题、写说明、交还那几句、下一轮开头说明调用；05、06 的写题命令与本票的写说明命令接上它。
- skill 文字：references 新写一份「读成 X 与给他看的字」。
- SL-V5 上线前部分，照 SL-V5「怎么判」：先派没参与的代理（不低于 opus）照他的原话和作答盲核那 16 句、找出全部读错；再把那 16 句的原始材料交给新写法重写一遍；逐处比对。核对脚本放 scratchpad。

## Scope and exclusions

- 「挪出去」的旁注在 16；盖不盖的判断在 13；事实核对代理改核题与说明在 21。

## Acceptance criteria

- [x] 单测：恰好复述他所选选项原文、恰在那一处的，不写；碰到别的股票 / 别的反馈 / 定义、或推出通用读法的，写；新读法与他标的日子对不上的、同一反馈两句打架的，转成题、不写成说明。
- [x] e2e（临时后端）：说明贴在对的题或反馈旁；点「不对」后读回，下一轮撤回命令列出这一处。
- [x] 内部词：D29 的每类各一例被拦、词表里的词与 node 名放过；写题命令遇到内部词拒写。
- [x] SL-V5：盲核结果与重写结果的逐处比对表进 `evidence/10/`；盲核找出的每一处（连同已知的 4 处）都被写出或变成题才算过，少一处即没过，照 SL-V5「不过」开问题文件。
- [x] 未安排人审：说明读不读得懂、能不能让他认出读错；原因：spec 定上线后第一轮并进 SL-V2 再看，不挡上线。

## Validation responsibility

- SL-V5 上线前部分的收口票；上线后那遍并进 SL-V2（票外）。

## 完成记录

合回提交 `e96bca20`（本票分支尖 `1ee06504`）。全量与页面测试挑选在 `4716217c` 上跑（调度分支到 `aecaf7b0` 已合进来，含票 15）；之后到分支尖只多了 `evidence/10/` 下的证据。证据在 `evidence/10/`：`review-standards.md` / `review-spec.md`（两轴审查原文与处理）、`slv5-blind-check.md`、`slv5-rewrite-drafts.json`、`slv5-rewrite-notes.md`、`slv5-decisions.md`、`slv5-compare.md`（SL-V5 上线前部分）、`compat.md` 与它用的 `compat.py`（两台机器兼容）、页面截图三张、`tests.md`（全量、页面测试挑选）。

**做了什么**

- 贴在页面上的说明（D15，模块 `path2_web/annotation/remarks.py`，模块说明写全了存法与判法）：存在 `<轮次目录>/<pattern>/remarks/<本机日期>-x-<机器名>-<n>.json`，两种——`read_as`（「读成 X」的 `read`、「所以改成 Y」的 `change`，指向账本的键 `readings` / `conditions`，会话报的碰到的东西 `stocks` / `other_feedback` / `definitions` / `general` / `days`）与 `remark`（其余说明 `text`，不判）；贴的地方恰一种：题、反馈、样本、一张图。撤回记录另存 `<日期>-<编号>.revoked.json`（带他点的那条记录，或他在对话里的原话）。
- 判法（§4.4，`decide`）：**省**只在贴着他用选项答过的题、读成的与账本里记的读法恰是那个选项的原文、碰到的不出那一处（题的那只股票、贴着那天的他的反馈与样本、题写着的反馈）、没有定义与通用读法、日子只有题那天时；**改成题**两种——判下的日子和他标过的对不上（正负样本、该不该买的作答、盲看标记、他标的反馈那段〔他说过那天不算、或那条不再作数的除外〕、他说过的还算 / 不算），同一轮同一条反馈上两句打架（同一行读法读成两样、读的不一样却改同一条条件、同一天判反）；其余都**写**。没有放行开关。
- 读法只存一处（08 的留言）：读法的值只在账本 `by_session.readings`，说明只存给他看的那句和指向账本的键，写时键必须已在账本里。
- 「不对」（D19，界面名 `wrong`；照 12 的留言不用 approve / reject / agree）：页面写一条回答记录 `{question: <说明编号>, value: wrong}`，再点删掉它（撤回「不对」）；`store.py` 校验 wrong 与说明编号互为条件；`questions.answers`、前端 `answeredKeys` 不把它当题的作答。
- 内部词（D29，`path2_web/annotation/internal_words.py`）：记录编号、待办编号、批次编号、脚本名与文件名、命令、内部字段名、步骤号；放过词表词头、pattern 名、node 名。接进：摆题命令（含起草题会话写的那几段）、写说明命令、交还前的检查（`check.py handback --text`，票 15 的检查加第 8 项）；另有查字命令 `scripts/internal_words.py` 给下一轮开头的说明与会话里成段的说明。
- 会话侧命令 `.claude/skills/annotation-round/scripts/remarks.py`：`check` / `write` / `remark` / `list` / `revoke-list` / `revoke`。
- 页面：答题那一块里，贴在还摆着的题旁的说明画在那道题下面；其余在 `remarks` 一览（新写的在前），贴在答过的题旁的另带题干（`text`）与他的作答（`answer`）；侧栏 feedback 页在那条反馈下面贴它的说明；每条带 `wrong`。后端只读路由 `GET /remarks`。
- 开轮积压数 `counts.notes`（票 15 留下的 null）：上一轮贴在页面上的说明条数，后来撤回的也算；说明文件有读不出的、或没有上一轮为 null。
- skill 文字：新写 `references/remarks.md`（读成 X 与给他看的字）；SKILL.md 第 4 步读齐输入的输入清单加「他点了『不对』的每句说明」、改版中第 5 条指过去、索引一行、删「还没做出来的」里 10 一行；`references/questions.md` 交还前的检查拦下表加内部词一行。

**验收**

1. 单测：`tests/path2_web/test_annotation_remarks.py`（省、写、两种改成题各情形，写的命令拒写、没有放行开关；「不对」读回与撤回清单；读坏文件）、`test_annotation_backlog.py`（`counts.notes`、交还那几句查内部词）。通过。
2. e2e（临时后端）`path2_web_ui/e2e/remarks.spec.ts`：说明贴在对的题与反馈旁（还摆着的题下面、答过的题带题干与他点的选项、侧栏那条反馈下面）；点 `wrong` 读回、`revoke-list` 列出、再点撤回后不列；会话写撤回记录后不再贴着；题的作答读回仍是原来的选项。通过，截图 `remarks.png`、`remark-beside-feedback.png`、`remark-wrong-on.png`。
3. 内部词：`test_annotation_internal_words.py`（D29 每类各一例被拦；词表里的词、node 名、pattern 名放过）；写题命令拒写 `test_annotation_questions.py::test_cli_place_refuses_internal_words`、起草题 `test_annotation_draft.py::test_cli_draft_refuses_internal_words_in_what_the_session_wrote`。通过。
4. SL-V5 上线前部分：**过**（`slv5-compare.md`）。盲核代理（opus，没看已知答案）在 14 句里找出 21 处读错（已知的 4 处在内）；重写代理（opus）把 16 句原样的处理翻成 18 条写说明的输入；逐条交给判法：12 写、6 改成题、0 省，每处读错所在的句都写出或成题。审查后判法改了三处（打架多认一种、他说过那天不算的不算对不上、他说过不再作数的反馈那段不算对不上），在修后的代码上重判，仍过。核对脚本留在 scratchpad。
5. 未安排人审：说明读不读得懂、能不能让他认出读错；原因：spec 定上线后第一轮并进 SL-V2 再看，不挡上线。

**兼容（共用边界 10，`compat.md`）**：现有标注副本新旧代码读出逐键相同；旧代码读到 `wrong` 回答记录整个标注目录报错、点名那个批次文件，不悄悄少读；轮次目录里的 `remarks/` 不碍旧代码读题。两台机器都更新代码后他再点 `wrong`。

**改了的共享机制（给后续票）**

- `store.py`：回答记录 value 加 `wrong`（question 是说明编号 `x-…`）；`store.WRONG`。
- `questions.py`：`written` 公开（原 `_written`）；`answers` 跳过 wrong；新一节「修改引用」排在票 15 的「题的结束」之后。
- `mapping.node_ids(mod)`；`internal_words.allowed(pattern)`（pattern 名加 node 名）。
- 轮次目录每个 pattern 下多 `remarks/`；接口 `GET /remarks`（`problems_bi` 已登记进悬停两版规则）。
- `backlog.py`：`counts.notes` 有值了；`check(handback=…)` 多一项内部词。
- 前端：`annotate/questions.answeredKeys` 跳过 wrong；新的 `annotate/remarks.ts`、`stores/remarks.ts`、`components/RemarkItem.vue`；`QuestionList.vue`、`FeedbackPage.vue` 画说明。

**agent 默认与自己定的**

- 「打架」只认三种（见上）；第二种「读的不一样却改同一条条件」是审查后加的默认，在 SL-V5 的 18 条上多问了 3 句（第 6、13、15 句）。两句都没报改了哪条条件的打架（SL-V5 第 3、12 句）认不出，靠两句都贴在页面上让他认。
- 「碰到什么」除账本条件的出处外全靠会话报；`references/remarks.md` 要求拿不准就报。会话少报时会怎样没测。
- 内部词按样子认（编号样式、扩展名、带下划线 / 点 / 驼峰的标识符、四步之外的步骤号）；拦错了照「工具出毛病时」记毛病、换个说法先发（`references/remarks.md`）。
- 说明条数的口径：上一轮写的、含后来撤回的。
- 内部词放过 pattern 名：D29 字面只列了词表里的词与 node 名；pattern 名是他起的名字（如 new_step），他在页面上、原话里都用，审查报告说「需定」，本票定为放过（`internal_words.allowed`）。
- 坏味道没改的理由见 `review-standards.md` 末节。

**审查之后才加、两份审查报告都没看过的**（未经独立审查）：开轮积压数的 `counts.notes`；交还前的检查第 8 项（交还那几句查内部词，改了票 15 已交付的检查的行为）；`Facts.retired`（他说过不再作数的反馈那段不算对不上）；页面测试清单里 `feedback-verdicts` 的 `serial`（那次超时的原因没查清，见 `tests.md`）。各自有测试，全量与页面测试挑选都在其后跑过。

- 未安排人审：「打架」多认的那一种多问的题会不会嫌烦；原因：上线后 SL-V2 看，多问一次不藏读错、不挡上线。
- 未安排人审：他答「盖掉」、会话照着撤掉他自己那条反馈而账本没记它不再作数时，再写「读成 X」会被判成题再问他一次（SL-V5 第 14 句）；原因：同上，SL-V2 看。

**界面与数据的新词（给 25 过目）**：答题那一块的 `remarks`（说明一览）；一条说明上的 `read_as`、`change`、`remark`、`text`、`answer`、`wrong`（D19 的「不对」）；回答记录 value `wrong`；说明的种类 `read_as` / `remark`。

**没做**：下一轮开头的说明（19）和会话里成段的说明没有自动检查，靠 `references/remarks.md` 要求发前跑查字命令。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行照 spec SL-V5 的安排）。
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：新账本把 skill 对他某一行话取的读法存在 `by_session.readings`（`<记录编号>/<行号>` → 读法与那一行字的指纹，命令 `ledger.py reading`，见 `references/ledger.md`「读法」）。本票的「读成 X」说明存在轮次目录，两处可能说的是同一件事：定一下读法只存一处，还是两处各管什么，别让同一个读法在两处各有一个值。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：回答记录（kind reply）的 value 现在有 drop / later / choice / approve / reject；`approve` / `reject` 已被起草题（他点「好 / 不好」）占用，本票「不对」写成回答记录时别撞名，也别用 `agree`（切法记录的「认可」）。
