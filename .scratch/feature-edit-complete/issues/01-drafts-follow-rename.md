# 改名时开着的草稿跟着换；草稿开着不再挡改名

Status: ready-for-agent
Progress: done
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

## 完成记录

合回：`a058d9dd`（`impl/01-drafts-follow-rename` 以 `--no-ff` 合进 `annotation-path2`）；测过的代码是 `fa1c8c01`。

**做成了什么**（行为）
- 写反馈时能改名：侧栏 `feedback` 页组头的 `rename`、`features` 页的 ✎ 在反馈面板开着时都点得了。改名的 `confirm`、它的 `undo` 不再被草稿挡；`cut` 面板不挡改名（改名不再查开着的草稿）。
- 同一下，开着的草稿里主动引用它的字换成新名字：反馈面板（开着就算）、选中样本 note 有没存的改动、pattern 定义有没存的改动；没有没存改动的样本 note 按存下的重开，pattern 定义由它原有的 watch 重开。没标的字、退出的字、别的特征现在叫着的字、这份草稿里选了另起新特征的旧名都不动。光标留在原来那个字的同一个位置上（焦点不在那一行也挪好）。
- 存草稿时存进去的是新名字；共享的一行（打开已存的、整行挑来还没存的）不会因为改名问 `all / only this`。
- 撤销改名：存下的照原规则换回，开着的草稿一起换回；改名这一批被拒或保存时已改不了，草稿也换回（等这一批出队后再换）。
- 改名前报的数把开着、有没存改动的草稿算进去。
- 改名输入框里 Enter、Esc 只管改名，不存反馈、不关面板；做完、取消后焦点回到原话里原来那一行。
- 合并（改名时打了已有的名字）、拆回、`all to text`、`to current` 及它们的撤销照旧被草稿挡（R1），悬停照旧写先存或关掉哪一样。
- 点下去不算「点反馈面板外」、面板不关的地方（都带 `data-feedback-keep`）：侧栏组头的 `rename`、`features` 页的 ✎、改名那一块整块、提示条那一行的 `undo` 与 `ok`、侧栏的四个页签。页签这一处是本票加的 `detail`：不加的话，面板开着时翻到 `features` 页会关面板、丢草稿，`features` 页的改名就成了「先翻页、再开面板」才用得上。

**给票 02 的接口**（都在 `useAnnotationStore()` 上）
- `renameFeature(fid, name, markFirst = false)` → `'ok' | 'empty' | 'name_taken'`。开着的草稿自动跟着换，调用方不用管；不要再在调用处 `sampleNote.discard()`（会丢掉有没存改动的样本 note）。可撤，进「最近一次」。
- `renameCountsOf(fid, markFirst)` → `RenameCounts`。改名前报的数，已算进开着的草稿；`FeatureRename.vue` 用它。
- `unrecordedRenameProblem(name, typed)` → `null`（能改）或下列原因之一：
  - `'empty'`：新名字去掉首尾空白后是空的，或含换行；
  - `'same'`：和原来一样；
  - `'recorded'`：有特征现在叫 `name`，要走 `renameFeature`；
  - `'stored'`：D6b，存下的原话里有写着它、却没接上任何特征的主动引用，`rename` 应灰着，悬停说先存一次那条记录、建出特征后再改；
  - `'absent'`：开着的草稿里没有写着它、又没接上特征的主动引用。
- `renameUnrecorded(name, typed)` → `'ok'` 或同上的原因。
  - 只换开着的草稿里写着 `name`、又没接上任何特征的主动引用（没有特征现在叫它、名字历史也认不到；或它在这份草稿的 `fresh` 里），`fresh` 里的 `name` 拿掉。
  - 不发任何一批、不建特征记录、不进「最近一次」，没有 `undo`，要改回就再改一次。
  - 新名字是别的特征现在的名字时，这几处就算到那个特征上，不另建。新名字是别的特征以前的名字时，这几处照名字历史认到那个特征，不另建；要另起新特征，用户在原话里对它选 `new`。
  - 存草稿时照常补建新名字的特征。
- `registerDraftHost(host)` → 撤下它的函数。`DraftHost` 有四样：`draft()`、`unsaved()`、`apply(change)`、可选的 `reopen()`。三个宿主已登记，票 02 一般用不着它。
- `components/FeatureRename.vue` 的焦点：它在打开时读 `document.activeElement`，是原话编辑器的一行（带 `data-note-line`，`components/noteFocus.ts` 的 `noteLineOf`）就记下，做完、取消后 `returnToNote` 还回去。
  - 侧栏、`features` 页这两个入口能记到原行，是因为反馈面板在松手时把焦点还给了原话。
  - 从 `def` 面板（在反馈面板里面）打开时，焦点不在原话的文本区上，记不到原行。票 02 要给 `FeatureRename` 加一个传入原话那一行的入口，或在 `def` 面板那边自己还焦点。
  - `FeatureRename` 根上带 `data-feedback-keep`。

