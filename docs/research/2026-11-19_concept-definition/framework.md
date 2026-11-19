# framework：「概念」在代码一侧能落在哪、现有机制承接了多少

作者：framework（agent team 成员），2026-11-19。本文件中所有项目内路径均相对 repo root。
标记：**【事实】** 有「文件:行号」或可重跑的脚本撑着；**【推断】** 是我从事实往前推的，没实跑或没法实跑。「认法」「痕迹」是本文的临时说法（一种 K 线上的样子算不算某个概念的一种认法），不进词表。

## 先说结论（白话）

我做了三件事：把代码里所有带「派发」这类金融意思的地方一处处找出来，看它们实际算的是什么；把用户说的派发三种样子和「底部平稳」逐条对到现有的 path2 机制上，看哪些现在就能写、哪些缺东西；另外临时拼了两版 new_step（不改正式代码），实测把现成的公共派发 detector 挂上去会怎样。

这些说明了：
- 金融意思在代码里**有**，但只活在名字、注释和 mapping 的说明文字里；代码实际算的全是价、量、几何。唯一能从代码行为上看出金融意思留下的痕迹，是它决定了一条条件**回不回得来**（invalidation 还是 setback），以及**拿哪一段去比**（后一种目前只记在账本里，还没进代码）。
- 用户说的「多对多」在代码里是真的，两个方向都有现成例子。
- 三处叫「派发」的代码互不知道对方，认的也不是同一件事；把叫「派发」的现成 detector 照名字挂进 new_step（当天及之前 10 根内不许有），会挡掉 app 现在买到的 13 个正样本日里的 5 个；只数阶跃结束之后的派发根（按子段直接数，不是挂边跑的），也还挡 4 个；挡这 4 天的是 3 根 K 线（RGTI 一根挡了两天），全落在阶跃刚完成、新平台的第一天——new_step 认作「阶跃完成」的那根 K 线，公共 detector 认作「派发」。**名字相同不等于意思相同**，这是概念要复用时最直接的风险。
- 「有一种成立就算派发」拿来**挡**买点，现在就能写（在 app 层）；拿来**要求**「必须有其一」只能在同一个事件的字段上写；「凑够几样」没有现成写法，只能把各种组合全列出来硬凑，诊断里看不出是哪几条凑上的——词表和 spec 里的「至少 k 条成立」组合子在代码里还没有实现。tracked（算出来、显示、不进求解）没有这个名字，也没有配套检查，但「挂在不求解的 node 上的 where」已经是这种效果，只是只能挂在子段或不求解的 node 上。
- 框架层能放「与 pattern 无关的 K 线认法」，放不了「遇到它这个 pattern 该怎么办」；后者按现有规则只能逐个 pattern 由用户说。

这些**不**说明：概念对选股有没有用（没有基线对照，一个数都不能当好坏证据）；概念该不该做、做成什么样（那是 designer2 的事，我只给代码侧的能 / 不能 / 代价）。两个探针脚本只证明三件事：能写；现成派发 detector 的认法和用户的对不上；引擎不拦前瞻。

---

## 1. 金融理念现在在代码里哪儿

【事实】逐处列出（「代码实际查的」一栏只写判据本身）：

