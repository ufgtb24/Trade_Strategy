# 左栏顶行放 symbol 与 random，名字底色加深一档

Status: ready-for-agent
Progress: in-progress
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

- [ ] 页面测试：在左栏顶行输代码回车打开那只股票；输错显示 `not_found`，状态在顶行下面一行、不盖住任何页签（左栏拖到最窄时 `questions` 页签仍能点中）；改输入后状态消失；random 能用，`loading` 等状态同样不盖页签。
- [ ] 扫描块左栏没有 symbol、random；左栏收起时它们随左栏收起。
- [ ] 开着作答面板时点 `symbol`、`random` 关面板（同现在）。
- [ ] `--chip-bg` 核对清单写进完成记录（每处：跟着变 / 不变及理由）；截一张页头、图头上有名字的图放进 `evidence/04/`，供票 10 列给用户看（D7）。
- [ ] 用到 `symbol-input`、`random-button` 的现有页面测试与前端单测改到新位置后通过。
- [ ] 新加的悬停中英两版，`tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [ ] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [ ] 改动文件里 grep `docs/research` 为空。
- 未安排人审：名字底色加深后深浅是否合适（D7）；原因：只是一个颜色值，后面的票不在它上面做判断；规格定的是实施后截图给用户看一眼，由票 10 的完成记录列出。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」D7 写明实施后截图给用户看，照抄（截图由本票存、票 10 列出）；没有 build-on point，不设人审闸。