**`detail` 默认的改动**（原值 → 新值，理由）
- **D2 / D5 照搬来处那一行。** 原来：草稿里只换主动引用，「先把能标的标上」不作用在草稿里。现在：草稿里和来处一字不差的行（打开已存的那一行原来的样子，或整行挑来的那一条），照存下那一行改后的样子换，连 `mark_first` 先标上的也一样；用户改过的行仍只换主动引用，没标的字不动。理由：D3 要共享的一行改名后和别处仍一样，不照搬的话按了 `mark_first` 存时就会问 `all / only this`。有单测与 store 测试。
- **D4 撤销按一处一处的主动引用换回。** 原文：「那几处还写着新名字的主动引用换回旧名，之后用户又改过的地方不动」。现在：
  - 还是改后样子的行整行换回；
  - 别的行里写着新名字的主动引用都换回原来的名字，改名之后新标的同名的也算；
  - 用户之后打的字、删掉的主动引用、退出的字不动。
  - 理由：存下的记录是「整行没改过才换回」，而草稿正在写，几乎每行都改过，整行判就等于不换。新标的那几处指的也是这个特征，撤销后若留着新名字，就只能照名字历史认到它。
- **D5 报数。** 原来：草稿里的「算进对应那一项」。现在：对着一条存下记录的草稿，那条记录整个按草稿里的数，不两头都算；草稿里没标、自动匹配上它的字，和来处一字不差的行算能先标上（按下 `mark_first` 时算进对应那一项），别的行只算 `unmarked`。
- **D6 的 `fresh`。** 名字在 `fresh` 里的随改名拿掉，新名字不加进 `fresh`。理由：加进去会在存时另建一个用别的特征旧名的特征，把那个特征的旧名引用抢过去。
- **D6c。** Enter、Esc 本来就不传到面板：输入框自己截下，面板的捕获守卫对面板外的输入框放行。本票补的是焦点还回原行，以及点下去面板不关。

**几样草稿同时开着，哪些在浏览器里验、哪些用 store 测试证明**
- 浏览器（`e2e/rename-with-drafts.spec.ts`，系统 Chrome）：
  - 只开反馈面板，从组头 `rename` 改（第 1、2、3 条）；
  - 反馈面板加有没存改动的样本 note（第 4 条）；
  - 正写着 pattern 定义时翻到 `features` 页改名，定义焦点一离开就先存了（第 5 条）；
  - 反馈面板开着时翻到 `features` 页点 ✎ 改名（第 6 条）。
- store 测试（`tests/stores.rename-drafts.spec.ts`）：
  - 三样同时开着，都有没存的改动。浏览器里摆不出来：pattern 定义焦点一离开就存，点改名时已不算草稿；
  - 有没存改动的 pattern 定义单独改名；
  - 样本 note 有、没有没存的改动两种，加上改名被拒；
  - `mark_first` 加共享行、整行挑来的共享行、报数、还没有特征记录的说法（含 D6b）。

**验收各条**
- 组头 `rename` 改名后草稿换成新名字、存后只有新名字：e2e 第 1 条，store 测试。
- 整行挑来的共享行，改名后存不问、各处仍一样：e2e 第 1 条（打开已存的共享行），store 测试（打开已存的、整行挑来还没存的、`mark_first`）。
- 同时开着的几样都换：见上一节。
- 写着 pattern 定义时去点改名不打架：e2e 第 5 条，store 测试。
- Enter 确认、Esc 取消：反馈没存、面板没关、草稿没丢，焦点回原行。e2e 第 1、2、6 条，组件测试。
- 改名后 `undo`：存下的与草稿都换回，又改过的那一处不动。e2e 第 2 条，store 测试。
- 改名后取消反馈，特征仍是新名字：e2e 第 2 条，store 测试。
- 打已有的名字时合并灰、悬停说先存或关掉，`all to text` 照旧被挡：e2e 第 3 条，组件测试。`to current` 走同一个判断（`stores/openDrafts.ts` 没改）。
- 草稿里没标的字、退出的字不变：e2e 第 1 条，单测。
- 还没有特征记录的说法：只换草稿、没有写入，存后建出新名字的特征。单测与 store 测试。

