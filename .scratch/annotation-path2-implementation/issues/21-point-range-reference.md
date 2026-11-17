# 一天、一段的反馈也存当时那次形状

Status: ready-for-agent
Progress: done
Claimed: 2026-11-17 parallel-tickets ticket-21 @ worktree impl/21-point-range-reference
Blocked by: 19

## Purpose

让点一天、拖一段的反馈在买点挪到同一次形状别处时，也不会被显示成改好了。

## Source

- [spec](../../annotation-path2/spec.md) 的这几处（决策票 17 批准后就地改成现行规则）：
  - 1.11「核对」；
  - 6.13 记录字段（一天、一段也带形状起止）、改起止（拖边重取）、状态判法、检查；
  - 第 10 节随决策票 17 加的「拖边改起止」「一天、一段反馈的形状起止由前端取」两条 cc 默认。
- 决策：[决策票 17 同一次形状上你没标的买点：交你逐天判，红色只说真话](../../annotation-path2/issues/17-unreviewed-same-shape-days.md) 的 Answer（结论第 1、5、10、12 条，「拦什么、放什么」表里点一天的 CAPR、还没补存、新建没带形状起止、拖边改起止这四行，会话默认里上面那两条）；漏洞是怎么发现的，见同票 Question「起因」最后一条。
- 前作：[实施票 17 整族反馈按基准 node 认同一次形状](17-reference-node-family-status.md)（整族反馈的 `reference` 记录形状、前端取起止、存储校验的现状，见它的完成记录）；前置：[实施票 19 反馈状态按用户的逐天判断定颜色](19-verdict-based-feedback-status.md)。

## Inherited Direction

- 共用执行边界（[拆分总览](../ticket-breakdown.md)「各票共用的执行边界」第 1～10 条）；第 11 条「截图」照第二批的改法：不调 `browser_resize`，截图一律 `scale="device"`，看整体用 `fullPage=True`、看单个组件用 `fullPage=False` 加 `target`；用完清空 `.playwright-mcp/`。
- **倾向**（决策票 17，用户 2026-11-17 确认）：核对只回答「用户指出的毛病，这一版还在不在」；机器答不了的不猜，交给用户逐天答，不让页面自动显示成改好了。细节冲突时往这边偏。
- **一天、一段的反馈也存当时那次形状，和整族反馈一个规矩**（结论 5）：
  - 写入时，页面把当天或范围里在买的各个 hit 的基准 event 起止（去重）连同基准 node 的名字一起存进这条反馈。范围跨了几次形状，就几次都存。
  - 新建的必须带；已有的没带，改 note 照样存得进。
  - 没带的一天、一段反馈只按范围判，不进第三态。它们原本就没有同一次形状的核对，不该因为没补存就变成「对不上」。
  - 防的是：下一版把买点挪到同一次形状的别处，一天、一段的反馈就显示成改好了。
- **存下之后不按当前版重算**（「一个规矩」承接实施票 17 对整族反馈的做法）：之后改 note、node、issue 时原样保留。防的是：判状态时手里只有当前版 app，改一次 note 就重算等于悄悄换成新版的形状，挪了位置再也认不出。记录形状照 spec 6.13 记录字段现行文字。
- **拖边改起止**（会话默认，`owned`）：按页面当前这一版重取新范围里在买的 hit 的形状起止，旧值丢弃。理由：用户拖边时是对着眼前这一版重新指认的，改起止本来就要求新范围里有买点。整族拖成一段时同样重取，不再像实施票 17 那样直接去掉。`owned`：动的是用户标注记录的语义，旧文件重放结果不变；要改先问用户。注意实施票 17 的存储规则是「带过的之后原样保留（改了、去掉都拒）」，拖边重取要和它对上。
- **一天、一段反馈的形状起止由前端取**（会话默认，`detail`）：从这一天或这段日期里在买的 hit 取，和整族一样沿 hit 的事件和子段找声明的 node；后端存储时只查形状。起止由前端算，算错会永久留在用户标注里、页面上看不出，所以验收单独比对前后端（同实施票 17）。
- **判法只有一份**（`path2_web/annotation/match.py`）：一天、一段反馈纳入实施票 19 的三档判法，不另写一套；页面与报告都照它。防的是两边说法不一。
- **用途划死**（结论 10）：存下的形状起止只回答「用户说的是哪一次形状」，只影响反馈的颜色和改版报告；不进 app 的条件，不进门槛量取，不当正样本。防的是：跨版本的东西漏进版本内的判断。
- **后端仍然不含走势语义**（结论 12）：基准 node 由 `mapping.yaml` 声明，后端只比日期、共用 K 线。防的是：后端里多出只属于某种走势的概念。
- 新状态值、账本新项的名字以实施票 19 完成记录定下的为准（`unjudged`、`verdicts: {反馈编号: {upheld, cleared}}`），本票不另起名。
- `detail` 的只本票用到时可以改，在完成记录里写清原值、新值和理由；`owned` 的要改先问用户。

