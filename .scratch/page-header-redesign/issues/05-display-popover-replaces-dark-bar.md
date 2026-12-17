# 显示设置弹层取代深色副图控件条

Status: ready-for-agent
Progress: done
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

- [x] 前端单测：摘要截法——各种组合下从后往前截，`peaks` 及其状态永远完整；悬停给出完整摘要；中英两版各断言一次。
- [x] 页面测试：深色条不再出现；显示档位、副图缩放、拓扑面板开关、滑块开关在弹层里都能用；诊断侧栏能用栏边小箭头和 `Shift+R` 开关（app、scan 下各一例）。
- [x] 页面测试：`Shift+K` 在 annotate、compare 下开关 peaks，焦点在输入框时打字不触发；app 下无效。
- [x] 页面测试：annotate 下弹层里只有 peaks 一行能点、其余变灰且悬停有原因；app 下 peaks 变灰。
- [x] 页面测试：在弹层勾掉一个 node，拓扑面板里那个节点同步显示为藏起；在拓扑面板点节点，弹层勾选同步。
- [x] 页面测试：开着作答面板时点 `display`、在弹层里切各开关（含副图缩放），作答面板不关；弹层开着时按一下 `Esc` 只关弹层，亮着的工具、选中都还在。
- [x] 用到 `panel-toggle-*`、`level-control`、副图缩放、`ref-peaks` 的现有页面测试与前端单测（如 `ChartArea.panels.spec.ts`）改成先开弹层后通过。
- [x] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）和三种弹层共用规矩的用法（给票 07、09）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。
- 未安排人审：显示档位放在弹层里要点两下是否够用（D2）；原因：规格定由用户使用中按感觉再定，后面没有票在它上面做判断。

## 完成记录

2026-12-16 ticket-05。合回提交 `257204c4`（`--no-ff` 合 `impl/05-display-popover-replaces-dark-bar`，分支尖 `a2179ef6`）。全量与挑出的页面测试跑在 `491c9b61` 上，它已含票 02、04 的合回；之后只改了一个页面测试文件 `e2e/feedback.spec.ts`（见「测试」），照规矩只重跑它。

**做成的样子**
- 图头最右 `display ▾`，按钮上常显摘要：peaks（开着时写，`loading` / `load_failed` / `empty` 跟在后面）· 当前显示档位（annotate 下不写）· `nodes k/n`（藏了 node 时）。图那一列不够宽时，档位、nodes 一段从后往前截成省略号，截光为止；按钮的下限是 `display ▾` 加 peaks 一段（三列网格，第三列最窄到 0），peaks 不会被裁。完整摘要在悬停。
- 点开是不挡图的弹层：从按钮往下展开、右沿对齐，只盖主图右上一角，没有遮罩，也没有确定 / 取消。分三节：
  - `layers`：`ref`（peaks 勾选，旁写 `Shift+K`）、`level`（三选一）、`nodes`（每个 node 一个勾选）；
  - `size`：`band_zoom`（`−` 读数 `+` `↺`，旁写 `Shift+wheel`）；
  - `panels`：`topology`、`slider`。
- 各看法同一个样子，用不上的控件变灰，悬停写原因：
  - annotate 下只有 peaks 能点：level、band_zoom 的按钮与 topology 勾选变灰，nodes 一行写空态 `none`；
  - app、扫描块下 peaks 变灰；
  - annotate、compare 下 slider 勾着、点不了，悬停写这两种看法下滑块常显。
  - 键名（`ref`、`level` 等）保持黑字，原因写在键名的悬停里。
- 深色副图控件条整条去掉：
  - 副图缩放控件仍归 `KlineChart.vue` 管（上限要按图高算），弹层开着时经 Teleport 传进 size 一节（落点 `components/bandZoomSlot.ts`），控件改成黑字、等宽；
  - 拓扑面板照旧是图上方一条，开关挪到 `panels` · `topology`；
  - 休眠草稿条暂在扫描块图上方单独一行，只在有休眠草稿时出现。
- 诊断侧栏：app、扫描块下右栏栏边常在、带小箭头（收着时整条栏边可点）。`Shift+R` 在 app、扫描块下开关它，和标注侧栏是同一个动作（`stores/panels.ts` 的 `toggleRight`）。
- `Shift+K` 开关 peaks（`components/peaksKey.ts`）：只在 annotate、compare 下打开了股票时起作用；焦点在输入框、下拉框里不接；带 Ctrl / Alt / Meta、按住连发都不接。弹层里点勾选不夺焦点（根上 `@mousedown.prevent`），点过勾选后快捷键照常。peaks 的规矩（默认关、换股票自动关、离开 annotate / compare 自动关、不记在浏览器里）没动。
- node 显隐：弹层勾选与拓扑面板里点 node 改同一个 `view.nodeVisible`。

