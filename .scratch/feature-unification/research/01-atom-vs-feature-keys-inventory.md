# 哪些地方按原子的字认、哪些按特征编号认：清单

票：[01-atom-vs-feature-keys-inventory](../issues/01-atom-vs-feature-keys-inventory.md)。核对时的提交：`f3507bc`（分支 `annotation-path2`，工作区干净），行号都以它为准。标注状态读于 2026-12-06。

## 先说人话

**查了什么。** 把标注页面、后端、会话用的 annotation-round skill 和 app 的账本逐处打开，看每一处在认「这是同一样东西」时手里拿的是什么：是原子那几个字本身，是特征的编号，是特征名字的字面，还是别的（位置、记录编号、共享标识）。每一行都打开文件看过那几行代码或那一节规则。

**说明什么。**

- 原子和特征现在是两套互不相通的认法。原子从头到尾只靠它的字：存的时候存字，侧栏分组、对照窗、定位、改字、提示列表、会话摘要的分组、处理清单的覆盖写法、账本的「出自原子」，键全是那几个字，没有任何一处给原子编号。
- 特征凡是和框有关的地方一律按编号认：框、框上的属性、合并、特征页、pattern 页的计数、mapping 里对到哪个 node、账本的「引特征条目」。改特征名对这些都没有影响。
- 特征出现在原话里时，没有任何东西被存下来。页面画线和会话的「被点名的特征」都是每次现从文字里按名字一字不差地找出来的，前后端是同一条规则各写了一遍。
- 会话侧按原子的字认的那几种记法（账本里记「这条条件出自哪个原子」、处理清单里一次覆盖一个原子的全部出现处、升级时拿原子当组名）**到今天一条都还没写进过账本、清单和报告**：账本 0 条，三轮的清单和报告里 0 处。
- 眼下存着原子的字的地方有三处：用户的标注；浏览器本地记的侧栏收起状态；旧反馈换成新写法那一次留下的对照表文件（账本里有一句话指着它的路径，没找到读它内容的代码）。

**不说明什么。**

- 不说明统一后该怎么改。最后一列只分「这一处的键会不会被碰到」，换成什么、谁来换，是票 05、票 04 的事。
- 没查测试文件（`tests/`、`*.test.ts`、`*.spec.ts`）：它们跟着被测的代码走，但有多少处要改没有数。
- 没查两份词表、各份 spec 和 manual 里的条文（归票 06 和合成 spec 时处理）。
- 没查 `BreakoutStrategy/`、`path2/`（里面的 `path2/atoms/` 是公共 detector 目录，和这里的「原子」同名不同物）。
- 现有原子各算什么、自动匹配会多认多少，是票 02 的事，这里只带出顺手看到的几个数。

## 口径

- **一行**：一处用途（做同一件事、拿同一种键的几个函数并成一行；规则文件是一节或相邻几节）。所以行数不是函数的个数，一行里少则一个函数、多则八九个。只是把上游算好的键原样往下传、自己不比较的组件，并进用它的那一行。
- **键**四种：`原子的字`、`特征编号`（`w-<机器>-<n>`）、`特征名字面`（名字一字不差地比或找）、`其他`（括号里写明）。一行可以有两种。
- **最后一列**四种取值：
  - `键受影响`：这一处的逻辑拿原子的字做相等比较、分组、查找或存储。统一后这个键留不留、换成什么，取决于票 05（存下的原子怎么接到特征上）。
  - `认法受影响`：这一处靠特征名字面认出特征。统一后这条认法留不留、认什么，取决于票 04（会话把什么当成点了一个特征）。
  - `键不动`：已经按特征编号，或键和原子无关。
  - `只改说法`：键不涉及，只有注释、界面固定文字、文档措辞里写着「原子」。

## 一共多少行

清单 125 行（由 `scripts/01-count-rows.sh` 从下面各表数出，原始输出在 `scripts/01-count-rows.out.txt`）。一行是一处用途，不是一个函数：125 行里引了 398 个带行号的位置（`scripts/01-check-cites.py` 逐个对回了源文件：193 个带名字的核了那一行确有这个名字，205 个只写行号的核了行存在）。

| 表 | 行数 | 其中「键受影响」 |
|---|---|---|
| 1.1 页面，和原子有关（PA） | 30 | 28 |
| 1.2 页面，和特征有关（PF） | 17 | 0 |
| 1.3 后端（B） | 28 | 13 |
| 2 存储形状（S） | 12 | 5 |
| 3.1 会话侧脚本（C） | 17 | 10 |
| 3.2 会话侧规则（R） | 21 | 11 |

按键数（一行有两种键的，两边都算）：含「原子的字」62 行，含「特征编号」56 行，含「特征名字面」24 行，含「其他」33 行，没有键、只有说法 2 行。其中原子的键和特征的键同在一行的有 11 行。

按最后一列数（一行写了两种的，两边都算，所以四个数加起来是 126）：键受影响 67 行，认法受影响 15 行，键不动 39 行，只改说法 5 行。

## 1. 页面与后端

