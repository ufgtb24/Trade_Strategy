# 拓扑面板改成浮窗

Status: ready-for-agent
Progress: done
Blocked by: 05
Claimed: 2026-12-16 parallel-tickets ticket-06 @ worktree impl/06-topology-floating-window

本文件中所有项目内路径均相对 repo root。

## Purpose

开不开拓扑面板，K 线图的高度都不变：一张几百像素宽的结构图不再占掉整宽一条、视口四分之一的高度。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 9 条（拓扑面板改成浮窗）；第 5 条「node 显隐」；「约束」「不打断作答面板」表中拓扑浮窗两行、「`Esc`」、「查看能力只挪不删」；「会话取的默认」D4、D6；「验收」页面测试「拓扑浮窗」。
- 现有代码：`path2_web_ui/src/components/TopologyControl.vue`、`ChartArea.vue`（`.topology-row`）、`AtomPeek.vue` 与 `useFloatingPanel.ts`（对照窗的拖动、调大小、位置记在浏览器里）。

## Inherited Direction

- **改成像对照窗那样的浮窗**（用户 2026-12-16 选浮窗）：可拖动，位置记在浏览器里，窗上有 `×` 关闭。理由：一张只有 220～510px 宽的结构图却占掉整宽一条 190～250px 高，是 850 高视口的四分之一。
- **代价用户已接受**：开着时盖住图的一块（bottom_burst 那张约占主图五分之一）。
- **浮窗里**：点节点切 node 显隐、不关作答面板（用户已认可）；双击节点拉诊断、点边标签，照现在的规矩。拖动、`×` 不关作答面板。
- **不进 `Esc` 一层层往外退的那条链**：它是特意开着参照的。
- **默认位置、大小照对照窗的做法（D4，起点）**，位置记在浏览器里；浏览器存不了时照对照窗的退路。
- `×` 关窗与显示设置 `panels` · `topology` 是同一个开关。**查看能力只挪不删**。D6：`data-testid` 不变。悬停两版照 spec「约束」。

## What to build

- 拓扑面板从图上方整宽一条改成浮窗；`.topology-row` 不再占图上方的高度。
- 浮窗的拖动、调大小（若对照窗有）、位置记忆、`×`。

## Scope and exclusions

- 不改拓扑图本身的画法、节点与边的交互规矩（除点节点不关作答面板这一条照 spec）。
- 不改显示设置弹层（05）。

## Acceptance criteria

- [x] 页面测试：在显示设置里开 `topology`，K 线区的上沿与高度和关着时一样（量 DOM）；`×` 关窗后显示设置里的开关同步变关。
- [x] 页面测试：拖动浮窗后刷新页面，位置还在；浏览器存储读写抛错时页面照常显示（只在本页记住）。
- [x] 页面测试：开着作答面板时拖动浮窗、点 `×`、点节点切显隐，面板都不关；双击节点、点边标签照现在的行为（现有测试照旧通过）。
- [x] 浮窗开着、没有别的弹层时按 `Esc`，浮窗不关。
- [x] 用到拓扑面板的现有页面测试与前端单测（如 `TopologyControl.spec.ts`）改到浮窗后通过。
- [x] `tip-text.coverage.spec.ts` 通过；完成记录写上实际用的默认位置、大小（D4）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。
- 未安排人审：浮窗默认位置、大小是否顺手（D4）；原因：规格定由用户使用中判断，位置会记在浏览器里、用户拖一下就改，后面没有票在它上面做判断。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D4 写明由用户使用中判断，照抄成未安排人审；没有 build-on point，不设人审闸。

## 完成记录

合回：`159eae0b`（`--no-ff` 合 `impl/06-topology-floating-window`，分支尖 `e5c68710`）。

**做了什么**
- 新组件 `path2_web_ui/src/components/TopologyWindow.vue`：拓扑面板装进浮窗。窗头写 `topology`，按住拖动；窗上有 `×`；右下角可拖大小。挂在 `ChartArea.vue`，门控照旧（compare、app、扫描块下 panels · topology 开着时显示）。`ChartArea.vue` 去掉了 `.topology-row`，K 线区不再被它挤。
- `×` 和显示设置里的 `topology` 勾选是同一个开关（`stores/panels.ts` 的 `showTopology`）。
- `TopologyControl.vue` 只动了两处：节点按钮加 `data-feedback-keep`；图下面那行灰字说明删掉，挪进窗头的悬停（中英两版，词用 node、边、node 诊断）。拓扑图画法、节点与边的交互没动。
- 不进 `Esc` 链，也不归弹层开关规矩管：窗不接任何按键，也不挡按键。这条连同理由写在 `TopologyWindow.vue` 的模块说明里，有单测和页面测试各一条（给票 10 收尾核对用）。

