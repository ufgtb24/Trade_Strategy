# 改名时开着的草稿跟着换；草稿开着不再挡改名

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-11 parallel-tickets ticket-01 @ worktree impl/01-drafts-follow-rename
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

用户正写着反馈、样本 note 或 pattern 定义时，也能给一个特征改名，正在写的那几处跟着变成新名字，不用先存掉手上的东西。

## Source

- spec `.scratch/feature-edit-complete/spec.md`：「现状」全节；「一、改名时草稿跟着换」全节（用户定下的 1，R1、R2，D1～D7）；「验收」里与改名、撤销、草稿有关的各条；「各票共用的执行边界」。
- 改名现有的规则：`.scratch/feature-unification/spec.md` 第 6 节；代码在 `path2_web_ui/src/annotate/featureRename.ts` 的模块说明、`path2_web_ui/src/stores/annotation.ts` 的 `renameFeature` 与 `undoToText`。
- 挡改名的名单与理由：`path2_web_ui/src/stores/openDrafts.ts` 的模块说明。

## Inherited Direction

- 共用执行边界全部。
- **只推翻「草稿开着不能改名」这一项**（用户选 A）。合并、拆回、`all to text`、`to current` 照旧被草稿挡着（R1）。防的是：把用户没讨论过的批量改动也放进还没存的草稿里。
- **草稿里换哪几处，和存下的记录用同一套规则**（D2）：只换主动引用它的字。防的是：改名顺手改掉用户没标过的字（feature-unification spec 第 6 节「只换主动引用里面的字」的同一个理由）。
- **改名立刻生效，取消这条记录也不退**（R2）：改名改的是特征自己，不属于某一条反馈；要退用图上方的 `undo`。
- **存草稿不能把旧名写回，也不能因为改名去问 `all / only this`**（D3）。这正是原来要挡改名的理由，跟着换之后必须仍然成立。
- 还没有特征记录的说法改名时只换草稿里的字，不建记录（D6）。防的是：试着标一下又取消，留下一个空特征（与 `.scratch/def-nearby-gray-disabled/spec.md` 第三节第 4 条「只标了名字、没写定义的新说法，仍旧等这条记录保存时才建」同一个理由）。

## What to build

- 改名（`renameFeature`）在同一批里，把开着的每份草稿（反馈面板、选中样本 note 没存的改动、pattern 定义没存的改动；D1）里主动引用这个特征的字换成新名字，光标留在原处（D2）。
- 撤销改名时，开着的草稿里那几处还写着新名字的换回旧名，之后用户又改过的不动（D4）。
- 改名与它的撤销不再被开着的草稿挡住；`cut` 面板从挡改名的名单里拿掉（D1）。合并照旧被挡（R1），悬停说先存或关掉哪一样。
- 改名前报的数把开着草稿里的主动引用算进对应那一项（D5）。
- 给一个还没有特征记录的说法改名的接口：只换开着草稿里的字（D6）。本票只做到接口与单测，界面入口在票 02。早先存下却没建上记录的主动引用不在此列（D6b）。
- 改名输入框的按键只管改名（D6c）：Enter、Esc 不传到反馈面板与页面的快捷键，完了焦点回到原话那一行。
- 侧栏 `feedback` 页组头的 `rename` 与 `features` 页的改名，在反馈面板开着时能用，作为本票在浏览器里可验的入口。
- 文字（随本票改）：`.scratch/feature-unification/spec.md` 第 6 节补上草稿跟着换；`.scratch/annotation-path2/manual.md` 改特征名一条里「有反馈面板、`cut` 面板开着……时 `confirm` 点不了」；`.scratch/annotation-path2/spec.md` 里同样的句子；`openDrafts.ts`、`featureRename.ts`、改了的 store 的模块说明；`openDraftsTip` 那句悬停随挡的范围改（中英两版）。

## Scope and exclusions

- 不改改名在存下的记录上换哪几处、报哪几个数的已有规则（除了把草稿算进去）。
- 不做名字加定义的那一块，不改 `def` 面板、框面板、`features` 页的布局（票 02）。
- 不让合并、拆回、`all to text`、`to current` 跟着草稿。
- 不碰会话侧（annotation-round）怎么读改名。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 反馈面板开着、原话里标着某个特征：从侧栏组头 `rename` 改名，草稿里那几处变成新名字；存反馈后标注文件里这条反馈只有新名字。
- 草稿里有一行整行挑来的共享行、里面标着这个特征：改名后存，不问 `all / only this`，别处那几行与这一行仍一样。
- 同时开着的几样草稿改名后都换：浏览器里摆得出的组合在浏览器里验，摆不出的（pattern 定义焦点一离开就存，点改名时已不算草稿）用 store 层测试证明；完成记录写明哪些组合是哪种验法。
- 正写着 pattern 定义时去点改名：先存下的那份和改名不打架，定义里最后只有新名字。
- 反馈面板开着时，在改名输入框里按 Enter 确认、按 Esc 取消：反馈没被存、面板没关、草稿没丢，焦点回到原话里原来那一行。
- 改名后点 `undo`：存下的记录与开着的草稿都换回旧名；撤销前用户又改过的那一处不动。
- 改名后取消这条反馈：特征仍是新名字。
- 草稿开着时打一个已有的名字：合并点不了、变灰，悬停说先存或关掉哪一样；`all to text`、`to current` 照旧被挡。
- 草稿里没标的同样的字、退出的字改名后不变。
- 还没有特征记录的说法：单测证明改名接口只换草稿里的字、不产生特征记录的写入；存了之后建出的是新名字的特征。
- 新上与改过的悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：写着反馈时改名，草稿里的字变得顺不顺眼；原因：票 02 只经改名这个接口用它，界面上的感受留给票 02 与日常使用，草稿跟着换的对错由上面各条测试验，不靠用户看。

## Comments

- 2026-12-11 发布。人审规划照 `docs/agents/review-planning.md` 写：票 02 只经接口用本票结果，不是 build-on point，不设人审闸；发布时已在对话里告知用户。
