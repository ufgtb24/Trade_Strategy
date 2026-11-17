# 反馈状态按用户的逐天判断定颜色

Status: ready-for-agent
Progress: done
Claimed: 2026-11-17 parallel-tickets ticket-19 @ worktree impl/19-verdict-based-feedback-status
Blocked by: none

## Purpose

让核对的颜色只说真话：红色只留给用户判过不该买、而 app 还在买的日子；没评过的显示浅黄，等用户看。

## Source

- [spec](../../annotation-path2/spec.md) 的这几处（决策票 17 批准后就地改成现行规则）：
  - 1.11「核对」；1.13 反馈状态第三态 `lost` 那条；
  - 6.13 状态判法、配色与图上记号、侧栏 `feedback` 页、会话账本（逐天判断那一项）、检查；
  - 第 7 节 V17-1；
  - 第 10 节随决策票 17 加的 cc 默认。
- 决策：[决策票 17 同一次形状上你没标的买点：交你逐天判，红色只说真话](../../annotation-path2/issues/17-unreviewed-same-shape-days.md) 的 Answer（倾向，结论第 1、2、4、9～12 条，「拦什么、放什么」表，会话默认，「实施阶段要验证的」V17-1）；事实背景见同票 Question「起因」。
- 前作：[实施票 17 整族反馈按基准 node 认同一次形状](17-reference-node-family-status.md)（现行判法、基准 event、前后端同口径的做法，见它的完成记录）；同一次形状怎么认，见 [决策票 16](../../annotation-path2/issues/16-reference-node.md)。
- 词表：`path2/GLOSSARY.md` 的 setback / 暂时利空词条（grep `setback`）；`path2_web/GLOSSARY.md` 的 feedback 词条（grep `feedback / 反馈`）。

## Inherited Direction

- 共用执行边界（[拆分总览](../ticket-breakdown.md)「各票共用的执行边界」第 1～10 条）；第 11 条「截图」照第二批的改法：不调 `browser_resize`，截图一律 `scale="device"`，看整体用 `fullPage=True`、看单个组件用 `fullPage=False` 加 `target`；用完清空 `.playwright-mcp/`。
- **倾向**（决策票 17，用户 2026-11-17 确认）：核对只回答一个问题——用户指出的毛病，这一版还在不在。机器答得了的自动答；答不了的不猜，不拿距离猜，也不让会话拿自己的译法猜，交给用户逐天答。红色只留给用户判过不该买、而 app 还在买的日子。细节冲突时往这边偏。
- **状态按用户对哪几天下过判断来定**（结论 1；判法照 spec 6.13「状态判法」现行文字）：
  - app 在买的日子：用户标的范围里的、同一次形状上用户说过「还算」的，记 `matched`（朱红）；同一次形状上用户还没评过的，记 `unreviewed`（暂名，浅黄「还没评」）；同一次形状上用户说过「不算」的，不计。
  - 以上都没有、存下的形状还认得出，记 `unmatched`（浅蓝「改好了」）；存下的形状认不出（第三态 `lost`）照旧交会话逐条交代。
  - 几档同时出现时取最重的一档：朱红 > 浅黄 > 浅蓝。
  - 每个 hit 单独判，基准 node 共用 K 线的认法不变（决策票 16、实施票 17）。
  - 防的是：红色断言的事和暂时利空的默认读法相反（setback 词条：note 没明说是出局的，只在理由成立的那几天算数）；远处的真毛病被显示成改好了。词表原话「没反馈的买点不是认可，只是还没评」。
