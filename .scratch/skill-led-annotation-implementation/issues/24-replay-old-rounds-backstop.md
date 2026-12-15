# 上线前重放旧 4 轮兜底

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-15 parallel-tickets ticket-24 @ worktree impl/24-replay-old-rounds-backstop
Blocked by: 09, 10, 11, 12, 13, 14, 15, 16, 21

## Purpose

旧规矩重搭时没搬的那些，防住过的错不会在新流程的脚本和检查里悄悄回来。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§6.1「上线前在标注副本上重放旧 4 轮兜底（SL-V7），旧规矩防住的错若回来了，那时按类补」；§6.1 表 19 类。
- D30；SL-V7（重放工具已在 04 验过）。

## Inherited Direction

- 共用执行边界全部。
- **只在副本上跑**（04 的工具）。
- **回来的错按类补**，补法照 §6.1 表「新流程里怎么防」那一列；补法要改已批准的条款时开问题文件，不自己定。
- **重放管不到靠模型的部分**（§5.8），那部分不在本票判。

## What to build

- 拿上线前的代码（现在的工作分支）与 effort 开工前的代码，对旧 4 轮各跑一遍。
- 把旧代码在旧 4 轮里拦下过的每一处（检查报错、核对不过、遗留题等）列出，逐处看新代码由哪一类机制接住；没接住的按类补，补不了的开问题文件。
- 结果表进 `evidence/24/`：19 类各一行，旧代码拦下的处数、新代码接住的处数与由哪里接住。

## Scope and exclusions

- 不做迁移（23）；不改已批准的条款。

## Acceptance criteria

- [ ] 旧代码拦下过的每一处都有去处：新代码接住、本票已补，或已开问题文件。
- [ ] 19 类每类在表里有一行。
- [ ] 本票补的每处有测试；重放（04）结果与表一致。
- [ ] 无人审：全部可机检；没接住又补不了的走问题文件。

## Validation responsibility

- 无（SL-V7 的收口在 04；本票是用它做的上线前兜底）。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 07 合回时补（parallel-tickets，ticket-07，合回 bd9bdb40）：开头判断与续跑的输出变了（结论按四步说、新开的次序改了、判断依据第一行多「工具修改:」读 checkout 所在仓库主目录的 git），重放的 `open`、`state.frozen`、`state.planned` 预计比出不同，原因在此（07 没跑重放）。轮次目录新加两种文件：`<P>/opened.yaml`（开轮记号，定格时去掉）、`<P>/<R>.steps.yaml`（一轮的记号）。重放按 `<stem>.` 在 `outbound` 之前拷这一轮的会话文件，`later` 里没有 `.handback.md` 与 `.steps.yaml`：重放新流程的一轮时 `state.planned` 会读到这一轮最后的记号与交还记录（旧 4 轮没有这两种文件，不受影响），重放新流程的轮次前要把它们加进 `later`。
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：旧 4 轮里会话把他对读法的回答推成逐天判断（11-17 f-pc-92 QBTS 05-08、05-09，C 类）的那一处，新代码由规则一接住：`ledger.say days` 要他打的字逐字含原话，并且那条消息点到这几天，或者给的是问这一天的逐天题，否则拒写。证据 `evidence/11/rule-one.md`。这道门只收窄了、没关死：任一句他打过、逐字含原话的话，配一道问那天的逐天题仍能记进去，对账时别写成完全接住。旧流程的逐天判读文件 `.unjudged.md` 不再产出，旧代码在那上面拦下的（缺判读、按另一版判的）由 `days.py apply` 的版本指纹核对与 `count` 接住。
- 2026-12-15 09 合回时补（parallel-tickets，ticket-09）：
  - 09 让旧 4 轮的输出变了 18 处，逐项解释在 09 完成记录的验收第 4 条：摘要账本一节、出局核对 no_dump 翻成不通过及它在清单与走完里的连带、开头判断那句的措辞、改版报告回溯的行号。拿 09 之前的输出当基准时，这些不算新的不一样。
  - 重放工具的缺口：定格 round 文件里的 `backlog.at` 是墙钟时刻，没被抹平。同样的 A、B 跑三次，有一次四轮各报一处不一样（差 7～8 秒）。在 `replay.py` 里抹平它，或把它算作已知的噪声。
