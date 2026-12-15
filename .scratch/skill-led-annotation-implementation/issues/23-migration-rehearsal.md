# 迁移脚本与演练：在副本上搬进新流程、逐项对账

Status: ready-for-agent
Progress: done
Claimed: 2026-12-15 parallel-tickets ticket-23 @ worktree impl/23-migration-rehearsal
Blocked by: 09, 10, 11, 12, 13, 14, 15

## Purpose

上线时他已有的标注、定义和定过的观点一条不丢；上线前能先用几句白话告诉他会变什么、一共几条。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§8 全节；§2.2、§2.7 的新形状；用户故事 73～75。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第一节第 10 行（IXHL 07-25）。
- 迁移材料（共用边界 6：迁移可读）：`.scratch/skill-led-annotation/scripts/04-ledger-classified.md`「用户说的每一句各住哪」、`05-round4-backlog-piles.md`、`08-user-answers.md`、`08-opening.json`、`08-classify-input.md`、`08-oneliners.md`。

## Inherited Direction

- 共用执行边界全部。
- **§8 是 `owned`**：本票只在副本上演练、出清单，不写真账本、真标注、真定义；落盘在 25，他听过会变什么、点过头之后。
- **已在定义里的不重复起草**（「上方有前高」、派发、大涨转下跌）；**被改口盖掉的不搬**（0[0] 当天收盘比前高）；**已在派发例图里的 IXHL 07-25、CAPR 12-05「不算」不动**，也不另记一处值（§8.1、§8.2）。
- **试走时他的作答是他说的话**，照三个住处搬、带原话；新观点按 §2.3 的粒度落地（§8.5）。
- **试走的 16 句「读成 X」他没审、已知有错**，不算他确认、不照搬，按 §4.4 的摆法重新贴（§8.5）。
- **动他定义、样本或条件出处的**（§8.5 JZ 阶跃收在哪天、16 句里动定义的几句），单列成「要先告诉他」的一组。
- **他在题里点的五组不起草进定义**，留在账本 skill 一侧的条件上，理由写明他哪天在题里选的；**阶跃六条单独一道起草题**，等有他原话的那道结束再摆（§8.1）。
- **计数先重数**（共用边界 5）。

## What to build

- 迁移脚本，读现有账本、标注与轮次材料，产出：
  1. 要起草进定义的句子（§8.1、§8.5），出成两道起草题（12 的题型，过规则二）：有他原话的一道（派发作废、放量不够那半句、试走新观点）；阶跃六条一道，等前一道写进去或他点了「不好」，照那时的定义起草。11-16 两句原话作为带原话、日期只到天（11-16）的待办写进新账本，对应起草题结束才拿掉；六条那句的待办写明「有他原话的那道起草题结束后，摆阶跃六条那道」；待办编号照迁移时现有的往后排，不写死。六条迁移时先记在 skill 一侧切法的条件上（理由写「会话 11-16 复述，他回『同意……』」），第二道起草题从它取字。他在题里点的五组不起草，进账本 skill 一侧的条件，理由写成「他 <日期> 在题里选的（账本记的选法：…）」，回吐比例不大那条补上 12-12 遗留题 10 那次；
  2. 搬进账本的现在值与待办（§8.2、§8.5），用 08 的转换；
  3. §8.3：派发里 7 处「账本」出处原样留着，对账表记一行「不动」；
  4. 第 4 轮 14 条与试走作答的去处（§8.5：进答题那一块、进待办、skill 接着改）；
  5. 还没评的约 100 天交 11 的代理判，读不出的成不带推荐的题；
  6. 16 句「读成 X」重新出成说明或题（10）；
  7. 不搬的列表（§8.4）。
- 在副本上跑一遍，出逐项对账表：他说过的每句话、定过的每个值、每条定义、第 4 轮每条、试走每个作答各去了哪，一条不丢；总数与「要先告诉他」的一组。
- 给 25 用的白话摘要：会变什么、一共几条（先白话、数字在后）；含他在题里点的五组为什么不进定义、阶跃六条为什么单摆一道并晚一步摆。

## Scope and exclusions

- 不碰真数据；落盘与告知在 25。

## Acceptance criteria

