# 名字加定义的那一块：四处都能改名、改定义

Status: ready-for-agent
Progress: done
Blocked by: 01
Claimed: 2026-12-11 parallel-tickets ticket-02 @ worktree impl/02-name-and-def-block

本文件中所有项目内路径均相对 repo root。

## Purpose

用户在哪里看到一个特征，就在哪里既能改它的名字、也能改它的定义，包括写反馈时从原话里的引用打开的那一块。

## Source

- spec `.scratch/feature-edit-complete/spec.md`：「目的」的入口表；「现状」中定义面板与 ✎ 两种意思、`.scratch/def-nearby-gray-disabled` 票 01 留下的那条没验过的路；「二、名字加定义的那一块」全节（用户定下的 1～2，D8～D13）；「验收」里与四处入口有关的各条；「各票共用的执行边界」。
- 定义面板：`path2_web_ui/src/components/DefinitionPanel.vue` 的模块说明；定义格：`path2_web_ui/src/components/DefinitionField.vue`；改名确认：`path2_web_ui/src/components/FeatureRename.vue`。
- `.scratch/def-nearby-gray-disabled` 的约定：`.scratch/def-nearby-gray-disabled/spec.md` 第一、三节与 D7（列表里的面板只读）、第四节（点不了的按钮变灰）。

## Inherited Direction