## What to build

- `path2_web/annotation/store.py` 放开一天、一段反馈带形状起止，新建的必须带；
- 前端写入时取形状起止；拖边时重取；
- 判法把一天、一段反馈纳入决策票 17 结论 1，没带的只按范围判。

## Scope and exclusions

- 不补存已有的 6 条（实施票 22）。不写入标注目录；开发和测试用临时标注目录。
- 整族反馈只动拖成一段时的处理（改为重取），别的照实施票 17。
- 不重做实施票 19 的三档判色、逐天判断的读法和页面三档；不改改版报告和 annotation-round 的 skill 文字（实施票 20）。
- 不改 spec、词表、项目 CLAUDE.md（主会话随决策票 17 改）；不改 path2 框架。

## Blocked by

19

## Acceptance criteria

- 合成数据测试覆盖决策票 17 结论 5 和会话默认里拖边那一条；
- 经页面新建一天、一段的反馈，存下的形状起止和后端从同一批 hit 取的逐段相同；
- 旧标注文件重放结果不变；
- 后端、前端单测全过，e2e 比基线没有新增失败。

## Validation responsibility

- V17-1（spec 第 7 节；决策票 17「实施阶段要验证的」）：本票不收口；由 new_step 第 3 轮的会话在实施票 19～22 全部做完、补存写入之后收口。
- V16-1：不收口，仍由 new_step 第 3 轮的会话收口。

## 完成记录

- **合回**：`e9a718a`（`--no-ff` 合回 annotation-path2）；票分支最后一次提交 `5a75660`，合回后的树与它相同（`git diff --quiet 5a75660 HEAD`）。开工后调度分支前进过两次（票 20 认领、票 20 合回），都在票 worktree 里合入后重跑了测试。
- **做出的行为**（spec 1.11「核对」、6.13 记录字段 / 改起止 / 状态判法 / 检查，第 10 节；决策票 17 结论 1、5、10、12，「拦什么、放什么」表里点一天的 CAPR、还没补存、新建没带、拖边改起止四行）：
  - 判法（`path2_web/annotation/match.py`，唯一一份）：`_stored_spans` 不再只认 `target == "family"`，`same_shape_hits`、`feedback_check`、`feedback_hits` 对三种反馈一个口径。一天、一段的反馈带了 `reference`：同一次形状上范围外在买、没评过的日子 → `unjudged`，记还算的 → `matched`，形状认得出都不买 → `unmatched`，存下的起止一段都认不出或基准 node 换了 → `lost`（同整族）。没带 `reference` 的一天、一段（补存之前写下的）只按范围判，不进第三态。函数签名、返回形状都没变。
  - 存储（`path2_web/annotation/store.py`）：`reference` 三种 target 都可以带，只有 picked 能带（盲看标记不能，原来它只能是 point、本来也带不了）；形状检查读写同用，只放宽。保存时的三条规则（`_reference_save_rules`，原 `_reference_kept`），只管 picked：编号从没出现过的必须带（带 answer 的旧形状新建也一样）；start、end、target 都没变的修改，原来带着的必须原样、原来没有的照样存得进也能补上（票 22 补存走这条路）；改了 start、end 或 target（拖边）必须带。删掉之后写回同一编号（撤销删除）只查形状。
  - 页面：新建一天、一段的反馈在 `stores/feedback.ts` 的 `open()` 里现取这段日期里在买的 hit 的基准 event 起止（新函数 `annotate/feedback.ts` 的 `referenceSpansIn`，同 `referenceSpans` 去重、不合并，跨几次形状几段）；整族照旧在 `selTarget` 里从这一族的 hit 取。改 note、node、issue 原样带着，原来没有的不补。拖边（`resize`）按当前版从新范围重取、旧值丢弃，没存过的也取；取不出时不改（见局限）；没写 note 的那条打开面板时也带上重取的值。`saveProblems` 对三种 target 一样：新建（及拖边）必带，改已有的可以没有。`draftToFeedback`、`feedbackValue`、`openRecord`、选中模型的 `feedbacks` 来源都去掉了 family 闸。面板 `reference` 的悬停改成不只说 family。