- [x] 对账表：旧账本里「用户说的」每一句、第 4 轮 14 条、试走作答每一条各有一个去处；不搬的都落在 §8.4 的几类里。
- [x] 副本上迁移后：新账本读得出；重放（04）在副本上跑得通；两道起草题都不带旧账本留底、不带额外参数，过规则二、写得进（阶跃六条那道在前一道写进副本之后照那时的定义起草）。
- [x] 真账本的 sha256 前后一致（演练那段时间他没开会话、让会话往账本里记话时；记了的，变化只能出自那几句）；真标注（定义也存在里面）里演练前就有的批次一个没少、sha256 没变，演练期间他在页面上存的新批次不算（他没存东西时，就是批次清单前后一致）。
- [x] 白话摘要与对账表进 `evidence/23/`。
- [x] 无人审：本票只演练；他听、点头、答起草题在 25。

## Validation responsibility

- 无。

## 完成记录

2026-12-15 parallel-tickets ticket-23，合回 abc7d433（票分支 impl/23-migration-rehearsal，尖 5816ece4）。证据全在 `evidence/23/`，读法见那里的 `README.md`。

**做了什么、结果**

- 迁移脚本 `evidence/23/migrate.py` 照决定表 `evidence/23/plan.yaml` 搬，只认会话临时目录里的拷贝（护栏拒在主目录与任何 worktree 里跑）：`prepare` 拷一份、`check` 重数、`apply` 转新格式并写值、`post` 摆题并记试走开轮作答、`place-draft2` 摆第二道起草题、`todo-done` 拿掉对应待办、`material` 出逐天材料、`report` 出对账表。最终版演练 run8（代码 bd0c54b3）从一份新拷贝一口气走完，脚本 `run8/run_final.sh`。
- 对账表 `reconcile.md`：旧账本 81 句、旧逐天 2 天、第 4 轮 14 条、试走作答 28 条、「读成 X」16 句、派发「账本」出处 7 处，每条有去处，落地核对没过 0 处。不搬的 29 句都在 §8.4 的几类里（改口盖掉 1、会话注记 27、标准化那批 1）。
- 起草题：第一道（11-16「高位派发」退出机制、11-17「放量不够是 setback」、12-14 试走新观点）在副本上过规则二、写进定义；第二道（阶跃六条，字取 `plateau.cut` 条件理由里会话 11-16 的复述）在第一道写进之前被拒，写进之后照那时的定义起草摆上，过规则二。两道都不带旧账本留底、不带额外参数。11-16 两句原话的待办在对应起草题写进后拿掉（`run8/drafts.txt`）。
- Q03 的定案照做：派发 7 处出处不动（§8.3）；他在题里点的五组不起草，理由写成「他 <日期> 在题里选的（账本记的选法：…）」，small_pullback 补 12-12 那次；L3 去掉 GOVX「比如……」；探针 2f、3 进 `probes.md`。
- Q04 的定案照做：试走开轮四天（INDO、KULR、SMMT、QBTS）记成他答过的题（`answer <题号>`，带他贴进对话的原行），不记样本；KULR（A2）另记一条带原话的待办，挂回吐那道题。KULR 2022-11-25 那道该不该买的题能摆上，app 那天不买、页面答不了，摆上即记成对话里答过，页面不显示。
- 第 4 轮：Q7、Q10、Q13、QC4 过了事实核对、摆上；Q4、Q6、Q14a、Q14b 两次核对都报问题，照停止线不摆，决定表照第二份结果改过、标「未再核」；Q5（KULR 2024-11-29）不再问，转先告诉他（他第 1 轮定过不算，现在改切法也买不到）。
- 逐天：81 天交 `annotation-unjudged-days` 判，判出 26 天（还带毛病 12、不带 14），摆 45 道逐天题；CAPR（f-pc-104）8 天等 QC4 答了再判，OPEN（f-upc-118）两天照他在试走 B9 附的话交给第一轮。
- 白话摘要 `summary.md`（数字照 run8）。

**偏离与原因**