| 位置 | 带金融意思的文字 | 代码实际查的 | 有没有可检查的形式 |
|---|---|---|---|
| `path2/atoms/distribution.py:1,17,28` | 「高位放量阴线带长上影（单 bar **派发**判据）」 | `emit()` 只查三条：量比 ≥ 3、收阴、上影占整根区间 ≥ 0.5（`distribution.py:57-69`）。**「高位」没有任何判断**——不看价位、不看前面涨没涨 | 没有。名字说的比代码查的多 |
| `path2/atoms/throwback.py:16,31,167-172` | 段内第一步「派发(distribute)：高位长上影 / 极端暴涨」 | 「M 根内创新高且上影 ≥ 2 倍实体且 ≥ k1·ATR」**或**「单根实体 ≥ k2·ATR 且收阳」，触发即整个 bo 不再产段。注释自己说这一步的意思是「买点窗口已失效（要么见顶要么已追高）」（`throwback.py:168-169`） | 没有。「派发」这个词在这里指的是**后果**（这次不再买），把暴涨阳线也收了进去 |
| `path2_apps/new_step/plateau.py:146-151` | `dump_ratio`「阶跃涨幅被快速吃掉的最大比例（**派发**）」 | 最近 `dump_window` 根内跌掉的部分占阶跃整段涨幅的比例，取到当天为止的最大值；**不看量**；「慢慢阴跌回去的，每一段都跌得少，读数小」（`plateau.py:149-150`） | 有一点：「只增不减」（`plateau.py:151`）——这是代码层面唯一能看出「派发 = 这次作废」的地方。「高位」也没有单独判断：跌幅从最近 `dump_window` 根的最高收盘量起，阶跃最高点只进分母（`plateau.py:147-148`） |
| `path2_apps/new_step/mapping.yaml:26` | `plateau.no_dump: 机构已经派发获利（冲高后几天之内把阶跃涨幅吃掉大半，这一次之后不再买）` | 同上一行 | 只是给用户看的说明（`path2_web/mapping.py` 模块说明：notes「只是附注」） |
| `path2_apps/new_step/dag_spec.py:9,44-45` | 「高位派发作废」 | `W.not_(W.attr("dump_ratio", ">=", dump_max))`（`dag_spec.py:91`），门槛 0.7 标「待验证」（`params.yaml:28`） | 同上 |
| new_step 的 pattern 定义（标注数据，经 `read_annotations` 读） | 「这次阶跃（机构大举买入）」「机构可能才从这只股票上赚过钱离场，而且底部吸筹肯定不足」 | 落到 `no_overhead`（上方有前高压着），现在代码比的是前高和**当天收盘**（`dag_spec.py:36-38`）；账本记着用户 11-17 讲清本意后要改成比**阶跃最高点**、待下一轮实施（`mapping.yaml:38`） | 金融推理决定了「拿哪一段去比」，但只记在账本文字里 |
| `path2_apps/bb_v1/params.py:54`、`path2/atoms/breakout.py:59` | `peak_age`「防阴跌反弹」 | 簇内某根 bo 距它突破的峰 ≥ N 根；**现在 `peak_age_min: 0` = 停用**（`bb_v1/params.yaml:19`） | 没有「派发」字样；来历是 2026-08-11 超涨派发研究（memory `project_bb_v1_peak_age_where.md`，原报告已不在，无法复核） |
| `path2_apps/bb_v1/params.py:71`、`path2/atoms/throwback_v1.py:13-14` | 回踩段单日跌幅「毒药闸」 | 回踩段内任一天跌幅 ≥ 20% 就不买 | 没有「派发」字样 |
| bottom_burst（`dag_spec.py` 全文） | 无 | — | — |

补充三条【事实】：
- 「高位」三处里只有 `throwback.py` 查了一个局部版本（M 根内创新高，`throwback.py:166,170`）；`distribution.py` 和 `dump_ratio` 都没有位置判断。
- bb_v1 用的 `throwback_v1` 和 bottom_burst 用的 `throwback_v4` 都没有 distribute 这种退出：V1 的退出原因只有 rise / weak / break / timeout（`throwback_v1.py:37`），V4 段的退出原因同样四种、整台状态机的死法是 break / budget（`throwback_v4.py:40,209`）。带 distribute 的那一版 `throwback.py` 没有任何现役 app 在用。
- `distribution.py` 也没有任何 app 用：全仓引用它的只有 `tests/path2/atoms/` 和两份研究脚本（`docs/research/2026-11-05_.../dump_daily.py`、`docs/research/2026-11-16_.../dist_check.py`）。

**回答问题 1【事实 + 推断】**：不是「没有」，是「有，但只活在名字、注释和说明文字里」。代码里没有一个叫「派发」的共享对象，也没有任何检查能确认一个叫派发的事件真的是派发（K 线上也查不到机构意图）。金融理念在代码**行为**上留下的痕迹只有两种：
1. **决定回不回得来。** 同样是「阶跃涨幅吐回去多少」，有两条条件（见 3.1）：叫「守住新平台」的只读当天、跌回去站回来照样买，是 setback（`path2/GLOSSARY.md:202`）；叫「派发」的取最大值、过了就这一次作废，是 invalidation（`path2/GLOSSARY.md:197`）。区别来自用户那句「加一个 invalidation 的『高位派发』退出机制」（`mapping.yaml:48` 引的原话）。
2. **决定拿哪一段去比。** `no_overhead` 要从「比当天收盘」改成「比阶跃最高点」，起因是用户讲出「机构可能才从这只股票上赚过钱离场」这套推理（`mapping.yaml:38`；`docs/research/2026-11-18_atomic-feedback/evidence.md:111`）。这一条目前只在账本里，标着「待下一轮实施」，代码还是比当天收盘（`dag_spec.py:36-38`）。

这两条正好对得上 brief 问题 2 列的几种「决定」：金融理念改的是**后果**和**参照物**，不改 K 线上的计算本身。

---

## 2. 分层红线与公共派发 detector

【事实】红线原文和它在代码里的执行口径：
- `CLAUDE.md:57`：「框架不认识任何具体走势，走势语义只出现在 `path2_apps/` 的声明里」。
- `path2/atoms/__init__.py:7`：「走势-无关：命名不绑定特定形态；若需带形状偏见（RoundedBottom 等），放 path2_apps/」。
- `path2_apps/new_step/plateau.py:4`：「形状偏见只属于 new_step，不进 `path2/atoms`，别拿它去做别的 pattern」。