### 1.1 页面：和原子有关的（路径相对 `path2_web_ui/src/`）

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| PA-01 | `annotate/atomText.ts:55` `bodyOf`、`:74` `fromBody` | 其他（行内位置区间）↔ 原子的字 | 编辑时原子是一行字里的一段位置；存盘那一刻切出那几个字写成 `{atom: 字}`，打开时反过来 | 键受影响 |
| PA-02 | `annotate/atomText.ts:108`～`:248`（`findEdit`、`applyEdit`、`snapCaret`、`snapSelection`、`markAtom`、`canMark`、`atomAt`、`unmarkAtom`）、`:289` `splitByNewlines` | 其他（行内位置区间） | 打字、删字、光标吸到原子边上、把选中的字标成原子、取消标记；不认原子是谁 | 键受影响（还有没有「标一段字」这个动作） |
| PA-03 | `annotate/atomText.ts:86` `sameBody` | 原子的字 | 两段原话是否一样：逐段比字和是不是原子。共享的一行、撤销都靠它 | 键受影响 |
| PA-04 | `annotate/atomText.ts:253` `bodyHasAtom` | 原子的字 | 一行里有没有字为某某的原子（`x.atom === atom`）。对照窗、定位、改字、退回文字都从它找各处 | 键受影响 |
| PA-05 | `annotate/atomText.ts:261` `bodyWithoutAtom`、`:278` `bodyRenamed` | 原子的字 | 把字为某某的原子退回普通文字，或换成另一串字；新字已是另一个原子的字时两个从此是同一个 | 键受影响 |
| PA-06 | `annotate/draftLines.ts:49` `DraftLine.atoms`、`:70` `withText`、`:84` `fromStored`、`:174` `splitLine`、`:187` `mergeUp`、`:200` `setText`、`:214` `storedLine` | 其他（行内位置区间） | 草稿行带着原子的位置区间；拆行、并行时平移；读入用 `fromBody`、存出用 `bodyOf` | 键受影响 |
| PA-07 | `annotate/editHistory.ts:27` `RowSnap.atoms`、`:42` `captureRows`、`:113` `restoreRows` | 其他（行内位置区间） | 编辑器撤销的快照里带原子的位置区间 | 键受影响 |
| PA-08 | `annotate/hints.ts:143` `buildHintPool` 的原子部分（`:150`～`:155`） | 原子的字 | 提示列表的原子候选：全部记录里的原子按字去重（`Map` 的键是字，候选键 `atom:<字>`），跨股票、跨 pattern，盲看和正样本也算 | 键受影响 |
| PA-09 | `annotate/hints.ts:274` `nodeHints` | 原子的字 + 其他（node 名） | 一行挂着 node、话还空着时，列这些 node 名下用过的原子 | 键受影响 |
| PA-10 | `annotate/hints.ts:288` `typedHints`、`:309` `triggerHints` | 原子的字 + 特征名字面 | 敲字或打触发字时，原子和特征两种候选都按「字里含着正在打的那一段」筛；`:296` 名字和这一段全等的特征不列 | 键受影响 |
| PA-11 | `annotate/hints.ts:157`～`:163`、`:178`～`:192`（整行候选）、`:134` `bodyKey` | 其他（共享标识，或记录编号 + 行号）+ 原子的字 | 整行候选按共享标识认；原话一字不差的几条只留一条，比的是整段原话（连同原子的字） | 键受影响 |
| PA-12 | `components/LinesEditor.vue:1026` `pickHint` | 原子的字 / 特征名字面 | 挑原子：插入它的字并标成原子（`:1046`）；挑特征：只插入名字，是普通文字，不留任何标记；挑整行转 `stores/lineDraft.ts:248` `pickLine` | 键受影响 |
| PA-13 | `components/LinesEditor.vue:540` `segmentsOf`（模板 `:72`～`:82`） | 其他（位置）+ 特征名字面 | 高亮层：原子画灰底（按位置），特征名画线（按 `featureMarks`，原子里的字也画） | 键受影响；认法受影响 |
| PA-14 | `components/LinesEditor.vue:683` `curAtom`、`:691` `placesN`、`:694` `locatable`、`:696` `locateCur`、`:698` `openPlacesCur` | 原子的字 | 光标挨着的那个原子取它的字；`places n` 的处数按字在提示候选里找（`a.text === curAtom`）；`locate`、`places` 把字传出去 | 键受影响 |
| PA-15 | `components/LinesEditor.vue:876` `dropAtom`、`:888` `mark`、`:907` `unmark`（按钮 `to atom`、`to text`，`:129`、`:131`） | 其他（行内位置区间） | 在一行里把选中的字标成原子，或把光标挨着的原子退回文字（只这一处） | 键受影响（同 PA-02） |
| PA-16 | `components/LinesEditor.vue:933` `hintCols` | 其他（候选的种类） | 打触发字时列表分两列：左 `atoms`、右 `features` | 只改说法（排法是 agent 默认） |
| PA-17 | `annotate/feedback.ts:521` `groupsOf`、`:534` `feedbackGroups`、`:551` `sortFeedbackGroups`、`:562` `groupCount` | 原子的字 + 其他（共享标识，或反馈编号 + 行号；旧形状是 issue 值） | 侧栏 `feedback` 页的分组：每个原子一组，组键 `atom:<字>`；没有原子的一行自成一组；一处有几个原子就同时在几组。和后端 `heads.group_places`（B-09）是同一个分法各写一遍 | 键受影响 |
| PA-18 | `components/FeedbackPage.vue:222` `groups`、模板 `:24`～`:58`（`v-for` 的 key、`data-key`、`renaming`、`confirming` 都是组键） | 原子的字（经组键） | 侧栏各组的显示与组头按钮 `places`、`rename`、`all to text`（只有原子组才有，`:51`～`:58`） | 键受影响 |
| PA-19 | `components/FeedbackPage.vue:225` `isCollapsed`、`:32` 点三角；`stores/itemCollapse.ts:54` `isCollapsed`、`:60` `toggle` | 原子的字（经组键）+ 其他（pattern 名作范围） | 侧栏各组的收起与展开，记在浏览器 localStorage（`path2_web_ui.itemCollapse.v1`）。原子改了字就是新的一组（`itemCollapse.ts:10`） | 键受影响 |
| PA-20 | `components/FeedbackPage.vue:293` `placesOf`、`:302` `toText`、`:329` `mergeN`、`:336` `rename` | 原子的字 | 组头的 `all to text`、`rename`：把组的字（`g.text`）传给写操作；`mergeN` 拿 `atom:<新字>` 和组键比，看是不是并进了另一个原子 | 键受影响 |
| PA-21 | `annotate/atomToText.ts:50` `atomPlaces` | 原子的字 | 一个原子用在哪几处，分四类数（这一组、样本、别的 pattern、盲看） | 键受影响 |
| PA-22 | `annotate/atomToText.ts:82` `toTextRecord`、`:108` `renameRecord`、`:154` `toTextOps`、`:160` `renameOps`、`:164` `changeOps`、`:100` `validRename` | 原子的字 | 一个原子在所有能改的地方（用户自己挑的反馈不分 pattern、样本）一起退回文字或一起改字；盲看标记不动 | 键受影响 |
| PA-23 | `annotate/atomToText.ts:177` `undoToTextOps` | 其他（记录编号 + 行号；共享标识）+ 原子的字 | 撤销上一次退回或改字：按记录编号和行号找回，那一行原话还和改后一样才换回 | 键受影响 |
| PA-24 | `stores/annotation.ts:866` `atomToText`、`:879` `atomRename`；`components/AnnotationNotices.vue:48`～`:54`（提示条显示原子的字、新字、处数） | 原子的字 | 上面两种写操作在 store 里的入口，和做完后的那条可撤提示 | 键受影响 |
| PA-25 | `annotate/atomPeek.ts:75` `usesAtom`、`:85` `peekPlaces`、`:98` `atomLineNos`、`:103` `peekMarks` | 原子的字 | 对照窗：找出用到这个原子的各处、含它的是哪几行、图上标哪几天 | 键受影响 |
| PA-26 | `stores/atomPeek.ts:27`（`atom` 存的是字；`:49` `open(a)`）；`components/AtomPeek.vue:3`、`:6`、`:27`、`:120`、`:122` | 原子的字 + 其他（各处的记录编号） | 对照窗开着的是哪个原子、翻到第几处；窗头显示原子的字 | 键受影响 |
| PA-27 | `stores/atomLocate.ts:18` `atomGroupKey`、`:28` `canLocate`、`:33` `locate`；`components/FeedbackPage.vue:369`～`:371`（取走请求、展开、滚到） | 原子的字 | 反馈面板的 `locate`：去侧栏里 `atom:<字>` 那一组；有没有组看当前 pattern 里用户自己挑的反馈用没用这个字 | 键受影响 |
| PA-28 | `components/FeedbackPanel.vue:225` `openPlaces`、`:228` `locate`；`components/SamplePanel.vue:206` `openPlaces` | 原子的字 | 两个面板把编辑器传来的原子的字转给对照窗、定位 | 键受影响 |
| PA-29 | `annotate/sharedLines.ts:63` `planLineShares`；`stores/lineDraft.ts:248` `pickLine` | 其他（共享标识；挑来的那一处的记录编号 + 行号）+ 原子的字 | 整行挑选与共享的一行：连着哪个共享看共享标识；要不要问「各处一起改」看这一行的原话（连同原子）和别处还一不一样 | 键受影响（共享标识不动，比原话那一步会碰到） |
| PA-30 | `components/LinesEditor.vue:347`、`:351`、`:1008` 等悬停说明；`components/FeedbackPage.vue:245`～`:253` 等；`components/AtomPeek.vue`、`components/AnnotationNotices.vue`、`components/FeedbackPanel.vue`、`components/SamplePanel.vue` 里的悬停说明；按钮字 `to atom`、列头 `atoms`、组头标记 `atom` | 无 | 界面固定文字和悬停说明里写「原子」「atom」的地方（按行数粗数：LinesEditor 约 21 行、FeedbackPage 约 20 行、AtomPeek 约 7 行、AnnotationNotices 约 6 行、FeedbackPanel 约 4 行、SamplePanel 约 2 行） | 只改说法 |

