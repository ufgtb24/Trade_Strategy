# 上线前重放旧 4 轮兜底

Status: ready-for-agent
Progress: done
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

- [x] 旧代码拦下过的每一处都有去处：新代码接住、本票已补，或已开问题文件。
- [x] 19 类每类在表里有一行。
- [x] 本票补的每处有测试；重放（04）结果与表一致。
- [x] 无人审：全部可机检；没接住又补不了的走问题文件。

## Validation responsibility

- 无（SL-V7 的收口在 04；本票是用它做的上线前兜底）。

## 完成记录

2026-12-15 parallel-tickets ticket-24，合回 d189a40a（票分支 impl/24-replay-old-rounds-backstop，尖 872a72fb）。证据全在 `evidence/24/`，读法见那里的 `README.md`。

**做了什么、结果**

- 两份代码：A = `b08b480f`（票 01 的合回；effort 开工前的 `d9b07f85` 的定格脚本没有 `--annotation-dir`，重放拒，`git diff --stat d9b07f85 b08b480f -- . ':!.scratch'` 只多 01 的改动，检查与判法一行没动），B = `df0dfc67`（调度分支合进本票分支之后）。命令：`replay.py new_step --a b08b480f --b HEAD --brief --out … --save …`，再 `old_report_words.py`、`tally.py --words … --detail`（README「重跑」一节）。重放护栏报真标注、轮次目录、源仓库 git status 前后都没变。
- 重放报 125 处不一样，逐步归到登记过的票（README「125 处不一样各归哪张票」：清单、报告、version_diff 那几步 84 处归 21，交还前的检查 8 处归本票新加的一步，其余 33 处归 07、08、09、15、16、17、21），没有说不清来路的。
- 旧代码在旧 4 轮里拦下 127 处（同一轮同一种拦法同一个对象算一处；升级按组算，只算两份报告都没改好的反馈）。去处：新代码在同一份旧材料上真跑接住 50、构造测试核 26、随 spec 或调度改成只报或去掉 28（出处是 21 完成记录的去留表）、旧检查本身没走到实质内容 23、重放核不了 0、没接住 0。19 类各一行在 `table.md` 开头；旧 4 轮一处没拦过的 10 类写 0，只说明没有真材料证明新流程接住了它们。
- 补之前没接住 16 处（B 类）：同一次形状上这一版新挪出来、他没评过、skill 没判也没摆逐天题的日子（11-19-1 五条、12-11-1 十条反馈），加 12-11-1 升级的一组（组里两条都还没评）。这些反馈状态是还没评、不算还在买，第 3、4 项管不到。按 §6.1 B 行（走完时的检查）、§3.4「每轮都判」补成交还前的检查第 12 项（调度定「拦」）：还有 skill 没判、也没摆逐天题的日子拦；有牵涉它的没答的题、这一轮挪出去了、只做一件事的一轮不拦。补完重放，16 处都由第 12 项拦下（升级那一组是在上一轮交还时）。
- 重放工具：加「交还前的检查」一步（新流程最主要的检查原来重放一次不跑）；抹平定格时刻 `backlog.at`（09 留言）；认「这一轮走完」改成交还记录 `.handback.md` 或旧报告都算，这一轮的 `.handback.md`、`.steps.yaml` 放进 `later`、交还前的检查之后才放回（07 留言）。
- 14、21 留下的对话样本尾巴：摘要「样本」「正样本冲突候选」两节、version_diff ⑤⑥ 的样本翻转并进对话样本（口径调度定）；look.py 冒烟照 21 的理由不接；14 列的另几处只认页面样本的读者（特征核对列、抽看、找图清单样本数）不是检查、本票不接。21 说原因标签对不上的 unjudged、lost 两支没有构造测试，补了。
- 交还前的检查在 mapping 没写基准 node 时原来抛异常栈（重放 11-16-1 抓到的，T 类），改成可预期的错：check.py 印「读不出：…」、以 1 退出。

**测试**

