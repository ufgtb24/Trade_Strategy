# 反馈一行一行写，行首挂 node

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-09 @ worktree impl/09-feedback-lines-and-node-heads
Blocked by: 07, 08

## Purpose

每句话前面明说它讲的是哪个 node、app 在这里切的是哪几天，会话不再把「阶跃」那句读成新平台；只写一句时成本和今天一样。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 1 节「面板的一行」开头一条、「四条不变量」、「按键」（Enter / Shift+Enter、保存条件）、「一个组件三处用」；第 2 节「两种槽」「起一行」；第 5 节反馈 `lines` 里行首挂的 node 的块字段；「agent 默认」D5、D11（`owned`）；Testing Decisions 第 6 条「起一行、挂 node」。
- 决定票：[票 03 原子反馈做不做、第一批多大](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **一行 = 行首 + 原话**：行首是表单式小块（等宽字、黑字、白底细框），不在原话的文字里；没有行首的一行和今天的 note 一样。四条不变量任何改法都守（原话完整按序可读；去掉标记后仍读得通；整条至少一行有字）。防的是：结构把你的话切碎，会话和你读到的不是同一段话。
- 本票的原话是每行一段纯文字；原子由 15 加。行的存法直接用 08 的 `lines`，15 只往里加原子元素。
- **起一行**：点 node 按钮加到当前行行首（当前行已写字就另起一行），默认显示这一处 app 切的起止，光标落到这一行的话里；node 按钮取拓扑里的全部 node（含否定边上的），按拓扑顺序。买点 node 取 `eval_meta`、基准 node 取 mapping，前端不为具体走势写分支。
- **块里四样怎么取**（见到的段、取它时的 app 版本、对应哪段基准 event 起止、见到的段从哪来）：22 的标准化脚本必须和面板取到的一样（spec 第 16 节「行首怎么挂」：用同一份取法，做不到时同一组测试例两边都过）。所以本票把取法写成一个纯函数，并留一份带答案的例子文件给 22 共用（放在现有前后端共用例子的那个位置）。
- **旧反馈在新面板里改**（D11，`owned`，上线时在交付说明里告诉你）：只改字、不加行首时存回仍是旧形状，`all` / `only this` 照旧问；一旦给某行加了行首，这一处存成新形状：原 note 按换行拆成没有行首的行、往回连出的 `note` 一字不差；原来点出的 node 单独摆出来（「原来点出的」）由你自己挂，界面不替你挂；存时还有没挂上的，提示一句「这几个 node 没挂到任何一行，存了就不再记」；原来共享一个旧 issue 时，转成新形状就离开那个 issue（等于 `only this`），提示一句，别处不动。理由见 D11（把整条 note 的 node 盖到每一行，等于替你造了逐行的指认）。
- 不挂行首、只写一句的新反馈存成哪种形状，由执行者定（两种读出来意思相同），写进完成记录；19～21 两种都读。

## What to build

- 面板一行一行写：Enter 存、Shift+Enter 另起一行；node 按钮挂到行首；一行挂几个 node；块显示这一处 app 切的起止。
- 存成 `lines`（含派生的 `note`、`nodes`）；打开已存的新形状反馈原样显示。
- 旧反馈照旧显示与编辑，按 D11 转成新形状。
- 块字段的取法（纯函数 + 共用例子文件）。

## Scope and exclusions

- 不做拨两头、认可、`≠app`（10），否认、补认、买点 node 的悬停与退路（11），现象时段（12），横杠（14），原子与提示（15、16）。
- 正样本、盲看的面板不动（18）。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：起一行、挂一个 node、再挂第二个、Shift+Enter 另起一行再挂别的 node、写字、Enter 存；刷新后原样；存下的 `lines` 里块字段与取法函数对同一批 hit 的结果逐键相同。
- e2e：只写一句、不挂 node，按键与今天一样能存。
- D11：只改字时仍是旧形状；加了行首时拆成行、`note` 一字不差、「原来点出的」单独摆出、没挂上时提示；共享旧 issue 的那一处离开 issue、别处不动——各一例。
- 块字段取法的例子文件就位，前端单测逐例通过。
- 「上线时同步改」分给本票的条目改好：`path2_web/GLOSSARY.md:78` feedback 前半；旧 spec 1.11「评什么」「评多大」「怎么点」里行与行首的部分、6.13「作答面板」「node 按钮」里起一行和挂 node 的部分；说明书「反馈」一节里行首挂 node 的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5）列进完成记录给你过目；交付说明里写明 D11 会怎样改你已有的反馈。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：行首用起来顺不顺手、看不看得清；原因：存下的行与行首由测试核对，界面手感不对只改界面、存下的东西不用重做`

## Validation responsibility

- 无单独的一条；它是 `AF-V1` 等各条的前置（「界面与存储全部」）。

## 完成记录

- 合回：合并提交 `7ed4d42`（`--no-ff` 合入 `annotation-path2`，票分支尖 `ea4fca9`）。证据在 `evidence/09/`：`test-runs.md`（单测、e2e 基线与改后）、`feedback-lines-panel.png`、两份审查报告与处理。
- 做成的样子（`path2_web_ui/`）：
  - 反馈面板一行一行写：每行上面是行首（挂的 node 一块一块排着：等宽黑字、白底细框，写 node 名和这一处 app 切的起止，如 `step 11-21→11-25`；一天只写一个日子；几段的起点或终点不全相同时那一头写 `…`；这一处没有它的事件写灰字 `none`；悬停写全每一段），下面是这一行的原话（正常字体，随内容长高）。编辑器是独立组件 `components/LinesEditor.vue`，状态由装它的 store 管；草稿行的纯函数在 `annotate/draftLines.ts`。
  - 按键：Enter 存；Shift+Enter 在光标处另起一行；输入法组字时不接。保存条件：至少一行有字。末尾既没字也没行首的空行不存。
  - node 按钮列出 app 拓扑里的全部 node（含否定边上的），按拓扑顺序；点一个挂到当前行的行首（当前行已写字就在下面另起一行），光标落进那一行；按钮亮着表示当前行挂着它。
  - 块里四样（见到的段 `seen`、取它时的 app 版本 `ver`、对应这一处存下的哪段基准 event 起止 `ref`、来源 `seen_from: hit`）在挂上那一刻取，之后不重取。取法是纯函数 `annotate/lineHeads.ts`（`hitShapes` 是前端适配层；`placeShapes` / `eventGroups` / `headBlock` 是取法本身，只读后端也给得出的四样）。带答案的例子文件 `tests/path2_web/fixtures/head_block_examples.json`（22 例，放在现有前后端共用例子旁边）：前端单测逐例过；后端测试 `tests/path2_web/test_head_block_examples.py` 核后端 `app_buys(nodes=True)` 取到的每个 hit 的四样与例子文件里的 `hit_shapes` 一致。
  - 存法：挂了行首（或改的这条原来就是新形状）存成 `lines`，连同派生的 `note`（各行按顺序、一个换行连起来，不去首尾空白）与 `nodes`（各行行首的 node 按第一次出现去重），不带顶层 `issue`。打开已存的新形状原样显示。
  - 旧反馈照 D11（见下「交付说明」）。
- 本票自定的（spec 没写、或交给执行者的）：
  - 不挂行首、只写一句的新反馈存成旧形状（只有 `note`），和今天的记录一模一样；19～21 两种都读。
  - 再点一次当前行已挂的 node 就拿掉（写了字的行也是）；有行首的行不能被 Backspace / Delete 并掉，要先拿掉行首。
  - 「原来点出的」node（`old nodes` 一行）点一下挂到光标所在那一行，这一行写了字也挂（不然旧反馈每行都有字，原来点出的 node 永远挂不到原来那句话上）；node 按钮照 spec「当前行已写字就另起一行」。
  - 编辑多行必需的几样：两行以上时左边写行号（只显示、不存）；行首按 Backspace 并回上一行、行末按 Delete 把下一行接上来；↑ 在行首、↓ 在行末换行；粘贴带换行的字拆成几行。
  - 行首放在原话上面一排（面板窄，放左边会把原话挤得太窄）。
  - 这只股票的 app 结果还没到、或面板对着的不是图上这只时，node 按钮灰、挂不上（拿掉照样能拿）；11 的退路上线前的过渡。
  - 事件组（spec 没定义，22 要照同一份例子文件核）：这一处的 hit——整族的反馈是起点等于族起点的那些，一天、一段的是买点日落在 [start, end] 里的那些；同一个 node 的事件，在同一次形状里（两个 hit 的基准 event 起止共用 K 线；哪一边没有基准 event 时不拦）互相共用 K 线的连成一组。所以一族里新平台各段起点相同、终点不同时是一组（块上终点写 `…`）；同一天被两次形状买时各是各的组。组按「组里最早的买点日」排，同一天按见到的段排；默认绑第一组（D4）。`ref` 取这一处存下的基准 event 起止里，第一段与这一组的 hit 的基准 event 共用 K 线的；没有就不带。
  - 拖竖带的边改起止时，`reference` 照旧按新范围重取，`lines` 与块原样带过去、不重取（spec：块只在加进来时取）；所以块的 `ref` 可能不再是新 `reference.spans` 里的一段。后端只校验 `ref` 的形状，不要求它在 `reference.spans` 里，存得进去。
  - 过渡（等后面的票接上）：共享的一行（新形状里带 `issue` 的行）改了字，这一行就不再带 `issue`（等于只改这一处；16 接上「各处一起改 / 只改这一处」）；挂了行首的反馈不列 `issues`、不能挑已有 issue（16 的整行挑选接上）；这一处没有某 node 的事件时块只写 `none`、`seen` 为空、不带 `seen_from`（11 加退路）。
- 新上的固定文字（D5，给你过目；英文悬停照用户级界面文字规则放解释）：
  - 面板键：`lines`（原来的 `note`）、`old nodes`、`dropped`；共享提示一行 `issue` `leaving` `others n`；缺字的问题项 `text`（原来的 `note`）；行首块里的 `none`；行号。
  - 悬停：`nodes` 键 "every node of the app, in band order: click one to put it on the current line's head (on a new line below if the current one already has text), click again to take it off; a line may carry several nodes, or none if it is not about any one node or you cannot tell"；`lines` 键 "what is wrong with buying here, in your own words, one line per point; at least one line needs text. Enter saves; Shift+Enter starts a new line"；`old nodes` 键 "nodes this feedback pointed at before it had lines; they are not put on any line for you"，其中的按钮 "put this node on the head of the line the cursor is in (even if the line has text); click again to take it off"；`dropped` 行 "these old nodes are on no line; saving with line heads drops them. Put them on a line to keep them"；`issue leaving` 行 "this place shares an issue with other places; saved with line heads it leaves that issue (like only this): the other places keep theirs"；缺字 "write something on at least one line first"；`save` "save (Enter); Shift+Enter starts a new line; Esc closes without saving"；行首 "this line's head: the nodes this line is about, each with the dates the app cuts it at here"；一块 "<node>: the app's segments here" 加每段起止，没有事件时 "<node>: no event of it here in the current app"；行号 "line number (only shown, not saved)"。
  - `old nodes`、`dropped`、`leaving` 是新的界面固定字，没进词表；要不要进词表由你定。
- 交付说明（D11，会改你已有的反馈）：以前存的反馈（一段 note 加点出的 node）在新面板里照旧能改。打开时 note 按换行拆成几行，都没有行首；原来点出的 node 不替你挂，单独摆在 `old nodes` 一行，你把光标放进哪一行、点它就挂到哪一行。只改字、一个行首都不挂，存回去还是原来的样子，共享的 issue 照旧问 `all` / `only this`。一旦给某一行挂了行首，这一处就换成一行一行的存法：原来那段话拆成的各行连起来与原来一字不差（你另起的行照加进去）；原来点出的 node 还有没挂到任何一行的，面板列在 `dropped`，存了就不再记；这一处原来和别处共享一个 issue 时，面板写 `issue` `leaving` `others n`，存了这一处就离开那个 issue（等于 `only this`），别处原样。旧反馈大批换成新写法走 22、23 的一次性标准化，不靠你在面板里逐条改。
- 上线同步改：
  - `path2_web/GLOSSARY.md:78` feedback 中文前半照 spec 原文换成「写一行或几行原话，说这里买有什么不对（至少一行）；每行前面是行首，说这一行讲的是哪个 node、哪几天（都不挂表示说不清）；旧反馈是一段 note 加点出的 node」。另外把同一词条的英文释义行从 "= a note the user writes on the app's buy points within a date range, optionally pinned to nodes, while the whole chart is visible." 改成 "= one or more lines the user writes on the app's buy points within a date range, each optionally headed by nodes, while the whole chart is visible."（spec 没列这一行；不改它就和中文对不上。你不要可以还原。）
  - 说明书 `manual.md`：「先认几个词」表里 feedback 一行改成「写一行或几行哪里不对，每行前面可以挂上它讲的是哪个 node」、出处行号改成 `:78`，并加一行「行首」（`path2_web/GLOSSARY.md:113`）；「反馈」一节改了 `nodes`、新写 `lines`、换行与并行、「改以前存下的反馈」，`issues` 一条补挂了行首的一处不共享，「改了内容才问」「改起止」「记号上写的 node」「得到」跟着改；「几件拿不准时」里「点不点 node」改成「挂不挂 node」。
  - 旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字：
  - 1.11「评什么」前两条（整条换）：
    > - **评什么**：只挑 app 已经买了的地方的刺。作答就两样（11-10 定；11-22 改成一行一行写、行首挂 node，`.scratch/feedback-atom-concept/spec.md` 第 1、2 节）：
    > - 一行或几行原话，至少一行有字：这里买有什么不对，从股票本身说，用你自己的话，一行说一点；
    > - 每行前面是行首：这一行讲的是哪个 node（按 app 的结构列出全部 node，如 `old_plat`、`step`），挂上就显示这一处 app 切的起止；一行可挂几个，也可一个都不挂。都不挂，表示不在某一块上（块之间的关系不对、缺了东西、整体不像）或说不清。挂行首以前存下的旧反馈是一段 note 加点出的 node，照旧读、照旧能改；
  - 1.11「评多大」末句：
    > 存下来都是「一段日期 + 一行行原话（各带行首）」（旧反馈是「一段日期 + note + 点出的 node」），一族另记它的起点。同一个毛病出现在好几处时，写一次、在别处复用，这几处共享一个 issue；挂了行首的一处暂不共享，原来共享的一处挂上行首时离开那个 issue（等于 `only this`，6.13）。
  - 1.11「怎么点」中间加一句：
    > 面板里一行一行写：点 node 按钮挂到当前行的行首（当前行已写了字就在下面另起一行），光标落到这一行的话里，再点拿掉；Shift+Enter 另起一行。
  - 6.13「作答面板」面板组成（整条换）：
    > - 一打开就是完整的面板，从上到下：`issues`（当前 pattern 已有的 issue，有可挑的才出这一行；挂了行首的一处不出）、`nodes`（node 按钮）、`old nodes`（只在打开或挑来的是旧形状、点出过 node 时出，见下「旧反馈」）、`lines`（一行一行写的原话，第一行占位字 `required`）；
  - 6.13「作答面板」焦点一条的两处：
    > 打开时也不自动把光标放进原话； …… 点任一 node 按钮（挂上或拿掉）后光标进那一行的原话，挑 issue 不动焦点
  - 6.13「作答面板」按键一条的两处：
    > 焦点在面板里（原话、按钮）时按键只作用于面板 …… 在原话里照常删字、挪光标、打字（Shift+Enter、行首的 Backspace、行末的 Delete、行首行末的 ↑↓ 见下「一行一行写」）；
  - 6.13「作答面板」保存条件（整条换）：
    > - 保存条件：至少一行有字（去掉首尾空白后非空），缺字时缺的一项写 `text`；行首可挂可不挂；
  - 6.13「作答面板」改起止一处：
    > 原话、行首（旧形状是 `note`、点出的 node）、所属的 issue 不变
  - 6.13「作答面板」改了内容才问的开头：
    > 改了内容才问（旧形状的一处；挂了行首的一处不问，见下「旧反馈」）
  - 6.13「作答面板」新增三条（取代原来「`note` 是多行输入框……Shift+Enter 换行」一条）：
    > - 一行一行写（2026-11-22 定，原子反馈 spec 第 1、2 节）：一行 = 行首 + 原话。行首是表单式小块（等宽黑字、白底细框，不靠颜色），每块写 node 名和这一处 app 切的起止（`MM-DD→MM-DD`，同一天只写一个；几段的起点或终点不全相同时那一头写 `…`；这一处没有它的事件写灰字 `none`），悬停写全各段；原话是正常字体的多行输入框，一行一个，随内容长高、不含换行。两行以上时左边写行号，只显示、不存。Enter 保存；Shift+Enter 在光标处另起一行（行首留在前一行，选中了字时先删掉选中的），光标落到新一行开头；在一行开头按 Backspace，这一行没有行首时并回上一行末尾，有行首的不并；在一行末尾按 Delete，下一行没有行首时接上来；↑ 在一行开头、↓ 在一行末尾换到上一行末尾、下一行开头；粘贴带换行的字按换行拆成几行（拆出来的行没有行首）；中文输入法组字时这几个键一概不接。末尾既没字也没行首的空行不存；
    > - 存成哪种形状：一个行首都不挂的新反馈存成旧形状（只有 `note`，和以前一样；两种读出来意思相同，会话默认）；挂了行首就存成新形状：`lines`（每行的原话与行首挂的 node），连同由它派生的 `note`（各行原话按顺序、行与行之间一个换行，不去首尾空白）与 `nodes`（各行行首的 node，按第一次出现去重），不再带 `issue`；打开已存的新形状原样显示；
    > - 旧反馈（一段 note 加点出的 node）在面板里改（原子反馈 spec「agent 默认」D11，owned）：打开或挑来时 note 按换行拆成没有行首的行；原来点出的 node 不自动挂，单列在 `old nodes` 一行，点一个就挂到光标所在那一行的行首（这一行写了字也挂），再点拿掉，亮着表示光标所在的行挂着它。只改字、一个行首都不挂时，存回仍是旧形状（note + 原来点出的 node），`all` / `only this` 照旧问。给哪一行挂了行首，这一处就存成新形状：原 note 拆成的各行往回连出的 `note` 与原来一字不差（用户另起的行照加，含 node 按钮在写了字的行下面另起的、只有行首的空行）；还有原来点出的 node 没挂到任何一行时，面板写一行 `dropped` 列出它们（存了就不再记）；这一处原来和别处共享一个 issue 时，面板写一行 `issue` `leaving` 与 `others n`（别处有几处），存了就离开那个 issue（等于 `only this`），别处原样；
  - 6.13「node 按钮」（整条换，末尾原有的按钮文字、悬停、`none`、只读拓扑几句照旧，只把「记录里有」改成「记录里有（或行首挂着）」）：
    > - **node 按钮**（2026-11-22 改，原子反馈 spec 第 2 节「起一行」）：取当前 app 拓扑里的全部 node（含否定边上的），按拓扑顺序，顶层 node 照常列出、不排除（node 就是 node；有没有单一的顶层 node 取决于 app 怎么写，不是协议的一部分）。点一个就挂到当前行的行首：当前行还没写字（去首尾空白后为空）就挂在这一行，已写了字就在它下面另起一行、行首是它；光标落到那一行的话里。当前行已挂着它时再点就拿掉；按钮亮着 = 当前行挂着它。一行可挂几个，也可一个都不挂。挂一个 node 的意思一律是「这一行讲的是这一块」，不区分是 app 认错了还是定义缺条件；一行都不挂 = 不在某一个 node 上或说不清，由原话说。块里的四样（见到的段、取它时的 app 版本、对应哪段基准 event 起止、见到的段从哪来）在挂上那一刻按眼前这一版取、之后不重取：这一处在买的 hit 里这个 node 的事件，按同一次形状（基准 event 起止相交）且事件相交连成几组，取含最早买点的那组；这一处没有它的事件时块上写 `none`。取法是一个纯函数（`path2_web_ui/src/annotate/lineHeads.ts`），带答案的例子在 `tests/path2_web/fixtures/head_block_examples.json`：前端单测逐例核这个纯函数，后端测试核后端取到的每个 hit 的四样（`app_buys(nodes=True)`）与例子文件里的一致。这只股票的 app 还没跑完、或面板对着的不是图上这只时按钮灰、挂不上（拿掉照样能拿）。按钮文字与 band 表头相同（node 名加对到它的用户特征名），悬停显示 mapping `notes` 的原话，悬停时对应 band 加亮；「点它是什么意思」只在 `nodes` 键的悬停上写一处。记录里有（或行首挂着）、当前 app 已没有的 node 排最后、虚线框。没有可点的 node 时写灰字 `none`。只读拓扑，不认任何事件类型。
- 测试（详见 `evidence/09/test-runs.md`）：前端单测改前 140 文件 1889 例全过，合入调度分支后 142 文件 1941 例全过；`vue-tsc` 0 错误。后端全部测试 2198 过、2 跳过、7 失败：`test_serialize_tbseg`（本机没有 `datasets/pkls/ACUT.pkl`，前几张票记过）、`tests/path2/` 下 `test_throwback_v4` 4 例、`test_first_passage` 1 例、`test_self_contained` 1 例（`path2/GLOSSARY.md` 里有 BreakoutStrategy 字样）；本票 diff 里没有任何后端源码，也没碰 `path2/`、`tests/path2/`，`tests/path2_web` 范围内只有 tbseg 那一例失败。e2e（临时后端加临时标注目录，后端 8089、前端 5189、本 worktree 起的 vite）：基线 13 个 spec 39 例，37 过、2 败（`columns.spec.ts:428`；`feedback.spec.ts:486` 单独重跑两次都过，算偶发）；改后加上新的 `feedback-lines.spec.ts` 共 42 例，41 过，只有 `columns.spec.ts:428` 败，没有新增失败。新 e2e 3 例：起一行挂两个 node、Shift+Enter 再挂一个、Enter 存，块与后端同一批 hit 喂给 `headBlock` 的结果逐键相同、刷新后原样；只写一句不挂 node；D11 三例。改动文件里 grep `docs/research`：代码、测试、说明书、词表为空，命中的只有旧 spec 原有的 12 行和证据文件里转述这条检查的原话。
- 本票改了的共享机制，给后面的票：
  - 15（原话编辑器）：替换 `components/LinesEditor.vue` 里每行的 `<textarea>`；每行的文本区 `data-testid` 仍是 `feedback-note`（现在一行一个）；行与行的拆并在 `annotate/draftLines.ts`（`splitLine` / `mergeUp` / `setText`），每行的 `base` 记着打开时原来的样子，原话没改的行照 `base.body` 原样存回（原子不丢）。
  - 16（提示、整行挑选）：上面「过渡」三条都在等它：`draftLines.ts` 的 `storedLine` 改字即丢行上的 `issue`；`annotate/feedback.ts` 的 `issueChoices` 不列带 `lines` 的记录，`stores/annotation.ts` 存反馈时改同 issue 的别处也跳过带 `lines` 的；挂了行首的面板不列 `issues`（`stores/feedback.ts` 的 `panelIssues` / `panelNeedsChoice` 看 `panelNew`）。
  - 18（正样本编辑器）：`LinesEditor.vue` 不带状态，`tid`、`placeholder`、`maxLineH` 由装它的一方给；反馈面板的状态与 node 挂法（`toggleNode`、`canAttach`）在 `stores/feedback.ts`，正样本要另接自己的 store。
  - 11（退路）：扩进 `annotate/lineHeads.ts` 的 `headBlock`（现在没有事件时返回 `{node, seen: [], ver}`）和同一份例子文件。
  - 22（标准化脚本）：Python 一侧现在只有适配层的核对（`hit_shapes`）；取法本身（选这一处的 hit、连事件组、排组、取 `ref`）要由 22 的实现过例子文件里 22 例的 `expect` 与 `groups`。e2e 用的 `path2_web_ui/e2e/headShapesOf.py` 走的就是后端 `app_buys(nodes=True)` 这一路。
  - 10（拨两头）：行首的块现在是不可聚焦的 `<span>`；10 要让它们能聚焦、在块自己的 keydown 里接滚轮与 ↑↓（07 的焦点守卫已经挡住往页面传）。
  - 其余接口变化：`annotate/feedback.ts` 的 `nodeChoices(topology, keep)` 改成按拓扑列全部 node（不再看范围里的 hit）；面板状态从 `note` / `nodes` 换成 `lines` / `cur` / `legacy` / `storedNew`，store 的 `setNote` 去掉、换成 `setLineText` / `splitLine` / `mergeUp` / `focusLine` / `toggleNode(node, onLine)`；e2e `annotateHelpers.ts` 的路由兜底多容一种页面关闭时的报错。
  - 这些都没有让未开始的票的条文变假，没改它们的票文件。
- 审查：mattpocock code-review 两轴审查，审后改了：注释去掉说哪张票以后接上的话；行高复用 `noteHeight`；行首判断提成一处；共享提示由 `leaves shared issue` 改成 `issue` `leaving`；面板标记 `stored` 改名 `storedNew`；`headShapesOf.py` 用 `FIRST_DAY` / `LABEL_HORIZON`；D11 的共享一例改成用 `old nodes` 挂到写了字的那一行（`note` 一字不差），旧 spec 与说明书写明另起的行照加；旧 spec 写清例子文件前后端各核什么。没改的坏味道及理由见 `evidence/09/review-standards.md` 末尾。
- 环境：`configs/path2_web.yaml` 端口已改回原值并取消 skip-worktree。
- 照 spec「起一行」规则的一个结果，归在下面这条人审里：一条已经写了字的行，只有「原来点出的」node 能挂到它自己的行首；别的 node 一律在下面另起一行（新写的反馈同样：先挂 node 再写字才在同一行；一行清空字后再点 node 就挂在这一行）。
- 未安排人审：行首用起来顺不顺手、看不看得清；原因：存下的行与行首由测试核对，界面手感不对只改界面、存下的东西不用重做

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
