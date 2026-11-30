# 侧栏 `feedback` 页按原子分组

Status: ready-for-agent
Progress: done
Claimed: 2026-11-30 parallel-tickets ticket-17 @ worktree impl/17-sidebar-atom-groups
Blocked by: 16

## Purpose

你看得出同一件事在几处、还剩几处 app 在买，不会因为这次多挂或少挂一个 node 就分成两组。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 7 节；第 4 节「分组键只用原子」；第 14 节第 1、3 条（`owned`，上线时告诉你）；「agent 默认」D12；Testing Decisions 第 6 条「侧栏按原子分组与组头计数」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **分组键只用原子**；共享的一行里没有原子时按这一行成组；一处的原话里有几个原子就同时算进几组；旧反馈一个旧 issue 算一组。防的是：同一件事因为这次多挂或少挂一个 node 就分成两组。
- **组头**写原子的字（你写的内容，浅灰底），后面照旧是这一组标了几处、其中几处 app 还在买、几处还没评；计数读作「这些处里还在买几处」。**颜色按处算、不按原子分**：一处还红着，它所在的每一组都把它算进「还在买」。
- 排序、行底三档、点行跳到 `compare`、原因标签照现行规则；共享的一行仍可在组内「各处一起改」（16 的机制）。
- D12（`owned`）：怀疑同义的原子侧栏仍分两组显示，不做页面合并。

## What to build

- 侧栏 `feedback` 页按原子分组、组头与计数。

## Scope and exclusions

- 不改反馈颜色的判法（13）；不改会话侧的按组处理（21）。

## Acceptance criteria

- 单测：分组纯函数——一处两个原子进两组；没有原子的共享行按行成组；旧反馈按旧 issue；一处红着时两组都算它「还在买」。
- e2e（临时后端加临时标注目录）：组头显示原子的字与三个计数；点行跳 `compare`；组内「各处一起改」照常。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:88` issue 整条换成给定文字；旧 spec 6.13「侧栏」。旧 spec 改后的新文字列进完成记录。
- 交付说明里告诉你：侧栏从按 issue 分组改成按原子分组（第 14 节），以及 D12 的做法。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：分组后的侧栏看着乱不乱；原因：分组不改任何存下的东西，嫌乱再照 D12 加合并`

## Validation responsibility

- `AF-V6`：本票是家（分组键），不收口，状态保持未验证。
  - 前置：照 AF-V6「验之前」，其余全部。
  - 验得了靠：本票分组纯函数的测试；20 写进 skill 的反方向题规矩。
  - 怎么判：照 AF-V6「怎么判」。谁验：第一个同一原子落在不同 node 或时段上的组出现时、或会话看图第一次觉得同一原子下几处是两种样子时，由那一轮会话验。

## 完成记录

- **日期**：2026-11-30。合并提交 04edd05a（`--no-ff` 合回 `impl/17-sidebar-atom-groups` 尖 e8b0cec5；最后一处代码改动在 4bb14758，之后只加测试记录与截图）。合回前调度分支多了一个只改 `tests/path2/test_first_passage.py` 的提交 96e186e4，已合进票分支（c57af7ad）并重跑全量。
- **做法**：分组是一个纯函数（`path2_web_ui/src/annotate/feedback.ts` 的 `groupsOf` / `feedbackGroups` / `sortFeedbackGroups` / `groupCount`），侧栏只换掉原来按 issue 分组的那一处调用；分法与组名照会话侧摘要「按原子分组」的 `path2_web/annotation/heads.py` `group_places` 写，页面上的组（`data-key`）就是会话报告、升级里的组名：`atom:<原子的字>`、没有原子的一行用共享标识或 `<编号>/<第几行>`、旧形状用 issue 值或编号。面板里挑旧 issue、改共享内容仍用原来的 `issueGroups`，没动。
- **做了什么**：
  - 侧栏 `feedback` 页（`components/FeedbackPage.vue`）按原子分组：一个原子一组，一处的原话里有几个原子就同时在几组；没有原子的一行按这一行成组（共享的一行几处一组）；旧反馈照旧一个旧 issue 一组。组头：原子组一行写 `atom`、原子的字（浅灰底），后面三个计数；按行成的组第一行 `line` 与计数、第二行那一行的字；旧形状照旧第一行 node、第二行 note。计数按处算，一处还红着，它所在的每一组都算它；排序、行底三档、点行跳 `compare`、原因标签、`edit` / `delete` 照旧。
  - 图上记号悬停的 `shared: n places`（票 16 交下来的那一句）：`placesById` 改用 `sharedPlaces`，共享的一行也算进去了（见下「改了的共享机制」）。
