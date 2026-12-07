# 提示列表并成一列特征，另起之前看得见已有的

Status: ready-for-agent
Progress: done
Claimed: 2026-12-07 parallel-tickets ticket-13 @ worktree impl/13-hints-one-column-see-existing
Blocked by: 10

## Purpose

用户敲一个说法时，已经有的同名特征、名字被它包含的特征都摆在眼前，这样他不会在不知情时另起一个，也不会以为自己在起新名。

## Source

- spec `.scratch/feature-unification/spec.md`：第 7 节全节；D4、D5、D6、D32；User Stories 4、39、40；第 13 节动作表「给一个框起名『持续阴跌』」一行；`FU-V10`。
- 现状：提示分 `atoms`、`features` 两列；挑特征只插入名字的纯文字；提示只列「名字里含着正在敲的字」的条目。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **只让用户看见，不替他选、不拦**。防的是：用户不知道已经有了才另起；或以为自己在起新名。
- **系统不自动把「不稳定」和「稳定」当成一对**：敲「不稳定」时看得到「稳定」，仅此而已。
- **提示按「这个 pattern 用到没有」排前后**（已批准的规则）；其余排法照 D4 起步。「用到」的算法和票 05 是同一个定义（spec 第 10 节）。
- 处数用票 01 的规则数（已在票 01 接上）。
- 整行挑选与共享的一行照旧，不动。

## What to build

- 提示列表并成一列特征（不再分两列），整行挑选照旧另列（D5）。
- 挑一个特征插进原话的是主动引用（D5）。
- 排序：先按这个 pattern 用到没有分前后；画框、挂属性起名时，用到的那一档里把只在 feedback 里用到的排在有框或属性的后面；写原话时不加这一层；同一档里按处数、最近用过的在前（D4）。这个 pattern 什么都没用过时列出全部特征，按全局处数排（D32）。
- 「看得见已有的」：画框起名、在原话里标字、敲一个新说法时，列出同名的和名字被正在敲的字包含的已有特征，各附它在框里、原话里用过几处；最多列 5 个（D6）。
- 文字（随本票改）：`.scratch/annotation-path2/spec.md` 1.11 与 6.13 作答面板里说提示的句子；`.scratch/annotation-path2/manual.md` ⑤ 里挑原子与挑特征、② 画框·意义里起名的句子；`.scratch/feedback-atom-concept/spec.md` 第 1 节「提示」、agent 默认 D13。

## Scope and exclusions