- **不按离范围的远近自动判**（倾向「不拿距离猜」；决策票 17「起因」）：三个版本里没有一例是「买点只挪一两根」。只按远近划，CRNC f-pc-74 那种离范围 +3～+24 根、阴跌是否还在没人判过的会被放过，CAPR f-pc-104 那种照用户要的改法到期后 +3 根照买的会被冤枉。
- **判法只有一份**（`path2_web/annotation/match.py`）：页面状态接口、侧栏、图上记号、悬停、前端牵出 hit 的口径都照它。防的是页面和报告两边说法不一（同实施票 17）。
- **第三态那一侧**（结论 4）：用户答「还算」的日子，只要当前在买，一律朱红，不因机器认不出是同一次而只显示浅黄。防的是：第 2 轮那种会话替用户下结论的情况。
- **逐天判断从会话账本来**（结论 2）：记在 app 的 `mapping.yaml` 会话段新加的一项，按反馈、按天记「还算」「不算」；只认用户的话；记下后不随版本变，下一版那天不买了，记录也留着。防的是：会话自己给自己作证；用户说过的话没地方落、每轮重问；以后哪版又买回那天，还要再问用户一遍。格式不对算会话段问题，和 `tags` 同等处理（spec 6.13「会话账本」：会话段的问题单独报，不和 mapping 现有的问题通道混在一起）。
- **用户对范围里的日子改了主意**（结论 9）：把那几天记成「不算」，那几天就不计，范围里其余在买的日子照旧朱红；不删也不缩短反馈。防的是：悄悄关掉核对（缩短会让原来那几天不再当回归核对）。
- **用途划死**（结论 10）：存下的形状起止和用户的逐天判断只回答「用户说的是哪一次形状、哪几天」，只影响反馈的颜色和改版报告；不进 app 的条件，不进门槛量取，不当正样本。防的是：跨版本的东西漏进版本内的判断。
- **后端仍然不含走势语义**（结论 12）：基准 node 由 `mapping.yaml` 声明，逐天判断由会话账本给，后端只比日期、共用 K 线，再减掉记录里的日子。防的是：后端里多出只属于某种走势的概念。项目 CLAUDE.md 的边界红线由主会话照此改写，本票不改。
- **账本的第一条记录**（结论 11）：QBTS f-pc-92 的 2025-05-08、05-09 记「还算」。理由：这条反馈的毛病是这次阶跃本身相对旧平台放量不够，这两天在同一次阶跃上，按字面读带着这个毛病。这是会话从用户选的读法（按当初点的阶跃读，note 不改）推出来的，由决策票 17 的批准覆盖；用户此前说的「这两天不算旧反馈的残留」已作废。
- **会话默认**（决策票 17「会话默认」，spec 第 10 节；数值和名字都是起点，不是硬约束）：
  - 账本新项：键名由本票照 `GLOSSARY-MAP.md`「命名规则」起，暂作 `verdicts`，形如 `f-pc-92: {still: [2025-05-08, 2025-05-09], cleared: []}`（`still` 是「还算」，`cleared` 是「不算」）。`mapping.py` 读它；旧账本没有这一项就当空。`owned`：这是会话账本的格式，实施票 20 也照它记账。本票只起键名（`still`、`cleared` 两个子键名随例子给出，起名时一并照命名规则核一遍），定下的名字写进完成记录；形状照上面的例子，要改形状先问用户。
  - 新状态值 `unreviewed`（暂名，`detail`）。
  - 侧栏沿用现有浅黄那一档（提交 540614d 的 `feedbackTone` 里的 `unsure`），文字写「还没评」，和「说不准」分开写（`detail`）。
  - 图上浅黄记号的样子（`detail`，待验证）：hits 区底色本来就是浅黄，这一档的记号必须和常色、朱红、这个底色都分得开，按共用执行边界第 5 条从确认过的安全色里选。「不会显示成改好了」这句话以它分得开为前提。
  - issue 组头分开数「还在买几处」「还没评几处」（`detail`）。防的是：只剩浅黄日子的 issue 组头显示 0 处还在买，用户以为已经清了。
  - 悬停写出来由（`detail`），例如「范围里不买了；同一次形状在 05-08、05-09 还买，你 11-17 说还算」。
  - `detail` 的只本票用到时可以改，在完成记录里写清原值、新值和理由；`owned` 的要改先问用户。

## What to build

- `path2_web/annotation/match.py` 的判法按决策票 17 结论 1、4，只有一份；
- `path2_web/mapping.py` 读会话段新项；
- 页面状态接口、侧栏三档与组头分开数、图上浅黄记号、悬停来由、前端牵出 hit 的口径，与后端同一份判法；
- 写进账本的第一条记录：QBTS f-pc-92 两天记「还算」（决策票 17 结论 11）。

