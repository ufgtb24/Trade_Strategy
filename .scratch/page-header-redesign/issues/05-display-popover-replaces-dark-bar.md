# 显示设置弹层取代深色副图控件条

Status: ready-for-agent
Progress: in-progress
Blocked by: 03
Claimed: 2026-12-16 parallel-tickets ticket-05 @ worktree impl/05-display-popover-replaces-dark-bar

本文件中所有项目内路径均相对 repo root。

## Purpose

「图上画什么、副图多高、摆哪些面板」收进图头右端一个 `display` 弹层，三种看法下同一个样子、按钮上常显摘要，深色条整条去掉，K 线上方不再被一条随看法伸缩的控件条占掉。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 5 条（显示设置全部）、第 8 条（深色条里每样的新家，休眠草稿条除外）；第 1 条「浮层」；「约束」的「图头」压法第 1 步（`display` 摘要截法）、「不打断作答面板」表中 `display` 一行、「`Esc`」整条、「查看能力只挪不删」；「会话取的默认」D2、D6；「验收」前端单元测试「显示设置摘要的截法」、页面测试中深色条、`Shift+K`、作答面板不关、`Esc` 几项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/components/ChartArea.vue`（`.header-row`：显示档位、`#band-zoom-slot`、`Topology` / `Sidebar` / `Slider` 开关、`DormantDraftBanner`）、`KlineChart.vue`（副图缩放经 Teleport 传到 `#band-zoom-slot`；`Esc` 一层层往外退的处理）、`TopologyControl.vue`（点节点切 node 显隐）、`columnKeys.ts`（`Shift+R`）、`ColumnEdge.vue`、`peaks` 的状态与规矩（票 03 暂放在图头 `ChartHeader.vue` 最右的 `ref-group`）。

## Inherited Direction

- **弹层按维度分三节**：`layers`（`ref` peaks 勾选旁写 `Shift+K`；`level` 显示档位三选一；`nodes` 每个 node 一个勾选）、`size`（`band_zoom`：`−` 读数 `+` `↺`，旁写副图上 `Shift+滚轮` 同）、`panels`（`topology`、`slider`）。
- **做不挡图的弹出层，不做屏幕正中的对话框**：改了要当场在副图上看效果；带遮罩的对话框会盖住或关掉作答面板；里面没有要填的字、改了立刻生效，不要确定 / 取消。点外面、`Esc`、再点 `display` 都关。
- **按钮上常显摘要**：`peaks`（开着时写，`loading` / `load_failed` / `empty` 跟在后面）、当前显示档位、`nodes k/n`（藏了 node 时）。放不下时从后往前截成省略号、完整的进悬停；**`peaks` 永远不截**。理由：peaks 默认关、换股票自动关，是为了防参照层常开把眼睛往算出来的东西上带，它开着时外面必须一眼看得出。
- **`Shift+K` 开关 peaks**：它是唯一每看一张图都要重新开的显示开关。只在 annotate、compare 下起作用；焦点在输入框里时不抢字。peaks 的规矩不变：默认关、换股票自动关、离开 annotate / compare 自动关、不记在浏览器里。
- **node 显隐**：弹层里一份完整勾选，拓扑面板里点节点照旧能切，两处改同一个开关。理由：拓扑面板之后改成默认关着的浮窗，弹层里不放一份，这种查看能力就被藏起来了。
- **各看法下弹层同一个样子**，用不上的行变灰、悬停写原因：annotate 下只有 peaks 能点；compare 下都能点；app、scan 下 peaks 以外都能点。
- **显示档位留在弹层里，要点两下**（D2，用户判断显示控制是低频的；用起来常切再提到图头或加快捷键）。
- **三种新弹层（显示设置、流程面板、通知下拉）共用一套开关规矩，本票建、票 07 和 09 接入**：同一时刻只开一个，开一个就关掉另一个；有弹层开着时一下 `Esc` 只关弹层，不往下走（排在右键菜单 → 面板 → 亮着的工具 → … 那条链的最前）；弹层及其开关不关作答面板（`data-feedback-keep`）。票 07 的被拒下拉还要求「点外面收回时这一下点击照常落到下面」，机制要能支持。
- **深色条里每样的新家**：显示档位 → `level`；副图缩放 → `band_zoom`；`Topology` → `panels` · `topology`；`Slider` → `panels` · `slider`；`Sidebar` → 右栏栏边小箭头加 `Shift+R`，和标注侧栏同一套，`Shift+R` 在 app、scan 下也起作用（用户已认可）。active 下拉、`ParamsChip` 已由票 03 挪到扫描块页头。
- **查看能力只挪不删**：显示档位、node 显隐、拓扑面板、诊断侧栏、副图缩放、滑块改后都还在。
- **D6**：`data-testid` 不变（控件现在要先打开弹层才点得到）。界面文字、配色、悬停两版照 spec「约束」；新起的名字照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。

## What to build

- 图头最右的 `display` 按钮与弹层（上面三节），按钮上的摘要与截法。
- `Shift+K`；`Shift+R` 扩到 app、scan；诊断侧栏的栏边小箭头。
- 三种弹层共用的开关规矩（一个时刻一个、`Esc` 优先、不关作答面板、点外面收回时可选让点击落到下面），`display` 是它的第一个用户。
- 深色条整条去掉；`ref peaks` 从图头的暂放处收进弹层。
- 休眠草稿条在票 07 搬进通知区之前，暂作为扫描块图上方单独一行照旧显示（只在有休眠草稿时出现）。
- 拓扑面板本票照旧是图上方的一条，只是开关挪进弹层（票 06 改浮窗）。

## Scope and exclusions

- 不做拓扑浮窗（06）、通知区与休眠草稿的新样子（07）、流程面板（09）、图头按宽度的第 2、3 步压缩与折行（10）。
- 主图、显示栏、副图里画的内容不变；各开关的效果不变，只换位置和控件。

## Acceptance criteria

- [ ] 前端单测：摘要截法——各种组合下从后往前截，`peaks` 及其状态永远完整；悬停给出完整摘要；中英两版各断言一次。
- [ ] 页面测试：深色条不再出现；显示档位、副图缩放、拓扑面板开关、滑块开关在弹层里都能用；诊断侧栏能用栏边小箭头和 `Shift+R` 开关（app、scan 下各一例）。
- [ ] 页面测试：`Shift+K` 在 annotate、compare 下开关 peaks，焦点在输入框时打字不触发；app 下无效。
- [ ] 页面测试：annotate 下弹层里只有 peaks 一行能点、其余变灰且悬停有原因；app 下 peaks 变灰。
- [ ] 页面测试：在弹层勾掉一个 node，拓扑面板里那个节点同步显示为藏起；在拓扑面板点节点，弹层勾选同步。
- [ ] 页面测试：开着作答面板时点 `display`、在弹层里切各开关（含副图缩放），作答面板不关；弹层开着时按一下 `Esc` 只关弹层，亮着的工具、选中都还在。
- [ ] 用到 `panel-toggle-*`、`level-control`、副图缩放、`ref-peaks` 的现有页面测试与前端单测（如 `ChartArea.panels.spec.ts`）改成先开弹层后通过。
- [ ] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）和三种弹层共用规矩的用法（给票 07、09）。
- [ ] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。
- 未安排人审：显示档位放在弹层里要点两下是否够用（D2）；原因：规格定由用户使用中按感觉再定，后面没有票在它上面做判断。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D2 写明只有用户使用中能定，照抄成未安排人审；没有 build-on point，不设人审闸。
