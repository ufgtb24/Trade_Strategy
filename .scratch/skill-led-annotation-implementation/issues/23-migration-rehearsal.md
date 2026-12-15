# 迁移脚本与演练：在副本上搬进新流程、逐项对账

Status: ready-for-agent
Progress: in-progress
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
- **动他定义、样本或条件出处的**（§8.3 出处改写、§8.5 JZ 阶跃收在哪天、16 句里动定义的几句），单列成「要先告诉他」的一组。
- **计数先重数**（共用边界 5）。

## What to build

- 迁移脚本，读现有账本、标注与轮次材料，产出：
  1. 要起草进定义的句子（§8.1），出成起草题（12 的题型，过规则二）；
  2. 搬进账本的现在值与待办（§8.2、§8.5），用 08 的转换；
  3. 特征定义出处改写的改前改后（§8.3）；
  4. 第 4 轮 14 条与试走作答的去处（§8.5：进答题那一块、进待办、skill 接着改）；
  5. 还没评的约 100 天交 11 的代理判，读不出的成不带推荐的题；
  6. 16 句「读成 X」重新出成说明或题（10）；
  7. 不搬的列表（§8.4）。
- 在副本上跑一遍，出逐项对账表：他说过的每句话、定过的每个值、每条定义、第 4 轮每条、试走每个作答各去了哪，一条不丢；总数与「要先告诉他」的一组。
- 给 25 用的白话摘要：会变什么、一共几条（先白话、数字在后）。

## Scope and exclusions

- 不碰真数据；落盘与告知在 25。

## Acceptance criteria

- [ ] 对账表：旧账本里「用户说的」每一句、第 4 轮 14 条、试走作答每一条各有一个去处；不搬的都落在 §8.4 的几类里。
- [ ] 副本上迁移后：新账本读得出；重放（04）在副本上跑得通；起草题过规则二。
- [ ] 真账本的 sha256 前后一致（演练那段时间他没开会话、让会话往账本里记话时；记了的，变化只能出自那几句）；真标注（定义也存在里面）里演练前就有的批次一个没少、sha256 没变，演练期间他在页面上存的新批次不算（他没存东西时，就是批次清单前后一致）。
- [ ] 白话摘要与对账表进 `evidence/23/`。
- [ ] 无人审：本票只演练；他听、点头、答起草题在 25。

## Validation responsibility

- 无。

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