### 1.2 页面：和特征有关的（路径相对 `path2_web_ui/src/`）

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| PF-01 | `stores/annotation.ts:430` `featureById`、`:431` `nameOf`、`:435` `definitionOf` | 特征编号 | 编号 → 特征、名字、定义。页面上所有显示特征名的地方都经它（`BoxName.vue:14`、`MemberChain.vue:71`、`AnnotationNotices.vue:71`、`:168`、`:224`、`annotate/copyRef.ts:85`、`render/selSnapshot.ts:109`） | 键不动 |
| PF-02 | `stores/annotation.ts:521` `wordFor`；`annotate/model.ts:565` `featureByName` | 特征名字面 → 特征编号 | 用户打一个名字：有同名（去掉首尾空白后全等）的就用它，没有就新建一个并取编号。只有两处调它：给框定特征、给框挂属性（`:588`、`:610`） | 键不动（页面上建特征只有这一个入口，是事实，不判） |
| PF-03 | `stores/annotation.ts:557` `createBox`、`:586` `setBoxFeature`、`:603` `setAttr`、`:608` `addAttr` | 特征编号 | 框的 `feature`、框上属性的键写的都是编号 | 键不动 |
| PF-04 | `stores/annotation.ts:915` `renameFeature` | 特征编号 + 特征名字面（查重名） | 改特征名：编号不变，用到它的框不用动；和别的特征重名就拒（`name_taken`） | 键不动 |
| PF-05 | `stores/annotation.ts:929` `previewMerge`、`:934` `applyMerge`、`:948` `unmerge`；`annotate/model.ts:785` `mergePlan`、`:808` `mergeRecords`、`:823` `unmergedBox` | 特征编号 | 两个特征合并与拆回：改写涉及的框和属性键，删掉被并的那个编号 | 键不动 |
| PF-06 | `stores/annotation.ts:1033` `editDefinition`；`components/DefinitionField.vue:63` `save` | 特征编号 | 改特征定义 | 键不动 |
| PF-07 | `components/FeaturesPanel.vue:10`～`:39`、`:99`～`:131` | 特征编号 | 特征页：逐个特征列名字、定义、改名、合并、收起；各条的 key、收起状态、合并下拉的值都是编号。（`:10` 的 `data-testid` 用名字，是测试钩子） | 键不动 |
| PF-08 | `annotate/model.ts:551` `featureUsage` | 特征编号 | 特征页的 `box×n · attr×n`：只数框和框上属性，原话里提到几次不数 | 键不动 |
| PF-09 | `components/BoxPanel.vue:15`～`:36`、`:74`～`:100`、`:224`～`:262`；`annotate/model.ts:576` `rankSuggestions`、`:591` `attrWordsOf`、`:638` `kidWordsOf` | 特征编号 + 其他（打的字和特征的名字、定义有几个共同的字） | 框面板：选或打出特征、列属性和三态按钮。起名建议先按共同字数排，再按用过它的框数（`usage.box`）；只当过属性或没用过的特征，有共同字时才列 | 键不动 |
| PF-10 | `annotate/grouping.ts:95` `featureOrder`、`:134` `featureBlocks`、`:169` `attrsUsed`、`:180` `hasFeature`、`:185` `attrOf`、`:191` `CountKey`、`:197` `countId`；`components/PatternPanel.vue:73`、`:155`；`components/FeatureBlockView.vue:46`～`:49` | 特征编号 | pattern 页：成员框里出现过的特征、各自的属性、能点开的计数 | 键不动 |
| PF-11 | `annotate/membership.ts:228` `skeleton`、`:257` `emptySlots`；`annotate/samples.ts:73` `memberChain` | 特征编号 | 样本的骨架、成员链上的空槽、同一特征出现两次的标记（后端 B-16 是同一规则） | 键不动 |
| PF-12 | `annotate/model.ts:727` `computeLanes`；`components/KlineChart.vue:208`、`:220`～`:226`；`components/annotateGestures.ts:300`、`:419` | 特征编号 | 主图的框轨：一个特征一条轨，轨的键是编号；在某条轨上拖出的框直接带这个编号 | 键不动 |
| PF-13 | `stores/compare.ts:62` `nodeOfFeature`（mapping 的 `features` 取自 `:60`）、`:78`、`:116`、`:234`；`render/compareLayout.ts:28` `compareLinks` | 特征编号 | compare：按 mapping 的 `features[编号]` 找这个特征对到的 node，决定框轨挨着哪组 band、框和哪个事件比 | 键不动 |
| PF-14 | `components/KlineChart.vue:536` `bandExtras`（到 `:545`）、`:366` `featureOfNode`；`render/chart.ts:148`、`:819`；`components/FeedbackPanel.vue:46`、`:210` | 特征编号（查出名字来显示） | band 表头、反馈面板的 node 按钮旁写「对到这个 node 的特征名」 | 键不动 |
| PF-15 | `annotate/hints.ts:168`～`:176`（`buildHintPool` 的特征部分） | 特征编号（候选键 `feature:<编号>`）+ 特征名字面（数用过几处） | 提示列表的特征候选：词表里的全部特征；「用过它的处数」= 原话里**含着**这个名字的记录数（`:172` `lineText(l).includes(f.name)`，旧形状看 note）。这是子串包含，和 PF-16 的「每处取最长名字」不是同一条规则 | 认法受影响 |
| PF-16 | `annotate/hints.ts:324` `featureMarks` | 特征名字面 | 原话里的特征名画线：从左到右，每处取能对上的最长名字；只认现在的名字；几个特征同名时取有定义的那个。和后端 `find_names`（B-11）是一对，同一条规则 | 认法受影响 |
| PF-17 | `components/LinesEditor.vue:537` `featsOf`、`:742` `onHover`（`:747`～`:749`） | 特征名字面 | 编辑器调 `featureMarks` 画线；悬停时按画线那一截上记的名字（`data-feature`）找回定义 | 认法受影响 |

