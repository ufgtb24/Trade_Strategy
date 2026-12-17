# 两条头的高度只看宽度：按宽度压缩与折行，K 线高度不随状态变（收尾）

Status: ready-for-agent
Progress: done
Claimed: 2026-12-17 parallel-tickets ticket-10 @ worktree impl/10-width-only-heights-and-closure
Blocked by: 04, 06, 09

本文件中所有项目内路径均相对 repo root。

## Purpose

不管来了几条通知、换到哪种看法、开没开 peaks 或拓扑浮窗，K 线图都不跳；annotate 下 K 线不比改之前矮。本票也是整个重排的收尾：量实际高度，把要用户过目的东西列给他。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「目的」最后一条（来不来提示、开不开拓扑面板，K 线高度都不变）；「约束」的「高度只看宽度，不看状态」全部（页头、图头的压法次序与折两行）、「纵向的底线」；「会话取的默认」D1、D7、D8；「验收」页面测试「K 线的高度不变」、「完成记录」与「收尾自查」两项。
- 示意稿与纵向空间账：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`、`inventory.md`（用户视口约 1640×850 的推算）。
- 前面各票：04（`--chip-bg` 核对与截图）、05（`display` 摘要截法，图头压法第 1 步）、07（页头压法第 1、2 步）、08（第 3 步），各票完成记录里新起的界面名字。

## Inherited Direction

- **高度只看宽度，不看状态**：页头、图头是一行还是两行，只看它们各自有多宽，不看当前看法、来了几条通知、开没开 peaks。理由：用着用着 K 线不会跳。
- **页头**：第 ①～③ 步（票 07、08 已做）都压完仍放不下时，整条改两行，第二行放通知区和 tip。
- **图头**按 compare（三种看法里最长的）算宽度，三种看法在同一宽度下压法一样：① `display` 摘要截（票 05 已做，peaks 不截）；② app 名收进 `compare` / `app` 按钮的悬停，`loading` 留着；③ `mode`、`tool` 两个键名收进悬停。再放不下时三种看法一起改两行。
- **纵向的底线：页头 + 图头 + annotate 下主图顶上留白 ≤ 71px**，这样 annotate 下 K 线不比现在矮；compare、app、scan 下主图顶上留白保持 40px（理由见票 03：bo、pk 的记号会伸出 K 线区上沿）。
- **D1 是起点**：页头、图头各约 28px、annotate 留白约 8px、折两行的宽度界线，都来自示意稿在无头浏览器、替代字体下的渲染；实施者在最大化的浏览器（用户视口约 1640×850）里截图量，把实际数写进完成记录。可以改，但必须守住 ≤ 71 那条。
- **D7、D8 实施后列给用户过目**：D7 名字底色（票 04 的截图）；D8 新起的界面名字清单，改名就改，进不进词表由用户定，实施者不改词表。`questions` 不是新名字（故意和左栏页签同名）。

## What to build

- 页头整条折两行；图头第 ②、③ 步压缩与三种看法一起折两行。
- 一组页面测试，固定宽度下切看法、来通知、开 peaks、开拓扑浮窗，K 线区上沿与高度都不变；跨过折行界线时两条头一起按宽度变。

## Scope and exclusions

- 不改前面各票已定的单个控件行为；发现前面某票的问题，按实施票规则开问题或在完成记录写明，不在本票顺手重做。
- 不改 `GLOSSARY.md`（变得不对的句子只起草，交用户定）。

## Acceptance criteria

- [x] 页面测试：用户视口宽度下，annotate / compare / app 来回切，来了 `same_name`、`conflict`、`save rejected`、撤销那一行，开关 peaks，开关拓扑浮窗——K 线区的上沿与高度每次都一样（量 DOM）；扫描块同样量一遍。
- [x] 页面测试：把视口收窄到页头放不下、图头放不下（界线用实测值），各自按次序压、最后折两行；同一宽度下三种看法的图头行数相同。
- [x] 在最大化的浏览器（约 1640×850）里量：页头、图头、annotate 下主图顶上留白的实际像素，与改之前 annotate 下 K 线区高度对比；页头 + 图头 + annotate 留白 ≤ 71px。数和截图放进 `evidence/10/`，数写进完成记录（D1）。
- [x] 完成记录列给用户过目：D7（引票 04 的截图）；D8 全部新起的界面名字（汇总 03～09 完成记录，按块页签、流程导航、流程面板、显示设置、图头、扫描块页头、通知区分组）。
- [x] 以后的改动还要守的行为连同理由已写进代码（模块说明或测试），逐条核对并在完成记录列出各在哪：撤销那一行不收进下拉、不自动消失；`peaks` 不截、`Shift+K`；compare、app、scan 下主图顶上留白 40px；两条头的高度只看宽度；点 `other` 不切 pattern；`questions N` 不自动切页签；显示设置是不挡图的弹出层、不是对话框；拓扑浮窗不进 `Esc` 链。缺的补上。（理由：最后一张票完成后，规格只是当时的记录，不再约束以后的改动，见 `docs/agents/issue-tracker.md`「Artifact boundaries」。）
- [x] 词表里因重排变得不对的句子逐条列出并起草改法，写进完成记录请用户定，实施者不改词表；已知两处：`path2_web/GLOSSARY.md` 的 `scan` 条「顶栏 `mode` 的第四档也叫 `scan`」、找图清单条「顶栏 `random` 每抽一张加一行」。
- [x] 本次重排改动过的全部文件（相对票 03 开始前的调度分支）里 grep `docs/research` 为空。
- [x] `tip-text.coverage.spec.ts` 通过；前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。

## 完成记录

2026-12-17 ticket-10。合回提交 `170585f4`（`--no-ff` 合 `impl/10-width-only-heights-and-closure`，分支尖 `1e89fb0d`）。全量跑在 `1e89fb0d`（已合进调度分支）；挑出的页面测试跑在 `279ee565`，之后只改了一个页面测试文件（见「测试」），以及合进调度分支的数据下载脚本改动（没有页面测试盯它）。

**做成的样子**
- 页头、图头是一行还是两行、图头收起了哪几样，只看各自的宽度，界线是常数：`path2_web_ui/src/components/headerFit.ts`（界线、纯函数 `pageHeaderRows` / `chartHeaderFit`、量宽度的 `useElementWidth`，模块说明写了最长内容怎么定、要守什么）。
- 高度写死（`height`，不是 `min-height`）：页头一行 32、两行 61；图头一行 27、两行 51。
- 页头：宽度 ≥ 1402 一行，不再自己折行（原来是 `flex-wrap`，内容多了会自然折行，随状态变高）；窄于 1402 整条两行，第二行是通知区和 tip。一行时的压法照票 07、08（合小块、截撤销那一行、pattern 名最长宽度）。
- 图头按自己的宽度依次收起：
  - ≥ 1032 全露；
  - 931～1031 收起 app 名，名字在 `compare` / `app` 按钮的悬停里，`loading` 留着；
  - 861～930 再收起 `mode`、`tool` 两个键名，各按钮的悬停先写「mode: …」「tool: …」那一句，中英两版；
  - 窄于 861 改两行：第一行股票、mode、tool，第二行靠右放 app 名一组与 display。
  - 页面上挂 `data-fold`（none / app / keys）与 `data-rows`。
- app 名加了最长宽度（约 12 个等宽字符，超出截成省略号，悬停写全名「the app of the current pattern: …」）。需求审查指出这是规格外的；理由是没有它，最长内容没有上界，界线定不出来。现在最长的 app 名 `bottom_burst` 正好 12 个字符，界面上看不出变化。
- 扫描块的页头原来 31 高（内容矮），标注块 32；写死后两块都是 32，换块时 K 线不再差 1px。

**D1 实测**（detail 默认，照实测改了；数、截图、脚本在 `evidence/10/`）

界线：

| | 默认 | 实测 |
|---|---|---|
| 页头改两行 | 约 1350 以下 | 1402 以下 |
| 图头 | 约 690 以下改两行 | 1032 以下收起 app 名，931 以下再收起键名，861 以下改两行 |
| 页头、图头高度 | 各约 28 | 页头 32、图头 27 |
| annotate 主图顶上留白 | 约 8 | 8 |

- 实测值是最长内容在每一步刚好排成一行的宽度，再加约 2px。
  - 页头的最长内容：pattern 名截到 140、round 两位数、questions 三位数、fixing 与 to_merge 两位数，通知区压到底。
  - 图头的最长内容：行情里最宽的五个字母 NAMMW、12 个字符的 app 名、运行状态和 peaks 同时 `load_failed`。
- 默认值是示意稿按普通内容算的，所以比实测低。代价：你的宽度下 compare 的图头已经收起 app 名，见文末「未安排人审」。
- 页面测试 `header-heights` 的第 3 例在界线上放最长内容，量过排得下、不叠、`undo` `ok` 露着。

高度与改前对比：

| 在哪量 | 页头 | 图头 | annotate 留白 | annotate 下 K 线区上沿 | annotate K 线区高，改前 → 改后 |
|---|---|---|---|---|---|
| 最大化的 Playwright 浏览器 | 32 | 27 | 8 | 67 | 622.4（改前见下一行） |
| 无头系统 Chrome，2136×1058 | 32 | 27 | 8 | 67 | 619.2 → 622.4 |
| 无头系统 Chrome，1640×850 | 32 | 27 | 8 | 67 | 452.8 → 456 |

- 最大化的浏览器在这台机器上是 2136×1058、缩放 2，不是 1640×850。规矩不让调大小，1640×850 的数是无头量的。
- 「改前」是票 03 开始前的 `41ec571a`，当时页头 31、留白 40，上沿 71。改前改后在同一视口、开同一张图（sample 链接开 AAPL）。
- annotate 下 K 线区高了 3.2px，守住 ≤ 71。
- 和票 03 记的 463.2 → 467.2 对不上，是因为开的图不同（副图轨数不同）；两次各自前后同口径。
- 最大化浏览器里 compare 下来了三种通知，前后页头 32、图头 27、K 线区上沿 99、高 546.4，都没变（`d1-maximized-compare-notices.png`）。

**D7 名字底色 `#e4e4e7`（请过目）**
- 票 04 的三张截图：
  - `evidence/04/header-and-chart-header.png`：页头里的 pattern 名、图头的股票代码；
  - `evidence/04/left-column-hover-row.png`：左栏清单与悬停行，悬停底 `#d1d5db`；
  - `evidence/04/compare-user-lanes.png`：compare 副图轨标题的特征名。
