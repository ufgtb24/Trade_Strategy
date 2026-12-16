# 左栏顶行放 symbol 与 random，名字底色加深一档

Status: ready-for-agent
Progress: done
Blocked by: 03
Claimed: 2026-12-16 parallel-tickets ticket-04 @ worktree impl/04-left-top-row-symbol-and-chip-bg

本文件中所有项目内路径均相对 repo root。

## Purpose

找图的入口（输代码、随机抽）和找图清单待在一起，用户起的名字在白底的页头、图头上看得出来。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 3 条（左栏顶行）、第 11 条（名字底色加深一档）；第 7 条「几处照旧」中挂在控件旁的小状态；「约束」「不打断作答面板」表中 `symbol`、`random` 一行；「会话取的默认」D6、D7；「验收」页面测试第 2 项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/components/TopBar.vue`（`symbol` 输入框、`random`、`not_found` 与 random 的状态）、`LeftPanel.vue`、`FinderList.vue`、`App.vue` 的 `--chip-bg`、`path2_web_ui/src/render/annotateLanes.ts`（模块说明写明它和 `--chip-bg` 同值）。

## Inherited Direction

- **symbol、random 放左栏页签上面，单占一行，四个页签共用；只在标注块**（扫描块的左栏是扫描面板，不见 symbol）。理由：左栏是找图清单，输代码、随机抽都是在找图，random 抽到的图本来就记进左栏 random 页。
- **代价用户已接受**：左栏收起时要先展开才能输代码、抽图。
- **状态单占顶行下面一行，不浮在页签上**：`not_found`，random 的 `loading` / `load_failed` / `empty`；改输入、下一次点 random、或抽完就消失。理由：左栏最窄 220px 时，浮起的状态会盖住最右的 `questions` 页签，而它正是答题入口。
- **`--chip-bg` 从 `#f4f4f5` 加深一档，约 `#e4e4e7`（D7，起点值）**。理由：原来浅灰页头上的浅灰底几乎看不出，新方案又把 pattern 名、特征名搬进了页头。它改的是全局，别处同值的地方要逐处核对跟不跟着变（如副图特征轨标题里的特征名）。
- **D6**：`data-testid` 不变。界面文字、配色、悬停两版照 spec「约束」；新起的名字照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。

## What to build

- 标注块左栏顶上一行：`symbol` 输入框加 `random`；有状态时下面多一行写状态。页头里不再有它们。
- `--chip-bg` 加深，逐处核对用到它或与它同值的地方（含 `annotateLanes.ts`），跟着变的改、不该变的写明理由。

## Scope and exclusions

- 不改输代码、random 的行为本身（落在哪种看法、记进 random 页、对股票列表核对）。
- 不改左栏四个页签的内容。

## Acceptance criteria

