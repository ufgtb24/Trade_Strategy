# path2

把股票走势建模成多级不可变事件，再用 DAG 约束求解出命中。这里是这套建模的全部词汇：走势本身的词（bo / burst / tb）、事件与检测的词、声明与求解的词、衡量命中好坏、划分数据用途的词，以及看图标注时记录用户所信形态的词。

覆盖 `path2/`（框架与走势-无关的检测器）与 `path2_apps/`（各走势形态的声明）。界面词汇见 [path2_web](../path2_web/GLOSSARY.md)。

## Language

### 走势与形态

**bo / 突破**：
价格向上穿越一个已登记的 pk、并因此被记下来的那一根 K 线。
_Avoid_: 突破点 —— 那是 BreakoutStrategy 上下文的词，与这里说的不是一回事。

**pk / 峰**：
被登记为阻力位的高点：扫描窗口内的局部最高点，且峰两侧各留出足够根数的 K 线后才确认——所以登记那一刻总晚于峰本身所在的那根 K 线。

**burst**：
一串在时间上密集相连的 bo 聚合成的一个宽事件，携带簇内根数、突破过的不同 pk 数、最大量比等预算好的标量。

**tb / 回踩**：
一次 bo 之后的回落期里，价格企稳、可以执行买入的那段窗口。

**企稳段**：
tb 内部的一个买点单元，从企稳确认根到退出根；一个 tb 可以含多个段，段内每一根都是「当时已知买点仍开」的买入日。

**走势区段 / trend segment**：
按均线逐根变化切出的一段连续同态区间，态分下跌 / 横盘 / 上涨三种。

**平台段 / platform**：
一段振幅被控制在阈值以内的窄幅震荡区间。

**派发 / 出货 / 高位出货 / dist**：
一种市场行为：机构把股价拉上去赚了钱，在高位卖出离场。怎么认（有一种就算的几种、都要有、辅证、反证、例图）由会话照用户的话起草、用户逐条确认，不写在词表里。现有的公共派发 detector（`dist`）只认单根 K 线那一种：高位放量、收阴、带长上影。

**app**：
一个走势形态的完整声明（拓扑 + where + 参数取值），可以独立扫描与评估；同一走势的不同版本是彼此平级的 app，不是主从关系。

**bo_only**：
只含 bo 本身的参照系 app，用来对照另一个 app 到底漏掉了什么，它自己不是一个走势。

### 事件与检测

**事件 / event**：
一次观察结果的不可变记录，锚定在 K 线的一段索引区间上。

**点事件、span 事件**：
几何上只占一根 K 线的事件叫点事件（口头也说 spot），跨多根的叫 span 事件。

**detector**：
事件的生产者：吃 K 线或上游事件流，吐出一条事件流。

**事件流**：
一个 detector 一次调用产出的事件序列；一个 detector 可以同时产出多条命名流（如突破检测同时产 bo 流与 pk 流），每条流都必须有 node 认领。

**确认根 / confirm_idx**：
站在这一根收盘、只读它及之前的数据就足以断定事件已经发生的那根 K 线；任何买点字段落在它之前就是前瞻偏差。

**确认型、回顾型**：
事件的两分类——确认那一刻即区间起点的是确认型（如 tb），区段走完回头才能确认的是回顾型（如 burst、trend segment、platform）。

**复合事件**：
把一串子事件聚合成的一个宽事件（如 burst 聚合它的成员 bo）；边既可以连整体，也可以连到它内部的某个子事件（如「burst 的最后一根 bo」）。

**attempt**：
detector 一次「试图产出事件」的判据评估；绝大多数 attempt 都在中途短路、不产事件，所以 attempt 数远大于事件数。

**闸 / gate**：
attempt 里的一道判据；没通过的那道会被记下来上报，是回答「为什么没检测到」的原始材料。

### 声明与求解

**pattern**：
一种形态：用户起名并配一句定义的那个抽象走势；app 用 dag 声明它，引擎照着 dag 求解。看图标注里 sample 挂在 pattern 下，app 改版不改归属。