- **验收**：
  - 单测 `tests/annotate.feedback-groups.spec.ts`（新，9 例）：一处两个原子进两组；没有原子的共享行按行成组；旧反馈按旧 issue；一处红着时两组都算它「还在买」；另有同一原子用两次算一处、和会话侧同一个例子分出同样的组、组的次序、`sharedPlaces`。全过。
  - 组件测试 `tests/components.feedback-page.spec.ts` 新加一例（组头三种样子、悬停、计数、一处在两组里两行都加框）。全过。
  - e2e `e2e/feedback-groups.spec.ts`（新，3 例，临时后端加临时标注目录）：组头显示原子的字与三个计数（和组里各处的状态逐个对上，还红着的一处两组都算进 `matched`）；从 AAPL 的 annotate 点组里一行跳到 compare、选中它；共享的一行在组内点 `edit`、改字选 `all`，两处一批改齐、还是一组、组头的字跟着变。全过。
  - 前端单测全过（相关测试挑中整套 vitest，`final: ok=1`）；e2e 比基线没有新增失败：基线 ace93f77 上 10 个现有 spec 39 例 38 过，改后同 10 个 spec 加新 spec 42 例 41 过，两边失败的都只有 `feedback.spec.ts` 拖竖带边时的光标形状（票 15、16 记过的偶发）。全量 `run_suite.py run` 在 4bb14758 和合进调度分支后的 c57af7ad 上都是 `final: known=3 ok=206`（2404 例全跑完），只剩清单里登记的已知失败。改动文件新加的行里 grep `docs/research`：代码、测试、词表、说明书里没有（只在两份审查报告转述检查结果的句子里）。明细与「因行为有意改变而改的现有断言」见 `evidence/17/test-runs.md`。
  - 代码审查：两份报告与处理见 `evidence/17/review-standards.md`、`evidence/17/review-spec.md`。改了：原子组组头改成一行、字在计数前面（照第 7 节「组头写原子的字……后面照旧是……」）；新写的文字里「理由」改 note、「时段」改日期范围（词表 _Avoid_）；共享处数的口径只留在 `sharedPlaces` 一处说明。没改的坏味道与理由写在报告的「处理」节。
- **交付说明**（spec 第 14 节，`owned`）：
  - 侧栏 `feedback` 页从按 issue 分组改成按原子分组。你会看到：一处写了几个原子，就同时出现在几组里（每组各有它一行）；一行里没有原子的，按这一行成组，共享的一行几处一组；以前那种一段 note 加 node 的旧反馈照旧一个 issue 一组。组头的 `matched` 读作「这些处里还在买几处」，一处还红着，它所在的每一组都算它。共享的一行照旧能各处一起改：在组里点任一处的 `edit`，改字选 `all`。
  - D12（`owned`）：字不同、你觉得说的是同一件事的两个原子，侧栏仍分两组显示，不做页面合并；你在对话里告诉会话是同一件事，会话记进账本、按一组处理。嫌侧栏乱再加合并。
  - issue 的意思从「整段 note + nodes」变成「共享的一行原话，行首是各处自己的」（第 14 节第 3 条；共享机制票 16 已上，词表 issue 条本票改好）。
- **新上的固定文字与悬停**（D5，给你过目；原文照抄）：
  - 组头种类标记 `atom`（悬停 `atom: every place whose lines use it, whatever node or days each line is on`）、`line`（悬停 `line: a line with no atom, grouped as a whole (the places sharing it)`）；旧形状的组不写标记。
  - `places` 的悬停按种类：`places using this atom` / `places sharing this line` / 旧形状照旧 `places sharing this issue (same note and nodes)`。
  - `matched` 的悬停改成 `of these places, the ones the app still buys (status matched); a place counts in every group it is in`；`unjudged` 的悬停改成 `of these places, the ones the app still buys on days of the same shape you have not judged yet (status unjudged)`。
  - 按行成的组里那一行没写字时，第二行写灰字 `none`，悬停 `this line has no words, only its line head`。
  - 行上 `delete` 的悬停改成 `delete this place (from every group it is in); the other places stay`。
- **默认与读法**（`detail`，待验证）：
  - 只挂行首、没写字的一行也自成一组（照会话侧 `group_places`，页面上的组与会话报告的组一个分法）。
  - 原子组组头一行、按行成的组两行（一整行原话通常长，放第一行会把计数挤散）；默认栏宽（320px）下原子组的计数常折到第二行，拖宽侧栏就回到一行。
  - 图上记号悬停的 `shared: n places`：一行一行写的取它共享得最多的那一行的处数（同面板 `shared by N places` 取最多的先例）；同一个原子不算共享。
