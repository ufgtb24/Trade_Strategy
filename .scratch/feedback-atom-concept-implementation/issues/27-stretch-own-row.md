# 现象时段：按钮单独一行，去掉 to stretch

Status: ready-for-agent
Progress: done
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

## 完成记录

- **合回**：`impl/27-stretch-own-row` 用 `--no-ff` 合进 `annotation-path2`，合并提交 b6a8fca。测过的版本 fd5716f（已合进调度分支 5d42474，全量在这一版上跑过；合回后 `git diff --quiet fd5716f HEAD -- . ':!.scratch' ':!docs' ':(exclude,glob)*.md'` 成立，分支尖 96c5107 比它只多了 `evidence/27/test-runs.md`）。拿合回锁时调度分支停在 5d42474，是本票分支的祖先。代码审查看的是 7cd3196；审查后的修改（9a51412）只动了两处注释与规则举例，没有实质改动审过的结果。
- **做了什么**：
  - 页面：反馈面板（`path2_web_ui/src/components/FeedbackPanel.vue`）`+stretch` 从 `nodes` 一行拿出来，放进紧接其下的新一行，行名 `stretch`（左侧的键，等宽，和 `nodes` 同一种写法），这一行只有这一个按钮（`data-testid="feedback-stretch-row"`）。按钮的文字、`data-testid="feedback-stretch"`、亮着 / 虚线框、三种悬停都没变；只有反馈面板出 `+stretch`，正样本 note、band 起的 `cut` 面板照旧不出。
  - 行首块上的 `to stretch` 去掉，连同它的两条悬停、编辑器接口 `HeadOps.toStretch`、块的样子 `HeadView.toStretch`（`annotate/headCuts.ts`）、行首逻辑里搬段的那条路（`stores/lineDraft.ts` 的 `toStretchHead` 与只为它服务的 `stretchOfCut`、`dialed`，切法草稿上的 `withdrawn` 记号，`usedCuts` 不再收撤回的那种），`stores/feedback.ts` 接它的那一项、`stores/bandCut.ts` 说明里的提法。要把拨出的段换成现象时段：Backspace 撤回那一头，再 `+stretch` 拖一段（单测、e2e 各走了一遍这条路，存后那份切法记录删掉、现象时段在另起的一行）。
  - 存储、后端校验、后端变化检测（`changes.py`、`revision.py` 认 `to_stretch` 的那段）与 annotation-round `SKILL.md` 都没动。
- **新上的界面固定文字（D5，请过目）**：行名 `stretch`。它的悬停两版：
  - en：`what goes on a line from here is a 现象时段, not a node: on which days the thing the line describes happened, without saying how any node is cut`
  - zh：`这里给一行挂的是现象时段，不是 node：说这一行讲的事出在哪几天，不表态任何 node 怎么切`
  - spec D5 只列了「现象时段按钮 `+stretch`」，行名 `stretch` 不在里面（D5 是「待验证 · 用户」，本票不改 spec，只在这里报给用户）。
- 未安排人审：两行摆出来顺不顺眼——截图 `evidence/27/feedback-stretch-head.png`（`nodes` 与 `stretch` 两行，step 块拨过终点、上面只有 `dates`、`deny`、`≠app`，没有 `to stretch`）、`evidence/27/feedback-stretch-panel.png`（三行现象时段，`+stretch` 亮着），连同上面的悬停文字交用户过目；没有 build-on point。
- **文字改动**：
  - `path2_web/GLOSSARY.md`「现象时段」词条删掉「行首里拨出的那一段可以转成现象时段：撤回切法，只留『现象在这几天』。」（只删句子、不删行，词表行号不变）。
  - 旧 spec `.scratch/annotation-path2/spec.md` 新文字：
    - 「node 按钮」末尾（原「node 按钮后面另有一个 `+stretch`，给当前行挂现象时段（见下「现象时段与 `dates` / `to stretch`」；只有反馈有，正样本不挂）。」）改成：「`nodes` 一行下面另有一行 `stretch`（行名等宽，和 `nodes` 同一种写法），只有一个 `+stretch`，给当前行挂现象时段（见下「现象时段与 `dates`」；只有反馈有，正样本不挂）；它不混在 node 按钮里，免得被当成又一个 node（2026-12-05 改，原来放在 node 按钮末尾）。」
    - 「现象时段与 `dates` / `to stretch`」条目改名「现象时段与 `dates`」，依据小节「两个控件」改成「显示时段」；「点 `nodes` 一行末尾的 `+stretch`」改成「点 `stretch` 一行的 `+stretch`」；「两个控件各管一件事：块上的 `dates` 只显示 / 收起……」改成「块上的 `dates` 只管显示：只显示 / 收起……」，原来整段 `to stretch` 的说明换成：「拨日期与挂现象时段各管各的：拨出的段不能一键转成现象时段（2026-12-05 去掉原来块上的 `to stretch`）；要改说位置，Backspace 撤回那一头，再用 `+stretch` 拖一段。」
    - 票点名之外的必要同步：「副图 band 上的横杠、从 band 起切法记录」那一条「不给 `dates`、`to stretch`、现象时段」改成「不给 `dates`、现象时段」（控件已不存在）。第 1123 行会话侧变化检测里「转成现象时段」照票留着。
  - 说明书 `.scratch/annotation-path2/manual.md`：`nodes` 那条去掉「按钮最后还有一个 `+stretch`……」，其下新加一条「`stretch`：`nodes` 下面单独一行，只有一个 `+stretch`，给一行挂现象时段（见下「现象时段」）。它不是 node，所以不和 node 按钮摆在一起。」；「现象时段（`+stretch`）」那条「点 `nodes` 一行最后的 `+stretch`」改成「点 `stretch` 一行的 `+stretch`」；「`to stretch`」整条删掉；`dates` 那条末句改成「想说『我说的是这几天、不是它该这么切』，别靠收起日期：在那一头按 Backspace 撤回拨出的日期，再点 `+stretch` 拖一段，挂成现象时段（见上『现象时段』）。」；作答面板「一打开就是完整的三行」改成「四行」（多了 `stretch`）。
  - 票点名之外：`.claude/rules/ui-tip-bilingual.md` 翻译规则 2 的界面标签举例里 `to stretch` 换成 `dates`（审查发现，控件已不存在）。
