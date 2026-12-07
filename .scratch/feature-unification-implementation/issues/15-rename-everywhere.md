# 改名一次改全

Status: ready-for-agent
Progress: done
Blocked by: 10
Claimed: 2026-12-07 parallel-tickets ticket-15 @ worktree impl/15-rename-everywhere

## Purpose

改一个特征的名字时，框、属性和原话里亲手标过的字一起换，用户不用逐处去改；改之前他知道会换几处、有几处从此断开，不会在特征页改个名却不知道反馈原话也变了。

## Source

- spec `.scratch/feature-unification/spec.md`：第 6 节「改名一次改全」「只换主动引用里面的字」「改名前报两个数」「没标的字只认现在的名字」「上一份 spec 侧栏组头的 `rename` 并进特征改名」「没升级的机器」；D12、D17；第 13 节动作表「把『稳定』改名『企稳』」一行；第 14 节「改特征名」一行；「上线时同步改 · 词表」里 `path2/GLOSSARY.md` 特征名词条；Testing Decisions 测试接缝第 2 项「改名一批」。
- 现状：特征改名只改特征记录（框和属性按编号指向它）；侧栏组头的 `rename` 改的是原子的字。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **同一批里改特征记录的名字，并把所有能改的主动引用的字换成新名字**，可撤。防的是：只改记录不换字，引用就找不到它指的特征。
- **只换主动引用里面的字**：引用外面的字、没标的同样的字、特征定义里的字，一个不动。防的是：改名顺手改掉用户没标过的原话。
- **盲看标记不动**；它们里面写着旧名的主动引用之后照名字历史认（规则已在票 01，标示在票 16）。
- **改名前报两个数**。防的是：用户不知道反馈原话也变了，或不知道有几处从此断开。
- **没标的旧名改名后不再算，之后不再提醒**（代价，已批准）。
- 改名后的句子读起来通不通，系统不管。
- 改成已有的名字是合并，带主动引用的合并在票 16：本票里改成已有的名字仍照现状拦住。
- 两台都升级后再改名（旧版的改字只换引用里的字、不改特征记录）：写进说明书。

## What to build

- 特征改名：一批里改特征记录的名字，加 feedback 原话、sample 原话里主动引用它的字；共享的一行各处同批改；`note` 重算。
- 改之前的确认：会换的按 feedback 原话、sample 原话分开写；没标写着旧名的另写一行，其中改不了的（特征定义的条目、盲看标记里的）单独数；盲看标记里不动的主动引用单独数（D12）。
- 确认里给一个选择：先把能标的没标旧名标上，标上的就跟着换。
- 可撤（D17：和 `all to text`、删除共用「最近一次」），撤回后逐字恢复。
- 侧栏组头的 `rename`（票 10 起点不了）接回来，改成同一个动作。
- 文字（随本票改）：`path2/GLOSSARY.md` 特征名词条照定稿整条换（「pattern 定义」那几个字留给票 17）；`.scratch/annotation-path2/manual.md` 二「特征名」一行、② 画框·意义、七第 3 条，并写明两台都升级后再改名；`.scratch/annotation-path2/spec.md` 里说特征改名的各节；`.scratch/feedback-atom-concept/spec.md` 第 1 节「标原子」里改字那一句、第 7 节 `rename` 与那句注、Out of Scope 那一句。

## Scope and exclusions

