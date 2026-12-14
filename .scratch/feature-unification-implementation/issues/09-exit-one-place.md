# 逐处退出：`to text` 对自动匹配上的字也生效，退掉的看得出、能恢复

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-09 @ worktree impl/09-exit-one-place
Blocked by: 01, 02, 08

## Purpose

系统认错的一处、自己标错的一处都能退掉，而且退掉之后不会马上被认回去；页面上一眼分得出哪些是亲手标的、哪些是系统认上的、哪些退掉了。

## Source

- spec `.scratch/feature-unification/spec.md`：第 4 节 `to text` 一条；第 2 节「页面上三种状态看得出区别」；第 3 节（退出怎么存，票 02 已定形状）；D8；第 14 节整张表（本票合回前告知用）；第 16 节第 1、3、4、5 条；User Stories 14、21、22；第 13 节动作表「对一处自动匹配上的『放量』点 `to text`，再改它旁边的字」；`FU-V6`。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **沿用 `to text`，不另造按钮**；没标过、只是自动匹配上的字也用同一个 `to text`。
- **退掉的这一处从此不算，别处同样的字照认**；退掉的看得出、能恢复。防的是：去掉主动引用后留下的字和特征名一样，马上又被自动匹配认回去，等于没退。所以对主动引用点 `to text` 也留下一处退出。
- **退出随字移动**：改了它旁边的字之后仍然退着。
- **盲看标记创建后不能改**：盲看标记上的退出存在那段文字之外（记录上的 `note_exits`，票 02 的形状），原话（`note`、`lines`）和其余各键一个字不变；作答时点的退出也一样，创建那一刻就存进 `note_exits`（存储不收盲看标记行里的退出）。
- 不做：选一段更长的字来退（用户让撤掉的）。
- 三种状态的样子照 D8 起步：主动引用沿用今天原子的浅灰底，自动匹配沿用今天的画线，退出的另一种线型、点它能恢复成退出前的状态；文字一律黑色。
- **合回前先告知**（第 14 节是 `owned`）：见验收最后一条。

## What to build

- 原话编辑器（feedback 面板、sample 的 note、盲看作答共用）：光标挨着或落在一处主动引用或自动匹配上的字时 `to text` 可点；点了这一处变成退出，字和光标不动，记一步撤销。
- 退出的字用另一种线型标出；点它恢复成退出前的状态（原来是主动引用的恢复成主动引用，原来是自动匹配的恢复成照认）。
- 已存下的盲看标记显示处：自动匹配上的字、主动引用同样能逐处退出与恢复，记录的字不变。
- 这一行和别处共享时，退出算内容变了，存的时候照现有规矩问 `all` / `only this`。
- 页面读写存储带上退出（照票 02 定下的形状），没点过 `to text` 时写出的批次里没有新键。
- 文字（随本票改）：`.scratch/annotation-path2/manual.md` ⑤ 作答面板里怎么退、怎么恢复，并新加一段「升级次序」（两台都更新到同一版之后再点 `to text`）；`.scratch/annotation-path2/spec.md` 1.11 里退出的说明；`.scratch/feedback-atom-concept/spec.md` 第 1 节「`to text`」。

## Scope and exclusions

