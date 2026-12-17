# 流程面板：四步怎么走、这一轮的数、修工具的两个数

Status: ready-for-agent
Progress: done
Blocked by: 01, 08
Claimed: 2026-12-17 parallel-tickets ticket-09 @ worktree impl/09-flow-panel

本文件中所有项目内路径均相对 repo root。

## Purpose

用户点一下流程导航就能看全每一步该谁、做什么、做完怎么告诉会话，以及这一轮（或上一轮）摆了几道题、答了几道、改了几处；悬停里不再塞长说明。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 4 条「末尾 `▾`」与「流程面板」全部；「数据」节「面板里的题数（前端算）」全部与 `numbers_round` / `numbers_ordinal` / `changed` 的含义；「约束」「不打断作答面板」表中流程导航与流程面板一行、「`Esc`」；「验收」前端单元测试「面板的数」、页面测试中作答面板不关与 `Esc` 两项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/annotate/progress.ts`（`STEP_TIP`、`WAITING_TIP`、`OTHER_WAYS`）、`stores/questions.ts`（`all`、`openQuestions` 的已答判法，含在对话里答的）、票 08 的流程导航、票 05 的弹层共用开关规矩。
- 接口：票 01 的 `numbers_round`、`numbers_ordinal`、`changed`；票 02 的 `fixes`。

## Inherited Direction

- **导航末尾加 `▾`，点导航的其余地方（pattern 下拉与 `questions N` 之外）打开流程面板**；面板从导航往下展开，非模态，点外面或 `Esc` 关；接入票 05 的弹层共用规矩（一个时刻一个、`Esc` 先关它）。打开部分与面板都不关作答面板（只是看说明）。
- **`steps` 节**：四步各一行（步名、该谁、做什么、做完怎么告诉会话），文字来自现在悬停里的 `STEP_TIP`、`WAITING_TIP`；answer 那行同样有 `questions` 跳转按钮；末尾是 `OTHER_WAYS`。**导航上每步的悬停只留一句，完整说明从悬停挪进面板，要点一下**（用户已认可）。
- **`numbers` 节**：说的是 `numbers_round` 那一轮，写明是第几轮（`numbers_ordinal`）；摆了几道 = `stores/questions.ts` 的 `all` 里 `round` 等于 `numbers_round` 的题；答了几道 = 其中已作答的，判法同 `openQuestions`；还剩几道 = 两者之差；改了几处 = `changed`，为 null 时写 `null`、悬停说明为什么没有，照 spec「面板里的题数（前端算）」那句按开着的这一轮、已经交还的上一轮分开写。**两轮之间摆的题不带 `round`，不算进哪一轮，另起一行写摆了几道、还剩几道**，免得面板里的数和 `questions N` 对不上。`numbers_round` 为 null（一轮都没走过）时只有两轮之间那一行。
- **`fixes` 节**：`fixing N`、`to_merge N` 两个数，悬停写这两个词的意思。
- 界面文字、配色、悬停两版照 spec「约束」；新起的名字（`steps`、`numbers`、`fixes`、`asked`、`answered`、`open`、`changed`、`between`）照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。

## What to build

- 流程面板（三节）与打开它的 `▾`；导航上的步名悬停缩成一句。
- 面板里的数做成可单测的纯函数。

## Scope and exclusions

- 不改后端、不改四步判法、不改步名。
- 不做页头整条折两行（10）。

## Acceptance criteria

- [x] 前端单测，面板的数：用一份照 2026-12-16 真数据造的夹具（new_step 共 58 道题，45 道带同一个 `round`，13 道不带；停在 look），面板显示那一轮的 45 道与两轮之间那一行的 13 道；另有已答（含在对话里答的）、`changed` 为 null（开着的这一轮、已经交还的上一轮各一例，悬停原因不同）、`numbers_round` 为 null 几例；中英两版各断言一次。
- [x] 页面测试：开着作答面板时点导航打开流程面板，作答面板不关；流程面板开着时按一下 `Esc` 只关流程面板；打开流程面板会关掉开着的显示设置弹层或通知下拉。
- [x] 页面测试：面板 answer 那行的 `questions` 按钮和导航上的一样跳到左栏 questions 页。
- [x] 导航上每步的悬停只剩一句，原来的完整说明在面板 `steps` 节里能找到（单测比对文字来源）。
- [x] `.claude/skills/annotation-round/README.md` 里讲页头「下一步」一格（`next`、`step 3/4 …`、显示别的 pattern）的那段改成流程导航、`other` 通知与流程面板的现状（只改这段说明，不改 skill 的规矩与脚本）。
- [x] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。

## 完成记录

2026-12-17 ticket-09。合回提交 `dba2afc7`（`--no-ff` 合 `impl/09-flow-panel`，分支尖 `a3806d76`）。全量与挑出的页面测试跑在 `a3806d76` 上；调度分支在本票期间没有前进，合进来是 Already up to date，合回的代码就是测过的代码。

**做成的样子**
- 流程导航末尾加 `▾`（一个小按钮，键盘也能按）。pattern 下拉之后的一整段（round、四步、fixing / to_merge、▾）都能点，点它开关流程面板（`components/FlowPanel.vue`），`questions N` 除外。面板开着时这一段外沿一道黑线；▾ 不翻成 ▴。
- 面板从导航往下展开、左沿对齐导航，非模态，照弹层共用规矩（`stores/popovers.ts`，key `flow`）：一个时刻只开一个，开它会关掉显示设置、通知下拉，反过来也一样；Esc 只关它；点外面收回；再点这一段也收回。
- 三节，全是等宽黑字，说明句随 tip 的语言切换：
  - `steps`：四步各一行，写步名、该谁、做什么、「做完：」怎么告诉会话。当前一步那行加黑框和底部粗线，同导航。等回话时 ask 那行写 you，说明换成等回话的那份。answer 那行句中的 `questions` 是跳转按钮。末尾一段是 `OTHER_WAYS`。
  - `numbers`：`round N`，接着 `asked`、`answered`、`open`、`changed` 四个数，N 是 `numbers_ordinal`。下面一行是 `between`，写 `asked`、`open`。`changed` 为 null 时写 `null`，悬停按 Q02 分两种：开着的这一轮写还没交还；已经交还的上一轮写交还时没存，并列出四种情形。有数时悬停说它是交还时会话说的那个数。
  - `fixes`：`fixing N`、`to_merge N`，为 0 也写；悬停同导航上那两个。
- 导航上每步的悬停缩成一句：第几步、该谁、做什么，接「点一下看完整说明」。后端报的读不出的记录、不止一轮开着，照旧接在当前一步悬停的末尾（Q02 写明这类原因留在那里）。完整说明的文字只有一份：`annotate/progress.ts` 的 `STEP_TEXT`、`WAITING_TEXT`，由原来的 `STEP_TIP`、`WAITING_TIP` 拆成「做什么」「做完」两段。面板和单测都读它。
- 面板的数是纯函数 `flowNumbers`（`annotate/progress.ts`）。只数当前 pattern 的题，别的 pattern 里同名的轮不算。「答了」用 `stores/questions.ts` 的 `shown`（即 `openQuestions`）做差，判法只有那一处：标注里的作答、对话里答过的、逐天题在页面上对那一天说过的，都算答了。开着的轮由后端的 `round` 等于 `numbers_round` 认，所以第 2 步还没定格时，面板说的是已经交还的上一轮。
- `.claude/skills/annotation-round/README.md` 页头那段改成流程导航、`other` 通知与流程面板的现状，没改别处。

**自定的行为（spec 没写，实施时取的）**
- **`earlier` 一行**：更早几轮摆的、还没答的题，单起一行 `earlier open N`，为 0 不显示。这种题带着 round，但不是 `numbers_round` 那一轮。
  - 理由：spec 说两轮之间另起一行，是「免得面板里的数和 `questions N` 对不上」。题会跨轮一直摆着，不另数就对不上。现在三行的 `open` 加起来就是 `questions N`，单测钉住了。
  - 2026-12-16 的真数据下不会出现。需求审查认为理由成立，建议保留、列给用户。
- **两个 `questions` 跳转按钮（导航上的、面板 answer 那行的）**：点了收起流程面板，再跳到 questions 页。作答面板开着时同样关它，理由同 spec 表里 `questions N` 那一行「去答题」。
  - 难点：这两个按钮嵌在「不关作答面板」的那一段和面板里面，`data-feedback-keep` 按祖先认，会把它们也算进去。
  - 做法：这一段和面板不挂这个属性，改由 `keepPress` 认领，带 `data-flow-jump` 的按钮除外。
- **面板开着时点 pattern 下拉**：照弹层规矩，第一下被吞、只收起面板。
- **显示设置、通知下拉开着时点 `questions N`**：它在流程面板的开关里，照规矩算按在另一个弹层的开关上，这一下不吞：收起那个弹层，照常跳转。
- **能打开面板的时候**：只在进度取到之后才有 ▾ 和这一段。还没取到、取失败时打不开面板（导航那时也没有四步）。
- **旧后端没带 `numbers_round`**：按 null 算，只有 `between` 一行。没带 `numbers_ordinal` 时，`round` 后面写那一轮的文件名。

**D6**：导航原有的 testid 都没变。新加的：
- 导航上：`flow-opener`（`aria-expanded`）、`flow-caret`；
- 面板外框与 steps 节：`flow-pop`、`flow-panel`、`flow-panel-step`（`data-name`、`data-current`）、`flow-panel-questions`、`flow-panel-ways`；
- numbers 节：`flow-numbers-round` / `-between` / `-earlier`、`flow-asked`、`flow-answered`、`flow-open`、`flow-changed`、`flow-between-asked`、`flow-between-open`、`flow-earlier-open`；
- fixes 节：`flow-fixes`、`flow-fixes-fixing`、`flow-fixes-to-merge`。

**新起的界面名字（D8，交票 10 汇总、请用户过目）**：都不进词表。
- 规格列的：`steps`、`numbers`、`fixes`、`asked`、`answered`、`open`、`changed`、`between`；
- 本票另起：`earlier`（见上）；
- 面板里另有 `round`（同导航）、`questions`（同左栏页签）。

**改了的共享机制**（核对过未开始的票 10，条文仍成立，没改）
- `annotate/progress.ts`：
  - `STEP_TIP`、`WAITING_TIP` 换成导出的 `STEP_TEXT`、`WAITING_TEXT`（类型 `StepText`）；悬停那一句另写在 `STEP_BRIEF`、`WAITING_BRIEF`；
  - `FlowStep` 多 `text`；`PatternProgress` 多 `numbers_round`、`numbers_ordinal`、`changed`；
  - 新加 `flowNumbers`、`changedTip` 与类型 `RoundNumbers`、`FlowNumbers`；
  - `OTHER_WAYS`、`DONE_LABEL` 导出；`FIXING_TIP`、`TO_MERGE_TIP` 从 `FlowNav.vue` 挪到这里，导出。
- `stores/progress.ts` 多 `numbers`。
- `components/FlowNav.vue`：多打开面板的这一段与 ▾，登记弹层 `flow` 和 `keepPress`；`questions N` 带 `data-flow-jump`，点它收起面板。
- `stores/popovers.ts`、`components/pressKeep.ts` 只改说明：用到它们的组件补上流程面板；里面嵌着要关作答面板的按钮时，用 `keepPress` 认领。
- `.test-suite-e2e` 照代码重写。
- 给票 10 的一句：1640 宽、fixing / to_merge 为 0 时，导航连 ▾ 约 610px（从截图量）。

**测试**
- 前端单测：
  - 新 `tests/components/FlowPanel.spec.ts`，10 例：
    - 面板的数用 2026-12-16 真数据夹具：new_step 58 道，45 道逐天题带 `2026-12-11-1`，13 道不带，类型照真数据；停在 look 时是第 4 轮 45 道、答 41、剩 4，两轮之间 13 道、剩 5。已答的来源有三种：标注里的作答、对话里答的、逐天题对那一天说过的；撤回的不算；另放 3 道别的 pattern 同名轮的题，不算进来。
    - `earlier`；`numbers_round` 为 null 的四种。
    - `changed` null：开着的这一轮、已交还的上一轮（look、第 2 步没定格），中英各断言；有数时的悬停。
    - 点导航开关面板；点下拉、`questions N` 不开。
    - steps 四行的文字等于 `STEP_TEXT` / `WAITING_TEXT` 拼出来的，中英各断言；`OTHER_WAYS` 在末尾。
    - 面板里的 `questions` 跳转并收起面板；numbers / fixes 的显示。
  - `TopBar.flowNav.spec.ts` 改写 3 例：每步悬停只一句（中英），完整说明在 `text`。
  - 全部 210 个文件 2970 条通过（含 `tip-text.coverage.spec.ts`）；`vue-tsc -b` 无错。
- 页面测试：
  - `flow-nav.spec.ts` 加 2 例：
    - 作答面板开着时点导航打开、点面板里面，作答面板都不关；Esc 只关流程面板；显示设置开着时点 ▾ 一下切过去；流程面板与 `other` 下拉互相关掉；
    - 面板里的 `questions` 展开左栏、切页签、滚到第一道没答的题、收起面板；作答面板开着时点它，作答面板关。
  - `progress-cell.spec.ts` 改认一句悬停。另在答题时和交还后各打开面板一次：两次都是 `round 1 asked 1 answered 0 open 1 changed null`，悬停分别是还没交还、交还时没存，走的是真后端。
- 全量（`run_suite.py run`，`a3806d76`）：ok=225，known=5，都是清单里已登记的旧失败。
- 按改动挑出的页面测试（`select_tests.py --manifest .test-suite-e2e --run`，`a3806d76`，68 个单元）：
  - 66 ok；1 known（`miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`）；
  - 1 `conflict?`（`sample-note`）：失败的是「行首的 add」一例，拖完读到的日期还没变，和清单里登记 serial 的那条同一个现象；随后单独跑（`--only cmd:e2e-sample-note`）通过，不另登记。
- 截图 `evidence/09/flow-panel-open.png`：`a3806d76` 上由 flow-nav 页面测试拍下，作答面板开着、流程面板打开、en。
- 改动文件里查研究目录的路径，结果为空。

**审查**：两份报告在 `evidence/09/review-standards.md`、`review-spec.md`。

已改的：
- 面板模块说明不写开发历史；
- `pressKeep.ts`、`popovers.ts` 的说明补上 `keepPress` 的用法；
- `RoundNumbers.isOpen` 换成 `handedBack`：避开和 `open`（还剩几道）同名；
- 英文悬停里「开着的轮」改说 in progress，不再借用 `open` 这个词；
- 两行的 `open` 共用一条悬停；`R` 改名 `numbersRound`；
- 页面测试补上「点面板里面，作答面板不关」。

没改的坏味道及理由：
- `.qbtn` 样式在 `FlowNav.vue`、`FlowPanel.vue` 各一份：两边都是组件私有的局部样式，跨组件共用要改结构，不值（同票 05 的理由）。
- 弹层层级 `10000005` 第三处写死：三处注释都写明和别的弹层同一层；收成变量要动票 05、07 的组件，超出本票。
- 显示设置、通知下拉开着时点 `questions N` 不被吞：它是明确的动作按钮，又在流程面板的开关里；照规矩一下切过去，模块说明写明了。
- `asked`、`answered` 不是名词：spec D8 定的名字。

- 未安排人审：面板里显示出来的说明句（steps 节各行、`OTHER_WAYS`）随 tip 的语言切换、用等宽字体，沿用票 08 放宽的 `ui-tip-bilingual.md` 那一条；原因：只有用户判断得了，票 08 的同一条也是未安排人审。
- 未安排人审：`earlier` 一行（更早几轮还没答的题，为 0 不显示）要不要、叫不叫这个名字；原因：spec 没写，是实施时为了让面板的数和 `questions N` 对得上加的，只有用户判断得了。
- 未安排人审：面板 answer 那行的 `questions` 点了会关开着的作答面板（同导航上的 `questions N`），并收起流程面板；原因：spec 表里流程面板一行写「不关」、`questions N` 一行写「关」，这个按钮两边都沾，按「去答题」取了关，只有用户判断得了。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断、又有 build-on point 的部分（数由夹具判明，样子照示意稿与 spec 文字），不设人审闸。
- 待决 2026-12-16（parallel-tickets，ticket-01）：见 [Q02](../questions/Q02-null-changed-tip-reasons.md)
- 放行 2026-12-16（parallel-tickets）：Q02