**改过的悬停**（本票没新上悬停）
- `stores/openDrafts.ts` 的 `openDraftsTip`（合并、拆回、`all to text`、`to current` 与它们的 `undo` 点不了时）括号里那句：
  - 原 en：`(its draft was taken from the words saved when it opened; changing them now would not match it)`；
  - 原 zh：`（它的草稿是按打开时存下的原话取的，这时改了原话就和它对不上）`；
  - 新 en：`(its draft was taken from the words saved when it opened and does not follow this change; only a rename does)`；
  - 新 zh：`（它的草稿是按打开时存下的原话取的，这一下改的原话不会跟进草稿；只有改名会跟着换）`。
- 改名的 `confirm`、组头的 `rename`、提示条上改名的 `undo` 不再出现这句（不再被挡）。

**测试与命令**
- `npm run build`（含 `vue-tsc`）通过。
- vitest 全过：这一版 195 个文件、2800 例。开工前基线是 192 个文件、2772 例全过。
- 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`，在 `fa1c8c01` 上：`complete=true`，198 个文件通过；5 个文件只剩清单登记过的 8 例已知失败，没有新失败。
- e2e 回归：17 个文件、83 例全过，在 `fa1c8c01` 上。开工前在 `c9a26d08` 上 8 个文件、40 例全过。
  - 本机没有 playwright 自带的 chromium，用系统 Chrome 加一份不入库的临时配置（`channel: 'chrome'`，已删）；
  - 端口照 `configs/path2_web.yaml`，开跑前确认没被占；
  - 后端用 `PATH2_E2E_PYTHON` 指向 worktree 的 `.venv`（在线 `uv sync` 被镜像 403，改用 `uv sync --offline`）；
  - 全程是临时后端加临时标注目录，没碰真标注。
- `docs/research`：本票加的行里没有。改动过的文件里有命中，都是原有的行：`.scratch/annotation-path2/spec.md`、`.scratch/feature-unification/spec.md`；两份审查报告里是在引述「grep `docs/research`」这件事。

**审查**（`evidence/01/review-standards.md`、`review-spec.md`）
- 修了的：
  - 新写注释里的退役词「原子」；
  - 局部函数 `openDrafts` 改名 `draftTexts`；
  - 三个宿主的 `apply` 合成 `withChange`；
  - 去掉 `FeatureRename` 里重复的全零计数；
  - 几个易混的名字（`back`、`before`）、`NOTE_ATTR` 不再导出；
  - `featureRename.ts`、`MergePreview.vue`、`ToCurrentName.vue` 的模块说明；
  - 报数口径（见 D5）；
  - 补测试：`mark_first` 加共享行、整行挑来的共享行、改名被拒时没存改动的样本 note、`cut` 面板开着时 `rename` 点得了、e2e 第 6 条 `features` 页 ✎。
- 没改、理由：
  - `DraftText.kind` 与 `record.kind`：一个是认引用的记录种类，一个是能改的记录种类，新建的反馈没有 `record`，不是同一件事；
  - `box:`、`feature:` 两种键：`renameCounts` 的每条记录都要一个键，用不到也无害；
  - 合并、拆回、`all to text`、`to current` 后组件里自己调 `sampleNote.discard()`：R1 不动这几条路，留给以后统一；
  - e2e 辅助函数重复：仓库惯例；
  - spec 里写「12-11 起」：这份 spec 原有的写法。

**改到的共用机制**
- `stores/annotation.ts`：`renameFeature`、`undoToText`、`pump` 的失败分支，新增草稿宿主登记。
- `stores/openDrafts.ts`：只给合并、拆回、`all to text`、`to current` 用，悬停改了，见上。
- `components/FeatureRename.vue`：不再被挡，记焦点。
- `components/LinesEditor.vue`：外部只换了主动引用里的字时挪光标；文本区带 `data-note-line`。
- `components/AnnotationSidebar.vue`：页签带 `data-feedback-keep`。
- 核对过用到它们的未开始票（票 02），条文没有变假，不改。

**已知限制**
- 改名会清空原话编辑器的撤销栈：旧快照里是旧名，留着就会被 Ctrl+Z 带回来。
- 撤销改名那一批没保存成时，草稿不再换回新名字。存下的原话里写着新名字的，照名字历史认到这个特征。
- 改名时另一台机器上开着的草稿跟不了（D7，原有规则）。

未安排人审：写着反馈时改名，草稿里的字变得顺不顺眼（票面原有这一条，理由同票面）。

## Comments

- 2026-12-11 发布。人审规划照 `docs/agents/review-planning.md` 写：票 02 只经接口用本票结果，不是 build-on point，不设人审闸；发布时已在对话里告知用户。
