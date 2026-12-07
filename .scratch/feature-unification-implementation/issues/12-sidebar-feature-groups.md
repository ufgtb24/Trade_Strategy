# 侧栏 `feedback` 页按特征分组

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-12 @ worktree impl/12-sidebar-feature-groups
Blocked by: 10

## Purpose

同一件事的各处反馈排在一起，不管这一处是用户亲手标的还是系统按名字认上的。

## Source

- spec `.scratch/feature-unification/spec.md`：第 8 节「侧栏 `feedback` 页按特征分组」「组头的 `rename` 与 `all to text`」；D1、D9、D30；第 14 节「侧栏 `feedback` 页换成按特征分组」一行；「上线时同步改 · 词表」里 `path2_web/GLOSSARY.md` issue 词条；`FU-V9`。
- 现状：侧栏按原子的字成组，只有主动引用进组；浏览器里按组键记着各组的收起状态。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **分组键是特征**；一行里没有引用时按这一行成组；一处的原话里引用了几个特征就同时算进几组，主动引用和自动匹配都算，退出的不算。
- **组头计数、颜色按处算、排序照现行规则**，不重新设计。
- **字面不同的特征仍分两组**，系统不代合；想并由用户用特征合并。
- D1、D30 是 `owned`：分组依据变了、各组收起状态不带过来，票 09 合回前已告诉用户；收起状态不迁移，从全部展开起。
- 认哪一处引用了谁只用票 01 的规则。

## What to build

- 侧栏 `feedback` 页的分组换成按特征：组头写特征名（用户内容，浅灰底），后面照旧是处数、在买数、没评数；组的种类 `feature` / `line`（D1）。
- 组里主动引用的处和自动匹配的处看得出区别。
- 只有自动匹配、没有主动引用的特征也成组；组头照样有 `all to text`，并在自动匹配关着时显示 `auto_match: false`（D9）。
- 浏览器里旧的收起状态不读，换成按特征后从全部展开起（D30）。
- 文字（随本票改）：`path2_web/GLOSSARY.md` issue 词条照定稿改；`.scratch/annotation-path2/spec.md` 6.13 侧栏 `feedback` 页；`.scratch/annotation-path2/manual.md` ⑤ 图上和侧栏；`.scratch/feedback-atom-concept/spec.md` 第 4 节「分组键只用原子」、第 7 节分组那几句、第 14 节加一行、Solution 与 User Stories 里说侧栏的各句、「上线时同步改」注明 issue 词条再由新 spec 换一次。

## Scope and exclusions

