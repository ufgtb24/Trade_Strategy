# 合并带上主动引用；写着旧名的引用照记录认

Status: ready-for-agent
Progress: done
Claimed: 2026-12-07 parallel-tickets ticket-16 @ worktree impl/16-merge-mentions-and-old-names
Blocked by: 03, 15

## Purpose

手滑打了个已有的名字不会把两样东西悄悄并成一个；盲看标记里改不了的、改名前的旧名引用，仍然算在它现在那个特征上，并且用户看得出它写的是旧名；被并掉的名字不代认。

## Source

- spec `.scratch/feature-unification/spec.md`：第 6 节「改成已有的名字就是合并」「写着旧名的残留主动引用照改名记录认」（连同下面两小条）「名字被再用时让它看得见」；D13、D14、D17；第 13 节动作表里合并、盲看标记（改名、合并两行）、亲手标旧名、「写了{企稳}，想让它指『稳定』」各行；第 14 节「合并两个特征」一行与「别的代价」第 2 条；`FU-V2`；Testing Decisions 测试接缝第 2 项「合并带主动引用、拆回原样」；第 0 节「不为改名、合并另存记录」。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **系统不悄悄把两样东西认成同一个，也不悄悄把一样东西分成两个**。合并先预览、用户确认、可拆回；旧名残留认成现在那个特征时页面标出来。
- **合并本身不改任何名字**：被并的那个特征连同它的定义从记录里拿掉，留下的那个的定义不变，拆回时原样放回。
- **和票 03 的约定**：带主动引用的合并写成一批——删掉被并的特征，框和属性改指留下的那个，写着被并那个名字的主动引用换成留下那个的名字。票 03 照这个形状认「并进了谁」。
- **旧名残留只管不是用户此刻亲手标的那些**（比如盲看标记里的）：恰好有一个还在的特征改名前叫过这个名字就认成它；不止一个或查不到的原样显示成没接上，由用户处理，不新建特征。
- **用户此刻亲手标一个旧名时不走上面那条**：页面当场问他用改名后的特征，还是另起一个新的。防的是：想另起同名的新特征却没有路，或想用旧特征却不知道它改过名。
- 名字被再用时现名优先，只告知、不拦。
- **合并那一半不另记**（Q01，用户选「不另存」）：照票 03 完成记录里写的退路做，已删的特征叫过的名字一律不指向任何特征，写着它的残留引用显示成没接上，不新建、不代认；改名那一半照常。被并的特征没有框和属性、主动引用只在盲看标记里时，这次合并事后列不出来、拆不回，只能当场撤销（spec 第 6 节）。

## What to build

- 合并预览加一项：两边主动引用各多少处（D13）；确认后照上面约定的那一批写；可拆回，拆回后被并的特征、它的定义、各处主动引用的字原样回来。
- 改特征名时打了一个已有的名字：走合并的预览（接上票 15 里拦住的那一处）。
- `features` 页上有主动引用的特征 merge 点不了（票 10 起，`FeaturesPanel.vue` 按 `markedPlaces` 置灰、悬停 `mergeOffTip`）：带引用的合并做好后接回来，去掉这一处置灰和它的悬停。
- 写着旧名的主动引用（规则已认成现在那个特征）在页面上另有标示，悬停写明现名；能改的可以一键换成现名，入口在这个特征的组头或特征页（D14）。盲看标记里的换不了，只标示。
- 没接上的主动引用原样显示成没接上。
- 亲手标一个旧名：当场二选一——用现在那个特征（这几个字换成现名），或另起一个同名的新特征。
- 新建或改名成一个「别的特征以前叫过、且还有引用写着它」的名字时，告知有几处引用会算到它上面，不拦。
- 文字（随本票改）：`.scratch/annotation-path2/spec.md` 里说特征合并的各节、6.5 盲看·存储里「改名后照改名记录认」；`.scratch/annotation-path2/manual.md` ② 画框·意义里合并牵动主动引用的句子。

## Scope and exclusions