**node**：
声明里的一个位置：由哪个 detector 供货，以及占据这个位置的事件要满足什么一元条件。

**where**：
单个事件够不够格占据某个 node 的一元条件，只看事件自身属性、不看拓扑。
_Avoid_: 定语、约束、条件。

**qualify / qualified**：
一个事件通过某 node 的全部 where 叫 qualify（动词），通过之后的状态叫 qualified。

**边 / edge**：
两个 node 之间的二元关系，共六类：时序、包含、起点包含、交叠、同段、否定。

**锚 / anchor**：
一种边关系——dst 事件的某个字段里明确写着它绑的就是那个 src 实例，用身份连而不是用几何连。

**求解 / solve**：
枚举出所有同时满足全部 where 与全部边约束的事件组合。

**hit / 命中 / recognized pattern**：
= recognized pattern; one complete result that an app solves, with every solving node bound to a concrete event. app 求解出的一次完整命中：每个参与求解的 node 各绑定一个具体事件；代码里是 `PatternHit`。
_Avoid_: match —— 已退役的旧义：match 现在只指 hit 与 sample 的比较；匹配 —— 同一旧义的中文说法，泛指的「匹配」（正则匹配、参数名匹配）不在此列。

**node 诊断 / diagnose**：
按 node 做的局部健康检查——这个 node 有哪些候选、卡在哪条 where、找不找得到关系伙伴；单 node 通过不代表能凑成完整命中。

### 度量
**前瞻收益 / mfr**：
买点之后固定窗口内的最大上行幅度；含波动率，量的是盈利潜力。
_Avoid_: 收益率（没说清是最大值还是终值）。

**首次穿越 / FP**：
买点之后价格先触上行线还是先触下行线的方向度量，几何对称、剥离了波动率。
_Avoid_: false positive —— 这里的缩写恒指 first passage。

**随机日基线**：
从全宇宙随机抽日算同一指标得到的对照值；不限同一天，所以比出来的差同时含择时与选股，只看选股时改用同日普通买入对照。

**同日普通买入对照 / 同日对照 / 普通买入对照 / 普通对照**：
在每个买点的同一天、按当日波动分档配对的全部普通买入，算同一指标的平均值；候选减去它只剩选股，它与随机日基线之差就是择时。
_Avoid_: 随机日基线 —— 那是从全宇宙随机抽日、不限同一天，含择时；把这里的对照叫成它会混淆两种口径；matched baseline —— matched 已是 sample 的状态词（与 hit 比较的结果），这里再用会一词两义。

**buy point / 买点**：
一次命中里真正用于计算收益的那些根 K 线；只用于 app 一侧，标注里和它成对的是 sample date。
_Avoid_: 样本 bar —— 已退役：sample 现在指标注里的样本，这里再叫样本会一词两义。

### 数据分段

**训练段 / train**：
研究、看图、挖数据、调参时可以随便读涨跌的那段历史数据，候选在这里成形、过线。现定 2021-10-08～2025-12-31。

**验证段 / holdout**：
给候选做最后检查的数据，在那之前没被任何研究和看图读过涨跌。每读一次都算一次检查、记次数（按 pattern 各版本累计），每次打开都要用户放行；同一版没过再查，只用上次检查之后新来的数据。现定 2026-01-01 起。
_Avoid_: 确认窗 —— 那是调参流程自己划出的检查时段，范围与这里不同，混用会被当成同一段。

### 看图标注

