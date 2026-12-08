# path2_web

path2 的调试可视化工具：把分析结果投影成 JSON、再渲染成可交互的界面。这里是界面自己的词汇——事件在图上怎么摆、显示到哪一档、参数怎么试、漏检从哪查。

覆盖 `path2_web/`（FastAPI 后端）与 `path2_web_ui/`（Vue3 前端）。这一层不含任何走势语义：界面不知道 bo 和 burst 各是什么，只按 node 分轨、按 where 分列。核心词（事件 / node / hit / where）见 [path2](../path2/GLOSSARY.md)。

## Language

### 数据与流程

**扫描 / scan**：
对全宇宙股票逐只跑一遍选定的 app，把命中与统计落盘成一个结果文件。顶栏 `mode` 的第四档也叫 `scan`，是看扫描结果的那个视图：画扫描文件里的产物和扫描窗口的 K 线，左栏是扫描面板与扫描结果列表，右栏是诊断侧栏；它和 `app` 档同一套画法，区别只在来源——`app` 档是当前 pattern 的 app 在这只股票上现算。没加载扫描时 `scan` 档的图区写 `no_scan`。

**临时计算**：
用当前 yaml 参数即时重算一只选中的股票，不落盘、不进扫描结果，专给「改完参数立刻看效果」的调参循环用。

**Working Copy**：
某个 app 参数的可编辑副本；改副本的内容与让图表用不用副本，是两件独立的事。

**锚 pattern、active pattern**：
左栏列表按哪个 app 排序筛股叫锚 pattern，右侧图表当前渲染哪个 app 叫 active pattern；两者正交，点单元格只切股、不切 active pattern。两者选的都是 app，不是 pattern 本身。

### 显示深度

**显示档位 / level**：
全局的显示深度旋钮，三档从浅到深依次是 detected、qualified、in_hit。

**detected、qualified、in_hit**：
一个事件的三档可追溯深度，依次收窄——被检测出来、通过了所在 node 的全部 where、进了某一次 hit。

### 图上的几何

**主图**：
K 线蜡烛所在的图；声明为钉价格轴的点事件画在这里（如 bo 三角与它突破的那些 pk）。

**副图**：
事件区，横轴与主图对齐；主图之外的事件都在这里，纵向没有价格含义、只表示「哪根 K 线上发生了什么」。

**band**：
副图里的一条轨，一个 node 一条。

**lane**：
一条 band 内部为了不让重叠事件互相压住而分出的泳道。

**bracket**：
一次 hit 的时间跨度在图上的样子——一条带圈号的横带，圈号是它在本图内的编号；标注里 sample 的跨度也画在这条轨上，画虚线、不带圈号。

**tag**：
= a small box shown next to a thing to give one status or conclusion about it.
说的时候带上种类：`match tag`（sample 与 hit 比较的结果）、`diff tag`（sample 的 member box 与 mapping 比）、`tier tag`（框底下 app 认到哪一档）、`link tag`（相邻两段 app 连没连上）、`cut tag`（行首里拨过的那一头和 app 当前的切法不同）。
_Avoid_: 签 —— 已改称 tag；差 tag、档位 tag、两段之间的 tag —— 已改称 diff tag、tier tag、link tag。

### 面板

**拓扑面板**：
pattern 的 DAG 图，同时是 node 的控制器：点节点切显隐，双击拉这个 node 的诊断。

**诊断侧栏**：
右侧的漏斗总览与逐次命中留痕：每个 node 一行三档计数，展开看候选逐条卡在哪。

**标注侧栏 / annotation sidebar**：
`annotate`、`compare` 两档的右栏，页签 `selection`、`features`、`pattern`（`compare` 多一页 `feedback`）；`app`、`scan` 两档的右栏是诊断侧栏。能用栏边的小箭头或 `Shift+R` 收起，收着时选中、画框都不自动打开。

**漏检入口**：
回答「为什么这个事件或这条关系没命中」的几个固定查询口径——按时段查失败的 attempt、按 node 看 miss 分布、指定两个事件问它们为什么没连上。

### 标注工具

**rally、random、charts**：
= the three pages of the left-column list in the annotate, compare and app tiers, used to pick the next chart.
标注三档左栏「找图清单」的三页（`scan` 档的左栏是扫描结果列表）。`rally` 是训练段里的大涨段清单，每行带标过的 pattern 名和框数，按这一行的图窗算；`random` 是这次抽过的图，顶栏 `random` 每抽一张加一行，只留在页面里，刷新就清空；`charts` 是全部标过的股票，一只一行，写 pattern 名、正负样本数、框数，只画了框的也列。三页只列用户自己存下的东西和这次抽到的图，不出现 app 的任何结果，也不记「看过」。点一行或按 PageUp / PageDown 换图，换图不换档。