后两处说明红线在代码里管的是：**一个 detector 有没有预设哪个 pattern 会来用它**。「走势」在这里指的是 pattern（`path2/GLOSSARY.md:73`）这一级的组合。

**公共派发 detector 算不算「走势语义」【推断】**：按这个口径不算。它是一条不挑 pattern 的 K 线认法（单根放量阴线长上影），任何 app 都能接它的事件流（`path2/GLOSSARY.md:53`），合规。它带的是另一种东西——**名字里的金融判断**。atoms 里其余名字（bo / 突破、pk / 峰、burst、tb / 回踩、走势区段、平台段）说的都是形状，只有「派发」说的是**某个人在干什么**（机构出货），而代码查不到这一层，连它 docstring 里写的「高位」都没查。

由此推出「带金融含义的东西」在各层能放到什么程度【推断】：
- **框架层能放**：与 pattern 无关的 K 线认法，起什么名都行，但名字只是个标签，代码负责的只有它实际算的那几样。还能放通用的组合方式（where 的「或 / 且 / 非」、各类边）。
- **框架层放不了**：
  1. **后果**——遇到它这个 pattern 是不买、作废还是只暂时不买。按 `path2/GLOSSARY.md:197` 和 `.claude/skills/annotation-round/references/writing-app.md:162`，invalidation 只来自用户在**这个 pattern** 上明说的话，天然是 pattern 级的。
  2. **以 pattern 自己的某一段为参照的认法。** new_step 的派发是「吃掉**阶跃**涨幅的七成」（`plateau.py:146-148` 分母是阶跃高度），离开 new_step 就没有「阶跃」。要放进框架，得改写成「消费上游一条上涨事件流、用锚（`path2/GLOSSARY.md:89`）绑到具体那一次上涨」的 detector，像 bottom_burst 里 tb 消费 burst 流并锚到末根 bo 那样（`path2_apps/bottom_burst/dag_spec.py:52-57,62-69`）。这样每个 pattern 还得先把自己的「上涨」那一段作为事件流交出来——new_step 现在只有一个 detector，阶跃只是它内部的子段，不是一条流。
  3. 任何读标注数据的东西。path2 不认识标注；web 后端是纯投影（`CLAUDE.md:81`）。
- **名字当成意思用的风险【事实】**：用当前代码重跑，把公共派发 detector 用否定边挂到 new_step 上（「当天及之前 10 根内不许有一根」），app 现在买到的 13 个正样本日里有 5 个被挡掉（GEVO 2024-09-23、INDO 2022-02-04、KULR 2024-04-01、RGTI 2024-11-29、RGTI 2024-12-04）。脚本 `repro/framework/neg_dist_positives.py`；`Params.default()` 与 `params.yaml` 现值一致，13 就是当前 app 的口径。
  - 这个窗口把阶跃本身也包进去了，所以换个口径再数（`repro/framework/neg_dist_where.py`，不挂边、直接按子段算）：挡 5 天的派发根里，KULR 那天的 1 根在阶跃内（2024-03-21），另外 4 天的落在阶跃结束之后；只数「阶跃结束后到当天」的派发根，13 个里仍挡 4 个。
  - 挡这 4 天的是 3 根 K 线（GEVO 2024-09-18、INDO 2022-01-28、RGTI 2024-11-26，后者挡了两天），都正好是阶跃结束的下一天，也就是新平台第一天、最高价回落的那天。new_step 拿这根 K 线判「阶跃完成」，公共 detector 拿同一根判「派发」。11-16 的研究在派发反馈的 6 处里只看到它报出 1 根，而且正是 CAPR 阶跃那天本身（`docs/research/2026-11-16_annotation-round-reflection/final_report.md:181`）。

---

## 3. 多对多是不是真的，现有机制承接多少

### 3.1 多对多在代码里是真的【事实】

**一个概念 → 多处代码，各认各的：**
- 「派发」三处：单根（`distribution.py`）、段内退出（`throwback.py:167-172`，含暴涨阳线）、快速吐回（`plateau.dump_ratio`）。三者没有互相 import，没有共享字段，也没有任何地方记着它们是「同一件事」。
- 还有一处血缘：bb_v1 的 `peak_age` 生于超涨派发研究，现已停用。

