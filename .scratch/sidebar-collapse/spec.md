# 标注侧栏 features 页、feedback 页：条目的收起与展开

Status: ready-for-human（2026-12-05 已实施，改动留在主目录工作区、未提交；等用户过目「会话取的默认」）

本文件中所有项目内路径均相对 repo root。

## 目的

两页的条目多了以后列表很长。让每个条目能收起成只剩标题，要看哪条点开哪条，并记住收起状态。

- features 页的一个条目 = 一个特征的一块（名字行、定义、合并相关的行），组件 `path2_web_ui/src/components/FeaturesPanel.vue`。
- feedback 页的一个条目 = 一组（原子组、按行成的组、旧反馈的 issue 组：组头加组里各处的行），组件 `path2_web_ui/src/components/FeedbackPage.vue`。

## 开工前置

**等 `.scratch/feedback-atom-concept-implementation/issues/` 的票 29（原子退回普通文字）、票 30（同原子的对照窗）都合回 `annotation-path2` 之后再开工，两页一起做。**（用户 2026-12-05 定）

原因：票 29 给 feedback 页原子组的组头加 `all to text` 按钮和组头下的一行确认，票 30 给组头加 `places` 按钮，本功能也改组头；三者改同一处。开工时先读合回后的 `FeedbackPage.vue` 组头部分，再在它上面加。另外不要在主目录留未提交的 `FeedbackPage.vue` 改动：实施票合回主目录时会被它挡住。

## 用户定下的（2026-12-05）

1. **状态记在本浏览器里**（localStorage），刷新不丢。
2. **收起只藏下面的内容，标题照原样全文显示**：features 页藏定义；feedback 页藏组里的各处。组头里的原话再长也不截断。
   - 已排除：收起的条目一律压成一行、长原话截断加悬停——用户选了全文显示。
3. **在图上选中一条反馈（记号）时，feedback 页不自动展开**；含这一处的每个组（一处的原话里有几个原子就在几组里）只在组头做一个「选中的在这里」的记号。
   - 已排除：自动展开含它的组——列表会因为在图上点东西而自己变长，且不会自动收回。
4. **两页页头各加一个「全部收起 / 全部展开」按钮**。
5. **feedback 页收起的组头不加颜色记号**，只靠组头现有的 `places` / `matched` / `unjudged` 三个数。
   - 已排除：组头加一个取组内最要紧一档底色的小色块。
6. **features 页里定义还空着的特征，收起时标题行显示一个记号**（如 `def null`），不点开就知道哪些没写定义。

## 会话取的默认（待验证，实施后请用户过目）

- **没点过的条目初始是收起。** 页头按钮按哪边，就把那一边定成这一页的基线，并清掉逐条的例外；之后新出现的条目（新特征、新原子的组）跟基线走。基线也记在本浏览器里。即存的是「基线 + 与基线不同的条目」，不是全量清单。
- **操作方式**：每个条目标题开头一个小三角按钮，点它收起或展开；标题行上原有的按钮（features 的改名、`merge`；feedback 组头上票 29、30 加的 `all to text`、`places`）照常能用，点它们不触发收起展开。
- **features 页收起时**：改名、选 merge 目标仍在标题行上做；选了 merge 目标后的预览行（`merge` / `cancel`）照常显示（否则没法确认）；已合并、可 `unmerge` 的那几行随定义一起藏。收起用「藏」不用「拆」，定义写到一半没存的字不丢。
- **feedback 页收起时**：票 29 的确认行（`confirm` / `cancel`）出现在组头下，组收起时也照常显示，理由同上。
- **feedback 页的记忆按 pattern 分开**；键用组的 key（`path2_web_ui/src/annotate/feedback.ts` 的分组给出）。原子改了字是新的一组，跟基线走。已不存在的键不专门清理。
- **features 页的键用特征编号**（改名不丢状态）。
- **组头的选中记号**沿用选中行现有的黑色粗描边（`FeedbackPage.vue` 里 `.fb-row.on` 的样式），不引入新颜色。
- **存取做法**照 `path2_web_ui/src/stores/panels.ts`（界面布局记在 localStorage、读写都包 try/catch、读到坏值回落默认）；存不了时只在本页记住。

