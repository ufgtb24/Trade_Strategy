# 特征定义和框的 note 里的自动匹配看得见，定义里能逐处退出

Status: ready-for-agent
Progress: done
Claimed: 2026-12-07 parallel-tickets ticket-18 @ worktree impl/18-definition-and-box-note-automatch
Blocked by: 10

## Purpose

会话读一个特征的定义、读框的 note 时会把里面写到的别的特征认出来；这些处在页面上也要看得见，认错的能退，不能出现「页面上没画线、会话却算了」。

## Source

- spec `.scratch/feature-unification/spec.md`：第 2 节五种文字那张表的后两行、「特征定义不认自己」；第 4 节末「特征定义条目里自动匹配上的字可以逐处 `to text`，条目的字不动。框的 note 没有编辑器，不提供逐处退出」；第 9 节默认读法表后两行；D35；第 13 节「站上新平台的定义」「派发的定义里出现的『派发』8 处」「框的 note 里写『放量不够』」三行；「上线时同步改 · 词表」里 `path2/GLOSSARY.md` 定义词条。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **特征定义里只有自动匹配，不放主动引用；不认它自己的名字**。防的是：派发在自己定义里出现的各处全是噪声。
- **特征定义的条目写下不改字**：退出存在那段文字之外（票 02 的形状），条目的字逐字不变。
- **画线与逐处 `to text` 放在定义的只读显示上，不进编辑框**（D35）。
- **框的 note 里的引用只算提到，不进任何次数；不加引用编辑器，不提供逐处退出**。
- spec 没定框的 note 在页面上怎么让这几处看得见：执行者取最省事、不动 note 输入框的做法（例如在 note 的只读显示处画线），当作 `detail` 默认列进完成记录。
- 认哪一处只用票 01 的规则；这两种文字里的引用会话侧已在票 04 读。

## What to build

- 特征定义的只读显示：写到别的特征的名字按自动匹配画线，自己的名字不画；一处可以 `to text`，退掉的换成退出的线型、能恢复。
- 框的 note：对上的特征名看得见，没有退出的入口。
- 文字（随本票改）：`path2/GLOSSARY.md` 定义词条照定稿加那一句；`.scratch/annotation-path2/manual.md` 里说特征定义显示的地方补一句。

## Scope and exclusions

