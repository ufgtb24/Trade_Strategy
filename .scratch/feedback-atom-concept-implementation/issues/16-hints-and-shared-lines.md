# 提示列表、整行挑选与共享的一行

Status: ready-for-agent
Progress: done
Claimed: 2026-11-30 parallel-tickets ticket-16 @ worktree impl/16-hints-and-shared-lines
Blocked by: 15

## Purpose

第一次标过的说法以后不必记住原字也挑得到，常说的话不用重打；同一句话在几处共享，想说准时一处改、各处一起改。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 1 节「提示」全部（弹出时机、列什么怎么排、筛、选、悬停只显示信息，用户 2026-11-22 定）、「按键」里提示弹着时 Enter 挑提示与 Esc 先关提示；第 4 节「原子」（不绑 node、跨 pattern、原子库单独一本）、「整行挑选在反馈之间是共享」「挑来时」「分组键只用原子」；第 5 节共享标识；「agent 默认」D1、D5、D10、D12（`owned`）、D13、D14、D17；Testing Decisions 第 6 条提示与整行挑选各项。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)、[票 06 起名](../../feedback-atom-concept/issues/06-naming.md)。

## Inherited Direction

- 共用执行边界全部。
- **提示的弹出时机、列什么、怎么排、怎么筛、怎么选**照第 1 节「提示」（你 2026-11-22 定）。防的是：只能靠打出原字去找原子时，换了说法的旧原子找不到，同一件事又被写成新的一句。
- **悬停只显示信息，点它就是选它，不跳去别的页面。** 防的是：从提示跳到另一只股票，写到一半的草稿丢失。
- **点特征只插入它名字的纯文字**（D13），不新增原话元素种类。防的是：两本之间造出同义词。
- **原子库不另存**（D12，`owned`）：库是全部记录里出现过的原子去重、跨 pattern；不做页面上的合并与改字。要改先问你。
- **整行挑选在反馈之间是共享**，改字时的 `all` / `only this` 照第 4 节「整行挑选在反馈之间是共享」。防的是：想把同一句说准时要逐处改，漏改的几处还按旧说法被读。
- **挑来时行首不跟过来、别的股票的日期标出**，照第 4 节「挑来时」。防的是：会话把别处的日期当成这一处的位置，还误报切法分歧。
- 正样本、盲看里挑整行是复制、不共享（D14）；本票把挑选做成可配，18 装进正样本时用复制。

## What to build

- 提示列表：弹出、列项与排序、就地筛、点选与键盘选、悬停信息；Esc 先关提示接进 07 的逐层机制。
- 整行挑选、共享的一行、`all` / `only this`、别的股票日期的标出、来源记录。

## Scope and exclusions