### 1.3 后端（路径相对 `path2_web/annotation/`）

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| B-01 | `store.py:1139` `_body_problems`、`:1093` `_lines_problems` | 原子的字（只查形状） | 保存和读文件时校验一行原话：元素只能是非空字串或 `{atom: 非空字串}`。读和存是同一套校验，收紧了旧批次文件就整个读不出（`store.py:98`～`:99` 对反馈形状写明了这一点） | 键受影响 |
| B-02 | `store.py:1057` `_line_text`、`:1062` `lines_note`、`:1079` `_derived_note_problem` | 原子的字 | 每条带 lines 的记录另存一份 note = 各行的字连起来（原子取它的字）；页面写、后端重算，对不上整批拒收 | 键受影响 |
| B-03 | `store.py:707` `_line_issue_diverged` | 其他（共享标识）+ 原子的字 | 共享的一行各处原话必须相同，比的是整段原话（连同原子） | 键受影响 |
| B-04 | `store.py:769` `_blind_changes` | 其他（反馈编号） | 盲看标记和它第一次出现时的值逐字段比，有任何不同就拒；它的 lines（连同里面的原子）因此永远是旧样子 | 键不动（是约束：这些记录里的原子改不了） |
| B-05 | `store.py:876` `_value_problems` 的特征、pattern、框三段（`:893`～`:912`） | 特征编号（只查形状） | 特征：名字非空；框：`feature` 是编号或 null，`attrs` 是 `{编号: true/false}`；pattern 的 `flags` 是 `[{feature, mapping_row}]`。不查特征重名，不查框指向的编号在不在词表里（`:618` `_batch_reasons` 里也没有这一项） | 键不动 |
| B-06 | `store.py:480` `_note_merges`（读出的 `merges`，`:356`） | 特征编号 | 从批次文件里认出还能拆回的合并 | 键不动 |
| B-07 | `heads.py:70` `line_atoms`、`:75` `line_text`、`:80` `outside_text` | 原子的字 | 一行里的原子（按先后）、整行的字、原子之外的字。会话侧所有读原子的地方都从 `line_atoms` 拿 | 键受影响 |
| B-08 | `heads.py:382` `group_places` | 原子的字 + 其他（共享标识，或反馈编号 + 行号；旧写法是 issue 值） | 用户自己挑的反馈按组列出，组名 `atom:<字>`。摘要「按原子分组」「各组现在」、升级、旧反馈标准化的对应都用它；页面 PA-17 是同一分法 | 键受影响 |
| B-09 | `changes.py:102` `_line_key`、`:136` `_align` | 原子的字 | 新旧两版逐行对齐时，一行的键是「字串和 `('atom', 字)` 的序列」 | 键受影响 |
| B-10 | `changes.py:175` `_pair_items`（`:182`～`:184`） | 原子的字 | 上一轮以来的变化里的 `atom_added`、`atom_removed`：按字数个数求差，原子改了字就是一删一加 | 键受影响 |
| B-11 | `feature_checks.py:75` `name_index`、`:85` `find_names`、`:100` `_mentioned` | 特征名字面 → 特征编号 | 在一段文字里从左到右找特征名，每处取最长的；名字 → 用这个名字的编号集合，可带上以前各轮定格时的旧名。页面 PF-16 是同一条规则 | 认法受影响 |
| B-12 | `feature_checks.py:132` `_pattern_texts`、`:148` `named_features` | 特征名字面 → 特征编号 | 「被点名的特征」：在 pattern 定义、用户自己挑的反馈的 note、正样本的 note 里找名字。note 里连着原子的字（B-02），所以原子里的字也会被认成点名 | 认法受影响 |
| B-13 | `feature_checks.py:193` `unlinked_mentions` | 特征名字面（找提及）+ 特征编号（查引没引、查 mapping 对没对到） | K6：mapping 说明和账本条件行提到了某个特征的名字，却没用编号引它任何一条 | 认法受影响 |
| B-14 | `feature_checks.py:332` `four_checks`、`:419` `_flips` | 特征编号 + 特征名字面 | 改特征定义前的四项核对：框和属性按编号找（`:426`～`:428`），pattern 定义、反馈 note、样本 note、账本原话里按名字找 | 认法受影响（按编号的那一半不动） |
| B-15 | `feature_checks.py:488` `deciders`、`:556` `exam` | 特征编号 | 例图考题：只看账本里用编号引了这个特征条目的条件行 | 键不动 |
| B-16 | `membership.py:201` `skeleton`、`:207` `dup_features`、`:213` `empty_slots` | 特征编号 | 骨架、同一特征出现两次、成员链上的空槽 | 键不动 |
| B-17 | `changes.py:85` `_field_changes`（框的 `feature`、`attrs` 整个字段比）、`:306` `feature_changes` | 特征编号 | 上一轮以来的变化：特征的定义按编号新旧对比；名字改了、特征增删本身不报（`changes.py:11`～`:12`） | 键不动 |
| B-18 | `feature_write.py:306` `check_ops` | 特征编号 + 特征名字面（查重名） | 会话代写特征定义的白名单：只许改一个已有编号的定义，或新建一个名字不和已有的重的特征 | 键不动 |
| B-19 | `revision.py:681` `_group_lines`、`:673` `_group_content` | 原子的字（经 B-08 的组名） | 改版报告「各组现在」：每组几处、还在买几处 | 键受影响 |
| B-20 | `revision.py:1055` `_atom_reading`、`:1066` `_section_session` | 其他（记录编号 + 行号 + 第几个原子），显示原子的字 | 改版报告「会话读出、没记成你的」里「每个原子按哪段读」 | 键受影响 |
| B-21 | `revision.py:1294` `_definition_features`、`:1305` `_digest_definitions` | 特征编号 | 摘要「定义」一节：这个 pattern 的样本成员框用到的编号（当特征或当属性）并上 mapping 里写了的编号；其中 mapping 没对到的列为「还没对到 node 的特征」。只在原话里出现过的特征不在这一节 | 键不动（谁进这一节是票 04 的事） |
| B-22 | `revision.py:1359` `_digest_named`、`:1338` `_earlier_states` | 特征名字面 → 特征编号 | 摘要「被点名的特征」一节（经 B-12），连以前各轮定格时叫的旧名一起找 | 认法受影响 |
| B-23 | `revision.py:1377` `_digest_unlinked` | 特征名字面 + 特征编号 | 摘要「提到特征名、没引它任何一条的条件」一节（经 B-13） | 认法受影响 |
| B-24 | `revision.py:1436` `_digest_changes`（`:1454`）、`:1421` `_feature_change_lines`、`:1476` `_line_change_lines`（`:1483`） | 特征编号；原子的字（只显示） | 摘要「上一轮以来的变化」：特征按编号查名字显示；`atom_added`、`atom_removed` 把字照抄出来 | 键受影响（原子那两种变化） |
| B-25 | `revision.py:1643` `_digest_samples`（`:1672`～`:1675`）、`:1287` `_feature_name` | 特征编号 | 摘要逐张样本列成员框的特征名、属性名 | 键不动 |
| B-26 | `revision.py:1916` `_digest_lines`（`:1934`～`:1937`） | 其他（行内第几个）+ 原子的字 | 摘要「逐行的行首」：每行列出原子（按这一行里的先后编号）和原子之外的字 | 键受影响 |
| B-27 | `revision.py:2033` `_digest_atom_groups` | 原子的字 | 摘要「按原子分组」一节；样本里也写了同一个原子的行按 `atom:<字>` 并进来（`:2050`～`:2051`） | 键受影响 |
| B-28 | `standardized.py:133` `issue_map`、`:150` `old_issues_of` | 其他（旧 issue 值）→ 原子的字（经 B-08 的组名） | 旧反馈换成新写法之后，旧 issue 名对到哪几个新组。现算，不存 | 键受影响 |