- 不改整行挑选、共享的一行、`all` / `only this`。
- 不做「否定词在引用外面」的省事输入办法（D19）。
- 特征合并、改名不在本票。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 提示只有一列特征；整行候选照旧。
- 挑一个已有特征：插进去的是主动引用，保存时不新建特征。
- 排序：这个 pattern 用到的排在没用到的前面；给框起名时，只在 feedback 里用到的排在有框或属性的后面，写原话时没有这一层；同档按处数、最近用过。
- 一个什么都没用过的 pattern：提示里列得出别的 pattern 的特征，按全局处数排。
- 敲「不稳定」（预置特征「稳定」）：看得到「稳定」和它在框里、原话里各用了几处；敲一个和已有特征同名的说法同理。
- 给一个框起名时敲一个只在原话里用过的特征的名字：看得到它在原话里用过几处，选了之后框用的就是那个特征。
- 「看得见已有的」最多列 5 个。
- 新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：提示排得顺不顺手、「已有的」那几条看不看得清；原因：没有建在它上面、会要返工的步骤，日常使用就看得出；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V10`：本票是家；上线后每轮定格时记一笔。

## 完成记录

2026-12-07 ticket-13。合回：`c52bee4dba3a42b849fd5622302cb303efe84c01`（分支 `impl/13-hints-one-column-see-existing`；全量在 `60c723e` 上，类型检查、构建、单测、e2e 在审查修正后的 `cc70939` 的代码上，之后只加了 `.scratch` 下的对照、测试记录和截图）。证据在 `evidence/13/`：用到的前后端对照 `used_cross_check.py`、`used_cross_check.ts` 与输出 `used_cross_check.txt`；截图 `box-naming-seen.png`、`feature-hints-seen.png`、`mark-seen.png`、`feedback-hints-list.png`；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**看得到的做法**
- 原话编辑器（feedback、盲看、sample 的 note 共用）的提示列表只有一列。每条前面写种类：`feature`（特征）或 `line`（写过的整行）。特征那一条是它的名字，下划线实线是有定义、虚线是没定义（和原话里的画线一样）；右边是它用过几处。同名的几条特征并成一条；原话里标过、下次保存才补建记录的说法也列（票 10 的补建）。打 `[` / `【` 时名字下面一行是定义的头一句（没写的写 `no def`），←/→ 换列没有了。
- 挑一个特征（点它，或 ↑↓ 移到它按 Enter）插进去的是对它的主动引用，字是它现在的名字；存的时候不新建特征。整行挑选、共享的一行、`all` / `only this` 照旧。
- 排法：先按这个 pattern 用到没有分两档（用到 = 它的 mapping、它的样本收的框与属性、它的 pattern 定义、它的样本原话、它的反馈原话里出现过，退出的不算；和后端 `used_features` 同一个定义）；同档按处数、最近用过、字排。写原话时就这两档。挂上 node、话还空着时照旧只列这些 node 下用过的特征（这个 pattern 的在前，再是别的 pattern 上同名 node 的；同档按处数、最近用过）。
- 给框起名、加属性：输入框上面列全部特征。敲了字时先按和它的共同字（名字或定义里）多少排，多的在前，有共同字的加粗；共同字一样多（空着时全一样）的再分三档：用到且有框、属性、mapping、pattern 定义或样本原话的 → 只在反馈原话（含盲看）里用到的 → 没用到的；同档按框数加属性数加原话处数、最近用过、字排。
- 这个 pattern 什么都没用过时，全部特征同在「没用到」一档，按全局处数排（D32）。
- 看得见已有的（D6）：名字和敲的字一字不差（`same_name`）、名字被敲的字一字不差地包含（`contained`）的已有特征，最多 5 条，同名的在前，各带 `box×n · attr×m`（画成它的框、记成属性的框，跨全部图与 pattern）和 `words×n`（原话里引用了它的处数，主动引用和自动匹配都算，退出的不算）。出现在三处：
  - 给框起名、加属性：列在输入框下面，点名字就是用它（框用的就是那个特征），回车用敲的字时同名的也是它。
  - 原话里敲字：列在提示列表最前面，和下面隔一道线；它们只是信息，↑↓ 移不到、点了不做事，Enter 照常存。打 `[` 之后接着打的字和某个特征同名时，那一条就是要挑的，不另列成看得见已有的。
  - 原话里选中一段能标成特征的字：列在工具行下面（不弹浮着的列表，免得盖住 `to feature`），只是信息。
- 比法和认引用、起名「同名就是同一个特征」一样：去掉首尾空白后一字不差，英文分大小写。系统不把「不稳定」和「稳定」当成一对，只让你看到。

**验收逐条**（都在临时后端加临时标注目录上，除注明的以外）
- 提示只有一列特征、整行候选照旧：e2e `feature-hints.spec.ts` 第 2 条（种类全是 `feature`）、`feedback-hints.spec.ts` 4 条（整行挑选、共享的一行照过）；组件测试 `components.lines-editor-hints.spec.ts`。截图 `feedback-hints-list.png`。
- 挑一个已有特征插进去的是主动引用、保存时不新建特征：e2e `feature-hints.spec.ts` 第 3 条（敲「持续」挑「持续阴跌」，存下的原话里是主动引用，特征数不变）；单测、组件测试同。
- 排序：e2e 第 1 条，给框起名时 W底 的候选是 `横盘`（框）、`缩量`（属性）、`平台`（mapping）、`持续阴跌`（只在反馈原话里）、`稳定`（W底 没用到，别处 3 处）、`回踩`（谁都没用）；第 2 条，写原话时是 `持续阴跌`、`横盘`、`缩量`、`平台`、`稳定`、`回踩`（不分只在反馈里的一层，同档按处数、最近用过）。单测 `annotate.hints.spec.ts`「用到与排法」、组件测试 `components.box-naming.spec.ts`。
- 什么都没用过的 pattern：e2e 第 2 条，新形 的正样本里列出全部特征、按全局处数排：`稳定`、`持续阴跌`、`横盘`、`缩量`、`回踩`、`平台`。
- 敲「不稳定」（预置「稳定」）：给框起名时输入框下面一条 `contained 稳定 box×0 · attr×0 · words×3`（截图 `box-naming-seen.png`）；原话里敲时同样一条列在提示最前（截图 `feature-hints-seen.png`）；选中「不稳定」这几个字时工具行下面同样一条（截图 `mark-seen.png`）。敲和已有特征同名的说法同理：e2e 第 1 条。
- 给框起名时敲一个只在原话里用过的特征的名字：敲「持续阴跌」看得到 `same_name 持续阴跌 … words×2`，回车后框用的就是那个特征，特征没有多一条：e2e 第 1 条。
- 最多 5 个：e2e 第 1 条敲一串含着全部 6 个特征名的字只列 5 条；单测同。
- 用到的定义和后端一致：在现有标注的只读拷贝上，页面一侧（`buildHintPool` 加档）和后端 `used_features` 逐个 pattern 比：new_step 前端 7 个、后端 7 个，一致；另有 9 个还没建特征记录的说法（补建前）同样算在用到里（`used_cross_check.txt`）。
- 新上的固定文字与悬停见下；截图见上。
- 构建、类型检查、单测、e2e（原话编辑器三处宿主 `feedback`、`sample`、`cut` 和提示、起名、对照窗入口用到的 24 个文件，102 条过）、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的已知失败。没跑成的一条：`columns.spec.ts` 里 scan 档翻页那条不走临时后端、直接请求平常的后端 8001，这次 8001 没开，第一个读请求被拒绝，什么都没读写，没有重跑；它不经过编辑器和提示，和本票无关。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：提示种类 `feature`（原来的 `atom` 那一列并进来）、`line`（不变）；看得见已有的种类 `same_name`、`contained`；两个数 `box×n · attr×m`、`words×n`。D10 只列到 `feature` / `line`，`same_name`、`contained`、`box×n · attr×m`、`words×n` 是本票加的，交用户过目。
- 提示里特征那一条：`feature: <定义原文>` / `feature：<定义原文>`（没写定义：`no 定义 yet` / `还没有定义`），接 `used at n places; latest <股票> <日期>` / `用过 n 处；最近一次 <股票> <日期>`，再接 `click to put it here as a 主动引用 (marked by hand)` / `点一下把它作为主动引用（亲手标的）放到这里`。
- 提示里特征那一条右边的数（它在原话里有主动引用时点得开）：`click to open the 对照窗 at the places where its words are marked by hand (主动引用); it is not put in` / `点一下打开对照窗，翻亲手标了它的字（主动引用）的各处；不把它放进来`。
- 原话编辑器里看得见已有的那一条（只是信息）：
  - `same_name: a 特征 with this very name already exists, so these words already are a 引用 of it (same name, same 特征); marking them makes a 主动引用 of it, not a new 特征. Shown so you see it; not put in` / `same_name：已经有叫这个名字的特征，这几个字就是引用它（同名就是同一个特征）；标成特征也是标成它，不会另起一个。只让你看见，不插入`
  - `contained: these words contain the name of this existing 特征. Words with a longer name are a different 特征; to say this one, write its name on its own. Shown so you see it; not put in` / `contained：这几个字里含着这个已有特征的名字。名字不同就是另一个特征；要说的就是它，就单独写它的名字。只让你看见，不插入`
- 给框起名、加属性时看得见已有的那一条（点了就是用它）：
  - `same_name: a 特征 with this very name already exists; using this name uses it (same name, same 特征)` / `same_name：已经有叫这个名字的特征；用这个名字就是用它（同名就是同一个特征）`
  - `contained: the name you typed contains the name of this existing 特征. A different name is a different 特征` / `contained：你敲的名字里含着这个已有特征的名字。名字不同就是另一个特征`
- 两个数：`box×n · attr×m: boxes drawn as this 特征, and boxes recording it as an attribute (all charts and patterns)` / `box×n · attr×m：画成这个特征的框数，和把它记成属性的框数（全部图、全部 pattern）`；`words×n: places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind marks and samples of every pattern)` / `words×n：原话里引用了这个特征的处数（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample）`。
- 特征名按钮（起名候选、看得见已有的）：`definition: <定义原文>` / `definition：<定义原文>`，没写的 `no 定义 yet` / `还没有定义`。
- 代码里新加的名字：`annotate/hints.ts` 的 `FeatureEntry`、`HintScope`、`featureTier`、`seenOf`、`namingHints`、`SEEN_MAX`，`HintPool` 改成 `features` / `lines` / `marked` / `featureList`，`HintItem` 多 `fids`、`box`、`attr`、`peek`、`seen`、`near`；`stores/hintPool.ts`（`pool`、`mappedOf`、`setMappingSource`）；`components/SeenCounts.vue`、`components/seenTips.ts`（`SEEN_KIND_TIP`、`NAMING_KIND_TIP`、`defTip`），`FeatureSeen.vue` 重写（`pickable`）；`annotate/featureRecords.ts` 的 `NamesRead`；testid `<tid>-mark-seen-row`、`feature-seen-row` / `-pick` / `-boxes` / `-words`、`attr-seen-row`，属性 `data-kind`、`data-seen`、`data-peek`。去掉了 `annotate/model.ts` 的 `Suggestion`、`rankSuggestions`。

**本票自己定的（detail）**
- 给框起名的候选，敲了字时仍先按共同字多少排（D4 原值：先按这个 pattern 用到没有分前后；新值：共同字多的在前，一样多的再照 D4；空着时就是 D4）。理由：annotation-path2 spec 5.4 已批的「相近的排最前」照旧有用（敲两个字就把要找的那条顶上来）；同名和名字被包含的另在看得见已有的里列，不靠这层排法。
- 原话编辑器里同名的那一条（`same_name`）只是信息、挑不了，Enter 照常存。理由：字和特征名一样本来就由自动匹配算成引用它，不挑也不会另起；让它挑得走就要拿 Enter 挑，敲完名字按 Enter 存的老习惯会被它吃掉（改之前同名的那条本来就不进列表，Enter 一样是存）。要把它变成主动引用，打 `[` 再挑，或选中它点 `to feature`。
- 选中要标的字时，看得见已有的列在工具行下面，不弹浮着的列表。理由：浮着的列表会盖住 `to feature`（e2e 里点不到）；选中字时本来就没有可挑的，用不着列表的键盘操作。
- `words×n` 是原话里引用了它的处数（认引用的规则，所有 pattern 的 feedback、盲看标记和 sample 合在一个数里），不按三种记录分开写：侧栏窄，三个数挤不下；要细看点数开对照窗。
- 「最近用过」取它在原话里最近一处和最近一个框（按存的先后）里较新的一个。
- 看得见已有的比名字一字不差（英文分大小写）：和认引用、起名时「同名就是同一个特征」同一种比法，大小写不同的本来就是两个特征（审查后从不分大小写改过来）。
- 起名和提示共用一份候选（`stores/hintPool.ts`）：mapping 由 `stores/appLink.ts` 登记进来，候选不反过来导入 appLink（导入会顺带起它的监听，把别的 store 的测试带坏）。

**过渡期的样子（到后面的票为止）**
- 提示里特征那一条右边的数按特征数（主动引用和自动匹配都算），点开的对照窗却按写下的字翻（主动引用写着现在的名字就用它，不然用写着旧名的第一个）；没有主动引用的特征那个数点不开。两边对不上到票 14 为止。光标挨着主动引用时的 `places n` 照旧数亲手标了这几个字的处数（说明书 ⑤ 那一句随之改成这样说，不再说「和提示列表里它右边的数一样」）。

**改了的现行文字**（节选；全文见合回后的文件）
- 分给本票的：`.scratch/annotation-path2/spec.md` 1.11「怎么点」里提示的句子、6.13 作答面板「提示列表的其余规矩」（一列特征、种类 `feature` / `line`、用到的排法、D32、看得见已有的、选中要标的字时在工具行下面、挑特征插主动引用）与 6.13 e2e 一条；`.scratch/annotation-path2/manual.md` ② 起名（全部特征、共同字的在前、用到的排法、看得见已有的）、② 词表共用那一条（起名时看得见已有的）、⑤ 提示（一列、种类、看得见已有的、挑特征是主动引用）；`.scratch/feedback-atom-concept/spec.md` 第 1 节「提示」各条（何时弹出加选中字、触发字一列、列什么怎么排、选、悬停、看得见已有的、防）、agent 默认 D13（换成 D5 的主动引用）。
- 分给别的票、本票跟着改了半句的（字面都只动说提示的那一处）：`.scratch/annotation-path2/spec.md` 5.4 起名的候选排法（表里没分到票；起名的候选本票改的）；`.scratch/annotation-path2/manual.md` ② 放样本「从提示里挑写过的原子和整行」→「挑特征和写过的整行」（票 10 的行）、⑤ 对照窗 `places n` 那一句（票 14 的行，见上「过渡期」）；`.scratch/feedback-atom-concept/spec.md` User Stories 37、79（提示里列的是特征、点了插主动引用）、D5 的提示悬停词 `atom` → `feature`、第 1 节对照窗里「提示列表里原子的处数」→「特征那一条的处数」（票 14 的行）；`path2_web/GLOSSARY.md` 对照窗词条里「提示列表里原子那一条右边的处数」→「提示列表里特征那一条右边的处数（它在原话里有主动引用时，按写下的字开）」（行数不变；整条照定稿改在票 14）。

**审查**（两份报告在 `evidence/13/`）
- 已修：看得见已有的改成名字一字不差（原来英文不分大小写，和认引用对不上）；两个数和种类悬停原来在编辑器和 `FeatureSeen.vue` 各写一份，收成 `SeenCounts.vue` 与 `seenTips.ts`；去掉只转手给 `seenOf` 的 `markHints`；`HintCtx`、`HintSource` 共有的几个字段收成 `HintScope`；`hints.ts` 模块说明去掉「眼下」「照旧」「已不是」这类讲变化的字，只讲现状；e2e 补「最多 5 条」。
- 没改的、各一句理由：`lineDraft` 转出 `hintPool`、`mappedOf` 不算多余的中间人——三个装编辑器的 store 都经它拿同一份候选和 mapping；`HintItem` 不拆成按种类区分的联合类型——模板里按 `kind` / `seen` 分支已经够清楚，拆了每处都要收窄；打 `[` 之后同名的那条挑得走、行上不带两个数——这是挑的模式，悬停里有处数；起名时共同字在前先于 D4 的档、编辑器里同名的只是信息——见上「本票自己定的」；`words×n` 不分三种记录——同上；改了分给别的票的半句——见上「改了的现行文字」，都只动说提示的那一处。

**改了的共享机制，核过的未开始票**：`annotate/hints.ts` 整个候选模型（`HintPool`、`HintItem`、`HintCtx` / `HintSource`，`atom` 种类没有了，新加 `seenOf`、`namingHints`、`featureTier`）；新的 `stores/hintPool.ts`（一份候选，`mappedOf(pattern)`），`stores/appLink.ts` 登记 mapping，`stores/lineDraft.ts` 转出 `mappedOf`，`stores/feedback.ts`、`stores/sampleNote.ts` 的提示来源多 `mapped`；`annotate/featureRecords.ts` 的 `nameSets`、`wordIsNew` 收 `NamesRead`；`annotate/model.ts` 去掉 `rankSuggestions`；`FeatureSeen.vue` 重写，新 `SeenCounts.vue`、`seenTips.ts`；`LinesEditor.vue` 的提示一列、←/→ 换列去掉、选中字时工具行下面的看得见已有的；`BoxPanel.vue` 的起名与属性候选。核了 14～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 14：提示里特征那一条右边的数已经按特征数（`HintItem.places`），点开时按 `HintItem.peek`（一个写下的字）开窗；按特征的对照窗做好后把 `LinesEditor.vue` 里 `${tid}-hint-places` 的开窗换成按特征，没有主动引用的特征也点得开。光标挨着主动引用时的 `places n` 读的是 `HintPool.marked`（按写下的字）。
- 给 15：候选按特征现在的名字现算（同名并一条），改名后自然跟上；看得见已有的只比现在的名字。
- 给 16：「名字被再用时让它看得见」可以接在看得见已有的上：`seenOf` 眼下只比现在的名字，不比旧名；起名的输入框下面就是 `FeatureSeen.vue`（`pickable` 为真），原话编辑器的提示最前面、选中字时工具行下面是同一套 `SeenCounts.vue` 与 `seenTips.ts`。
- 给 17：「用到」已经算上 pattern 定义（`definition_lines`，没有时读纯文字那一份）；`words×n` 和提示的处数只数 feedback、盲看标记、sample 原话里的引用，pattern 定义里的引用要不要算进处数由票 17 定。pattern 定义改用原话编辑器时，`HintSource` 要给 `kind` 与 `mapped`。
- 给 19：提示、起名的界面字里没有「原子」了；代码里 `pickHint` 插进去的仍是存储里的 `atom` 元素（键名不改）。

**用到的定义和后端的对照**（核对一）：现有标注的只读拷贝（经 `read_annotations` 读、mapping 经 `read_mappings` 读，只放会话暂存区，已删）上，`3366278` 与审查修正后的 `3eab64d` 各跑一次、输出相同：前端 new_step 用到 7 个、后端 7 个，逐个相同；另有 9 个还没建特征记录的说法前端也算用到（后端认的是特征记录，补建后两边相同）。同一份拷贝上：「持续阴跌」原话里 8 处、框 0、属性 0；敲「不稳定」看得见「稳定」（框 0、属性 0、原话里 4 处）。

**`FU-V10`**：本票是家。上线后每轮定格时记一笔（特征在原话里有没有被复用、没定义的推断是否反复重打），照 `AF-A1`、`AF-A2` 的判据；本票只交付提示与看得见已有的，没验。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只拷到会话暂存区只读核对（审查修正后重跑一次），拷贝已删。e2e、截图都用临时后端加临时标注目录；只有上面那条 `columns.spec.ts` 的读请求打到了 8001，连接被拒绝，没读到、没写。临时 playwright 配置（系统 Chrome、端口 5313）只在 worktree 里，没入库，已删。

**未安排人审：** 提示排得顺不顺手、「看得见已有的」那几条看不看得清（截图 `evidence/13/box-naming-seen.png`、`feature-hints-seen.png`、`mark-seen.png`、`feedback-hints-list.png`）；新文字 `same_name`、`contained`、`box×n · attr×m`、`words×n` 与上面的悬停；起名时共同字在前先于 D4 的档、原话里同名的那条只是信息这两条自己定的；原因：没有建在它上面、会要返工的步骤，日常使用就看得出，界面不对只改界面。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