## Scope and exclusions

- 决策票 17「拦什么、放什么」表里，点一天的 CAPR f-pc-104（补存后）、一天一段的反馈还没补存、新建一天一段的反馈没带形状起止、拖边改起止这四行归实施票 21；「往后最多看多少根」从 40 缩到 35、「平台交界放量」门槛、同一个 issue 连续两轮停在浅黄这三行是 annotation-round 的规矩，归实施票 20。本票验收里「关于状态的各行」指其余各行。
- 一天、一段反馈的同一次形状核对与存形状起止归实施票 21；已有 6 条的补存归实施票 22；改版报告的逐天材料、annotation-round 的 skill 文字、说明书 `.scratch/annotation-path2/manual.md` 归实施票 20。
- 账本只写 QBTS f-pc-92 这一条；不替用户记别的逐天判断。
- 不写入标注目录。开发和测试用临时标注目录；要读用户标注只经 `read_annotations`（项目 CLAUDE.md）。
- 不改 spec、词表、项目 CLAUDE.md（主会话随决策票 17 改）。
- 不改 path2 框架；不改 new_step 的条件和门槛（QBTS f-pc-92 阶跃放量够不够的处理归 new_step 第 3 轮，决策票 17 结论 11）。

## Blocked by

none

## Acceptance criteria

- 决策票 17「拦什么、放什么」表里关于状态的各行，都有合成数据测试，坏的拦住、正常的放过两面都测；
- 前端与后端对同一组数据给出同一档；
- 账本格式不对时报会话段问题；
- 真数据：QBTS 朱红；
- 后端、前端单测全过，e2e 比开工前的基线没有新增失败。
- `未安排人审：浅黄记号在图上看不看得清（用户是色盲，靠冷暖和深浅分颜色）；原因：没有东西建在它上面，刷新页面就看得到，看不清就改颜色，什么都不用重做`

## Validation responsibility

- V17-1（spec 第 7 节；决策票 17「实施阶段要验证的」）：本票的「真数据：QBTS 朱红」只是接通核对，是 V17-1 点名两项之一的局部，过了不等于 V17-1 过了。V17-1 由 new_step 第 3 轮的会话在实施票 19～22 全部做完、补存写入之后收口，本票不收口。
- V16-1：不收口，仍由 new_step 第 3 轮的会话收口。

## 完成记录

- **合回**：`4142829`（`--no-ff` 合回 annotation-path2）；票分支最后一次提交 `d2baae3`，合回后的树与它相同（`git diff --quiet d2baae3 HEAD`）。开工到合回期间调度分支没有前进（一直是认领提交 16a382d）。
- **做出的行为**（spec 1.11、1.13、6.13、第 10 节；决策票 17 结论 1、2、4、9～12）：
  - 判法（`path2_web/annotation/match.py`，唯一一份）：新函数 `feedback_check(fb, buys, verdict)` 返回状态和按天拆开的买点日 `{in_range, upheld, unjudged, cleared}`；`feedback_status`、`feedback_hits` 多一个必填参数 `verdict`（这条反馈的逐天判断，没有记录传 `None`），漏传会直接报错，不会静默当成没记录。判定次序：范围里在买、没记「不算」的日子 → `matched`；记了「还算」、当前在买的日子 → `matched`；同一次形状上范围外在买、没评过的日子 → `unjudged`；其余照旧 `unmatched` / `lost`。几档同时有取最重的。记「不算」的日子一律不计（同一天两样都记时「不算」优先）。收进来的 hit = 有一个买点日落在 in_range / upheld / unjudged 里的 hit，前端 `feedbackHits` 同口径。
  - 账本（`path2_web/mapping.py`）：会话段新键 `verdicts`，形状检查不对时只进 `session_problem`（同 `tags`），不影响 compare 用这个 mapping。日期不加引号（YAML 读成日期）、加引号都认，带出时一律转成 `YYYY-MM-DD` 字符串。
  - 状态接口（`GET /feedback/status`）：每条多带 `days`（读不到行情为 null），`status` 多一个取值 `unjudged`，排序 `unjudged` 进第 1 档。逐天判断每次请求从 mapping 重读，会话记了账、页面重取就变，不用重跑 app。
  - 页面：图上 `unjudged` 记号黄底；侧栏行底 `unjudged` 一档（浅黄，状态文字写 `unjudged`，不挂原因标签）；组头分开数 `matched n`、`unjudged n`；记号悬停、侧栏行状态的悬停、面板里状态的悬停都写按天拆开的来由；选中一条反馈时牵出的 hit 带上逐天判断（`stores/appLink.ts` 把会话段的 `verdicts` 登记进 view）。
  - 账本第一条记录：`path2_apps/new_step/mapping.yaml` 会话段末尾追加 `verdicts: f-pc-92: {upheld: [2025-05-08, 2025-05-09], cleared: []}`（只追加这一条，别的行没动）。