- [x] 页面测试：在左栏顶行输代码回车打开那只股票；输错显示 `not_found`，状态在顶行下面一行、不盖住任何页签（左栏拖到最窄时 `questions` 页签仍能点中）；改输入后状态消失；random 能用，`loading` 等状态同样不盖页签。
- [x] 扫描块左栏没有 symbol、random；左栏收起时它们随左栏收起。
- [x] 开着作答面板时点 `symbol`、`random` 关面板（同现在）。
- [x] `--chip-bg` 核对清单写进完成记录（每处：跟着变 / 不变及理由）；截一张页头、图头上有名字的图放进 `evidence/04/`，供票 10 列给用户看（D7）。
- [x] 用到 `symbol-input`、`random-button` 的现有页面测试与前端单测改到新位置后通过。
- [x] 新加的悬停中英两版，`tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。
- 未安排人审：名字底色加深后深浅是否合适（D7）；原因：只是一个颜色值，后面的票不在它上面做判断；规格定的是实施后截图给用户看一眼，由票 10 的完成记录列出。

## 完成记录

合回 `4fd9ccb1`（分支 `impl/04-left-top-row-symbol-and-chip-bg`，测过的提交 `cc1500a1`）。

**做了什么**
- 新组件 `path2_web_ui/src/components/SymbolRandomRow.vue`：`symbol` 输入框加 `random`，挂在 `LeftPanel.vue` 标注块那一侧、四个页签上面单占一行；扫描块里不见、随左栏收起（都是只藏不拆）。页头 `TopBar.vue` 里删掉了这两样。输代码、random 的行为本身没动（落在哪种看法、记进 random 页、对股票列表核对）。
- 状态（`not_found`，random 的 `loading` / `load_failed` / `empty`）在顶行下面另占一行；改输入、回车、点 random 清掉旧状态，`loading` 抽完才消失；random 正在取时又输错代码，两个一起写（不让 `not_found` 顶掉 `loading`）。
- `data-testid` 不变（`symbol-input`、`random-button`、`symbol-status`、`random-status`，D6），另加 `left-top-row`、`left-top-status`。
- 顶行实测宽约 229px，页签那一行约 256px，左栏宽度不因顶行变。
- 悬停改了两条（中英两版）：左栏 random 页签与 random 空页的说明里「顶栏 random」改成「上面的 random」。模块说明里讲 symbol、random 位置的旧说法跟着改（TopBar、FinderList、LeftPanel、`stores/finder.ts`、`stores/view.ts`、`annotate/symbolInput.ts`、两个 `directLinks.ts`、`feedbackPanel.ts`）。
- detail 默认的改动：输入框宽 110px → 96px（照示意稿），理由是让顶行不比页签行宽。

**`--chip-bg` 核对清单**（`#f4f4f5` → `#e4e4e7`，D7）
- 跟着变（名字、用户写的内容的底）：
  - `App.vue` 的 `--chip-bg`；
  - 页头 `next` 里别的 pattern 的名字（`TopBar.vue` `.name`）、图头的股票代码（`ChartHeader.vue`）；
  - 提示条里的名字（`AnnotationNotices.vue` `.biz`）；
  - 侧栏的特征名、定义、note 与作答选项按钮（`annotationPanel.css` `.ann-biz`、`.ann-btn.word`），样本页的 pattern 名（`BoxPanel.vue` `.ann-pat`）；
  - 清单里的股票代码、pattern 名（`PatternNames.vue`、`FinderList.vue`、`QuestionList.vue`、`RemarkItem.vue` 的 `.chip`）；
  - 特征定位窗里的原话（`AtomPeek.vue` `.peek-body`）。里面的主动引用 `#d6d6d6` 和它的深浅差变小，但主动引用还有深色细框和左边竖条，分得开，没改；
  - 画布和悬停框里写死的同值：副图轨标题的特征名（`render/annotateLanes.ts` 的 `CHIP_BG`）、band 表头的特征名（`render/chart.ts`）、对话样本悬停里的原话（`annotate/saidSamples.ts`）、反馈悬停里的 note（`render/feedbackStrip.ts`）。现在都取 `CHIP_BG`，`tests/chip-bg.sync.spec.ts` 核对它和 CSS 变量同值；
  - band 表头隔行灰条（`#ebebeb`）上的特征名也跟着变：名字底原来比灰条浅一点，现在深一点，前后都不太看得出。理由是名字底全界面一个值，灰条上的对比前后一样弱，改灰条不在本票范围。这一处没截到图（例子数据的图窗里没有 band 行）。
- 跟着调的：清单行悬停底（`FinderList`、`QuestionList`、`RemarkItem`）原来用 `--line-soft`，它正好等于新的名字底，悬停时行里的名字就看不见了。改成新变量 `--hover-bg` `#d1d5db`，比名字底深一档，照原来「悬停比名字底深一档」的规矩。
- 不变：
  - 栏边开着时的底（`ColumnEdge.vue`）原来借用 `--chip-bg`，改成新变量 `--edge-bg`，留 `#f4f4f5`。理由：它不是名字的底；跟着变就和悬停、收着时的 `--line-soft` 同值，三档并成一档；
  - `--line-soft`（页签栏下沿、分隔线）和副图轨分隔线 `LANE_LINE` 不动，现在和名字底同值；
  - 反馈页行底的黄色 `#F5D76E`，注释说它避开「理由的浅灰底」。名字底不叠在这些行上（名字在白底组头里），不动。