`feature_definition.py` 只拆特征定义那段文字的格式，不认任何键，没有列行。`match.py`、`cut_check.py` 里没有原子或特征的逻辑。`path2_web/api.py` 没有专门给原子或特征的接口，写操作原样交给 `store.py`。

## 2. 存储形状

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| S-01 | `path2_web/annotation/store.py:50`、`:232`、`:244`（编号规则 `:27`～`:29`）；前端 `path2_web_ui/src/annotate/model.ts:82` | 特征编号 | 特征记录 `{id, name, definition?}`，编号 `w-<机器名>-<n>`，带机器名，两台机器各自取号不会撞 | 键不动 |
| S-02 | `store.py:53`、`:63`、`:234`；`path2_web_ui/src/annotate/model.ts:83`～`:88` | 特征编号 | 框的 `feature`（编号或 null）与 `attrs`（`{编号: true/false}`） | 键不动 |
| S-03 | `store.py:65`、`:896`～`:901`；`path2_web_ui/src/annotate/model.ts:105` | 特征编号 | pattern 的 `flags: [{feature, mapping_row}]`。全仓只有三处碰它：类型、形状校验、代写 pattern 定义时「原样保留」（`.claude/skills/annotation-round/scripts/write_definition.py:8`）；没有代码读它或写它，现有标注里 `new_step` 没有这个键 | 键不动 |
| S-04 | `store.py:107`～`:134`、`:242` `_LINE_KEYS`；`path2_web_ui/src/annotate/model.ts:33` `AnnBodyPart`、`:52` `AnnLine` | 原子的字 | 原话的 `body`：字串和 `{atom: 字}` 交替的数组，原子只带它的字，不存位置。带 lines 的记录有两种：样本（`store.py:936`）、反馈（用户自己挑的和盲看标记共用，`:977`～`:984`）；切法记录不带 | 键受影响 |
| S-05 | `store.py:126`～`:128`；`path2_web_ui/src/annotate/model.ts:234` `lineText`、`:239` `linesNote` | 原子的字 | 每条带 lines 的记录另存派生的 `note`（字连起来，原子的标记去掉）。「被点名的特征」读的就是这个 note | 键受影响 |
| S-06 | `store.py:122`～`:124`、`:131`～`:133` | 其他（共享标识 `issue`、挑来的那一处的记录编号 `from`） | 一行原话的共享标识和出处 | 键不动 |
| S-07 | `store.py:318`～`:319` | 特征编号 | 读出的合并记录 `merges: [{feature, into, boxes}]` | 键不动 |
| S-08 | `path2_web/mapping.py:16`、`:28`～`:30`、`:291`～`:296`；`path2_apps/new_step/mapping.yaml:4`～`:6` | 特征编号 | mapping 的 `features: {特征编号: node_id}`。文件里实际写的是编号：`w-pc-11: plateau`、`w-pc-26: step`（名字只在行尾注释里）。一个特征只对一个 node；编号在不在词表里由前端核对（`mapping.py:82`） | 键不动 |
| S-09 | `path2_apps/new_step/mapping.yaml:8`～`:31`（`notes`）；`path2_web/mapping.py:33` | 其他（node 名或 `node.where`），值里有特征名字面 | 给用户看的说明，值是用户的原话。里面的特征名（如 `:17`、`:30` 的「平台交界放量」）会被 B-13 按名字找出来 | 认法受影响 |
| S-10 | `path2_web/annotation/ledger.py:113`～`:115`、`:128`～`:134`（记法）；`path2_apps/new_step/mapping.yaml:32` 起的会话段 | 特征编号（引特征条目）；原子的字（出自原子、升级的组名）；其他（`from` 里的记录编号，`tags`、`verdicts` 的键是反馈编号） | 账本条件行的 `state` 是一句句固定句。「引特征条目」存编号，名字只给人看；「出自原子」存字 | 键受影响（只有「出自原子」和 `atom:` 组名两种记法） |
| S-11 | `path2_web_ui/src/stores/itemCollapse.ts:5`～`:11`、`:16` | 特征编号（`features` 页）；原子的字（`feedback` 页，经组键） | 浏览器 localStorage 里记的侧栏收起状态。不在 `annotations/` 里，每个浏览器各一份 | 键受影响（`feedback` 页那一半） |
| S-12 | `path2_web/annotation/plan_marks.py:35`～`:54`；文件 `outputs/annotation_rounds/<pattern>/<轮>.plan.md` | 其他（记录编号 + 行号 + 第几个）；原子的字（`atom-group:`、`escalate:atom:`）；特征编号（`w-…`、`cite:<where>/<编号>`） | 处理清单里 `@covers` 写的编号，存在各轮的清单文件里 | 键受影响（只有带原子的字的两种） |

