# 页头流程导航：第几轮、走到哪一步、题在哪答、工具修得怎样

Status: ready-for-agent
Progress: in-progress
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

- [ ] 前端单测（照 `TopBar.next.spec.ts` 改写或新写）：第几轮（含 `/progress` 不列的 pattern = 1）、当前一步与该谁（含等回话时 ask 写 you）、未答数、`fixing` / `to_merge`（为 0 不显示）、`other` 通知（别的 pattern 在第 1 步时不出、不在第 1 步时出）、取失败；中英两版各断言一次。
- [ ] 页面测试：点 `questions N` 切到左栏 questions 页并亮起页签，左栏收着时先展开，滚到第一道没答的题；在 look 步也能点；开着作答面板时点它面板关。
- [ ] 页面测试：app 下页头有 pattern 下拉，切到一个没有 app 的 pattern 回到 annotate；开着作答面板时切 pattern 面板关（同现在）；扫描块页头没有流程导航。
- [ ] 页面测试：点 `other` 通知只开下拉、不切 pattern（之后新放的 sample 仍归原 pattern）。
- [ ] 用到 `next-group`、`top-pattern` 的现有页面测试与前端单测改完后通过。
- [ ] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [ ] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。
- 未安排人审：点 `questions N` 后滚到第一道没答的题是否合用（D3）；原因：规格定由用户使用中判断，后面没有票在它上面做判断。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D3 写明由用户使用中判断，照抄成未安排人审；没有 build-on point，不设人审闸。