- 合并、拆回、写着旧名的引用的标示与一键换现名、亲手标旧名时的二选一、名字被再用的告知，都在票 16。
- pattern 定义里的主动引用在票 17（那张票把它接进本票的改名）。
- 不改特征定义里的字，不提供「连没标的一起换」。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 把「稳定」改名「企稳」（照 spec 第 13 节那一行预置）：确认里两个数对；确认后「没有真的{稳定}」变成「没有真的{企稳}」，原话里没标的「稳定」两个字不动、从此不算引用；框和属性跟着显示新名。
- 引用外面的字、特征定义里的字逐字不变；盲看标记的记录逐字不变。
- 共享的一行各处改完仍一致，后端没有拒收；每条记录的 `note` 重算对得上。
- 选了「先把能标的标上」：那几处也跟着换，确认里的数相应变了。
- 撤销后各处逐字恢复，特征名回到原来的。
- 侧栏组头的 `rename` 走的是同一个确认、同一批。
- 改成一个已有的名字：照现状拦住（票 16 再接成合并）。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：确认里两个数的写法读起来清不清楚；原因：没有建在它上面的步骤，改名可撤；新文字列进完成记录。

## Validation responsibility

- 无。

## 完成记录

2026-12-07 ticket-15。合回：`f61cb02fbf6cee189477aa11e091e15301fa8625`（分支 `impl/15-rename-everywhere`；全量在审查修正后的 `1382cb2` 上；25 个文件 102 条的 e2e 在审查修正前的 `6bc45f8` 上全过，修正后改到的两个 e2e 文件重跑全过，整组重跑因机器上另有作业占着磁盘、跑到 50 条全过时停掉（细节见 `test-runs.md`）；构建在修正后重跑；之后只加了一条单测（对照窗跟着改名，那一个文件重跑过）和 `.scratch` 下的测试记录）。证据在 `evidence/15/`：截图 `rename-confirm.png`（侧栏组头 `rename` 打开的确认）、`rename-features-page.png`（特征页 ✎ 打开同一块、按下 `mark_first`）、`rename-notice.png`（图上方的 `rename … undo`）；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**合回之后要告诉用户的（重说一遍）**
- 两台机器（pc、upc）都更新到本次合回之后的 annotation-path2、开着的标注工具重开一次，再改特征名。原因：新版改名是一批里同时改特征记录的名字和原话里亲手标它的字；更老的版本里侧栏组头的 `rename` 只换原话里的字、不改特征记录，新版再存一次就会按换出来的新字另建一个特征，一样东西被分成两个。说明书「六、贯穿全程的几样」新加了「改特征名等两台都更新之后」一段。
- 合回后侧栏 `feedback` 页特征组组头的 `rename` 能点了，和 `features` 页的 ✎ 是同一个动作。

**看得到的做法**
- 改名的确认（`components/FeatureRename.vue`）：`features` 页的 ✎ 在名字下面打开，侧栏特征组组头的 `rename` 在组头下打开，是同一块、同一批。`to` 输入框先填着现在的名字、全选；Enter 等于 `confirm`，Esc 等于 `cancel`。
- 报的数（D12）：一行 `feedback n`、`samples n`（会换的，feedback 原话、sample 原话里主动引用它的字；照名字历史认到它的旧名也算）、`blind_kept n`（盲看标记里不动的）；另一行 `unmarked n`（没标、写着现在名字、眼下自动匹配上它的，改名后不再算；五种文字、全部 pattern 都数）、`fixed n`（其中在这里标不了的：盲看标记、别的特征的定义、pattern 定义、框的 note、不带 lines 的旧写法），能标的还有几处时多一个 `mark_first n`。一处 = 一处引用（同一条记录里写了几次算几处）。
- `mark_first`：按下后能标的那几处同一批先标成主动引用、跟着换；`feedback` / `samples` 加上、`unmarked` 只剩 `fixed`。只标眼下自动匹配上它的（长名字盖住的、退出的、自动匹配关着时都不标）。
- `confirm` 一批存完：特征记录的名字；用户自己挑的、带 lines 的反馈（不分 pattern）与带 lines 的样本里主动引用它的字换成新名字；note 照各行重连；共享的一行各处同一批换。引用外面的字、没标的同样的字、退出的、特征定义、pattern 定义、框的 note、盲看标记一个字不动。框和属性按编号指着它，跟着显示新名。侧栏改完定位到新名字的那一组。
- 改成别的特征现在的名字：写 `name_taken`，`confirm` 点不了（票 16 接成合并）。新名字为空、和现在一样时也点不了。有面板开着没存时点不了。
- 可撤（D17）：图上方 `rename <原来的名字> → <新名字> places n undo ok`，和删除、`all to text` 同一份「最近一次」；`undo` 换回现在还是改后那样的行、特征名改回。原来的名字已被别的特征叫着时 `undo` 点不了（撤了就有两个同名的特征）。
- 开着的对照窗认的是这个特征时，改名、撤销后跟上它现在的名字。
- 会话侧「上一轮以来的变化」：`mark_first` 先标上再换的行，整行和新状态一字不差时归进改名那一项、连同标上的一起数，不报成原话改过（`path2_web/annotation/changes.py` 的 `_renamed_lines`）。