## 3. 会话侧：annotation-round

### 3.1 脚本与它们调的函数

skill 的脚本大多是命令行外壳，逻辑在 `path2_web/annotation/` 的 `ledger.py`、`round_checks.py`、`plan_marks.py`、`revision.py`（最后一个已列在 1.3）。下表路径：`skill:` = `.claude/skills/annotation-round/scripts/`，`ann:` = `path2_web/annotation/`。

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| C-01 | `ann:ledger.py:1862` `_RE_ATOM`、`:1888` `atom_sources` | 原子的字（可另带特征编号 + 写下时的名字） | 从账本一行里认出「出自原子「<字>」」，后半句可写「会话读出（或：用户定）是 `<编号>`「<名>」<段> <n>」 | 键受影响 |
| C-02 | `ann:ledger.py:1903` `_atom_places`、`:1909` `atom_sentence`、`:1933` `record_atom`；`skill:ledger.py:209`～`:215`（`atom` 子命令）、`:352`～`:355` | 原子的字 | 往账本写「出自原子」：字要逐字出现在这个 pattern 某条记录的某一行里，还要在这一行 `from` 的记录上，否则拒写 | 键受影响 |
| C-03 | `ann:ledger.py:1611` `_RE_CITE`、`:1636` `cites`、`:1672` `cite_sentence`、`:1706` `record_cite`；`skill:ledger.py:194`～`:196`（`cite` 子命令）、`:346` | 特征编号（名字只给人看，`ledger.py:1620`） | 账本的「引特征条目」：这条条件对的是哪个特征的哪一条 | 键不动 |
| C-04 | `ann:ledger.py:1659` `find_feature`、`:1685` `_feature_item` | 特征编号，或特征名字面（要唯一） | 命令行上给的特征可以写名字也可以写编号；写进账本的一律是编号 | 键不动 |
| C-05 | `ann:ledger.py:1198` `_check_issue`、`:1209` `escalation_sentence`；`skill:ledger.py:167`（`escalation --issue`） | 原子的字（组名 `atom:<字>`）或其他（旧 issue 名、共享标识、反馈编号 + 行号） | 升级题的固定句把组名写进账本：`升级题（<组名>）：用户定为…` | 键受影响 |
| C-06 | `ann:plan_marks.py:258` `atom_token`、`:263` `text_token`、`:245` `line_address` | 其他（记录编号 + 行号 + 这一行里第几个原子） | 处理清单里一处原子的编号 `atom:<记录编号>/<K>/<A>`，原子之外的字 `text:<记录编号>/<K>` | 键受影响（「第几个原子」这个数法） |
| C-07 | `ann:plan_marks.py:273` `group_token`、`:278` `escalate_token`、`:233`（`token_problem` 里放行 `atom-group`） | 原子的字 | `atom-group:<字>` 一次覆盖这个原子这一轮的全部出现处；`escalate:atom:<字>` 是升级的组 | 键受影响 |
| C-08 | `ann:plan_marks.py:225`～`:227`（`token_problem` 里的 `cite`） | 特征编号 | 清单里 `cite:<where>/<特征编号>`，以及直接写特征编号 `w-…` 当覆盖的对象 | 键不动 |
| C-09 | `ann:round_checks.py:885` `_sentence_needs`（`:901`～`:904`） | 其他（记录编号 + 行号 + 第几个）或 原子的字 | K1：每个原子的每次出现都要有去处，写那一处的 `atom:`，或写 `atom-group:<字>` | 键受影响 |
| C-10 | `ann:round_checks.py:1134` `_line_tokens` | 其他（记录编号 + 行号 + 第几个）或 原子的字 | K3：这一行有没有进清单第二段 | 键受影响 |
| C-11 | `ann:round_checks.py:1142` `_read_node_problems`（`:1171`～`:1181`） | 原子的字 | 「读哪一段」的核对：账本行没写出自哪几行时，退到「出自原子」那几个原子所在的行（拿字和各行的原子比） | 键受影响 |
| C-12 | `ann:round_checks.py:1209` `_bad_tokens`（`:1215`、`:1238`～`:1245`） | 原子的字；其他（第几个） | 清单里写的编号对不上标注的报出来：`atom-group:` 后面的字这一轮哪儿都没有、那一行没有第 A 个原子 | 键受影响 |
| C-13 | `ann:round_checks.py:553` `_groups`、`:565` `_group_part`、`:604` `escalations`（`:638`～`:644`）、`:461` `Escalation.issue` | 原子的字（经 B-08 的组名） | 升级：一组连续两份报告都没走到改好了就升级；两份报告里的处一律按这一轮定格时的标注重新认组（`round_checks.py:47`～`:48`）；豁免读账本里升级题句子里写的组名 | 键受影响 |
| C-14 | `ann:round_checks.py:821` `_unmapped`、`:1272` `_check_plan`（`:1308`～`:1309`）、`:1390` `self_check`（`:1439`） | 特征编号 | 「还没对到 node 的特征」：样本成员框用到的编号里 mapping 没写的。清单要逐个覆盖，自查要逐个核 | 键不动 |
| C-15 | `ann:round_checks.py:1323`～`:1324`（`_check_plan` 里的 K6） | 特征编号（`cite:<where>/<编号>`，上游按名字找） | K6 找出的每一处都要进清单 | 认法受影响（经 B-13） |
| C-16 | `skill:feature_check.py:47`、`:55`、`:135`～`:153` | 特征编号，或特征名字面 | 四项核对、例图考题的命令行：特征写名字或编号，经 `find_feature` | 键不动 |
| C-17 | `skill:write_feature_definition.py:38`、`:77` `_target` | 特征编号，或特征名字面 | 代写特征定义：已有的写名字或编号；`--new` 时是新名字，不能和已有的重 | 键不动 |

`skill:check.py`、`look.py`、`cutoff_chart.py`、`write_definition.py`、`freeze.py`、`round_state.py`、`pool_sample.py` 里没有按原子或特征认东西的逻辑（`check.py:13`、`look.py:18` 只是说明文字里提到原子）。