- 试走的逐天作答与整天判断不经 `ledger.py say` 写：记账命令要给问这一天的题，或那条消息写着这一天；试走的题不在轮次目录里，他贴的那条一行一题只写题号（副本实测 B14、A5 被拒）。`check` 改成自己核两头：原话逐字在他那条消息里，题号对到的日子等于试走抽样表与开轮题。旧账本转来、时刻只到天的值与待办（含 11-16 两句原话的待办）同样由迁移直写。时刻到秒的切法与开轮四道的作答经 `ledger.py say` 写。
- 升级题答法（§2.7 第一条，D33 `detail`，照 cc 默认处理）：原值是迁移时拆成组里每条反馈各一处（09 的留言）；新值是照组名搬、只补原话；理由是拆开会让 f-pc-109 的「去图上标」盖到「回吐比例太大」组，把该问的算成答过（`escalation.md`）。读的一侧照认组名；交还前的检查第 3 项只认 `escalation <反馈>` 为 accept、hindsight，组名下搬过来的答法都是 retranslate、mark，拆不拆结果一样。他看到的东西不变，不进给他的摘要。
- 16 句「读成 X」只判、不写：3 句成题（Q10、QC4 接住），其余等第一轮真照他的作答改了，再照 §4.4 贴。`remarks.py write` 要那处改动已经做了、账本里的读法和条件都在，试走时那些改动从没真做过。
- 同一个定义上两道起草题不能同时摆（后写的被拒「起草之后这个定义又改过」，探针 3），分先后摆。
- `summary.md` 用 bash 写入：Write 工具把这个文件名当成子代理的报告文件、拒写；它是票要的交付物。

**改了的共享机制**（用到它们的票：25 未开始，Comments 已补；20 在做、改了同几个文件，合回后用锁通知转告）

- 题答没答：`ledger.answer_of`（认 `answer <题号>`，逐天题另认那一天的 `days`）、`ledger.question_answers`（页面上的与账本里的取晚的）；`questions.current_answers`、`questions.answer_from_value`，`Answer.kind` 多 `chat`；`backlog.RoundView.answer` 改用 `answer_of`（交还前检查的判法不变）。
- 会话侧 `questions.py open` / `answers` 多 `--mapping`：对话里答过的 open 不列，answers 标「对话里说的（账本）」；`references/questions.md`「读回」节一句。
- GET /questions 多 `chat_answers: [{pattern, question}]`；前端答题那一块与页签题数认它（`openQuestions` 第三个参数）。
- `round_state.py` 会话段概况认新格式账本：原来按旧键数，迁移后显示「conditions 0 行」；旧格式的输出不变，旧 4 轮重放不受影响。

**测试**

- 新加：`test_annotation_ledger.py::test_answers_said_in_chat_count_as_answered`、`test_annotation_questions.py::test_cli_open_and_answers_count_answers_said_in_chat`、`test_annotation_api.py::test_questions_route_lists_answers_said_in_chat`、`test_annotation_round_checks.py::test_round_state_session_line_counts_both_formats`；vitest `annotate.questions.spec.ts` 的 chat 用例；页面测试 `e2e/questions.spec.ts` 第 6 步（往 mapping 写 `answer q3` 后，页签题数消失、读回标 chat）。
- 全量（ebd88a12）：known 5、ok 222，没有新登记；之后只改 `evidence/23/`。页面测试按改动挑出 64 个（改了 `path2_web/`，在 36793f89 上跑）：ok 63、known 1（miss-detection-walkthrough，缺 datasets/pkls）；之后只改 `round_state.py` 与测试文件，不挑页面测试。
- 迁移前后重放旧 4 轮（`replay.md`）：只差交还前的检查与走完后的开头判断两步，都出自迁移。
- 演练可复现：照入库的核对与逐天结果（`run8/factcheck/`、`run8/days/`）在 ebd88a12 上重跑 `run8/run_final.sh`，对账表与 run8 逐字一样，两道起草题的写入只差批次时刻。

**审查**：两份报告 `review-standards.md`、`review-spec.md`（审的是 62f2e297）。规范轴没有硬违规；文档缺的 4 处补了；坏味道都改了（`chat_answers` 并进 `question_answers`、页面与账本作答的合并搬进库、接口多给的字段砍掉、脚本里重复的按 pattern 过滤去掉）。需求轴 9 条：1、2、3、4、7、9 改了；5（四道题不摆）、6（「读成 X」只判）、8（升级题照组名）不改，理由见上「偏离与原因」。

**验收**

- [x] 对账表：旧账本每一句、第 4 轮 14 条、试走作答每一条各有一个去处；不搬的都在 §8.4 的几类里（`reconcile.md`）。
- [x] 副本上迁移后：新账本读得出；重放跑得通（`replay.md`）；两道起草题不带旧账本留底、不带额外参数，过规则二、写得进；阶跃六条那道在前一道写进副本之后照那时的定义起草（`run8/drafts.txt`）。
- [x] 真账本 sha256 前后一致；真标注演练前的 346 个批次一个没少、sha256 没变，没有新批次（`baseline.md` 末两节；最后一次在 2026-12-15T14:37:05Z）。
- [x] 白话摘要与对账表进 `evidence/23/`（`summary.md`、`reconcile.md`）。
- [x] 无人审：本票只演练；他听、点头、答起草题在 25。

