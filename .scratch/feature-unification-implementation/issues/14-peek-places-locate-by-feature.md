# 对照窗、`places`、`locate` 按特征

Status: ready-for-agent
Progress: done
Claimed: 2026-12-07 parallel-tickets ticket-14 @ worktree impl/14-peek-places-locate-by-feature
Blocked by: 10, 12

## Purpose

想看「别处说到这个特征时是什么走势」时，系统按名字认上的那些处也翻得到，不只是亲手标过的。

## Source

- spec `.scratch/feature-unification/spec.md`：第 8 节「对照窗、`places`、`locate`」一条；D3；「上线时同步改 · 词表」里 `path2_web/GLOSSARY.md` 对照窗词条。
- 现状：对照窗、`places`、`locate` 都按原子的字找。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **翻的是引用这个特征的每一条记录**：主动引用和自动匹配都算，退出的不算；只列引用它的那句原话，图上只标这一处引用指的范围。
- **这个特征的框先不翻进对照窗**（D3）；之后要翻进来，对照窗词条得补一句。
- 对照窗是只读的：不离开当前的图、不动草稿（现有做法不变）；唯一的例外是盲看标记上的引用能在窗里逐处退出、再点恢复，原话不动（票 09 做的，Q02）。
- 认哪一处引用了谁只用票 01 的规则。

## What to build

- 对照窗的三个入口换成按特征：光标挨着一处引用时、提示列表里特征那一条、特征组组头。
- `places n` 数的是引用这个特征的处数；`locate` 找到侧栏里这个特征的那一组。
- 文字（随本票改）：`path2_web/GLOSSARY.md` 对照窗词条照定稿改；`.scratch/annotation-path2/spec.md` 6.13 作答面板里 `locate` 的句子；`.scratch/annotation-path2/manual.md` ⑤ 里对照窗、`locate` 的句子；`.scratch/feedback-atom-concept/spec.md` 第 1 节 `locate`、对照窗。

## Scope and exclusions

- 不改对照窗的窗口本身（拖动、调大小、缩放）。
- 侧栏分组在票 12，是本票的前置：特征组组头这个入口、`locate` 要找的只有自动匹配的特征那一组，都是它建出来的。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 一个特征有两处主动引用、两处自动匹配、一处退出：对照窗翻得到四处，退出的那处不在；`places` 是 4。
- 每一处只列引用它的那句原话，图上只标这一处的范围。
- 三个入口各一例打得开同一个特征的对照窗；光标挨着一处自动匹配上的字时也打得开。
- `locate` 把侧栏滚到这个特征的那一组并展开。
- 这个特征的框不出现在对照窗里。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：翻起来顺不顺手；原因：没有建在它上面的步骤，日常使用就看得出；新文字列进完成记录。

## Validation responsibility

- 无。

## 完成记录

2026-12-07 ticket-14。合回：`ec6603e9aa0d5c4ceb3c5581f6b36bfba41db5e0`（分支 `impl/14-peek-places-locate-by-feature`；全量、构建和最终一轮 e2e 都在 `7cc0846` 上，之后只改了 `.scratch` 下的测试记录）。证据在 `evidence/14/`：截图 `feature-peek-auto.png`（翻到只靠自动匹配引用的那一处）、`feature-peek-blind.png`（盲看标记上退掉后照列在窗里）；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**看得到的做法**
- 对照窗按特征翻：「这个特征」按名字认，和侧栏特征组同一种认法——认出了特征的引用算那个特征现在的名字，同名的几条算一个，写着改名前旧名的主动引用照名字历史认到它；还没建特征记录的主动引用按它的字。翻的是原话引用了它的每一条记录：主动引用和自动匹配都算，退出的不算；所有 pattern 的 feedback、盲看标记、sample；没带 lines 的旧写法记录也算（按 note 的换行拆成几行列出）。这个特征的框、pattern 定义、特征定义、框的 note 不翻。
- 窗里：页头写特征名（用户起的名字，浅灰底），只列引用了它的那几行；原话照认引用的规则画（主动引用灰底、自动匹配画线、退出划横线，哪个特征的都画，同原话编辑器）；图上只标列出的那几行里的引用指的范围（现象时段 → 行首 node 存下的范围 → 记录的日期范围）。
- 三个入口都打开同一个特征的窗：原话编辑器里光标挨着一处引用时的 `places n`（主动引用，或画着线的自动匹配都行；n 是这个特征被引用的处数）、提示列表里特征那一条右边的处数（不为 0 就能点，只有自动匹配的特征也能点）、侧栏特征组组头的 `places`（只靠自动匹配成的组也有了）。
- `locate`：光标挨着自动匹配上的字也能用，落到这个特征的组（展开、滚到看得见、闪一下）。
- 盲看标记：这个特征的引用在某条盲看标记上全退了的，照样列在窗里（划着线，点它恢复），不算进 `places n`；所以窗里的「共几处」可能比 `places n` 多，页头 `k/n` 的悬停写明。自己挑的反馈、样本里退掉的不列（在原话编辑器里恢复）。