- **改了的共享机制**：前端行首接口 `HeadView`（去掉 `toStretch`）、`HeadOps`（去掉 `toStretch`）、切法草稿 `CutDraft`（去掉 `withdrawn`），`usedCuts` 只收行首上还挂着、对得上块的草稿。本实施存储里别的票都已 done，没有未开始的票用到它们，不用回改条文。没有改任何 spec 的 agent 默认。
- **验收项**：
  - `feedback-nodes` 一行只有 node 按钮，`feedback-stretch` 在行名 `stretch` 的一行里、这一行在 `nodes` 正下方：单测 `tests/components/FeedbackPanel.spec.ts`（DOM 相邻、这一行只有 `+stretch`、行名悬停两版），e2e `feedback.spec.ts` 那一例按钮种类改成只有 `feedback-node`，另加 DOM 相邻与上下位置的断言。
  - 拨过、认可过一头的块上没有 `to stretch`，反馈面板、正样本 note、band 起的面板都没有：代码里这个控件和它的状态字段都已删掉；e2e `feedback-stretch` 第 3 例在拨之前、拨过、存下重开三处断言 `feedback-head-to-stretch` 不存在；单测断言块的样子、`headOps`、store 上都没有它。
  - `e2e/feedback-stretch.spec.ts` 里 `+stretch` 各例断言没改、照旧过；`to stretch` 那一例改成断言不存在，并走了一遍 Backspace + `+stretch` 的替代路径（D7 悬停照旧查）。单测五个文件里覆盖 `to stretch` 的删掉或改成断言没有（逐条见 `evidence/27/test-runs.md`）。
  - 正样本 note 照旧没有 `stretch` 行与 `+stretch`：`e2e/sample-note.spec.ts` 断言没改、照旧过。
  - 后端测试不改断言全过：全量里后端全过，只剩清单登记过的已知失败。
  - 验收 grep `to stretch|toStretch|转成现象时段|转成时段`：空。
  - 截图：`evidence/27/feedback-stretch-head.png`（元素级，面板）。
  - 前端构建（`npm run build`）通过；前端单测 164 个文件、2361 例全过；e2e 改到的两个 spec 14 例全过，票 26 那一组 16 个 spec 61 例全过（全过，没有另跑基线）；全量 `run_suite.py run` `complete=true`、`final: known=5 ok=206`，失败的都是登记过的已知失败。
  - 改动文件里 grep `docs/research`：本票新加的行 0 处；旧 spec 原有 12 处引用，不是本票加的。
- **测试**：命令、版本、结果见 `evidence/27/test-runs.md`。e2e 用系统 Chrome（本机没有 playwright 自带的 chromium，同票 26）。没跑的：`e2e/shift-pair-feedback.spec.ts`（第一轮过滤串误带进来，手动停掉；不在本票范围）。
- **代码审查**：两份报告 `evidence/27/review-standards.md`、`evidence/27/review-spec.md`。修了两处：`lineDraft.ts` 模块说明还引着改名前的小节「两个控件」；规则文件举例里的 `to stretch`。不改的四处与理由：旧 spec 里带日期的改动注是该文件一直的写法；`lineDraft.ts` 模块说明「拨出的段不搬成现象时段」说的是现行的分工，不是历史；行名 `stretch` 与按钮 `+stretch` 字面相近是票定的文字；测试里用相邻元素断言「紧接其下」正是票要验的。
- **共享位置**：没写 `annotations/`；e2e 只写临时标注目录。截图、日志之外的临时文件都在会话暂存目录。

## Comments

- 2026-12-05 调度会话：用户 2026-12-05 说「开票」，看过第一稿后又定去掉 `to stretch`，并进本票。人审：不设闸。未安排人审：两行摆出来顺不顺眼（没有 build-on point；截图与新加的悬停文字列进完成记录给用户过目）。`Blocked by: none`，没有上游票要回头核。不是任何票的前置。
- 2026-12-05 调度会话：票 26 改的也是行首块上的按钮（`LinesEditor.vue`、`stores/lineDraft.ts`、`annotate/headCuts.ts` 同一带），两票不同时跑：调度会话等 26 合回后再派本票，开工时从合回 26 之后的 `annotation-path2` 切出。这是排期，不是技术前置。