- 改名本身在票 15。
- 不做字面不同的说法的自动归并（「企稳」对「稳定」）。
- pattern 定义里的主动引用进合并在票 17 接上。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 把「连续阴线」改名成已有的「持续阴跌」：出合并预览，两边框、属性、主动引用各多少处对；确认后并成一个，原来写{连续阴线}的各处变成{持续阴跌}；拆回后逐字恢复，被并的特征和它的定义回来。
- 合并之后重放，名字历史列得出「连续阴线并进了持续阴跌」（票 03 的函数）。
- 「稳定」已改名「企稳」，预置一条还写着{稳定}的反馈（构造一批）：不新建「稳定」；这一处算在「企稳」上并标出写的是旧名；一键换成现名后标示没了、字是{企稳}。
- 盲看标记里写着{稳定}：记录不动，算在「企稳」上并标出，没有一键换。
- 旧名先后属于两个特征、或查不到：显示成没接上，不新建、不代认。
- 盲看标记里写着{连续阴线}，之后把「连续阴线」并进「持续阴跌」：盲看标记不动；那一处显示没接上，不新建「连续阴线」，也不认成「持续阴跌」。
- 「稳定」已改名「企稳」，在新一条反馈里亲手标{稳定}：当场出二选一；选用现在那个，字换成「企稳」；选另起，保存后多一个新的「稳定」。
- 新建一个名字是别的特征旧名、且还有引用写着它的特征：先告知几处会算到它上面；建了之后那几处算到新的那个上（现名优先）。
- 共用例句表两边照样逐处相同。
- 新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：「写的是旧名」的标示看不看得清、二选一问得清不清楚；原因：没有建在它上面的步骤，合并可拆回；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V2`：家是票 03，验过、不过；本票照 spec 第 6 节「合并那一半不另记」做（Q01）。


## 完成记录

2026-12-07 ticket-16。合回：`43f74e5af9b181e7f50aca6c9462e8f4541eab58`（分支 `impl/16-merge-mentions-and-old-names`；全量、构建、单测在最后一版 `ea6c4e0` 上；26 个文件 106 条 e2e 在审查修正前的 `0b4f5b8` 上全过，审查修正后的 `c2d1487` 上分两次整组重跑又全过，`ea6c4e0` 只补了单测和注释（细节见 `test-runs.md`）；之后只改了 `.scratch` 下的测试记录）。证据在 `evidence/16/`：截图 `merge-preview.png`（特征页改名打了已有的名字，换成合并的预览）、`merge-notice.png`（图上方的 `merge … places n undo ok`）、`old-name-sidebar.png`（侧栏「企稳」那一组：写着旧名的那一处标 `former_name`，组头下 `to current 2`）、`old-name-editor.png`（样本 note 里写着旧名的那处，原子框是虚线框）、`old-name-peek.png`（对照窗里盲看标记那一处，同样虚线框）、`former-choice.png`（样本 note 里亲手标旧名：`former_name 稳定 → 企稳 use new`，下面 `reused_name 稳定 words×1`）；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**未安排人审**：「写的是旧名」的标示看不看得清（原子框换成虚线框、侧栏那一处后面 `former_name`，见 `old-name-editor.png`、`old-name-peek.png`、`old-name-sidebar.png`）、二选一问得清不清楚（`former-choice.png` 与下面「亲手标旧名」几句悬停）；原因：没有建在它上面的步骤，合并可拆回。另有一处本票自己定、spec 没写到的，也请顺带看：亲手标一个「说不准是谁的旧名」（先后是两个特征的名字，或只被已删的特征叫过）时不问，照标，存的时候另起一个叫这个名字的新特征（见「本票自己定的」）。

**看得到的做法**
- 合并的预览（新组件 `components/MergePreview.vue`）：`features` 页 `merge` 选了目标、改名时打了另一个特征现在的名字，开的是同一块。两行：被并的那个写 `box×n · attr×m`、`marked×n`（feedback、sample 原话里亲手标了它的处数，盲看标记里的、写着旧名的也算；一处 = 一条记录），盲看标记里还有时另写 `blind_kept×n`；留下的那个前面一个 `→`，写 `box×n · attr×m`、`marked×n`。`merge`、`cancel`。
- 合并一批（D13 之后那一半）：框和属性改指留下的那个；用户自己挑的、带 lines 的反馈（不分 pattern）与带 lines 的样本里主动引用被并那个的字（现在的名字、照名字历史认到它的旧名；别的特征现在还叫着的字不换）换成留下那个的名字，note 照各行重连；删掉被并的特征，连同定义；留下那个的定义不变。盲看标记、特征定义、pattern 定义、框的 note 一个字不动。盲看标记里写着被并那个名字的，从此没接上（不新建、不认成留下的那个），拆回才接回来。
- 被并的那个在 pattern 定义里有主动引用时（眼下只有会话代写才会有），预览另写 `pattern_definition×n`，`merge` 点不了、悬停写明（合并还不换 pattern 定义里的字，并了那几处就悄悄断开；票 17 接上）。store 的 `applyMerge` 同样拦着。
- 改名时打了一个别的特征现在的名字（恰好一条）：确认块换成合并的预览，没有 `confirm`，按 Enter 不并，要点 `merge`；叫这个名字的别的特征不止一条时照旧 `name_taken`（悬停改成指到特征页去并）。
- `features` 页上有主动引用的特征 `merge` 不再置灰（票 10 那一处 `markedPlaces` 置灰与 `mergeOffTip` 去掉）。
- 撤销与拆回（D17）：图上方 `merge <被并的> → <留下的> box×n · attr×m places n undo ok`，和删除、`all to text`、改名、`to current` 同一份「最近一次」；`places n` 是原话换了字的处数。留下那个下面一行 `<被并的> → <留下的> box×n · attr×m places n unmerge`：后端从标注文件里认出的合并（按框，或按引用——这一批里原话少了被并的名字、多了留下那个的名字），刷新、换机器后照样在。拆回：被并的那个用原编号连同定义放回，框改回，原话里换掉的字换回（之后又改过的行不动）。被并的那个原来的名字已被别的特征叫着时 `undo`、`unmerge` 点不了；有面板开着没存时 `merge`、`unmerge`、`undo` 都点不了。被并的那个没有框和属性、主动引用只在盲看标记里时，那一批只剩一条删除，后端认不出，目标下面不列，只能当场在提示条上撤。
- 写着旧名的主动引用（D14）：原话编辑器、对照窗里原子的框换成虚线框（左边深色竖条照留；字底下的线照旧说有没有定义），悬停写旧名、现名和换成现名的地方；侧栏那一组里那一处的日期后面多一个 `former_name`（悬停写现名）。没接上任何特征的主动引用只有灰底、不画线，对照窗里悬停写明没接上。
- 一键换成现名（D14，新组件 `components/ToCurrentName.vue`）：`features` 页名字后面、侧栏那一组的组头下各一个 `to current n`（n 是能换的处数，一处 = 一条记录；没有能换的不出现）。点了把 feedback、sample 里写着它旧名的主动引用换成现名，一批存完，进「最近一次」，提示条 `to current <旧名们> → <现名> places n undo ok`。盲看标记里的换不了，只标示，处数写在悬停里。
- 亲手标一个旧名（原话编辑器：反馈面板、样本 note 共用）：选中的字是某个特征改名前的名字（没有特征现在叫它、名字历史恰好指向一个还在的特征）时，点 `to feature`（或 Alt+M）先不标，工具行下面出一行 `former_name <字> → <现名> use new`：`use` 把这几个字换成现名再标成它（一步撤销）；`new` 照字标上，存的时候同一批先建一个叫这个名字的新特征再存这条记录（记在草稿上；存时这几个字已经不标了、或已有特征叫这个名字就不建）。选区一变这一行收起、什么都不标。
- 名字被再用（只告知、不拦，现名优先）：起名、加属性时敲的名字，原话编辑器里选中的字，是别的特征以前叫过、眼下没人叫、还有主动引用写着它的名字时，看得见已有的下面多一行 `reused_name <字> words×n`；改名的新名字是这样的名字时，确认块多一行 `reused_name n`（它自己以前的名字不算）。建了、改成了之后那 n 处就算到这个特征上。
- 后端（`path2_web/annotation/store.py`）：还能拆回的合并（读结果的 `merges`）也收按引用认出的那种，每条多带 `texts`：同一批里原话少了被并那个名字的反馈、样本、pattern 定义的改前改后值（没有就不带）。名字历史 `survivor` 照旧。

**验收逐条**（都在临时后端加临时标注目录上；e2e 是 `e2e/feature-merge.spec.ts`）
- 「连续阴线」改名成已有的「持续阴跌」：出合并预览，被并的 `box×0 · attr×0 marked×3 blind_kept×1`、留下的 `box×1 · attr×0 marked×1`，和预置的两条反馈、一条样本、一条盲看标记、一个框逐处对得上；按 Enter 什么都不存；点 `merge` 后「连续阴线」没了，两处 {连续阴线} 成了 {持续阴跌}、note 跟着变，「持续阴跌」的记录逐字不变；刷新后从特征页 `unmerge`：四条记录逐字回到预置的样子，「连续阴线」连同定义「三根以上阴线」回来（e2e 第 1 条，截图 `merge-preview.png`、`merge-notice.png`）。
- 合并之后重放，名字历史列得出「连续阴线并进了持续阴跌」：同一条 e2e 读后端 `name_history.features` 有 `{id, former_names: ['连续阴线'], deleted: true, survivor: 持续阴跌的编号}`，`merges` 里那一条 `into` 是它、`texts` 是那两条；后端单测 `test_annotation_name_history.py` 两条（只按引用认出、按框和引用都有）。
- 「稳定」已改名「企稳」，预置写着 {稳定} 的反馈：不新建「稳定」；这一处在「企稳」那一组、标 `former_name`；点组头下的 `to current 2` 后字成了 {企稳}、标示没了（e2e 第 2 条，截图 `old-name-sidebar.png`）。
- 盲看标记里写着 {稳定}：记录逐字不变，对照窗里算在「企稳」上、虚线框、悬停写现名；`to current` 的数不算它（e2e 第 2 条，截图 `old-name-peek.png`）。
- 旧名先后属于两个特征（「震荡」）、或只被已删的特征叫过（「大阴线」）：侧栏那一组没接上（`rename` 点不了，悬停写没接上），对照窗里写没接上，存过几批之后也没新建（e2e 第 3 条）。
- 盲看标记里写着 {连续阴线}、之后把「连续阴线」并进「持续阴跌」：盲看标记逐字不变，不新建「连续阴线」，「持续阴跌」的对照窗只有 3 处（不含它）（e2e 第 1 条）；单测 `annotate.feature-merge.spec.ts` 里它认不到任何特征。
- 亲手标 {稳定}：当场出二选一；`use` 字换成「企稳」；`new` 存后多一个新的「稳定」（e2e 第 4 条，截图 `former-choice.png`）。e2e 走的是样本 note：临时后端的 W底 没有 app，annotate 下开不出反馈面板；两处是同一个原话编辑器，反馈保存时同一批先建新特征的那一段有单测（`stores.annotation.spec.ts`「亲手标旧名时选了另起:反馈保存时……」）。
- 新建一个名字是别的特征旧名、还有引用写着它的特征：选中时先告知 `reused_name 稳定 words×1`；建了之后盲看标记里的 {稳定} 算到新的上面（新「稳定」并进「企稳」的预览里它那边 `marked×2 blind_kept×1`）（e2e 第 4 条）；改名那一路的 `reused_name n` 有组件测试。
- 共用例句表两边照样逐处相同：认引用的规则没改，例句表的前端与后端测试照旧全过（全量里）。
- 新上的固定文字与悬停中英两版：见下。
- 前端构建、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的 5 个已知失败；e2e 比基线没有新增失败。没跑成的两处同票 10、11、14、15：`columns.spec.ts` 直接请求平常后端 8001 的那一条、`shift-pair-feedback.spec.ts`（写死端口 5171），都不经过本票改的代码。
- 待验证 · 检查的 D13、D14、D17 各核了一次：D13 预览的数和预置逐处对上（上面第 1 条）；D14 标示在原话编辑器、对照窗、侧栏三处都出（e2e 第 2 条），一键换在侧栏组头（e2e）和特征页（组件测试 `components.features-mentions.spec.ts`）都在；D17 合并、`to current` 进同一份「最近一次」、互相换掉（`stores.annotation.spec.ts`）。值都不用改。
- 真标注只读数一次（`read_annotations`，没有拷贝）：7 个特征、0 次合并、没有改过名的特征、没有带主动引用的 pattern 定义，本票的几样在真标注上暂时都不会出现。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：合并预览 `box×n · attr×m`（沿用）、`marked×n`、`blind_kept×n`、`pattern_definition×n`、`→`、`merge`、`cancel`；提示条 `merge <被并的> → <留下的> box×n · attr×m places n undo ok`、`to current <旧名> → <现名> places n undo ok`；特征页合并记录行 `places n`（原有 `box×n · attr×m`、`unmerge`）；`to current n`（特征页、侧栏组头）；侧栏一处的 `former_name`；原话编辑器 `former_name <字> → <现名> use new`；看得见已有的 `former_name`（种类）、`reused_name <字> words×n`；改名确认 `reused_name n`。
- `marked×n`（被并的）：`marked×n: places whose own words mark this 特征 by hand (主动引用; feedback, samples and blind marks of every pattern; ones written in an earlier name count too). After the merge those in feedback and samples change to the name of the other 特征` / `marked×n：原话里亲手标了这个特征的处数（主动引用；所有 pattern 的 feedback、sample、盲看标记；写着以前名字的也算）。合并后 feedback、sample 里的字换成另一个特征的名字`
- `marked×n`（留下的）：`marked×n: places whose own words mark this 特征 by hand (主动引用; feedback, samples and blind marks of every pattern); they stay as they are` / `marked×n：原话里亲手标了这个特征的处数（主动引用；所有 pattern 的 feedback、sample、盲看标记）；它们不变`
- `blind_kept×n`：`blind_kept×n: of these, blind marks. They cannot be changed once made, so they keep this name; after the merge they connect to no 特征 (not counted as the other one, no new 特征 made for them) until the merge is split back` / `blind_kept×n：其中盲看标记的处数。盲看标记创建后不能改，照原样留着这个名字；合并后它们不接上任何特征（不算成另一个，也不为它们另建），拆回合并才接回来`
- `pattern_definition×n`：`pattern_definition×n: pattern 定义 that mark this 特征 by hand (主动引用)` / `pattern_definition×n：亲手标了这个特征的 pattern 定义（主动引用）的条数`
- 预览的 `box×n · attr×m`：`box×n · attr×m: boxes drawn as this 特征, and boxes recording it as an attribute (all charts and patterns)` / `box×n · attr×m：画成这个特征的框数，和把它记成属性的框数（全部图、全部 pattern）`
- `merge`：`merge: the first 特征 goes into the second. Its boxes and attributes switch to the second, its 主动引用 in feedback and samples change to the name of the second, and it is removed together with its 定义; the 定义 of the second stays. Saved in one batch; undo is at the top of the chart, unmerge stays below the second on the features page` / `merge：把前一个特征并进后一个。它的框和属性改指后一个，feedback、sample 里主动引用它的字换成后一个的名字，它连同定义拿掉；后一个的定义不变。一批存完；图上方有 undo，features 页后一个的下面留着 unmerge`；从改名打开时前面多一句 `this name belongs to another 特征, so the rename is a merge. ` / `这个名字是另一个特征的，改成它就是合并。`；点不了（pattern 定义）：`merge: off for now — a pattern 定义 marks the first 特征 by hand, and merging does not yet change the words in pattern 定义 (a later change will), so that mark would quietly lose its 特征` / `merge：暂时点不了——有 pattern 定义亲手标了前一个特征，合并还不换 pattern 定义里的字，并了那一处就悄悄没接上（以后的改动会管到 pattern 定义）`；有面板开着时照共用的那句。`cancel` 照原有的 `do nothing` / `不改`。
- 改名确认 `name_taken`（改了）：`more than one other 特征 has this name; merge this one into one of them on the features page` / `叫这个名字的别的特征不止一条；到 features 页把它并进其中一条`
- 合并提示条：整行 `the last merge: the first 特征 went into the second; its boxes and attributes switched to the second, its 主动引用 in feedback and samples changed to the name of the second (blind marks kept the old name), and it was removed with its 定义` / `最近一次 merge：前一个特征并进了后一个；它的框和属性改指后一个，feedback、sample 里主动引用它的字换成了后一个的名字（盲看标记照原样留着），它连同定义拿掉了`；`box×n · attr×m` `boxes changed by the merge: as feature / as attr` / `这次 merge 改动的框：as feature / as attr`；`places n` `places n: places (feedback and samples) whose 主动引用 changed to the name of the second 特征` / `places n：主动引用的字换成后一个特征名字的处数（feedback 与 sample）`；`undo` `split back: the first 特征 returns with its 定义, the changed boxes revert, and the changed words get their old 主动引用 back (lines edited since then are left as they are)` / `拆回去：前一个特征连同定义回来，改过的框复原，换掉的字换回原来的主动引用（之后又改过的行不动）`；`undo` 点不了 `undo: off — another 特征 now has the name of the merged one; splitting back would make two 特征 with the same name` / `undo：点不了——现在已有别的特征叫被并掉的那个名字，拆回去就有两个同名的特征`；`ok` `hide; this merge can no longer be undone here (unmerge on the features page still can, when it is listed there)` / `收起；这次 merge 就不能在这里撤了（features 页列着它时，那里的 unmerge 照样能拆回）`
- 特征页合并记录行：`places n` `places n: places (feedback and samples) whose 主动引用 changed to this name in the merge` / `places n：这次 merge 里主动引用的字换成这个名字的处数（feedback 与 sample）`；`unmerge`（改了）`split back: the merged 特征 returns with its 定义, the changed boxes revert, and the 主动引用 changed in the merge get their old words back (lines edited since then are left as they are)` / `拆回去：被并掉的那个特征连同定义回来，改过的框复原，合并时换掉的主动引用换回原来的字（之后又改过的行不动）`；点不了 `unmerge: off — another 特征 now has the name of the merged one; splitting back would make two 特征 with the same name` / `unmerge：点不了——现在已有别的特征叫被并掉的那个名字，拆回去就有两个同名的特征`
- `to current n`：`to current: in n places of feedback and samples this 特征 is marked by hand under an earlier name of it (主动引用 written in an old name; they already count as this 特征). Change those words to its current name, saved in one batch (undo is at the top of the chart)[; b in blind marks cannot be changed and keep the old name]` / `to current：feedback、sample 里有 n 处亲手标这个特征时写的是它以前的名字（写着旧名的主动引用，已经算作这个特征）。把这些字换成它现在的名字，一批存完（图上方有 undo）[；盲看标记里还有 b 处，改不了，照原样留着旧名]`
- `to current` 提示条：整行 `the last to current: the 主动引用 written in earlier names of this 特征 in feedback and samples were changed to its current name (blind marks kept the old name)` / `最近一次 to current：feedback、sample 里写着这个特征以前名字的主动引用换成了它现在的名字（盲看标记照原样留着旧名）`；`places n` `places changed (feedback and samples)` / `改了的处数（feedback 与 sample）`；`undo` `put the earlier names back in those places (lines changed since then are left as they are)` / `在那几处换回原来的旧名（之后又改过的行不动）`；`ok` `hide; this to current can no longer be undone` / `收起；这次 to current 就不能再撤销了`
- 侧栏 `former_name`：`former_name: here this 特征 is marked by hand under an earlier name of it (主动引用 written in an old name); it counts as this 特征, now called <现名>. to current under the group header changes such words to the current name` / `former_name：这一处亲手标这个特征时写的是它以前的名字（写着旧名的主动引用），算作这个特征，它现在叫 <现名>。组头下的 to current 能把这些字换成现在的名字`
- 原话编辑器里写着旧名的那处（悬停里接在特征名与定义后面）：`old name: these words are an earlier name of this 特征 (<旧名>); it is now called <现名>, and they count as it. to current on its group in the feedback page, or on the features page, changes them to the current name` / `旧名：这几个字是这个特征以前的名字（<旧名>）；它现在叫 <现名>，这几个字照样算它。feedback 页它那一组、或 features 页上的 to current 能把它们换成现在的名字`
- 对照窗里那处：`old name: these words are an earlier name of a 特征 that is now called <现名>; they count as it` / `旧名：这几个字是一个特征以前的名字，它现在叫 <现名>；这几个字照样算它`；没接上的：`not connected: no 特征 has these words as its name now, and they cannot be read as an earlier name of exactly one 特征 that still exists, so they count as no 特征` / `没接上：现在没有特征叫这几个字，也认不成恰好一个还在的特征以前的名字，所以不算任何特征`（盲看标记上能点的另接原有的点了做什么）
- 二选一那一行：整行 `former_name: the words you are marking are an earlier name of a 特征 that was renamed. Choose whether they mean that 特征 (use) or a new 特征 with these words as its name (new); nothing is marked until you choose` / `former_name：你要标的字是一个改过名的特征以前的名字。选一下：说的就是那个特征（use），还是另起一个叫这几个字的新特征（new）；选之前什么都不标`；`use` `use: these words mean <现名>; they change to <现名> and are marked as it` / `use：说的就是 <现名>；这几个字换成 <现名> 并标成它`；`new` `new: keep <字> and mark it as a new 特征 with this name, made when you save[; then the n places elsewhere written <字> (now counted as <现名>) count as the new one (the current name wins)]` / `new：照写 <字>，标成一个叫这个名字的新特征，存的时候建[；之后别处写着 <字> 的 n 处（现在算 <现名>）改算新的那个（现在的名字优先）]`
- 看得见已有的 `former_name`（原话里选中字时）：`former_name: these words are an earlier name of this 特征 (it was renamed). When you mark them, choose there whether they mean this 特征 (the words change to its current name) or a new 特征 with this name. Shown so you see it; not put in` / `former_name：这几个字是这个特征以前的名字（它改过名）。标它们时会让你选：说的就是这个特征（字换成它现在的名字），还是另起一个叫这个名字的新特征。只让你看见，不插入`；（起名、加属性时）`former_name: the name you typed is an earlier name of this 特征 (it was renamed); click it to use this 特征. Using the typed name makes a new 特征 with that name` / `former_name：你敲的名字是这个特征以前的名字（它改过名）；点它就是用这个特征。用敲的名字是另起一个叫这个名字的新特征`
- `reused_name`（看得见已有的那一行、改名确认那一行同一句）：`reused_name: n places have 主动引用 written with this name, an earlier name of another 特征 (they count now as the 特征 that had it before, or as none). Once a 特征 is called this, they count as it (the current name wins). Not blocked; shown so you see it` / `reused_name：有 n 处主动引用写着这个名字，它是别的特征以前的名字（这几处现在算作以前叫它的那个特征，或不算任何特征）。一旦有特征叫这个名字，它们就算到它上面（现在的名字优先）。不拦，只让你看见`
- 去掉的：`features` 页 `merge` 置灰时的悬停（`mergeOffTip`）、旧的预览行与它的 `PREVIEW_TIP`、`APPLY_TIP`。
- 代码里新加的名字：组件 `MergePreview.vue`、`ToCurrentName.vue`；纯函数模块 `annotate/featureMerge.ts`（`mergeSides`、`mergeOps`、`mergeRecordOf`、`mergeRecords`、`unmergeBlocked`、`unmergeOps`，`MergeRecord` 从 `model.ts` 挪来）；`featureRename.ts` 导出 `renamedBody`、`swappedRecords`、`swappedPlaces`、`changedLines`、`formerWords`、`formerPlaces`、`currentNameOps`、`currentNameRecord`；`featureRecords.ts` 的 `reusedNames`，`markedPlaces` 多一个 `kinds`；`hints.ts` 的 `formerFeature`、`reuseOf`，`HintPool.history`、`HintPool.reuse`，`FeatureMark.former`、`FeatureMark.text`，看得见已有的种类 `former_name`；`FeedbackGroup.former`；`PeekSeg.link`、`PeekSeg.name`；`ToTextRecord.former`；`AnnMerge.texts`（`AnnMergeText`）；`LinesOps.fresh`、`LineDraftCore.fresh`、`FeedbackPanel.fresh`、原话编辑器的 `fresh` 属性；store 的 `lastMerge`、`undoMerge`、`toCurrentName`，`saveFeedback`、`saveSampleNote` 末尾多一个 `fresh`；后端 `_merged_texts`、`_lost_names`。store 的 `previewMerge` 删掉（只剩测试在用）。

**本票自己定的（detail）**
- D13 的写法：两边各写 `marked×n`，一处 = 一条记录（同特征页、`all to text` 的数法）；盲看标记、写着旧名的都算在里面；被并的那边盲看标记里还有时另写 `blind_kept×n`（它们从此没接上，要让用户看见）；pattern 定义不算进 `marked×n`，另写 `pattern_definition×n`。合并后的提示条与合并记录行写 `places n`（换了字的处数），和预览的 `marked×n` 分开叫。
- 被并的那个在 pattern 定义里有主动引用时不让并（审查时补的，见「审查」）：本票不换 pattern 定义里的字（票 17），并了那几处会悄悄断开，和继承方向「系统不悄悄……」相反。眼下 pattern 定义的主动引用只有会话代写才会有，真标注里一处都没有。
- 改名打已有的名字：Enter 不并（只有点 `merge`），防的正是手滑。
- D14 的写法：旧名的标示用原子的虚线框，不用字底下的线：字底下的线已经在说有没有定义（实线、虚线），原话编辑器里波浪线已归「别的股票的日期」，原子框里也没地方再画一种线；虚线框在框的上边就看得出，不靠颜色。侧栏那一处写 `former_name`（`old` 在原话编辑器的行首里已经是「写反馈那一版存下的段」）。`to current n` 在特征页名字后面和侧栏组头下都放（D14 说「组头或特征页」，两处都放，同 `rename` 两处都能点）；数按记录、没有能换的不出现；盲看标记的处数只写在悬停里。
- 亲手标旧名：只在名字历史恰好指向一个还在的特征时问；先后是两个特征的名字、或只被已删的特征叫过的名字不问、照标，存的时候另起一个新特征（别处还有引用写着它时，选中时已经列着 `reused_name`；哪儿都没写着的同样另起，单测两条）。理由：用户此刻亲手标就不走残留引用「不新建」那条（spec 第 6 节「用户此刻亲手标一个旧名时」）；说不准指谁时没有一个「改名后的特征」可以让他选，不建的话他亲手标的这处就没接上。从没被任何特征叫过的名字照票 10 的补建。
- `new` 记在草稿上，存时才建（编号在点保存那一刻和记录的编号一起取）；存时那几个字已经不标了、或已经有特征叫这个名字就不建。
- 合并的「最近一次」是单独一份 `lastMerge`，和删除、退回、改名、`to current` 互相换掉（四样只留一样），撤销时被并的名字已被占用就点不了。
- 只有定义、没有框和属性、主动引用只在盲看标记里的被并特征：照 spec 例外，只能当场撤。

**审查**（两份报告在 `evidence/16/`）
- 已修：`old` 改叫 `former_name`、悬停写现名；`reuse` 改叫 `reused_name`；合并后的处数从 `marked×n` 改成 `places n`（一名一义）；`stores/annotation.ts` 注释里的 `merged … undo` 改成 `merge … undo`；从改名打开时的悬停改用 `biJoin` 拼；`AnnMerge.texts` 定成按记录种类的联合类型；`changedLines` 与 `swappedPlaces` 的逐行比对收成一处；后端 `_merged_texts` 与 `_merged_by_mentions` 的循环收成 `_lost_names`；原话编辑器里选中字的两个派生（看得见已有的、`reused_name`）共用一个；只剩测试在用的 `previewMerge` 删掉。需求审查 (c)1：选了 `new` 的名字改由草稿带着、经属性传进编辑器（原来记在编辑器自己身上，换一份草稿不清，会让别的草稿里同样的旧名漏标）；(c)2：pattern 定义的主动引用单独数、有就不让并（见上）；(a)：反馈保存时同一批建另起特征补了单测；小问题里 e2e 注释的「波浪线」改掉。
- 没改的、各一句理由：「最近一次」靠几个变量互相清空——票 10、15 起就是这样共用的，收成一个联合类型要连带改前几票的提示条和测试，名字的扫除在票 19；`ToTextRecord` 用可选字段兼作退回、改名、换现名三种记录——同票 15 的理由；`saveFeedback`、`saveSampleNote` 各切一次序号——两行，切法跟着各自的编号分配，抽出来反而要多传参数；四个组件里「有面板开着就不做、做完丢样本 note 草稿」——每处要丢的东西和判断不同，抽成一个函数要传进动作本身；后端 `texts` 收 pattern 定义的改前改后——认合并的规则本来就把 pattern 定义算在内，票 17 换 pattern 定义里的字时直接能用，前端眼下跳过它；`FeatureRename.vue` 的 `reuse` 自己读名字历史、`mergeInto` 另写一次同名比对——前者要排除它自己以前的名字，后者要的是那个特征的编号，和现成的函数要的不同。
- 需求审查 (b)（说不准的旧名亲手标时不问、存时另起）：照「本票自己定的」第 5 条，列进上面「未安排人审」请用户顺带看。
- 要不要进词表（项目规则：新界面词先问一句、不直接改词表）：`former_name`、`reused_name`、`to current`、`pattern_definition` 四个界面标识符本票没写进 `path2_web/GLOSSARY.md`，请用户顺带说要不要进；票 19 汇总界面固定文字时也会再过一遍。

**改了的现行文字**（全文见合回后的文件）
- `.scratch/annotation-path2/spec.md`：用户故事 11；5.4 `features` 页「✎ 改名」里改成已有名字走合并预览、`reused_name n`；`merge` 一条整条改成带主动引用的合并（预览各项含 `pattern_definition×n`、一批改什么不改什么、提示条与合并记录行、拆回、点不了的几种）；`to current` 一条；1.11 原话编辑器亲手标旧名的二选一、`reused_name`、旧名的虚线框；6.5 盲看标记「改名后照改名记录认」、被并的名字从此没接上；6.13 侧栏一处的 `former_name` 与组头下 `to current n`。
- `.scratch/annotation-path2/manual.md`：② 画框 `features` 页一条、「改特征名」一条（改成已有名字就是合并、`reused_name n`）、新加「合并两个特征」一条（含 `pattern_definition×n` 时点不了）、新加「原话里写着特征旧名的」一条；② 画框·意义合并牵动主动引用的那一句。
- 代码说明随改：`path2_web/annotation/store.py` 模块说明「改名、合并与名字历史」里 merges 的两种认法与 `texts`、`read_annotations` 说明。

**改了的共享机制，核过的未开始票**：后端读结果 `merges`（多收按引用认出的、多带 `texts`）；`model.ts` 的 `AnnMerge.texts`，`MergeRecord` / `mergeRecords` 挪进 `featureMerge.ts`；`ToTextRecord.former` 与提示条 `to current`；`HintPool.history`、`HintPool.reuse`、`FeatureMark.former`、`FeatureMark.text`、种类 `former_name`；`FeedbackGroup.former`；`markedPlaces(r, kinds)`；`LinesOps.fresh`、草稿的 `fresh`、编辑器的 `fresh` 属性、`saveFeedback` / `saveSampleNote` 的 `fresh`；`PeekSeg.link` / `name`；store 的 `lastMerge`、`applyMerge`（pattern 定义有主动引用时不并）、`previewMerge` 删掉。核了 17、18、19：
- 17：要接上的有三处，在它的 What to build 加了一条（见下，已写入票 17）；会话侧求变化对合并照旧报成一项删除加逐条原话改动，没动。
- 18：特征定义里不放主动引用，旧名标示、合并都不碰特征定义的显示，没有要改的。
- 19：本票新的界面词进它的 D10 汇总；本票新写的界面文字里没有「原子」。不用改条文。

给票 17 What to build 加的一条：
- 「合并里 pattern 定义那一项（票 16 起）：被并的那个在 pattern 定义里有主动引用时，合并预览另写 `pattern_definition×n`、`merge` 点不了（`components/MergePreview.vue` 的 `PATTERN_OFF_TIP`；store 的 `applyMerge` 同样拦着；数来自 `annotate/featureMerge.ts` 的 `mergeSides(...).pattern`）。合并管到 pattern 定义后接回来：去掉这一处置灰和它的悬停，这一项改成会换的处数；`mergeOps` 的换字、`mergeRecords` 读后端 `merges[].texts` 里 `kind: 'pattern'` 的那几条（眼下前端跳过）连同拆回一起接上。`to current`（`featureRename.ts` 的 `currentNameOps`，只换反馈与样本）同样要管到 pattern 定义里写着旧名的主动引用。」

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 待决 2026-12-06（parallel-tickets，ticket-03）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（Purpose、Source、继承方向、Scope、验收、Validation）。
- 放行 2026-12-06（parallel-tickets）：Q01
- 2026-12-06（parallel-tickets，ticket-10）：What to build 加一条「`features` 页上有主动引用的特征 merge 点不了（票 10 起）……接回来」，与票 15 接回侧栏 `rename` 那一条对应。