**验收逐条**（都在临时后端加临时标注目录上）
- 两处主动引用、两处自动匹配、一处退出：窗里翻到四处（A、B、C、S），退出的 E 不在，`places 4`：e2e `feature-peek.spec.ts` 第 1 条；单测 `annotate.atom-peek.spec.ts`「翻哪几处、怎么排」。
- 每一处只列引用它的那句原话（A 两行只列第一行），图上只标这一处的范围（A 现象时段实线、B 日期范围、C 行首 step 那批候选合成一段、S 样本日）：同上第 1 条。
- 三个入口各一例打开同一个特征的窗，光标挨着自动匹配上的字也打得开：同文件第 2 条（另有 `feedback-atom-peek.spec.ts` 对只标了、没有特征记录的说法跑三个入口）；单测 `components.lines-editor-places.spec.ts`、`components.feedback-page.spec.ts`。
- `locate` 把侧栏滚到这个特征的那一组并展开（先收起那一组，光标挨着自动匹配上的字点 `locate`）：同文件第 2 条。
- 这个特征的框不出现在窗里：框 K 画成 F、压着 B 那一天，窗里 B 只有日期范围一个标记、没有画框的系列：同文件第 1 条。D3（「待验证 · 检查」）照原值，由这一条查过。
- 盲看标记（票面继承方向的例外）：在窗里退掉 BL 上的一处，`places 5` → `4`，BL 照旧列在窗里；关窗重开还在，点它恢复，`places` 回到 5：同文件第 3 条（截图 `feature-peek-blind.png`）。
- 词条与文档照定稿改了（见下）；新上的固定文字没有（按钮还是 `places`、`locate`），改了的悬停见下。
- 构建、类型检查、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的已知失败；e2e 24 个文件 99 条过，另 `columns.spec.ts` 排掉直连 8001 的一条后 6 条过。

