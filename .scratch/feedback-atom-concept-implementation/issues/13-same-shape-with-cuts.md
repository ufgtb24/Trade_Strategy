# 认同一次形状并上切法，每版核对切法记录

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-13 @ worktree impl/13-same-shape-with-cuts
Blocked by: 08

## Purpose

app 把你眼里的一段切成几段、错买点挪了位置时，页面仍显示还红着或还没评；每份切法记录在新一版差几根，有一个函数如实报出来，页面和报告都照它。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 6 节全部；「agent 默认」D20、D21、D22；Testing Decisions 第 2 条与「真数据核一次接通」；第 0 节「后端只做投影」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)（认同一次形状并上切法，用户 2026-11-20 定）。
- 前作：`.scratch/annotation-path2-implementation/issues/17-reference-node-family-status.md`、`19-verdict-based-feedback-status.md`、`21-point-range-reference.md`（现行判法与基准 event 起止的存法，见各自完成记录）。

## Inherited Direction

- 共用执行边界全部。
- **并上，不是替换**：新一版 hit 的基准 node 的 event，和反馈存下的任一段基准 event 起止、或你对基准 node 的切法记录那段共用至少一根 K 线，就算同一次；切法记录不写进存下的起止，只在比对时并上。防的是：app 把你眼里的一段切成几段后，挪了位置的错买点显示成改好了；你把段拨短时原来认得出的同一次丢掉。
- 其余判法照现行规则，不因本票改（三种反馈同一套、几档取最重、只看日期、第三态、正样本日当「不算」）。判法只有一份（`path2_web/annotation/match.py`），页面与报告都照它。
- **每版核对是一个纯函数，只报事实**：先认同一次形状（用存下的基准 event 起止，认不出时退到「这个 node 的事件与用户那段共用 K 线」），再在那次形状的 hit 与候选里取这个 node 的事件组；报动过的每一头在各个 hit 里 app 是哪天、差几根、变不变；一段盖住几组；整个落在一组里没有；否认的事实（有没有和否认那段共用 K 线的事件、越没越出那段）。只比日期、K 线根数和 node 名；「算不算对上」由会话按端点类别判，函数不判。防的是：后端带上走势语义，换一个 app 就判错。
- **容差 0 根，一律报差几根**（D21）。防的是：JZ 那种差 2 根被容差吞掉，以后被报成「已按你的切法」。
- 事实的归类名照 D22（`detail`，会话在报告里翻成白话）。

## What to build

- `match.py` 认同一次形状时并上切法记录。
- 切法记录的每版核对纯函数。
- 反馈状态接口顺带给出这些事实（供 10 的 `≠app` 悬停、17 的侧栏、19～21 的报告用）。

## Scope and exclusions

- 不改界面（`≠app` 的显示在 10）；不写报告（19、21）。

## Acceptance criteria