**三种弹层共用的开关规矩（给票 07、09）**：`path2_web_ui/src/stores/popovers.ts`
- 接入：组件 `onMounted` 里 `pop.register({ key, root: () => 弹层根元素, opener: () => 开关元素 })`，`onBeforeUnmount` 撤下。开关写 `@click="pop.toggle(key)"`，弹层写 `v-if="pop.current === key"`，开关和弹层根都挂 `data-feedback-keep`。同一类有好几个下拉时各用各的 key。
- 一个时刻只开一个：`current` 只记一个。弹层开着时点另一个已登记弹层的开关，当前这个关上，这一下照常落到那个开关上，一下就切过去。
- `Esc`：只关弹层，不往下走。监听在 `App.vue` 的 setup 里用 `installPopoverGuards()` 挂到 window 的捕获阶段，比作答面板、cut 面板打开时才挂的 Esc 监听早，截下后 `stopImmediatePropagation`。
- 点外面：默认吞掉这一下（按下、松开、点击都不落到下面，作答面板也收不到，所以不关）；键盘按出的点击（`detail` 为 0）不吞。登记时加 `passThrough: true` 的，收起后这一下照常落到下面，票 07 的被拒下拉用它。
- 自己弹出来的下拉用 `pop.open(key)` 打开，会关掉开着的显示设置。
- `tests/stores.popovers.spec.ts` 用两个假弹层把这几条都写了单测，接入方照着写。

**与票面字面不同的地方**
- compare 下 slider 勾着、点不了：规格写「compare、app、scan 下，peaks 以外各行都能点」。但 compare（和 annotate）下 K 线下方的缩放滑块本来就常显、开关不起作用，做成点了却什么都不变的勾选不行，让它生效又违反「各开关的效果不变」。照规格总则「用不上的行变灰，悬停写原因」和示意稿那一屏的批注，做成灰。
- 键名不变灰：票里写「用不上的行变灰」，实现只让点不了的控件变灰，键名保持黑字（界面文字规则：灰字只给空态和点不了的控件），原因写在键名的悬停里。
- 点外面默认吞掉这一下：票里只要求机制「可选让点击落到下面」，显示设置用的是默认（吞掉）。理由：点外面只是想收起弹层时，不顺手关掉开着的作答面板、不改选中、不在图上起拖动。代价：弹层开着时点别的控件要点两下（第一下只收起弹层）；已登记弹层的开关除外。

**D6**：挪了位置的控件 `data-testid` 都不变：`ref-group`、`ref-peaks`、`ref-status`、`level-control`、`band-zoom-*`、`panel-toggle-topology`、`panel-toggle-slider`（要先点开弹层才有）。例外与变化：
- `panel-toggle-sidebar` 没了，诊断侧栏的开关是栏边小箭头 `detail-edge-toggle`（栏边 `detail-edge` 在 app、扫描块下常在）；
- 档位按下的类名从 `active` 变成 `on`（和图头别的按钮一套）；`panel-toggle-*` 从按钮变成勾选框；
- 新 testid：`display-group`、`display-button`、`display-popover`、`display-summary-head`、`display-summary-tail`、`display-row-level` / `-nodes` / `-band-zoom` / `-topology` / `-slider`、`display-node`（带 `data-node`）。

**新起的界面名字（D8，交票 10 汇总）**
- 规格列的：`display`、`layers`、`size`、`panels`、`ref`、`level`、`nodes`、`band_zoom`、`topology`、`slider`；
- 另有按键提示 `Shift+K`、`Shift+wheel`，和空态 `none`。

**改了的共享机制**（核对过未开始的票）
- 新 `stores/popovers.ts`（弹层规矩）。`App.vue` 挂 `installPopoverGuards` 与 `onPeaksKey`。`stores/panels.ts` 加 `toggleRight`；`columnKeys.ts` 的 `Shift+R` 扩到 app、扫描块。
- `ChartArea.vue` 去掉深色条：四行改成休眠草稿条、拓扑、提示条、图那一列；右栏栏边常在。`ChartHeader.vue` 最右换成 `DisplaySettings.vue`。`KlineChart.vue` 副图缩放的 Teleport 落点改成 `bandZoomSlot.ts`。
- 页面测试：新辅助 `e2e/displayPopover.ts`（`openDisplay` / `closeDisplay`）；`e2e/feedback.spec.ts` 量光标的那段改成每次现算竖带边的横坐标。清单照代码重写，`sample-note` 登记 serial。`dev-ui-replication` 三张整页截图基线重拍，只差在页头、图上方没有深色条、图头最右是 display、K 线区相应变高；K 线与记号不变，看过实际图。
- 核对未开始的票：06、07、08、09、10 的条文都仍成立，没改。给票 10 的一句：按钮下限是 `display ▾` 加 peaks，图那一列再窄时图头会往右溢出（不裁 peaks），要靠第 2、3 步和折行接住。