- 补拍了 band 表头隔行灰条上的特征名：`evidence/10/d7-band-stripe-names.png`。
  - 扫描块里 new_step 的表头，`step 放量` 在灰条 `#ebebeb` 上。名字底和灰条几乎一样深，看不出名字有底。
  - 白行上的 `派发`、`回踩` 看得出底。
  - 票 04 没截到，是因为 bo_only 的 bo、pk 是点事件，副图里没有 band 行。这次用带段的 new_step，配一份手写 mapping 让特征名挂上（`d7-mappings.txt`、`d7-band-stripe-shot.cjs.txt`）。

**D8 新起的界面名字（请过目；都没进词表，改名就改）**
- 块页签：`annotation`、`scan`
- 流程导航：`round`、`fixing`、`to_merge`
- 流程面板：
  - 三节：`steps`、`numbers`、`fixes`；
  - 数：`asked`、`answered`、`open`、`changed`、`between`；
  - 票 09 另起的 `earlier`。
- 显示设置：
  - 三节：`display`、`layers`、`size`、`panels`；
  - 各行：`ref`、`level`、`nodes`、`band_zoom`、`topology`、`slider`；
  - 另有按键提示 `Shift+K`、`Shift+wheel`，空态 `none`。
- 图头：`brush`
- 扫描块页头：`active`。票 03 审查提过它是形容词，界面文字规则要字段名用名词。
- 通知区：`other`、`notices`、`dormant_drafts`、`restore`、`discard`
- 拓扑浮窗的窗头写 `topology`，同显示设置里那一行。
- `questions` 不是新名字。本票在页面上没起新名字。