- 组头的 `rename` 改成特征改名在票 15；对照窗与 `locate` 在票 14。
- 不加「按 node 再分」之类的新分组键（那是 `FU-V9` 不过时问用户的事）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 一处原话里引用了两个特征：同时出现在两组，两组的处数各加一。
- 自动匹配的处进组并和主动引用的处看得出区别；退出的一处不进组；没有引用的行按行成组。
- 只有自动匹配的特征成组（在现有标注的拷贝上，spec 量的是派发 7 处、底部平稳 1 处，先重数）。
- 对一个只有自动匹配的特征点组头的 `all to text`：组没了，组头或特征页显示 `auto_match: false`，重开后组回来。
- 浏览器里预置旧的收起状态：页面不报错，各组从展开起。
- 组头计数、颜色、排序和现行规则一致（现有测试改成按特征后照过）。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：分组后顺不顺手、两种处在你眼里分不分得开；原因：反馈本身不变，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V9`：本票是家；由上线后第一个「同一特征的引用落在不同 node 或时段上」的组出现时验。

## 完成记录

2026-12-07 ticket-12。合回：`8113c352fd6dd5ac7e85b3927ef8d404253536e5`（分支 `impl/12-sidebar-feature-groups`；全量、构建和审查后的 e2e 都在 `b9232ca` 上，之后只加了 `.scratch` 下的测试记录）。证据在 `evidence/12/`：现有标注拷贝上的侧栏核对 `sidebar_on_copy.spec.ts` 与结果 `sidebar_on_copy.json`；截图 `feature-groups-sidebar.png`、`feedback-groups-sidebar.png`、`feedback-groups-collapsed.png`；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**合回之后要告诉用户的（D1、D30，这里重说一遍）**
- 侧栏 `feedback` 页的分组依据从原子换成了特征：一个特征一组，一处的原话里引用了几个特征就同时在几组，你亲手标的（主动引用）和字跟特征名一样被自动匹配上的都算，退出的不算；只被自动匹配上、没人亲手标过的特征也有一组。今天的标注上多出两组只靠自动匹配的：「派发」7 处、「底部平稳」1 处。反馈本身一个字不变。
- 浏览器里记着的各组收起状态没带过来：换成按特征后从全部展开起（换一个浏览器、清过浏览器存的东西也是展开起；想收起就点页头 `collapse all`，之后照旧记在这个浏览器里）。
- 新版第一次保存之前，原话里标过、还没建特征记录的 9 个说法按标的字成组；存过一次（随便存点什么）补建之后就是那 9 个特征的组，组名、处数都不变（在现有标注的拷贝上核过）。

**看得到的做法**
- 组头：特征组一行，`feature` 后面是特征名（浅灰底），后面照旧是 `places`、`matched`、`unjudged`；按行成的组 `line`；旧写法（一段 note 加 node）照旧一个 issue 一组。组头计数、颜色按处算、排序照现行规则，没动。
- 组里只靠自动匹配引用这个特征的那一处（这一处里没有它的主动引用），日期后面多一个 `auto`；亲手标的那几处没有。侧栏默认宽度下，带 `auto` 的那几行 `edit` / `delete` 会折到第二行（截图 `feature-groups-sidebar.png`）。
- 写着旧名的主动引用（特征在 `features` 页改过名）照名字历史进现在那个特征的组；同名的两条特征是一组；字面不同的特征仍分两组，不替用户合并。
- 组头 `all to text` 按特征做：退回这个特征的全部主动引用（写着现在名字的、写着旧名的都退），并关掉它的自动匹配；确认行四类数的是主动引用了它的处数。只有自动匹配的特征，四类都是 0，`confirm` 只关自动匹配：组没了，图上方 `to text 派发 places 0 auto_match: false undo`，`features` 页上它显示 `auto_match: false`，点了重开、组回来。
- 组头 `auto_match: false`（D9）：特征的自动匹配关着、原话里又亲手标了它时在组头下显示，点了重开；开着时不显示。
- `places`：按写下的字开对照窗（对照窗按特征在票 14），用特征名；主动引用都写着旧名时用那个旧名。只靠自动匹配成的组没有 `places`。
- `locate`（反馈面板）：光标挨着的主动引用落进它指的那个特征的组，定位到那一组。
- 收起状态：浏览器里存的 feedback 页带一项 `by: 'feature'`，没有它的（按原子分组时存的）连同基线一起不读，从全部展开起；`features` 页的收起状态照旧读。

**验收逐条**（都在临时后端加临时标注目录上，除注明的以外）
- 一处原话里引用了两个特征（一个主动引用、一个自动匹配）同时在两组、两组的处数各加一：e2e `feedback-feature-groups.spec.ts` 第 1 条；单测 `annotate.feedback-groups.spec.ts`、组件测试 `components.feedback-page.spec.ts`「按特征分组」。
- 自动匹配的处进组并带 `auto`、主动引用的处没有；退出的一处不进组（只有退出的一行按行成组）；没有引用的行按行成组：同上第 1 条。
- 只有自动匹配的特征成组：同上第 1 条（例子标注里的「放量」）；在现有标注的拷贝上先重数：feedback 里只靠自动匹配的组「派发」7 处（7 处都是自动匹配）、「底部平稳」1 处，和 spec 的数一样；另有 9 个按标的字成的组（阶跃阶段涨幅过大 7、持续阴跌 8、回吐比例太大 4、持续放量 4、稳定 2、大阴线 2、阶跃上涨耗时较久 2、进入平台以来已经经历大幅上涨 1、连续阴线 1）和 5 个按行成的组；补建后组不变、都接上特征（`sidebar_on_copy.json`，页面读的；另用后端认引用的规则只读重数一次，处数逐组相同）。
- 对只有自动匹配的特征点组头 `all to text`：组没了，`features` 页显示 `auto_match: false`，重开后组回来：e2e 同文件第 2 条；组件测试「只有自动匹配的特征」一条（含撤销后组回来）。
- 浏览器里预置按原子分组时的收起状态（基线收起、逐组例外）：页面不报错、各组从展开起：e2e 同文件第 3 条；组件测试「收起与展开」；`stores.item-collapse.spec.ts`。
- 组头计数、颜色、排序和现行规则一致：现有的组件测试与 e2e `feedback-groups.spec.ts` 改成按特征后照过。
- 词条与文档照定稿改了（见下「改了的现行文字」）；新上的固定文字与悬停见下。
- 构建、类型检查、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的已知失败。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：`feature`（组的种类，原来是 `atom`）、`auto`（行上的标记，存在页面里的 `data-mention` 写 `auto_matched` / `marked`）。D10 列的是 `feature` / `line`；`auto` 是本票加的，交用户过目。
- `feature`：`feature: every place whose lines have a 引用 of this 特征 (主动引用 or 自动匹配), whatever node or days each line is on` / `feature：原话里引用了这个特征的每一处（主动引用和自动匹配都算），不管每一行说的是哪个 node、哪几天`
- `line`：`line: a line with no 引用, grouped as a whole (the places sharing it)` / `line：没有引用的一行，整行成一组（共享它的几处）`
- 特征组的 `places n`：`places with a 引用 of this 特征` / `引用了这个特征的处数`
- `auto`：`auto: this place has this 特征 only by 自动匹配 (words equal to its name, not marked by hand)` / `auto：这一处只是自动匹配上了这个特征（字和它的名字一样，没亲手标）`
- `all to text`：`all to text: turn every 主动引用 of this 特征 back into plain words (feedback of every pattern, sample notes); the words stay as they are. Blind marks cannot be changed and keep them. Also turns off the 自动匹配 of its 特征, so the words left do not count again by themselves. Shows the counts first and asks; the last one can be undone` / `all to text：把这个特征的主动引用在所有地方（所有 pattern 的 feedback、sample 的 note）一起退回普通文字，字不动；盲看标记改不了，照原样留着。同时关掉它那个特征的自动匹配，留下的字不会再被自己认回去。先列出各处的数、问一下；最近这一次可以撤销`
- 确认行：`group`：`places in this group with a 主动引用 of this 特征 (feedback of the current pattern); places with it only by 自动匹配 are not counted` / `这一组里主动引用了这个特征的处数（当前 pattern 的 feedback）；只是自动匹配上的不算`；`samples`：`samples whose note has a 主动引用 of this 特征 (every pattern)` / `note 里主动引用了这个特征的 sample 数（不分 pattern）`；`other_patterns`：`feedback of other patterns with a 主动引用 of this 特征` / `别的 pattern 里主动引用了这个特征的 feedback 数`；`blind_kept`：`blind marks with a 主动引用 of this 特征: they cannot be changed once made, so they keep it` / `主动引用了这个特征的盲看标记数：盲看标记创建后不能改，照原样留着`
- 代码里新加的名字：`FeedbackGroup` 的种类 `feature`、`fids`、`autoOnly`；`GroupRefs`、`groupRefsOf`、`wordGroupKey`（`annotate/feedback.ts`）；`markedWordsOf`、`toTextWords`（`annotate/featureRecords.ts`）；`atomToText(atom, fids)` 多一个参数；testid `feedback-row-auto`，属性 `data-kind`（组）、`data-mention`（行）；浏览器存储 feedback 页多一项 `by: 'feature'`。

**本票自己定的（detail）**
- 组名按特征现在的名字取（`feature:<名字>`），不按编号：同名的两条自然是一组；还没建特征记录的主动引用按标的字成组、组名和补建之后一样，第一次保存前后侧栏不跳。代价：特征改名后它的组是新的一组，单独收起过的那一组跟页头的 `collapse all` / `expand all` 走（改名在票 15）。
- 还没建特征记录的主动引用按标的字成组（种类同样写 `feature`）。会话侧 `heads.py` 的 `group_places` 把这种行按行成组，两边只在这里不同；今天标注里它们都在新版第一次保存前，存过一次就没有了。
- 旧写法（一段 note、没有 lines）的反馈照旧一个 issue 一组，note 里写着特征名也不进特征组：同会话侧 `group_places`，也同词条定稿「旧反馈的 issue……照旧算一组」。今天标注里 0 条。
- 行上的标记用 `auto`，不写全 `auto_matched`：侧栏窄，写全时 `edit` / `delete` 几乎每行都折行。
- 只靠自动匹配成的组不给 `places`（对照窗眼下按写下的字翻主动引用，翻不到它们）；有主动引用的组按特征名开窗，主动引用都写着旧名时用那个旧名（审查 spec 第 (c)1 条：改之前组按写下的字分，旧名的那组能翻到，不能退回去）。
- `all to text` 对特征组退回它的全部主动引用（现在的名字和照名字历史认到它的旧名），不只按组上的字：不然写着旧名的几处退不掉，组也不会消失。
- feedback 页收起状态的初始值从「收起」改成「展开」，新打开的浏览器也展开（审查 spec 第 (b)2 条）。理由：从来没点过收起的浏览器里没有存下的值，要是新浏览器照旧初始收起，用户这台没点过的浏览器升级后也是收起的，做不到 D30 的「从全部展开起」。
- `locate` 先照认引用的规则把光标挨着的字认到特征、找那个特征的组（`wordGroupKey`），组在侧栏才去；按特征的对照窗、`places n` 在票 14。

**过渡期的样子（到后面的票为止）**
- 组头 `places` 与对照窗按写下的字翻：一个特征的主动引用写着两种字（现在的名字和旧名）时只翻写着现在名字的；只靠自动匹配成的组没有 `places`（票 14）。
- 组头 `rename` 仍点不了（票 15）；它的悬停和改字那一行的说明还写「原子」，`places` 的悬停也是（票 14、19）。

**改了的现行文字**（节选；全文见合回后的文件）
- `path2_web/GLOSSARY.md` issue 词条照 spec「上线时同步改」逐字改（行数不变，后面的行号不动）；同文件对照窗词条里「侧栏 `feedback` 页原子组组头的 `places`」改成「特征组组头」（这半句原属票 14 的改写，组的名字在本票换了，跟着改；和票 14 的定稿同字）。
- `.scratch/annotation-path2/spec.md` 6.13 侧栏 `feedback` 页：第一条改成「按特征分组（12-07 改……）：一个特征一组，一处的原话里引用了几个特征（主动引用和自动匹配都算，退出的不算）就同时算进几组；只有自动匹配、没有主动引用的特征也成组；写着旧名的主动引用照名字历史认到现在那个特征，进它的组；同名的几条特征是一组；还没有特征记录的主动引用（新版第一次保存补建之前）按它的字成组……；旧反馈照旧一个旧 issue 算一组……。分法同会话侧摘要的按特征分组（……会话那边按特征编号称呼一组），页面上的组就是会话报告里的组；只有还没有特征记录的主动引用两边不同……。字面不同的特征仍分两组显示，不做页面合并；想并就用特征合并」；组头一条 `atom` 改 `feature`、行上只靠自动匹配的那一处多一个 `auto`；`places`、`rename`、`all to text` 三条的「原子组」改「特征组」，`places` 加「按写下的字翻……只有自动匹配的组没有这个按钮」，`all to text` 改成按特征（含旧名、只有自动匹配的只关开关）；`locate` 改成「那个原子指的特征的组」。
- `.scratch/annotation-path2/manual.md` ⑤ 侧栏一段：按特征分组（主动引用、自动匹配都算，只被自动匹配上的特征也有一组，补建前按标的字成组）；名字不同的特征分两组，想并用特征合并（原话里亲手标过的眼下并不了）；组头 `feature` 与特征名；只靠自动匹配的那一处日期后面多一个 `auto`；「一开始都是展开的……按原子分组那时记下的收起状态不再用」；`places` 按特征名、只被自动匹配上的组没有；`all to text` 改成按特征（亲手标的退回并关自动匹配，只被自动匹配上的特征只关开关）、提示条带特征名、undo 恢复成主动引用。
- `.scratch/feedback-atom-concept/spec.md`：Solution 第 4 条「侧栏 `feedback` 页按特征分组（12-07 改……）：一处引用了几个特征就同时在几组，主动引用和自动匹配都算。」；User Stories 44、45 改说特征；第 4 节「**分组键是特征**（12-07 改……）；一行里没有引用时按这一行成组……；一处的原话里引用了几个特征（主动引用和自动匹配都算，退出的不算），就同时算进几组……」；第 7 节第一条改成按特征分组（组头 `feature` 与特征名、只有自动匹配的特征也成组、`auto`、字面不同的特征不替用户合并、收起状态从全部展开起），第三条「原子组」改「特征组」、`places` 按特征名（只有自动匹配的组没有）、`all to text` 按特征；第 14 节加一行「侧栏 `feedback` 页再从按原子分组换成按特征分组（12-07……）：自动匹配的处也成组；浏览器里记着的各组收起状态不带过来，从全部展开起。」；「上线时同步改」issue 一条注明「之后随侧栏按特征分组又由 `.scratch/feature-unification/spec.md`「上线时同步改」换了一次，现行的以词表为准」。

**审查**（两份报告在 `evidence/12/`）
- 已修：新写的注释里的「原子」换成主动引用（`atomToText.ts`、`stores/annotation.ts`、`atomLocate.ts`）；对照窗词条的组头入口跟上特征组；写「后面的票」的注释改成说现在的做法；收起状态的说明去掉开发史的说法；`places` 写着旧名的组不再翻空（按写下的字开窗）；说明书的行上标记写成 `auto`；6.13「页面上的组就是会话报告里的组」写准两边不同的那一处；退回哪些字（`toTextWords`）、认引用要的两样（`groupRefsOf`）各收成一个函数；`FeedbackGroup.auto` 改名 `autoOnly`（和 `ToTextRecord.auto` 不同义）；`featureGroupOf` 的状态用 `MentionState`。
- 没改的、各一句理由：`places`、`rename` 的悬停还写「原子」——票 14、15 改这两个按钮时一起改，扫除在票 19；`atomLocate.ts` 自己过滤用户挑的反馈、整套分组后查组名——feedback store 的 `pickedRows` 不对外，分组是唯一和侧栏同口径的判法，数据量小（二十来条）；`atomToText(atom, fids)` 第一个参数装特征名——没接上特征的组它就是要退回的字，名字的扫除在票 19。
- `review-spec` 第 (a)2 条：两份 `.scratch` spec 里 `docs/research` 的命中是原有的，本票没加。

**改了的共享机制，核过的未开始票**：`annotate/feedback.ts` 的侧栏分组（`groupsOf`、`feedbackGroups`、`sortFeedbackGroups` 多一个参数 `GroupRefs`，组的种类 `atom` → `feature`，组名 `feature:<名字>`）；`annotate/atomToText.ts` 的 `atomPlaces`、`toTextRecord`、`toTextOps` 收一组字；`stores/annotation.ts` 的 `atomToText` 多 `fids`；`stores/atomLocate.ts` 的组名换算（删了 `atomGroupKey`，改用 `wordGroupKey`）；`stores/itemCollapse.ts` 的 feedback 页存储与初始值；e2e 的 `annotateHelpers.ts` 预置收起状态带 `by: 'feature'`。核了 13～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 14：`locate` 已经落到特征组（`wordGroupKey`）；光标挨着自动匹配上的字时还不能 `locate`（`canLocate` 的入口在编辑器里只给主动引用）。组头 `places` 眼下按写下的字开窗、只靠自动匹配的组不显示（`FeedbackPage.vue` 的 `peekWord` 与 `v-if`），按特征的对照窗做好后两处都换掉；`places` 的悬停还说原子。
- 给 15：组名按特征名取，改名后那一组是新的组名；组头 `rename` 接回时，`FeedbackPage.vue` 里改字那一行的 `mergeN` 已改用 `wordGroupKey` 比组名。
- 给 16：写着旧名的主动引用已经进现在那个特征的组（D14 的「写的是旧名」标示和一键换成现名放在组头时，组就是这里的 `feature` 组）。
- 给 19：`FeedbackGroup` 里不再有 `atom` 种类；`atomToText`、`atomLocate`、`atomPeek` 这些名字和 `rename` / `places` 悬停里的「原子」留给扫除。

**`FU-V9`**：本票是家。上线后第一个「同一特征的引用落在不同 node 或时段上」的组出现时验（会话看图觉得不是同一件事的有没有被问）；本票只交付按特征的分组，没验。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只拷到会话暂存区（只读，重数两次：后端认引用的规则一次，临时后端加页面一次），拷贝已删。e2e 都用临时后端加临时标注目录；临时 playwright 配置（系统 Chrome、端口 5312）只在 worktree 里，没入库，已删。

**未安排人审：** 分组后顺不顺手、`auto` 和亲手标的那几处在你眼里分不分得开（截图 `evidence/12/feature-groups-sidebar.png`、`feedback-groups-sidebar.png`）；新文字 `feature`、`auto` 与上面的悬停；原因：反馈本身不变，界面不对只改界面。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。本票合回时不再停下告知（票 09 合回前已告知），完成记录里重说一遍分组依据变了、收起状态没带过来。