- Testing Decisions 第 2 条所列每一项各有一例测试（`tests/path2_web/test_annotation_match.py`，核对函数同文件风格另起）；现有票 16、票 17「拦什么、放什么」用例全部照过。
- 照 Testing Decisions「真数据核一次接通」那一段做一次（只读当前 new_step，结果不进例子文件）；那两份切法记录只写在临时标注目录里，不进 `annotations/`；结果存 `evidence/13/`。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:78` feedback 后半、`:83` 基准 event 起止、切法记录词条末尾；旧 spec 1.11「核对」、6.13「状态判法」、V16-1「怎么判」。旧 spec 改后的新文字列进完成记录。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检（含真数据核一次接通）。

## Validation responsibility

- `AF-V3`：本票是家（换版核对的事实），不收口，状态保持未验证。
  - 前置：照 AF-V3「验之前」，其余全部。
  - 验得了靠：本票核对函数那组测试与「真数据核一次接通」的 JZ 一例；21 报告里「切法记录现在怎样」一节的数字取自本票的函数。
  - 怎么判：照 AF-V3「怎么判」。谁验：有切法记录之后第一次改版时，由那一轮会话验。
- `AF-V12`：参与（否认的事实）；家在 20。

## 完成记录

- **合回**：`impl/13-same-shape-with-cuts` 用 `--no-ff` 合进 `annotation-path2`，合并提交 58b7007。测过的代码版本 1e0f63c（其后的 e330262 只改证据文件）；调度分支自 4cc0822 起没前进，合并后的树与测过的一样。
- **做了什么**
  - 判法（`path2_web/annotation/match.py`）：认同一次形状时并上这一次形状上用户对基准 node 的切法（`reference_spans_with_cuts`），`same_shape_hits`、`feedback_check` 末尾判 unmatched / lost 那一处用同一个取段函数；`feedback_check` / `feedback_status` / `feedback_hits` 多一个可选参数 `cuts`（不传与不带时逐字相同）；`pattern_cuts(state, pattern)` 把重放状态里这个 pattern 的切法记录按股票分好。
  - 每版核对纯函数（新模块 `path2_web/annotation/cut_check.py` 的 `check_cut`）：只比日期、K 线根数和 node 名，只报事实；归类名照 D22。
  - 取数（`path2_web/app_run.py`）：`app_buys(..., nodes=True)` 另带各 node 的事件（每个 hit 绑的 `HitBuys.nodes`、全部的 `AppBuys.node_spans`）和 app 的全部 node 名 `node_names`；能 JSON 往返；不要时 `to_dict` 与旧格式逐键相同（旧 round 文件照读）。
  - 反馈状态接口（`GET /feedback/status`）：判法并上切法记录；顶层新键 `cuts: [{id, symbol, check, reason}]` 给这个 pattern 每份切法记录（不论挂没挂反馈）的核对事实，读不到行情时 `check` 为 null；只有切法记录、没有反馈的股票也跑 app。`items` 等现有键不动。
  - 页面与报告同一份判法：前端 `annotate/feedback.ts` 的 `feedbackHits` 跟着并上（`referenceSpansWithCuts`，`stores/feedback.ts` 给 `SelSources.cuts` 这张图的切法记录），与后端过同一份例子文件；改版报告、摘要（`revision.py`）、轮次检查（`round_checks.py`）的判法调用都传进切法记录。前端只加了类型 `CutCheck` 等，不改任何显示。
- **验收对照**
  - Testing Decisions 第 2 条（测试在 `tests/path2_web/test_annotation_match.py`、核对函数另起 `tests/path2_web/test_annotation_cut_check.py`）：
    - 认同一次形状：只和切法记录那段共用 K 线的 hit 在没评的日子买 → 还没评（例子文件「票13 只和切法记录共用 K 线」）；切法记录比存下的段短时原来认得出的同一次照样认得出（「票13 并上不是替换」）；切法记录不写进存下的起止（`test_cuts_change_only_what_the_union_adds`）。另加放过一面：另一次形状的切法记录不并（「票13 另一次形状的切法记录」）、否认 / 补认 / 别的 node 上的不并、认得出就不进第三态（全记不算是 unmatched 不是 lost）。
    - 切法核对各一例：一组且动过的头都对上（follows）、一头差 1 根（off，报 −1）、一段盖住两组（split）、一段只是一组的一部分（merged）、这一次没了（not_found）、node 没了（node_gone）；跟着买点日走的那一头在几个 hit 里变化如实报出（`varied`）；否认三种事实（不再认出 / 还认出 / 被并进更大的同名事件，最后一种 `exceeded` 为真、kind merged）。
    - 现有票 16、票 17「拦什么、放什么」用例全部照过（例子文件原有 44 例前后端都过）。
  - 真数据核一次接通（`evidence/13/real_data_check.py` / `.out`，只经 `read_annotations` 读真标注，两份切法记录只写在 scratchpad 的临时标注目录里，写前断言不在 `annotations/` 之下；真标注目录 `ls -laR` 的 md5 跑前跑后相同）。当前 new_step（app_ver 5b25f7264e95fc23）经状态路由：
    - GOVX f-pc-107：不带切法记录 unmatched；并上阶跃 07-25→08-01 后 unjudged，还没评的日子正是 08-09、08-15，与 spec 一致。
    - JZ（阶跃 01-05→01-13）：这一版那里没有 hit，只有两段阶跃候选。01-04～01-11 那段报起点差 −1 根、终点差 −2 根，与 spec 一致；另一段 01-04～01-06（一个 01-09 就结束的平台候选里的阶跃）报终点 −5。终点 `varied` 为真，kind off。
    - GOVX 那份的核对：买点用的阶跃 07-28～08-01 终点差 0 根；用户那段里另有没进 hit 的阶跃 07-25～07-26，两段不共用 K 线，kind split。
  - 「上线时同步改」：`path2_web/GLOSSARY.md` feedback 那句「同一次形状（按基准 node 认，并上用户对基准 node 的切法记录）」、基准 event 起止、切法记录词条末尾「，以及认同一次形状（见基准 event 起止）」，都照 spec 给的字改；旧 spec 新文字见下。
  - 测试（`evidence/13/test-runs.md`）：后端 `pytest tests/path2_web tests/scripts` 1203 通过、2 跳过、1 失败（`test_serialize_tbseg_walked_from_container`，读本机没有的 `ACUT.pkl`，开工前基线就失败，与本票无关）；vitest 1862 例全过；vue-tsc 0 错误；改动文件新加的行 grep `docs/research` 为空。本票不改界面，没跑 e2e，没动 `configs/path2_web.yaml`。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（照抄）：
  - 1.11「核对」：开头括号加「11-20 并上你的切法记录，`.scratch/feedback-atom-concept/spec.md` 第 6 节」；「新一版里有 hit 的基准 node 的 event 和它、或你对基准 node 的切法记录那一段共用至少一根 K 线、这个 hit 在你没标的日子还在买，……你说过「不算」的不计。切法记录是「并上」不是「替换」：你把段拨短时，原来认得出的同一次照样认得出；它不写进存下的起止，只在比对时并上；只并这一次形状上的那份（和存下的起止共用 K 线的），否认、补认不并。」
  - 6.13「状态判法」新加第一条：「认同一次形状用的起止 = `reference.spans` 并上这一次形状上用户对基准 node 的切法记录（`annotated_cut`：node 是 mapping 声明的基准 node、拨过或认可过的——否认、补认不算——、用户那段或它的 `ref`、`seen` 与 `reference.spans` 的某一段共用 K 线的那几份）的用户那段。是并上不是替换；切法记录不写进 `reference`，只在比对时并上；没有 `reference`、或 `reference.node` 不是现在声明的基准 node 时没有可对的起止，也不并切法记录。下面说的「存下的起止」都是并上之后的；」原第一条「与 `reference.spans` 的某一段」改成「与存下的起止的某一段」；「判法只写一份」那条改成「买点日 + 反馈 + 这只股票的切法记录 → 状态；改版报告、摘要、轮次检查调同一份」，末尾加「状态接口另给这个 pattern 每份切法记录的每版核对事实（`path2_web/annotation/cut_check.py`，只比日期、K 线根数和 node 名，只报事实，「算不算对上」由会话判；容差 0 根）。」
  - V16-1「怎么判」：「会话对每条整族反馈对照图逐条核一遍；认同一次形状已并上切法记录，核对时把切法记录那段一并算进去。」其余照旧。
- **本票自己定的做法**（10、17、19～21 照它读；都是实现选择，错了在使用中看得出）：
  - 哪份切法记录并进哪条反馈：同一只股票、同一个 pattern、node 是 mapping 声明的基准 node、拨过或认可过的；它的用户那段、`ref` 或 `seen` 和反馈存下的某一段共用 K 线才算这一次形状上的。否认（说这里根本不该有）、补认（说还该有另一次）不并。没存 `reference` 的反馈不并（一天、一段的照旧只按范围判，整族的照旧 lost）。
  - 核对时认同一次形状：先用记录的 `ref` 认（基准 event 与它共用 K 线的 hit），认不出退到「这个 node 绑的事件与用户那段共用 K 线」的 hit。切的是基准 node 时两路一直都算（同判法的并上，防 ref 只碰到前一段、漏掉后一段）；别的 node 照 spec 字面先 ref 后退（防相邻形状的复合事件重叠被并进来）。
  - 候选 = 这个 node 不在任何 hit 里、和用户那段共用 K 线的事件（不论档位，含下一级子段；不用 look 工具「参与求解的顶层 node」那个取法，new_step 的阶跃是子段）。候选一直算组、算「切成几段」；各头是哪天只在没有 hit 绑着这个 node 时才从候选报。所以没进 hit 的候选也能把一份终点对上的记录归成 split（GOVX 现在就是）。
  - 差几根 = app 那天在窗口交易日里的下标减用户那天的（负数 = app 早），容差 0 根；`hits`、`ends.app[].hit` 是 `res.hits` 的下标（候选为 null）。
  - 归类先后：node_gone > not_found > split > follows > merged > off。拨短 1 根（用户那段整个落在 app 那段里）记 merged，拨长记 off；有一组正好等于用户那段就不记 merged。否认：不再认出 not_found、越出那段 merged、还认出没越出 off。不带日期的补认：按 ref 认出形状且有这个 node 记 follows、没有记 not_found、认不出形状记 null。
  - 事实字段名：`overlaps`（几组共用 K 线）、`inside`、`ends.*.varied`、`deny.exceeded`；常量 `CUT_KINDS`。
- **改到的共享机制**：
  - 后端：`AppBuys` / `HitBuys` 新字段与 `app_buys(nodes=True)`（反馈状态接口一律这么取）；判法的 `cuts` 参数与 `pattern_cuts`；`revision.py` 的 `_Ctx.cuts` 与几个函数多一个 `cuts` 参数；状态接口顶层 `cuts`；例子文件 `tests/path2_web/fixtures/reference_examples.json` 新加 6 例与可选键 `cuts`。
  - 前端：`feedbackHits` 多一个参数 `cuts`、新函数 `referenceSpansWithCuts`、`SelSources.cuts`；`types.ts` 的 `FeedbackStatusResp.cuts` 与 `CutCheck` 等。
  - 项目 `CLAUDE.md` 代码地图 path2_web 边界红线那一句加上并上切法记录与每版核对（已告诉 team-lead）。
  - 核对过未开始的 09～23，没有哪条票面因此变假，不改票面。
- **给后续票的提示**（只是信息）：
  - 10：`path2_web_ui/e2e/referenceOf.py`（e2e 拿后端判法对前端 `feedbackHits`）还没传切法记录；10 的 e2e 一旦写切法记录，两边会对不上，要给它加上。`≠app` 存后读 `GET /feedback/status` 的 `cuts[].check.ends`。
  - 19：round 文件要存各 node 的事件时，对那几只股票用 `app_buys(..., nodes=True)` 再 `to_dict` 就是 21 调 `check_cut` 要的输入。
  - 21：「切法记录现在怎样」直接调 `check_cut`；一份记录的 `ends` 里可能有几项（各 hit、或几个候选），JZ 现在就是两个候选。
- **审查**（报告在 `evidence/13/review-standards.md`、`review-spec.md`）：
  - 已改：需求轴阻塞项——候选原来只在 hit 都没绑这个 node 时才取，GOVX 那段没进 hit 的阶跃被漏掉、报成 follows；ref 只碰到前一段时后一段也漏。现在候选一直算组，基准 node 两路都算（另照 advisor 核出的相邻形状问题，别的 node 不两路并）。JZ 的证据写全两个候选。规范轴：模块说明与接口说明不再写还没实现的用处；`shape_spans` / `shapeSpans` 改名 `reference_spans_with_cuts` / `referenceSpansWithCuts`（「形状起止」是词表弃用的说法）；`KINDS` 改 `CUT_KINDS`，事实字段按命名规则改成 `overlaps` / `inside` / `varied` / `exceeded`；代码地图同步。
  - 没改的坏味道：`verdict`、`pos_days`、`cuts` 一起传——沿用现有 `pos_days` 的传法，捆成一个类型要改 19～21 正在用的一串签名；`_overlaps` 两份、`_hull` 与 `cut_span` 的外包络相近——一行的谓词，跨模块引私有函数更糟；`AppBuys` 各 node 字段的 JSON 往返与前端 `CutCheck` 类型眼下没人读——分别是 19 的 round 文件、10 的 `≠app` 要的接口，spec 第 5 节「round 文件」与第 6 节末条要求。
- **验证契约**：`AF-V3` 本票是家，不收口，状态保持未验证（有切法记录之后第一次改版时由那一轮会话验）；本票交的是核对函数那组测试与真数据 JZ 一例。`AF-V12` 参与（否认的三种事实），家在 20。
- **人审**：无人审，票面写明全部可机检。
- **产物**：证据都在 `evidence/13/`：两份审查报告、`test-runs.md`、`real_data_check.py` / `.out`。共享位置：只经 `read_annotations` 读了 `annotations/`，没写；临时标注目录与临时脚本在 scratchpad，不引用。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