**以后的改动还要守的行为**（逐条核对过，都在代码里写了理由）

| 行为 | 写在哪（理由在模块说明里） | 测试 |
|---|---|---|
| 撤销那一行不收进下拉、不自动消失 | `components/UndoRow.vue`（唯一的撤销入口、没有时限）、`components/noticeLayout.ts` | 单测 `noticeLayout.spec.ts`「撤销那一行永不进合并块」 |
| `peaks` 不截 | `components/displaySummary.ts`（默认关、换股票自动关，开着时外面必须一眼看得出） | 单测 `displaySummary.spec.ts` |
| `Shift+K` 开关 peaks | `components/peaksKey.ts` | 单测 `TopBar.spec.ts`；页面测试 `display-popover.spec.ts` |
| compare、app、扫描块主图顶上留白 40 | `render/chart.ts` 的 `MAIN_GRID_TOP`（bo、pk 的记号伸出 K 线区上沿约 20px） | 页面测试 `scan-tier.spec.ts`「图头」一例 |
| 两条头的高度只看宽度 | `components/headerFit.ts`（本票），`TopBar.vue`、`ChartHeader.vue` 的模块说明与样式注释 | 单测 `headerFit.spec.ts`；页面测试 `header-heights.spec.ts` |
| 点 `other` 不切 pattern | `components/NoticeArea.vue`、`NoticeDetail.vue`、`noticeLayout.ts`（切 pattern 会改新放的 sample 归谁） | 单测 `TopBar.flowNav.spec.ts`；页面测试 `flow-nav.spec.ts` |
| `questions N` 不自动切页签 | `stores/finder.ts`、`components/FlowNav.vue` | 单测 `TopBar.flowNav.spec.ts`「走到 answer 那步不自动切页签」 |
| 显示设置是不挡图的弹出层、不是对话框 | `components/DisplaySettings.vue`、`stores/popovers.ts`（没有遮罩、没有确定 / 取消，改了立刻生效，当场在副图上看得到） | — |
| 拓扑浮窗不进 `Esc` 链 | `components/TopologyWindow.vue`（特意开着参照，只用 `×` 或开关关） | 单测 `TopologyWindow.spec.ts`「按 Esc 不关它」；页面测试 `topology-window.spec.ts` |