- **`detail` / `owned` 默认的出入**：无。拖边重取（`owned`）照 spec 做；「一天、一段的形状起止由前端取」（`detail`）照做，由 `open()` 取。
- **改了的共享机制与先前结论**：
  1. 存储保存规则：新建的 picked 反馈不论 target、带不带 answer 都必须带 `reference`；没更新的旧页面新建反馈会被拒（同票 17 对整族）。拖边改起止必须带重取的 `reference`（票 17 时是跟着去掉）。
  2. `match.same_shape_hits`、`feedback_check`、`feedback_hits` 对带 `reference` 的一天、一段生效；先前「一天、一段的反馈只按范围判」现在只对没带的成立。
  3. 例子文件 `tests/path2_web/fixtures/reference_examples.json`：加 8 例（「票21 …」）和新键 `ranges`（前后端逐例比一天、一段要存的起止）；原「range 不看基准」一例改名「range 没存形状起止:只按范围判」（期望不变）。
  4. `path2_web_ui/e2e/referenceOf.py` 多输出 `range_spans`。
  5. 测试夹具：`test_annotation_store.py` 的 `_feedback` 缺省给 picked 带一段起止（`reference=None` 表示旧记录）；`test_annotation_revision.py`（票 20 的测试文件）的 env 夹具加了一行 monkeypatch 关掉 `_reference_save_rules`，让那里的一天、一段反馈照补存之前的旧记录写（只按范围判，保持它们的期望不变）；e2e `feedback.spec.ts` 里以前存下的形状（red、plain、issue 复用与旧记录两条用例的种子）改用新的 `putOld` 直接写批次文件，因为保存接口收不下不带 `reference` 的新建。
  - 未开始的票：22 核过，条文没有变假。它依赖的两点现在成立：起止不变时给旧的一天、一段反馈补上 `reference` 经 `append_batch` 存得进（`test_reference_kept_once_written_and_retaken_on_resize` 测了 point、range 两种）；取法与前端同口径（买点日落在那天或那段里的 hit，沿事件及其直接子段找声明的 node）。
- **交给主会话的**（本票不改 spec、词表、CLAUDE.md）：spec 6.13「状态判法」第三条开头「整族反馈：…记第三态 `lost`」和第 10 节「反馈的冲突判法」那行仍只写整族，实现按 1.11 与结论 5 让带 `reference` 的一天、一段也进 `lost`（「没有 `reference` 记 `lost`」仍只限整族）；`path2/GLOSSARY.md:154` 基准 node 词条还写「判断整族反馈说的这一次」。要不要进词表：代码与测试里「基准 event 起止」和「形状起止」两种说法并存，都不在词表里，由用户定。
- **命令与结果**（证据都在 `evidence/21/`）：
  - 后端：`.venv/bin/python -m pytest -q -p no:cacheprovider $(cat evidence/17/pytest_args.txt)`，开工前 727 过 2 跳过，完工后 745 过 2 跳过（e28be3b），合入票 20 后 787 过 2 跳过（bcf294e，即合回的代码）；`tests/path2_apps/new_step` 77 过（`pytest-baseline.txt` / `pytest-after.txt`）。
  - 前端：`npx vitest run` 开工前 1825 全过，完工后 1838 全过（合回的代码上重跑）；`npx vue-tsc --noEmit` 无输出（`vitest-baseline.txt` / `vitest-after.txt`）。
  - e2e（`e2e-baseline.txt` / `e2e-after.txt`）：开工时代码与票 19 测过的相同，基线取票 19 完工后的结果。反馈两份单独跑 11 过；全套里依赖旧扫描的一轮失败清单与基线逐条相同；主体在分离的干净 checkout（e28be3b，审查修复后）里 12 红 1 跳过 54 过，失败清单与基线逐条相同。票 worktree 里跑主体时多红一条 `annotate-rally-random.spec.ts:199`，原因是 worktree 里有自己的 `.venv`，那条用例列 `git status --ignored` 超过 1 MB 缓冲（ENOBUFS），与本票无关，干净 checkout 里就过。e2e 测的是 e28be3b；之后合入的票 20 只改了 `revision.py`、skill 文字与测试（页面接口不引 `revision`），另改了一个后端单测，e2e 没有再跑。