**改了的悬停（中英两版；没有新上的固定文字）**
- 对照窗页头特征名：`the places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind marks and samples of every pattern), one at a time, read-only (on a blind mark, a 引用 can be taken out or brought back one place at a time). Drag this bar to move the window, drag its bottom-right corner to resize` / `原话里引用了这个特征的各处（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample），一处一处翻着看，只读（盲看标记上的引用可以逐处退出、恢复）。按住这一条拖动窗口，拖右下角调大小`
- 对照窗 `k/n`：`which place / how many: the current pattern first, then by symbol and date. A blind mark whose 引用 of this 特征 were all taken out is listed too, so it can be brought back here; it is not counted in places n` / `第几处 / 共几处：当前 pattern 的在前，再按股票、日期。盲看标记上这个特征的引用全退了的也列着，好在这里恢复；它不算进 places n`
- 对照窗图上的框（股票与日期悬停的末段）：`the frame on the chart is the range the 引用 on the lines shown point at (boxes of this 特征 are not drawn). stretch: the 现象时段 declared on its line (solid). A node name: that node of the line's 行首, as saved when this place was written; wider than the 引用 itself (dashed). range: the dates of this place, used when the line has neither (dashed). The app is not run for this window` / `图上的框是列出的那几行里的引用指的范围（这个特征的框不画）。stretch：它那一行声明的现象时段（实线）。node 名：那一行行首的这个 node，写下这一处时存的范围，比引用本身指的宽（虚线）。range：这一处的日期范围，那一行两样都没有时才用（虚线）。不为这个窗跑 app`
- 对照窗 `none`：`no place has a 引用 of this 特征 any more` / `已经没有地方引用这个特征`
- 编辑器 `places n`：`places n: open the 对照窗 of the 特征 that the 引用 the cursor is next to points at: the n places whose own words have a 引用 of it (主动引用 or 自动匹配; feedback, blind marks and samples of every pattern), one at a time beside the chart, read-only (on a blind mark, a 引用 can be taken out or brought back one place at a time); this panel stays as it is` / `places n：打开光标挨着的那处引用指的特征的对照窗：原话里引用了它的 n 处（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample），在图旁边一处一处翻着看，只读（盲看标记上的引用可以逐处退出、恢复）；这个面板原样不动`
- 编辑器 `places`（没挨着引用）：`places: with the cursor next to a 引用, look through the places with a 引用 of its 特征` / `places：光标挨着一处引用时，翻看引用了它指的特征的各处`
- 编辑器 `places 0`：`places 0: no saved place has a 引用 of this 特征 in its own words yet` / `places 0：这个特征还没在哪一处存下的原话里被引用过`
- 编辑器 `locate`：`locate: show the group of the 特征 that the 引用 the cursor is next to points at on the feedback page of the 标注侧栏 (expanded and scrolled into view), where the whole group can be handled (all to text); this panel stays as it is` / `locate：在标注侧栏的 feedback 页找到光标挨着的那处引用指的特征的那一组（展开、滚到看得见），整组的处理（all to text）在那里；这个面板原样不动`
- 编辑器 `locate`（没挨着引用）：`locate: with the cursor next to a 引用, find the group of its 特征 on the feedback page of the 标注侧栏` / `locate：光标挨着一处引用时，在标注侧栏的 feedback 页找到它指的特征的那一组`
- 编辑器 `locate`（没有组）：`locate: this 特征 has no group on the 标注侧栏: it groups the feedback of the current pattern that you picked, and none of those saved has a 引用 of it yet` / `locate：这个特征在标注侧栏没有组：标注侧栏只按当前 pattern 里你自己挑的 feedback 成组，存下的那些里还没有引用它的`
- 提示列表里特征那一条右边的处数：`click to open the 对照窗 of this 特征: the places whose own words have a 引用 of it (主动引用 or 自动匹配); it is not put in` / `点一下打开这个特征的对照窗：原话里引用了它的各处（主动引用和自动匹配都算）；不把它放进来`
- 侧栏特征组组头 `places`：`places: look through the places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind marks and samples of every pattern) one at a time, in a window beside the chart; read-only (on a blind mark, a 引用 can be taken out or brought back one place at a time); the 主图 and an open panel stay as they are` / `places：在图旁边的小窗里一处一处翻看原话引用了这个特征的各处（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample）；只读（盲看标记上的引用可以逐处退出、恢复），主图和开着的面板都不动`
- 代码里改了的名字：编辑器的宿主参数 `openPlaces` 换成 `places`（`count`、`open` 两样，收一处引用的字或特征名）；工具行 `places`、`locate` 按钮的 `data-atom` 改成 `data-word`；对照窗根元素 `data-atom` 改成 `data-feature`，页头 testid `peek-atom` 改成 `peek-feature`；store 的 `atom` 改成 `name`，新加 `countOf`、`refs`；`annotate/atomPeek.ts` 新加 `peekCounts`、`peekLineNos`、`mentionsFeature`、`PeekRefs`，去掉 `usesAtom`、`atomLineNos`；`annotate/feedback.ts` 新加 `mentionName`、`wordName`；去掉票 13 的过渡件 `HintPool.marked`、`FeatureEntry.peek` / `HintItem.peek`、`data-peek`。文件名、store 名 `atomPeek` 照旧（名字的扫除在票 19）。

**本票自己定的（detail）**
- 盲看标记里这个特征的引用全退了的照列、不算处数。票面两句并排：继承方向「对照窗是只读的…唯一的例外是盲看标记上的引用能在窗里逐处退出、再点恢复」；验收「一处退出：对照窗翻得到四处，退出的那处不在；`places` 是 4」。盲看标记的原话只在对照窗里显示（票 09），窗每次打开重排，退掉的要是不列，关窗之后就再也看不见、恢复不了（规格第 4 节「退掉的在页面上看得出，能恢复」）；所以只对盲看标记照列，自己挑的反馈、样本里退掉的不列（验收那一例退的是自己挑的反馈）。列进来的那几处，退掉的那一行连同它的范围也画在图上。这把票 09「限制」第 2 条（盲看标记里退掉的原子照旧算一处）改成了「照列、不算处数」；第 1 条也松了：盲看标记上别的特征的字，现在从那个特征自己的窗进去就能退。
- 窗里的原话照认引用的规则画所有特征的引用（只靠自动匹配进窗的那一处要看得出是哪几个字），只有盲看标记上的能点。
- 没带 lines 的旧写法记录也进窗（按 note 的换行拆行），让窗里算数的处数和提示列表里这个特征的处数逐个相等（单测核了候选里每个特征）。今天标注里没有这种记录。
- 编辑器工具行的 `places`、`locate` 认光标挨着的一处引用：主动引用或自动匹配上的特征名，取法同 `spanAt`，退出的不算；`places` 按钮只要宿主给了就显示（原来还要有提示列表的来源）。
- 页头的特征名用浅灰底（用户的字，同侧栏组头），不再照原话里主动引用的中灰底。

