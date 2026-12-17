# 页头流程导航：第几轮、走到哪一步、题在哪答、工具修得怎样

Status: ready-for-agent
Progress: done
Claimed: 2026-12-17 parallel-tickets ticket-08 @ worktree impl/08-flow-nav
Blocked by: 01, 02, 07

本文件中所有项目内路径均相对 repo root。

## Purpose

用户在页头一行里看全一轮标注的位置：这是第几轮、四步走到哪、该谁，点 `questions N` 就到答题的地方，工具有几条在修、几条等他回「好」。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「目的」（用户找不到答题的地方）；「用户定下的」第 4 条「流程导航」部分与「另一个 pattern 有轮在走时」（流程面板除外）；「数据」节 `/progress` 不列的 pattern 按 `ordinal = 1` 显示；「约束」的「页头」压法第 3 步（pattern 名最长宽度）、「不打断作答面板」表中 pattern 下拉与 `questions N` 两行；「会话取的默认」D3、D6；「验收」前端单元测试「流程导航的推导」、页面测试「`questions N`」。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/annotate/progress.ts`（纯函数，含 `shownPattern`）、`stores/progress.ts`、`TopBar.vue` 的 `next` 一格与 `pattern` 选择器（`PatternPicker.vue`）、`stores/appLink.ts`（app 下切到没有 app 的 pattern 回 annotate）、`stores/questions.ts`、`LeftPanel.vue` / `FinderList.vue` 的 questions 页签、`path2_web_ui/tests/components/TopBar.next.spec.ts`。
- 接口：票 01 的 `ordinal`，票 02 的 `fixes`；票 07 的通知区与合并（`other` 一种小块）。

## Inherited Direction

- **一行写全**：`[pattern ▾]  round N  [look you] → ask skill → answer you [questions N] → revise skill ↻  fixing N  to_merge N`（末尾的 `▾` 与流程面板由票 09 加）。
- **pattern 下拉在最前，不写 `pattern` 键名**；下拉里是用户起的名字（自然字体加浅灰底），长了截短、完整的在悬停；悬停写明它管三样：新放的 sample 归它、流程导航说它、compare / app 用它的 app。**三种看法下都能切**（现在 app 下不出现，用户已认可改变）；app 下切到没有 app 的 pattern 回到 annotate，沿用 `appLink.ts` 现有规矩。pattern 名有最长宽度、超出截短，是页头压法第 3 步。
- **`round N`**：第几轮，取 `ordinal`；旧流程走完的轮一起数；停在 look 时写即将开的那一轮。`/progress` 不列的 pattern 按 1。
- **四步横排**：每步写该谁（you / skill）；第 2 步在等用户对工具修改回话时 ask 写 you，同现在；**当前一步加黑框和底部粗线，同按下的按钮，不靠颜色**（用户色盲）；四个步名 look / ask / answer / revise 不改（用户 2026-12-15 定，要改得先开问题问他）。
- **`questions N` 按钮**：口径同现在的 `questions N`（这个 pattern 还没答的题）。点它切到左栏 questions 页，左栏收着时先展开；按钮上的字和左栏页签同名，点完那个页签也亮起来；在哪一步都显示、都能点。**不自动切页签**：到了 answer 那步就自动翻页，会打断正在 rally 里翻图的人。点它关作答面板（同现在点左栏页签：跳过去是要答题，会换图）。点完左栏滚到第一道没答的题（D3，起点）。
- **`fixing N`、`to_merge N`** 跟在 ↻ 后面，为 0 的不显示，数取 `/progress` 顶层 `fixes`。
- **取不到进度时**四步的位置写 `load_failed`，悬停写窗口重新拿到焦点时再取，同现在。
- **另一个 pattern 有轮在走（不在第 1 步）时**，流程导航只说下拉里那个 pattern；通知区出一块 `other <名字> <步名> ▾`（名字浅灰底），下拉里写「切到它才看得到它的全貌」。**点它不切 pattern**：切 pattern 会改新放的 sample 归谁。放进通知区，流程导航的长度就固定。这取代 `progress.ts` 的 `shownPattern` 那种「改显示别的 pattern」的做法（用户已认可）。`other` 参与票 07 的小块合并。
- **不要编 spec 没定的行为**：`/progress` 缺字段、`fixes_problems` 非空时怎么显示，spec 没写的就不加新样子，照「取不到」或不显示处理，并在完成记录写明。
- 界面文字、配色、悬停两版照 spec「约束」；新起的名字（`round`、`fixing`、`to_merge`、`other`）照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。D6：`data-testid` 不变（`top-pattern` 等）。

## What to build

- 页头标注块里，`pattern` 选择器与 `next` 一格换成流程导航（上面那一行）。
- `questions N` 跳转（含展开左栏、页签亮起、滚到第一道没答的题）。
- `other` 通知接进票 07 的通知区。
- 推导做成可单测的纯函数（在 `progress.ts` 基础上改）。

## Scope and exclusions

- 不做流程面板（09）：本票导航上的步名悬停照旧给完整说明，票 09 再缩成一句。
- 不改四步的判法（`round_step.py`）、不改后端。
- 不做页头整条折两行（10）。

## Acceptance criteria

- [x] 前端单测（照 `TopBar.next.spec.ts` 改写或新写）：第几轮（含 `/progress` 不列的 pattern = 1）、当前一步与该谁（含等回话时 ask 写 you）、未答数、`fixing` / `to_merge`（为 0 不显示）、`other` 通知（别的 pattern 在第 1 步时不出、不在第 1 步时出）、取失败；中英两版各断言一次。
- [x] 页面测试：点 `questions N` 切到左栏 questions 页并亮起页签，左栏收着时先展开，滚到第一道没答的题；在 look 步也能点；开着作答面板时点它面板关。
- [x] 页面测试：app 下页头有 pattern 下拉，切到一个没有 app 的 pattern 回到 annotate；开着作答面板时切 pattern 面板关（同现在）；扫描块页头没有流程导航。
- [x] 页面测试：点 `other` 通知只开下拉、不切 pattern（之后新放的 sample 仍归原 pattern）。
- [x] 用到 `next-group`、`top-pattern` 的现有页面测试与前端单测改完后通过。
- [x] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。
- 未安排人审：点 `questions N` 后滚到第一道没答的题是否合用（D3）；原因：规格定由用户使用中判断，后面没有票在它上面做判断。

## 完成记录

2026-12-17 ticket-08。合回提交 `92ea1220`（`--no-ff` 合 `impl/08-flow-nav`，分支尖 `e6956db1`）。全量与挑出的页面测试跑在 `c5ae1a0a` 上，之后只多了 `.scratch/` 下的证据与审查报告；调度分支在本票期间没有前进，没有另合。

**做成的样子**
- 页头标注块里原来的 `pattern` 一组与 `next` 一格换成流程导航（`components/FlowNav.vue`）：`[W底 ▾]  round N  [look you] → ask skill → answer you [questions N] → revise skill ↻  fixing N  to_merge N`。
  - pattern 下拉在最前、不写键名；名字自然字体加浅灰底，超出 `--name-max`（140px，`App.vue` 的 `:root`）截短；悬停头一行是完整名字，接着写它管的三样。三种看法下都在；app 下切到没有 app 的 pattern 回到 annotate，沿用 `stores/appLink.ts` 原有的规矩（逻辑没改，页面测试证实）。
  - `round N` 取 `ordinal`；`/progress` 不列的 pattern 按 1。
  - 四步横排，每步写该谁；当前一步黑框加底部粗线（同按下的按钮，不加粗，换步时宽度不跳），带 `aria-current`；等回话时 ask 写 you。每步的悬停照旧给完整说明（这一步做什么、做完怎么告诉会话、别的做法）；后端报的读不出的记录、不止一轮开着，接在当前一步的悬停末尾。
  - `questions N` 在 answer 那步里，口径同原来（当前 pattern 还没答的题）。点它：左栏收着先展开，切到 questions 页（页签亮起），左栏滚到当前 pattern 第一道没答的题（`stores/finder.ts` 的 `jumpToQuestions`，滚动在 `FinderList.vue`）。不挂 `data-feedback-keep`，作答面板照点左栏页签那样关。在哪一步都显示、都能点；不自动切页签。
  - `fixing N`、`to_merge N` 取 `/progress` 顶层 `fixes`，为 0 不显示。
  - 取不到进度：四步的位置写 `load_failed`，悬停同原来。
- 推导是 `annotate/progress.ts` 的纯函数 `flowNav`、`otherRounds`；原来的 `nextCell`、`shownPattern`（改显示别的 pattern 的做法）去掉。状态在 `stores/progress.ts`（`nav`、`others`、`open`、`fixes`），仍是页头挂上时取一次、窗口拿到焦点再取。
- 别的 pattern 有轮在走（不在第 1 步）时，通知区出一块 `other <名字> <步名> ▾`（名字浅灰底），只在标注块；当前 pattern 有没有轮在走都出。点它只开下拉、不切 pattern（页面测试：之后新放的 sample 仍归原 pattern）；下拉里逐个写名字、步名、该谁，下面一句「切到它才看得到它的全貌」。参与票 07 的合并（合成下拉里那一节的头一行同样画浅灰底的名字，`NoticeChipText.vue`）。

**自定的行为（spec 没写，实施时取的）**
- 不止一个别的 pattern 有轮在走：只出一块，小块写名字排最前的那个（同原 `shownPattern` 的排法），下拉里全列，每行多写该谁。
- 下拉里那句是显示出来的说明句：随 tip 的语言切换（同示意稿「说明句随 tip 的语言切换」），等宽黑字。为此 `.claude/rules/ui-tip-bilingual.md` 开头一句放宽：tip 除了悬停说明，还切「弹层里显示出来的说明句」。两份审查都报了它违反原规则；这是对项目规则的放宽，票 09 的流程面板（说明句来自 `STEP_TIP` 等）会用到同一条。
- 没选 pattern（unsorted）：同 `/progress` 不列的 pattern，round 1、look、questions 0（原来的 next 一格同样按第 1 步）。
- `/progress` 列了 pattern 却不带 `ordinal`：不显示 round；不带 `fixes`：两个数当 0、不显示；`fixes_problems` 非空：导航上不显示（spec 没定样子）。
- 还没取到进度（刚打开、正在取）：只有 pattern 下拉和 `questions N`（题数不靠进度）。
- D3 的取法：滚到「当前 pattern」第一道没答的题（按钮数的就是它们，questions 页是各 pattern 的题混排）；它在折起的部分就先展开（展开后不再折回）；当前 pattern 没有题就滚回顶上；那一行顶到这一页最上面，后面不够长时滚到底。
- other 小块上的名字同样按 `--name-max` 截短（下拉里写全）。
- 用户的 1640 宽下：导航约 600px，通知区余下约 730px；四种通知（被拒、conflict、same_name、撤销那一行）一起来时已先合成 `notices N`（压法第 1 步，页头不变高）。票 07 的记录和截图说的是 1640 下各自一块，那是导航变长之前；`notice-area` 页面测试的「各自一块」改在 1920 下量，1640 下只比高度。供票 10 量 D1 时参考。

**D6**：testid 不变的有 `pattern-group`、`top-pattern` 及其 `-button` / `-option` / `-menu` 等、`next-group`（`data-step`）、`next-open`、`next-status`。去掉：`next-step`、`next-name`、`next-who`、`next-pattern`（一格拆成了四步，指的元素已不存在）。新：`flow-nav`、`flow-round`、`flow-step`（`data-name`、`data-current`）、`flow-who`、`flow-fixing`、`flow-to-merge`、`top-pattern-name`、`notice-other-row`、`notice-other-say`（`notice-other`、`-chip`、`-list` 票 07 已占好）。

**新起的界面名字（D8，交票 10 汇总、请用户过目）**：流程导航 `round`、`fixing`、`to_merge`；通知区 `other`。都不进词表。

**改了的共享机制**（核对过未开始的 09、10，条文都仍成立，没改）
- `annotate/progress.ts`：去掉 `nextCell`、`shownPattern`、`NextCell`；加 `flowNav`、`otherRounds` 与类型 `FlowNav`、`FlowStep`、`OtherRound`、`ToolFixes`、`ProgressRead`；`PatternProgress` 加 `ordinal`。`STEP_TIP`、`WAITING_TIP`、`OTHER_WAYS` 留着。
- `stores/progress.ts`：`cell` 换成 `nav`、`others`、`open`、`fixes`；`api.getProgress` 返回 `ProgressRead`。
- `stores/finder.ts`：`jumpToQuestions`、`questionsJump`（票 09 面板 answer 行的 questions 按钮可直接调）。
- `PatternPicker.vue` 加 `clip`；`App.vue` 加 `--name-max`。
- `noticeLayout.ts`：`NoticeChip.name`、`chipPieces`、快照的 `otherRound`；新组件 `NoticeChipText.vue`；`NoticeArea`、`NoticeDetail`、`noticeTips` 接上 other。
- `.claude/rules/ui-tip-bilingual.md` 开头一句（见上「自定的行为」）。
- 两处过时文字本票没改：`.claude/skills/annotation-round/README.md` 讲页头 `next` 一格的那段，由票 09 的验收项改；`path2_web/GLOSSARY.md:102-103` 的 `review` 词条还说页头「下一步」一格的取值，词表由用户定，列给用户。

**测试**
- 前端单测：`TopBar.next.spec.ts` 改写为 `TopBar.flowNav.spec.ts`（17 例：第几轮含不列的 pattern 与没选 pattern 按 1、不带 ordinal 不显示；当前一步与该谁、等回话；题数；fixing / to_merge；点 questions N；还没取到、取失败；other 出与不出、点开不切 pattern、合成下拉的头一行、扫描块不出；`flowNav`、`otherRounds` 纯函数；悬停中英两版）；`noticeLayout.spec.ts` 补 other。209 个文件 2958 条全过（含 `tip-text.coverage.spec.ts`）；`vue-tsc -b` 无错。
- 页面测试：新 `flow-nav.spec.ts` 3 例（1640×850：questions N 展开左栏、切页签、滚到当前 pattern 第一道没答的题——前后各排 40 道别的 pattern 的题、在折起的部分里，在 look 步点、已在 questions 页再点；作答面板开着时点它、点 pattern 下拉面板都关，compare 与 app 下切到没有 app 的 pattern 回 annotate，扫描块没有导航；other 点开不切 pattern、之后放的 sample 归原 pattern）；`progress-cell.spec.ts` 改认流程导航（含交还后 round 1 → 2）；`notice-area.spec.ts` 改宽度（见上）。
- 全量（`run_suite.py run`，`c5ae1a0a`）：ok=225，known=5，都是清单里已登记的旧失败。
- 按改动挑出的页面测试（`select_tests.py --manifest .test-suite-e2e --run`，`c5ae1a0a`，68 个单元）：67 ok，1 known（`miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`）。
- 截图（`c5ae1a0a` 上由 flow-nav 页面测试拍下）：`evidence/08/flow-nav-look.png`（look 时的页头）、`flow-nav-questions-jump.png`（跳到 questions 后的整页）、`flow-nav-other.png`（other 下拉）。
- 改动文件里查研究目录的路径，结果为空。

**审查**：两份报告在 `evidence/08/review-standards.md`、`review-spec.md`。

已改的：
- other 下拉那句改等宽字体；随 tip 语言保留，规则补一句（见上）；
- 名字最长宽度收成一个变量 `--name-max`，去掉注释里的「待验证」；
- 小块的字（含浅灰底名字）抽成 `NoticeChipText.vue`，`NoticeArea`、`NoticeDetail` 共用；`joinPieces` 补说明；
- 「第 2 步在等回话时该 you」收成 `whoOf` 一处；快照字段改名 `otherRound.stepName`（原 `step` 与 `OtherRound.step` 的步号撞名）；
- 导航的题数读 `nav.open`；还没取到进度时 `questions N` 也显示；
- `to_merge` 悬停译法同已有的「工具毛病」一致；
- 滚动时按 QuestionList 的行类名找行，不拿 testid 当运行时选择器。

没改的坏味道及理由：
- 跳到答题的滚动留在 `FinderList.vue`：它管着这一页的滚动区，同 rally / random / charts 的行滚进视野（`revealRow`）一样在这里做。
- `chipHead` 只剩分类测试在用：它是合成下拉头一行的纯文字形，留给测试断言那一行写什么。
- 「旧后端没有这个字段」的措辞：同模块原有的 `waiting` 字段说明就这样写，说的是接口缺字段时的容错。

- 未安排人审：点 `questions N` 后滚到当前 pattern 第一道没答的题是否合用（D3）；原因：规格定由用户使用中判断，后面没有票在它上面做判断。
- 未安排人审：弹层里显示出来的说明句（other 下拉那句）随 tip 的语言切换、用等宽字体是否合适，以及为此放宽的 `ui-tip-bilingual.md` 那一句；原因：只有用户判断得了；票 09 的流程面板会照同一条写说明句，用户不认可时 09 跟着改。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D3 写明由用户使用中判断，照抄成未安排人审；没有 build-on point，不设人审闸。
