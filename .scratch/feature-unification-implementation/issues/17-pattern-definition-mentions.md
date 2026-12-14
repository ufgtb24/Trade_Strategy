# pattern 定义里主动引用特征

Status: ready-for-agent
Progress: done
Claimed: 2026-12-07 parallel-tickets ticket-17 @ worktree impl/17-pattern-definition-mentions
Blocked by: 02, 06, 15, 16

## Purpose

用户在 pattern 定义里说的走势，和他画框、写反馈时标的是同一套特征；系统在定义里认错的一处同样能退掉。

## Source

- spec `.scratch/feature-unification/spec.md`：第 2 节五种文字那张表里 pattern 定义一行、「pattern 定义不挂行首」；第 3 节「新存的三样」第 3 样与「必须满足」前两条；第 4 节 `all to text` 管到 pattern 定义；第 6 节改名把 pattern 定义里主动引用的字一起换、没标的不动；User Stories 17、18；第 13 节「pattern 定义：右侧在企稳后站上新平台」「pattern 定义：大涨幅，放量」两行；「上线时同步改 · 词表」里引用词条的「pattern 定义」半句、特征名词条里的「pattern 定义」。
- 现状：pattern 定义是 pattern 页上的一段纯文字；会话在两轮之间可以代写它（票 06 已让代写保留引用）。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **现有 pattern 定义的那段纯文字一字不变、照旧留着**；带引用的那一份和它对不上时整批拒收（形状见票 02）。防的是：旧版和会话的出局核对读到的定义变了。
- **pattern 定义不挂行首**，也没有现象时段。防的是：它写在 app 之前，node 归 app，挂了就把 app 的结构倒灌进本该检验 app 的文字。
- **pattern 定义里的引用读成「这个 pattern 用到它」，不进任何次数**（会话侧已在票 04、08）。
- **改名**：pattern 定义里主动引用的字跟着换、算进改名前报的处数，没标的字不动。防的是：feedback 和 pattern 定义两条规矩，用户读自己的 pattern 定义时看到一个已经不存在的名字。
- **没在 pattern 定义里标过字时，写出的批次旧版读得出**。
- 会话对标注只读的例外不变：代写 pattern 定义仍只在两轮之间、用户同意后。

## What to build

- pattern 页的 definition 换成能标字的编辑器：选中字标成主动引用（`to feature`）、`to text`、自动匹配画线、退出的线型，和原话编辑器同一套；没有行首、没有现象时段。
- 存：纯文字那一份照旧，另存带引用的各行（票 02 的形状）；标一个还没有的说法，保存时照票 10 补建。
- 票 15 的改名、票 10 的 `all to text`、票 16 的合并都管到 pattern 定义里的主动引用，确认里各多一项处数。
- 合并里 pattern 定义那一项（票 16 起）：被并的那个在 pattern 定义里有主动引用时，合并预览另写 `pattern_definition×n`、`merge` 点不了（`components/MergePreview.vue` 的 `PATTERN_OFF_TIP`；store 的 `applyMerge` 同样拦着；数来自 `annotate/featureMerge.ts` 的 `mergeSides(...).pattern`）。合并管到 pattern 定义后接回来：去掉这一处置灰和它的悬停，这一项改成会换的处数；`mergeOps` 的换字、`mergeRecords` 读后端 `merges[].texts` 里 `kind: 'pattern'` 的那几条（眼下前端跳过）连同拆回一起接上。`to current`（`annotate/featureRename.ts` 的 `currentNameOps`，只换反馈与样本）同样要管到 pattern 定义里写着旧名的主动引用。
- 文字（随本票改）：`path2_web/GLOSSARY.md` 引用词条补上「pattern 定义」那半句；`path2/GLOSSARY.md` 特征名词条补上「pattern 定义」；`.scratch/annotation-path2/spec.md` 里说 pattern 定义怎么写、怎么存的各节；`.scratch/annotation-path2/manual.md` 新加一段「pattern 定义里怎么引用特征」。

## Scope and exclusions