**验收逐条**（除注明的以外都在临时后端加临时标注目录上）
- 「稳定」改名「企稳」（spec 第 13 节那一行的样子，e2e `feature-rename.spec.ts` 第 1 条）：确认里 `feedback 2 · samples 1 · blind_kept 1`、`unmarked 3 · fixed 2`、`mark_first 1`，和预置逐处对得上；确认后共享的那一行两处都成了「没有真的{企稳}」，没标的「价格稳定了」两个字不动、从此不算（单测 `annotate.feature-rename.spec.ts`「改名后没标的『稳定』不再算它」）；特征页上那一块叫「企稳」、`box×1`。
- 引用外面的字、特征定义里的字逐字不变；盲看标记的记录逐字不变：同一条 e2e 与单测。
- 共享的一行各处改完仍一致、后端没拒收、note 重算对得上：同一条 e2e（`saveError` 为空）、后端 `test_rename_batch_changes_name_and_marks_together_and_undo_restores`。
- 选了先把能标的标上：那一处也跟着换，数变成 `feedback 3`、`unmarked 2`：e2e 第 2 条（截图 `rename-features-page.png`）。
- 撤销后各处逐字恢复，特征名回到原来的：e2e 第 1、2 条，单测「撤销」两条，后端同一条。
- 侧栏组头的 `rename` 走同一个确认、同一批：单测 `components.feedback-page-rename.spec.ts`「和特征页的 ✎ 是同一块、同一批」（两边存下的批次逐项相同），e2e 第 1 条从侧栏、第 2 条从特征页走同一块。
- 改成一个已有的名字照现状拦住：e2e 第 3 条、单测。
- 词表与文档照定稿改了（见下）；新上的固定文字与悬停中英两版见下。
- 构建、类型检查、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的 5 个已知失败；e2e 比基线没有新增失败。没跑成的两处：`columns.spec.ts` 直接请求平常后端 8001 的那一条、`shift-pair-feedback.spec.ts`（写死端口 5171），同票 10、11、14，都不经过本票改的代码。
- 计数重数（边界第 3 条）：真标注只经 `read_annotations` 只读数一次（没有拷贝），假定「稳定」已补建成特征时，确认里会是 `feedback 2 · samples 2 · blind_kept 0`、`unmarked 2 · fixed 2`（两处都在别的特征的定义里），没有 `mark_first`；会换的 4 处和 spec 第 13 节「会换 4 处主动引用」一致。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：`to`、`feedback n`、`samples n`、`blind_kept n`、`unmarked n`、`fixed n`、`mark_first n`、`name_taken`、`confirm`、`cancel`（确认块）；提示条 `rename … → … places n`（原有 `undo`、`ok`）。
- `to`：`to: the new 特征名 (Enter confirms, Esc cancels)` / `to：新的特征名（Enter 确认，Esc 不改）`
- `feedback`：`feedback: 主动引用 of this 特征 in feedback (every pattern) whose words change to the new name; each 引用 counts once` / `feedback：feedback（不分 pattern）里会换成新名字的主动引用处数；一处引用算一处`
- `samples`：`samples: 主动引用 of this 特征 in sample notes whose words change to the new name; each 引用 counts once` / `samples：sample 的 note 里会换成新名字的主动引用处数；一处引用算一处`
- `blind_kept`：`blind_kept: 主动引用 of this 特征 in blind marks; they cannot be changed once made, so they keep the old name and still count as this 特征 (read by its earlier names)` / `blind_kept：盲看标记里主动引用这个特征的处数；盲看标记创建后不能改，照原样留着旧名，照以前的名字仍认作这个特征`
- `unmarked`：`unmarked: words equal to the current name that are not marked by hand (自动匹配, in feedback, samples, blind marks, 定义, pattern 定义 and box notes); after the rename they no longer count as this 特征, and nothing reminds you later` / `unmarked：没亲手标、和现在的名字一样的字的处数（自动匹配；feedback、sample、盲看标记、定义、pattern 定义、框的 note 里的都算）；改名后它们不再算这个特征，之后也不再提醒`
- `fixed`：`fixed: of the unmarked, those that cannot be marked here (blind marks, 定义 of other 特征, pattern 定义, box notes, old feedback without lines); their words stay as they are` / `fixed：unmarked 里在这里标不了的处数（盲看标记、别的特征的定义、pattern 定义、框的 note、没分行的旧 feedback）；字照原样留着`
- `mark_first`：`mark_first: before renaming, mark these unmarked places in feedback and samples as 主动引用 of this 特征, so they change to the new name too (same batch)` / `mark_first：改名前先把 feedback、sample 里这几处没标的字标成这个特征的主动引用，让它们也跟着换成新名字（同一批）`；按下后 `mark_first (on): these places are marked first and change too; click to leave them unmarked` / `mark_first（已按下）：这几处先标上、跟着换；再点一下就不标`
- `name_taken`：`another 特征 already has this name; use merge to combine them` / `已有别的特征叫这个名字；用 merge 把它们合并`（原有的那句）
- `confirm` 点不了：`the new name must not be empty` / `新名字不能为空`；`the new name is the same as the current one` / `新名字和现在的一样`
- `confirm`：`rename this 特征 and change its 主动引用 in these places, saved in one batch (undo is at the top of the chart); boxes and attributes show the new name` / `给这个特征改名，并在这些地方换掉它的主动引用的字，一批存完（图上方有 undo）；框和属性跟着显示新名字`；`cancel` 照原有的 `do nothing` / `不改`
- 特征页 ✎：`rename this 特征: its boxes, attributes and the 主动引用 of it in feedback and samples change together; shows the counts first and asks; can be undone` / `给这个特征改名：它的框、属性，以及 feedback、sample 里主动引用它的字一起换；先报处数再确认；可撤`
- 侧栏组头 `rename`：`rename: rename this 特征 (same as ✎ on the features page): its boxes, attributes and the 主动引用 of it in feedback and samples change together; shows the counts first and asks; can be undone` / `rename：给这个特征改名（同 features 页的 ✎）：它的框、属性，以及 feedback、sample 里主动引用它的字一起换；先报处数再确认；可撤`；点不了：`rename: off — these words are not connected to any 特征 (no 特征 has this name now or had it before), so there is no 特征 to rename` / `rename：点不了——这几个字没接上任何特征（没有特征现在叫、也没有特征以前叫过这个名字），没有可改名的特征`；`rename: off — more than one 特征 has this name; rename one of them on the features page` / `rename：点不了——叫这个名字的特征不止一个；到 features 页给其中一个改名`
- 提示条：整行 `the last rename: this 特征 got a new name, and its 主动引用 in feedback and samples changed with it (blind marks kept the old name)` / `最近一次 rename：这个特征改了名，feedback、sample 里主动引用它的字一起换了（盲看标记照原样留着旧名）`；`places n` `places whose words were changed (feedback and samples; each 引用 counts once)` / `换了字的处数（feedback 与 sample；一处引用算一处）`；`undo` `change the 特征名 back to the old one and put the old words back in those places (lines changed since then are left as they are)` / `把特征名改回原来的，并在那几处换回原来的字（之后又改过的行不动）`；`undo` 点不了 `undo: off — another 特征 now has the old name; undoing would make two 特征 with the same name` / `undo：点不了——现在已有别的特征叫原来的名字，撤了就有两个同名的特征`
- 去掉的：侧栏组头 `rename` 点不了的那句（`RENAME_OFF_TIP`）、旧的改原子字那一行的 `group` / `other_patterns` / `merge n` 与几句悬停。
- 代码里新加的名字：组件 `FeatureRename.vue`；纯函数模块 `annotate/featureRename.ts`（`renameCounts`、`renameProblem`、`renameOps`、`renameRecord`、`renameBackOps`、`undoBlocked`）；`ToTextRecord.feature`、`ToTextRecord.n`；`atomToText.ts` 导出 `editableRecords`、`recordWriteOps`、`Touched`；对照窗 store 的 `renamed`；testid `rename-row`、`rename-input`、`rename-feedback`、`rename-samples`、`rename-blind-kept`、`rename-unmarked`、`rename-fixed`、`rename-mark-first`、`rename-status`、`rename-confirm`、`rename-cancel`、`notice-to-text-places`；后端 `changes._marked_and_renamed`。store 的 `renameFeature(fid, name, markFirst)` 多一个参数，`atomRename`、旧的 `renameRecord` / `renameOps` / `validRename` / `renameText`、`atomText.bodyRenamed` 删掉。