- **定下的名字**（照 `GLOSSARY-MAP.md`「命名规则」核过；票 20、21 照这里写）：
  - 账本新项：键名 `verdicts`（名词，指东西），形状照决策票 17 的例子：`{反馈编号: {upheld: [日期], cleared: [日期]}}`，两个子键都可省（省了当空）。子键原暂名 `still` → `upheld`：命名规则第 1 条要求状态用过去分词或形容词，`still` 是副词；`upheld`（这条反馈在这天成立）与 `cleared`（这天不算）成对。`cleared` 照旧。
  - 新状态值：原暂名 `unreviewed` → `unjudged`。理由：`review` 已是「复核」的名字（`path2_web/GLOSSARY.md` feedback 词条 `_Avoid_` 里点名），而且页头 `next` 取值里就有 `review`；`unjudged` 说的就是「用户还没逐天判」。注意：`unjudged` 与样本的 `judgment`（pos / neg）同词根，两者都是用户下的判断，不算冲突，但命名规则说「一个名字只占一格」，用户读着别扭可以再改。
  - 状态接口与悬停里的四组日子：`in_range`、`upheld`、`unjudged`、`cleared`（独立审查 Standards 第 4 条指出 `upheld` / `cleared` / `unjudged` 同时是账本键或状态值和日子分组。有意为之：每组就是「当前在买的、属于这一类的那几天」，悬停里用同一个词，用户才对得上账本）。
  - 要不要进词表：`verdicts`、`upheld`、`cleared`、`unjudged` 都还不在 `path2_web/GLOSSARY.md` 里，由用户定。
- **`detail` 默认的出入**（原值 → 新值，理由）：
  - 侧栏排序：spec 只写「朱红在前、不买了却还挂着原因标签的其次」，没说 `unjudged` 排哪 → 和第二档放在一起（前后端同一套三档），它等的正是看侧栏的这个人。
  - 悬停「写出来由」：票面例句「范围里不买了；同一次形状在 05-08、05-09 还买，你 11-17 说还算」 → 照用户界面文字规则写成键值几行：`in_range:`（一天都没有写 `none`）、`upheld:`、`unjudged:`、`cleared:`（后三行有日子才写），每组最多列 4 天（多了写前 3 天加 `+n`）。逐天判断的记录里不存日期以外的东西，所以不写「你哪天说的」（同 spec 第 10 节「红的来由」）。侧栏行和面板里状态那一格的悬停也写这几行（面板开着时副图不弹悬停，不写就看不到来由）。
  - 图上浅黄记号：取确认过的安全色「5 黄」`#F0E442`，深灰描边同常色。和白底常色明度差约 11、和 hits 区浅黄底 `#fffbdb` 约 9（那是很淡的奶油色，这是浓黄）、和朱红约 23；截图 `evidence/19/verdict-strip.png`。侧栏行底仍用现有浅黄 `#F5D76E`（票面要求侧栏沿用 `unsure` 那一档），所以同一档在图上和侧栏是两种黄。
  - 组头计数：`unjudged n` 一直显示（0 也写），和 `matched n` 并排。
