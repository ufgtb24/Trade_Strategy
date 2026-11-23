# 票 10 代码审查 · 规范轴

mattpocock-skills code-review，固定点 `1c0e6cf`（`git merge-base impl/10-head-endpoint-cuts annotation-path2`），审的是 `git diff 1c0e6cf...HEAD`，提交 42eb30b、c997bcb、b892e17、9d30a08、5f3b15a。审查子代理看不到执行过程。报告原文：

## 规范轴审查结果（diff 1c0e6cf...HEAD）

**(a) 违反成文规范（偏硬，但适用范围有争议）**
1. `headCuts.ts` 模块说明里有「候选在 11 的退路里才用得上」，`stores/feedback.ts` 的 `locked` 注释里有「它们的拨法另做」。这两处写的是还没实现的设计，CLAUDE.md 规定文档只反映当前代码，不写未实现的设计。docstring 是否算文档有争议，所以列为半硬。
2. `path2_web/GLOSSARY.md` 的 tag 词条新加了 `cut tag`，但界面上显示的字是 `≠app`，词表里没收这个词，不合 GLOSSARY-MAP「命名规则」第 6 条（词表跟界面走）。这条偏判断题。
3. 以下几项都合规：前端没为具体走势写分支（读的 `is_point` 和基准 node 是通用的）；界面文字全用黑字，靠加粗、下划线、黑框和等宽字体区分；没有引用 docs/research。

**(b) 坏味道（都是判断题）**
- **Duplicated Code**：`headCuts.ts:88` 的 `overlaps` 和 `lineHeads.ts:58` 一字不差，`editHead` 里又内联写了一遍；`hullOf` 和 `model.ts:269` `cutSpan` 里求外包络的代码重复；`LinesEditor` 模板里 `headOf(i, j)!` 写了十来次。
- **Repeated Switches**：`ctx.point ? 'start' : which` 和 `ctx.point ? ['start','end'] : [which]` 散在 appDay、endView、dial、place、agree、reset 六个函数里。
- **Data Clumps**：`CutDraft` 把 AnnLineNode 和 AnnCut 的 node/seen/ver/ref/start/end 字段重抄了一遍，没有直接组合这两个类型；复制日期段的 `.map(([x,y])=>[x,y])` 也出现了好几处。
- **Mysterious Name**：`place()` 做的是设定一头的日子，但在本模块「place」指「这一处」（HeadPlace、placeShapes），两个意思撞了；`clean`、`pick` 光看名字不知道做什么。
- **Speculative Generality**：`HeadView.pivot` 被赋值，但 `LinesEditor` 没有读它。
- **Divergent Change**：`stores/feedback.ts` 新增约 200 行切法记录的草稿逻辑，切法记录是另一种记录，这个文件现在会为两件不相干的事改动。

## 处理（提交 f8cff76）

- (a)1 已改：两处注释改成只说现在的行为（「没有 hit 绑着这个 node 时写前不挂」「对着否认、补认那种切法记录的块拨不动」）。
- (a)2 不改：词条的字是 spec「上线时同步改」给定、要求照抄的（种类里加 `cut tag`，括号说明照原文）；界面上的 `≠app` 是 D5 列的固定文字，按 D5 列进完成记录请用户过目，进不进词表由用户定。
- 已改的坏味道：`overlaps` 改为共用 `lineHeads.ts` 导出的那一个（`editHead` 里的内联也换掉）；点事件「看哪个键、改哪几个键」收成 `ownEnd`、`touched` 两个小函数；`place` 改名 `setEnd`、`pick` 改名 `endIndex`、`clean` 改名 `unchangedFromBase`；去掉没人读的 `HeadView.pivot`。
- 没改的坏味道及理由：
  - `hullOf` 与 `model.ts` `cutSpan` 里的外包络：`cutSpan` 是 08 定的、和后端 `cut_span` 逐条对照的函数，不为一行的外包络改它的内部。
  - 模板里 `headOf(i, j)!` 重复：Vue 模板里没有局部变量，改成每行预先算好一份要另起一层组件或 computed 结构，收益小于改动面。
  - `CutDraft` 的字段：草稿要能表示「新的一份」（编号为空）、「打开时对着的那份」（base），版本用块的 `ver` 而记录用 `app_ver`，直接组合两个存储类型反而要在两种键名之间来回换；日期段拷贝沿用 08、09 的写法。
  - `stores/feedback.ts` 变大：切法草稿是面板状态的一部分，和反馈在同一批里存、随面板开关，拆出去要把面板的开关、保存、关旧开新同步到另一个 store。