- 不做侧栏分组（17）；不装进正样本面板（18）。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：挂上 node、话还空着时弹出这个 node 用过的原子并按处数排；敲字就地筛；点、或 ↑↓ + Enter 插入；提示弹着时 Enter 挑提示、不存；Esc 先关提示；悬停显示处数和一处股票日期，点它是选、不跳页；点特征插入它的名字。
- e2e：从另一只股票挑一整行，行首取这一处 app 当版的段；话里别的股票的日期被标出；改字时出 `all` / `only this`，选 `all` 各处一批改齐，选 `only this` 这一处另立新的共享行；内容没变不问；只有一处不问。
- 排序与筛选的纯函数有单测（含 D1 同档并列时的次序）。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.13「issue」改成行一级的共享、1.11 里共享的一行的部分；说明书「反馈」一节整行挑选的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5）列进完成记录给你过目；交付说明里告诉你 issue 的意思从「整段 note + nodes」变成「共享的一行原话，行首是各处自己的」（spec 第 14 节）。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：提示列表好不好用、排得对不对胃口；原因：存下的东西不随它变，用起来不顺只改列表；23 那张表你会逐行看到换过去的结果`

## Validation responsibility

- `AF-A1`、`AF-A2`：本票是家（提示与整行挑选是复用的前提），不收口，状态保持未验证。
  - 前置：照两条的「验之前」，其余全部。
  - 验得了靠：本票提示与整行挑选的 e2e；19 摘要按原子分组一节给出各原子用过几处。
  - 怎么判：照 AF-A1、AF-A2「怎么判」（计数只作观察或问你的时机，不作放开或砍掉功能的闸）。谁验：上线后每轮定格时由轮次会话记一笔。

## 完成记录

- **日期**：2026-11-30。合并提交 f37513c0（`--no-ff` 合回 `impl/16-hints-and-shared-lines` 尖 43162330；最后一处生产代码改动在 96169b95，之后只加证据文字）。调度分支从认领到合回没有前进，没有合进来的改动。
- **做法**：提示列表与整行挑选都在原话编辑器（票 15 的 `LinesEditor`）里做，插入经编辑器自己改字（进撤销栈、行编号跟得上）；候选与排序、保存时共享怎么带，各是一个纯函数模块，面板与 store 只负责接线和写盘。原子库不另存（D12）：每次从全部记录现算。
- **做了什么**（`path2_web_ui/`）：
  - `src/annotate/hints.ts`（新）：候选池（原子按字去重、一条记录用几次算一处、各处记着用到它的行挂的 node；特征按原话里写了名字算处；整行按共享认）、正在打的那一段的取法、话还空着时的列表（`nodeHints`）、敲字时的列表（`typedHints`）、筛中段、特征释义取头一行、日期认法与「别的股票的日期」。
  - `src/annotate/sharedLines.ts`（新）：保存时各行带不带共享标识、同一批改别处的哪几行、要不要先问 `all` / `only this`（`planLineShares`）。
  - `src/annotate/draftLines.ts`：草稿行多一个可选的 `pick`（挑来的那一条）；挑来的行要存成新形状；存回时按保存安排带 issue 与 `from`。`src/annotate/editHistory.ts`：撤销快照带 `pick`。`src/annotate/model.ts`：`idSeq` 挪到这里。
  - `src/stores/feedback.ts`：`pickLine`（字与原子换成那一行的，行首照那一行的 node 名在这一处当前拓扑里现取段）、提示候选与别的股票日期给面板、保存时接 `planLineShares`、要问时出 `shared by N places` 与 `all | only this`。`src/stores/annotation.ts`：`saveFeedback` 多一个 `lineShares`，同一批只换别处那一行的原话与 issue（note 照 lines 重算、行首不动）；撤销删除时写回的共享行照别处现在的原话。
  - `src/components/LinesEditor.vue`：提示列表（弹出、筛、加粗、↑↓ / Enter / 点选、悬停信息、放不下时开在上面）、Esc 接逐层退、组字中不弹；别的股票日期画波浪线、行下 `dates from SYM 日期…`；面板关旧开新时列表收起、上一处的「Esc 收起过」作废。`src/components/FeedbackPanel.vue`：接上，提示弹着时 Enter 交给编辑器挑提示。
- **几处读法**（照 spec 原文定的，写明给你知道）：
  - **行首**：票面方向写「挑来时行首不跟过来」，spec 第 4 节「挑来时」原文是「行首起止不复制，取这一处 app 当版的」，验收项是「行首取这一处 app 当版的段」。照后两者做：挑来的一行带着那一行挂的 node 名，段在这一处当前拓扑里现取；这一处拓扑里没有的 node 不挂，这一行已挂的留着；现象时段不跟过来。
  - **只在同一个 pattern 里共享**：依据决定票 03 Answer 第 1 条「整行挑来照今天的 issue 共享」——今天的 issue 按 pattern 分（侧栏按 pattern 分组），所以别的 pattern 的整行挑来只复制、悬停写明 copied。保存时找别处仍不分 pattern（后端按 issue 值校验，漏一处整批被拒）。
  - **挑另一整行不问就离开原共享**：同一条依据——今天旧形状的 issue「打开一处再挑另一条，就改指过去」，不问。挑另一整行是明说换成那一句，不是改原来那一句的字。
- **验收**：
  - e2e `e2e/feedback-hints.spec.ts`（临时后端加临时标注目录，4 例）：挂上 node、话还空着弹出这个 node 用过的原子并按处数排；敲字就地筛、筛中段加粗；点、或 ↓ + Enter 插入；提示弹着时 Enter 挑提示、不存；Esc 先关提示、面板还开着；悬停显示处数和最近一处的股票与日期，点它是选、不换股票不跳页；点特征插入它的名字。从 AAPL 挑一整行到 CRNC：行首取 CRNC 当版的段，话里 AAPL 的日期标出、行下 `dates from AAPL`；头一回共享两处同一批带上新 issue；改字出 `all` / `only this`，`only this` 这一处另立、AAPL 那处不动；共享的一行改字选 `all`，三处一批改齐、各处行首不动；内容没变不问；只有一处不问。组字（CDP 模拟）中不弹、上屏后才按上屏的字筛。全过。
  - 排序与筛选的纯函数单测：`tests/annotate.hints.spec.ts`，含 D1 同档同处数时最近用过的在前。全过。
  - 前端单测全过（vitest 152 个文件全过，随 96169b95 上的全量跑）；e2e 比基线没有新增失败：基线（07ba93f7）9 个现有 spec 35 例 33 过、2 例偶发失败（`feedback.spec.ts:640` 光标形状、`:1516` 旧形状 issue 复用，单独重跑失败点不同）；改后（96169b95）同 9 个 spec 加新 spec 共 39 例全过。全量 `run_suite.py run` 在 96169b95 上 `final: known=3 ok=206`（2404 例全跑完），只剩清单里登记的已知失败。改动文件新加的行里 grep `docs/research`：代码、测试、文档里没有。明细见 `evidence/16/test-runs.md`。
  - 代码审查：两份报告与处理见 `evidence/16/review-standards.md`、`evidence/16/review-spec.md`。改了：排序照你定的次序（档 → 处数 → 最近），去掉自加的「开头对上的排前」；有原子的行也列整行；整行只在同一个 pattern 里共享；悬停改虚线框；模块说明与命名整理。没改的坏味道与理由写在报告的「处理」节。审查之后又补了两处（96169b95）：面板关旧开新时上一处的「Esc 收起过」会漏到新的一处（新的一处挂上 node 后列表不弹）；名字就是正在打的那一段的特征不列（挑了字不变，白吃一下 Enter）。
- **新上的固定文字与悬停**（D5，给你过目；原文照抄）：
  - 列表每条左边的种类标记：`atom` / `feature` / `line`，右边是处数。
  - 原子悬停：`atom: one thing, put in as a whole` 换行 `used at N places; latest SYM 日期`（一处时 `place`，一段时 `起 – 止`）。
  - 整行悬停：能共享的 `line: the whole line, shared with the places using it (each place keeps its own head)`；只能复制的 `line: the whole line, copied here (written in a pos sample, a blind review or another pattern: not shared)`；各自换行附 `used at N places; latest SYM 日期`。
  - 特征悬停：`feature: <释义头一行>`（没有释义时 `no definition yet`）换行 `click to put its name here`。
  - 话里别的股票的日期：波浪下划线；行下一行 `dates from` + 股票 + 那几个日期（日期是原话里的字，浅灰底正常字体）。悬停：`this line was picked from SYM: these dates are that chart's, not this place's. Change them here; if the line is shared with other places, save with only this`。
  - 改了共享的一行时面板底部照旧是 `shared by N places` 与 `all` / `only this`；`shared by` 的悬停：`line k: n places; …, this one included; you changed the words of a line other places share`；`all` 的悬停：`change the shared line at every place using it to the words written here; each place keeps its own line head`；`only this` 的悬停：`save the changed line only here, as a line of its own; the other places keep theirs`。
  - 票 07 留下的 `Esc: close the hint list` 现在看得到了。
- **默认值**（`detail`，待验证）：整行最多列 3 条、整张列表最多 8 条；正在打的那一段 = 光标往回到上一个标点、空白、原子末尾或行首；筛 = 一字不差地含着（英文不分大小写）；只有一个原子的行不当整行列（和原子重复）；名字就是正在打的那一段的特征不列；Esc 收起后这一段打完前不再弹；列表在下面放不下时开在上面；日期认 `MM-DD`、`YYYY-MM-DD`、`M月D日` 几种写法，只标和挑来那一处原话里写法一样的；特征处数按原话里出现名字算。
- 未安排人审：整行只在同一个 pattern 里共享（别的 pattern 挑来是复制）；原因：照决定票 03「照今天的 issue」推的，存下的是 issue 带不带，你在侧栏或 23 的表里看到共享组时就会发现，改的话只动挑选时那一个判断、已存的记录照旧有效
- 未安排人审：共享的一行被挑另一整行换掉时不问、直接改连挑来的那条；原因：照旧形状 issue「挑另一条就改指过去」的先例，影响的是这一处一行的 issue，第一次这样用时面板上就看得到它离开原共享
- 未安排人审：挑来的整行带着那一行的 node 名（段照这一处现取）；原因：照 spec「行首起止不复制」的读法，挂错了的 node 你在面板上点掉就是，存之前看得到
- 未安排人审：一次保存只问一次 `all` / `only this`，管这次全部改了的共享行；原因：照旧形状 issue 的问法，一次改几行共享行的情况少，你第一次碰到时面板底部写 `shared by N places`，悬停按行写 `line k: n places`
- **交付说明**：
  - issue 的意思从「整段 note + nodes」变成「共享的一行原话，行首是各处自己的」（spec 第 14 节）：现在挑来一整行、存下时那一行与挑来的那一处同带一个 issue，改字时问 `all` / `only this`；旧形状一整段的 issue 照旧能挑、能存（标准化前）。
  - D11（`owned`）多一种情况：在旧形状反馈里挑来一整行，和挂行首、标原子一样，这条反馈存成一行一行的新形状（共享标识只存得在行上），面板照样写 `issue leaving` 与 `dropped`。
- **上线时同步改**（分给本票的条目，新文字原样列出；旧 spec 是 `.scratch/annotation-path2/spec.md`）：
  - 1.11「评什么」原子那条里「（挑法另做）」改成「（打字时弹出的提示里挑，见「怎么点」）」；新加一条：「写过的一整行可以挑过来（11-22 定，`.scratch/feedback-atom-concept/spec.md` 第 4 节）：挑来的一行原话（连同里面的原子）和那几处共享，行首各处各管各的——挑来时行首照这一处 app 当版的段现取，不拷那一处的；话里带着别的股票的日期会标出来，提醒你改（要改就是 `only this`）；会记下这一行是从哪一处挑来的。改共享的一行时，这一行还有别处在用、字又改了，面板二选一：`all`（各处一起改，把同一句说得更准）或 `only this`（只改这一处，另立一行）；字没改、或只有这一处时不问；」
  - 1.11「评多大」后半句：「同一个毛病出现在好几处时，写一次、在别处复用：一行一行写的，把写过的那一整行挑过来，这几处共享这一行（issue 现在是共享的一行原话，行首各处各管各的，6.13）；旧反馈照旧共享整段 note 与点出的 node，原来共享的一处挂上行首、标上原子或挑来整行时离开那个旧 issue（等于 `only this`）。」
  - 1.11「怎么点」在「Ctrl+Z 撤回（撤销只撤原话，不撤行首）。」后加：「在一行里打字时弹出提示（挂上 node、话还空着时也弹，列这个 node 用过的原子）：先是写过的整行，再是原子和特征，接着打字就地收窄；↑↓ 移、Enter 或点一下挑——原子插成原子、特征只插入它的名字、整行换成那一行并和那几处共享；悬停只写用过几处和其中一处的股票日期（特征写释义），点它就是挑，不跳去别处。提示弹着时 Enter 是挑提示、不存，Esc 先收起提示。」
  - 6.13「issue」整条换成：「**issue**（11-22 改成行一级的共享，`.scratch/feedback-atom-concept/spec.md` 第 4、5 节）：一个 issue 是同一个 pattern 里几处反馈（不同股票、不同日期范围）共享的一行原话（连同里面的原子），行首各处各管各的。存法：每处在自己的那一行上带同一个 `issue` 值（行上的共享标识，非空字符串，只有 `picked` 的反馈能带；正样本、盲看里挑整行是复制，只记 `from`；没带的一行自成一个只有一处的 issue）。保存时校验：本批动到的反馈的行上带 `issue` 时，改完后带同一个值的各行原话连同原子必须相同，否则整批拒收（原因码 `issue_diverged`）；所以「各处一起改」是在一批里把各处那一行一起写，行首、现象时段、`from` 不属于共享内容。旧形状的 issue（顶层 `issue`：几处共享同一份 `pattern` + `note` + `nodes`，各处只有股票和日期范围不同）照旧存、照旧读、照旧校验：带同一个值的各处 `pattern`、`note`、`nodes`（不论顺序）必须相同，`answer`、`dag` 不属于 issue 内容，各处不同、带不带 `answer` 混着都不算分歧；行上的和顶层的各比各的。」
  - 6.13 面板一条里 `issues` 的说明改成：「（当前 pattern 已有的旧形状 issue，有可挑的才出这一行；草稿要存成新形状——挂了行首、标了原子或挑来了整行——时不出）」。
  - 6.13 新加两条：「挑一整行」（挑来换掉这一行的字与原子并共享、头一回共享时同一批给那一处也带上、只在同一个 pattern 里用户自己挑的反馈之间共享、别处复制只记 `from`、挑另一整行就改连、行首现取、别的股票日期标出与 `dates from`）；「提示列表的其余规矩」（弹出时机、三档排序、正在打的那一段怎么取、字面含着才列、名字和这一段一字不差的特征不列、同档按处数再按最近、最多 8 条其中整行最多 3 条、点它就是挑、Enter 挑提示不存、Esc 先收起、组字中不弹）。两条原文较长，以旧 spec 为准。
  - 6.13「复用已有的 issue」改成「复用已有的旧形状 issue」并只列旧形状的；「改了内容才问」改成新旧两种各自的条件，加「共享的一行只改各处的那一行，行首不动」「页脚写 `shared by n places`（n 含这一处）」「一次保存问一次，管这次全部改了的共享行」「别的股票的日期要改成这一处的，就选 `only this`」；「存成哪种形状」加「没挑整行」「挑来了整行」与「共享的一行带行上的 `issue`、挑来的带 `from`」「不带顶层 `issue`」。
  - 6.13「检查」界面（e2e）一条末尾加：「提示：挂上 node、话还空着时弹出这个 node 用过的原子并按处数排，悬停写处数与一处股票日期、点它是挑不跳页，敲字就地筛，↓ + Enter 插入不存，点特征插入名字，Esc 先收起提示；从别的股票挑一整行，行首取这一处的段、话里那只股票的日期标出，头一回共享两处一起带上共享标识，改字出 `all` / `only this`（only this 另立、all 各处一批改齐、内容没变不问、只有一处不问）；提示的排序与筛选（含同档并列的次序）、共享行的保存安排、撤销挑来的行由单测管；」
  - 6.13「说明书」加：「提示里怎么挑原子、特征名和写过的整行，共享的一行改字时 `all` / `only this` 怎么选，挑来的别的股票的日期要改；」
  - 说明书 `.scratch/annotation-path2/manual.md`「反馈」一节：`issues` 一行改成只列旧形状、存成新形状时不出；新加「提示」「挑原子、特征」「挑整行」（同一个 pattern 才共享、别处复制、挑另一行就改指过去、行首现取、别的股票日期要改）三段；「改共享的一行」才问 `all` / `only this`；「改了内容才问」一句补新形状。
- **改了的共享机制**（给 17、18 用）：`LinesOps.pickLine`（可选）；`LinesEditor` 新属性 `hints`（`HintSource`，含 `copyOnly`）、`holdEsc`、`foreign`（`ForeignSource`），两个类型在 `annotate/hints.ts`；`DraftLine.pick`；`toStoredLines(lines, shares?)` 与 `linesToStore`；`planLineShares`；`saveFeedback(…, lineShares)`；`idSeq` 在 `annotate/model.ts`。核过没开始的 12、14、17、18、22、23：没有变假的条文，不改票。给 18 一句：正样本面板装编辑器时给 `hints` 带 `copyOnly: true`，挑来的整行只记 `from`、不调 `planLineShares`。给 17 一句：图上记号悬停的处数（`placesById`）现在只数旧形状一整段的 issue，共享的一行没算进去，侧栏改按原子分组时一并接上。
- **局限**：真输入法下的弹出时机只用 CDP 模拟与 jsdom 测过。悬停文字的原文以代码为准，上面是摘要。
- **验证契约**：`AF-A1`、`AF-A2` 本票是家、不收口，状态保持未验证（上线后每轮定格时由轮次会话记一笔）。
- **词表**：「提示列表」「整行挑选」「共享的一行」不在 `path2_web/GLOSSARY.md`，要不要进词表交你定；issue 词条改义归票 17，本票没改词表。
- **产物**：代码与测试在 `path2_web_ui/`；证据 `evidence/16/`（两份审查、测试记录、截图 `feedback-hints-list.png`、`feedback-hints-dates.png`）。没有写共享位置，没碰 `annotations/`；e2e 只写系统临时目录。
- 未安排人审：提示列表好不好用、排得对不对胃口；原因：存下的东西不随它变，用起来不顺只改列表；23 那张表你会逐行看到换过去的结果

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