- 不改特征定义的编辑、锁与写入规则；不改会话代写特征定义的脚本。
- 不做特征之间的组成关系、上下位关系（spec Out of Scope）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 「站上新平台」的定义里写到「稳定」两处（照 spec 第 13 节那一行预置）：两处都画线；对其中一处 `to text` 后这一处是退出、另一处照认，定义条目的字逐字不变，后端没有拒收；点它恢复。
- 一个特征的定义里多次写到自己的名字：一处都不画线。
- 定义的编辑框里不画线、没有 `to text`。
- 框的 note 里写「放量不够」（预置特征「放量」）：这一处看得见是提到了「放量」；没有退出的入口；会话摘要里它只列出、不进任何次数（票 04 的输出核一遍）。
- 在现有标注的拷贝上，特征定义里自动匹配的处数和票 10 完成记录里 `FU-V5` 数出的那一项一致。
- 共用例句表两边照样逐处相同。
- 词条照定稿改了；框的 note 的做法、新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：定义里的画线看不看得清、框的 note 的做法合不合意；原因：存下的东西由测试核对，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V5`：家是票 10；本票让特征定义里那一项在页面上看得见。

## 完成记录

2026-12-07 ticket-18。合回：`af2476568212085702f45c9af59b7882266a844b`（分支 `impl/18-definition-and-box-note-automatch`）。

- 全量、构建在 `59767fe` 上跑。
- 之后只改了两类：`.scratch` 下的说明书与证据；`annotate.feature-rename.spec.ts` 加了一条单测，按规则只重跑那个文件，16 条全过。

证据在 `evidence/18/`：
- 截图：
  - `definition-exit.png`：`features` 页「站上新平台」一块。第一处「稳定」退出（字中间一道黑横线），第二处照认（没定义，虚线）。
  - `box-note-marks.png`：选中框的 selection 页。note 输入框下面一行，「放量」画线（有定义，实线）。
  - 两张都出自审查修正前那一版（`d8226a5` 的 e2e）。审查只改了悬停的字和一处类型，画面没变。
- FU-V5 页面复核：`fu_v5_page_count.spec.ts`、`fu_v5_backend_places.py`；结果 `fu_v5_page.json`、`fu_v5_compare.json`。
- 测试运行记录：`test-runs.md`。
- 两份审查报告：`review-standards.md`、`review-spec.md`。

**合回后真标注上看得到的样子**（2026-12-07 用 `read_annotations` 只读重数）

真标注现在有 7 个特征，用户还没在新版里保存过，所以那 9 条只有名字的特征还没补建：
- 补建之前（新版第一次保存前）：特征定义里只有「放量」那 4 处画线——派发 1、平台交界放量 1、触底放量 2。
- 第一次保存补建之后：9 处画线。
  - 稳定 2：站上新平台的定义；
  - 持续阴跌 2、回吐比例太大 1：派发的定义；
  - 放量 4：同上。
- 框的 note 里今天 0 处，不会出现画线那一行。

**看得到的做法**
- 特征定义的只读显示：`features` 页每个特征一块、selection 页选中框的那一行，两处是同一个组件。
  - 定义里写到别的特征的名字，字底下一道黑线：那个特征有定义的是实线，没写定义的是虚线。
  - 它自己的名字不画，同名的几条里有一条是它自己时也不画。
  - 认法照票 01 的规则：`annotate/mentions.ts`，和会话同一条。
- 逐处 `to text`：点画线的字，这一处退出，字中间一道黑横线，别处同样的字照认。
  - 只多存特征上的 `definition_exits`（票 02 的形状，按行认），定义的字逐字不变。
  - 点退出的字恢复；清单空了，存下的特征不再带这个键。
  - 每点一下存一批，可以再点回来。
- 改定义的格（✎ 打开的那一格、空着时的那一格）照旧：不画线，没有 `to text`。
- 框的 note：输入框照旧（离开或回车存）。
  - 存下的 note 里有和特征名一样的字时，输入框下面另显示一行这句 note，那几个字画线（实线、虚线同上）。
  - 这一行只读，点了不写任何东西，没有退出的入口。
  - 没有对上的字时不出这一行。

**验收逐条**（都在临时后端加临时标注目录上；e2e 是 `e2e/feature-definition-mentions.spec.ts`，会话那一头用 `e2e/featureDigestOf.py` 打印会话摘要「按特征分组」一节）
- 站上新平台的定义写到「稳定」两处：
  - 两处都画线；
  - 点第一处后这一处是退出、第二处照认；
  - 存下的定义逐字不变，只多 `definition_exits: [{line, line_nth: 0, text: '稳定', nth: 0}]`，后端没拒收；
  - 刷新后照旧；会话那一头稳定一组的自动匹配从 2 处变 1 处；
  - 点它恢复后存下的不带这个键，会话那一头回到 2 处。
  - 见 e2e 第 1、2 条；单测在 `annotate.text-mentions.spec.ts`、`components.definition-field.spec.ts`。
- 一个特征的定义里多次写到自己的名字，一处都不画线：派发的定义写了 4 次派发，只画了「放量」；会话那一头派发不成组。见 e2e 第 1 条与单测。
- 定义的编辑框里不画线、没有 `to text`：见 e2e 第 3 条与单测。这里只指特征定义的格；pattern 页的 definition 是票 17 的原话编辑器，照旧画线。
- 框的 note 写「放量不够」（预置特征「放量」）：
  - 下面一行里「放量」画线；
  - 点它不新增批次；
  - 会话摘要放量一组列出「框的 note b-e2e-86（CRNC …） 第 1 行「放量」：「放量不够」」，三种次数都是 0；
  - 票 04 的输出核过。
  - 见 e2e 第 4 条、单测 `components.box-note-marks.spec.ts`。
- FU-V5 特征定义那一项：
  - 做法：真标注拷到会话暂存区，325 个批次文件，指纹见 `test-runs.md`。在拷贝上先走一次页面保存（补建 9 条只有名字的特征，同票 10 的 FU-V3），再从 `features` 页的画线里逐处读出。
  - 结果：9 处（稳定 2、放量 4、持续阴跌 2、回吐比例太大 1），和会话口径（`by_feature`）逐处相同（主人、行、位置、字、特征），和票 10 记录的那一项一致。
  - 拷贝用完已删。
- 共用例句表两边照样逐处相同：本票没改认法和它的输入，全量里 pytest 与 vitest 两边的例句表测试都过。
- 词条：`path2/GLOSSARY.md` 定义词条照定稿在「另列例图；」之后加了那一句，在行内加，行号不挪。
- 构建：`npm run build`（含类型检查）通过。
- 单测：相关单测全过。
- e2e：相关 11 个文件 38 条全过；审查修正后碰到的 4 个文件 18 条全过。没跑的两处同票 10、11、14～17：`columns.spec.ts` 直连 8001 那一条、`shift-pair-feedback.spec.ts`，都不经过本票改的代码。
- 全量：只剩登记过的已知失败。
- 改动文件里 grep `docs/research`：只命中两份审查报告里「grep `docs/research` 为空」这句核对说明本身。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：没有新加的。框的 note 下那一行没有字段名，只是存下的 note 本身（用户的字，浅灰底）。
- 定义里画线的字（`ann-feat`，`data-testid` 为 `definition-feature`）：`to text: these words equal the name of the 特征 <名字> (自动匹配), so this 定义 counts as writing about it. Click to take this one place out: it no longer counts here, and the words of the 定义 stay as they are; the same words elsewhere still count. Click again to bring it back` / `to text：这几个字和特征「<名字>」的名字一样（自动匹配），算这条定义写到了它。点一下让这一处退出、不算，定义的字一个不动；别处同样的字照算。再点恢复`
- 定义里退出的字（`definition-exit`）：`taken out here: these words do not count as the 特征 here (the same words elsewhere still count); the words of the 定义 stay as they are. Click to bring them back` / `在这一处退出了：这几个字在这里不算那个特征（别处同样的字照算），定义的字一个不动。点一下恢复`
- 框的 note 下那一行（`box-note-marks`）：`the saved note again, with the words equal to a 特征名 underlined (自动匹配): a box note only mentions them, they are not counted anywhere, and they cannot be taken out one place at a time here` / `再显示一遍存下的 note，和特征名一样的字画了线（自动匹配）：框的 note 只算提到了它们，不进任何次数，这里也不能逐处退出`
- 那一行里画线的字（`box-note-feature`）：`these words equal the name of the 特征 <名字> (自动匹配); in a box note they only count as mentioning it, not in any count, and cannot be taken out here` / `这几个字和特征「<名字>」的名字一样（自动匹配）；框的 note 里只算提到了它，不进任何次数，这里也不能退出`
- 代码里新加的名字：
  - 纯函数模块 `annotate/textMentions.ts`：`definitionSegs`、`boxNoteSegs`、`definitionExitsToggled`、`TextSeg`；
  - `annotate/exits.ts` 的 `exitsToggled`；
  - store 动作 `toggleDefinitionExit`；
  - 共用样式 `ann-feat`（`is-def` / `is-nodef`）、`ann-exit`、`ann-click`；
  - testid `definition-feature`、`definition-exit`、`box-note-marks`、`box-note-feature`；
  - e2e 辅助脚本 `e2e/featureDigestOf.py`。

**本票自己定的（detail）**
- 逐处 `to text` 的入口：在只读显示上直接点字，点画线的字退出、点退出的字恢复，不另放 `to text` 按钮；悬停以 `to text` 开头，和原话编辑器是同一个动作名。
  - 理由：只读显示没有光标，点字不和打字抢，同票 09 对照窗里盲看标记的做法。
  - D8 原文「点它能恢复成退出前的状态」照做。
- 框的 note 的做法（票面交给执行者）：输入框不动，存下的 note 有对上的字时在下面另显示一行画线的 note。
  - 没有在输入框上叠画线层：单行输入框字多了会横向滚、值只在离开时提交，线会和字错开。
  - 代价：这一句 note 在页面上出现两次。
  - 这一行跟的是存下的 note，打字时不跟着变，离开后才变。
- 认引用用的特征清单就是标注状态里的特征（同原话编辑器的提示池），保存前还没补建的说法不画，同会话。
- 定义里的引用不进对照窗、作答面板的 `places n`、侧栏特征组、提示列表的 `words×n`，回票 14 留给 18 的那句：
  - 那几样数的是原话里的「这一处」，特征定义没有日子、没有行首；
  - 定义里的引用不进任何次数（spec 第 9 节），会话摘要「按特征分组」里照列；
  - 框的 note 同样不进。
  - 所以只在别的特征的定义、框的 note 里被引用的特征，侧栏没有它那一组。
- 说明书多写了一条「框的 `note`」（② 画框，属性那条之后）。审查 spec 轴说它不在分给本票的条目里；它说的是本票新上的那一行，文档要反映现在的样子，所以留着，新文字见下。

**限制**
1. 旧写法的特征定义第一次改成四段写法时，条目的字变了，挂在上面的退出对不上，读时跳过，那处又会被认上（票 02 已记）。改成四段之后有「条目不改字」的锁，不会再出。对不上的项留在清单里，不报错。
2. 起名、加属性时提示里的释义一行和悬停里的定义原文不画线（只有字，没地方点）；完整的定义在 `features` 页与 selection 页的那一行上画。
3. 会话只读这个 pattern 的样本收的框的 note；页面对任何框的 note 都画。页面画的是会话会读的超集，框的 note 不进任何次数，不影响判断。
4. 在只读显示上拖选一段想复制时，如果起止都落在同一个画线的字上，松手也算点了一下，会退出这一处；再点一下恢复。

**改了的现行文字**
- `path2/GLOSSARY.md` 定义词条，「另列例图；」之后加：「定义里写到别的特征的名字，按自动匹配算引用了它（见 `path2_web/GLOSSARY.md` 的引用），不认它自己的名字，定义里不放主动引用；」。别的字不动，词头仍是 55 个，行数不变。
- `.scratch/annotation-path2/manual.md`：
  - ② 画框「起名」一条，「定义就显示在那一行。」之后加：「定义里写到别的特征的名字，字底下画一道线（自动匹配，算这条定义写到了它；那个特征有定义的实线、没写定义的虚线；它自己的名字不画）；`features` 页上的定义也一样。画线的说的不是那个特征时，点那几个字就在这一处退出（`to text`：字中间一道黑横线，定义的字一个不动，别处同样的字照算），再点恢复；点 ✎ 改定义的那一格里不画线。」
  - ② 画框「属性」一条之后新加一条：「框的 `note`：写还画不出来的观察。存下的 note 里写到特征名的，输入框下面另显示一行这句 note，那几个字画线（自动匹配）：框的 note 只算提到了它，不进任何次数，这里也不能逐处退出。」
  - 「六」的「升级次序」：退出那一项后加「（特征定义里点画线的字留下的也算）」；「开关会被悄悄打开」后加「，定义里退掉的那几处也会被悄悄认回来」；末句「再开始点 `to text`」后加「（含特征定义里点画线的字）」。

**审查**（两份报告在 `evidence/18/`）
- Standards 轴，已改：
  - 框的 note 那一行悬停英文版写成词表第一名称 `a 特征名`；
  - `exitsToggled` 补 `items` 参数说明；
  - 点的种类从任意字串收成 `text | atom | auto_matched | exit`，点普通字不改清单，补了单测。
- Standards 轴，坏味道没改，各一句理由：
  - `textSegs` 与对照窗的 `peekLineSegs` 循环相似：后者按行切、认主动引用、带名字历史和接没接上，并进来要改票 09、14 的对照窗那条路，超出本票。
  - 画线、退出的样式成了第三份：原话编辑器、对照窗的是各自组件里的作用域样式，原话编辑器里还有原子里套特征名的特殊画法；本票的放进共用样式表，没去合并别人的。
  - `definitionExitsToggled`、`blindExitsToggled` 只剩一行转调：它们是各自那段文字（定义、各行连起来的 note）的取法，调用处不用知道对的是哪段字。
  - store 两个入口不对称：`toggleDefinitionExit` 在保存的那一刻按最新状态算，盲看标记那个沿用票 09 的形状，没动。
  - `featureDigestOf.py` 调私有的 `_digest_features`：公开入口 `round_digest` 要先有轮次文件，e2e 里没有，脚本说明里写明了。
  - note 再显示一遍：见「本票自己定的」。
- Spec 轴：
  - (a) 截图、完成记录：已补，截图在 `evidence/18/`。
  - (b) 说明书「框的 `note`」：留着，理由见「本票自己定的」。
  - (c) 提示里的释义不画线：见「限制」第 2 条。

**改了的共享机制，核过的未开始票**
- `annotate/exits.ts` 新增 `exitsToggled`；对照窗的 `blindExitsToggled` 改成调它，行为不变，对照窗的 e2e 重跑全过。
- 新模块 `annotate/textMentions.ts`。
- store 新增动作 `toggleDefinitionExit`。
- `components/annotationPanel.css` 新增共用样式 `ann-feat`、`ann-exit`、`ann-click`。
- `definition_exits` 从本票起才会由页面写出。已经在读它的几处核过：
  - 改名计数 `featureRename`：传了定义的退出和主人，补了单测；
  - `featureValue`：改名、改定义、合并拆回都原样带着；
  - 后端 `text_marks`、`changes.py` 报退出的增删；
  - 会话代写特征定义的脚本原样带着（票 02）。
- 核了票 19：
  - 本票没有新的界面固定文字；悬停新句子见上，供它的 D10 汇总。
  - 说明书里定义画线在 ② 画框「起名」一条，框的 note 在「属性」之后。
  - 条文都不用改。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`。本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。
- 真标注只经 `read_annotations` 只读重数一次，又拷到会话暂存区做 FU-V5 的页面复核，拷贝已删。
- e2e 都用临时后端加临时标注目录。
- 跑 e2e 的临时 playwright 配置（系统 Chrome、端口 5318）没入库，已删。

**未安排人审：**
- 定义里的画线和退出看不看得清（`evidence/18/definition-exit.png`）。
- 在定义上直接点字退出、再点恢复顺不顺手（没有单独的 `to text` 按钮）。
- 框的 note 在输入框下另显示一行画线的做法合不合意（`evidence/18/box-note-marks.png`）。
- 原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 2026-12-07（parallel-tickets，ticket-17）：票 17 合回后，pattern 页的 definition 是原话编辑器（自动匹配画线、能 `to text`）；本票验收里「定义的编辑框里不画线、没有 `to text`」只指特征定义的编辑框。