- 未安排人审：分组后的侧栏看着乱不乱；原因：分组不改任何存下的东西，嫌乱再照 D12 加合并
- 未安排人审：没有原子的几行各自成组、只挂行首没写字的一行也成一组；原因：照会话侧的分法，页面上的组和会话报告里的组才对得上；票 23 把多行的旧 note 换成新写法之后，一条旧反馈没标原子的几行会散成几组，你第一次在侧栏看到标准化后的组时就会发现，改的话只动分组纯函数和会话侧同一处，存下的东西不变
- 未安排人审：原子组组头一行（`atom`、字、计数）、按行成的组两行，默认栏宽下原子组的计数折到第二行；原因：只是排版，看着别扭只改模板
- **改了的共享机制**：`annotate/feedback.ts` 删了 `sortIssueGroups`（侧栏不再用），新加 `FeedbackGroup`、`groupsOf`、`feedbackGroups`、`sortFeedbackGroups`、`groupCount`、`sharedPlaces`；`stores/feedback.ts` 的 `placesById` 改用 `sharedPlaces`（旧形状数 issue，一行一行写的数共享得最多的那一行），图上记号悬停 `shared: n places` 随之变（`render/feedbackStrip.ts` 只改说明）。核过没开始的 12、14、18、22、23：都不提这几样，没有变假的条文，不改票。
- **票面外顺带改的文档**：说明书 `.scratch/annotation-path2/manual.md` 两处——侧栏一段改成按原子分组的读法（合回后原来「按 issue 分组」那段就不对了）、记号悬停「和别处共享时写共享几处」补上一行一行写的数法。
- **局限**：侧栏与会话侧分法一致，靠两边各测同一个手抄的例子（`tests/path2_web/test_annotation_heads.py` 与本票单测），没有共用的例子文件。e2e 光标那一例是基线就有的偶发。
- **验证契约**：`AF-V6` 本票是家（分组键），不收口，状态保持未验证。第一个同一原子落在不同 node 或时段上的组出现时、或会话看图第一次觉得同一原子下几处是两种样子时，由那一轮会话验。
- **词表**：issue 条已整条换成 spec 给定的文字（`path2_web/GLOSSARY.md:88`）。「原子组」「按行成的组」（侧栏组头的 `atom` / `line`）不在词表里，要不要进词表交你定。
- **上线时同步改**（分给本票的条目，新文字原样列出；旧 spec 是 `.scratch/annotation-path2/spec.md`）：
  - `path2_web/GLOSSARY.md:88` issue 条：整条换成 spec「上线时同步改」给定的文字，逐字一致。
  - 旧 spec 6.13「侧栏」前两条换成：
    - 「列出当前 pattern 的全部反馈，跨股票，按原子分组（11-22 改，`.scratch/feedback-atom-concept/spec.md` 第 4 节「分组键只用原子」、第 7 节）：一个原子一组，一处的原话里有几个原子就同时算进几组；一行一行写的反馈里没有原子的一行按这一行成组（共享的一行几处一组，不共享的自成一组；只挂行首、没写字的一行也算）；旧反馈照旧一个旧 issue 算一组（只有一处的也是一组）。分法与组名同会话侧摘要的「按原子分组」（`path2_web/annotation/heads.py` 的 `group_places`），页面上的组就是会话报告里的组。同义的原子仍分两组显示，不做页面合并（D12）；」
    - 「组头：原子组一行，写 `atom` 与原子的字（用户写的，浅灰底），后面是标了几处（`places`）、其中几处 app 还在买（`matched`）、几处还没评（`unjudged`，分开数，[票 17](issues/17-unreviewed-same-shape-days.md)），原子长时计数折到下一行；按行成的组两行，第一行 `line` 与三个计数，第二行那一行的字（只挂行首、没写字的一行写灰字 `none`）；旧反馈的组照旧两行，第一行点出的 node（一个都没点写灰字 `none`）与三个计数，第二行 note。计数读作「这些处里还在买几处」，不读成「这条原子还有几处没解决」。颜色按处算、不按原子分：一处还红着，它所在的每一组都把它算进 `matched`。行首各处各管各的，组头不写行首挂的 node。组内每处一行：股票、日期范围、状态；一处在几组里就在几组里各有一行。有 `matched`（朱红）的组排前，不买了却还挂着原因标签的其次，再按股票、日期；」
  - 旧 spec 6.13「侧栏」的删除那条换成：「删除只删一处（它在几组里就从几组里消失），一组最后一处删掉，这一组随之消失；共享的一行在组内照样能「各处一起改」：点那一处的 `edit` 打开面板改字，选 `all`；」
  - 旧 spec 6.13「检查」界面（e2e）一条末尾加：「侧栏按原子分组：组头写 `atom` 与原子的字、`line` 与那一行的字，三个计数和组里各处的状态对得上，还红着的一处在它所在的两组里都算进 `matched`，从别的股票的 `annotate` 点组里一行切进 `compare` 并选中它，共享的一行从组里点 `edit` 改字选 `all` 各处一批改齐、还是一组；分组（一处两个原子进两组、同一原子挂在别的 node 上仍是一组、没有原子的共享行按共享标识成组、不共享的按行自成一组、旧反馈按旧 issue、一处红着两组都算）由单测管；」
  - 旧 spec 6.13「说明书」一条在「会话改完 app 后刷新页面」前加：「侧栏按原子分组怎么读（一处有几个原子就在几组里，计数按处算，同义的原子分两组显示）；」
- **产物**：代码与测试在 `path2_web_ui/`；证据 `evidence/17/`（两份审查、测试记录、截图 `feedback-groups-sidebar.png`）。没有写共享位置，没碰 `annotations/`；e2e 只写系统临时目录；worktree 里 `path2_web_ui/test-results/` 是 playwright 的临时输出，不留。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
