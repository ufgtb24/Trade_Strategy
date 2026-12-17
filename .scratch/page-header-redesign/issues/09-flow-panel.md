# 流程面板：四步怎么走、这一轮的数、修工具的两个数

Status: ready-for-agent
Progress: in-progress
Blocked by: 01, 08
Claimed: 2026-12-17 parallel-tickets ticket-09 @ worktree impl/09-flow-panel

本文件中所有项目内路径均相对 repo root。

## Purpose

用户点一下流程导航就能看全每一步该谁、做什么、做完怎么告诉会话，以及这一轮（或上一轮）摆了几道题、答了几道、改了几处；悬停里不再塞长说明。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 4 条「末尾 `▾`」与「流程面板」全部；「数据」节「面板里的题数（前端算）」全部与 `numbers_round` / `numbers_ordinal` / `changed` 的含义；「约束」「不打断作答面板」表中流程导航与流程面板一行、「`Esc`」；「验收」前端单元测试「面板的数」、页面测试中作答面板不关与 `Esc` 两项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/annotate/progress.ts`（`STEP_TIP`、`WAITING_TIP`、`OTHER_WAYS`）、`stores/questions.ts`（`all`、`openQuestions` 的已答判法，含在对话里答的）、票 08 的流程导航、票 05 的弹层共用开关规矩。
- 接口：票 01 的 `numbers_round`、`numbers_ordinal`、`changed`；票 02 的 `fixes`。

## Inherited Direction

- **导航末尾加 `▾`，点导航的其余地方（pattern 下拉与 `questions N` 之外）打开流程面板**；面板从导航往下展开，非模态，点外面或 `Esc` 关；接入票 05 的弹层共用规矩（一个时刻一个、`Esc` 先关它）。打开部分与面板都不关作答面板（只是看说明）。
- **`steps` 节**：四步各一行（步名、该谁、做什么、做完怎么告诉会话），文字来自现在悬停里的 `STEP_TIP`、`WAITING_TIP`；answer 那行同样有 `questions` 跳转按钮；末尾是 `OTHER_WAYS`。**导航上每步的悬停只留一句，完整说明从悬停挪进面板，要点一下**（用户已认可）。
- **`numbers` 节**：说的是 `numbers_round` 那一轮，写明是第几轮（`numbers_ordinal`）；摆了几道 = `stores/questions.ts` 的 `all` 里 `round` 等于 `numbers_round` 的题；答了几道 = 其中已作答的，判法同 `openQuestions`；还剩几道 = 两者之差；改了几处 = `changed`，为 null 时写 `null`、悬停说明为什么没有，照 spec「面板里的题数（前端算）」那句按开着的这一轮、已经交还的上一轮分开写。**两轮之间摆的题不带 `round`，不算进哪一轮，另起一行写摆了几道、还剩几道**，免得面板里的数和 `questions N` 对不上。`numbers_round` 为 null（一轮都没走过）时只有两轮之间那一行。
- **`fixes` 节**：`fixing N`、`to_merge N` 两个数，悬停写这两个词的意思。
- 界面文字、配色、悬停两版照 spec「约束」；新起的名字（`steps`、`numbers`、`fixes`、`asked`、`answered`、`open`、`changed`、`between`）照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。

## What to build

- 流程面板（三节）与打开它的 `▾`；导航上的步名悬停缩成一句。
- 面板里的数做成可单测的纯函数。

## Scope and exclusions

- 不改后端、不改四步判法、不改步名。
- 不做页头整条折两行（10）。

## Acceptance criteria

- [ ] 前端单测，面板的数：用一份照 2026-12-16 真数据造的夹具（new_step 共 58 道题，45 道带同一个 `round`，13 道不带；停在 look），面板显示那一轮的 45 道与两轮之间那一行的 13 道；另有已答（含在对话里答的）、`changed` 为 null（开着的这一轮、已经交还的上一轮各一例，悬停原因不同）、`numbers_round` 为 null 几例；中英两版各断言一次。
- [ ] 页面测试：开着作答面板时点导航打开流程面板，作答面板不关；流程面板开着时按一下 `Esc` 只关流程面板；打开流程面板会关掉开着的显示设置弹层或通知下拉。
- [ ] 页面测试：面板 answer 那行的 `questions` 按钮和导航上的一样跳到左栏 questions 页。
- [ ] 导航上每步的悬停只剩一句，原来的完整说明在面板 `steps` 节里能找到（单测比对文字来源）。
- [ ] `.claude/skills/annotation-round/README.md` 里讲页头「下一步」一格（`next`、`step 3/4 …`、显示别的 pattern）的那段改成流程导航、`other` 通知与流程面板的现状（只改这段说明，不改 skill 的规矩与脚本）。
- [ ] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [ ] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断、又有 build-on point 的部分（数由夹具判明，样子照示意稿与 spec 文字），不设人审闸。
- 待决 2026-12-16（parallel-tickets，ticket-01）：见 [Q02](../questions/Q02-null-changed-tip-reasons.md)
- 放行 2026-12-16（parallel-tickets）：Q02