**off_pattern / 不像**：
= a blind-review answer given when the hit does not have the shape of the pattern at all.
盲看作答的三个取值之一；另两个 `pos`、`neg` 与样本的 judgment 同义（是这个 pattern、当天会买 / 像这个 pattern、当天看得出不该买）。`off_pattern` 说 app 认出的东西连样子都不对，毛病在翻译：dag 缺一样 `must`，或 where 太松；`neg` 说样子对、pattern 缺一条 `must_not`。两者指向相反的改法，所以分开。盲看随机部分里判 `off_pattern` 的张数是忠实度计数，只说明 app 有没有走样，不说明赚不赚钱。只有盲看这样答；feedback 不分 `neg` 和 `off_pattern`。
_Avoid_: 不是 —— 分不出是 `off_pattern` 还是 `neg`。

**feedback / 反馈**：
= one or more lines the user writes on the app's buy points within a date range, each optionally headed by nodes, while the whole chart is visible.
用户在图上对 app 已经买了的地方挑刺：选一个买点、一族（hits 行里起点相同、并成一串的那些 hit）或拖一段日期，写一行或几行原话，说这里买有什么不对（至少一行）；每行前面是行首，说这一行讲的是哪个 node、哪几天（都不挂表示说不清）；旧反馈是一段 note 加点出的 node。只从股票本身说问题：是 app 认得比定义松，还是定义里缺这一条，由会话对照用户的定义判断，用户不用分。只挑刺，不评 `pos`；漏检照旧放正样本。和盲看作答共用一种记录，来源记 `picked`；作答时看得见后续走势，所以不进任何比例，只给会话当线索、给每次改版当核对：反馈的那段日期里 app 还有买点，就显示朱红；同一次形状（按基准 node 认，并上用户对基准 node 的切法记录）上用户没标的日子还在买，按用户逐天说的定：`upheld`（还算）的朱红，还没下判断的浅黄、状态 `unjudged`（还没评），`cleared`（不算）的不计；都没有就是浅蓝、状态 `unmatched`（改好了）。没反馈的买点不是认可，只是还没评。一条 feedback 是一处（某只股票的一段日期）；几处 feedback 可以指向同一个 issue。
_Avoid_: review —— 已是复核的名字；pos 反馈 —— 反馈没有 `pos`，该买的日子放正样本；neg 反馈、off_pattern 反馈 —— 反馈不分这两种，它们是盲看作答的取值。

**基准 event 起止 / 基准 event 的起止**：
= the start and end dates of the reference node's events that a feedback stores when it is written; one span per distinct event among the hits buying in its range.
写反馈时，页面把当天、那段日期或那一族里在买的各个 hit 的基准 node 的 event 从哪天到哪天，去重后连同基准 node 的名字一起存进这条反馈；每个不同的起止存一段，范围跨了几次形状就几段都存。起点相同、终点差几天的两段也分开存，说的仍是同一次（new_step 里就是同一次阶跃）。用途只有一个：下一版认「同一次形状」——新一版有 hit 的基准 node 的 event，和存下的任一段、或用户对基准 node 的切法记录那一段共用至少一根 K 线，就算同一次；切法记录只在比对时并上，不写进存下的起止（见 `path2/GLOSSARY.md` 的 reference node / 基准 node）。存下后不按当前版重算，改 note、node、issue 都原样保留；只有在页面上拖边改起止时，按当时那一版重取。新建的反馈三种都必带；早先写的没带也照样能改、能存，其中整族的算基准 node 对不上，一天、一段的只按日期范围判。只影响反馈的颜色和改版报告，不进 app 的条件、门槛，也不当正样本。
_Avoid_: 形状起止 —— 「形状」没有定义，会读成整个 hit 从头到买点的起止，实际只存基准 node 那一段（new_step 里是阶跃）。