- **口径**（实施时定下、只有用户判得了的，写成下面两行未安排人审）：
  - 「还算」的日子只比日期：当前在买就朱红，不论是哪一族的 hit、不论机器认不认得出同一次形状，三种反馈都生效（结论 4「只要当前在买，一律朱红」、6.13「状态只看日期」）。e2e 在 CRNC 上的实况：记了还算的那几天，另一族（另一次阶跃）的 hit 同一天也在买，选中这条反馈时那族的 hit 也一起收进来。一天、一段的反馈在票 21 补存形状之前不会有同一次形状的日子，只有会话记错账时才会碰到这一条。
  - 挂了 `redefined` 的反馈同时是 `unjudged` 时：显示浅黄、不挂标签（原因标签只挂朱红的和第三态里毛病还在的；浅黄等的是用户的判断，spec 第 10 节「浅黄要不要挂原因标签」）。独立审查 Spec 第 2 条指出：范围里还在买、挂 `redefined` 的显示浅蓝，反而比这种更轻。new_step 现在没有 `redefined`。
- **改了的共享机制与先前结论**：
  1. `match.feedback_status(fb, buys, verdict)`、`match.feedback_hits(fb, buys, verdict)` 多一个必填参数；新 `feedback_check`。全仓调用点（`path2_web/api.py`、`path2_web/annotation/revision.py`、`path2_web_ui/e2e/referenceOf.py`、测试）都改了；`.claude/skills/` 与用户级 skill 里 grep 不到调用。票 17、18 的证据脚本和 `docs/research/` 下的研究脚本还按旧的两参调用，重跑会报错；它们是已关票的记录，没改。
  2. 状态接口每条多 `days`，`status` 多 `unjudged`，排序第 1 档多 `unjudged`；前端 `FeedbackStatusItem`、`MappingSession.verdicts`、`feedbackHits(…, refNode, verdict)`、view 的选中来源多 `verdicts`。
  3. 改版报告（`revision.py`）只做了最小接线，逐天材料留给票 20：新旧两版的状态都按 mapping 会话段现在的 `verdicts` 判（它不随版本变）；①「现在 N 条反馈」、「各 issue 现在」、摘要的 issue 一节多数一个「还没评」；`start_round` 打印的提示改成「conditions、tags、verdicts 原样保留」；annotation-round 的 `scripts/round_state.py` 会话段概况多数 `verdicts` 几条（防写快照时丢掉新项）。
  4. 先前结论的变化：票 16、17 的「同一次形状上还在买 → `matched`」改成按逐天判断分三档；例子文件 `tests/path2_web/fixtures/reference_examples.json` 里原来两例（QBTS 平移、同起点不同终点）的期望从 `matched` 改成 `unjudged`。
  - 未开始的票：20、21 里「暂名 `unreviewed`」那句随本次合回改成定下的名字（20 的 Inherited Direction「名字和账本格式」、21 的 Inherited Direction「新状态值、账本新项的名字」），别的条文没有变假。给票 21：同一次形状眼下只对整族反馈开，关口在后端 `match.py` 的 `_stored_spans`（只认 `target == "family"`）和前端 `feedbackHits` 里的 `fb.target === 'family'`；存储那边 `reference` 也只许 family 带。22 不受影响。
- **交给主会话的**（本票不改 spec、词表、CLAUDE.md）：spec 6.13、第 10 节与 `path2_web/GLOSSARY.md` 里还写着暂名 `unreviewed`、`still`；项目 CLAUDE.md 后端边界红线写「再减去会话账本里记下的用户逐天判断」，而「还算」的日子还会把范围外在买的日子加进朱红（仍只比日期，不含走势语义）。
- **命令与结果**（证据都在 `evidence/19/`）：
  - 后端：票 worktree 里 `.venv/bin/python -m pytest -q -p no:cacheprovider $(cat evidence/17/pytest_args.txt)`，开工前 699 过 2 跳过，完工后 727 过 2 跳过（`pytest-baseline.txt` / `pytest-after.txt`）；`tests/path2_apps/new_step` 77 过。
  - 前端：`npx vitest run` 开工前 1807 全过，完工后 1825 全过；`npx vue-tsc --noEmit` 无输出（`vitest-baseline.txt` / `vitest-after.txt`）。
  - e2e：照 `evidence/13/e2e_run.sh` 在分离的干净 checkout 里跑（端口 8172 / 5172）。基线（16a382d）主体 12 红 1 跳过 53 过，依赖旧扫描的一轮 27 红 4 没跑；完工后 3e4e608 全套、143b81c（审查修复后，即合回的代码）主体一轮：失败清单与基线逐条相同，主体多出的 1 条通过是新加的 `e2e/feedback-verdicts.spec.ts`；`e2e/feedback.spec.ts` 10 条全过（`e2e-baseline.txt` / `e2e-after.txt`；只跑主体的脚本 `e2e_run_main.sh`）。