**特征**：
用户标下来、想在别处再用的一种走势说法，如横盘、缩量、放量突破；带否定或程度的说法（不稳定、阶跃阶段涨幅过大）也是，不分类型。同一个特征可以落在四种地方，说的事不同：画成框，说这几天有它；记成框上的一条属性，说这个框上有它、没有它、还是没看过（属性不是另一样东西，它记的就是特征，和框用同一份特征清单）；在原话里被引用（见 `path2_web/GLOSSARY.md` 的引用），说这句话提到它，读成什么看写在哪种记录里；被特征定义点成例图，说这一处算它或不算它。次数分三种，互不相加：样本上有它（框和属性）、因它失败（feedback 原话里的引用）、sample 原话里说到。每个特征有一个特征名，可以有定义；没写定义的，只照这几个字在那句话里的意思读。跨图、跨 pattern 共用；它在某个 pattern 里要不要有、由 app 的哪一部分认，记在那个 pattern 的 mapping 里，不记在特征上。名字说市场上正在发生、看不见的事的特征叫市场行为（如派发）。
_Avoid_: 原子、atom —— 已退役：原指反馈原话里标下来复用的说法，现在就是特征，原话里写到它的那一处叫引用；偏差类说法 —— 不是一种身份，带否定或程度的说法和别的特征一样对待；「前瞻偏差」等别处的「偏差」不在此列；名字 —— 会被读成框上那几个字，而被计数、被定级的是那样东西本身；要素 —— 已退役的旧看图工作流用词（在事实表行上定出的是 / 否条件），不是一回事；嵌套 —— 单说分不出是框套框、一个特征的定义里写到另一个特征，还是「X 是 Y 的一种」，说具体哪一种。

**特征名**：
特征的叫法，如「横盘」；随时可以改，改了所有标着它的框、属性，以及 feedback 原话、sample 原话、pattern 定义里主动引用它的字跟着变（改之前先报会换几处），意思不变。同名就是同一个特征，要分开就起不同的名字；改成已有的名字就是把两个特征合并。原话里没标的字只认现在的名字，改名后还写着旧名的不再算引用。
_Avoid_: 措辞 —— 已改称特征名。

**定义 / 特征定义**：
一个特征什么算、什么不算。头一句是释义，说它是什么（市场行为说市场上正在发生什么），意思不改，意思变了就另起一个特征；下面的条目按作用分段（都要有、有一种就算、辅证、反证），另列例图；定义里写到别的特征的名字，按自动匹配算引用了它（见 `path2_web/GLOSSARY.md` 的引用），不认它自己的名字，定义里不放主动引用；条目可以加减，单条写下不改字，要改就删旧加新，编号不复用。每条下挂出处（用户的原话）；原话里没有、会话起草时加的成分标「会话加」。用户在页面上随时能改；会话只照用户的话起草，用户对这一次改动同意后才代写。
_Avoid_: 读法 —— 已改称释义；「读法」平时也指会话怎么读一条反馈，两义相混。

**mapping / map**：
会话为一个 pattern 写 app 时定下的清单：这个 pattern 用到的每个特征一行，写明它的级（must 必须有 / optional 可有可无 / must_not 必须没有 / excluded 不放），以及 app 用哪一部分认它（一个 node，或某个 node 上的一条 where）。会话写下或改动其中一行，叫把这个特征 map 到 app；还没写的特征是 unmapped。
_Avoid_: 对应表 —— 已改称 mapping；翻译 —— 自造的说法，「map 方式不对」不要说成「翻译不对」；有更好 —— 会读成「有更好的东西」；级在讨论和文档里一律写英文 must / optional / must_not / excluded，中文只作这里的别名。

**dag / mapped pattern**：
= mapped pattern; the declaration that an app writes for a pattern.
app 对一个 pattern 的声明：一组 node 加一组边，引擎照着它求解；代码里是 `PatternSpec`。同一个 pattern 可以先后由几个 app、几个版本声明，各有各的 dag。

**reference node / 基准 node**：
= the node an app declares as the position of one occurrence of its pattern; a node whose event every other segment of a hit is placed relative to.
判据是依赖关系：它挪了，其余各段都得跟着挪；其余各段挪不动它。new_step 的 reference node 是 `step`：旧平台、新平台、当天都从阶跃定位，旧平台挪不动阶跃。它可以是不参与求解的子 node。用途：app 改了切法或拓扑之后，判断反馈说的「这一次」还在不在买（整族反馈，以及存了基准 event 起止的一天、一段反馈）——两版的 reference node 的 event 共用至少一根 K 线，就算同一次形状；用起点日期是否相同来认，会把只是挪了位置的错误买点显示成改好了。只要求接了标注的 app 声明。规则与理由见 `.scratch/annotation-path2/issues/16-reference-node.md`。
_Avoid_: 先决 node —— 会读成「最先检测的 node」，检测顺序是写法上的选择，多个 detector 时没有先后；基准段 —— 自造的说法，声明的是 node、比较的是它的 event；anchor、锚 node —— 锚已是一种边关系的名字。

