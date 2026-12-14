# 原话里的引用：在定义面板里看、写、改特征定义（`def`）

Status: ready-for-agent
Progress: done
Blocked by: 03
Claimed: 2026-12-08 parallel-tickets ticket-01 @ worktree impl/01-def-in-lines-editor

本文件中所有项目内路径均相对 repo root。

## Purpose

用户在原话里引用一个短名字的特征时，当场在一个不挡原话的面板里看得到它的完整定义；想到一条更准的说法，当场就能写进定义并留下来，不管手上这条反馈最后存不存。

## Source

- spec `.scratch/def-nearby-gray-disabled/spec.md`：「三、原话里的引用：看定义、写定义、改定义」全节（用户定下的 1～5，D9～D13）；「一、定义面板」（面板本身由票 03 建）；「各票共用的执行边界」。
- 现状：见 spec「现状」前三条。保存时补建特征的规则在 `path2_web_ui/src/annotate/featureRecords.ts` 的模块说明；定义那一格是 `selection` 页与 `features` 页共用的组件。

## Inherited Direction

- 共用执行边界全部。
- **用票 03 建的那个定义面板，不另做一块。** 用户要的是列表和原话里同一种样子、能拖开、长了能滚。
- **新的和没定义的直接可写；已有定义的先点 ✎ 才能改**，规矩和 `features` 页那一格相同。✎ 这一步防的是：写反馈时顺手把一份已有定义的头一句改坏（头一句写下后意思不能改）。
- **定义的保存和这条记录的保存分开**：离开那一格就存；说法还没有特征记录时，写下定义的那一刻把特征建出来；之后取消这条记录，特征和定义都还在。理由：定义是特征自己的东西，不属于某一条反馈；用户不想因为放弃一条反馈而丢掉刚想到的特征细节。
- **只标了名字、没写定义的新说法，仍旧等这条记录保存时才建。** 防的是：试着标一下又取消，每次都留下一个空特征。所以本票不动「标了就等保存时补建」这条路，只多出「写下定义就建」这一条。
- **不做导航按钮。** 只标了名字的新说法保存前没有特征记录，按钮无处可去。
- **只有名字、没有定义的特征照旧合格**：定义格默认空着，不写不提示、不拦保存。防的是：随手写的一句被逼着配一份完整定义。
- 定义的锁不变（头一句是释义、意思不改；条目可加可删、单条不改字）。本票不改锁，也不改会话怎么读定义。

## What to build

- 原话编辑器工具行多一个 `def`（D9）。光标挨着一处引用（主动引用或自动匹配；和 `places`、`locate` 认的是同一处）时能点，点了打开定义面板，显示这处引用指的特征；再点、面板上的关闭、Esc 都能关。面板开着时照 D10 跟着光标换。
- 面板里按这处引用指的特征分三种：
  - **已有定义**：只读显示全文，带 ✎；点 ✎ 进入修改。
  - **有特征记录、还没定义**：一格可写。
  - **还没有特征记录的说法**（刚标还没存的，以及早先存下却没建上记录的主动引用）：一格可写。
- 定义格的行为照 `features` 页那一格（D12）：离开就存，和这条记录存不存无关。
  - 有特征记录的：写上或改掉它的定义。
  - 还没有记录的：这一下把特征建出来，带名字和定义（建不建照 D13）。之后这条记录保存时，补建看到已有这个特征，不再另建。
- 凡是有 `to feature` 的原话编辑器都有它（D11）。
- 文字（随本票改）：
  - `.scratch/annotation-path2/manual.md` 步骤 ⑤ 里讲 `lines` 与「标成特征」的几条，「先认几个词」表里「定义」一行若说到只能在哪写、在哪改；
  - `.scratch/annotation-path2/spec.md` 6.13 作答面板里说工具行的句子，以及说定义在哪改的句子；
  - `.scratch/feature-unification/spec.md` 里说「标一个还没有的说法，保存时建一条只有名字的特征」而因本票变得不全的句子（写了定义的当时就建）；
  - 词表 `path2_web/GLOSSARY.md` 的「引用 / mention」词条里同样的那一句，按 `GLOSSARY-MAP.md` 的规矩改；
  - `path2_web_ui/src/annotate/featureRecords.ts` 模块说明里说特征何时建的句子。

## Scope and exclusions