### 3.2 规则文件（路径相对 `.claude/skills/annotation-round/`）

| 编号 | 在哪 | 键 | 它做什么 | 统一后 |
|---|---|---|---|---|
| R-01 | `SKILL.md`「红线」第 7 条（`:30`） | 原子的字 | 新条件的初始门槛按字面取，字面 = 原子的字 + 这一处的原话 + 行首那段；同一个原子在不同处不默认同一个门槛 | 只改说法 |
| R-02 | `SKILL.md`「2. 读齐输入」`:134` | 特征编号；特征名字面 | 摘要给的：各特征对到哪个 node（编号）、被点名的特征（名字）、提到特征名却没引的条件 | 认法受影响 |
| R-03 | `SKILL.md`「2. 读齐输入」`:146`～`:156`、`:162` | 原子的字；其他（第几行第几个） | 摘要另有的四节里「按原子分组」「逐行的行首」怎么读；每个原子按哪一段读 | 键受影响 |
| R-04 | `SKILL.md`「3. 出处理清单」`:168`、`:172`、`:180` | 特征编号；原子（每处） | 清单要覆盖：没对到 node 的特征；一行一行写的记录里每个原子、原子之外的字 | 键受影响 |
| R-05 | `SKILL.md`「5. 改 mapping 和 app」`:205` | 特征编号 | 新特征对到 node：在 mapping 的 `features` 加一行，键是特征编号 | 键不动 |
| R-06 | `SKILL.md`「7. 改版报告」`:239`、`:252`、`:260` | 无（说法） | 报告里「新特征「名」」「会话认成了哪一种」「每个原子按哪段读」几节的写法 | 只改说法 |
| R-07 | `SKILL.md`「8. 记账，走完」`:269`；「对用户怎么说」`:348` | 特征编号（`cite`）；原子的字（`atom`） | 记账用哪个子命令；对用户不说「出自原子」这类内部词，「原子直接用它的字」 | 键受影响 |
| R-08 | `references/checklist.md`「一份清单，按去向分三段」`:15`、`:18`、`:19` | 原子的字 | 归段、拟条件、出题以「原子 + 所在行的原话」为单位；组 = 侧栏的分组（一行一行写的按原子成组） | 键受影响 |
| R-09 | `references/checklist.md`「升级」`:113`；「出题」`:199` | 原子的字 | 升级的组名照摘要写 `atom:<字>`，`@covers` 写 `escalate:atom:<字>`；升级题正文写原子和它所在几行的原话 | 键受影响 |
| R-10 | `references/checklist.md`「出题」`:237` | 原子的字 | 反方向题：同一个原子几处看图是两种样子，问「是同一件事吗」 | 键受影响 |
| R-11 | `references/checklist.md`「存下清单」（`:254` 起）里的 `@covers` 写法 `:281`～`:284`；「检查查什么」`:297` | 其他（记录编号 + 行号 + 第几个）；原子的字；特征编号 | `@covers` 能写的编号：`atom:<记录>/<K>/<A>`、`atom-group:<字>`、`text:`、特征编号、`cite:<where>/<编号>`；K1 查每个原子有去处 | 键受影响 |
| R-12 | `references/ledger.md`「引特征条目」`:53`～`:65` | 特征编号，或特征名字面 | `cite` 的用法：`--feature <特征名或编号>`，写进去的是编号 | 键不动 |
| R-13 | `references/ledger.md`「行首上的几样」`:85`～`:100` | 原子的字（可另带特征编号） | `atom` 的用法：原子的身份就是它的字，逐字照摘要抄；可加 `--feature --item` 写它对着哪个特征的哪一条 | 键受影响 |
| R-14 | `references/ledger.md`「每种回答怎么记」`:115`、`:117` | 原子的字 | 升级题的组名、反方向题答「不是」时怎么记（记一行 noted 再 `atom`） | 键受影响 |
| R-15 | `references/line-heads.md` 第 2、3、5、7 节（`:23`、`:35`、`:57`～`:59`、`:70`） | 其他（每一处的原子，跟着这一行的行首） | 每个原子按哪一段读：没动的按这一版、拨过的按他的、既挂 node 又挂现象时段的默认按现象时段 | 只改说法 |
| R-16 | `references/line-heads.md` 第 9 节（`:85`～`:86`）、第 10 节（`:90`～`:91`） | 原子的字 | 同一原子几处两种样子出反方向题、不自己拆组合并；逐天题不拿别处同一个原子的话来定；门槛的字面 | 键受影响 |
| R-17 | `references/line-heads.md` 第 13 节（`:108`～`:117`） | 原子的字 | 账本能另记的四样之一「条件出自哪个原子」；账本只记编号、行号、node 名和原子的字 | 键受影响 |
| R-18 | `references/reading-feedback.md` 第 1 节 `:31`；第 2 节 `:35`、`:45`～`:48` | 特征名字面 | 定义过的词按定义读；原话里不另外标特征，只靠摘要「被点名的特征」逐字找名字；要盯两种认错：名字套在别的说法里（举的例子就是原子「持续放量」里的「放量」）、换了说法字面对不上 | 认法受影响 |
| R-19 | `references/market-behavior.md` 第 1 节、第 4 节（`:48`～`:66`）、第 5 节（`:74`～`:83`） | 特征名字面（碰到名字时读）；特征编号（账本引条目、`cite:<where>/<编号>`） | 读市场行为：话里碰到某个特征的名字、它的定义是四段写法时怎么认；条件对的是哪一条要用 `cite` 记；四项核对和例图考题怎么跑 | 认法受影响 |
| R-20 | `references/between-rounds.md` 第 5 节（`:84`～`:126`，`:110`、`:118`） | 特征名字面，或特征编号 | 代写特征定义；新建特征只在用户说出了一个名字、这个特征还没有时，名字用他说过的那几个字。`:110` 写明「页面上只有给框选特征才建得出，没画过框的建不出来」 | 键不动 |
| R-21 | `references/writing-app.md` 第 2 节（`:33`～`:37`）、第 3 节 `:67`、第 4 节 `:80` | 特征编号 | mapping 的 `features` 键是特征编号、不是特征名；一个特征只对一个 node；属性也是特征、对到带那条 where 的 node | 键不动 |

## 4. 现有账本里「出自原子」有多少

`path2_apps/` 下只有一份 `mapping.yaml`（`new_step`），其余 app 没有。它的会话段有 21 行条件。

