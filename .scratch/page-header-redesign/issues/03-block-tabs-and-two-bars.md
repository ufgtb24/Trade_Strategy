# 块页签与两条头：页头管流程和系统，图头管这张图怎么看

Status: ready-for-agent
Progress: in-progress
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

- [ ] 页面测试：两块切换——扫描块里看不到 `mode`、`pattern` 选择器、`next`；从 compare 进扫描再点 `annotation` 落回 compare（annotate、app 各一例）；扫描块 `tool` 只有 `brush`，点亮后常亮，再点、`Shift+,`、换股票熄。
- [ ] 页面测试：图头最左显示股票代码，复制按钮能用（复制成功的 toast 照旧）；主图顶部正中不再有，annotate 下代码不压在 K 线上。
- [ ] 开着作答面板时点 `tip` 不关面板；点块页签、`mode` 关面板（同现在）。
- [ ] 用到 `mode-scan`、主图中文「框选」按钮、主图股票代码、深色条 active 下拉的现有页面测试与前端单测（如 `TopBar.mode.spec.ts`、`ChartArea.activePattern.spec.ts`）改到新位置后通过；`data-testid` 不变。
- [ ] annotate 下 K 线区不比本票之前矮（同一视口下截图或量 DOM，数写进完成记录）；compare、app、scan 下主图顶上留白仍是 40px。
- [ ] 新加的悬停中英两版，`path2_web_ui/tests/tip-text.coverage.spec.ts` 通过。
- [ ] 完成记录列出本票新起的界面名字（D8，交票 10 汇总）。
- [ ] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。
- 未安排人审：从扫描回 `annotation` 落回进扫描前的看法是否顺手（D5）；原因：规格定由用户使用中判断，后面没有票在它上面做判断或耗费大的步骤。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」已写明 D5 由用户使用中判断、D6 由检查判明，照抄；没有 build-on point，不设人审闸。