- **验收各条**：
  - 决策票 17「拦什么、放什么」表关于状态的各行（不含归票 20、21 的七行）都有合成例子，坏的拦住、正常的放过两面：例子文件里「票17 …」各例，后端 `test_reference_examples` 与 `test_verdict_examples_cover_the_table`、前端 `annotate.reference-examples.spec.ts` 逐例跑同一份。
  - 前端与后端对同一组数据给出同一档：例子文件里前后端收进来的 hit 逐例相同，前端测试另断言「收进来的不空 ⇔ 后端判 matched / unjudged」；e2e `feedback-verdicts.spec.ts` 在真数据（CRNC、new_step）上核状态接口三档、图上记号底色、悬停来由、侧栏行底与组头、牵出的 hit 与后端判法同一批（带逐天判断）。
  - 账本格式不对时报会话段问题：`test_mapping.py` 的 `test_bad_session_only_goes_to_session_problem` 加了 9 种坏写法；状态接口在会话段写坏时当没有逐天判断（`test_feedback_status_verdicts_reread_and_bad_ledger_counts_as_none`）。
  - 真数据 QBTS 朱红：`evidence/19/real_data_check.py` / `.json`（当前 new_step `app_ver` `32dd64edf923d266`）。经真配置起后端、调真的状态接口：QBTS f-pc-92 `matched`、朱红，来由 `upheld: 2025-05-08, 2025-05-09`；同一条换三种账本直接喂判法：现账本 `matched`、没有记录 `unjudged`、两天记不算 `unmatched`。这只是接通核对，V17-1 不由本票收口。
  - 测试全过、e2e 没有新增失败：见上。
- **新增与改写的用例**：
  - 例子文件 `tests/path2_web/fixtures/reference_examples.json`：各例可带 `verdict`、`expect.days`；新增 14 例（决策票 17 表各行两面、第三态记还算在买 / 不买、取最重、一天的反馈记还算与记不算、一天一段不进 unjudged）；两例期望改成 `unjudged`。
  - `tests/path2_web/test_annotation_match.py`：`test_reference_examples` 改为带逐天判断、另比按天拆开的日子；新增 `test_verdict_examples_cover_the_table`、`test_verdict_cleared_wins_over_upheld_on_the_same_day`；`test_is_red` 加 `unjudged`；其余调用补 `None`。
  - `tests/path2_web/test_annotation_api.py`：`test_feedback_status_three_states_tags_and_order` 加还算 / 没评 / 不算三条与 `days`；`test_feedback_status_cache_by_app_version` 那条整族反馈改为 `unjudged`；新增 `test_feedback_status_verdicts_reread_and_bad_ledger_counts_as_none`。
  - `tests/path2_web/test_mapping.py`：坏写法表加 9 例；新增 `test_verdicts_pass_through_with_dates_as_text`。
  - `tests/path2_web/test_annotation_revision.py`：新增 `test_verdicts_decide_status_in_report_and_digest`；三处计数文字跟着改。
  - 前端：`annotate.reference-examples.spec.ts`（带逐天判断、收进来的与档一致）、`annotate.feedback.spec.ts`（排序与行底的 `unjudged`）、`render.feedback-strip.spec.ts`（记号黄底、悬停来由、`daysText`、`feedbackStatusTip`）、`components.feedback-page.spec.ts`（组头分开数，新增一条 `unjudged` 用例）、`stores.walk.spec.ts`（新增一条：逐天判断加减收进来的 hit）。
  - e2e：新文件 `e2e/feedback-verdicts.spec.ts`；`e2e/referenceOf.py` 多一个可选参数（逐天判断 JSON）。
