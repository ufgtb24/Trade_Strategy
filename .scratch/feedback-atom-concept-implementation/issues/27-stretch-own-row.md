# 现象时段：按钮单独一行，去掉 to stretch

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-05 parallel-tickets ticket-27 @ worktree impl/27-stretch-own-row
Blocked by: none

## Purpose

行首上每个操作只做一件事、各在各的位置：拨日期只说切法，现象时段只从自己那一行的按钮挂；用户不会把 `+stretch` 当成又一个 node，也不会看到一个把切法改成现象时段的按钮。

## Source

- spec `.scratch/feedback-atom-concept/spec.md` 第 2 节「两种槽」（行首挂的 node 和现象时段是两种槽，防切法和现象位置混在一处）、「起一行」（只规定有一个现象时段按钮，没规定放在哪）、「两个控件」、用户故事 21、D5（2026-12-05 随本票发布改成新文字）。
- 票 12（`issues/12-phenomenon-stretch.md`）把 `+stretch` 放在 `nodes` 一行末尾，属实施时取的做法；`to stretch` 也是票 12 做的。
- 用户 2026-12-05 在调度会话里定：
  - `+stretch` 混在 node 按钮里，很容易让人以为它是某个 node 名；单独一行，行名 `stretch`；
  - `to stretch` 是「增加模糊性的过度设计」：「滚动日期就是滚动日期，声明现象时段就是声明现象时段」，不要把一个操作划向另一个功能。去掉它。

## Inherited Direction

- 共用执行边界全部（`ticket-breakdown.md`「各票共用的执行边界」）。
- **`+stretch` 只挪位置，行为不变**：点了等你在主图上拖一段、挂到哪一行、Esc、再点拿掉、悬停的意思、只有反馈有（正样本不挂）都照旧。防的是：顺手改了现象时段的用法。
- **`dates` 照旧只管显示**：spec「两个控件」防的是「一个开关兼两义时，收起日期会把切法悄悄变成位置」；去掉 `to stretch` 后这条照样成立，不要把「搬成现象时段」并进 `dates` 或别的按钮。
- **存储与会话侧不动**：现象时段与切法记录的存法、后端校验不变。后端「上一轮以来的变化」里认「同一行撤回一份切法、又挂上同样日子的现象时段」报成 `to_stretch` 的那段（`path2_web/annotation/changes.py`、`revision.py`、annotation-round `SKILL.md`「上一轮以来的变化」）照旧留着：用户手动这样改时，它说的仍是实情。
- 界面固定文字照 `~/.claude/rules/ui-text-style.md`：行名是名词、等宽，和 `nodes` 同一种写法。

## What to build

页面（`path2_web_ui/`）：

- 反馈面板（`src/components/FeedbackPanel.vue`）：`+stretch` 从 `nodes` 那一行（`data-testid="feedback-nodes"`）拿出来，放到紧接其下的新一行，行名 `stretch`（和 `nodes` 一样是左侧的键），这一行只有这一个按钮。按钮的文字、`data-testid="feedback-stretch"`、亮着 / 虚线框的样子、悬停都不变。行名 `stretch` 加悬停（中英两版，照现有 `bi(英文, 中文)` 写法）：说这一行挂的是现象时段，不是 node。凡是现在出 `+stretch` 的面板一样改，不出的照旧不出。
- 行首块上的 `to stretch` 按钮去掉，连同它的悬停文字、它在编辑器状态里的那一项（`HeadView.toStretch`、`lineDraft` 里搬段的那条路，以及 `feedback.ts`、`bandCut.ts` 里接它的地方）。想把拨出的段换成现象时段，用户自己 Backspace 撤回那一头、再用 `+stretch` 拖一段。

文字：

- `path2_web/GLOSSARY.md`「现象时段」词条删掉「行首里拨出的那一段可以转成现象时段：撤回切法，只留『现象在这几天』。」一句。
- 旧 spec `.scratch/annotation-path2/spec.md`：「node 按钮」那一条末尾「node 按钮后面另有一个 `+stretch`」改成在 `nodes` 下面另一行 `stretch`；「现象时段与 `dates` / `to stretch`」那一条去掉 `to stretch` 的部分。新文字列进完成记录。
- 说明书 `.scratch/annotation-path2/manual.md`：「现象时段（`+stretch`）」那条里「点 `nodes` 一行最后的 `+stretch`」改成新位置；「`to stretch`」那一条整条删掉；`dates` 那一条里提到 `to stretch` 的地方一并改。

## Scope and exclusions

- 不改 `nodes` 一行的其他按钮、拨日期、`agree`、`deny`、`add`、`dates`、`≠app`。
- 不改存储、后端校验、后端的变化检测与会话侧（见 Inherited Direction）。
- 不动 `docs/research/` 与已关闭的票里的历史文字。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- `feedback-nodes` 那一行里只有 node 按钮，没有 `feedback-stretch`；`feedback-stretch` 在一行行名为 `stretch` 的行里，这一行在 `nodes` 一行正下方。`e2e/feedback.spec.ts` 里断言 `nodes` 一行按钮种类的那一例（现在期望 `['feedback-node', 'feedback-stretch']`）改成只有 `feedback-node`，另加新行位置的断言。
- 拨过、认可过一头的块上没有 `to stretch`（`<tid>-head-to-stretch` 不存在），反馈面板、正样本 note、band 起的面板都没有。
- `e2e/feedback-stretch.spec.ts` 里 `+stretch` 的各例不改断言照旧过；`to stretch` 那一例改成断言按钮不存在。单测里覆盖 `to stretch` 的（`tests/stores.feedback-stretch.spec.ts`、`tests/components.lines-editor-tips.spec.ts`、`tests/stores.sample-note.spec.ts`、`tests/stores.band-cut.spec.ts`、`tests/annotate.cut-bars.spec.ts` 里相关的几例）删掉或改成断言没有。
- 正样本 note 面板照旧没有 `stretch` 行与 `+stretch`（`e2e/sample-note.spec.ts` 现有断言照旧过）。
- 后端测试不改断言全过（存储与变化检测没变的证据）。
- `git grep -n -E 'to stretch|toStretch|转成现象时段|转成时段' -- path2_web_ui/src path2_web/GLOSSARY.md .scratch/annotation-path2/manual.md` 为空。
- 截一张反馈面板的元素级截图放 `evidence/27/`：`nodes` 与 `stretch` 两行，以及一块拨过一头的行首（上面没有 `to stretch`）。
- 前端构建（`npm run build`，含类型检查）通过；前端单测全过；e2e 比基线没有新增失败；全量 `run_suite.py run` 只剩登记过的已知失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## Comments

- 2026-12-05 调度会话：用户 2026-12-05 说「开票」，看过第一稿后又定去掉 `to stretch`，并进本票。人审：不设闸。未安排人审：两行摆出来顺不顺眼（没有 build-on point；截图与新加的悬停文字列进完成记录给用户过目）。`Blocked by: none`，没有上游票要回头核。不是任何票的前置。
- 2026-12-05 调度会话：票 26 改的也是行首块上的按钮（`LinesEditor.vue`、`stores/lineDraft.ts`、`annotate/headCuts.ts` 同一带），两票不同时跑：调度会话等 26 合回后再派本票，开工时从合回 26 之后的 `annotation-path2` 切出。这是排期，不是技术前置。
