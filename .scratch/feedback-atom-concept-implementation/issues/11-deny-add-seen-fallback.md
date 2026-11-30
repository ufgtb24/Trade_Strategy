# 否认、补认、买点 node 与见到的段的退路

Status: ready-for-agent
Progress: done
Claimed: 2026-11-26 parallel-tickets ticket-11 @ worktree impl/11-deny-add-seen-fallback
Blocked by: 10

## Purpose

「这里根本不该有」「这里该有一个、还该有另一次」都能在行首说出来而不必写进原话；当前版已经不买的地方，你仍找得到要拨的那一段。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「认可、否认、补认」里的否认与补认、「几种 node」里的 `none` 与在图上拖一段设日期、「买点 node 只能挂、不能拨」、「这一处当前版已不买时」；第 3 节「存什么」里否认标记与补认；第 5 节块字段「见到的段是哪一样来的」；「agent 默认」D5；Testing Decisions 第 6 条 `deny`、`add`。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)、[票 08](../../feedback-atom-concept/issues/08-cut-statement-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **否认只有「这里根本不该有」一种意思**；想说「不该单独算一次、该并进前一次」时拨前一次那块的头盖过它，悬停写明。防的是：一个手势两种意思要会话猜。
- **补认可以带日期，也用来说「还该有另一次」**；这一处没有这个 node 的事件时块上写 `none`，在图上拖一段设日期。防的是：app 漏掉的那一次说不出来。三种都存进切法记录（08）。
- **买点 node 只能挂、不能拨**，悬停指向正样本：「该在这几天买」放正样本。防的是：同一句「该在这几天买」存成两份。买点 node 取 `eval_meta`。
- **当前版已不买时，行首见到的段依次退到**：① 这一处没成买点的候选（买点 node 的事件日期落在这一处范围里、它所属复合事件里这个 node 的事件；带边的 app 取不到时跳过）；② 写反馈那一版存下的段，块上标 `old`（旧反馈只有基准 node 有，取存下的基准 event 起止）；③ 空白，自己设日期。块记下见到的段从哪一样来（`hit` / `candidate` / `old`）。防的是：你找不到要拨的那一段。
- 退路是 09 那份块字段取法的一部分：扩进同一个纯函数和同一份例子文件，22 共用。

## What to build

- `deny`、`add`、`none` 与拖一段设日期；买点 node 只挂不拨、悬停指向正样本。
- 见到的段的三级退路与来源记录。

## Scope and exclusions

- 不做现象时段（12）与横杠（14）；会话怎么读否认、补认在 20。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：`deny` 存成带否认标记、不带起止的切法记录；`add` 带日期与不带日期各一例；`none` 块上拖一段设日期；买点 node 拨不动、悬停文字指向正样本。
- 退路：构造当前版不买、有候选 → 取候选；候选取不到 → `old`；都没有 → 空白可设，各一例；存下的来源与显示一致。例子文件扩上这几例，前端单测逐例通过。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.13「node 按钮」里否认、补认、退路的部分；说明书「反馈」一节 `deny` / `add` 的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5）列进完成记录给你过目。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：否认、补认、退路用起来清不清楚；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V7`：本票是家（退路顺序），不收口，状态保持未验证。
  - 前置：照 AF-V7「验之前」，其余全部。
  - 验得了靠：本票退路那组测试（三级退路与来源记录）；19 的摘要写明见到的段来自哪一样。
  - 怎么判：照 AF-V7「怎么判」。谁验：第一次重开当前版已不买的反馈并拨行首时，由那一轮会话验。
- `AF-V10`：本票是家（买点 node 只挂），不收口，状态保持未验证。
  - 前置：照 AF-V10「验之前」，new_step 上全部。
  - 验得了靠：本票「买点 node 拨不动、悬停指向正样本」那条 e2e；20 写进 skill 的读法。
  - 怎么判：照 AF-V10「怎么判」。谁验：第一个买点是多日窗口的 app（如 bb_v1、bottom_burst）进入 annotation-round 时。
- `AF-V12`：参与（否认的界面约定）；家在 20。

## 完成记录

- **合回**：`impl/11-deny-add-seen-fallback` 用 `--no-ff` 合进 `annotation-path2`，合并提交 6270d93。测过的版本 99f1452（全量在这一版上跑过；其后 2b9b0bb、cf97008 只改证据文件）。拿合回锁后核过：调度分支停在 cb8c0d4，是本票分支的祖先，没有前进。
- **做了什么**
  - 否认、补认（前端 `stores/feedback.ts`、`components/LinesEditor.vue`、`annotate/headCuts.ts`；后端 `path2_web/annotation/heads.py`）：块上 `deny`（有事件的块才有）存成带 `deny`、不带起止的切法记录，日期划掉、拨不动，再点收回；`add` 存成 `seen` 为空、带 `add` 的切法记录，点了等你在主图上拖一段（点一根 = 一天）给日期，Esc 只退出等待、补认留着不带日期，点补认的日期重新拖；`none` 块同样点 `add` 拖一段。补认按这次形状认回块（同一 node、`ref` 相交，两边都没有也算，Q02 用户定 A），一块能同时显示一份拨过 / 认可 / 否认的和一份补认；前端 `sameAdd` / `blockHasCut` 与后端 `block_hits_cut` 同一条。
  - 等你在图上拖一段：store 的 `awaiting` / `startAwait` / `takeSpan` 接进 07 的 Esc 逐层（`await_drag` 那一层），`annotateGestures.ts` 新加 `span` 手势（主图 K 线区按下就归它，拖 = 一段、点 = 一天，不平移、不画框），`KlineChart.vue` 吞掉这一下的点击，面板 `data-feedback-await` 不算点面板外。
  - 买点 node 只挂不拨：`lineHeads.ts` 的 `buyNodeOf` 从 `eval_meta` 的 `end_node` 经拓扑解析（带槽的取被这个槽引用的 node），块与日期的悬停指向正样本；买点 node 也不给 `deny` / `add`。
  - 见到的段的三级退路（`lineHeads.ts` 的 `blockGroups` / `headBlock`，同一个纯函数、同一份例子文件，22 共用）：① 没成买点的候选（`candidateShapes`，后端同口径 `app_run.candidate_buys`）→ ② 写反馈那一版存下的段（块上 `old`）→ ③ 空白；块记 `seen_from`（`hit` / `candidate` / `old`），悬停写来源。`×n` 换组、拨的那一下换成当前版相交组时都照块的来源带上退路。
  - Q02 定 A 后多做的四样：块的 `ref` 在这一处一段基准 event 起止都没存时退到这里基准 node 的事件起止（有事件的组取这一组的，`none` 块取这一处 hit 的、没有 hit 取候选的，有几段取第一段；存了而对不上不退；没存时候选只照 hit 的先后；写反馈那一版存下的基准 event 起止不退）；摘要「逐行的行首」一块对着的两份都列（`heads.block_cuts`）；`hit_user_spans`（「按你的切法」）不算补认；旧 spec 与 annotation-round 的 `SKILL.md`、`references/line-heads.md` 跟上。
- **验收对照**
  - e2e `path2_web_ui/e2e/feedback-deny-add.spec.ts`（临时后端加临时标注目录）6 例：`deny` 存成带否认、不带起止的一份；`add` 不带日期（Esc 只退出等待）、带日期（拖一段，不平移、不弹新面板）各一例；买点 node（`today`）拨不动、悬停指向正样本、没有 `deny` / `add`、存下来没有它的切法记录；退路 ① 候选（存下的来源与重开显示一致）；退路 ②③ `old` 与新平台空白、点 `add` 在图上拖一段设日期、重开认回（截图 `evidence/11/feedback-deny-add-panel.png`）。
  - 退路例子：`tests/path2_web/fixtures/head_block_examples.json` 新加候选三例的四样（`cand_shapes`，前后端各核一遍）与三级退路、没存时退 `ref` 的例子，前端 `tests/annotate.head-block-examples.spec.ts` 逐例过；另有一例合成数据钉住没存时候选的先后与 `old` 不退 `ref`。store 单测 `tests/stores.feedback-deny-add.spec.ts` 17 例（含审查抓出的 `×n` / 刷新变空白的两例回归）。
  - 测试（`evidence/11/test-runs.md`）：全量 `run_suite.py run`（99f1452 上又跑一遍）只有清单里登记的 6 条已知失败；vitest 2019 条全过；`vue-tsc` 0 错误；e2e 全量（3ee6219）比基线多出的一处失败（`feedback-lines.spec.ts` 读块上全部文字、碰上新按钮）已改测试读法；另两处失败（`columns.spec.ts:428` 要常驻后端、`shift-pair-feedback.spec.ts:119`）基线上就有。其后只改块字段取法与摘要，挂 node、读块的 6 个 e2e 文件在最后的版本上补跑全过（其中 `feedback.spec.ts:640` 偶发挂过一次、单跑与重跑都过，见 `test-runs.md`）。
  - `docs/research`：本票改动的代码、测试、文档新加的行里 0 处；旧 spec 原有 12 处，不是本票加的（只在证据文件里作为话题出现）。
  - 主目录 `annotations/` 只经 `read_annotations` 读过一次：没有任何切法记录，所以没有已存的买点 node 切法会变成拨不动、撤不掉的。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（照抄）：
  - 6.13「node 按钮」新加或改的句子：
    > 组的 `ref` 取这一处存下的基准 event 起止里第一段和这一组同一次形状的，存了而对不上就不带。
    > 这一处在买、只是 hit 里没有它的事件时块上写 `none`（见到的段为空，`ref` 取这一处存下的第一段基准 event 起止，补认靠它对回这一块，见下「否认、补认」）。这一处一段基准 event 起止都没存时（正样本、盲看标记不存，早先的旧反馈可能没存；2026-11-30 加，原子反馈 spec 第 5 节、D18），`ref` 退到这里基准 node 的事件起止：有事件的组取这一组的，`none` 块取这一处的（这一处的 hit 的，没有 hit 时这一处候选的），有几段取第一段，没有就不带。
    > **这一处当前版已不买时**（一个 hit 都没有；2026-11-22 加，原子反馈 spec 第 2 节），见到的段依次退到：① 这一处没成买点的候选——买点 node 的事件日期落在这一处范围里、没被任何 hit 绑着的复合事件（`eval_meta` 的 `end_node` 第一段那个 node 的事件），连同它里面这个 node 的事件，连组与 `ref` 同 hit，组的先后先排和存下的基准 event 起止同一次形状的（一段都没存时只照 hit 的先后）；带边的 app 里这个 node 不在那个复合事件里时取不到，跳过；② 写这条反馈那一版存下的段——它存下的行首里这个 node 的块（新写法），没有就取存下的基准 event 起止（旧反馈只有基准 node 有），版本照存下的，块上写 `old`；③ 空白（同 `none`），自己在图上拖一段设日期（补认）。块记下见到的段从哪来（`seen_from`：`hit` / `candidate` / `old`，空白不带），块的悬停写明来源。
    > 拨或认可一头时块是以前那一版取的，换成当前版里和它相交的那一组（当前版这一处已不买时按候选那一档；写反馈那一版存下的段不算当前版；当前版里没有相交的组就照原样）。
    > 前端单测逐例核这个纯函数（含三级退路），后端测试核后端取到的每个 hit 的四样（`app_buys(nodes=True)`）、每个候选的四样（`candidate_buys`）与例子文件里的一致。
  - 6.13「拨两头」末尾新加：
    > **买点 node**（`eval_meta` 的 `end_node`，带槽的经拓扑解析成 node 名；new_step 是 `today`）只能挂、不能拨：日期照样显示，点了再滚、按 ↑↓ 都不动，认可、否认、补认也没有；块与日期的悬停写「to say which days it should buy, put a pos sample on them」——「该在这几天买」放正样本，不存成切法记录（原子反馈 spec 第 2 节，防同一句话存成两份）。
  - 6.13 新加一条「否认、补认」（整条）：
    > - **否认、补认**（2026-11-22 加，原子反馈 spec 第 2 节「认可、否认、补认」、第 3 节「存什么」）：块上另有两个小按钮。`deny`（有事件的块才有）：否认这一块，只有「这里根本不该有」一种意思；存成带 `deny`、不带起止的切法记录（见到的段、`ref` 照块；对着已拨过的那份时改的就是它，去掉动过的头）；否认着日期划掉、拨不动，再点 `deny` 就点掉（存时删掉已有的那份）。想说「不该单独算一次、该并进前一次」时不用否认，拨前一次那块的头盖过它——`deny` 的悬停写明这一句。`add`：补认，「这里该有一个」或「还该有另一次」；点了记下一份不带日期的补认，并等你在主图上拖一段（点一根 = 一天）给它日期：按钮虚线框，显示栏的 Esc 写这一层；在主图 K 线区拖或点都归它，不平移、不弹新面板、不算点面板外；拖完日期写在 `add` 后面（点日期重新拖）；按 Esc 只退出等待，补认留着、不带日期；日期不越过训练段末日。再点 `add` 就点掉。`none` 块（这一处没有这个 node 的事件，含当前版已不买、退到空白的）照这样拖一段设日期。补认存成 `seen` 为空、带 `add` 的切法记录（起止都带或都不带，`ref` 照块）。补认不绑事件组、不按日期认，按这次形状认：同一个 node，且补认的 `ref` 和块的 `ref` 共用 K 线（两边都没有 `ref` 也算），所以 `none` 块上补的、不带日期的补认重开都认得回；一块最多同时对着两份——一份拨过 / 认可 / 否认的、一份补认（会话摘要的认法相同，「逐行的行首」两份都列，`path2_web/annotation/heads.py` 的 `block_hits_cut`、`block_cuts`）；摘要里现象时段落点的「按你的切法」只用拨过 / 认可的，补认、否认不算。否认、补认和拨过的一样随反馈同一批写；带日期的补认、否认的那段和同一 node 上另一份相交时面板 `need` 写 `cut`、存不了。
- **说明书 `.scratch/annotation-path2/manual.md`「反馈」一节新文字**（照抄）：
  - 词表一行：
    > | 认可、否认、补认 / agree、deny、add | 行首上除了拨，还能说的三句：这一头 app 切对了；这里根本不该有；这里该有一个（或还该有另一次）。都存成切法记录 | `path2_web/GLOSSARY.md:132` |
    > - **买点 node 只挂、不拨**（new_step 是 `today`）：挂上能说「这一行讲的是买的那天」，但日期拨不动，也没有 `deny`、`add`。想说「该在这几天买」，在那几天放正样本——悬停也这么写。这样同一句话不会既存成拨买点 node、又存成正样本两份。
    > - **`deny`：这里根本不该有。** 块上有事件时，日期后面有个 `deny` 小按钮；点它，这一块的日期划掉、拨不动，存成一份否认（只说「这里根本不该有」这一件事，不带日期）。这一块原来拨过的话，改的就是那一份，拨过的头去掉。再点一下 `deny` 就收回。想说的是「不该单独算一次、该并进前一次」时，别用 `deny`：拨前一次那块的终点，盖过这一次——`deny` 的悬停也写着这句。
    > - **`add`：这里该有一个，或者还该有另一次。** 每块（买点 node 除外）后面有个 `add` 小按钮。点它，就记下一份补认，按钮变成虚线框，表示在等你在主图上拖一段，给它日期：在 K 线区拖一段，或者点一根算一天。这一下拖不会平移图、不会弹新面板，也不会关掉面板。拖完，日期写在 `add` 后面；点这个日期可以重拖。不想给日期，按一下 Esc 退出等待就行，补认留着、只是不带日期；再按一下 Esc 才关面板。再点 `add` 就收回。这一处没有这个 node 的事件（块上写 `none`）时，也是这样点 `add` 拖一段。补认认的是「这一次形状」，不认日期：同一次形状上挂同一个 node 的块，重开都显示这一份补认。
    > - **这一处现在已经不买了**（app 改版后，你以前反馈的地方不再买）：重开那条反馈再挂 node，块上的日期按这个次序退：先取这一处没成买点的候选——app 在这几天认出了形状、只是没买；没有候选，就取你写这条反馈时那一版存下的段，块上写 `old`；还没有，就是空白（`none`），自己点 `add` 拖一段。块的悬停写明日期从哪来，会话在报告里也照写。
- **新上的固定文字（D5，给你过目）**：块上 `deny`、`add`、`old`，补认的日期按钮（`MM-DD→MM-DD`，起止同一天只写一个 `MM-DD`；点了重拖）；`×n` 与它们同一个样式（`.ln-ctl`：按下加粗实线框，等你拖时虚线框，否认着日期划线，不靠颜色）。悬停（英文）：
  - `deny`：「deny: this event should not be here at all (only that; its dates stay as the app cuts them). To say it should not count on its own but belong to the one before, move the end of the block before it over this one instead. Click again to take the deny back」
  - `add`：没点时「add: one more <node> should be here (or one at all, where the app has none). Click, then drag a span on the main chart for its dates (a click is one day), or press Esc to leave it without dates」；点着时同前一句加「Click again to take it back」；等你拖时「waiting for a drag on the main chart (a click is one day) for the dates of this add; Esc stops waiting and keeps the add without dates. Click add again to take it back」
  - 补认的日期：「the dates of this add; click, then drag a new span on the main chart (a click is one day)」
  - `old`：「old: the current app does not buy here and has no candidate with <node>; these are the segments saved with this feedback (app <ver>)」
  - 买点 node（块与日期）：「the buy node can be put on a line but not moved: to say which days it should buy, put a pos sample on them」；否认着的日期：「denied: take the deny back to move it」
  - 块的来源：候选「<node>: the current app does not buy here; segments of a candidate here that did not become a buy」、`old`「<node>: the current app does not buy here and has no candidate with it; segments saved with this feedback」、空白「<node>: no event of it here in the current app; to say one should be here, click add, then drag a span on the main chart」
- **本票自己定的做法**（都是实现选择，错了在使用中看得出）：
  - 补认的日期点一下能重新拖（spec 只说拖一段设日期）。
  - 候选组先排 `ref` 取得到的（和存下的基准 event 起止同一次形状的），再照 D4「第一个买点日」；候选没成买点，只靠买点日认不出这一处是哪次形状。
  - 买点 node 连 `deny` / `add` 也不给（spec 只说只能挂、不能拨）。
  - `none` 块带 `ref`（Q02 定 A 后成定论；没存时的退路见上）；`hit_user_spans` 不算补认。
  - 等你拖的时候，日期越过训练段末日的那一下不收、接着等；终点越过的截到末日。
  - `ref` 的退路里批准原文没写到的四处：`none` 块所在的这一处没有 hit 时，取这一处候选的基准 event 起止；存了空的（一段都没取出）按没存算；面板存下的基准 node 不是现在声明的那个时按没存算（这时存下的段不用）；写反馈那一版存下的基准 event 起止（退路 ②）在没存时不退 `ref`（那几段不是这里当前版的事件）。
- **改到的共享机制**：`lineHeads.ts` 的块字段取法（退路、`ref` 的退路、`buyNodeOf`、`candidateShapes`，例子文件同步）——18 造正样本的行首、22 标准化旧反馈都用它；`headCuts.ts` 的认法（补认按形状、`isEmptyCut`、相交拦截算上否认与带日期的补认）；store 的等拖一段（`awaiting` 那一层）与 `annotateGestures.ts` 的 `span` 手势——12 的现象时段要往同一层加；后端 `heads.block_hits_cut` / `block_cuts` / `hit_user_spans`、`revision.py` 的「逐行的行首」、`app_run.candidate_buys`；annotation-round `SKILL.md` 与 `references/line-heads.md` 各改一句：「它对着的那份切法记录」去掉「那份」二字、加上「一块能同时对着一份拨过、认可或否认的和一份补认，两份都列」，别的没动（`line-heads.md` 第 7 节否认、补认几句照本票写法核过，对得上）。核对过未开始的 12、14～18、22、23，没有哪条票面因此变假，不改票面。
- **给后续票的提示**（只是信息）：
  - 12：等你在图上拖一段已有 `fb.awaiting` / `startAwait` / `takeSpan` 与 `span` 手势，现象时段可以接同一层；`escLayers.ts` 里 `await_drag` 的说明现在只写补认，12 接上时补一句。
  - 18、22：正样本、盲看标记、没存 `reference` 的旧反馈取块时，`ref` 会退到这里基准 node 的事件起止；22 换过去的块因此会带 `ref`。
  - 21：`revision.py` 的「逐行的行首」改成两份都列，合回时若同一处有改动按两边都留合。
- **另记一件没改的**（这 3 个提交之前就有、复审点出，交调度会话定要不要另开票）：一块只对着一份带日期的补认时，摘要「按原子分组」把补认的日期写成「你的段」，「原话日期与行首的逐头对照」也拿补认的段当「你的段」对照；和「补认说的是另一次、不是这个 node 该怎么切」不一致。
- **词表信号**（项目 `CLAUDE.md` 信号 ③，提示一句、不改词表）：界面状态 `old` 与「没成买点的候选」不在 `path2_web/GLOSSARY.md`；「没成买点的候选」现在一名两指——`look.py` 里是任意 node 上没进 hit 的事件，本票 `candidate_events` / `candidateShapes` 只指买点 node 所属、买点那个槽不空的复合事件。要不要进词表由你定。
- **审查**：两轮，各两条轴（报告在 `evidence/11/review-standards.md`、`review-spec.md`、`review-route-a.md`）。第一轮需求轴抓出真问题：候选 / `old` 块点 `×n` 或拨时变成空白（`blockAt` 没带退路），已改并补两例回归；补认按形状认写成问题 Q02，用户定 A。第二轮（Q02 之后的四样）补了没存时候选先后与 `old` 不退 `ref` 的例子、几处说明。没改的坏味道与理由写在各报告的「处理」里。
- **验证契约**：`AF-V7`（退路顺序）、`AF-V10`（买点 node 只挂）本票是家，不收口，状态保持未验证（谁验照票面）；交的是退路那组测试与买点 node 那条 e2e。`AF-V12` 参与（否认的界面约定），家在 20。
- 未安排人审：否认、补认、退路用起来清不清楚；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做
- **产物**：`evidence/11/`（两轮审查报告、`test-runs.md`、截图、停下时的 `pending.md`）。共享位置：只经 `read_annotations` 读了 `annotations/`，没写；e2e 起的是临时后端与临时标注目录；`configs/path2_web.yaml` 的端口已改回 8001 / 5171 并去掉 skip-worktree。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
- 暂停 2026-11-26（parallel-tickets，暂停实施）：强制停止，worktree 可能有未提交的改动；恢复：按「接手与恢复」核对后继续。停时的现场：worktree `impl/11-deny-add-seen-fallback` 没有本票提交、没有未提交改动，执行者正在端口 5191 上跑改代码前的 e2e 基线（playwright 与 vite 进程停时还在，会随这次测试跑完自己结束）；恢复时先确认这些进程已结束，再重跑基线。
- 恢复 2026-11-30（parallel-tickets）：ticket-11 继续
- 暂停 2026-11-30（parallel-tickets，等用户）：Q02（补认怎么对回行首的块）open、挡合回。代码、单测、e2e、旧 spec 与说明书、独立审查都已提交，分支头 afc9281，没有未提交改动；worktree 的 `configs/path2_web.yaml` 端口仍是 8091 / 5191（skip-worktree，没改回），没有留下进程。恢复：Q02 定了以后，照 worktree 里 `.scratch/feedback-atom-concept-implementation/evidence/11/pending.md` 做——先按答案改（定 A 多做四样，定 B 撤掉按形状认），再合调度分支、全量、改回端口、写完成记录、合回。
- 放行 2026-11-30（parallel-tickets）：Q02
- 恢复 2026-11-30（parallel-tickets）：ticket-11 继续（Q02 定 A）
