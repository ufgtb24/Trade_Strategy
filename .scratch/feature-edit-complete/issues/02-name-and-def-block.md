# 名字加定义的那一块：四处都能改名、改定义

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-12-11 发布。人审规划照 `docs/agents/review-planning.md` 写：没有 build-on point，不设人审闸；发布时已在对话里告知用户。上游核对：本票是 `.scratch/def-nearby-gray-disabled` 票 03（定义面板）、票 01（`def` 入口）的新使用方，那两张都写了「未安排人审」（面板的样子、跟着走、拖动的手感）；本票只经面板组件用它们，样子不对改组件即可、本票代码照旧成立，所以不是它们的 build-on point，不补人审闸。