**issue / 问题**：
= one line of feedback text, with the 引用 in it, that one or more feedback share.
用户对 app 挑出的一个毛病写成的一行原话（连同里面的引用），可以挑到好几处（不同股票、不同日期范围）；各处是各自的 feedback，共享这一行的字，行首各处各管各的。改字时，或各处一起改（把同一个 issue 说得更准），或只改一处（这一处另立成新 issue）。侧栏 `feedback` 页按特征分组；一行里没有引用时，按这一行成组。一处的原话里引用了几个特征（主动引用和自动匹配都算），就同时算进几组。组头写这一组标了几处、其中几处 app 还在买；颜色按处算、不按特征分，所以一处还红着，它所在的每一组都把它算进「还在买」。会话每轮按组给处理建议。旧反馈的 issue 是整段 note 加点出的 node，照旧算一组。
_Avoid_: 理由 —— 会被读成整条反馈的 note；原因 —— 已是会话原因标签的说法（那一处为什么还红着）。

**upheld、cleared、unjudged / 还算、不算、还没评**：
= a buy day of a feedback that the user said still counts against it (upheld), no longer counts (cleared), or that is bought on the same shape and the user has not judged yet (unjudged).
反馈悬停里按天列出的三组买点日（另有 `in_range`：标的范围里在买的；`pos_sample`：见下条），`unjudged` 也是页面上反馈的状态（浅黄）；skill 和 spec 里把用户说的 `upheld`、`cleared` 合称逐天判断。只认用户亲口说的：逐天题里他选的，或两轮之间他在对话里直接说的。会话不凭自己译出的条件替他判 `cleared`，也不凭「说的是形状本身」替他判 `upheld`；他选 note 按哪个 node、哪个量来读，不等于对哪一天下了判断。说形状本身的毛病（如阶跃放量不够）、又没明说这样就算这次失败的，按 setback 理解（`path2/GLOSSARY.md`），之后的日子带不带着由他看图定。记下后不随 app 换版失效；只决定反馈的颜色和改版报告，不进 app 的条件、门槛，也不当正样本。

**pos_sample / 正样本日**：
= a buy day of a feedback, on the same shape outside the marked range, that is one of the user's own positive samples, so it no longer counts against the feedback.
反馈悬停里按天列出的又一组买点日，和 `upheld`、`cleared`、`unjudged` 并列。同一次形状上、反馈标的范围外还在买的日子，当天正好是用户放的正样本，就直接按不算处理：不算进反馈的颜色，也不出逐天题。用户明说过这天「还算」的以明说为准，归 `upheld`，改版报告里点出；正样本删了就自动恢复。反馈标的范围里那天是正样本的不归这一组，照常算在 `in_range` 里。

**review / 复核**：
= the `next` value shown while an app that passed the final check is in provisional use and waits for enough new data to be checked again.
标注工具页头「下一步」一格的取值之一，旁边写最早能复核的日期；和 tune-gates-v3 的复核阶段同名（它的三段数据叫 `training` / `final` / `review`）。复核用和最后检查同一条写死的及格线，只用最后检查之后新来的数据；过了是继续使用，没过是撤回。显示它时该做的是等，不是改结构或再送检。

**known**：
= a key on a blind-review card, pressed when the user remembers how that chart went on.
按下后这张不作答、不进比例，补抽一张随机的。盲看只藏得住后续走势，藏不住记忆，所以由用户自己说「这张我认得」；工具不记用户看过什么，这个键是唯一的出口。

**引用 / mention**：
= a place in the user's own text where a feature is named; it is in one of three states: 主动引用 (marked by hand), 自动匹配 (not marked, its words equal the current name of a feature), 退出 (turned back to plain words, so it does not count).
用户写的文字里写到一个特征的一处。主动引用：用户亲手把这几个字标成这个特征，标的字就是特征名；标一个还没有的说法，保存时就多一个只有名字的特征；没等保存就在 `def` 打开的面板里给它写了定义的，写下时就多一个带定义的特征，这条记录存不存都在。自动匹配：没标，但字和某个特征现在的名字一字不差，一处取能对上的最长名字（「持续放量」里的「放量」不另算）；全部特征都参与，不分 pattern。退出：`to text` 让这一处不算，别处同样的字照认；`all to text` 把一个特征的主动引用全部退回普通的字，并把它的自动匹配关掉（之后亲手标的照算，自动匹配能重新打开）。主动引用和自动匹配分量一样，页面上看得出区别，会话的报告里分开列；会话不自己加引用，觉得一段字面不同的话说的是某个特征，只在处理清单里说。引用只说这句话提到了它，读成什么看写在哪：feedback 原话里是这个 hit 因它失败，sample 原话里是这一处有它，pattern 定义里是这个 pattern 用到它，特征定义里是那个特征的定义写到它，框的 note 里只算提到；标的字外面的否定、程度、假设由会话读整句，并在报告里写明读成了什么。feedback 原话、sample 原话、pattern 定义里能主动引用，特征定义和框的 note 里只有自动匹配。引用不绑 node、不绑日子：feedback 原话、sample 原话里说的是哪一段由那一行的行首给，pattern 定义、特征定义、框的 note 没有行首。
_Avoid_: delete —— 说的若是 `all to text`，字还留着、特征也还在，delete 只指删掉一个空着的特征；标记 —— 单说会和盲看标记混，说主动引用；被点名的特征 —— 已改称被引用的特征；例图词条里「为一个特征点名的一处」不在此列。