- **独立审查**（`evidence/19/review-standards.md`、`review-spec.md`，审的是 3e4e608）：
  - 改了（143b81c）：`annotate/feedback.ts` 三处说明补上 `unjudged` 那一档；`feedbackStatusTip` 从 `render/feedbackStrip.ts` 挪到 `annotate/feedback.ts`（和 `tagHint` 放一起，只有侧栏和面板用）；判法里的 `said` 改名 `upheld_out`（另一个改 `shape_out`）；核对脚本的参数放进 `main()`。
  - 没改：
    - 浅黄记号明度差偏小（两轴都提）：票面已有未安排人审，用户看图后再调；它没有 build-on point。
    - 图上和侧栏两种黄：票面要求侧栏沿用 `unsure` 那一档。
    - 排档规则在 `api.py` 和前端 `feedbackRank` 各写一份、两个 `feedbackTone`：沿用票 17 起的做法——后端排好序给接口，前端侧栏要对还没存完的行排序、两个 `feedbackTone` 分管图上记号与侧栏行（返回的档不同），合并要跨 render 与 annotate 两层，收益小。
    - 名字占两格（`upheld` 等同时是账本键和日子分组）：见上「定下的名字」。
    - `redefined` + `unjudged`、一天一段的「还算」按日期：写成下面两行未安排人审。
- **改动文件里 grep**：`docs/research` 只命中 `path2_web/api.py`、`path2_web_ui/src/types.ts` 两处本票之前就有的旧注释，和两份审查报告引用这个词本身。
- **共享位置**：真数据核对经真配置起了后端，经 `read_annotations` 只读用户的标注目录，没写任何东西（核过：标注目录里没有本票运行期间新出的文件）；`outputs_root` 指向临时目录。写进 git 的共享文件只有 `path2_apps/new_step/mapping.yaml` 那一条账本。
- **未安排人审**：
  - 票面那一行照旧：浅黄记号在图上看不看得清（`#F0E442`，明度差见上，截图 `evidence/19/verdict-strip.png`）。
  - `未安排人审：「还算」的日子只比日期——当前在买就朱红，不论哪一族、不论机器认不认得出同一次形状，三种反馈都生效（CRNC 上同一天另一族的 hit 也会被收进来）；原因：这是结论 4「只要当前在买，一律朱红」的读法，只有用户判得了；票 20 的逐天材料会照它摆，用户在第 3 轮报告里看到不对就改判法，改的只是 match.py 一处和例子文件`
  - `未安排人审：挂了 redefined 的反馈同时是 unjudged 时显示浅黄、不挂标签（范围里还在买、挂 redefined 的却显示浅蓝）；原因：spec 没写这种组合，眼下 new_step 没有 redefined，没有东西建在它上面；碰到时由用户定`
- **验证责任**：V17-1 不收口（本票的「QBTS 朱红」只是两项点名之一的局部）；V16-1 不收口。

## Comments

- 2026-11-17 由决策票 17 的 Answer「实施票草稿」起草，用户批准时选「批准，发票」：只发布、不开工，要不要接着实施由用户说。人审安排来自决策票 17 的人审规划，经用户 2026-11-17 批准（不设人审闸，记上面一行未安排人审）。

- 2026-11-17 主会话补：发布时子代理列出的几处含糊，已作为会话默认（detail）写进 spec 第 10 节，照那里办：红的来由不引原话、逐天判断管到哪、起名含子键、浅黄不挂原因标签、「连续两轮没走到改好了」怎么数、旧的一天一段反馈改 note 不补形状起止、补存时旧版找不到在买的 hit 就停下报告。主目录里有未提交的改动（`checklist.md`、`writing-app.md`、`mapping.yaml`、spec、`manual.md` 等），开工前须先提交，否则 worktree 看不到、合回会撞。