**sample / 样本 / annotated pattern**：
= annotated pattern; a judgment that the user makes on one chart under one pattern, together with its evidence.
一个 sample date、一个 judgment（positive 或 negative）、所属 pattern，以及作为依据的 member box。judgment 只按 sample date 当天及以前看得到的信息下，不是后来涨没涨，也不是评估里的 label。每个 sample 只属于一个 pattern（或暂为 unsorted）；同一天对两个 pattern 下判断就是两个 sample。允许的状态词：positive / negative（judgment）、matched / unmatched（与 hit 比较的结果）。
_Avoid_: 买点 —— 已退役：标注里不再用，买点只指 app 一侧；instance、实例 —— 会和事件身份 instance_id 混。

**positive sample / 正样本**：
= positive annotated pattern; a sample on whose date the pattern's app should buy.
这天有这个 pattern 的样子，按它的逻辑当时会买；说的是当天的认定，不是后来涨了。
_Avoid_: 正例 —— 已改称 positive sample；buy —— 已退役的取值，会被读成用户整体的买卖决定。

**negative sample / 负样本**：
= negative annotated pattern; a sample that the user picks because it looks like the pattern but should not be bought on its date.
用户专门挑的、像这个 pattern 但 sample date 当天就看得出不该买的那天；理由写在 note 里，或画成 member box、属性。没标的日子不是 negative sample；negative sample 里 app 买了几个，不能当 app 的误报率。按特征计数时分母只数 positive sample。
_Avoid_: 像但不买 —— 已改称 negative sample；反例 —— 会被读成所有没标的日子；no_buy —— 已退役的取值。

**sample date / 样本日**：
= the date on which a sample's judgment is made.
图上画成用户的三角（positive 实心 ▲、negative 空心 △；不是 bracket 上标 app 买点的 ▼）。judgment 只按这一天及以前看得到的下；对照时拿 app 的 buy point 和它比远近。

**member box / 成员框**：
= a box that a sample takes in as the evidence for its judgment.
必须在 sample date 当天或之前结束，跨过 sample date 的框不收，否则依据里混进后见之明。默认按离 sample date 的远近推断，用户可点进点出。一个框可以是几个 sample 的 member box；框本身不属于任何 pattern。和复合事件的成员（burst 收进的 bo）不是一回事，不单说「成员」。

**unsorted / 未归类**：
= the state of a sample whose pattern has not been chosen yet.
过渡状态，不是一个 pattern；数据里 pattern 存 null。positive sample 可以先放这里攒着再归组；negative sample 的「像」必须有对象，放这里只算没填完。

**tracked**：
= the way an optional feature lands in an app: the app computes it but does not filter on it.
mapping 里 optional 一级的默认落法：app 照样算出它在每个 sample 上成不成立，对照里显示认没认出，也可以拿去量「改成 must 会不会更好」，但不拿它决定买不买、不进求解。防的是：一条 optional 写成 where 就等于 must。pattern 定义写明「有一个就行 / 凑够几样就行」时，那几样不走 tracked，而是一起落成「至少 k 条成立」，那是整组的 must。

**match**：
= a comparison of a hit with a sample: whether the pattern's app has a hit whose buy point falls within tolerance of the sample date.
比较结果是 sample 的状态 matched / unmatched，界面上显示成 match tag。positive、negative sample 都比；negative sample matched 就是 app 在不该买的地方买了。容差见 `.scratch/annotation-path2/spec.md` 第 10 节「match 容差」一行。
_Avoid_: `app:buy`、`app:no_buy` —— 已退役的取值；shifted —— 没有这一档，落不进容差就是 unmatched。