**行首 / line head**：
= the part in front of one line of feedback that says which segment the line is about: zero or more nodes, and at most one 现象时段.
挂一个 node，就显示它在这一处从哪天到哪天。把一头拨到另一天，是用户对这一头的切法，存进切法记录；没拨的那一头跟着 app 走，不算用户说过什么。几处共享同一行原话时，行首各处各管各的。买点 node（new_step 是 `today`）只能挂、不能拨；「该在这几天买」放正样本。正样本的 note、盲看作答也有行首；正样本上不挂现象时段，依据在哪几天由成员框给。
_Avoid_: node 块 —— 研究里的临时说法，说「行首挂的 node」。

**现象时段 / stretch / 自由时段**：
= a date range in a line head saying that the thing the line describes happened on those days, without saying anything about how any node is cut.
像派发这种横跨阶跃和新平台的事，只挂现象时段，不硬绑 node。一行至多一段。
_Avoid_: 时段 —— 单说会和反馈拖的那段日期混。

**切法 / cut**：
= where one node's event starts and ends at one occurrence of the pattern.
app 有它的切法，用户的看法存成切法记录；annotation-round 账本里的切法题（`cut`）说的也是它。「切法不准」说的是同一次形状上 app 把这个 node 切在了别处；它和「这里根本不该有」（`deny`）、「现象在这几天」（现象时段）是三种不同的意见。

**切法记录 / annotated cut**：
= the cut the user states for one node at one occurrence of the pattern: the ends they dialed or agreed to, or that the event should not be there.
同一次形状、同一个 node 只一份，几条反馈里拨的都是这一份；从反馈的行首或副图 band 上说，买错、买对、没买到、不判的地方都能说。它是这一次形状的考题，不是规则：一个日期不推广成「以后都这样切」，一般规则仍写在原话里。删反馈不删它。不进 app 的条件，只用来核对每一版切得对不对，以及认同一次形状（见基准 event 起止）。和框不是一回事：框说一个特征在这几天，切法记录说 app 的一个 node 在这一次该从哪到哪。
_Avoid_: 切法陈述 —— 研究里的临时说法，指拨过的那一头，已并进本词条。

**agree、deny、add / 认可、否认、补认**：
= three things the user can say about a node in a line head besides dialing an end: the app cut this end right (agree), this event should not be here at all (deny), there should be one here that the app did not find (add).
都存进切法记录。认可只说这一头，没动的那一头不等于认可。否认只有一种意思：这里根本不该有；想说「不该单独算一次、该并进前一次」，去拨前一次那块的头。补认也只有一种意思：这里该有一个；只在正样本行首的 `none` 块上说（没买到的这个地方，这个 node 该在这几天），可以带日期。
_Avoid_: 确认 —— 会和确认根 / confirm_idx、确认型（`path2/GLOSSARY.md:56`、`:59`）混，new_step 里两者都落在阶跃的头上；补认陈述 —— 已简称补认。

**对照窗 / places / peek window**：
= a small read-only window over the chart that shows, one place at a time, the price charts of the other places where the same 特征 is mentioned.
拿来看「别处引用这个特征说的走势，和眼前这段像不像」。从 `places` 打开：原话编辑器里光标挨着引用时的 `places n`、提示列表里特征那一条右边的处数、侧栏 `feedback` 页特征组组头的 `places`。翻的是引用这个特征的每一条记录（所有 pattern 的反馈、盲看标记和样本）。窗里几乎全是 K 线，只列引用它的那句原话；图上只标这一处引用指的范围：那一行声明了现象时段就标它，没声明就标行首 node 写下时存的范围（比引用本身指的宽），都没有就标那条记录的日期范围。只读（盲看标记例外：它别处不显示，窗里点它上面的一处引用就逐处退出，再点恢复，原话不动），不换主图的股票、不让 app 重跑、不动写到一半的草稿；在最上层，压过作答面板。代码里叫 peek。