- 2026-12-15 17 合回时补（parallel-tickets，ticket-17，合回 3574a08b）：开头判断（`round_state.py --pattern`）的判断依据第二行多了修的运行那一行（读给的轮次目录下的毛病记录目录），重放的 `open`、`state.closed` 两步拿修之前（没有这一行）与修之后的代码比，会多出这一处不同，原因在此。
- 2026-12-15 14 合回时补（parallel-tickets，ticket-14，合回 f2965a6a）：交还前「挡掉了他的正样本」（`backlog.gather`）和「读成 X」的日子冲突（`remarks.facts` / `day_conflicts`）现在并进对话样本（`ledger.merge_samples`）；旧 4 轮的账本里没有 `sample`，重放结果预期不变。`read_annotations` 多一个键 `sample_judged`，state 与原有各键不变（真标注副本上新旧各重放一遍核过，`evidence/14/compat.md`）。`round_checks.py`（约 585、1133、1504、1870 行）、`revision.py`（约 1254、1334、1966、2638 行）交给 `_pos_samples` / `feedback_check(pos_days=…)` 的样本，以及 `revision.start_round` 定格跑 app 的股票集合（要并进 `ledger.said_samples` 的股票，否则只在对话里说过的股票定格时不存买点），按提议留给 21 接，已告知、对方未回复；21 的完成记录里没写接了这几处的，本票接（换成 `merge_samples` 的结果、并进对话样本的股票）或上报调度会话。还没接对话样本、只认页面样本的读者：`feature_checks`（特征核对列的正样本）、`pool_sample.py`（抽看跳过有样本的股票）、`heads.pos_conflicts`（切法记录与正样本的冲突候选）、找图清单 `charts` 页的样本数；旧 4 轮不涉对话样本，重放看不出它们，别把它们当成重放漏报。
- 2026-12-15 21 合回时补（parallel-tickets，ticket-21，合回 74625992）：
  - 本票让旧 4 轮的输出变了 111 处（A = ae4d3d26 对 B = a07f3c8c），逐类解释在 `evidence/21/replay-explained.md`：清单与报告那 7 步新代码报用法错；`diff` 两步旧代码没有；`report` 两步新代码没有；摘要去掉遗留题、升级两节与 `mention:` 号；自查还没对到 node 的特征改成照列；开头判断与状态里清单 / 报告那几行；定格提示的一句。拿 21 之前的输出当基准时，这些不算新的不一样。
  - 去掉的每项检查与现在谁管，列在 21 完成记录的表里。其中改成只报不拦或没有机检的（K1 逐句、K2、K3、K6、和 app 相反的样本、出局清单、自查还没对到 node 的特征、原因标签对不上、只改切法一轮的待办），是调度定的或照 spec 的，表里写了出处；本票对账时算「随 spec 改成只报」，不算漏接。旧代码在旧 4 轮里怎么拦，用旧代码跑一遍重放、看 A 边那几步的输出就有（21 的原始输出在执行者本机，不入库）。
  - 14 留下的调用点：21 接了 `start_round` 的股票集合、摘要和 version_diff ① 的反馈状态；`round_checks.py` 那四处随删掉的检查一起删。没接：version_diff ⑤ ⑥ 的翻转（对话样本的改动算不算「你改标注造成的」要先定口径）、摘要的「样本」「正样本冲突候选」两节、自查的 look.py 冒烟（冒烟，不是对照）。旧 4 轮没有对话样本，重放看不出这几处。
  - 本票的空档（旧 4 轮一条都没有、本票又碰到的材料：对话样本、切法记录、样本翻转、`@only`、核对结果、交还前检查）各配了构造测试，清单在 `replay-explained.md`。`_tag_mismatch` 的 unjudged、lost 两支没有构造测试。