**一处几何 → 多个概念：**
- 「阶跃涨幅吐回去多少」一族量，对应两个概念：`keep_ratio` 是「守住新平台」，setback（`plateau.py:132-133`，`dag_spec.py:31-32`）；`dump_ratio` 是「派发」，invalidation（`plateau.py:146-151`，`dag_spec.py:44-45`）。
- 同一根 K 线：CAPR 2025-12-03 是 new_step 的阶跃，又被公共派发 detector 报成派发根（`docs/research/2026-11-16_annotation-round-reflection/repro/dist_check.txt`）。
- 同一个标签装两种局面：`throwback.py` 的 distribute 同时装着「新高后长上影」和「单根暴涨收阳」。
- 同一个词落在不同 node 上意思不同：「平稳」放在旧平台上是特征「底部平稳」，放在新平台上是定义里的「企稳」（`docs/research/2026-11-18_atomic-feedback/evidence.md:63`）。

**现有的对应关系反而是「一个特征只对一个 node」：** `path2_web/mapping.py:258-277` 校验 `features` 的值必须是这个 app 里的 node id。写成 `node.where` 会被判为有问题，`compare` 变灰。`writing-app.md:37` 也写「一个特征只能对一个 node」。这与 `path2/GLOSSARY.md:144`「（一个 node，或某个 node 上的一条 where）」不一致，**以代码为准**。只有 `notes` 能指到 `node.where`（`mapping.py:264-268`）。所以一个要落在好几个 node 上的概念，现在没法作为一行 `features` 写进 mapping。

### 3.2 现有机制清单

| 机制 | 代码里有没有 | 能承接什么 | 限制 |
|---|---|---|---|
| detector 字段 + where（`W.attr`） | 有 | 任何算得出的量 | K 线回看只能在 detector 里做（`CLAUDE.md:65`） |
| where 的且 / 或 / 非（`W.all` / `W.any` / `W.not_`） | 有，`path2/dag/where.py:77-104` | 同一个事件上几条认法取「或」「且」「非」 | 只作用于**一个**事件的字段 |
| 复合事件读子段（`W.child`） | 有，`where.py:113-121` | 复合事件（`path2/GLOSSARY.md:62`）上按子段判 | `W.children` 的聚合要自己写（`where.py:126-129`） |
| 边（含否定边） | 有，`path2/dag/edges.py`，六类 | 两个事件之间的先后、包含；否定边 =「某窗口内不许有某种事件」 | 否定边的窗口是**常数**、只按事件起点比，不看确认根（`edges.py:220-226`）；子结构 node 不能当边端点（`path2/dag/spec.py:148-151`） |
| 消费上游流 + 锚 | 有（tb 消费 burst） | 「这一次上涨之后的那一段」这种按身份绑定的关系 | 上游得是一条独立的流 |
| 「截到当天」的复合事件 | 有（new_step 的 plateau，一天一个实例） | 每个买入日单独判，逐日挡得住 | 要 app 自己的 detector 这样产 |
| 嵌套（数据模型递归、求解器扁平） | 有（`Child` 端点选择器、`W.child`；memory `project_path2_nesting_mechanism.md`） | 上层读下层子事件 | **把一个 pattern 整个当作另一个 pattern 的 node 没有实现**（grep 不到；memory 记为没做） |
| 「至少 k 条成立」 | **没有组合子** | — | 只在 `.scratch/annotation-path2/spec.md:79`、`:984` 和 `path2/GLOSSARY.md:184` 里，`where.py` 里没有。硬凑可以：`W.any` 套 `W.all` 列全部组合，或在 detector 里算一个总分字段；但诊断里看不出是哪几条凑上的（票 `.scratch/annotation-path2/issues/06-k-of-n-and-composite.md` 开头已指出） |
| tracked（算出来但不进求解） | **没有这个名字和配套检查；效果部分已有** | 挂在不求解的 node 上的 where 会被诊断算出来、在页面上显示，但不影响 hit：子结构 node 的诊断层 where（`path2_apps/new_step/dag_spec.py:47-49,95-99`；诊断从父容器的槽里取事件，`path2/dag/diagnose.py:55-59`），以及 `solve=False` 的 node（`path2/dag/nodes.py:47-49,60`） | 只能挂在子段或不求解的 node 上；挂在求解的 node 上的 where 一律参与筛选。spec 6.11 要的「改真改假 hit 都不变」那条检查没有。new_step 现在的子段 where 是父级 must 的同款副本，用于显示，不是哪个 optional 特征的落法 |
| mapping | 有 | 特征 → **一个** node；notes：node 或 node.where → 用户原话；账本记出处 | 一个 app 一份，不跨 app |

### 3.3 逐条对：派发三种样子 + 底部平稳