缺的已补上：`questions N` 不自动切页签原来只写了「只在点按钮时切」，没写理由，也没有测试。本票补了理由「走到 answer 那步就自动翻页，会打断正在 rally 里翻图的人」，以及上表那条单测。

**词表里因重排变得不对的句子**（起草，请你定；实施者没改词表）

1. `path2_web/GLOSSARY.md:12`（扫描 / scan）
   - 原句：「顶栏 `mode` 的第四档也叫 `scan`，是看扫描结果的那个视图：……没加载扫描时 `scan` 档的图区写 `no_scan`。」
   - 起草：「页头最左的块页签 `scan` 也叫这个名字，点它进看扫描结果的那一块：……没加载扫描时这一块的图区写 `no_scan`。」
   - 「它和 `app` 档同一套画法」不变。
2. `path2_web/GLOSSARY.md:62`（标注侧栏）
   - 原句：「`app`、`scan` 两档的右栏是诊断侧栏」
   - 起草：「`app` 档与扫描那一块的右栏是诊断侧栏」
3. `path2_web/GLOSSARY.md:71`（rally、random、charts）
   - 「（`scan` 档的左栏是扫描结果列表）」起草为「（扫描那一块的左栏是扫描结果列表）」；
   - 「顶栏 `random` 每抽一张加一行」起草为「左栏顶行的 `random` 每抽一张加一行」。