**本票自己定的（detail）**
- D12 的写法：会换的按 feedback、sample 分开（pattern 定义那一项归票 17），盲看标记里不动的 `blind_kept` 和它们放一行；没标写着旧名的 `unmarked` 另一行、其中标不了的 `fixed`。处数单位按一处引用（不按记录）：会话报改名「换了几处」就是这样数的，确认里的数和下一轮会话报的对得上。`all to text` 的确认照旧按记录数，两者单位不同，悬停里写明了。
- `fixed` 收的是在这个页面上标不了的：盲看标记、特征定义（D12 原文点名的两种），加上 pattern 定义（票 17 之前）、框的 note、不带 lines 的旧写法。
- 改名要换的字 = 主动引用了这个特征的各种字（现在的名字、照名字历史认到它的旧名），和侧栏那一组、`all to text` 退的字同一个集合（`markedWordsOf`）。
- 同名的几条（两台机器各建了一条）：特征页上改其中一条，只改这一条记录；那个名字别的特征还叫着，写着它的主动引用不换、它的自动匹配也不算断开（照「宁可原样留着」）。侧栏同名几条的组 `rename` 点不了，悬停指到特征页；组没接上特征时也点不了。
- 原来的名字已被别的特征叫着时撤销点不了（同删除撤销的做法）。
- 会话侧的配对：`mark_first` 带出的那几行原来会被报成原话改过，加了一步整行配对（见「看得到的做法」最后一条）；它不认长名字，页面因长名字没标的那种行对不上，照常报成原话改过（偏保守）。