**派发 1：单根高位放量收阴带长上影**
- 现有：公共派发 detector，缺「高位」。它在 new_step 正样本上报出的派发根，多数正好是阶跃完成后的第一天（见第 2 节），说明「高位放量长上影」和「阶跃完成那天的回落」在 K 线上常常是同一根。
- 挂到 new_step【事实，实跑】：加一个 `dist` node，再加 `NegationEdge(Child("plateau","today"), "dist", min_gap=-10, max_gap=0)`，引擎接受、能跑。意思是「当天及之前 10 根内没有派发根」，逐日重判，是 setback 的样子（`repro/framework/neg_dist_probe.py`）。
- 写不了「从阶跃结束到当天之间出现过就作废」【事实】：这个窗口每个实例长度不同，而否定边的窗口是常数。要写只能让 plateau 自己算一个累计字段：要么在 `plateau.py` 里照抄判据，要么让它改成消费 dist 流（多源 detector 的写法见 `path2/atoms/__init__.py:21-23`）。
- 挂到 bb_v1 / bottom_burst【推断，读代码未实跑】：两个 app 的买点 node 是跨很多天的容器——bb_v1 是 `tb`，bottom_burst 是 `tb.segments`（各自 `eval_meta`）。一个 hit 含很多买入日，否定边只能对整个容器起作用，挡不了其中某几天。V4 事件也没有给段提供单个子事件的选择器（`throwback_v4.py:223-224` 只有 `child_slots`）。要逐日挡，只能改 tb 的 detector，`throwback.py` 里内联的 distribute 就是这么做的先例。
- 小结【推断】：同一个概念在不同 pattern 里的接法和代价差很大，取决于买点 node 是不是「每天一个实例」。

**派发 2：放量上涨后接放量下跌**
- new_step 里最接近的是 `dump_ratio`，但不看量。补量要在 `plateau.py` 里加字段（app 自带的 detector，走 write-detector）。
- bb_v1 / bottom_burst 里「上涨」是 burst、「下跌」在 tb 里。V1 / V4 有 break（破位）这类退出，但都不看量，要改 detector。

**派发 3：放量上涨后长期阴跌没有支撑**
- new_step 里被**有意排除**：`dump_ratio` 设计成慢慢阴跌读数小（`plateau.py:149-150`）。这与用户第 1 轮「慢慢吐回去算 setback」的选择一致；但 GOVX 的 note 把慢慢吐回当派发证据，与之冲突（`docs/research/2026-11-18_atomic-feedback/evidence.md:121`）。
- 现在慢慢阴跌在 new_step 里只会碰到两条 setback：`new_hold`（当天守住阶跃高度的三成，`params.yaml:19`）和 `settled`（最近没创新低）。
- 它天生是回顾型（`path2/GLOSSARY.md:59`）：「长期」「没有支撑」要过很久才能确认。见 5.3。

**「几种组合有一种成立就算派发」现在能不能写、写在哪一层【事实 + 推断】**：

| 用法 | 能不能写 | 怎么写 |
|---|---|---|
| 拿来**挡**（遇到任何一种就不买 / 作废） | 能，写在 app 层（`dag_spec.py`） | 各认法是独立的流：几条否定边并列，每条挡一种，合起来就是「任何一种出现都挡」。各认法是同一个复合事件上的字段：`W.not_(W.any(...))` |
| 拿来**要求**（必须有其中一种才买） | 只能在同一个事件的字段上用 `W.any` | 求解图里每个参与求解的 node 都必须绑上一个事件（`path2/GLOSSARY.md:95`），图层面没有「这个 node 或那个 node」。认法分在不同 node 上时，只能写一个合成 detector 把它们收成一个事件的字段，或拆成平级的几个 app（`path2/GLOSSARY.md:36`） |
| 凑够 k 样 | 没有组合子，只能硬凑 | `W.any` 套 `W.all` 列出全部组合，或在 detector 里算总分字段，能凑出来；但诊断里看不出是哪几条凑上的——这正是 spec 6.11 要防的 |

**底部平稳（w-pc-8）**（定义三条：跌到长期相对低位 / 波动率相对前期明显变小 / 相对之前的下跌趋势股价基本水平）
- 现状【事实】：new_step 的 mapping 没收它（`mapping.yaml:4-6` 只有 w-pc-11、w-pc-26），标注里有 4 个框。
- 三条在现有字段里都没有对应【事实】：
  - 「长期相对低位」：没有任何 detector 算长周期价位。
  - 「相对前期波动变小」：new_step 的 `old_flat_ratio` 是旧平台振幅**相对阶跃高度**（`plateau.py:128`），比的对象不是「前期」；公共平台段只有段内自身的波动读数（ATR 占收盘的均值、振幅），不和前期比（`path2/atoms/platform.py:19-20`）。
  - 「相对之前的下跌趋势保持水平」：可以用两个走势区段 node（下跌 → 横盘）加一条时序边拼出来。