**D4 实际取的默认（detail，起点）**
- 默认位置：主图左上角往里 8px，也就是老 K 线那一侧，不压图头；量不到主图时放在视口左上角 (8, 8)。
- 默认大小：跟着当前 pattern 的图撑开，不设固定宽高。bo_only（两个 node）实测约 106×158px，见 `evidence/06/topology-app-open.png`。
- 拖右下角改出的大小只在这一次打开、这一个 pattern 里有效；关掉重开、换 pattern 后又跟着图走。理由：各 pattern 的图大小差很多（约 220×250 到 510×190），记下一个大小，换个 pattern 就不合身。
- 位置记在浏览器的 `p2topo:rect` 键里；存不进时只在本页记住（`useFloatingPanel.ts` 原有的退路）。尺寸下限 160×80（待验证），层级 z-index 90。
- 和对照窗的不同：对照窗没记过时摆在副图左上，固定 640×420，大小也记。

**作答面板**
- 带 `data-feedback-keep`、开着作答面板时按了不关面板的：窗头（拖动）、`×`、右下角把手、节点（点节点切显隐）。
- 照现在的规矩关面板（不存）的：点边标签、点窗里空白处，这两处不带 keep。
- 双击节点也照现在关面板。节点带了 keep 以后，两下按下都不算「点面板外」，所以由浮窗在 dblclick 时显式关掉作答面板和 cut 面板，效果同点面板外。这一条是审查时规格审查指出后补的。

**改了的共享机制，以及后续票的核对**
- `TopologyControl` 的节点带了 keep，那行说明挪走了。
- `ChartArea` 网格第 2 行现在空着（高 0）。为了不动 07 的段落，行数没改，由后合回的一方对齐行数和注释。
- `.test-suite-e2e` 由 `scripts/e2e_suite_manifest.py` 重写过。
- 核对了未开始的 08、09、10：没有条文因此失真，没改票。10 要「开关拓扑浮窗时量 K 线」，并核对「不进 `Esc` 链」已写进代码，两项都已就位。
- 规格自认领后没有改过。

**测试**
- 前端单测：新增 `tests/components/TopologyWindow.spec.ts`，7 例，覆盖窗头与 `×`、默认位置与记下的位置、拖动、存储抛错、keep 标记、双击关面板、`Esc` 不关。`TopologyControl.spec.ts`、`ChartArea.*.spec.ts`、`tip-text.coverage.spec.ts` 照旧通过；`vue-tsc -b` 通过。
- 页面测试：新增 `e2e/topology-window.spec.ts`，4 例全过：
  - app、compare 下开关浮窗，`.kline-wrap-v2` 与主图的上沿、高度都不变；
  - 默认位置；
  - 没有弹层时 `Esc` 不关；
  - `×` 后勾选同步变关；
  - 拖动后关掉重开、刷新后重开，位置照旧；
  - 存储读写抛错（窗位置与面板开关两个键）时页面照常、本页记住；
  - 开着作答面板时拖动、点节点、`×` 不关面板、草稿原样，双击节点关面板。
- 用到拓扑面板的现有页面测试：`display-popover`（5 例）、`flow`（4 例）改后通过。
- 全量：在合并调度分支后的 `21cb49f1` 上跑 `run_suite.py run`，结果 ok=224、known=5，fail=1。失败的是 `tests/test_e2e_suite_manifest.py::test_manifest_in_sync`：拓扑浮窗新引了 feedback、bandCut 两个 store，清单没同步。重写清单（`e5c68710`）后单跑该文件 6 例通过。
- 合回前按改动挑出的页面测试：在 `e5c68710` 上挑中 66 个单元，65 ok、1 known。`miss-detection-walkthrough` 已登记为已知失败：夹具缺 `datasets/pkls/`，跑不起来。所以「点边标签」那段页面行为这次没有在页面上验证；改用两样核对：单测核对边标签不带 keep，`TopologyControl.spec.ts` 核对点边标签拉 PairListCard。

**审查**（`evidence/06/code-review-standards.md`、`code-review-spec.md`）
- 已修：
  - 悬停说明的术语改用词表第一名称；
  - 右下角把手补 keep；
  - 双击节点照现在关面板；
  - `ChartArea` 注释只写现状。
- 没改的坏味道及理由：
  - 网格空着的第 2 行：和 07 并行，不动对方段落，后合回的一方对齐；
  - `TopologyControl` 没人接的 `hover-node` emit：原有代码，本票范围外；
  - e2e 里 `openAnnotate`、`enterLinked` 与 `display-popover.spec.ts` 重复：各 spec 自带辅助函数是现有惯例；
  - PointerEvent polyfill、调大小把手的 CSS 重复：量小；
  - 直接查 `.main-chart` 的 DOM：沿用对照窗查 `.sub-outer` 的做法。
- 规格审查说「`.hint` 的 CSS 成了死代码」，不成立：点边标签弹出的明细卡片里，加载中、出错、caveats 三行还在用它。

**其他**
- 收尾自查：改动的产品文件（代码、测试、注释）里 grep `docs/research` 为空。只有 `evidence/06/` 的两份审查报告把它当检查项提了一句。
- 留证截图：`evidence/06/topology-app-open.png`（app 下默认位置）、`evidence/06/topology-with-feedback-panel.png`（compare 下开着作答面板）。
- 未安排人审：浮窗默认位置、大小是否顺手（D4）。原因：规格定由用户使用中判断；位置记在浏览器里，用户拖一下就改；后面没有票在它上面做判断。