- 不改 `features` 页、`selection` 页那一格的行为。
- 不改定义面板的样子、拖动、滚动，不改「[」列表（都在票 03）；列表里的面板照旧只读。
- 不做按钮变灰的样式（票 02）；本票只负责 `def` 在不适用时是禁用状态并带悬停原因。
- 不动保存时补建的判据。
- 不给「写下定义建出的特征」另做撤销：要拿掉它，照现有的路（清掉定义后它落进 `empty` 段，再 `delete`）。
- 不改后端对定义的校验与会话侧的读法。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 在反馈原话里新标一个说法，点 `def`，在面板里写两行定义，点回原话：特征清单里已经多出一条同名特征，定义就是写下的两行，这时反馈还没保存。
- 接着取消这条反馈：这个特征和它的定义都还在，`features` 页上它在 `words` 段；打「[」能挑到它。
- 接着重做一遍并保存反馈：特征清单里这个名字仍只有一条（没有因为补建多出一条同名的）。
- 新标一个说法、不写定义、取消反馈：特征清单与之前一字不差。不写定义照常保存：补建的特征只有名字，行为与本票之前一致。
- 光标挨着一处引用，指的特征有记录、没定义：面板里是可写的一格；写了、离开那一格后，这个特征有了定义，反馈存不存都在。
- 光标挨着一处引用，指的特征已有定义（预置一条多行、长过面板的）：面板只读显示全文、能滚到最后一行，带 ✎；不点 ✎ 时没有可写的格。自动匹配上的引用同样。
- 点 ✎ 加一条条目、离开那一格，再取消这条反馈：这个特征的定义多了这一条。
- 在定义格里按 Esc：这次改动放弃，定义与改之前一字不差，反馈面板没有被关掉。
- 面板开着时把它拖到一边，接着在原话里打字：字进了原话，面板没动、没关。
- 面板开着时把光标挪到另一处引用旁：面板换成那个特征的定义。
- 光标没挨着任何引用且面板没开：`def` 点不了，悬停说原因。
- D13：新标的字和某个已有特征现在的名字一样：面板显示的是那个特征，写下的定义落在它上面，没有多建。
- sample 原话、pattern 定义的编辑器里同样有 `def`，各验一次「新标的说法写下定义就建出特征」。
- 新上的固定文字与悬停中英两版列进完成记录；截图（只读、点了 ✎、可写的一格各一张）进 `.scratch/def-nearby-gray-disabled/evidence/01/`。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：`def` 放的位置顺不顺手、面板默认出现在哪合不合适；原因：没有建在它上面、会要返工的步骤，日常使用就看得出。

## Comments

- 2026-12-08 发布。人审规划照 `docs/agents/review-planning.md` 写：没有 build-on point，不设人审闸；发布时已在对话里告知用户。
- 2026-12-08 同日改写（未开工）：用户定「定义显示在独立、可拖动的面板里，写与改也在面板里，已有定义的也能改」。原先的「工具行下面展开一块、已有定义的只显示」作废；加前置 03（面板由它建）。上游核对：03 没有 `未安排人审` 之外的人审，本票不是它的 build-on point（只经面板这个组件用它，面板样子错了改组件即可）。
- 2026-12-08 同日再改写（未开工）：用户定「定义的保存和记录的保存分开」。原先的「跟这条记录一起保存，取消就不留」及随它来的四条默认（草稿跟着记录、未保存标记、别处先改了不覆盖、删了引用定义随之丢）作废。
- 待决 2026-12-08（parallel-tickets，ticket-03）：见 [Q01](../questions/Q01-news-model-download.md)
- 放行 2026-12-08（parallel-tickets）：Q01 用户选照常合回、两个新闻情绪测试文件记为没跑

## 完成记录

2026-12-08 ticket-01。分支 `impl/01-def-in-lines-editor` 最后一次代码提交 `a5cd0ef`，合进调度分支后的票分支尖 `0d2acea`（全量在它上面跑），合回提交 `c44220a`（`--no-ff`）。

### 做成了什么

- **工具行的 `def`**（`path2_web_ui/src/components/LinesEditor.vue`，在 `to text` 右边）：
  - 光标挨着一处引用（主动引用或自动匹配，和 `places`、`locate` 认的是同一处）时能点。点了打开定义面板，显示这处引用指的特征。
  - 再点 `def`、面板上的 `×`、Esc 都能关。反馈、样本的 note 给了 Esc 逐层退，开着时叠一层 `def`；pattern 定义没给，光标在原话里按 Esc 由编辑器自己关。
  - 光标没挨着引用、面板也没开时点不了，悬停说原因。
  - 面板开着时光标挨到另一处引用，面板换成那一个（D10）；光标离开引用、焦点进了面板那一格，都留着上一个。
  - 换一份草稿（作答面板关旧开新）时关。
- **面板用的是票 03 建的那一块**（`DefinitionPanel.vue`），加了 `writable` 开关，由使用方给。
  - 可写时页头多 ✎（已有定义时）和 `×`。
  - 面板根上的「按下不取焦点」对写定义的那一格放开。
  - 列表里的面板照旧只读，样子、拖动、滚动没改。
  - 原话里的面板 testid 是 `<tid>-mention-def`，和列表的 `<tid>-def` 分开。
- **面板里三种**：
  - 已有定义：只读全文、能滚，带 ✎，点了才变成带着原来定义的一格；
  - 有特征记录没定义：一格可写；
  - 还没有特征记录的说法（刚标的、早先存下没建上记录的、这份草稿里选了 `new` 另起新特征的旧名）：一格可写。
  - 写着旧名的引用显示现在那个特征。
- **定义格的行为照 `features` 页那一格**：Enter 换行，离开就存（和原来一样的不存），Esc 放弃这次改动；格里的按键不往外传。
  - 作答面板的 Enter / Esc 在 window 捕获阶段截，`FeedbackPanel.vue` 对 `data-def-panel` 里的格放行，同面板外的输入框。
  - 样本、pattern 定义那两块是冒泡监听，格里停掉冒泡即可。
- **写定义就建特征**（`stores/annotation.ts` 的 `writeDefinition`，写到哪由 `annotate/featureRecords.ts` 的 `definitionTarget` 定）：
  - 有特征记录的改它的定义（同 `editDefinition`）。
  - 还没有记录的，写下的不空就建一条带名字和定义的特征，编号此刻取定，和这条记录存不存无关。
  - 保存时已有特征现在叫这个名字的，不另建，写到其中没写定义的那条上。这是给「点了 `save` 之类按下不夺焦点的按钮、面板随之卸掉、卸掉时才存定义」这条路兜底：那时补建已经建出了只有名字的那条。
  - 只标名字、不写定义的，照旧等保存时补建；保存时补建的判据没动。

### agent 默认的取值（detail）

- D9、D11 照默认。`def` 放在 `to text` 右边（三种编辑器里位置一样，`places`、`locate` 只在部分编辑器里有）。
- 面板默认位置：贴在编辑器旁边（左右取编辑器两边），上沿对齐那处引用所在的行，不盖住原话。票面「未安排人审」那一行已覆盖。
- D10 照默认，补一条：认不准指哪个特征的引用不换。
- D12 照默认，补一条：Esc 放弃后，焦点还给进那一格之前的地方（原话里的那一行），不只是失焦。
  - 原值：照 `features` 页那一格只失焦。
  - 理由：pattern 定义那一块「焦点离开就存」，焦点落空会把 pattern 定义的草稿顺手存掉。e2e 5b 原先因此失败。
- D13 照默认，补一条：名字历史里以前叫过这几个字、还在的特征不止一个，认不准时 `def` 点不了，悬停写原因。
  - 理由：D13 说「还在的特征以前叫过它就是那个已有的特征，不另建」，可这里不止一个，写给谁都是猜；保存时补建同样不建它。
  - 首尾带空白的旧主动引用永远接不上特征，同样点不了。
- 建特征时同名的已经都写了定义（另一台机器同步来的）：不改它，这次写下的不存。只在动作之后、保存之前恰好同步进来时发生，单测覆盖。

### 新上的固定文字与悬停（中英两版）

- 按钮 `def`。悬停四种：
  - `def: show the 定义 of the 特征 that the 引用 the cursor is next to points at, in a panel you can drag aside; write or edit it there (saved when you leave the box, whether or not this record is saved). While it is open, it follows the cursor to another 引用` / 「def：在一块能拖开的面板里显示光标挨着的那处引用指的特征的定义，在那里写、改（离开那一格就存，和这条记录存不存无关）。开着时光标挨到另一处引用，面板跟着换」
  - `def (on): close the panel (Esc too)` / 「def（按下）：关掉面板（Esc 也行）」
  - `def: with the cursor next to a 引用, show the 定义 of its 特征 in a panel, to read, write or edit it` / 「def：光标挨着一处引用时，在面板里显示它指的特征的定义，可看、可写、可改」
  - `def: it is unclear which 特征 these words mean (an earlier name of more than one 特征, or spaces at either end)` / 「def：认不准这几个字指的是哪个特征（以前是不止一个特征的名字，或首尾带空白）」
- 面板页头 `×`：`close the panel (Esc, or def again)` / 「关掉面板（Esc，或再点 def）」。
- 面板页头 ✎：照用 `features` 页那一句（「改定义：释义的意思不变；条目可以加或删，不改某一条的字」）。三句共用文字挪进了 `components/definitionTips.ts`，`DefinitionField.vue` 改从那里取，文字一字没变。
- 定义格：占位提示照 `features` 页（`gloss fixed · items add / delete · no reword`）。悬停是 `features` 页那一句，后接一句：
  - 有记录的：`saved when you leave this box, whether or not the record is saved; Esc drops the change` / 「离开这一格就存，和这条记录存不存无关；Esc 放弃这次改动」；
  - 还没有记录的：`no 特征 has this name yet: leaving this box with a 定义 written makes it, with this name and 定义, whether or not the record is saved; Esc drops the change` / 「还没有叫这个名字的特征：写下定义、离开这一格就建出它（带名字和定义），和这条记录存不存无关；Esc 放弃这次改动」。
- 显示栏 Esc 一格的新层：`Esc: close the panel opened by def` / 「Esc：关掉 def 打开的面板」。
- 改了的：`to feature` 的悬停补半句「(writing its 定义 in the def panel makes it at once)」/「（在 def 打开的面板里写了定义的，写下时就建）」（审查提的）。

### 改了的文档句子

- `.scratch/annotation-path2/manual.md` 步骤 ⑤：
  - 「标成特征」里补建那句；
  - 「特征名底下的线」里「去 `features` 页补定义」那句；
  - 新加一条「看、写、改定义（`def`）」；
  - ② 里 pattern 定义「存的时候建一个只有名字的」那句。
  - 「先认几个词」表的「定义」一行没说在哪写，未改。
- `.scratch/annotation-path2/spec.md`：
  - 6.13「一行一行写」里工具行加 `def` 一段；
  - 6.13「一行一行的原话」里补建那句；
  - 1.11 标成特征时补建那句。
- `.scratch/feature-unification/spec.md` 第 5 节「之后新标的随那次保存建」那句。
- `path2_web/GLOSSARY.md`「引用 / mention」词条「标一个还没有的说法，保存时就多一个只有名字的特征」那句（行号不变，109～112）。
- 代码说明：
  - `featureRecords.ts` 模块说明加「写下定义就建」一段；
  - `stores/annotation.ts` 模块说明「保存时补建」一节；
  - `escLayers.ts` 层说明；
  - `LinesEditor.vue` 的工具行说明与 testid 清单；
  - `DefinitionPanel.vue` 的说明与 testid 清单。

### 验收与测试

- **前端构建**：`npm run build`（含 `vue-tsc -b`）在 `a5cd0ef` 上通过。
- **单测**：前端 191 个文件 2767 例全过（`a5cd0ef`）。新增与改动：
  - `tests/components.lines-editor-def.spec.ts`（新，9 例）；
  - `tests/components.definition-panel.spec.ts`（可写的 7 例 + 只读无 ✎ 一例）；
  - `tests/annotate.feature-records.spec.ts`（`definitionTarget` 3 例）；
  - `tests/stores.feature-records.spec.ts`（`writeDefinition` 3 例：建、改、同名已有时写给它、都写了定义时不改）；
  - `tests/annotate.esc-layers.spec.ts`（层的先后多 `def`）；
  - `tests/components/FeedbackPanel.spec.ts`（按钮清单多 `def`）。
- **e2e**：新增 `e2e/def-in-lines-editor.spec.ts`，8 例，在 `a5cd0ef` 上全过。逐条对着票面验收：
  1. 新标的说法写两行定义（格里 Enter 不存反馈），点回原话：后端已有这个特征、定义是那两行，反馈没存；取消反馈后都在，`features` 页 `words` 段，「[」挑得到；
  2. 新标、点开不写、取消：后端特征清单一字不差；
  3. 没挨着引用时 `def` 灰、悬停写原因。
     - 自动匹配的长定义只读、滚到最后一行、带 ✎、无可写的格；
     - 挪到「缩量横盘」换成它、写了就有定义；
     - 拖开后打字，字进原话、面板不动不关；
     - ✎ 加一条；再 ✎ 按 Esc 一字不差、作答面板还开着；
     - 取消反馈后两处改动都在；
     - 亲手标的同样只读带 ✎；
  4. D13 同名「放量」写到已有的那条，没多建；
  5. 样本原话、pattern 定义各验一次写下就建，格里 Enter、Esc 不存、不丢那边的草稿；
  6. 不写定义照常保存：补建的只有名字；
  7. 重做 1 并保存：这个名字的特征仍只有一条。
- **相关 e2e 回归**（17 个文件）：在 `a0c7ced` 的代码上 64 例过、3 例没轮到，有 1 例失败。
  - 失败的是 `sample-note` 补认那一例：拖出的日期差几根，3 个进程并行时出的。单独重跑整个 `sample-note`（8 例）全过，算不稳定，和本票无关。
  - 开工前在 `51bb197` 上跑了其中 13 个文件 53 例，全过。
- **e2e 环境**：本机没有 playwright 自带的 chromium，用系统 Chrome，配一份不入库的临时配置。端口临时改成 5281 / 8091，跑完已还原、临时配置已删。全程是临时后端加临时标注目录，没碰真标注。
- **全量**：在 `0d2acea` 上跑，`complete=true`，198 个文件通过；5 个文件只剩登记过的已知失败（8 例，都是清单里原有的），没有新失败。调度分支已把 `tests/news_sentiment` 移出全量，不用再记。
- **`docs/research`**：改动文件里有命中，没有一处是本票新加的引用。
  - 新增行里两处在 `evidence/01/review-spec.md`，是审查报告引述「grep `docs/research`」这件事；
  - 两份规格里的命中都是原有的行。
- 本票没改任何 Python。

### 独立审查

两份报告：`evidence/01/review-standards.md`、`evidence/01/review-spec.md`。

修了的（`a5cd0ef`）：
- 认不准时的悬停把「首尾带空白」也写进原因；
- `to feature` 的悬停补「写了定义当场建」；
- `FeedbackPanel.onKey` 里的变量 `own` 改名 `inDefPanel`；
- `writeDefinition` 三条分支补 store 单测。

没改的坏味道与理由：
- **定义格的 fit / startEdit / 离开就存和 `DefinitionField.vue` 相近**：那一格放在两列网格里，只读显示的画线字能点（逐处退出）；面板里的只读、按下不夺焦点、写给取得焦点时的那个特征、换特征先存。共用文字已抽到 `definitionTips.ts`，行为合成一个组件要动 `features` 页、`selection` 页那一格，票面不改它们。
- **`definitionTarget` 与 `featuresOfWord` 判据相近**：后者把「认不准」和「没有」都给空，这里要分开（认不准不开、没有就建），还要认这份草稿的 `fresh`。
- **e2e 的 `waitChart`、`postOps` 和 `definition-panel.spec.ts` 相同**：各 e2e 文件本来就各写一份，没收进共用助手。
- **`define` 写成可选**：同 `places`、`locate` 的写法，副图上起切法记录的那个只写一行的编辑器不给。不给时面板只读，由单测走到。
- **`onDefWrite` 只是往下转交、`anchorDef` 与 `anchorPanel` 形状相近、`LinesEditor.vue` 变长**：面板跟随的状态就是光标所在引用的状态。

### 动了的共享机制，与未开始票的核对

- 动了的：
  - `LinesEditor.vue` 工具行多一个能禁用的按钮 `def`；新 prop `define`。
  - `DefinitionPanel.vue` 多 `writable`、`write` / `close` 两个事件，根上带 `data-def-panel`。
  - `escLayers.ts` 的 `ESC_LAYERS` 多一层 `def`，排在 `hints` 之后、`peek` 之前，显示栏 Esc 悬停随之多一种。
  - `FeedbackPanel.vue` 的 Enter / Esc 截取对定义面板里的格放行。
  - 新文件 `definitionTips.ts`。
  - `stores/annotation.ts` 的 `writeDefinition`；`featureRecords.ts` 的 `definitionTarget`。
- 核对了票 02，没有条文因此变假，未改。
  - 它的验收写的是「工具行各按钮（含 `+line`）与 `save`」原话空着时都灰。`def` 在原话空着时也是禁用的，归它的「全界面统一外观」一并变灰。
  - 打字后变黑的那句只说 `save` 与 `+line`，仍成立。

### 证据与留下的东西

- 证据在 `.scratch/def-nearby-gray-disabled/evidence/01/`：
  - 截图 `panel-readonly.png`（只读带 ✎）、`panel-edit.png`（点了 ✎）、`panel-writable.png`（可写的一格），在 `a0c7ced` 的代码上由 e2e 截出；
  - 两份审查报告。
- 写到共用位置的：`~/.cache/test-suite/` 下的跑测记录。e2e 的临时标注目录在系统临时目录里，跑完由测试删掉。
- worktree 里被忽略的只有可再生的构建产物与缓存（`dist/`、`node_modules/`、`.venv/`、`test-results/`、`*.tsbuildinfo` 等），不留。