- `all to text` 与特征上的自动匹配开关在票 10；pattern 定义在票 17；特征定义和框的 note 的显示在票 18；侧栏分组在票 12。
- 本票合回时原子还没有特征记录：`to text` 对它们留下退出即可，补建在票 10。
- 不改 `to atom` 的名字（票 10）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 对一处自动匹配上的「放量」点 `to text`：这一处换成退出的线型、规则不再把它算成引用；别处的「放量」照认。改它旁边的字、保存、重读：这一处仍然退着。点它恢复，重读后又照认。
- 对一处主动引用点 `to text`（预置一个同名特征）：字留着、不是主动引用了，也没有被自动匹配认回去；Ctrl+Z 恢复成主动引用。
- 共享的一行上退出后保存，出 `all` / `only this`。feedback 面板与 sample 的 note 各一例。
- 已存下的盲看标记上退出一处：盲看标记的原话（`note`、`lines`）和其余各键逐字不变、只多了 `note_exits`，后端没有拒收；重读后这一处是退出。
- 没点过 `to text` 时保存出的批次里没有新键。
- 共用例句表两边照样逐处相同。
- 三种状态的截图进 `evidence/09/`（色盲配色规则见共用执行边界第 8 条）；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 合回之前停下，用问题文件把 spec 第 14 节整张表告诉用户，至少写明：本票起会往标注里写旧版读不了的东西，另一台机器要先更新到同一版；票 10 合回后的第一次保存会新增几条只有名字的特征记录（重数）；票 12 合回后侧栏换分组依据、各组收起状态不带过来；两台都升级后再改名。用户回话后才合回。这是告知与安排机器，不是审结果。
- 未安排人审：用起来顺不顺手、三种状态在你眼里分不分得开；原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V6`：家是票 02；本票在页面上验「改了旁边的字仍退着」这一项。

## 完成记录

2026-12-06 ticket-09。合回：`3b5b98a977ec88a5a58732c66a33de5ce1d9148e`（分支 `impl/09-exit-one-place`；全量测过的提交 `b406a94`，之后只改了 `.scratch` 下的测试记录与说明书一段）。证据在 `evidence/09/`：三种状态截图 `exit-three-states.png`（另有 `exit-three-states-before.png`、`exit-three-states-panel.png`）、盲看标记在对照窗里退出 `exit-blind-peek.png`、共享一行问 `all` / `only this` `exit-shared-ask.png`；第 14 节重数 `recount_section14.py` + `recount-section14.txt`；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**两台机器的更新次序（Q02 路线 A，用户 2026-12-06 选定）**
- pc：合回后把开着的标注工具关掉重开一次。页面会自己换新，后端不会；今天票 02 合回之前就开着的后端不认退出，第一次存退出会被拒。
- upc：先更新到本次合回之后的 annotation-path2，再在任何一台上点 `to text`。没更新的那台读到退出会出问题：票 02 之前的代码读不出整个标注目录、报错（更新后恢复，数据不丢）；票 02 之后、09 之前的读得出却不认识退出，退掉的字在它页面上缺着，带退出的记录存不进去，一段话写成的旧反馈在它那里重新存一次，上面的退出会被悄悄丢掉。upc 不开标注工具时它那边什么都不用做，下次开之前先更新。之后的 `all to text`（票 10）、pattern 定义里标字（票 17）同样被这一条盖住。
- 两台都更新之后再改名（票 15）。

**看得到的做法**
- 原话编辑器（feedback 面板、sample 的 note）：光标挨着或落在一处原子或画线的字（自动匹配上的特征名）上时 `to text` 可点；点了这一处变成退出：字中间一道黑横线（1.5px，和否认的日期同一种画法，字仍是黑色），不算数，也不会被自动匹配认回去，别处同样的字照认；字和光标不动，记一步撤销。原子退出存成 `{exit: 字, prior: 'atom'}`，恢复成原子；画线的字退出存成 `{exit: 字}`，恢复后照认。
- 退出随字移动：在它旁边打字、删字、Shift+Enter 拆行、合行，退出跟着走；改到退出里面的字或把它删掉，只去掉这一处退出、字照你改的。在退出上标原子，退出让位。
- 恢复：光标挨着退出时 `to text` 显示为按下（`on`），再点恢复；Ctrl+Z 也行。对照窗里盲看标记那一处直接点字退出、再点恢复。
- 存储照票 02：feedback、sample 的新写法存在行里；一段话的旧写法（没有 lines）存在 `note_exits`，不因退出改成新写法（feedback 的 `note_exits` 对去掉首尾空白后的 note，和后端存的 note 一致；sample 不去）；盲看标记只多 `note_exits`，原话和其余各键逐字不变。没点过 `to text` 的批次里没有新键。
- 共享的一行：退出、恢复都算内容变了，存时问 `all` / `only this`；旧写法的共享 issue 也比 `note_exits`，选 `all` 时别处一起写上。
- 认引用（票 01 的规则）收到的退出位置换成码位（编辑器里是 UTF-16 下标）。

**验收逐条**（都在临时后端加临时标注目录上）
- 自动匹配上的「放量」`to text`、别处照认、改旁边的字存后重读仍退着、恢复后重读照认：e2e `feedback-exit-one-place.spec.ts`「自动匹配上的字」一条。
- 主动引用（预置同名特征）`to text`：字留着、不是主动引用、没被认回去；Ctrl+Z 恢复；存下 `prior: 'atom'`：同文件「主动引用」一条。
- 共享的一行上退出后保存问 `all` / `only this`：feedback 面板一例（同文件「共享的一行」一条，`all` 两处一批改齐）。sample 的 note 做不出这一问：从反馈挑到 sample 里的整行是复制、不带共享标识（现有做法，`sample-note.spec.ts`「整行挑来是复制」一条），存的时候本来就不问；sample 这一例做的是在 note 里退出、存、重读后仍是退出（同文件最后一条）。
- 已存下的盲看标记上退出一处：原话（`note`、`lines`）和其余各键逐键比过不变、只多了 `note_exits`，后端没拒收；重读后是退出；再点恢复：同文件「盲看标记」一条。
- 没点过 `to text` 时批次里没有新键：同文件第一条。
- 共用例句表两边照样逐处相同：全量里 pytest 与 vitest 两边的例句表测试都过。
- 截图进 `evidence/09/`；新文字与悬停见下。
- 构建、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的 8 条已知失败；`shift-pair-feedback.spec.ts` 没跑成（写死端口 5171 和一份旧扫描文件，只能对着平常开着的工具跑；它测扫描图上的 Shift 连点，不经过本票改的代码）。
- 合回前告知：Q02，用户选 A。第 14 节的数在真标注只读拷贝上重数两次，和 spec 一致（9 条只有名字的特征、36 处主动引用、自动匹配 feedback 8 处 / pattern 定义 2 处 / 补建后特征定义 9 处、盲看标记 0 条）。

**新上的界面固定文字与悬停（中英两版）**
- `to text` 按钮多一个按下状态（`on`，光标挨着退出时）。悬停按光标挨着什么分四种：
  - 没挨着：`to text: with the cursor next to a 原子 or to underlined words (a 特征名 written here), make that one place plain words that do not count` / `to text：光标挨着一个原子或画着线的字（写到的特征名）时，让这一处退成普通的字、不算`
  - 挨着原子：`to text: this 原子 no longer counts here; its words stay as they are and are not picked up again by a 特征名; the same words elsewhere still count (Ctrl+Z, or to text again, brings it back)` / `to text：这个原子在这一处不算了；字不动，也不会再被特征名认回去；别处同样的字照算（Ctrl+Z 或再点 to text 恢复）`
  - 挨着画线的字：`to text: these underlined words (a 特征名) no longer count here; the words stay as they are; the same words elsewhere still count (Ctrl+Z, or to text again, brings it back)` / `to text：这几个画着线的字（特征名）在这一处不算了；字不动；别处同样的字照算（Ctrl+Z 或再点 to text 恢复）`
  - 挨着退出（按下）：`to text (on): these words were taken out here and do not count; click to bring them back as they were (a 原子 becomes a 原子 again, a 特征名 counts again)` / `to text（按下）：这几个字在这一处退出了、不算；点一下恢复成退出之前的样子（原子变回原子，特征名照算）`
- 退出的字的悬停：`taken out here: these words do not count as the 特征 here (the same words elsewhere still count). Put the cursor next to them and click to text to bring them back` / `在这一处退出了：这几个字在这里不算那个特征（别处同样的字照算）。把光标放在它旁边点 to text 恢复`
- 对照窗里盲看标记上的一处：可退的 `click: take this place out here, it stops counting (only this blind mark; its words stay as they are); click again to bring it back` / `点一下：这一处在这里退出、不算（只动这条盲看标记，它的字一个不动）；再点恢复`；已退的 `taken out here: these words do not count here. Click to bring them back` / `在这一处退出了：这几个字在这里不算。点一下恢复`
- 改了的三处：对照窗标题栏的悬停、作答面板 `places n` 的悬停、侧栏组头 `places` 的悬停，「read-only / 只读」后加 `(on a blind mark, a 原子 or underlined words can be taken out or brought back one place at a time)` / `（盲看标记上的原子、画线的字可以逐处退出、恢复）`。
- 代码里新加的名字：`to text` 按钮的 `data-on`、`data-target`（`atom` / `auto_matched` / `exit` / 空）；高亮层退出段的 `data-exit`、`data-prior`，特征名段的 `data-state`（`marked` / `auto_matched`）；对照窗原话段 `peek-body-<种类>`（`text` / `atom` / `auto_matched` / `exit`）与 `data-click`；store 动作 `setBlindExits`；纯函数模块 `annotate/exits.ts`。按钮 testid 沿用原来的 `<tid>-unmark`。

**本票自己定的（detail）**
- D8 偏离：原值「退出的另一种线型，点它能恢复成退出前的状态」。新值：线型是字中间一道黑横线；原话编辑器里恢复靠 `to text`（光标挨着退出时按下，再点恢复），不是点字本身；对照窗里直接点字。理由：编辑器里点字是放光标，点一下就恢复会和打字、移光标抢同一个动作；对照窗是只读显示，没有光标，点字不冲突。
- 退出随字移动的细则（见上「看得到的做法」第二条），光标不吸附到退出上。
- D11 照做：feedback、sample 原话的退出在行里；盲看标记、旧写法 note 上的在 `note_exits`。旧写法不因退出改成新写法。
- 盲看标记的退出入口放在对照窗：盲看标记只在那里显示。Q02 用户同意词表对照窗词条加这一句例外（spec 已由 question-Q02 改，票 14 照写）。

**限制**
1. 盲看标记能退的地方不全：只能从某个原子的对照窗进去，窗里只列含这个原子的那几行；盲看标记里一个原子都没有、或画线的字在别的行，就退不了。今天盲看标记 0 条，眼下碰不到。
2. 处数口径不一：用户自己挑的反馈里退掉的原子不再算一处；盲看标记里靠 `note_exits` 退掉的原子照旧算一处、照旧列在对照窗里（以退出的样子显示）、侧栏原子组里也照旧列着，为的是能在窗里点它恢复。
3. 旧写法里新标又退的原子恢复不回原子：在一段话的旧反馈里新标一个原子再点 `to text`，存时仍是旧写法、退出进 `note_exits`，记不下「原来是原子」，重开后恢复照画线的字认。只发生在同一次编辑里新标又退的。
4. 「作答时点的退出创建那一刻就存进 `note_exits`」本票验不了：页面上还没有盲看作答的地方。存法写成了纯函数 `blindNoteContent`（有单测），现在没有调用方。
5. 改了 `to text` 的原有做法：对原子点 `to text` 不再退回普通的字，而是留下一处退出（`feedback-atom-to-text.spec.ts` 的期望照改）。

**改了的现行文字**（新文字，节选）
- `.scratch/annotation-path2/manual.md` ⑤：「退回普通文字」改成「**逐处退出**」（原子标错了、或画线的字说的不是那个特征时，光标放在旁边点 `to text`；字中间一道黑横线，从此这一处不算，也不会被认回去，别处同样的字照算）；新加「**恢复退出的**」（Ctrl+Z，或光标挨着划线的字时 `to text` 是按下的，再点恢复；改旁边的字仍退着，改到里面只去掉这一处退出；共享时照样问 `all` / `only this`；盲看标记上的在对照窗里点）；对照窗一段加「除了盲看标记上的逐处退出都只读」（这半句原属票 14 的改写范围，跟着功能先写了）；「六」下新加「**升级次序**」一段（全文见合回后的说明书：没更新的机器会怎样、先两台都更新到同一版并重开标注工具，再点 `to text`）。
- `.scratch/annotation-path2/spec.md` 1.11：「原子退回普通文字」一条改成逐处退出（管这一处、自动匹配上的字也管；退出存在行里 `{exit}`，原来是原子的带 `prior: "atom"`；随字移动；黑横线；光标挨着退出时 `to text` 按下、再点恢复；共享照问；盲看标记的存在 `note_exits`、在对照窗里点）；对照窗一条「只读」改成「除了盲看标记上的逐处退出都只读」（原属票 14）。
- `.scratch/feedback-atom-concept/spec.md` 第 1 节：`to text` 一条照上改写；对照窗一条加同样的例外（原属票 14）。

**审查**（两份报告在 `evidence/09/`）
- 已修：悬停与注释里过期的「只读」「去掉标记」；改名（`toggleExit`、`toTextCur`、`toTextEnabled`、`SEG_TAKE_OUT_TIP`、`SEG_RESTORE_TIP`、`flat`）；同一状态只用 `auto_matched` 一个名字；去掉 `featureMarks` 没人用的 `outside` 参数；退出元素的拼法收成 `exitPart`；`copyBody` 用 `isAtomPart`；悬停写法统一成 `tipText(cond ? A : null)`；`blindNoteContent` 的说明不再写「先备着」。
- 没改的、各一句理由：`text, atoms, exits` 三样一起传（Data Clumps）——沿着原子原有的那条管道走，三个装编辑器的地方都这样传，另起一个类型要连带改原子的全部调用处，超出本票；`Span` 一个类型兼管 UTF-16 下标和码位——两种换算各只在 `exits.ts` 里一处，函数名和说明写明单位；`removeRanges` 的 `exits` 放在最后——可选参数放尾部，旧调用不用改；`atomAt` 一行转调——它是原子那边原有的名字，调用处多，留着不改；按钮 testid `<tid>-unmark` 沿用旧名——已有测试和别的票在用；e2e 里复制的辅助函数——仓库各 e2e 都是这样写。
- `review-spec` 第 (a)1、(a)2、(c)1～3 条见上「限制」和「本票自己定的」。

**改了的共享机制，核过的未开始票**：原话元素多了 `{exit}`、记录多了 `note_exits` 的前端读写（`model.ts`、`atomText.ts`、`draftLines.ts`、`exits.ts`）；`featureMarks` 带 `state`；对照窗原话段带种类、可点；`to text` 对原子改成留下退出。核了 10～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 14：继承方向「盲看标记上的引用能在窗里逐处退出、再点恢复」和验收「退出的那处不在」碰在一起时，盲看标记上退掉的那一处要是不进对照窗，就没有地方恢复。本票的做法见「限制」第 2 条，按特征翻时要在 14 里定。
- 给 12：同理，盲看标记里靠 `note_exits` 退掉的原子现在照旧进侧栏原子组；「退出的一处不进组」照做时，`annotate/exits.ts` 的 `recordMentionLines` 已把行里的退出和 `note_exits` 合在一起给出。
- 给 18：特征定义的逐处退出可用 `exits.ts` 的 `noteExitItems` / `exitSpans` 在「文字之外」和下标之间换算。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只拷到会话暂存区读（重数两次），拷贝已删；e2e 都用临时后端加临时标注目录。用来跑 e2e 的临时 playwright 配置（系统 Chrome、端口 5301）只在 worktree 里，没入库，已删。

**未安排人审：** 用起来顺不顺手、三种状态在你眼里分不分得开（浅灰底 = 你标的，画线 = 系统认上的，黑横线 = 退掉的；截图见 `evidence/09/exit-three-states.png`）；原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做。另一处也请顺手看：编辑器里恢复要把光标放到划线的字旁边再点 `to text`，不是点字本身（D8 偏离，理由见上）。

**人审**：无闸。

## Comments

- 人审行写自建议；合回前的告知出自 spec 第 14 节（`owned`）。用户 2026-12-06 批准拆分时认可。
- 2026-12-06（parallel-tickets，ticket-02）：票 02 定下存储形状后，就地改写 Inherited Direction「盲看标记创建后不能改」一条与验收「已存下的盲看标记上退出一处」一条：退出存在记录上的 `note_exits`、原话不动（原文「存在记录之外，记录本身一个字不变」与 spec 第 3 节「那段文字之外」及定下的形状不符）。
- 待决 2026-12-06（parallel-tickets，question-Q01）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（合回前告知里删去「第一次保存只在一台上做」一句）。
- 放行 2026-12-06（parallel-tickets）：Q01
- 暂停 2026-12-06（parallel-tickets，等用户）：做完、审过，停在验收最后一条的合回前告知，已写成 [Q02](../questions/Q02-merge-notice-upgrade-order.md)；代码、测试、文档、证据都已提交在 impl/09-exit-one-place（497d354），worktree 里另有一个不入库的临时 playwright 配置 path2_web_ui/playwright.tmp09.config.ts（系统 Chrome，合回前删）；恢复：用户答 Q02 选 A 后，照 Q02「修订措辞」改 spec 那一句（若调度会话未代改），把 annotation-path2 合进分支，补跑其余面板 e2e（feedback、feedback-panel-keep、feedback-stretch、feedback-cuts、feedback-deny-add、feedback-verdicts、annotate-samples、shift-pair-feedback）与全量，写完成记录（含 D8 偏离、盲看标记只在对照窗里能退、旧形状新标又退的原子恢复不回原子、盲看标记退掉的原子在对照窗处数里照算、新界面文字与悬停中英两版、对照窗两份文档改写原属票 14），合回；选 B 则继续等
- 恢复 2026-12-06（parallel-tickets）：ticket-09 继续