**测试**
- 前端单测：205 个文件 2919 条全过，含 `tip-text.coverage.spec.ts`；`vue-tsc -b` 无错。
- 全量（`run_suite.py run`，合进调度分支后的 `491c9b61`）：ok=225，known=5，都是清单里已登记、与本票无关的旧失败；没有新失败。
- 按改动挑出的页面测试（同一提交，65 个单元）：62 ok；1 known（`miss-detection-walkthrough`）；1 `conflict?`（`annotate-rally-random`，清单里早已登记单独跑，单独重跑通过）；1 fail（`feedback`）。
  - `feedback` 的那一例（:641，选中反馈后量竖带边上的光标）在本分支上时好时坏，调度分支上连跑 5 遍都过。加打点查到：测试在点选之前算好竖带边的横坐标，而左栏内容到得晚、左栏从约 256 变宽到 335，图跟着往右挪了约 80 像素，先算好的坐标落不到边上，光标读到十字。本分支没改左栏，只是走到这一步的快慢变了，碰上的机会多了。修法是测试里每次现算横坐标（`a2179ef6`，只改测试文件），之后单独跑 3 遍都过。
  - 之前一遍（合票 04 之前的 `75fd6d14`）里出过两个 `conflict?`：`feature-name-def` 是前端开发服务的端口被别的进程抢先占了，重跑通过，不登记；`sample-note` 并行时「行首的 add」一例拖完读到的日期还没变，单独两次通过，登记 serial（票 03 合回那遍它并行通过）。
  - `miss-detection-walkthrough` 已改（档位、拓扑改走弹层，诊断侧栏改走栏边箭头），但它是已知失败（共用数据里没有 `datasets/pkls/`），没跑到，改的这几行没验证过。
- 新加：单测 `stores.popovers.spec.ts`、`components/displaySummary.spec.ts`（摘要截法，中英各一次）、`components/DisplaySettings.spec.ts`；页面测试 `display-popover.spec.ts`，5 例对应验收各条，另含「截光再窄」与「点过勾选后 Shift+K 照常」。改成先开弹层的旧测试：单测 `ChartArea.panels`、`ChartArea`、`ChartArea.annotate`、`TopBar`、`columns`、`scan-tier`；页面测试 `subchart-band-zoom`、`subchart-scroll-drag`、`annotate-ref-peaks`、`annotate-rally-random`、`annotate-open-by-symbol`、`fold-rows`、`kline-ctrl-wheel-right-anchor`、`feedback-panel-keep`、`flow`、`scan-tier`、`sidebar-chart-focus`、`columns`、`disabled-buttons-gray`、`annotate-compare`、`miss-detection-walkthrough`。
- 改动文件里 grep `docs/research` 为空。

**审查**：两份报告在 `evidence/05/review-standards.md`、`review-spec.md`。

已改的：
- 弹层规矩的模块说明只写现状；
- 点另一个弹层的开关一下切过去（规格审查第 1 条）；
- peaks 段真的不截（第 2 条，按钮改网格加下限）；
- 键名、按键提示不变灰；
- 悬停照翻译规则写（`level:` 开头；`点 node`；中文版也写 `Shift+wheel`）；
- 右栏收起并成 `panels.toggleRight`（重复分支）；
- `appRows` 改名 `drawsApp`，摘要的类名 `.pk` / `.dsum` 改成 `.peaks-part` / `.rest-part`（`.pk` 撞词表的 pk）；用 `appTip()` 收掉 8 处三元；
- annotate 下 nodes 一行写空态 `none`；
- 测试里去掉开发历史的说法；`scan-tier.spec.ts` 里过时的「深色条里不再有」注释改掉。

没改的坏味道及理由：
- `peaksKey.ts` 与 `columnKeys.ts` 的修饰键判断各写一行：两行就地写更好读，抽出去要多一层跳转。
- annotate 下占位的 `−` `+` `↺` 抄了 `.band-zoom-btn` 的样子：真控件的样式是 KlineChart 的 scoped 样式，跨组件共用 scoped 样式要改结构，不值。
- 单测各自内联「点开 display」：一行就地写清楚，页面测试才有共用辅助（那边要等弹层出现）。

- 未安排人审：显示档位放在弹层里要点两下是否够用（D2）；原因：规格定由用户使用中按感觉再定，后面没有票在它上面做判断。
- 未安排人审：点外面收回显示设置时这一下被吞掉、不落到下面，用起来顺不顺手；原因：只有用户使用中判断得了，后面没有票在它上面做判断；要改成落到下面，只需登记时加 `passThrough`。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D2 写明只有用户使用中能定，照抄成未安排人审；没有 build-on point，不设人审闸。