- 本票补的各有测试：`test_annotation_skill_days.py::test_handback_stops_days_nobody_judged`（第 12 项：拦、判完放、三种不拦）、`test_annotation_backlog.py::test_handback_without_a_reference_node_is_a_readable_error`、`::test_tag_mismatch_for_unjudged_and_lost`、`test_annotation_replay.py` 的 `test_handback_runs_with_the_post_round_ledger`、`test_compare_step_round_file_ignores_backlog_wall_clock`、`test_rounds_closed_by_a_handback_run_their_closing_steps`、`test_annotation_revision.py::test_digest_samples_and_conflicts_take_dialog_samples`、`test_annotation_version_diff.py` 的 `test_flips_take_dialog_samples_with_freeze_time_ledgers`、`test_flips_read_a_legacy_previous_ledger`、`test_cut_lines_with_dialog_samples`。⑤⑥ 与原因标签两支的测试各在改动拿掉时不过，核过。
- 全量（`run_suite.py run`，提交 df0dfc67，工作区干净）：ok 222、known 5（都是共用数据里缺行情的旧登记），没有新登记。页面测试按改动挑出 64 个（改了 `path2_web/`）：61 ok、1 known；另 2 个被我设的总时限截断，单独补跑都 ok。df0dfc67 之后的提交只改 `.scratch/` 与 `test_annotation_backlog.py`，后者连同导入它的两个测试文件重跑通过。
- 重放结果与表一致：`table.md` 就是从终版重放（B = df0dfc67）的 `--save` 输出数出来的，`replay-brief.md` 是同一次的简报。

**改了的共享机制**（用到它们的票：23 在做，合回前已经告诉它；20 在做，合回后告诉它；25 未开始，Comments 已补）

- 交还前的检查（`backlog.check`）多第 12 项，标 `# check: verdict`；`references/questions.md` 交还前检查表多一行。`backlog.gather` 在 mapping 没写基准 node 时抛 `BacklogError`。
- `replay.py`：多 `handback` 一步、`backlog.at` 换成 `<at>`、走完认交还记录、`later` 多两种文件。20 在 replay.py 也抹平了 `backlog.at`（它的 126c5edb，未合回），两处重复由后合回的 20 留一种。
- `revision.round_digest` 的「样本」「正样本冲突候选」两节读并进对话样本的样本。
- `version_diff` ⑤⑥ 读对话样本，两边都取定格那一刻的账本（`<R>.mapping-before.yaml` 与上一轮的），找不到时那一边按现在的账本算并在开头提醒一句。

**审查**：code-review 两份报告与处理在 `evidence/24/review-standards.md`、`review-spec.md`。硬违规 2 处、证据 2 处、spec 5 条，改了，只有 spec 第 4 条不改代码（下面的未安排人审行）。不改的坏味道各有一句理由：`_with_said` 参数多、两处「换账本加提醒」说法不同、第 12 项与 `_has_destination` 的例外不并。

**验收**

- [x] 旧代码拦下的每一处都有去处：`table.md` 逐处一节，没接住 0；没有要开问题文件的。
- [x] 19 类每类一行（`table.md` 开头）。
- [x] 本票补的每处有测试（上面列的）；重放结果与表一致（表从同一次重放的输出数出）。
- [x] 无人审：都是机检。下面三条未安排人审行是调度会话定的或本票定的口径，不挡本票。

**空档（§5.8）**：本票改动碰到、旧 4 轮一条都没有的记录（skill 判的逐天、牵涉反馈的没答的题、挪出去的记录、只做一件事的一轮、对话样本、旧格式账本、切法记录）由上面的构造测试核，重放报「一样」不算核过。靠模型的部分（读他的话、挑题、判逐天）重放管不到，不在本票判。

**限制**：旧 4 轮的会话文件比 effort 开工前的检查早，好几道旧检查在上面只核到格式（「没走到实质内容」那 23 处），那几轮旧代码本来会拦什么数不出来。重放用现在的 app，不是当年那一版。重放之外的三回（11-17 会话替他把读法答成逐天、11-18 方向题丢了、12-12 例子举错）列在 README，新代码由规则一、题跨轮常驻、事实核对闸接住，前一个只收窄、没关死（11 的结论）。

未安排人审：交还前的检查第 12 项「拦」（调度定）：同一次形状上还有 skill 没判、也没摆逐天题的日子，交还前拦下，三种例外不拦。上线第一轮在真数据上要判 10 条反馈、98 天（重放 12-11-1 那一轮交还前的检查报的数，与 11 留言一致），11 试的 22 天里读不出、要摆成题的约六成；会比他预想的题多。
未安排人审：version_diff ⑤⑥ 里对话样本的增改，和页面样本一样算「你改标注造成的」（调度定）；同一天页面样本与对话样本互相盖掉的，算同一张改判，不算一张删掉、一张新放。
未安排人审：version_diff ⑤⑥ 两边都取定格那一刻的账本（新的一边是这一轮的定格前原样，旧的一边是上一轮的），调度只定了旧的一边。这样和页面样本按定格截一致，一轮中途说的下一轮才报、只报一次；① 照 21 用现在的账本，因为它判的是反馈现在的状态，不是两版之间的差。

**写到共享位置的**：没有（真标注、真账本、主目录的轮次目录都没写；重放在临时副本上跑，原始输出含他的原话，留在本机临时目录、不入库，收尾时删）。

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