- 票 05 合回时还没合进调度分支，它新用的 `var(--chip-bg)` 自动取新值。

**「左栏拖到最窄」的读法**：左栏能拖到 70px，那时 `questions` 页签本来就被遮住，所以按「`questions` 页签刚好露全」测：拖到那里，状态在页签上面另占一行，`questions` 照样点得中。

**测试**
- 前端单测全部通过（204 个文件、2897 例），`tip-text.coverage.spec.ts` 通过。新加 `tests/components/SymbolRandomRow.spec.ts`（symbol、random、状态行、随左栏收起）、`tests/chip-bg.sync.spec.ts`；symbol、random 的单测从 `TopBar.spec.ts` 挪进组件自己的测试。
- 全量 `.test-suite`（在 `4a4a999b`，合进调度分支之后）：225 ok，5 条已登记的旧失败。
- 页面测试按改动挑出全部 64 个单元：60 ok，1 条已登记的旧失败（miss-detection-walkthrough）。另外 3 个修后各自重跑通过：
  - dev-ui-replication：重拍截图基线。差别只在页头少了 symbol、random，以及图头股票代码的底色，逐像素核过；
  - scan-tier：有一处在扫描块里输代码，是本票改动所致，改成先回标注块再输；
  - feedback：一例量光标的检查，在调度分支 `ba521e50` 上跑整个文件同样失败（鼠标停在同一点时不一定再发 mousemove）。改成先挪开再挪回，整个文件跑两遍都过。
- 新加或改的页面测试：
  - annotate-rally-random：新一例覆盖左栏顶行的状态不盖页签、拖窄后 `questions` 点得中、扫描块里没有、随左栏收起；random 那例改成从扫描块回标注块再点；
  - annotate-open-by-symbol；
  - feedback-panel-keep：点 symbol、random 关作答面板。
- 改动文件里 grep `docs/research` 为空。

**审查**
- 两份报告在 `evidence/04/code-review.md`。
- 修了：测试文件头里的旧说法；symbol、random 单测的归属；两个状态一起写；同值测试的标题。
- 没改的坏味道及理由：
  - 顶行和页头的 `.key` / `.entry` 等样式重复：各组件自带 scoped 样式是本项目惯例；
  - 页面测试里 `dragLeftTo` 重复：抽进共用辅助文件，会让以后每次都挑中全部页面测试；
  - 位置说法分散在各模块说明里：各自讲各自的，没有更好的集中处。
- 词表 `path2_web/GLOSSARY.md` 找图清单那条还写着「顶栏 `random`」，没改（实施者不改词表），票 10 的验收里已列出这一句。

**证据**
- `evidence/04/` 下三张截图：`header-and-chart-header.png`（页头 next 里的 pattern 名、图头股票代码）、`left-column-hover-row.png`（左栏清单与悬停行）、`compare-user-lanes.png`（compare 副图轨标题的特征名）。截图脚本是 `chip-bg-shots.spec.ts`。

**D8**：本票没起新的界面名字。

**改了的共享机制**：`--chip-bg` 的值；新变量 `--hover-bg`、`--edge-bg`；`CHIP_BG` 改由 `chart.ts`、`feedbackStrip.ts`、`saidSamples.ts` 共用；页头不再有 symbol、random。核对了未开始的 06～10，没有条文因此变得不对。

- 未安排人审：名字底色 `#e4e4e7` 深浅是否合适（D7），连带清单行悬停底 `--hover-bg` `#d1d5db` 一起看（`left-column-hover-row.png`）；原因：只是颜色值，后面的票不在它上面做判断；由票 10 的完成记录列给用户。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D7 写明实施后截图给用户看，照抄（截图由本票存、票 10 列出）；没有 build-on point，不设人审闸。