**没改的坏味道（各一句理由）**
- e2e `feature-peek.spec.ts` 照抄 `feedback-atom-peek.spec.ts` 的助手：仓库各 e2e 都自带助手（票 09、13 同样的理由）。
- `noteLines` 和 `recordMentionLines` 里各拆一次 note：一个要窗里显示的行（AnnLine），一个要认引用的输入，形状不同，各两三行。
- `FeedbackPanel.vue`、`SamplePanel.vue` 各写一份 `places`：只差「先翻到别处」用的是哪条记录的编号，和原来各写一份 `openPlaces` 一样。
- `mentionsFeature` 只有测试用：它就是「算不算这个特征的一处」的定义，测试要靠它核「窗里多出来的只有盲看标记」。
- 规范审查 (a) 第 2 条（两份 spec 里新写的「12-07 改」）：没改。这两份 spec 逐条带日期出处是它们的既有写法（周围是「12-06 加」「12-06 改」，票 09～13 也这样写），去掉反而和同一节别的条款对不上。

**限制**
1. 刚在一行里敲完一个和特征名一样的字、想点 `places` 或 `locate` 时，提示列表（`same_name` 那一条）浮在这一行下面；这一行是最后一行时会盖住工具行，得先按一下 Esc 收起。提示浮层是票 13 的做法，本票没改；e2e 里也是先按 Esc。
2. 开着窗时去 `features` 页改名，窗还记着打开那一刻的名字：页头是旧名、各处列不出行，关了重开才对。
3. 没标的字退出之后，那个特征又改了名：这一处退出认不到新名字上，进不了新名字的窗（盲看标记上这样退掉的，就没有窗能恢复它）。今天盲看标记 0 条。
4. 页头 `k/n` 的 n 有时比 `places n` 多（多的是盲看标记上全退了的），悬停写明。

**改了的现行文字**（新文字，节选；全文见合回后的文件）
- `path2_web/GLOSSARY.md` 对照窗词条照 spec「上线时同步改」定稿改（行数不变，词头仍 32 个，词条里不再有「原子」）；票 13 留下的「（它在原话里有主动引用时，按写下的字开）」去掉了。
- `.scratch/annotation-path2/spec.md`：1.11「怎么点」里对照窗一段改成「光标挨着一处引用时（主动引用，或画着线的自动匹配）点 `to text` 右边的 `places n`（n 是这处引用指的特征被引用的处数），或点提示列表里特征那一条右边的处数，打开这个特征的对照窗（12-07 改成按特征，…第 8 节…）：…一处一处翻原话引用了这个特征的地方（主动引用和自动匹配都算、退出的不算，主动引用写着旧名的照名字历史认到它；…盲看标记里它的引用全退了的也列着、不算处数，好在窗里恢复；这个特征的框不翻），页头一行写特征名…，下面只列引用了这个特征的那几行原话（…主动引用、画线的自动匹配、退出照原话编辑器里的样子画；…），…只标列出的那几行里的引用指的范围」；6.13 作答面板提示列表「特征那一条右边的处数不为 0 时能点，打开这个特征的对照窗（12-07 改）」；6.13 作答面板 `locate`「光标挨着一处引用（主动引用，或画着线的自动匹配）、它指的特征在侧栏有组时可点，定位到侧栏 `feedback` 页里这个特征的那一组…没有组（这个特征只在样本、盲看标记、别的 pattern 里被引用过，或还没存）时是灰的」；侧栏组头 `places`「打开这个特征的对照窗（…12-07 改成按特征，只有自动匹配的组也有）」；从面板定位过来「那处引用指的特征的组展开」。
- `.scratch/annotation-path2/manual.md` ⑤：对照窗一段改成「同一个特征在别处是怎么说的…把光标放在一处引用旁边（…亲手标的、和特征名一字不差画着线的都行，划了横线退掉的不算），点 `to text` 右边的 `places n`——n 是这个特征被引用了几处（…退掉的不算；亲手标着它改名前旧名的也算它；…）。提示列表里特征那一条右边的数也能点…回头审一组时，用侧栏 `feedback` 页特征组组头的 `places`。三个地方打开的是同一个窗」，页头写特征名、只列引用了它的那句原话（这个特征的框不画进来），并加「为了能恢复，盲看标记上这个特征退掉了的那几处照样列在窗里（划着线），只是不算进 `places n`：所以窗里的『共几处』有时比 `places n` 多。别处退掉的不列，它们在原话编辑器里恢复」；`locate` 一句改成光标放在一处引用旁边（亲手标的、画着线的都行）、找这个特征的那一组；侧栏 `places` 一句改成「打开这个特征的对照窗（…只被自动匹配上的组也有）」。
- `.scratch/feedback-atom-concept/spec.md` 第 1 节：「定位到侧栏」改成光标挨着一处引用、落到它指的特征的组；「对照窗」改成按特征（三个入口、翻哪些、盲看标记全退了的照列不算处数、框不翻、页头写特征名、只列引用它的行），「防」一句「同一个原子」改「同一个特征」；第 7 节组头 `places`「打开这个特征的对照窗（第 1 节；只有自动匹配的组也有，12-07 改）」。
- 票 12、13 留下的过渡说法（「按写下的字开」「只有自动匹配的组没有」「眼下只翻亲手标的」「亲手标了这几个字的处数」）在上面几处一并改掉；已关的票、审查报告不动。