| 数的是什么 | 条数 | 怎么数的 |
|---|---|---|
| 「出自原子」 | **0** | 账本自己的识别函数 `atom_sources` 逐行跑；全文件原始搜「出自原子「」也是 0 |
| 「引特征条目」 | 0 | `cites` 逐行跑；原始搜「引特征条目（」也是 0 |
| 文件里出现 `atom:`、`atom-group:`、「原子」两个字 | 0 | 原始搜 |
| 升级题里写的组名 | 3 句，组名是 `i-pc-2`、`i-pc-1`、`i-pc-3` | 都是旧 issue 名，没有 `atom:<字>` |
| 特征编号 | 2 个：`w-pc-11`、`w-pc-26` | 只在 `features` 里，会话段里没有 |

所以涉及的原子是：**没有**。

顺手核了各轮文件（`outputs/annotation_rounds/new_step/`，三轮：2026-11-16-1、2026-11-16-2、2026-11-19-1）：清单、报告、定格文件里 `atom:`、`atom-group:`、`escalate:atom:`、「出自原子」都是 0 处。例外在 `standardize/` 目录（旧反馈换成新写法那一次留下的）：`2026-12-01.md` 是给用户看的对照表，正文里有 8 处「原子」两个字；`2026-12-01.json` 是同一张表的数据，里面有 34 处 `"atom"`，存着原子的字。账本里有一句「旧反馈换成新写法：批次 …；表 outputs/annotation_rounds/new_step/standardize/2026-12-01.json」指着它；在 `standardized.py`、`round_checks.py`、`revision.py` 里搜 `table`，只有把这个路径当文字带出来的地方，没有读它内容的。

几个日期（git 记录）：最近一轮定格 2026-11-19；存储开始收一行一行的原话与 `{atom}` 是 2026-11-22（提交 `1818a88`）；账本的「出自原子」记法是 2026-11-26（`4c5ef67`）；编辑器能标原子是 2026-11-30（`32efe2c`）；旧反馈换成新写法那一批是 2026-12-01。

原子的字、特征名在账本里作为普通文字出现的次数（不是固定句，只是话里带到）：原子「大阴线」3、「阶跃阶段涨幅过大」3、「持续放量」2、「稳定」2、「回吐比例太大」1、「持续阴跌」1，其余三个 0；特征名「放量」20、「派发」15、「平台交界放量」5、「站上新平台」3，其余三个 0。

## 顺手看到的事实（只报，不评）

1. **标注里现在的数**（经 `read_annotations`，2026-12-06）：原子按字去重 9 个，含原子的原话 25 行（用户自己挑的反馈 23 行、样本 2 行；带 lines 的行一共 31 行）；特征 7 个；用户自己挑的反馈里已经没有旧写法的了。地图 Notes 里记的是 12-05 的「7 个原子、24 行」，和这里数出来的不一样；两边的数法是否相同没核。逐个清点归票 02。
2. **没有一个原子的字和某个特征名全等。** 原子「持续放量」里含着特征名「放量」，照现行规则会被算成点了「放量」。逐段数：特征名落在原子里面 4 次，落在普通文字里 8 次。
3. **账本里的升级题句子写的是旧 issue 名**，而反馈已全是新写法，对应关系靠 B-28 每次现算。
4. **提示列表里特征的「处数」和画线不是同一条规则**（PF-15 是子串包含，PF-16 是每处取最长名字）：含着「平台交界放量」的一行，画线只画一个长名字，处数却也给「放量」记一处。
5. **页面只认特征现在的名字，会话还认以前各轮定格时的旧名**（PF-16 对 B-11、B-22）。
6. **存储不查特征重名，也不查框指向的编号还在不在词表里**（B-05）。重名由页面改名时拒、会话新建时拒；读的一侧都按「可能重名」写（`name_index` 返回编号集合，`featureMarks` 写了同名时取哪个）。现有 7 个特征没有重名。
7. **页面上建特征只有一个入口**：给框定特征或挂属性时打一个新名字（PF-02）。另一个入口是会话代写（C-17 的 `--new`）。特征页上没有「新建」。
8. **pattern 的 `flags` 字段没有代码读写**（S-03）。

## 没核到、拿不准的

- 测试文件（`tests/`、`*.test.ts`、`*.spec.ts`、e2e）一个都没开；两份词表、各份 spec 与 manual 的条文没查。
- 表里的行是照「提到原子、特征、属性的代码行」的搜索结果逐处打开核的。完全不带这些字样、却间接依赖这些键的代码（比如只接一个叫 `key` 的参数的通用组件）搜不出来，没有专门去追。
- 只写行号、没跟名字的 205 个位置，机械核对只保证那一行存在；内容是当时逐处读的，没有第二遍。
- PA-30 里各文件的行数是按「含『原子』两个字的代码字符串行」粗数的，不是逐条读出来的；只含英文 `atom` 的悬停说明没单独数。
- `stores/lineDraft.ts`、`stores/feedback.ts`、`stores/sampleNote.ts`、`stores/bandCut.ts` 只看了搜到的那几行（引对照窗的 Esc 层、转调 `buildHintPool`、`pickLine`），没有通读。
- `path2_web/annotation/revision.py`、`round_checks.py`、`ledger.py` 各两千行上下，只读了表里列的那些函数和模块开头的说明。
- 侧栏收起状态记在浏览器里，用户的浏览器里现在实际存着哪些组键没法看（不启动页面、不碰用户开着的工具）。
- 各轮文件只在 `outputs/annotation_rounds/` 下找；别处有没有手抄的清单没查。

## 脚本与原始输出

都在 [`../scripts/`](../scripts/)，文件名以 `01-` 开头：

- `01-grep-hits.sh`：把四个范围里的命中行带行号落盘（`01-hits-ui.txt`、`01-hits-backend.txt`、`01-hits-skill.txt`、`01-hits-mapping.txt`、`01-hits-per-file.txt`）。
- `01-by-function.sh`：把命中行按所在函数归并（`01-ui-by-function-ts.txt`、`01-ui-by-function-vue.txt`）；`01-skill-by-section.txt` 是规则文件按小节归并。
- `01-ledger-atoms.py` → `01-ledger-atoms.out.txt`：第 4 节的数，和标注里现有的原子、特征。
- `01-named-now.py` → `01-named-now.out.txt`：照现行规则，原话里按名字认出的特征，以及落在原子里面的次数。
- `01-round-files-atom-counts.txt`：各轮文件里原子记法的计数。
- `01-count-rows.sh` → `01-count-rows.out.txt`：本文件各表的行数和按键分类的行数。
- `01-check-cites.py` → `01-check-cites.out.txt`：把各表里「行号 + 名字」的引用逐个对回源文件，看那一行是不是真有这个名字。