- 会话代写、出局核对、比两版已在票 06，不重做；发现对不上就记下并开问题。
- 特征定义里不放主动引用（票 18 只做自动匹配的显示与退出）。
- 不改 pattern 页别的部分。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 在 pattern 定义里选中「站上新平台」标成主动引用并保存：纯文字那一份逐字不变；重读后这一处是主动引用。
- 没标过字、只改了定义的字时，保存出的批次里没有新键。
- 「大涨幅，放量」里自动匹配上的「放量」点 `to text`：这一处不算；改它旁边的字后仍退着；会话摘要（票 04）里这个 pattern 不再因这一处用到「放量」。
- 把一个在 pattern 定义里被主动引用的特征改名：确认里 pattern 定义那一项处数对，定义里那几个字换了、纯文字跟着变且两份对得上；没标的同样的字不动。
- 对一个特征 `all to text`：pattern 定义里的主动引用也退回普通的字，确认行里有这一项。
- 合并两个特征：被并那个在 pattern 定义里的主动引用换成留下那个的名字，预览里有这一项；拆回后逐字恢复。
- 用票 06 的代写脚本在临时目录里改定义的一句：别处的主动引用原样在，存储不拒收。
- pattern 定义没有行首、没有现象时段的入口。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：在 pattern 定义里标字顺不顺手；原因：纯文字那一份不变，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V6`：家是票 02（「现有 pattern 定义的纯文字一字不变」那一项在存储一级已验）；本票在页面上再过一遍。

## 完成记录

2026-12-07 ticket-17。合回：`6a99973614d9f4b7e360bddbf0bf7a45ea97ca08`（分支 `impl/17-pattern-definition-mentions`。全量、单测在最后一版 `1fcdbbe` 上跑的，构建在 `c364096` 上；`1fcdbbe` 只比它多改了一段模块说明。e2e 在审查修正前整组跑了 28 个文件 114 条：111 条过，2 条因 all to text 确认行多了 `pattern_definition 0` 失败，1 条没跑到；改了期望后这两个文件 9 条重跑全过。审查修正后碰到改动的 5 个文件 19 条又全过。之后只改了 `.scratch` 下的证据文件，细节见 `test-runs.md`）。证据在 `evidence/17/`：
- 截图：
  - `pattern-definition-page.png`：pattern 页整页，definition 是原话编辑器，两行带行号；「企稳」自动匹配画线，「站上新平台」标成主动引用，第二行是退出「放量」后又改了旁边字的样子；下面是 `+line`、`to feature`、`to text`；
  - `pattern-definition-marks.png`：definition 这一块放大；
  - `pattern-definition-rename.png`：改名确认里的 `pattern_definition 1`；
  - `pattern-definition-merge.png`：合并预览里的 `pattern_definition×1`，`merge` 点得了。
- `test-runs.md`。
- 两份审查报告：`review-standards.md`、`review-spec.md`。

**未安排人审**：在 pattern 定义里标字顺不顺手（见 `pattern-definition-page.png`、`pattern-definition-marks.png` 与下面新文字）。原因：纯文字那一份不变，界面不对只改界面。

**看得到的做法**
- pattern 页的 `definition` 换成和反馈、sample note 同一个原话编辑器：
  - 能做的：选中字 `to feature`（或 Alt+M）标成主动引用；挨着一处点 `to text` 退出，再点恢复；和特征名一字不差的字画线（自动匹配）；退出的字中间一道黑横线；Shift+Enter 或 `+line` 另起一行。
  - 没有的：行首、现象时段、node 按钮，也没有对照窗（`places`）与定位（`locate`）。提示列表不列整行。
- 存法照旧：Enter 存、焦点离开这一块存，切页签、换 pattern 之前先存；Esc 丢掉没存的改动（以前的输入框没有）。
- 存下的样子：
  - 纯文字 `definition` 由各行用换行连成，和看到的一字不差；
  - 有标或有退出时另存 `definition_lines`，只改字、没标没退时批次里没有新键；
  - 标一个还没有的说法，同一批里补建只有名字的特征（照票 10）；亲手标旧名时二选一（照票 16）。
- 首尾空白：只有字改过时才照原来的规矩去掉（开头、末尾只有空白的行不要，第一行开头、最后一行末尾的空白去掉，标记跟着挪）。只标、只退时字原样留着，纯文字逐字不变。清空就拿掉定义。
- 草稿有没存的改动时，算一个开着的面板（`openDrafts` 的第四样 `definition`）：改原话的那几样（all to text、改名、合并、to current 与它们的撤销）先等它存。
- 存下的定义被别处换了字时，草稿按存下的重开，有两种情况：
  - 草稿没改过；
  - 改过，但要存的样子和换之前存下的一样（审查时补的，见「审查」）。
- 定义里的引用不进提示列表与看得见已有的 `words×n`，也不进对照窗：那几样数的是原话里的「这一处」，是票 13、14 原有的，本票没改。它只在提示列表里算「这个 pattern 用到它」。
- 改名、`all to text`、合并、`to current` 都管到 pattern 定义里的主动引用。只换主动引用的字，纯文字跟着各行重连，没标的同样的字不动。
  - 改名确认多一项 `pattern_definition n`。`mark_first` 也能先把定义里没标的标上，pattern 定义不再算进 `fixed`。
  - `all to text` 确认行多一项 `pattern_definition n`，一个定义算一处。
  - 合并预览的 `pattern_definition×n` 不再让 `merge` 置灰，这一项是会换的处数。store 的 `applyMerge` 不再拦。合并一批换定义里的字，后端合并记录里 `kind: 'pattern'` 的原话读进前端，按引用认出的合并刷新后也能拆回、逐字恢复。
  - `to current n` 的 n 算上定义里写着旧名的主动引用，一键换成现名。
  - 各处的撤销都照原样换回。
- 定义里有回车符的 pattern 照原样留着，不进上面任何一项（后端行里的字串不收回车符）。这条规则收在 `model.ts` 的 `definitionEditable` 一处。
- 会话那一头：
  - pattern 定义里的主动引用读成「用到」，退出的一处不算，都不进次数。这些本来就是票 04、05 的行为，本票补了后端测试，e2e 第 2 条也核了。
  - 求变化（`path2_web/annotation/changes.py`）补了一处：改名时 `mark_first` 先标上纯文字定义里的字，以前会报成「定义改了」外加一项 atom_added，现在照拆成的各行比，归进改名那一项。

**验收逐条**（都在临时后端加临时标注目录上；e2e 是 `e2e/pattern-definition-mentions.spec.ts`，会话那一头用 `e2e/patternDefinitionOf.py`）
- 标「站上新平台」并保存：纯文字逐字不变，另存带引用的各行；刷新后这一处是主动引用。e2e 第 1 条。
- 只改字、没标没退：批次里那条 op 只有 `name`、`definition`，没有新键。e2e 第 3 条，组件测试也有。
- 「放量」`to text`：这一处退出、纯文字照旧；改旁边的字后仍退着。会话那一头（`feature_checks.used_features`）这个 pattern 不再因这一处用到「放量」。e2e 第 2 条，后端也有单测。
- 改名：确认里 `pattern_definition 1`；定义里那几个字换了，纯文字跟着变，两份对得上；没标的同样的字不动。e2e 第 4 条。
- `all to text`：定义里的主动引用退回普通的字，确认行里有 `pattern_definition` 一项。e2e 第 5 条。
- 合并：预览有这一项、点得了；定义里的字换成留下那个的名字；刷新后 `unmerge` 逐字恢复。e2e 第 6 条。
- 票 06 的代写脚本（annotation-round 的 `write_definition.py`）在临时目录里改掉一句：别处的主动引用原样在，存储不拒收，页面照样显示。e2e 第 7 条。
- 没有行首、没有现象时段的入口。组件测试与 e2e 第 1 条都断言了这两个元素数为 0。
- 词条与文档照定稿改了，见「改了的现行文字」。新文字见下。
- 构建、单测、e2e、全量、研究目录自查：见 `test-runs.md`。
  - 全量只剩登记过的 5 个已知失败，e2e 比基线没有新增失败。
  - 没跑成的两处同票 10、11、14～16，都不经过本票改的代码：`columns.spec.ts` 直接请求平常后端 8001 的那一条、`shift-pair-feedback.spec.ts`（写死端口 5171）。
  - 改动文件里 `docs/research` 只命中 `.scratch/annotation-path2/spec.md` 原有的研究出处，本票没有新增。
- `FU-V6` 在页面上又过了一遍：只标、只退时纯文字逐字不变（e2e 第 1、2 条）；只改字时没有新键（e2e 第 3 条）。
- 真标注只读数了一次（`read_annotations`，没有拷贝）：
  - 1 个 pattern（new_step），定义两行、191 个字，没有回车符，没有 `definition_lines`；
  - 有两个特征的名字出现在定义的字里（按名字在字里出现粗数，认法以票 01 为准），升级后打开 pattern 页这两处会画线；
  - 不点不改就什么都不写。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：
  - 改名确认 `pattern_definition n`；
  - `all to text` 确认行 `pattern_definition n`；
  - 合并预览的 `pattern_definition×n` 沿用，不再置灰；
  - definition 编辑器的 `to feature`、`to text`、`+line` 沿用原话编辑器的那几个，没有新加。
- 改名确认 `pattern_definition n`：`pattern_definition: 主动引用 of this 特征 in pattern 定义 (every pattern) whose words change to the new name, and the plain text of the 定义 with them; each 引用 counts once` / `pattern_definition：pattern 定义（不分 pattern）里会换成新名字的主动引用处数，定义的纯文字跟着变；一处引用算一处`
- `all to text` 确认行 `pattern_definition n`：`pattern 定义 with a 主动引用 of this 特征 (every pattern; one 定义 counts once); the plain text of the 定义 stays as it is` / `主动引用了这个特征的 pattern 定义数（不分 pattern，一个定义算一处）；定义的纯文字不变`
- 合并预览 `pattern_definition×n`（改了）：`pattern_definition×n: pattern 定义 that mark this 特征 by hand (主动引用). After the merge those words change to the name of the other 特征, and the plain text of the 定义 with them` / `pattern_definition×n：亲手标了这个特征的 pattern 定义（主动引用）的条数。合并后那几处的字换成另一个特征的名字，定义的纯文字跟着变`
- 开着的面板（点不了时悬停里的一样）：`the changes not saved in the pattern 定义` / `pattern 定义里没存的改动`。整句照共用的 `save or close first: … (its draft was taken from the words saved when it opened; changing them now would not match it)` / `先存或关掉：…（它的草稿是按打开时存下的原话取的，这时改了原话就和它对不上）`。
- 改了说法、加上「pattern 定义」的悬停：
  - 改名确认 `fixed`：`fixed: of the unmarked, those that cannot be marked here (blind marks, 定义 of other 特征, box notes, old feedback without lines); their words stay as they are` / `fixed：unmarked 里在这里标不了的处数（盲看标记、别的特征的定义、框的 note、没分行的旧 feedback）；字照原样留着`
  - 改名确认 `mark_first`：`mark_first: before renaming, mark these unmarked places in feedback, samples and pattern 定义 as 主动引用 of this 特征, so they change to the new name too (same batch)` / `mark_first：改名前先把 feedback、sample、pattern 定义里这几处没标的字标成这个特征的主动引用，让它们也跟着换成新名字（同一批）`
  - 特征页 ✎：`rename this 特征: its boxes, attributes and the 主动引用 of it in feedback, samples and pattern 定义 change together; shows the counts first and asks; can be undone` / `给这个特征改名：它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字一起换；先报处数再确认；可撤`
  - 侧栏组头 `rename`：`rename: rename this 特征 (same as ✎ on the features page): its boxes, attributes and the 主动引用 of it in feedback, samples and pattern 定义 change together; shows the counts first and asks; can be undone` / `rename：给这个特征改名（同 features 页的 ✎）：它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字一起换；先报处数再确认；可撤`
  - 侧栏组头 `all to text`：`all to text: turn every 主动引用 of this 特征 back into plain words (feedback of every pattern, sample notes, pattern 定义); the words stay as they are. Blind marks cannot be changed and keep them. Also turns off the 自动匹配 of its 特征, so the words left do not count again by themselves. Shows the counts first and asks; the last one can be undone` / `all to text：把这个特征的主动引用在所有地方（所有 pattern 的 feedback、sample 的 note、pattern 定义）一起退回普通文字，字不动；盲看标记改不了，照原样留着。同时关掉它那个特征的自动匹配，留下的字不会再被自己认回去。先列出各处的数、问一下；最近这一次可以撤销`
  - 合并预览 `merge`：`merge: the first 特征 goes into the second. Its boxes and attributes switch to the second, its 主动引用 in feedback, samples and pattern 定义 change to the name of the second, and it is removed together with its 定义; the 定义 of the second stays. Saved in one batch; undo is at the top of the chart, unmerge stays below the second on the features page` / `merge：把前一个特征并进后一个。它的框和属性改指后一个，feedback、sample、pattern 定义里主动引用它的字换成后一个的名字，它连同定义拿掉；后一个的定义不变。一批存完；图上方有 undo，features 页后一个的下面留着 unmerge`（从改名打开时前面那句照旧）
  - `to current n`：`to current: in n places of feedback, samples and pattern 定义 this 特征 is marked by hand under an earlier name of it (主动引用 written in an old name; they already count as this 特征). Change those words to its current name, saved in one batch (undo is at the top of the chart)[; b in blind marks cannot be changed and keep the old name]` / `to current：feedback、sample、pattern 定义里有 n 处亲手标这个特征时写的是它以前的名字（写着旧名的主动引用，已经算作这个特征）。把这些字换成它现在的名字，一批存完（图上方有 undo）[；盲看标记里还有 b 处，改不了，照原样留着旧名]`
  - 提示条 rename：整行 `the last rename: this 特征 got a new name, and its 主动引用 in feedback, samples and pattern 定义 changed with it (blind marks kept the old name)` / `最近一次 rename：这个特征改了名，feedback、sample、pattern 定义里主动引用它的字一起换了（盲看标记照原样留着旧名）`；`places n` `places whose words were changed (feedback, samples and pattern 定义; each 引用 counts once)` / `换了字的处数（feedback、sample 与 pattern 定义；一处引用算一处）`
  - 提示条 to text：`places n` `places changed (feedback, samples and pattern 定义)` / `改了的处数（feedback、sample 与 pattern 定义）`
  - 提示条 to current：整行 `the last to current: the 主动引用 written in earlier names of this 特征 in feedback, samples and pattern 定义 were changed to its current name (blind marks kept the old name)` / `最近一次 to current：feedback、sample、pattern 定义里写着这个特征以前名字的主动引用换成了它现在的名字（盲看标记照原样留着旧名）`；`places n` `places changed (feedback, samples and pattern 定义)` / `改了的处数（feedback、sample 与 pattern 定义）`
  - 提示条 merge：整行 `the last merge: the first 特征 went into the second; its boxes and attributes switched to the second, its 主动引用 in feedback, samples and pattern 定义 changed to the name of the second (blind marks kept the old name), and it was removed with its 定义` / `最近一次 merge：前一个特征并进了后一个；它的框和属性改指后一个，feedback、sample、pattern 定义里主动引用它的字换成了后一个的名字（盲看标记照原样留着），它连同定义拿掉了`；`places n` `places n: places (feedback, samples and pattern 定义) whose 主动引用 changed to the name of the second 特征` / `places n：主动引用的字换成后一个特征名字的处数（feedback、sample 与 pattern 定义）`
  - 特征页合并记录行 `places n`：`places n: places (feedback, samples and pattern 定义) whose 主动引用 changed to this name in the merge` / `places n：这次 merge 里主动引用的字换成这个名字的处数（feedback、sample 与 pattern 定义）`
- definition 这一块的悬停没改：`one sentence: what this pattern should catch; grading follows this sentence` / `一句话：这个 pattern 该抓住什么；定级照这句来`。它从文本框挪到装编辑器的那一块上。
- 去掉的：合并预览 `merge` 因 pattern 定义点不了时的悬停（`PATTERN_OFF_TIP`）。
- testid：`pattern-definition` 现在是装编辑器的那一块。各行的文本区是 `pattern-definition-note`，工具行、画线、原子用原话编辑器的那套前缀 `pattern-definition-*`。新加的确认项是 `rename-pattern-definition`、`feedback-to-text-pattern`。

**本票自己定的（detail）**
- definition 编辑器不给对照窗与定位（`places`、`locate`），提示列表不列整行。整行带着共享标识与出处，定义里放不下；定义只有一份，用不着对照。
- 保存时机沿用原来的输入框（Enter、焦点离开、切页签与换 pattern 前先存），只多了 Esc 丢掉没存的改动、块里换行不算离开。
- 只有字改过时才去掉首尾空白。只标、只退时字原样留着，保证纯文字逐字不变。
- 说明书删了一句过时的话「原话里亲手标过的特征眼下还并不了」（票 16 之后已经并得了）。另外改了票 15、16、09 写过的几句，加上了 pattern 定义：特征名词表行、合并、升级次序。
- 局限：只在 pattern 定义里被引用、反馈里没有的特征，侧栏没有它那一组，所以没有 `all to text` 的入口。定义里可以逐处 `to text`，特征页的改名、合并、`to current` 照常管到。

**审查**（两份报告在 `evidence/17/`）
- Spec 轴：
  - 查出一个真 bug：草稿只多敲了首尾空白（Enter 时没写）时，`openDrafts` 不挡改名、合并；存下的定义换了字，草稿却不重开，下次离开会把旧字写回去。已修，见「看得到的做法」里「存下的定义被别处换了字时，草稿按存下的重开」那一条。补了单测，撤掉修正时这条失败。
  - 说明书把 `to current` 说成也有确认行，已改。
  - 两条范围提醒（`changes.py`、说明书顺带改的几句）判为必要连带，没动。
- Standards 轴：
  - 已改：4 处注释随五类、`openDrafts` 四样更新；「定义里有回车符的不改」收成 `definitionEditable` 一处。
  - 坏味道没改，各有理由：
    - lineOps 与 `lineDraft.ts` 重复：抽出来要动反馈草稿那条已有的路，`bandCut.ts` 也是自己一套；
    - 两个面板的按键处理相似：Esc 的含义不同；
    - 悬停散在 6 个组件：每句写死中英两版，收成片段会牵制措辞；
    - 同一个桶三个名字：各有出处，`patterns` 是编号列表，`pattern_definition` 是界面键与引用种类，`pattern` 是后端记录种类。

**改了的现行文字**（全文见合回后的文件）
- `path2_web/GLOSSARY.md` 引用词条：补上 pattern 定义那半句。
- `path2/GLOSSARY.md` 特征名词条：补上 pattern 定义。
- 两份词表都照 spec「上线时同步改」的定稿，词头数不变。
- `.scratch/annotation-path2/spec.md`：
  - 5.6 pattern 页 `definition` 那一条重写（编辑器、存法、没有行首与现象时段）；
  - 5.4 改名、合并、to current 加上 pattern 定义；
  - 6.13 侧栏 all to text 加上 pattern 定义。
- `.scratch/annotation-path2/manual.md`：
  - ③ 归组新加「pattern 定义里怎么引用特征」一段；
  - 改名、合并、to current、侧栏 all to text 的说法加上 pattern 定义；
  - 升级次序加上「第一次在定义里标字之前」；
  - 词表行特征名改了；
  - 删掉过时的那句。

**改了的共享机制，核过的未开始票**
- `annotate/model.ts` 新增 `patternLines`、`withDefinitionLines`、`patternValue`、`definitionEditable`。
- `annotate/atomToText.ts`：
  - `EditableKind` 多 `'pattern'`，`ToTextPlace.kind`、`Touched.kind` 随之；
  - `AtomPlaces.patterns`；
  - `editableRecords` 收 pattern 定义，`recordWriteOps` 多一支 pattern。
  - 改名、合并、to current 与各自的撤销都走这几个，所以一起管到。
- `annotate/featureRename.ts`：`RenameCounts.pattern_definition`；pattern 定义能 mark_first、不进 `fixed`；`formerPlaces` 算上定义；`mentionKindOf`。
- `annotate/featureMerge.ts`：`mergeRecords` 读 `kind: 'pattern'` 的原话。
- 新模块：`annotate/patternDefinition.ts`（`definitionDraft`、`definitionToSave`、`sameDefinition`）、`stores/patternDefinition.ts`。
- store：`setPatternDefinition` 换成 `savePatternDefinition(name, lines, fresh)`；`applyMerge` 不再因 pattern 定义拦。
- `stores/openDrafts.ts`：`OpenDraft` 多 `'definition'`。
- 后端 `changes.py`：`renamed_old`。
- 推翻的先前结论：
  - 票 16 的「被并的那个在 pattern 定义里有主动引用时不让并」；
  - 票 15 的「pattern 定义算 fixed」；
  - 票 10 all to text 确认行的「四类」，现在是五类。
- 核了 18、19：
  - 票 18 做特征定义的只读显示，不用上面这些。它验收里「定义的编辑框里不画线、没有 `to text`」只指特征定义的编辑框，在它的 Comments 加了一句注明，免得和 pattern 页现在能画线的 definition 混了。
  - 票 19 要核「pattern 定义里怎么引用」在说明书哪一节：在 ③ 归组那一段。`FU-V6` 的页面复核在本记录上面。条文都不用改。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`。本票没有量任何特征和后续涨跌的关系，没有可登记的。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 2026-12-07（parallel-tickets，ticket-16）：What to build 加一条「合并里 pattern 定义那一项（票 16 起）……接回来」，与票 16 接回票 10 的 merge 置灰那一条对应。