## 要遵守的现成规定

- 界面固定文字（小三角、页头按钮、`def null`）用简短标识符风格、等宽、黑字：`~/.claude/rules/ui-text-style.md`。
- 新增的悬停说明写中英两版：`.claude/rules/ui-tip-bilingual.md`（`path2_web_ui/tests/tip-text.coverage.spec.ts` 会查）。
- 这是界面布局状态，不算标注：不写 `annotations/`，不经后端。

## 不做

- 不改存储格式、后端、会话侧。
- 不做键盘快捷键、不做逐处（组里每一行）的收起。
- 不做收起状态跨浏览器、跨机器同步。

## 验收

- 两页：点小三角，条目收起后只剩标题部分、再点展开；刷新后状态照旧；页头按钮一次全收、全展，之后新出现的条目跟它走，刷新后仍然如此。
- features 页：定义为空的特征收起时有记号、写了定义的没有；收起状态下选 merge 目标，预览行出现且能 `merge` / `cancel`；定义写到一半收起再展开，字还在。
- feedback 页：组收起时组头全文与三个计数照常；`store` 里选中一处（`selectedId`）时，含它的每个组的组头有选中记号，组不自动展开；换 pattern 后各记各的；票 29 的确认行在收起的组上照常显示。
- localStorage 抛错（存不了）时页面照常用，只是刷新后回到默认。
- 前端构建（在 `path2_web_ui/` 里 `npm run build`，含类型检查）通过；前端单测全过（单个文件：在 `path2_web_ui/` 里 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run <文件>`）；全量照 `.test-suite`。

## Comments

- 2026-12-05：用户在会话访谈里定下上面六条；会话取的默认见上，待实施后过目。用户定：等票 29、30 合回后再开始。
- 2026-12-05：票 29、30 合回（`annotation-path2` 的 b438f21）后实施，没拆票。改动未提交，留在主目录工作区。
  - 状态存取：`path2_web_ui/src/stores/itemCollapse.ts`，localStorage 键 `path2_web_ui.itemCollapse.v1`。基线每页一个（feedback 页各 pattern 共用同一个基线），例外按 pattern 分开记：在一个 pattern 里按页头按钮，别的 pattern 里没点过的组也跟着变，点过的不变。
  - 组头的选中记号只在组收起时描（展开时由选中的那一行自己描）。
  - 小三角、页头按钮带 `data-feedback-keep`：反馈面板开着时点它们不关面板。
  - e2e 的共用入口 `path2_web_ui/e2e/annotateHelpers.ts` 的 `routeTo` 默认把两页基线定成展开（现有 e2e 照旧直接看条目里面），要测初始收起的传 `itemsCollapsed: true`。
  - 说明书 `.scratch/annotation-path2/manual.md` 的 `features` 页、侧栏 `feedback` 页两条各加了一段。
  - 提交时留意（2026-12-06）：本功能未提交期间，另一个会话在主目录接着做了原子组组头的 `rename` 和反馈面板的 `locate`，建在收起展开之上，改动同样未提交，和本功能混在三个文件里：`path2_web_ui/src/components/FeedbackPage.vue`、`path2_web_ui/tests/components.feedback-page.spec.ts`、`.scratch/annotation-path2/manual.md`。`FeedbackPage.vue` 现在 import 了那边新加的 `path2_web_ui/src/stores/atomLocate.ts`，单独提交它会编不过；这三个文件要和那边的改动一起提交。
  - 验过：前端构建通过；前端单测 171 个文件 2449 条全过；e2e（临时 worktree、换端口、系统 Chrome、临时后端）`feedback-groups`、`annotate-feature-definition`（各加一条收起展开）、`feedback`、`feedback-atom-to-text`、`feedback-atom-peek`、`feedback-verdicts`、`annotate-boxes`、`annotate-grouping` 全过；`columns` 里 scan 档那一条和 `annotate-rally-random` 的一条要连真后端，这次没起、没跑成，与本改动无关。全量 `run_suite.py run` 没跑（只改了前端与文档）。