**限制（照实说）**
- 撤销改名之后，新名字留在名字历史里（批次只增不删）：之后亲手标那个新名字，会照名字历史认到这个特征，不另建（票 16 的「亲手标一个旧名时当场二选一」管这种情形）。原话和特征名本身逐字恢复。
- 写着更早旧名的主动引用（照名字历史认到这个特征的）改名时一起换；会话侧求变化只认「定格时的名字 → 现在的名字」，这几处会被逐条报成原话改过（一删一加），不并进改名那一项。构造一例核过（定格时叫「稳定」、一处写着更早的 {平稳}，改名「企稳」：`name` 一项 places 1，那一行另报 `text`、`atom_removed`、`atom_added`）。今天真标注的名字历史是空的，碰不到；要碰到得先在票 10～14 那几版的 `features` 页改过名（那几版只改记录、不换字）。

**审查**（两份报告在 `evidence/15/`）
- 已修：撤销的悬停英文写「特征名」（第一名称）；新写的注释里的「原子」换成主动引用（`featureRename.ts`、`changes.py`）；判 `name_taken`、撤销点不了复用 `nameTakenByOther`；`renameOps` / `renameRecord` 的校验收成一个 `target`；提示条的处数 `n` 改成从改了的行里数（不再另走 `renameCounts`）；`changes.py` 里为凑「非空」加的 `hit.add((i, None))` 去掉，改按处数判。
- 没改的、各一句理由：`ToTextRecord` 用可选字段兼作退回与改名两种记录——它就是删除、退回、改名共用的那一份「最近一次」，撤销走同一套换回，拆成带 kind 的联合类型要连带改票 10、12 的测试，名字的扫除在票 19；`sampleNote.discard` 加对照窗跟名字这组收尾在确认块和提示条各写一次——一个是改名、一个是撤销，两处要的东西不同（撤销还要先判能不能撤）；spec 里新加的「12-07 改」标注——两份 spec 一贯这样标每条从哪来。
- 需求审查 (c)：词表特征名词条里「改成已有的名字就是把两个特征合并」一句，本票页面上改成已有的名字是拦住（票 16 才接成合并）。照拆票时定的「整条换，只留 pattern 定义那几个字给 17」写了；这句说的是名字和身份的关系，合并本身眼下在 `features` 页的 `merge` 做得到，说明书里写了改名打已有的名字会 `name_taken`、要并用 `merge`。
- 需求审查 (b)1、(b)2 见「本票自己定的」最后两条。