4. `path2_web/GLOSSARY.md:102-103`（review / 复核）
   - 原句：「标注工具页头「下一步」一格的取值之一，旁边写最早能复核的日期」。
   - 页头已经没有「下一步」一格，换成了流程导航；这个取值在改版前的代码里也没有。
   - 起草两种：删掉这一句、只留它在 tune-gates-v3 里的意思；或者整条删掉。

**改了的共享机制**
- 新模块 `components/headerFit.ts`。
- `TopBar.vue`：去掉自然折行，高度写死，加两行。
- `ChartHeader.vue`：高度写死；按宽度收起 app 名、键名，折两行；app 名有最长宽度，悬停写全名；键名收起时各按钮悬停先写键名那一句。
- 页面测试：
  - 没设视口的 14 个 spec 跑在默认的 1280 宽，那里页头现在两行；annotate、compare 下图那一列约 684，图头也两行。
  - `dev-ui-replication` 三张截图基线重拍，只差在页头，看过实际图。
  - `notice-area.spec.ts` 的窄宽度从 1100 改成一行的最窄宽度 1402：1100 下页头已经两行，通知区在第二行有整行宽，不再合并。
  - `display-popover.spec.ts` 截摘要的一例先窄到图头两行再量：收窄时先收起的是 app 名，摘要原来那样窄就不截了。
- `.test-suite-e2e` 照代码重写，新单元 `e2e-header-heights`。
- 本批没有未开始的票要核对。规格自认领后没改过。

**测试**
- 前端单测：211 个文件 2978 条全过，含 `tip-text.coverage.spec.ts`；`vue-tsc -b` 无错。
  - 新加 `tests/components/headerFit.spec.ts` 6 例：界线两侧、量不到宽度不收、键名进悬停中英两版、app 名悬停、换看法和来通知不变。
  - `TopBar.flowNav.spec.ts` 加 1 例。
- 全量（`run_suite.py run`，`1e89fb0d`）：ok=225，known=5，都是清单里已登记的旧失败。
- 按改动挑出的页面测试（`select_tests.py --manifest .test-suite-e2e --run`，`279ee565`，69 个单元）：
  - 67 ok；
  - 1 known（`miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`）；
  - 1 fail（`display-popover` 截摘要那一例，原因见上「改了的共享机制」）。改后在 `76a2a1bf` 上单独跑两遍都过。之后只合进了调度分支的数据下载脚本改动，没有页面测试盯它，全量重跑过。
- 新页面测试 `e2e/header-heights.spec.ts` 4 例：
  1. 1640×850、左栏定在 220：
     - 三种看法来回切，来四种通知，开关 peaks，开关拓扑浮窗；每种看法里主图 K 线区的上沿与高度都不变，三种看法之间两条头与 K 线那一块的上沿、高度都一样，annotate 上沿 ≤ 71；
     - 再把 compare 那一列定在 965（左栏清单到了以后的真实宽度），三种看法都一行、一样高。
  2. 收窄：
     - 页头 1402 一行、1401 两行，第二行是通知区和 tip；两行时来通知照样不动；
     - 左右栏收起后，图那一列在每条界线两侧依次收起、改两行，三种看法收起的一样多、一样高。
  3. 最长内容在界线上排成一行：不叠、不出界，`undo` `ok` 露着。
  4. 扫描块：开关拓扑浮窗、来了休眠草稿、点亮 brush、开显示设置，K 线区不动；回标注块两条头与 K 线那一块一样高。
- 收尾自查：从票 03 开始前的调度分支 `41ec571a` 到合回、排除 `.scratch/` 的改动文件（154 个，含合进来的别的改动）里 grep `docs/research`，结果为空。