- **验收各条**：
  - 合成数据覆盖结论 5 与拖边：例子文件「票21 …」各例（点一天的 CAPR 两面、一段存了起止两面、认得出不买、一段都认不出 `lost`、基准 node 换了 `lost`、跨两次形状），前后端逐例跑同一份；`ranges` 四例前后端比起止；`test_point_range_reference_examples_cover_the_table`；存储 `test_reference_kept_once_written_and_retaken_on_resize`（family、point、range 三种参数化）与拒收表「必须带 reference」三例；前端 `stores.feedback.spec.ts` 新增「一天、一段的 reference」一条，拖边重取改写进原有几条。
  - 经页面新建一天、一段与后端逐段相同：e2e `feedback.spec.ts` 里点一天（含改 note、删后撤销原样带着）、拖一段、拖边改起止三处，各与 `referenceOf.py` 的 `range_spans` 比，非空且逐段相同。
  - 旧标注文件重放不变：`fixtures/annotation_store_v1` 的 golden 重放测试照过；读文件的取值校验只放宽；`test_files_with_every_old_feedback_shape_still_replay_and_can_be_edited` 改成写真正没存起止的旧记录，读得出、改得了，参数化测试另测没存起止的三种 target 读写。
  - 测试全过、e2e 没有新增失败：见上。
- **独立审查**（`evidence/21/review-standards.md`、`review-spec.md`，审的是 509b958）：
  - 改了（e28be3b）：保存规则函数 `_reference_kept` 改名 `_reference_save_rules`（它现在管三条规则）；测试注释不再提还没做的票 22。另照复核把旧形状读写测试改用真正没存起止的记录（bcf294e）。
  - 没改：
    - Spec 轴（c）`lost` 口径与 6.13 字面不一致：审查认为实现对、该改 spec，交主会话（见上），记成下面一行未安排人审。
    - Spec 轴（a）e2e 证据：当时在跑，已补。
    - 坏味道：revision 测试里 monkeypatch 关掉全部保存规则——它只为让那里的旧记录照旧写，三条规则在存储测试里各有用例；改用 `_write_raw` 要改票 20 同时在改的文件里几十处调用。`saveProblems(d, editing)` 的布尔参数——两处调用、含义写在说明里，拆开要把规则写两遍（票 17 同理）。「买点日落在范围里的 hit 的起止」在 `referenceOf.py` 与后端测试各写一遍——两处都是测试一侧的对照，互不依赖更稳。取 `reference` 的入口分在 `selTarget`（整族要按族挑 hit）、`open()`、`resize()`——口径同一个函数，整族那一处挑的 hit 不同。`_RANGE_KEYS` 含 `target`——旁边写了注释。
- **局限**：拖边后新范围里有买点、但这些 hit 里取不出声明的基准 node 的 event 时，`resize` 不改也不提示（spec 只定了 `no buy in range`、`same range as another feedback` 两种提示）。mapping 声明的基准 node 在每个 hit 里都有时碰不到（new_step 的每个 hit 都有阶跃）；新建时取不出会在面板上标 `reference`、存不了。
- **共享位置**：没写用户的标注目录：开工时就删了票 worktree 里指向它的软链，开发、测试、e2e 都用临时标注目录；核过标注目录里没有认领之后新出的文件。e2e 用的分离 checkout 已删（只删链接）。
- **改动文件里 grep**：`docs/research` 只命中 `path2_web_ui/src/types.ts` 本票之前就有的旧注释。
- **未安排人审**：
  - `未安排人审：带了 reference 的一天、一段反馈，存下的起止一段都认不出、或 mapping 声明的基准 node 换了时记 lost（同整族，页面上照常色，会话在改版报告里逐条交代）；6.13 字面只给整族记 lost、其余 unmatched，本票按 1.11 与决策票 17 结论 5 读；原因：这是读法，只有用户判得了；它会流到票 22 要报的 6 条状态里（补存后形状认不出的会是 lost），改的只是 match.py 一处和例子文件`
- **验证责任**：V17-1 不收口（由 new_step 第 3 轮的会话在票 19～22 都做完、补存写入之后收口）；V16-1 不收口。

## Comments

- 2026-11-17 由决策票 17 的 Answer「实施票草稿」起草，用户批准时选「批准，发票」：只发布、不开工，要不要接着实施由用户说。人审安排来自决策票 17 的人审规划，经用户 2026-11-17 批准：本票不设人审，全部可机器检查，没有只有用户能判断的部分（草稿写「无人审」；`docs/agents/review-planning.md` 只认两种前缀，所以不在验收里另写一行）。

- 2026-11-17 主会话补：发布时子代理列出的几处含糊，已作为会话默认（detail）写进 spec 第 10 节，照那里办：红的来由不引原话、逐天判断管到哪、起名含子键、浅黄不挂原因标签、「连续两轮没走到改好了」怎么数、旧的一天一段反馈改 note 不补形状起止、补存时旧版找不到在买的 hit 就停下报告。主目录里有未提交的改动（`checklist.md`、`writing-app.md`、`mapping.yaml`、spec、`manual.md` 等），开工前须先提交，否则 worktree 看不到、合回会撞。