- 能拼出来的那条也有问题【事实】：走势区段和平台段这两个公共 detector 没有任何 app 在用，而且都是回顾型——区段走完、价格走出平台才确认（`path2/atoms/trend.py:15`、`platform.py:16`）。拿横盘段给「当天」做依据，会读到当天之后才确认的东西。
- 在 new_step 里落在哪【推断】：「底部」就是旧平台。旧平台是阶跃前固定长度的一段，确认在 `s-1`（`plateau.py:36`），全在阶跃之前，往它上面加三个字段不会有前瞻。三条要同时成立，`W.all` 即可。代价：`plateau.py` 加三个字段，app 内部改动。
- 换到一个「底部反转」类 pattern【推断】：同一个特征得落在一个独立的 node 上，还要「截到当天」的版本，要新写 detector。
- 由此看出：同一个特征在不同 pattern 里落在不同的 node 上、用不同的写法，与派发同理。

**触底放量（w-pc-40）**（一路下跌 → 放量 → 下跌不再延续）
- 是一个三段的复合事件，「不再延续」要往后看才确认，是回顾型。以属性形式标了 3 次（都挂在底部平稳的框上，值都是「否」），没进 mapping。
- 定义里的金融解读（「似乎是通过放量来支撑住下跌」）不改变要算的东西。

---

## 4. new_step 里现成的那一条：`plateau.no_dump`

**从原话到 where 的链路【事实】**：
1. 用户原话：反馈 note「阶跃阶段涨幅过大，机构已经派发获利」（i-pc-3，如 CAPR f-pc-104），以及两轮之间那句「与其判断波动小，不如加一个 invalidation 的『高位派发』退出机制」（`mapping.yaml:48` 引）。
2. mapping 说明：`plateau.no_dump: 机构已经派发获利（冲高后几天之内把阶跃涨幅吃掉大半，这一次之后不再买）`（`mapping.yaml:26`）。括号外是用户的话，括号里是会话的翻译。
3. where：`no_dump = not (plateau.dump_ratio >= dump_max)`（`dag_spec.py:91`）。
4. 字段：`dump_ratio`（`plateau.py:146-151`，计算在 `plateau.py:475-490`）。
5. 门槛：`dump_window: 10`、`dump_max: 0.7`（`params.yaml:12,28`），账本标「门槛 0.7 待验证」。

会话在翻译时定的东西【事实】：
- 「高位」→ 没有单独判断。跌幅从最近 10 根的最高收盘量起，阶跃以来的最高收盘只进分母（`plateau.py:146-148`）。
- 「派发」→ 10 天内吃掉阶跃涨幅七成。
- 不看量。
- 慢慢阴跌不算。
- 「只增不减」实现 invalidation。

账本和 mapping 里看不到用户对「看不看量」的说法【事实，只查了这两处】。「慢慢阴跌不算」与第 1 轮第 9 题的选择相容，但和用户这次提的第三种痕迹（「长期阴跌没有支撑」）冲突。

**和公共派发 detector 是不是同一个派发【事实】**：不是。
- 认的是不同痕迹：一个是单根 K 线，一个是几天内的快速吐回。
- 代码互不引用：`plateau.py` 不 import `distribution.py`，反过来也一样。
- 11-16 那一轮已经把公共 detector 拿去对过，没对上（`docs/research/2026-11-16_annotation-round-reflection/final_report.md:46,181`）。
- 词表 `path2/GLOSSARY.md:33` 现在写着「痕迹不止一种」「现有公共 detector 只认单根那一种」，是唯一一处把两者放在一起说的地方，而且只是文字。

**bb_v1、bottom_burst 有没有派发类条件【事实】**：
- 没有叫派发的条件。
- bb_v1 有两条和派发讨论有血缘的：`peak_age` 已停用，`max_day_drop` 是毒药闸。bottom_burst 一条也没有。
- 两个 app 都没有 mapping.yaml（不是从标注做出来的）。
- 08-11 超涨派发研究提出的「破位闸」（tb 以 weak / break 退出就不买）没有进代码：bb_v1 的 where 只有 first_drought、distinct_pk、vol_spike、peak_age、day_drop 五条（`path2_apps/bb_v1/dag_spec.py:53-63`）。evidence2 的 `evidence.md` 第 2.1 节也这样记。

**它们算不算跨 pattern 复用的证据【推断】**：弱。它们说明「派发」这个**词**在不同 pattern 的讨论里反复出现，但三处认法各不相同，没有一份代码或一个定义被两个 pattern 共用过；唯一由派发研究直接生出来的那条，已经被调参停用。它们是「同一个词、各自翻译」的例子，正是 brief 问题 9 担心的那种。

---

## 5. 概念要跨 pattern 复用、还要一点点加认法：代码那一侧要动什么

### 5.1 三种放法，每加一种认法要动什么【推断，依据见括号】

