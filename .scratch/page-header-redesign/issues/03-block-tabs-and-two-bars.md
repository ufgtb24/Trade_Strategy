# 块页签与两条头：页头管流程和系统，图头管这张图怎么看

Status: ready-for-agent
Progress: done
Blocked by: none
Claimed: 2026-12-16 parallel-tickets ticket-03 @ worktree impl/03-block-tabs-and-two-bars

本文件中所有项目内路径均相对 repo root。

## Purpose

用户一眼分得清一个按钮是在改流程、换整页，还是在改这张图怎么看：scan 成为和标注并列的一块，看法和工具挪到紧贴图上方的图头。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 1 条（页面分区与分条的判据）、第 2 条（块：标注、扫描两个页签，含已排除的做法）、第 6 条（tip 单独在页头最右）、第 10 条（股票代码加复制按钮、`tool` 与 `brush`、app 名和运行状态、会变灰的按钮）；第 11 条「页头、图头改成白底」；「约束」的「纵向的底线」（annotate 下主图顶上留白）、「不打断作答面板」表中块页签、`mode`、`tip` 三行；「会话取的默认」D5、D6；「验收」页面测试第 1 项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`（只看样子，样子以 spec 文字为准）；纵向空间账见同目录 `inventory.md`。
- 现有代码：`path2_web_ui/src/components/TopBar.vue`、`App.vue`、`ChartArea.vue`（`.header-row` 里的 active pattern 下拉与 `ParamsChip`）、`KlineChart.vue`（浮在主图左上的中文「框选」按钮；主图顶部正中的股票代码与复制按钮 `.symbol-title-bar`，现在绝对定位画在主图顶上留白里）、`path2_web_ui/src/stores/view.ts`（`enterScan` / `leaveScan`，scan 在内部是 `mode = 'app'` 加 `appSource = 'scan'`）。

## Inherited Direction

- **分条的判据**：页头上的东西不控制图怎么看，换股票、换看法都不影响它们；图头上的东西都作用在图这一列上。防的是混在一行时用户分不清在改流程还是改图。
- **两层用两种控件**：块页签没选上的灰字、选上的黑字加下划线；看法 annotate / compare / app 是图头上的分段按钮，黑字带框，按下的加黑框和底部粗线。不把「换整页」和「换看法」当一回事。
- **已排除**（用户定，不要做回来）：把 compare、app 拆成更细的页签（比对买点要来回切很多次）；Office 式功能区加收起；页头能收起。
- **块页签名字定为 `annotation`、`scan`**，不用 `rounds`：`annotation` 是名词指一块地方，`annotate` 是动词指动作（`GLOSSARY-MAP.md`「命名规则」第 1 条）。
- **`tool` 只列当前看法用得上的按钮**，不放一排灰按钮。`brush` 取代主图左上的中文「框选」按钮，规矩照旧：点亮后常亮，直到再点、`Shift+,` 或换股票才熄；悬停写明这一点，因为 box 们是点亮一次只用一次。
- **tip 不收进两级、不和面板开关放一起**：切语言多半是正在读某条悬停看不懂、临时切一下；它管整页，所以在最外层页头。
- **股票代码加复制按钮从主图顶部正中挪到图头最左**，两块都有。它和下一条绑在一张票里：代码标签现在就画在主图顶上留白里，留白先缩、标签后挪，中间这段 annotate 下代码会压到 K 线上。
- **annotate 下主图顶上留白缩到只够价格轴最上面的刻度字**；compare、app、scan 下保持 40px 不缩。理由：bo、pk 的记号和编号最高要伸出 K 线区上沿约 20px（`render/chart.ts` 的 `PEAK_ID_STACK_PT`、`BO_STACK_PT`、`PRICE_PAD_RATIO`），缩了就切掉主图内容；annotate 下最高那根 K 线上方什么都不画。具体数是 D1 的起点，由票 10 实测。
- **D6**：挪了位置的控件 `data-testid` 不变。
- 界面文字、配色、悬停两版照 spec「约束」（`~/.claude/rules/ui-text-style.md`、`~/.claude/rules/color-vision.md`、`.claude/rules/ui-tip-bilingual.md`）。新起的名字照 `GLOSSARY-MAP.md`「命名规则」取、不进词表（D8）。

## What to build

- **页头**（整宽、白底）：最左块页签 `annotation` `scan`；标注块里暂时照旧放 `pattern` 选择器与 `next` 一格（票 08 换成流程导航），`symbol` / `random` 暂留原处（票 04 挪走）；扫描块里这里是 `active` 下拉加 `ParamsChip`（从深色条挪来）；`tip en zh` 在最右。
- **图头**（紧贴图上方、只横跨图那一列、白底）：最左是股票代码加复制按钮（从主图顶部正中挪来）；`mode` annotate / compare / app（扫描块里没有）；`tool`（annotate：`box` `point`；compare：`box` `point` `feedback`；app、扫描块：`brush`）；compare、app 下 app 名和运行状态；当前 pattern 没有 app 时 `compare`、`app` 变灰（同现在）。`ref peaks` 暂放在图头最右（票 05 收进 `display`）。
- **两块切换**：切到扫描块，页头换成 `active` + `ParamsChip`，左栏是扫描面板，图头没有 `mode`、`tool` 只有 `brush`，右栏是诊断侧栏；切回标注块，回到进扫描前的那种看法（D5），股票怎么带沿用 `enterScan` / `leaveScan`。scan 不再是 mode 的一档。
- 主图左上的中文「框选」按钮、主图顶部正中的股票代码去掉；annotate 下主图顶上留白照上面缩。
- 深色条里除 active 下拉与 `ParamsChip` 外的东西、提示条、拓扑面板本票不动（票 05、06、07）。

## Scope and exclusions

- 不做显示设置弹层（05）、通知区（07）、流程导航（08）、左栏顶行（04）、`--chip-bg` 加深（04）、按宽度压缩与折行（10）。
- 扫描功能本身、标注侧栏、诊断侧栏的内容不改。
- 合回后的页面要能照常用：用户就在调度分支上用标注工具。

## Acceptance criteria

- [x] 页面测试：两块切换——扫描块里看不到 `mode`、`pattern` 选择器、`next`；从 compare 进扫描再点 `annotation` 落回 compare（annotate、app 各一例）；扫描块 `tool` 只有 `brush`，点亮后常亮，再点、`Shift+,`、换股票熄。
- [x] 页面测试：图头最左显示股票代码，复制按钮能用（复制成功的 toast 照旧）；主图顶部正中不再有，annotate 下代码不压在 K 线上。
- [x] 开着作答面板时点 `tip` 不关面板；点块页签、`mode` 关面板（同现在）。
- [x] 用到 `mode-scan`、主图中文「框选」按钮、主图股票代码、深色条 active 下拉的现有页面测试与前端单测（如 `TopBar.mode.spec.ts`、`ChartArea.activePattern.spec.ts`）改到新位置后通过；`data-testid` 不变。
- [x] annotate 下 K 线区不比本票之前矮（同一视口下截图或量 DOM，数写进完成记录）；compare、app、scan 下主图顶上留白仍是 40px。
- [x] 新加的悬停中英两版，`path2_web_ui/tests/tip-text.coverage.spec.ts` 通过。
- [x] 完成记录列出本票新起的界面名字（D8，交票 10 汇总）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。
- 未安排人审：从扫描回 `annotation` 落回进扫描前的看法是否顺手（D5）；原因：规格定由用户使用中判断，后面没有票在它上面做判断或耗费大的步骤。

## 完成记录

2026-12-16 ticket-03。合回提交 `8b2fde31`（`--no-ff` 合 `impl/03-block-tabs-and-two-bars`，分支尖 `d6fa5683`；最后一次改代码或测试的提交是 `3dd465d9`）。

**做成的样子**
- 页头（白底，整宽）：最左块页签 `annotation` `scan`（没选上灰字，选上黑字加下划线）；标注块是 `pattern` 选择器与 `next` 一格，扫描块是 `active` 下拉与 `ParamsChip`；`symbol`、`random` 暂留页头（两块都在，票 04 挪走），`not_found` 挂在输入框旁；`tip en zh` 在最右。
- 图头（新组件 `path2_web_ui/src/components/ChartHeader.vue`，紧贴图上方、只横跨图那一列，右栏与它并排）：最左股票代码（数据，自然字体浅灰底）加复制按钮（复制成功照旧弹 toast）；`mode` annotate / compare / app（扫描块里没有）；`tool`（annotate：`box` `point`；compare 多 `feedback`；app 与扫描块：`brush`）；compare、app 下 app 名与运行状态；`ref peaks` 暂放最右（票 05 收进 `display`）。
- 主图左上的中文「框选」按钮、主图顶部正中的代码都去掉了。annotate 下 K 线区上沿 8px，compare、app、扫描块 40px（`render/chart.ts` 的 `mainGridTop`，模块说明写了 40 的理由）。
- 两块切换：点 `scan` 进扫描块（股票照 `enterScan`）；点 `annotation` 回到进扫描前的那种看法（`view.preScanMode` + `appLink.enterAnnotationBlock`），那种看法这时用不了（没有 app、回去落的那只为空）就落在 annotate；股票照 `leaveScan`。
- brush 亮没亮上提到 `stores/brush.ts`，`KlineChart` 照它切主图光标态。规矩照旧：点亮后常亮，再点、`Shift+,`、换股票熄；另外 Esc、换 active pattern、关时段卡片、换到 annotate / compare 也熄（Esc 以前只改按钮样子，现在主图光标态也一起退出）。悬停两版写明它和 box 们不同。
- 页头、图头一行时高度不随块、看法变（`min-height` 31 / 27）：页面测试里实测过扫描块和标注块两条头的高度相同。

**D1 实测**（annotate，AAPL，无头 Chrome；量法 `evidence/03/measure-heights.spec.ts.txt`，数在 `evidence/03/heights-before.json`、`heights-after.json`）

| 视口 | 改前：页头 + 留白 = K 线区上沿 | 改后：页头 + 图头 + 留白 = K 线区上沿 | K 线区高 改前 → 改后 |
|---|---|---|---|
| 1640×850 | 31 + 40 = 71 | 31 + 27 + 8 = 66 | 463.2 → 467.2 |
| 2560×1440 | 31 + 40 = 71 | 31 + 27 + 8 = 66 | 935.2 → 939.2 |

annotate 下 K 线区高了 4px，守住 ≤ 71。compare、app、扫描块的 K 线区上沿 40 由页面测试 `scan-tier.spec.ts`「图头」一例量 grid top。最大化浏览器里的截图实测留给票 10。

**D5、D6**
- D5 照默认实现。限制：进扫描前的看法只记在页面内存里，在扫描块里刷新后再点 `annotation` 落在 annotate（`stores/lastView.ts` 只记股票）。
- D6：挪了位置的控件 `data-testid` 都不变：`mode-*`、`tool-*`、`linked-app`、`app-status`、`ref-*`、`pattern-group`、`next-*`、`tip-*`、`symbol-input`、`random-button`、`select[data-role="active-pattern"]`。
  - `scan` 页签沿用 `mode-scan`，选上时类名仍是 `on`。
  - 图头的股票代码仍带类名 `symbol-title-bar` 和 `data-symbol`：三十多个页面测试拿它当「图开了」的记号，一个都不用改。
  - 新 testid：`block-tabs`、`block-annotation`、`active-group`、`chart-header`、`copy-symbol`、`tool-brush`。去掉了 `mode-sep`。

**新起的界面名字（D8，交票 10 汇总）**
- 块页签：`annotation`、`scan`；
- 图头：`brush`；
- 扫描块页头：`active`。审查提了一句 `active` 是形容词，和界面文字规则「字段名用名词」不合；它是 D8 列的名字，一并请用户过目。

**改了的共享机制**（核对过未开始的票）
- `TopBar.vue` 换了结构；新组件 `ChartHeader.vue`；`ChartArea.vue` 改成四行网格（深色条、拓扑、提示条、图那一列 `.chart-col` = 图头 + `KlineChart`），右栏与图头并排；`no_scan` 盖住图那一列（连图头）。
- `stores/brush.ts`（新）；`stores/panels.ts` 加 `paramsDrawer`（参数抽屉开没开，不记）；`stores/view.ts` 加 `preScanMode`；`stores/appLink.ts` 加 `enterAnnotationBlock`；`render/chart.ts` 加 `MAIN_GRID_TOP_ANNOTATE`、`mainGridTop`，`buildMainOption` 收 `top`。
- `ParamsChip.vue` 挪到白底页头：⚠ 和 ? 改黑字（浅黄 ⚠ 在白底上看不见，灰字只该给点不了的控件），chip 压矮到不比页头输入框高；其余样子与行为不动。
- 页面测试清单 `.test-suite-e2e` 照代码重写（新文件进各单元盯着的路径）；`dev-ui-replication` 三张整页截图基线重拍（只差在页头、图头，K 线与记号不变，看过实际图）。
- 核对未开始的票：只有票 05「现有代码」里 peaks 那句变假（「现在在 `TopBar.vue`，票 03 暂放图头最右」），同次锁内改成在 `ChartHeader.vue` 最右。04、06、07、08、09、10 的条文仍成立。

**测试**
- 前端单测：202 个文件 2890 条全过，含 `tip-text.coverage.spec.ts`；`vue-tsc` 无错。
- 全量（`run_suite.py run`，合进调度分支后的 `9b21c3af`）：ok=225，known=5，都是清单里已登记、与本票无关的旧失败；没有新失败。
- 按改动挑出的页面测试（同一提交，64 个单元）：62 ok；1 known（`miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`）；1 fail（`dev-ui-replication`，整页截图基线因页头、图头换样子而不同）。重拍基线（`3dd465d9`）后单独重跑，4 例全过。之后只合进了 `.scratch/` 下的改动，没有重测。
- 新加的页面测试：
  - `scan-tier.spec.ts`：两块切换含三种看法各一例回到原来那种、brush 规矩、图头代码与复制、K 线区上沿、换块两条头高度不变；
  - `feedback-panel-keep.spec.ts`：作答面板开着时点 tip 不关，点 `mode`、块页签 `scan` 关。
- 改动文件里 grep `docs/research` 为空。

**审查**：两份报告在 `evidence/03/review-standards.md`、`review-spec.md`。

已改的：
- `annotation` 页签悬停照翻译规则写（冒号前 `annotation`、`sample`）；
- brush 悬停写准熄灭方式，并加单测断言两版；
- 注释去掉开发历史和旧叫法（顶栏、scan 档、两档）；
- 「高度定死」的注释改成实际写法；
- `ParamsChip` 头注释去掉研究编号。

没改的坏味道及理由：
- 页头、图头的 `.grp`、`.key`、`.entry` 样式重复：两条头在票 05、07、08、10 里还要分头改（display、通知区、流程导航、按宽度压缩），现在抽共用样式容易抽错，等票 10 定型后再看。
- 两个单测文件各写一份三行的 `Heads` 包装：就地写更好读。
- `TopBar.mode.spec.ts`、`TopBar.spec.ts` 文件名没改：两个文件里页头、图头都测，`describe` 名写明测的是哪条头。
- `enterAnnotationBlock` 放在 `appLink`：它要用 `appLink.available`，而 `view` 不反过来 import `appLink`（现有分层），和 `setMode` 放在一处。
- `ParamsChip` 浏览态的灰字和红点：属于扫描功能本身的样子，票里写不改。

- 未安排人审：从扫描回 `annotation` 落回进扫描前的看法是否顺手（D5）；原因：规格定由用户使用中判断，后面没有票在它上面做判断或耗费大的步骤。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」已写明 D5 由用户使用中判断、D6 由检查判明，照抄；没有 build-on point，不设人审闸。