**审查**（两份报告在 `evidence/14/`）
- 已修：`locate` 三条悬停里的「侧栏」写成词表第一名称「标注侧栏」；认引用要的两样只留 `groupRefsOf`（去掉重复的 `peekRefsOf`）；编辑器里「一行里的各处引用」收成一个函数 `mentionSpans`，`to text` 与 `places` / `locate` 共用，`curRef` 改名 `curMention`（和认引用的 `refs` 不撞名）；说明书与两份 spec 里「写着旧名的也算」写清是亲手标着旧名的主动引用（没标的旧名不认）。
- 没改的见上「没改的坏味道」。规格审查建议为盲看标记那一条开问题文件，请用户定词条补不补一句；没开（不挡本票，也不挡后面的票），改成放进下面「未安排人审」，附一句可直接采纳的补句。

**改了的共享机制，核过的未开始票**：`annotate/atomPeek.ts`（翻哪几处、处数、列哪几行、原话分段都改成按特征，入参多了认引用要的特征清单与名字历史）；`stores/atomPeek.ts`（按一处引用的字或特征名打开，`countOf`）；`annotate/feedback.ts` 的 `mentionName`、`wordName`、`groupRefsOf` 的返回类型；`annotate/hints.ts` 去掉 `marked`、`peek`；`LinesEditor.vue` 的宿主参数 `places`。核了 15～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 15、16：对照窗打开时记下的是特征名；改名、合并之后开着的窗不会跟着换（限制第 2 条），做改名、合并时可以顺手关窗或按编号重认。窗按特征名认，写着旧名的主动引用已经照名字历史认到现名（`wordName`、`mentionName`）。
- 给 17、18：窗只翻 feedback、盲看标记、sample；pattern 定义、特征定义、框的 note 里的引用不进窗，要不要进由那两张票定。
- 给 19：`atomPeek`、`atomLocate`、`peek-body-atom`（主动引用那一段的 testid）这些名字留给扫除。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。没读真标注（本票没有拿真标注核数的验收）；e2e 都用临时后端加临时标注目录；临时 playwright 配置（系统 Chrome、端口 5314）只在 worktree 里，没入库，已删。

**未安排人审：** 翻起来顺不顺手（截图 `evidence/14/feature-peek-auto.png`、`feature-peek-blind.png`）；改了的悬停见上；本票自己定的「盲看标记上全退了的照列、不算处数」——词条定稿没写到这一类，要补的话可以在词条「翻的是引用这个特征的每一条记录（所有 pattern 的反馈、盲看标记和样本）」后面加一句「盲看标记上它的引用全退了的也列着、不算处数，好在窗里恢复」，补不补由你定；限制第 1 条（刚敲完特征名时提示浮层盖住工具行，先按 Esc）。原因：没有建在它上面的步骤，日常使用就看得出，界面不对只改界面。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 2026-12-06 question-Q02：照 Q02 批准的修订措辞改写（继承方向「对照窗是只读的」一条加上盲看标记的例外）。