**审查**：两份报告在 `evidence/10/review-standards.md`、`review-spec.md`。

已改的：
- 注释不写「改版前」，71 写成纵向的底线；
- 图头收起多少改叫 `fold`，避开词表的「显示档位 / level」；行数改叫 `data-rows`；
- 删掉没人用的常数；
- 量宽度的函数换成 `useElementWidth`。审查说的「说明写按最宽的一档、页头却传 1」随之没了。
- 页面测试把左栏定住：清单晚到时左栏变宽，1640 下图头收起多少会翻转。看法之间只比行数与高度，另补 compare 那一列 965 宽的一段。

需求审查的三条：
- (c)：同一窗口里 compare 与 app 的图那一列不一样宽，左栏拖很宽时换看法 K 线会跳。这是规格没写到的情形，写成 [Q03](../questions/Q03-chart-header-width-per-view.md)，不挡票，推荐三种看法都按 compare 那一列算。本票按现做法合回，你的宽度下三种看法都一行（页面测试量过）。
- 「规格自身的冲突」：annotate 留白 8、compare / app 留白 40，跨看法 K 线区的上沿本来就不同。测试在每种看法里比 K 线区，看法之间比两条头与 K 线那一块。
- 「D1 来自无头」：最大化浏览器量过（2136×1058）；无头只用来在同一视口对比改前改后，和量 1640×850。

没改的坏味道：
- 页面测试的辅助函数和 `notice-area` 重复：各 spec 自带辅助函数是现有惯例；收进共用辅助文件会让以后每次改它都挑中全部页面测试。
- 高度数字分散：各组件样式里写一处，`headerFit.ts` 说明里总写一处，测试断言差值。

**后续事项**（前面几票留下的，请你定；本票没顺手改）
1. 票 04：band 表头灰条上的特征名已补拍（见 D7），看不出名字底。要不要调灰条或名字底，由你定。
2. 票 09：流程面板开着时，窗口重新拿到焦点、取进度失败，导航那一段和面板一起消失，弹层开关里却还记着面板开着，下一次点击被白白吞掉。
   - 用临时单测复现过：点 tip 的 zh 没生效，弹层这时才清掉。
   - `NoticeArea.vue` 为同类情况有个 watch 把它关掉，`FlowNav.vue` 没有。
   - 修法：FlowNav 在导航变空时关掉自己的弹层。
3. 票 01：`tests/path2_web/test_annotation_backlog.py` 的 `test_handback_of_a_round_without_a_previous_version_saves_no_count`，说明里写「这样的一轮没有定格前的 mapping 原样，交还前的检查本来会拦」。这和实际走法不符：建好 app 后用 `ledger.py … snapshot --save-before` 补存原样，检查不拦（Q02 的证据写过）。
4. Q03（见上）。

**本批收尾**：项目的已知失败是全量清单里登记的 5 个文件、页面测试清单里的 `miss-detection-walkthrough`，都是共用数据缺 `datasets/pkls/` 或算法期望过时，与本批无关。本批没有因显卡占用没跑的测试。

- 未安排人审：图头界线按最长内容（运行状态和 peaks 同时 `load_failed` 等）定，所以你的宽度下（左栏清单到了以后 compare 那一列约 965），compare 的图头已经收起 app 名。要不要为了露出 app 名把界线定低一些（少见的长内容靠截短兜底），只有你判断得了；后面没有票在它上面做判断。
- 未安排人审：窗口窄于 1402 时页头整条两行，1280 宽的窗口内容放得下也是两行。界线只看宽度、按最长内容定，用起来合不合适只有你判断得了。

## Comments

- 2026-12-16 写票：人审来源——规格「会话取的默认」写明 D7、D8 实施后列给用户过目、D1 由截图实测判明，照抄进验收（列出，不设停点）；没有 build-on point，不设人审闸。