| 放法 | 加一种认法要动 | 牵动谁 | 现在的代价 |
|---|---|---|---|
| A. 各 app 各自算字段（new_step `dump_ratio` 的做法） | 每个用到它的 app：detector 加字段 + where + mapping notes | 只动这个 app；每个 app 要先定格再改（`.claude/skills/annotation-round/SKILL.md` 红线 1） | N 个 pattern 改 N 次，各自可能翻译走样（第 4 节就是例子） |
| B. 框架层一条公共认法一个 detector，各 app 自己接（node + 否定边，或 detector 消费它的流） | 新认法 = 新 detector（write-detector）；改旧认法 = 改公共 detector | **改公共 detector 会同时改掉所有接了它的 app 的买点**，而这些 app 没有各自跑一轮 | 现在没有 app 接 `distribution.py`，所以第一次改不牵动任何人 |
| C. 一个公共「派发」detector 产一条流，带「是哪种认法」的字段，各 app 用 where 挑 | 同 B；各 app 可以只挑其中几种 | 同 B | 同 B |

B、C 的结构性代价【推断】：标注流程是一个 pattern 一轮、先定格再改、用户逐 pattern 验收（`SKILL.md` 第 8 行「方向归用户」、红线 1）。代码层的共享概念意味着：在 A pattern 那一轮里「也算派发」加了一种认法，B pattern 的买点会在 B 没开轮的情况下变掉。只有一个被标注的 pattern 时，这个代价是零，但它是结构性的。

### 5.2 要守的不变量

- **INV-C（`CLAUDE.md:63`）**：新增 detector、字段、where 不碰它。新增**带端点选择器的否定边**会触发引擎的保守路径——这类边的源 node 关掉一种剪枝（`path2/dag/_solve.py:73-76`），结果仍然对、只是慢些。改这部分代码本身必须先跑 fuzz。
- **where 与边分工（`CLAUDE.md:62`）**：「派发发生在阶跃之后、当天之前」是两个事件之间的关系，走边。只有两者都在同一个复合事件里（new_step 的做法）时，才变成一个字段加 where。
- **K 线回看只在 detector 里（`CLAUDE.md:65`）**：「长期阴跌」「长期相对低位」「相对前期的波动」都要往回看很长的 K 线，必须由 detector 算成字段，where 拿不到行情。
- **确认根（`path2/GLOSSARY.md:56`）不能晚于买入日——引擎不替你守【事实】**：
  - 否定边只按起点比窗口（`edges.py:224-226`），构造期的检查也不管先后（`spec.py:139-155`）。
  - 实测把否定边挂在「阶跃之后 30 根」（`repro/framework/neg_dist_probe.py` 的 trap 版）：引擎照跑不报错，11 只股票里有 5 个买入日只是因为**当天之后**才出现的派发根被挡掉。这 11 只是手挑的，5 是下界。
  - memory `project_path2_edge_causality_lesson.md` 记过同类事故，运行期检查方案没实施。
- **invalidation 只来自用户在这个 pattern 上明说（`path2/GLOSSARY.md:197`，`writing-app.md:162`）**：如果概念带着「遇到就出局」走，按现行规则每个 pattern 仍要用户各说一次；否则在新 pattern 里只能当 setback。【推断】要让「概念级的一句话」在所有 pattern 生效，得改这条规则，不是改代码。

### 5.3 回顾型痕迹在 app 里能起什么作用

【事实 + 推断】回顾型（`path2/GLOSSARY.md:59`）的痕迹，确认那天之前在代码里不存在可用的信息。

**能做的：**
- 从确认那天起挡买点或让这一次作废。
- 在对照里显示有没有认出（tracked 实现以后）。
- 在 feature-study 里当被量的变量。
- 在改版报告里当事后的说明。

**不能做的：**
- 挡确认之前那些天——挡了就是前瞻。
- 和画在半途的框对上：框终点那天要有已确认的事件（`writing-app.md:33-34`）。
- 在买点是多日容器的 app（bb_v1、bottom_burst）里逐日挡，不改 detector 做不到。

一条旁证：08-11 的研究说，派发唯一的强信号是「回踩确认后破位」，也就是事后才看得到（memory `project_bb_v1_overdist_distribution.md`，原报告已不在，无法复核）。V2 的 tb 也把「怎么退出的」明确标成「事后标签，仅诊断/统计用，不进 where/eval」（`throwback.py:7,264`）。

---

## 6. 各层能放什么（只从代码与红线出发）