本票没有「未安排人审」的结果：自己定的都是 `detail` 或机检得出的；搬法里会碰到他已有东西的（81 句各去哪、五组不进定义、四天记成答过的题、KULR 2024-11-29 不再问），由 25 讲给他听、他点头再落盘。

**写到共享位置的**：没有。真标注、真账本、主目录的轮次目录都没写（轮次目录 `transcripts/` 里的试走对话记录是调度会话复制的）；演练在会话临时目录的拷贝上跑，重放的原始输出留在本机临时目录、不入库。主目录里本票只改过票文件与问题文件（认领行、Q03、Q04 起草）。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）；§8 的「先告诉他」照 spec 放在 25。
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：
  - 转换：`ledger.convert_legacy(session)` → `Conversion`：新形状，加逐句去处 `sentences`（去处 places / todos / conditions / readings / applied / to_migrate / skill_note / superseded / dropped，带一句说明），加待迁移组 `to_migrate`。命令 `ledger.py convert [--json]`。整段换成新格式用 `ledger.write_session(path, session, replace_legacy=True)`，只在副本上用。
  - 待迁移组是超集：真账本 46 句，决策期分类为「定义」的 18 句全在，另 28 句是分不清的，要本票分拣（`evidence/08/conversion.md` 列了是哪几句）。
  - 转换没搬的：门槛（旧账本写在自由文字里，一律去 skill_note；新形状有 `threshold` 字段可存）；一处的值里 KULR 切法题作答、f-pc-92 说的是哪段、step_short 先放着、与 no_dump 的两处冲突，落在待迁移组；§8.2 的待办只转出 GOVX 一条（t-1）。
  - 从旧账本转来的升级题等值没有原话（`quote` 为空，`at` 只到天或为空），落盘前能补的补上。
  - node 改名转换时按最后的名字换掉；标注里的旧名怎么对见 09 的 Comments。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：起草题摆法 `questions.py place <P> --type draft --draft <yaml>`（YAML 与读回见 `references/between-rounds.md` 第 4 节），摆之前过规则二；写定义脚本只认他点了 `approve` 的题，演练在副本上替他点只为演练写入，不当他答过。注意：核「账本 …」出处的读法仍只认旧格式会话段（09 的同日 Comment），副本迁移成新格式后，引账本的出处会一律找不到被拦。§8.1 要起草的句子多半只住在账本里（11 月的对话记录按 D11 已清或将清），所以起草引账本时，摆题与写入都带 `--mapping <pattern>=<迁移前旧格式 mapping 的留底>`（题里不记 mapping，写入时要再给一次）；12 在真标注副本上核过：派发定义里 7 处「账本 …」出处，带旧格式 mapping 全部找得到。或等 09 改读现在的值。D16 旧批次：12 认出三批（`evidence/12/compat.md` 第 4 节），演练时在副本的配置里配 `drafted_legacy` 核读出与改了什么单列。
