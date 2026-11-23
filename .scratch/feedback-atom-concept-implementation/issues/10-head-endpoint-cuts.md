# 行首拨两头，写出切法记录

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-10 @ worktree impl/10-head-endpoint-cuts
Blocked by: 09, 13

## Purpose

你能在行首直接说「这一头该在哪天」或「这一头 app 切对了」，存成切法记录；鼠标扫过不会误拨，没动的那一头也不会被当成你的意见。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「拨」「任何 node 的两头都能拨，不联动」「几种 node」（点事件整个一起挪、开口的那一头、`×n`）、「认可、否认、补认」里的认可、「`≠app` 小标签」；第 3 节入口（反馈行首）、「同一次形状同一 node 只存一份」的界面一半、「删反馈不删切法记录」、「有切法记录的股票算『标过』」里盲看不抽那一条；「agent 默认」D3、D4、D5；Testing Decisions 第 6 条相应各项。
- 决定票：[票 08 切法陈述在哪些地方能说](../../feedback-atom-concept/issues/08-cut-statement-scope.md)、[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **先点日期取得焦点，再滚轮或 ↑↓，一格一根 K 线，按住 Shift 加速；←/→ 不走动。** 防的是：鼠标扫过另一行的日期误滚一下，就存下一句你没说过的切法。
- **空格认可这一头（`agree`）；Backspace 回到没动；拨回 app 那天等于没动、不存。** 认可只说这一头，没动的那一头不等于认可。防的是：「没动」被当成认可；存下空的意见。
- **不联动**：相邻两段共用的边界各拨各的。防的是：自动挪会让你没碰过的那一头看着像你动过。
- **几种 node**：点事件 node 整个一起挪；一族里各段不同的那一头也能拨（第一次拨从哪个值起照 D4）；这一处有几组事件时用 `×n` 切换绑哪一组。
- **同一次形状同一 node 只一份**：界面上永远是改已有的那份；几条反馈里这个 node 的块和它相交时显示的就是它。
- **`≠app`**：拨过的那一头和 app 当前的切法不同时挂在行首，悬停写差几根；只陈述「和 app 这里显示的不一样」，不是「app 还没改好」。写的当下由前端按眼前这一版比，存后以状态接口给的事实为准（13 交付）。
- 删一条反馈时它的切法记录留着，提示一句（`annotated cut kept`）。
- 盲看抽样还没造（旧 spec 6.5 第二段）；「有切法记录的股票盲看不抽」本票只改旧 spec 的条款，抽样本身造的时候照它做。会话侧「标过」的判法在 19。

## What to build

- 行首日期的拨、认可、回到没动；点事件整个挪、开口端、`×n`。
- 拨出的、认可的存进切法记录（08 的新 kind），同一次形状同一 node 只一份；删反馈时提示。
- `≠app` 小标签：写时前端比、存后读状态接口的事实。

## Scope and exclusions

- 不做否认、补认、`none`、买点 node 的悬停、见到的段的退路（11），现象时段与两个控件（12），副图横杠与 band 上起切法记录（14）。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：没点日期就滚，日期不动；点了再滚 / ↑↓ 一格一根、Shift 一格几根（D3）；←/→ 不动；空格出 `agree`；Backspace 回到没动；拨回 app 那天后存下的切法记录里没有这一头。
- e2e：点事件 node 拨时起止一起挪；开口端可拨；`×n` 切到第二组后拨的是第二组。
- e2e：两条反馈里拨同一只股票、同一 node、相交的两段，存储里只有一份切法记录，两处块显示一致。
- e2e：删反馈后切法记录还在、出现 `annotated cut kept` 提示。
- e2e：拨过的那头与 app 不同时出 `≠app`，悬停的差几根存前存后一致（存后来自状态接口）。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:48` tag 加 `cut tag`；旧 spec 1.11「和盲看」、6.13「盲看抽样避开」、6.13「node 按钮」里拨两头的部分；说明书「反馈」一节里拨一头、`agree`、`≠app`、切法记录的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5）列进完成记录给你过目。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：拨起来顺不顺手、方向对不对；原因：存下的切法记录由测试核对，手感不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V8`：参与（各块显示同一份）；家在 08。
- `AF-V4`：参与（拨出的头是端点类别判法的输入）；家在 20。

## 完成记录

- **合回**：`impl/10-head-endpoint-cuts` 用 `--no-ff` 合进 `annotation-path2`，合并提交 b65376f。测过的代码版本 d962c03（已合进调度分支到 a7599ba）；合并后的树与测过的一样。证据在 `evidence/10/`：`test-runs.md`、两份审查报告与处理、`feedback-cuts-panel.png`。
- **做成的样子**（`path2_web_ui/`）：
  - 行首块上每一头的日期是能取得焦点的小块（`components/LinesEditor.vue`）：先点日期取得焦点，再滚轮或 ↑↓ 一格一根 K 线（往上、↑ 是往后），Shift 一格 5 根；没取得焦点时滚轮不动它；←/→ 不动、也不走动；空格认可（日期后写 `agree`），Backspace 回到没动；拨回 app 那天等于没动、不存。拨过的那一头加粗，取得焦点时黑框。
  - 点事件 node（拓扑声明 `is_point`）只有一个日子，起止一起挪、一起认可、一起回到没动。开口那一头（一族里各段这一头不同）写 `…`，第一次拨从这一处第一个买点日那一段的这一头起（D4）。这一处这个 node 有几组事件时块上多一个 `×n`，点它换绑下一组，块里的四样按那一组取（`annotate/lineHeads.ts` 的 `headBlock` 多一个可选参数 k）。
  - 拨的是切法记录（`annotated_cut`）：草稿放面板一级（`panel.cuts`），不放进块；块对着「同一只股票、同一个 app、同一个 node、和这一块相交」的那份（草稿先找，再找已存的），几条反馈、几行里这个 node 相交的块显示和改的都是同一份。存反馈时切法记录和反馈在同一批里写（`stores/annotation.ts` 的 `saveFeedback` 多一个参数 `cuts`）：新的一份此刻取编号，改已有的那份，两头都回到没动的删掉；拨了又把这个 node 从行首拿掉的不存；拨到和同一 node 上另一份相交时面板 `need` 写 `cut`、存不了（存储会整批拒收，先在面板拦下，草稿不丢）。纯函数在新模块 `annotate/headCuts.ts`。
  - `≠app`：拨过（含认可）的那一头和 app 当前的切法不同时挂在块后面，悬停写差几根（每个 hit 一项，同一天只写一次）。写的当下按眼前这一版算（`cutEnds`，照后端 `cut_check.py` 的 ends，只算 hit）；草稿和存下的那份一样时照状态接口 `cuts[].check.ends`；两边用同一个 `tagTitle` 写悬停。反馈 store 留下接口的 `cuts`（`cutChecks`），只拨不改原话时也重取（`savedSig` 加上切法记录的修改记录）。
  - 删反馈：切法记录留着；提示条 `deleted` 那一行多一句 `annotated cut kept`，悬停写几份（`lastDeletion.cutsKept`，按这条反馈行首挂的 node 对得上的记录数）。
  - 块是以前那一版取的：拨或认可的那一下（回到没动不算）先换成当前版里和它相交的那一组，切法记录带当前版的段与版本（spec 第 5 节「最后一次加进来、拨或认可时刷新」）；当前版里没有相交的组时照原样拨。
  - 对着否认、补认那种记录的块拨不动（拨只改动过的头）。
- **验收对照**（e2e 都是临时后端 + 临时标注目录，`e2e/feedback-cuts.spec.ts` 串行 5 例；单测 `tests/annotate.head-cuts.spec.ts` 17 例、`tests/stores.feedback-cuts.spec.ts` 16 例）：
  - 没点日期就滚不动；点了再滚 / ↑↓ 一格一根、Shift 一格 5 根（D3）；←/→ 不动；空格出 `agree`；Backspace 回到没动；拨回 app 那天后存下的切法记录里没有这一头：e2e 第 1 例。
  - 点事件拨时起止一起挪；开口端可拨；`×n` 切到第二组后拨的是第二组：e2e 第 4、5 例（点事件与 `×n` 用 bb_v1 的 bo——new_step 唯一的点事件 node 是买点 node today，归 11 只挂不拨，所以没拿它测），store 单测「几种 node」三例。
  - 两条反馈里拨同一只股票、同一 node、相交的两段，存储里只有一份，两处块显示一致：e2e 第 2 例、store 单测「同一次形状同一 node 只一份」。
  - 删反馈后切法记录还在、出现 `annotated cut kept`：e2e 第 3 例、store 单测「删反馈」。
  - `≠app` 悬停的差几根存前存后一致（存后来自状态接口）：e2e 第 1 例（存后 `tagTitle(cutChecks[id].ends)` 与写前一字不差，重开面板显示的也是它）。
  - 「上线时同步改」分给本票的条目：`path2_web/GLOSSARY.md:48` tag 种类加 `cut tag`（照 spec 原文）；旧 spec 新文字见下；说明书「反馈」一节见下。
  - 前端、后端单测全过（后端只有前几张票记过的 `test_serialize_tbseg` 读本机没有的 ACUT.pkl），e2e 比基线没有新增失败，本 diff 新加的行里 `docs/research` 为 0 处（改动文件里命中的只有旧 spec 原有的 12 行）：详见 `evidence/10/test-runs.md`。
- **本票自定的**（detail，错了在使用中看得出）：
  - D3 照默认：一格 1 根、Shift 5 根；一个滚轮事件挪一格（触摸板会快些）；方向：往上滚、↑ 往后（同数字框的习惯）。
  - D4 落法：开口那一头的「app 那天」取这一处范围里买点日最早的那个 hit 的那一段（`pivotSpan`；块是以前那一版取的、对不上时取见到的段的第一段）。空格认可开口那一头存的就是这个值。
  - D18 的后半句「块和它相交」落成：node 相同，且记录的用户那段或记录见到的段的外包络，和这一块见到的段的外包络相交（`sameCut`）。原值（票 08 的提示）：只照 `cutSpan` 比；改的理由：点事件拨走几根后用户那段碰不到原来那根，只按用户那段认，重开就认不回自己那份、再拨会存出第二份（存储只比用户那段，拦不住）。存储的身份规矩没动。这条别的票也在读，写成问题 Q01 请你过目（列着 19，19 已照同一条规矩写，不挡）。不用 ref 认：同一次形状里几组 bo 共用同一段基准 event 起止，按 ref 会把几组认成一份。
  - 认可由日期推出（存储不另加字段，spec 第 3 节）：块上一头是 `agree` 还是拨过，按它对着的那份记录自己见到的段判；没动的那一头写这一块自己的 app 那天。拨的时候记录的见到的段跟着被拨的那一块走（「见到的段」= 拨时那一块写的段）。所以一份记录从见到的段不同的另一块上拨过以后，另一头的日期不变，标签可能跟着变（比如另一头的日子正好等于新块的 app 那天，就成了认可）。
  - 块上两头分开写：一天的段也写成 `11-26→11-26`（改了 09 交付的「一天只写一个日子」，每一头都要能单独拨）；点事件 node 才只写一个日子。点事件按拓扑的 `is_point` 认（协议字段，不认事件类型）。
  - 「拨回 app 那天等于没动」对开口那一头指拨回 pivot 那天。
- **新上的固定文字**（D5，给你过目；英文悬停照界面文字规则放解释）：
  - 块上：`agree`（日期后面，下划线）、`×n`（如 `×3`）、`≠app`（块后面的小标签，白底黑框）；面板缺项 `need` 一行新加 `cut`（D5 没列，合成补）。
  - 提示条：`annotated cut kept`。
  - 悬停：日期 "start / end / day: the app's day here, …" "…: yours …; app …" "…: agree, the app cuts it right (…)" "…: the app cuts this end differently across the hits here; the first move starts from …"，下一行 "click a date, then wheel or ↑ / ↓ to move it one bar (Shift: 5); Space: the app cuts this end right (agree); Backspace: back to the app's day"（拨不动时 "can be moved once the app has run on this symbol"）；`×n` "n event groups of <node> here; bound to group k. Click to bind the next one"；`≠app` "differs from how the app cuts it here now (only a fact, not a verdict on the app)" 加每头一行 "end: yours …; app … (2 bars earlier)"；`cut` "<node>: a cut on a line head now overlaps another annotated cut of the same node on this symbol; only one may cover a stretch: move it back, or press Backspace on its dates"；`annotated cut kept` "the annotated cut dialed on this feedback's line heads is kept (1): an annotated cut is a record of its own, deleting the feedback does not delete it"。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（照抄）：
  - 1.11「和盲看」：「**和盲看**：共用一种记录，来源分开；你反馈过的股票、有你的切法记录的股票（11-22 加，`.scratch/feedback-atom-concept/spec.md` 第 3 节：看过 app 在这只股票上的结果，再抽就不是没挑过的图），以后盲看都不抽。」
  - 6.13「盲看抽样避开」：「**盲看抽样避开**：有反馈记录的股票、有切法记录（`annotated_cut`，不论挂没挂反馈）的股票，都不进盲看抽样（6.5；切法记录 11-22 加）。」
  - 6.13「作答面板」一行一行写那一条里块的写法改成：「每块写 node 名和这一处 app 切的起止（`MM-DD→MM-DD`，两头分开写、各能拨，点事件 node 只写一个日子，见下「拨两头」；几段的起点或终点不全相同时那一头写 `…`；这一处没有它的事件写灰字 `none`）」。
  - 6.13「node 按钮」里块的四样那一句改成：「块里的四样（见到的段、取它时的 app 版本、对应哪段基准 event 起止、见到的段从哪来）在挂上那一刻按眼前这一版取：这一处在买的 hit 里这个 node 的事件，按同一次形状（基准 event 起止相交）且事件相交连成几组，默认取含最早买点的那组；这一处没有它的事件时块上写 `none`。之后只在两处重取：用 `×n` 换组时取那一组；拨或认可一头时块是以前那一版取的，换成当前版里和它相交的那一组（当前版里没有相交的组就照原样）。」
  - 6.13 新加一条「**拨两头**」：「（2026-11-22 加，原子反馈 spec 第 2 节「拨」、第 3 节）：行首块上每一头的日期能拨。先点日期取得焦点，再滚轮或 ↑↓，一格一根 K 线（往上滚、↑ 往后），按住 Shift 一格 5 根；没取得焦点时滚轮不动它，←/→ 不走动。空格认可这一头（日期后面写 `agree`：这一头 app 切对了），Backspace 回到没动；拨回 app 那天等于没动、不存。拨过的那一头加粗，没动的那一头跟着 app 走、不算你说过什么。任何 node 的两头都能拨，不联动：相邻两段共用的边界各拨各的。块上两头分开写（一天的段也写成 `11-26→11-26`）；点事件 node（拓扑声明 `is_point`）只写一个日子，起止一起挪、一起认可。一族里各段这一头不同（开口）时那一头写 `…`，第一次拨从第一个买点日那一段的这一头起，认可存的也是它。这一处这个 node 有几组事件时块上多一个 `×n`，点它换绑下一组。拨出的、认可的存进切法记录（`annotated_cut`，见「记录」），和反馈在同一批里写：同一只股票、同一个 app、同一个 node 上，用户那段或见到的段和这一块相交的已有那份就是它，几条反馈、几行里这个 node 相交的块显示和改的都是这一份；两头都回到没动时删掉它；拨了又把这个 node 从行首拿掉的不存；拨到和同一 node 上另一份相交时面板 `need` 写 `cut`、存不了。拨过（含认可）的那一头和 app 当前的切法不同时块后面挂 `≠app`（`cut tag`），悬停写差几根（每个 hit 一项，口径同状态接口的切法核对 `path2_web/annotation/cut_check.py`）：写的当下按眼前这一版比（`path2_web_ui/src/annotate/headCuts.ts` 的 `cutEnds`），存后照状态接口给的事实；它只陈述「和 app 这里现在的切法不一样」，不判 app 对错。删反馈不删切法记录，提示条 `deleted` 那一行多一句 `annotated cut kept`。」
- **说明书**（`.scratch/annotation-path2/manual.md`）：「先认几个词」加「切法记录」一行（`path2_web/GLOSSARY.md:127`）；「反馈」一节块的写法改成两头分开写、点事件只写一个日子；新写三条：「拨一头」（先点再滚、↑↓、Shift、←/→、空格 `agree`、Backspace、拨回 app 那天不存、不联动、点事件、开口、`×n`）、切法记录（同一份、同一批存、两头回到没动就删、拿掉 node 不存、相交存不了写 `cut`、是考题不是规则）、`≠app`；块的日期在你拨或认可以前存下的块时换成眼前这一版相交的那一段；「注意」里删除可撤一条加 `annotated cut kept`。
- **改到的共享机制**：
  - `annotate/lineHeads.ts`：`headBlock` 多一个可选参数 k（第几组，缺省第一组，例子文件不变）；`overlaps` 导出。
  - `components/LinesEditor.vue`：多两个可选 prop `heads`（各块的样子）、`headOps`（拨、认可、回到没动、换组）；不给时和以前一样只显示。新 data-testid：`<tid>-head-date`（data-node、data-end、data-state、data-day）、`<tid>-head-groups`、`<tid>-head-tag`。
  - 面板状态多一个键 `cuts`；面板缺项类型 `PanelProblem`（多 `cut`）；`saveFeedback` 多参数 `cuts: CutWrite[]`；`LastDeletion.cutsKept`；反馈 store 的 `cutChecks`、`panelHeads`、`panelClash`、`dialHead` / `agreeHead` / `resetHead` / `cycleGroup`。
  - 核对过未开始的 11～18、20～23，没有哪条票面因此变假，不改票面。
- **给后续票的提示**（只是信息）：
  - 11：合回后、11 落地前，买点 node（new_step 的 `today`）在行首上拨得动，你在主目录的标注工具里拨它会存出买点 node 上的切法记录；11 要让它只挂不拨。对着否认、补认的块现在拨不动（`stores/feedback.ts` 的 `locked`），11 接上 `deny` / `add` 时改这里；退路扩进 `headBlock` 与例子文件时，`×n` 用的 `eventGroups` 是同一个。
  - 12：`to stretch` 撤回那份切法 = 把 `panel.cuts` 里那份草稿两头都清掉（已有的存时删），或从行首拿掉那个 node。
  - 14：band 上拖端头、从 band 起切法记录，复用 `annotate/headCuts.ts` 的 `dial` / `agree` / `reset` 与 `sameCut`；面板开着时要改的是同一份 `panel.cuts` 草稿。
  - 15：换掉每行的 `<textarea>` 时，行首那一段（日期、`×n`、`≠app`）在 `LinesEditor.vue` 里另成一块，不要并进编辑器。
  - 18：正样本编辑器要拨，需要一份自己的切法草稿与保存（现在的逻辑在反馈 store 里，可以抽出来共用）。
  - 19、20：块对着哪份记录照 `sameCut`（见 Q01）；「认可」= 记录的日期等于它自己见到的段的那一头（开口那一头是第一个买点日那段的值，点事件起止相同），标签随最后一次拨的那一块的见到的段变、日期不变；逐 hit 差几根以 `check.ends` 为准。
  - e2e 的 `referenceOf.py` 没传切法记录（13 的提示）：本票的 e2e 不经过它比对，没改。
- **审查**（报告与处理在 `evidence/10/review-standards.md`、`review-spec.md`）：已改：注释不写未实现的事；拨回没动不刷新块的版本；认可按记录自己见到的段判（advisor 核出：一份记录显示在见到的段不同的另一块上时，没碰过的头被说成认可，补了两例单测）；共用 `overlaps`；点事件的键收成两个小函数；改名 `setEnd` / `endIndex` / `unchangedFromBase`；去掉没人读的 `HeadView.pivot`。没改的坏味道与理由见规范轴报告末尾；词表的 `cut tag` 照 spec 原文写，界面字 `≠app` 进不进词表由你定。
- **环境**：`configs/path2_web.yaml` 端口已改回原值并取消 skip-worktree；e2e 只在临时后端 + 临时标注目录上跑，没碰 8001 / 5171，没写 `annotations/`；没有留下的后台进程。
- **验证契约**：`AF-V8` 参与（各块显示同一份：e2e 第 2 例、store 单测），家在 08；`AF-V4` 参与（拨出的头是端点类别判法的输入），家在 20。都不收口，状态保持未验证。
- **产物**：证据都在 `evidence/10/`（git 跟踪）；scratchpad 里的日志与查股票的临时脚本是临时的，不引用。
- 未安排人审：拨起来顺不顺手、方向对不对；原因：存下的切法记录由测试核对，手感不对只改界面、存下的东西不用重做

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