| 层 | 现在存的、谁写 | 能放 | 不能放 / 代价 |
|---|---|---|---|
| 语言层：反馈 note | 用户 | 什么都能写，包括推断（「机构派发」写了 5 次，`evidence.md:51`） | 没有任何检查。同一个词在不同 note 里指阶跃前、阶跃本身、阶跃后三段，字面看不出来 |
| 标注数据层：特征及定义 | 用户在页面上写（`SKILL.md` 红线 4）。记录只有 `{id, name, definition?}`（`path2_web/annotation/store.py:176`），跨 pattern 共用（`path2/GLOSSARY.md:133`） | 一句话说清什么算 | 定义是一个纯字符串。后端只查类型（`store.py:708-710`）；**页面只允许写一次**——还没有定义时才写得进去（`path2_web_ui/src/stores/annotation.ts:709-718`，注释写「定义定下就不改，意思变了另起一个词」）。所以用户现在没法在页面上给一个已有定义的特征补一句「遇到 XXX 也算」，只能另起一个特征。历史在批次文件里留着，可以按时点重放（`store.py:237-243`）。特征和代码之间唯一的连接是各 app 的 mapping |
| 会话层：mapping 与账本 | 会话写，每个 app 一份（`path2_apps/<app>/mapping.yaml`） | 特征 → 一个 node；node / node.where → 用户原话；账本记每条条件的出处与用户定没定过（`mapping.yaml:37-54`） | **现在把「用户的词」和「where」连起来的唯一地方**，但只在一个 app 里，没有跨 app 的同类物。一个特征只能对一个 node |
| app 层：`path2_apps/` | 会话写 | where、边、app 自带的 detector；**后果（不买 / 作废 / 暂时不买）只能在这里落** | 每个 app 各翻一次 |
| 框架层：`path2/` | 会话写（write-detector） | 与 pattern 无关的 K 线认法（名字只是标签）；通用组合子（如待实现的「至少 k 条成立」） | 后果、以某个 pattern 自己的段为参照的认法、任何读标注的东西都不能放。改公共 detector 会同时改所有接它的 app |
| web 后端 | — | 把 mapping 里写着的东西原样显示出来 | 纯投影，不能判断任何一条是不是派发（`CLAUDE.md:81`） |

---

## 7. 给 designer2 的代码侧约束（不是方案，是方案不能违反的事）

1. 「派发」在代码里没有一个共享对象，三处认法互不知道对方。任何「复用概念」的方案都要先回答：复用的是**名字**、**判据**还是**后果**。现成派发 detector 的例子说明，只复用名字会挡掉 5 / 13 个正样本日（只数阶跃之后也有 4 个）；这 4 个里，挡它们的派发根正是 new_step 用来判「阶跃已完成」的那根回落 K 线（`dag_spec.py:6`「回落那天完成」）。
2. 「有一种成立就算」：挡，能写；要求，只能在一个事件的字段上写；凑够 k，只能硬凑、诊断看不出，组合子要先实现（spec 6.11 已定写法，代码 0 行）。tracked 的效果只在子段和不求解的 node 上有。
3. 一个概念跨几个 node 时，现在的 mapping 收不进去（一特征一 node，`mapping.py:258-277`）。
4. 后果（invalidation / setback）按现行规则只能逐 pattern 由用户说。
5. 同一个概念接到不同 pattern 上，代价取决于买点 node 是不是「每天一个实例」：new_step 便宜，bb_v1 / bottom_burst 要改 detector。
6. 回顾型认法从确认那天起才可用，引擎不拦前瞻，挂边时要自己核确认根。
7. 用户在页面上改不了已有特征的定义（只能写一次）。「一点点打磨」若要落在特征定义上，页面和规则都要动。

## 附：探针与口径

- `repro/framework/read_features.py`：经 `read_annotations` 只读特征与 pattern 定义。
- `repro/framework/neg_dist_probe.py`：11 只手挑股票（派发反馈所在股 + 正样本股），三版 new_step。
  - 合计买入日：原样 177；挂「当天及之前 10 根无派发根」后 148；挂「阶跃后 30 根无派发根」后 105，其中 5 天只是被当天之后的派发根挡掉。
- `repro/framework/neg_dist_positives.py`：16 个正样本日。原样 app 买到 13 个；挂公共派发否定边后 8 个。
- `repro/framework/neg_dist_where.py`：不挂边，按每个买入日的阶跃子段，看近 10 根内的派发根落在阶跃内还是之后。结果：挡掉的 5 天里，1 天的派发根在阶跃内、4 天的在之后；只数「阶跃结束后到当天」仍挡 13 个里的 4 个；挡这 4 天的 3 根 K 线都是阶跃结束的下一天。
- 行情只经 `path2_web.data.read_bars` 读训练段副本（≤ 2025-12-31）。没改任何正式代码，组合在脚本里临时拼。
- **不登记 `docs/feature_candidates.md`**：这几个数只回答「能不能写、对不对得上用户的意思、引擎拦不拦前瞻」，没有事先定的及格线，也没有随机日或同日对照，不是任何意义上的好坏证据。
- 无法复核的：08-11 超涨派发研究的结论（原报告目录已不在，只有 memory）。