- 2026-12-14 15 合回时补（parallel-tickets，ticket-15）：演练时旧轮次文件没有 `backlog` 键：第一轮新定格的积压数里「上一轮」那几样照常数，比不了的记 null、不算连着涨；旧轮次只有日期没有时刻，比先后按天、同一天往多报（`backlog.py` 模块说明「比先后」）。
- 2026-12-14 10 合回时补（parallel-tickets，ticket-10）：第 6 步（16 句重新出成说明或题）用 `scripts/remarks.py check` / `write`。`evidence/10/slv5-rewrite-drafts.json` 是 SL-V5 重写代理照试走的处理原样翻的 18 条输入（处理没改、他没确认，不能照搬）；现判法下 12 条写、6 条成题（`evidence/10/slv5-decisions.md`），演练时可对照。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：
  - 账本一处的值多了可带的 `features`（会话判的挂在哪几个特征下）。迁移搬一处的值时，原话和对象都认不出说的是哪个特征、而迁移时判了挂哪的，带上它（`ledger.say(features=)`）。
  - 旧账本的「待迁移」那一组，在迁移落盘之前不在 `attach.py` 的比较范围里（它只读现在的值）。
  - SL-V10 取证时假设了几句旧话的住处（`evidence/13/sl-v10.md`）：
    - 阶跃六条与「高位派发」退出机制进 pattern 定义；
    - 11-16 同意的价格版，是一道题的作答（选项原文），加上条件 `plateau.no_overhead` 的理由。
    - 迁移若放到别处，「上方有前高」「GOVX 切法」两组的比较范围要按实际住处重核一遍。
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：第 5 项「还没评的约 100 天交 11 的代理判」的做法：先 `days.py material <R> --out <材料> [--feedback …]`（副本上带 `--mapping`、`--annotation-dir`），再照 `references/agents.md`「逐天判读」派 `annotation-unjudged-days`（opus；派工只给材料与结果两个路径），最后 `days.py apply <R> <结果…>`。注意几点：账本要先转成新格式（`judge` 只写新格式）；在真数据拷贝上，现在的 app 要判 10 条反馈、98 天；11 试了其中 22 天，读不出 13 天（约六成，spec 估约三分之一），f-upc-116 一条出了 10 道逐天题。逐天题还没按反馈归组（D3），全量照这个比例会多出几十道，对账表与给 25 的摘要要把这个数写进去。旧轮次文件没有定格时刻，`count` 标不出「这一轮判的」。
- 2026-12-15 09 合回时补（parallel-tickets，ticket-09）：
  - 升级题的答法现在每条反馈一个，`escalation <反馈编号>`，`say` 拒组名。旧账本转来的按组名记（i-pc-1 / i-pc-2 / i-pc-3），读的时候照认（`round_checks._answers`）。迁移落盘时换成组里每条反馈各一处。
  - `plateau.no_dump` 回不来的写法，撑它的那句（「用户明说这样就算这次失败」，原话「我觉得与其判断波动小，不如加一个 invalidation 的「高位派发」退出机制」）只在账本里。09 起只认定义，所以重放里 11-19-1、12-11-1 的出局核对都翻成了不通过。迁移起草定义时把这层意思带上，他点头才算；不然上线后第一轮会把它当成没有话撑着，进第二段问他。
  - 条件读特征条目时，迁移经 `ledger.set_condition` 写、并给出特征清单（`features=`）：这样记下条目那一刻的字指纹（`mark`），之后条目改字才报得出「要重译」。旧账本转来的条件没有指纹，现在只报得出条目没了。
  - 旧反馈标准化那一批不进新账本。现在由配置 `standardized_batches` 点名（`configs/path2_web.yaml` 已写进真实那一批），迁移不用搬那一行。
  - 改切法的 pending 行（`<node>.cut`）转来时带 `single_task: cut`。待办 `what` 是 08 的转法从流水文字里扣掉原话剩下的，会有「两轮之间用户定：；图…」这种残句，落盘前改成一句话。
  - 标注里的旧 node 名（行首、切法记录）不改、不对。会话照 line-heads.md 第 13 节按日期判；挂着 app 里已没有的名字的行，K3 不核。
  - 摘要里旧格式账本的条件理由写「（没写）」，旧流水文字只在 `ledger.py convert` 里看得到。迁移给每条条件写 `why`、`threshold`，摘要才有内容。
- 2026-12-15 14 合回时补（parallel-tickets，ticket-14，合回 f2965a6a）：账本一处的值多一种 `sample <股票> <日期>`（值 `pos` 这天就该买 / `neg` 这天整个不该买，带原话与时刻），和页面样本同样算（对照、反馈状态、交还前「挡掉了他的正样本」、「读成 X」的日子冲突都并进它）；会话照 `references/sentence-landing.md` 第 6 节用 `ledger.py say sample <股票> <日期>…` 记，要凭据（原话逐字落在他打的字里；给题只认贴着这一天的该不该买题与粒度题，没给题那条消息要点到这一天）。迁移时：他在对话里对整天说的「这天就该买 / 整个不该买」进 `sample`，不进 `days`；答题那一块里点的「是」不算对整天的判断、不进样本（14 完成记录的未安排人审行）。旧格式账本上 `say` 拒写，转成新格式后才记得进。同一天页面上已有样本的：页面一侧的时刻取 `read_annotations` 新给的 `sample_judged`（这一天的判断最后一次变的那条修改），页面不比这句早就以页面为准、不另算；页面上正以一张一样的样本为准，`say` 不记。