**改了的现行文字**（全文见合回后的文件）
- `path2/GLOSSARY.md:137` 特征名词条换成定稿，去掉「、pattern 定义」（留给票 17）：「特征的叫法，如「横盘」；随时可以改，改了所有标着它的框、属性，以及 feedback 原话、sample 原话里主动引用它的字跟着变（改之前先报会换几处），意思不变。同名就是同一个特征，要分开就起不同的名字；改成已有的名字就是把两个特征合并。原话里没标的字只认现在的名字，改名后还写着旧名的不再算引用。」行数不变。
- `.scratch/annotation-path2/manual.md`：二、先认几个词「特征名」一行；② 画框的 `features` 页一条后新加「改特征名」一条（确认里的各个数、`mark_first`、一批改什么不改什么、`undo`、`name_taken`、两台都更新再改）；② 画框·意义「改特征名一处改……」一句；⑤ 原来的「改字（`rename`）眼下用不了」一段改成「改字走特征改名（`rename`）」；⑤ 侧栏一段加组头 `rename`；六 新加「改特征名等两台都更新之后」；七 第 3 条。
- `.scratch/annotation-path2/spec.md`：5.4 `features` 页「✎ 改名」一条改成：「✎ 改名，改了处处生效（12-07 起一次改全，`.scratch/feature-unification/spec.md` 第 6 节、D12、D17）：名字下面开改名的确认（侧栏 `feedback` 页特征组组头的 `rename` 打开的是同一块，`components/FeatureRename.vue`）。……两台机器都更新之后再改名；」（全文报的数、`mark_first`、一批改什么不改什么、同名几条、`undo`、对照窗）；5.4「框只记特征编号，改名只改词表一处」改成「框只记特征编号，改名时框不用改（原话里主动引用它的字同一批换，见上）」；6.13 侧栏 `feedback` 页组头 `rename` 一条改成：「特征组的组头另有 `rename`（……12-07 起就是特征改名，`.scratch/feature-unification/spec.md` 第 6 节「上一份 spec 侧栏组头的 `rename` 并进特征改名」）：点了在组头下开改名的确认，和 `features` 页的 ✎ 是同一块、同一个动作、同一批（见 5.4 `features` 页「✎ 改名」）；`confirm` 后定位到新名字的那一组（组名按特征现在的名字取，改名后是新的一组）。同时只开一行（和 `all to text` 的确认行互相收起）。组没接上特征（没有特征现在叫、也没有特征以前叫过这些字）、同名的特征有几条时点不了，悬停写明；有面板开着没存时点不了。」后接原有的「从反馈面板定位过来……」。
- `.scratch/feedback-atom-concept/spec.md`：第 1 节「标字（主动引用）」里「挑来的原子改了字就是新原子」改成「要换一个说法的叫法，走特征改名（第 7 节组头的 `rename`、`features` 页的 ✎）：特征记录的名字和各处主动引用它的字同一批一起换（12-07 改，`.scratch/feature-unification/spec.md` 第 6 节）」；第 7 节 `rename` 一段改成特征改名（报的数、先标上、一批改什么、拦已有的名字、可撤、会话报成一次改名），那句注「annotation-round 眼下没有『原子改了字』的专门处理……」删掉；Out of Scope 那一句改成「（原子的页面合并与改字原在这里，用户 2026-12-06 让加上；现在走特征改名与特征合并：改名见第 7 节的 `rename`、`features` 页的 ✎，`.scratch/feature-unification/spec.md` 第 6 节。）」
- 代码说明随改：`path2_web/annotation/changes.py` 模块说明「改名」一节加「先把能标的标上」那一段。