- 共用执行边界全部。
- **改名和改定义都是改特征，凡能改特征的地方两样都能改**（用户原话见 spec「目的」）。四处是 `features` 页、`selection` 页框面板、原话里的 `def` 面板、侧栏 `feedback` 页特征组组头。
- **四处用同一块**，不是各自加按钮：用户选的 A 是「做成一整块，四处都用同一块」。
- **「[」列表里的面板照旧只读，不放改名**（D12）。防的是：在还没挑进原话的那一条上改东西。
- **框面板上的改名要和「起名或换特征」一眼分得开**（D10）。防的是：用户想换这个框属于哪个特征，却把特征在各处的名字改了。
- **点不了的照 `.scratch/def-nearby-gray-disabled` 票 02 变灰、悬停说原因**（D13）。合并在草稿开着时照旧被挡（spec R1，票 01 已做）。

## What to build

- 名字加定义的那一块（D8）：名字、`rename`、定义格（定义格行为照现有那一格）。
- 改名按钮写 `rename`，✎ 只留给改定义（D9）：`features` 页名字旁原来的 ✎ 换成 `rename`；点了在名字下开现有的改名确认。
- 四处都用这一块：
  - `features` 页：每个特征一块；
  - `selection` 页框面板：这个框的特征（D10，悬停写清和「起名或换特征」的区别）；
  - 原话里的 `def` 面板：光标挨着的那处引用指的特征；还没有特征记录的说法，改名走票 01 的接口（只换草稿里的字）；早先存下却没建上记录的，`rename` 灰着（D6b）；
- 定义格正写着时点 `rename`（D12b）：定义先存给原来那个特征，再改名；定义不落在旧名上、不另建旧名特征。
  - 侧栏 `feedback` 页特征组组头：多一个打开定义的入口（D11），改名照旧是组头的 `rename`。
- 文字（随本票改）：`.scratch/annotation-path2/manual.md` 里 `features` 页一条、改特征名一条（入口）、`locate` 一条（不必再去侧栏改名）、侧栏 `feedback` 页组头一段、框面板的说明；`.scratch/annotation-path2/spec.md` 里 `features` 页的 ✎ 与侧栏组头的说明；改了的组件模块说明。

## Scope and exclusions

- 不改改名、合并的规则与草稿跟着换的机制（票 01）。
- 不改定义的锁和定义格的按键行为。
- 不改「[」列表的面板（仍只读，D12），不改「起名或换特征」本身的行为。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 反馈面板开着、原话里标着「派发」：从 `def` 面板点 `rename` 改成「派发2」，草稿里那几处变成「派发2」；存反馈后存下的是「派发2」。
- `def` 面板里一个刚标、还没存的说法：改名只换草稿里的字，`features` 页上没有多出特征。
- `features` 页、框面板、`def` 面板、侧栏组头四处：都能改名、都能看与改定义；改名按钮都写 `rename`，✎ 只出现在改定义上。
- 框面板：`rename` 与「起名或换特征」的悬停各说清自己改的是什么；用「起名或换特征」换特征不改任何特征的名字。
- 侧栏组头：从定义入口打开的面板能写、能改定义；同名的有几条时 `rename` 灰着、悬停说原因。
- 「[」列表里的面板仍只读，没有 `rename`。
- `def` 面板里定义格正写着（含还没有特征记录的说法）时点 `rename` 改名：定义跟着特征，`features` 页上没有旧名的特征。
- 从 `def` 面板改名时，在改名输入框里按 Enter、Esc：反馈没被存、面板没关，焦点回到原话那一行。
- `.scratch/def-nearby-gray-disabled` 票 01 留下的那条路：`def` 面板定义格里有字、还没离开时直接点 `save` 或再点 `def`，定义存下了（浏览器里验）。
- 截图（四处入口各一张、框面板两种操作的悬停各一张）进 `.scratch/feature-edit-complete/evidence/02/`；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：这一块在四处摆在哪、长什么样；原因：没有建在它上面、会要返工的后续步骤，样子不对改组件即可，日常使用就看得出。

## 完成记录

合回：`58ec66f3`（`impl/02-name-and-def-block` 以 `--no-ff` 合进 `annotation-path2`）；测过的代码是 `85866e83`（工作区干净，临时端口与本地 playwright 配置已拿掉）。

**做成了什么**（行为）
- 名字加定义的那一块：新组件 `path2_web_ui/src/components/FeatureNameDef.vue`，名字、`rename`、改名的确认、定义，四处用的都是它。
  - `features` 页：每个特征一块。名字旁原来的 ✎ 换成 `rename`，✎ 只留在定义上（改定义）。
  - `selection` 页框面板：这个框的特征一行是 `feature 名字 rename ⇄`，定义在它下面。`rename` 改特征在各处的名字，⇄ 给这个框换特征、不改任何特征名，悬停各写清。
  - 原话里 `def` 打开的定义面板：页头是 `名字 rename ✎ ×`，改名的确认开在页头下。
    - 有特征记录的走特征改名；同名的有几条时 `rename` 灰着、悬停说原因。
    - 还没有特征记录的说法只换开着的草稿里的字（写 `draft_only`，不报处数、没有 undo）；新名字是已有特征的名字时多写 `existing`。
    - 早先存下却没建上记录的（D6b）`rename` 灰着，悬停说先把那条记录再存一次。
    - 改完面板跟上新名字（光标不挨着那处引用也跟上）。
  - 侧栏 `feedback` 页特征组组头：`rename` 右边多一个 `def`，打开同一个定义面板，能写能改；改名照旧是组头的 `rename`，面板里不放。按钮和面板都带 `data-feedback-keep`，作答面板开着时点、写都不关作答面板。认不准写到哪个特征时 `def` 灰着、悬停说原因。
- 定义那一格正写着时点 `rename`（D12b）：先照「离开就存」写给原来那个特征（还没有记录的这时建出，名字是原来的），焦点还给原话那一行，再按此刻的特征定改谁。所以定义跟着特征走，`features` 页上没有旧名的特征。
- 改名输入框里 Enter、Esc 只管改名：不存反馈、不关面板，做完、取消后焦点回原话原来那一行、光标在原处（定义面板里在写定义时点的，同样还给进那一格之前的那一行）。
- 「[」列表里的面板照旧只读，没有 `rename`。
- 样本原话、pattern 定义里的 `def` 面板（它们原本就可写）同样有 `rename`。

**`detail` 默认与执行中的取舍**（原值 → 新值，理由）
- D11 侧栏组头打开的面板不放 `rename`。理由：组头上就有 `rename`，面板里再放一个是同一件事的两个入口，两块改名确认可能同时开着。
- 改名的确认整页同时只开一个（原来 `features` 页同时只开一个，改成各块共用一个，开一个、别处的收起）。理由：拆成同一块后每块各管各的，会变成几个确认同时开着、各自抢焦点。
- 改名的确认开着时点进定义那一格，确认先收起，焦点仍还给原话那一行。理由：不这样的话，先点 `rename`（还没有记录的说法）、再去写定义、再点 confirm，确认改的是草稿里的字，定义那一格失焦时才按旧名存下、另建一个旧名的特征（审查查出的 D12b 漏洞）。
- 框面板特征一行占满两列，`feature` 键和下面各键同宽对齐。理由：名字加定义要是一整块，原来分在两行网格里的名字和定义要放进同一块。
- 样本原话、pattern 定义的 `def` 面板也给 `rename`（装它们的一方本来就给了写定义）。理由：凡能改特征的地方两样都能改。浏览器里核过（e2e 第 6 条）：草稿改过时草稿跟着换、不存、面板开着；草稿没改过时按存下的重开，换了一份草稿，`def` 面板随之关，焦点、光标回原处；Enter、Esc 不存、不丢那边的草稿。
- 侧栏组头的 `rename` 悬停原写「同 features 页的 ✎」，改成和其余几处同一句。

**新上与改过的固定文字、悬停**（两版；`path2_web_ui/src/components/renameTips.ts` 等处）
- 固定文字：各处的 `rename`（`features` 页原来是 ✎）；侧栏组头 `def`；改名确认里 `draft_only`、`existing`，改不了时的状态 `recorded`、`stored`、`absent`。
- `rename`（features 页、框面板、定义面板、侧栏组头共用）：
  - en：`rename: change the 特征名 of this 特征 everywhere: its boxes and attributes on every chart, and the 主动引用 of it in feedback, samples and pattern 定义, change together; shows the counts first and asks; can be undone`
  - zh：`rename：在各处改这个特征的特征名：所有图上它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字一起换；先报处数再确认；可撤`
- `rename`，还没有特征记录的说法：
  - en：`rename: no 特征 has these words yet (marked in an open draft, not saved): only these words in the open drafts change; no 特征 is made, and there is no undo. If you are writing its 定义 here, the 定义 is saved first, which makes the 特征, and that 特征 is renamed`
  - zh：`rename：还没有叫这几个字的特征（在开着的草稿里刚标、还没存）：只换开着的草稿里的这几处字，不建特征，也没有 undo。正在这里写它的定义时，定义先存下、建出这个特征，改的是这个特征`
- `rename` 点不了：同名的有几条（原在侧栏组头，挪进共用）：en `rename: off — more than one 特征 has this name; rename one of them on the features page`；zh `rename：点不了——叫这个名字的特征不止一个；到 features 页给其中一个改名`
- `rename` 点不了（D6b）：en `rename: off — these words are marked in a saved record, but no 特征 was made for them; save that record once more to make the 特征, then rename it`；zh `rename：点不了——存下的记录里标着这几个字，却还没建出特征；把那条记录再存一次、建出特征后再改名`
- `rename` 点不了（草稿里已没有它）：en `rename: off — no open draft has these words marked without a 特征`；zh `rename：点不了——开着的草稿里没有标着这几个字、又没接上特征的地方`
- ⇄（改过；原 en `change the 特征 of this box`，zh `给这个框换一个特征`）：
  - en：`⇄: give this box another 特征 (pick one, or type a new name); this changes only which 特征 the box marks, and no 特征名 changes (rename does that)`
  - zh：`⇄：给这个框换一个特征（挑一个，或打一个新名字）；只改这个框属于哪个特征，不改任何特征名（改特征名用 rename）`
- 侧栏组头 `def`：
  - en `def: open the 定义 of this 特征 in a panel beside the group, to read, write or edit it (saved when you leave the box); rename stays on this header`；zh `def：在这一组旁边的面板里打开这个特征的定义，可看、可写、可改（离开那一格就存）；改名照旧用组头的 rename`
  - 按下：en `def (on): close the panel`；zh `def（按下）：关掉面板`
  - 点不了：en `def: off — it is unclear which 特征 these words mean (an earlier name of more than one 特征)`；zh `def：点不了——认不准这几个字指的是哪个特征（以前是不止一个特征的名字）`
- 改名确认（还没有特征记录的说法）：
  - `draft_only`：en `draft_only: no 特征 has these words yet (marked in an open draft, not saved): only these words in the open drafts change; no 特征 is made, and there is no undo (rename again to change back). Saving the draft makes the 特征 with the new name`；zh `draft_only：还没有叫这几个字的特征（在开着的草稿里刚标、还没存）：只换开着的草稿里的这几处字，不建特征，也没有 undo（要改回就再改一次）。存草稿时建出的是新名字的特征`
  - `existing`：en `existing: a 特征 already has this name; after the change these words count as that 特征 (there is nothing to merge)`；zh `existing：已有叫这个名字的特征；改完这几处就算那个特征（没有东西可并）`
  - confirm：en `change these words in the open drafts to the new name`；zh `把开着的草稿里的这几处字换成新名字`
  - `recorded`：en `recorded: a 特征 now has these words as its name; cancel and click rename again`；zh `recorded：现在已有叫这几个字的特征；cancel 后再点一次 rename`
  - `stored`：en `stored: these words are marked in a saved record, but no 特征 was made for them; save that record once more to make the 特征, then rename it`；zh `stored：存下的记录里标着这几个字，却还没建出特征；把那条记录再存一次、建出特征后再改名`
  - `absent`：en `absent: no open draft has these words marked without a 特征`；zh `absent：开着的草稿里没有标着这几个字、又没接上特征的地方`
- 词表：`draft_only`、`existing` 是新上的固定文字，没有进 `path2_web/GLOSSARY.md`；要不要进由用户定。

**验收各条**（浏览器 = `path2_web_ui/e2e/feature-name-def.spec.ts`，单测 = `path2_web_ui/tests/components.feature-name-def.spec.ts`）
- 反馈面板开着、原话里标着「派发」，从 `def` 面板改名成「派发2」：草稿那几处换了，存后存下的是「派发2」、没有旧名。e2e 第 5 条。
- 刚标、还没存的说法：只换草稿里的字，后端与 `features` 页都没有多出特征。e2e 第 1 条、单测。存后建出新名字的特征：e2e 第 5 条第二行。
- 四处都能改名、改定义，`rename` 写 `rename`，✎ 只在改定义上：e2e 第 4、5 条，单测。
- 框面板两个悬停各说清（两版断言），⇄ 换特征不改任何特征名：e2e 第 4 条，单测。
- 侧栏组头：`def` 打开的面板能写、能改定义；同名的有几条时组头 `rename` 灰着、悬停说原因。e2e 第 4 条，单测。
- 「[」列表面板只读、没有 `rename`：e2e 第 4 条，单测。
- 定义格正写着时点 `rename`（含还没有记录的说法）：定义跟着特征，没有旧名的特征。e2e 第 2 条，单测（含先开确认、再写定义的那条路）。
- 从 `def` 面板改名时 Enter、Esc：反馈没存、面板没关、焦点回原话那一行。e2e 第 5 条，单测。
- `.scratch/def-nearby-gray-disabled` 票 01 留下的那条路：定义格里有字、还没离开时直接再点 `def`，或直接点 `save`，定义都存下了（浏览器）。e2e 第 3 条。
- 截图 `evidence/02/`：`features-page.png`、`box-panel.png`、`def-panel.png`、`feedback-group-def.png`（四处入口），`box-panel-rename-tip.png`、`box-panel-change-tip.png`（两个悬停，zh）。
  - 悬停是浏览器原生的 title，截不到。截图前在按钮下面贴一块写着 title 原文的白底黑框；证据以 e2e 里的两版断言为准。

**测试与命令**
- `npm run build`（含 `vue-tsc`）通过。
- vitest：196 个文件、2817 例全过。开工前基线 195 个文件、2800 例全过。
- 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`，在 `85866e83`（工作区干净）上：`complete=true`，198 个文件通过；5 个文件只剩清单登记过的 8 例已知失败，没有新失败。
- e2e 回归：27 个文件、113 例全过（`feature-name-def` 加上 26 个用到改名、定义、侧栏组、框面板的文件），在审查修改后的代码上。之后 `feature-name-def` 加第 6 条，6 例全过。
  - 本机没有 playwright 自带的 chromium，用系统 Chrome 加一份不入库的临时配置（`channel: 'chrome'`，已删）。
  - 跑之前把 worktree 里 `configs/path2_web.yaml` 的端口临时改成 5391 / 8391，标了 skip-worktree，没进任何提交，跑完已复原。
  - 后端用 `PATH2_E2E_PYTHON` 指向 worktree 的 `.venv`；全程临时后端加临时标注目录，没碰真标注。
- 没跑过的：`e2e/columns.spec.ts` 第 428 行一例（左栏收着时扫描列表翻页），它要连配置端口上的真后端，本机那里没后端，`ECONNREFUSED`。与本票无关，没在本票改动之前的提交上核对。
- `docs/research`：改动的代码、测试、文档里都没有；两份审查报告里有，是在引述「grep `docs/research`」这件事。

**审查**（`evidence/02/review-standards.md`、`review-spec.md`）
- 修了的：
  - `FeedbackPage.vue` 模块说明里新加的 `def` 一段截断了「定位」一段的开头；
  - 侧栏的 ✎ 旧注释；
  - `renameTips.ts` 模块说明与实际不符；
  - `rename` 悬停用词表第一名称「特征名」；
  - 模块说明里的「沿用原来的」一类历史说法；
  - 改名确认里 empty / same 两句不再重写一遍；
  - prop `rename` 改名 `renameBy`；
  - D12b 漏洞（先开确认、再写定义）；
  - 同时只开一个确认；
  - e2e 补「存了之后建出新名字的特征」。
- 没改、理由：
  - `renameTips.ts` 与 `FeatureRename.vue` 里 stored / absent 几句相近：一边是按钮的悬停（`rename: off — …`），一边是确认里状态值的悬停（`stored: …`），开头的标签不同，合成一句要拼接，读起来更绕；
  - `FeatureRename` 的 props 是可选的 `fid` 加可选的 `name`：Vue 的 props 不收联合类型，装它的一方用 `v-bind` 传的就是 `{ fid } | { name }`；
  - `DefinitionPanel` 用 `:deep(.fnd-row)` 和 `closest('.fnd-row')` 认页头：页头就是那一块的名字行，换成另加 prop 只是把同一个依赖换个写法；
  - 框面板 `.fnd-key` 写死 76px：对齐 `.ann-kv` 的键列，注释写明了出处；
  - store 里 `unrecordedRenameOff` 与 `unrecordedRenameProblem` 两行取值相似：各两行，合起来反而要多一层参数；
  - `unrecordedOff` 的名字：模块说明写明它是按钮灰不灰的依据，和 `unrecordedProblem` 成对。
- 本票是这个 effort 的最后一票（照合进来的 `docs/agents/issue-tracker.md`：做完的 effort 只是当时的记录），要留下的理由已写进模块说明：四处同一块、列表面板不放 `rename`、⇄ 与 `rename` 分开、草稿开着时合并照旧挡、改名后取消反馈不退。

**改到的共用机制**
- `components/FeatureRename.vue`：
  - `fid` 改成可选，新增 `name`（还没有特征记录的说法）；
  - 新增 `returnTo`（焦点还给谁）；
  - 导出 `noteLine`。
- `components/DefinitionPanel.vue`：
  - 里面是名字加定义的那一块，名字行就是页头；
  - 新增 `renamable` prop 与 `renamed` 事件；
  - 按下改名输入框也取得焦点；
  - 定义那一格取得焦点时收起改名确认。
- `components/LinesEditor.vue`：可写的定义面板给 `renamable`，改名后面板跟上新名字。
- `components/FeedbackPage.vue`：组头 `def` 与它的定义面板；`rename` 的悬停换成共用的那句。
- `stores/annotation.ts`：新增 `unrecordedRenameOff`。
- `annotate/draftRename.ts`：新增 `unrecordedOff`。
- 新文件：`components/FeatureNameDef.vue`、`components/renameTips.ts`。
- 核对过：这个实施存储里没有未开始的票（票 01 已完成），没有条文要改。

**已知限制**
- 写着定义时点 `rename`，先建出了特征（D12b），之后改成别的特征现在的名字就是合并，草稿开着时照旧点不了（R1）。同样的说法不写定义时改名，只换草稿里的字，写 `existing`。
- 样本原话、pattern 定义的草稿没改过时，改完名草稿按存下的重开，`def` 面板随之关（焦点、光标回原处）。
- 侧栏组头打开的定义面板的位置在打开时量一次，侧栏滚动后不跟着挪；那一组没了（改名后组换成新名字的一组）就关。

**文档范围**（照调度会话 2026-12-11 转达的用户说法）
- 做完的 effort 的规格是当时的决策，`.scratch/annotation-path2/manual.md`（合进来时已改名为 `imagined-manual.md`）是当时为逆向开发写的设想说明书，都不是项目长期规范。
- 所以票面「文字（随本票改）」里列的 `.scratch/annotation-path2/manual.md`、`.scratch/annotation-path2/spec.md` 没改；共用执行边界里的 `.scratch/feature-unification/spec.md`、`.scratch/def-nearby-gray-disabled/spec.md` 同样没改。
- 只改了动到的代码的模块说明。

未安排人审：这一块在四处摆在哪、长什么样（票面原有这一条，理由同票面）；以及上面几条 `detail` 取舍里的手感——侧栏面板不放 `rename`、整页只开一个确认、框面板两列对齐、样本与 pattern 定义的面板在草稿没改过时改完名会关。理由同样是没有建在它上面、会要返工的后续步骤，改组件即可，日常使用就看得出。

## Comments

- 2026-12-11 发布。人审规划照 `docs/agents/review-planning.md` 写：没有 build-on point，不设人审闸；发布时已在对话里告知用户。上游核对：本票是 `.scratch/def-nearby-gray-disabled` 票 03（定义面板）、票 01（`def` 入口）的新使用方，那两张都写了「未安排人审」（面板的样子、跟着走、拖动的手感）；本票只经面板组件用它们，样子不对改组件即可、本票代码照旧成立，所以不是它们的 build-on point，不补人审闸。