**matching**：
= the process of comparing the hits of a pattern's app with that pattern's samples.
match 这个比较过程。求解出 hit 的是 solve，不叫 matching。

**invalidation / 出局 / 出局条件**：
= a reason after which one occurrence of a pattern is over: none of its later days is bought, and it is not judged again.
这一次（如一次阶跃和它之后的那些天）从这天起作废，之后走势再好也不买。只来自用户在 pattern 定义里明说的「这样就算这次失败」，说的是形态被破坏、从此不再像这个 pattern（如收盘跌回旧平台价位）；没明说的理由一律按 setback 理解。app 里凡是一旦不满足、这一次之后各天就都不满足的写法，都等于一条 invalidation，只能用在用户明说的地方。和级（must / must_not）是两回事：级说一个特征要不要有，invalidation / setback 说不满足之后还能不能回来。
_Avoid_: exit —— 会读成卖出离场。

**setback / 暂时利空 / 当前利空**：
= a reason that rules out buying only on the days it holds; once it no longer holds, the same occurrence of the pattern can be bought again.
默认的那一种：用户的定义、negative sample 的理由、反馈的 note，没明说是 invalidation 的都按它理解。每天只按当天及以前看得到的走势重新判断，前面的 setback 不拖累后面：阶跃刚完、幅度太大，当天不买；之后站稳了，同一次阶跃照样能买。
_Avoid_: negative —— 会和 negative sample 混：setback 是一条不该买的理由，negative sample 是对某一天下的判断；利空 —— 单说会读成消息面的坏消息（新闻、财报），这里说的是走势上的。

**市场行为 / market behavior**：
= a feature whose name refers to something happening in the market that cannot be seen directly, recognized by the visible shapes it leaves on the chart.
如派发：名字说的是市场上正在发生什么，不是走势长什么样（那是普通特征，如底部平稳）。它和普通特征是同一种东西，没有开关；这个分法只影响起名、建词时怎么说。
_Avoid_: 概念 —— 已改称市场行为；平时泛泛说的「概念」（如「组这个概念」）不在此列，单说会把两者读混。

**都要有、有一种就算、辅证、反证**：
= the four roles an item can have in a feature definition: required of every kind, enough on its own, supporting but not enough on its own, weakening but not enough on its own.
特征定义里一条条目可以有的四种作用，只写用户说过的那几种。都要有：每一种样子、以后加进来的每一种都得满足的条件（派发：必须伴随下跌迹象）。有一种就算：每条一种看得见的样子，单独就够，对用户说「派发第 1 种」；某一种下面可以挂用户对怎么量它的裁决里不绑 pattern 的那一半。辅证：单独出现不算，和别的一起时让它更可信（派发：拉升涨幅过大）。反证：单独出现不能断定「不是」，但让「不是」更可信（派发：当天有稳住的迹象）。辅证、反证默认不改买点，要改由 pattern 定义说。和级（must 等）不是一回事：级说一个特征相对某个 pattern 要不要有，作用说一条条目在这个特征的定义里怎么用。
_Avoid_: 必须有 —— 已是 must 的中文别名；痕迹 —— 只说得通市场行为，普通特征的那几种是看得见的样子本身，同一段用两个名字，会话就得先判是不是市场行为。

**例图 / example**：
= a chart the user has pointed to as showing, or as not showing, one feature, used as a test of how the feature is recognized.
分两种：算的（这一种的例子，如 IXHL 2025-07-24～08-06 是派发第 1 种）和不算的（用户判过「这里不算」的，如 IZM 2024-04-16）。改定义或改 app 时拿它们当考题跑：算的该认出，不算的不该认出。和框不是一回事：框是用户在图上画出某个特征在这几天；例图是为一个特征点名的一处，可以是「不算」的，也不必画过框。
_Avoid_: 反例 —— 已是 negative sample 的避用词（会被读成所有没标的日子），这里说「不算的例图」。