**改了的共享机制，核过的未开始票**：`stores/annotation.ts` 的 `renameFeature`（多 `markFirst`，改的是记录名字加各处主动引用，进「最近一次」）、`undoToText`（改名的连同名字改回，`undoBlocked` 时不撤）、`atomRename` 删掉；`annotate/atomToText.ts` 的 `ToTextRecord`（多 `feature`、`n`）与导出的 `editableRecords`、`recordWriteOps`；`AnnotationNotices.vue` 的 `to text … undo` 一行（改名时写 `rename … → …`、处数按引用）；对照窗 store 的 `renamed`；`FeedbackPage.vue` 组头 `rename` 接回；会话侧 `changes._renamed_lines`。核了 16～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 16：改成已有的名字现在拦在 `annotate/featureRename.ts` 的 `renameProblem`（`name_taken`），确认块在 `FeatureRename.vue`；接成合并预览时从那里分岔。同名几条的侧栏组 `rename` 点不了（`RENAME_TWO_TIP`），合并做好后可以改指合并。
- 给 17：改名换字只走带 lines 的反馈与样本（`editableRecords`），`renameCounts` 不数 pattern 定义里的主动引用，pattern 定义里没标的旧名算进 `fixed`；接 pattern 定义时三处都要接上，`FIXED_TIP`、`UNMARKED_TIP` 里的 pattern 定义跟着改。会话侧 `renamed_old` 已经数 pattern 定义的那一项。
- 给 19：新界面词 `to`、`unmarked`、`fixed`、`mark_first`、`blind_kept`（沿用）进汇总；`ToTextRecord.atom` 在改名时装的是原来的名字，名字的扫除在 19。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只经 `read_annotations` 只读两次（开工时数「稳定」，合回前重数），没有拷贝。e2e 都用临时后端加临时标注目录；临时 playwright 配置 `playwright.tmp15.config.ts`（系统 Chrome、端口 5315）没入库，已删；停掉的那一轮 e2e 起的进程按记下的进程号停了，没有留下的。

**未安排人审：** 确认里两个数的写法读起来清不清楚（`feedback` / `samples` / `blind_kept` 一行，`unmarked` / `fixed` / `mark_first` 一行；截图 `evidence/15/rename-confirm.png`、`rename-features-page.png`、`rename-notice.png`）；原因：没有建在它上面的步骤，改名可撤；新文字列在上面。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
