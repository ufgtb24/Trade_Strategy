# 副图 band 上的横杠，从 band 起切法记录

Status: ready-for-agent
Progress: done
Claimed: 2026-11-30 parallel-tickets ticket-14 @ worktree impl/14-band-cut-bars
Blocked by: 10

## Purpose

你在图上看得到自己说的段和 app 切的差在哪；离得远的那一头也拨得到；买对了、没买到、什么都不判的地方，也能直接在 band 上说切法，不必先写一句假的「买错了」。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「拨」里在副图 band 上拖端头、「图上」；第 3 节入口里「副图 band 上选中一个 event 直接拨（从 band 上起的可以写一句）」与「存什么」里从 band 上起的基准 event 起止；第 1 节「面板开着时不关面板」里 band 上拖当前行横杠端头那一种；「agent 默认」D3（抓端头的范围）、D19（`compare` 里一直画）；Testing Decisions 第 6 条「band 上拖端头」「副图 band 上起切法记录」。
- 决定票：[票 08](../../feedback-atom-concept/issues/08-cut-statement-scope.md)。

## Inherited Direction

- 共用执行边界全部（配色：靠冷暖与深浅分，不用中蓝填充——它已是没声明颜色的 node 的兜底色，会撞）。
- **你给一个 node 的段画成那个 node 的 band 顶上一条黑色带端头的横杠，动过的端头加粗**；相邻 node 的横杠上下对齐，重叠、空档看得见；`compare` 里各份切法记录一直画在各自 node 的 band 上，虚线、细一号，表示不在编辑。
- **从 band 上起切法记录**：选中一个 event 直接拨，可以写一句；这里有基准 node 的事件就存它的起止，没有就不存。防的是：只有反馈入口时，买对了、没买到、什么都不判、这一处已不买又没写过反馈的地方说不出切法。
- band 上按住当前行横杠的端头去拖时不关面板（接 07 的机制）。
- 同一次形状同一 node 只一份（08、10）：band 上起的和反馈行首里拨的是同一份。

## What to build

- 横杠的画法与拖端头；`compare` 里的虚线横杠。
- band 上选中 event 起切法记录（可带一句话）。

## Scope and exclusions

- 不改 band 本身的档位色与事件画法。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：行首拨过的段画成黑色横杠、动过的端头加粗；拖端头改了块上的日期、面板没关；`compare` 里虚线横杠常显。
- e2e：在 band 上选中一个 event 拨一头、写一句，存出不挂反馈的切法记录（基准 event 起止照规矩有或没有）；之后在一条反馈里挂同一 node、相交的段，显示的是这一份。
- 「上线时同步改」：旧 spec 6.13「node 按钮」里 band 的部分按本票改写，新文字列进完成记录。
- 配色色值写进代码常量；新上的固定文字（D5）列进完成记录给你过目。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：横杠在你眼里分不分得清、拖起来顺不顺手；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V8`：参与（band 上与行首显示同一份）；家在 08。

## 完成记录

- **合回**：`impl/14-band-cut-bars` 用 `--no-ff` 合进 `annotation-path2`，合并提交 aadcd398。测过的版本 c60dd2c1（全量、e2e、前端单测、vue-tsc 都在这一版上跑过；其后 c799d2a5 只改证据文件）。拿合回锁时调度分支没有前进（是测过的那一版的祖先）。
- **做成的样子**（只动前端 `path2_web_ui/`，存储与后端没动）：
  - 横杠（`annotate/cutBars.ts` 算画哪几条，`render/cutBars.ts` 画，系列名 `cut-bars`）：`compare` 下，正在编辑的那一份——band 上起的 `cut` 面板、否则作答面板、否则 `selection` 页选中的样本的 note——各行行首里有事件的块，画在副图那个 node 的 band 顶上：黑色横杠、两头竖端头，没动的那一头取见到的段（开口取外包络），说过的那一头（拨过、认可）取说过的日子、端头加粗。横向和 band 上的事件记号一样宽；各 node 的横杠在各自 band 顶上同一高度；否认的左端白底黑字 `deny`，补认带日期的另画一条带 `add`；同一条 band 上交叠的错行。
  - 虚线：这只股票、当前 app 存下的切法记录里不在编辑的那几份，`compare` 里一直画：虚线、细一号，起止照用户那段，说过的那一头加粗。
  - 配色只用黑与白（色值、线宽、端头尺寸都是 `render/cutBars.ts` 里的常量）：黑线底下垫一道白边，压在深色的事件格、选中的深色粗框上也分得开；没用中蓝。
  - 拖端头：当前行拨得动的块的横杠，按住端头（左右 5 像素以内，D3）拖到哪根 K 线就拨到哪天，拦法同「拨两头」；移动超过 4 像素才开始拨；拖时不平移、不关面板，按下不拖就松手也不关、也不换选中；鼠标停在端头上是左右拖的光标。
  - 从 band 上起切法记录（`stores/bandCut.ts`、`components/CutPanel.vue`）：`compare` 下在副图 band 上选中一个事件，按 Enter 或点显示栏的 `feedback`，打开只有一行的 `cut` 小面板：行首是这个事件的 node 块，一句话可写可不写（存进切法记录的 `note`）。块照样拨、认可、Backspace 回到没动、`deny`，横杠端头照样拖。存的只是切法记录，不碰反馈、样本；这里有基准 node 的事件就存它的起止（`ref`），没有就不存。同一 node 相交的已有那份就是它（那句话预填），之后在反馈、正样本里挂同一 node、相交的段，显示的也是这一份。
- **验收对照**：
  - 「行首拨过的段画成黑色横杠、动过的端头加粗；拖端头改了块上的日期、面板没关；`compare` 里虚线横杠常显」：e2e `e2e/band-cuts.spec.ts` 第 1、2 例（截图 `evidence/14/band-cut-bars.png`）。
  - 「在 band 上选中一个 event 拨一头、写一句，存出不挂反馈的切法记录（基准 event 起止照规矩有或没有）；之后在一条反馈里挂同一 node、相交的段，显示的是这一份」：e2e 第 3 例（有基准 node 事件、存了 `ref`；截图 `band-cut-panel.png`）、第 4 例（开口那一头）；「没有基准 node 事件就不带」在单测 `tests/stores.band-cut.spec.ts`（hit 不绑的事件，`ref` 有或没有两种）。
  - 「旧 spec 6.13 band 的部分按本票改写，新文字列进完成记录」：见下。
  - 「配色色值写进代码常量；新上的固定文字列进完成记录」：`render/cutBars.ts` 常量；固定文字见下。
  - 「前端单测全过，e2e 比基线没有新增失败；grep `docs/research` 为空」：前端单测 160 个文件 2194 例全过；e2e 14 个现有 spec 加新的 1 个共 57 例，c60dd2c1 上 57 例全过；基线（c5f9b023，在另开的分离 worktree 里跑）跑到的 50 例全过。改动文件新加的行里 `docs/research` 0 处（命令在 `evidence/14/test-runs.md`）。全量 `final: known=3 ok=208`，只有清单里登记的已知失败。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（照抄）：
  - 6.13 新加一条（在「拨两头」之后）：

    > - **副图 band 上的横杠、从 band 起切法记录**（2026-11-30 加，原子反馈 spec 第 2 节「拨」「图上」、第 3 节入口与「存什么」、第 1 节「面板开着时不关面板」）：
    >   - 横杠：`compare` 里，正在编辑的那一份对着图上这只股票时——副图上起的切法记录面板（见下）开着就是它，否则作答面板，否则 `selection` 页选中的样本的 note——它各行行首里有事件的块，在副图那个 node 的 band 顶上画成一条黑色横杠、两头竖端头：没动的那一头取见到的段（开口的取一族的外包络），拨过、认可的那一头取说过的日子、端头加粗。横向和 band 上的事件记号一样宽，和 app 的段一样时两头正好对齐；各 node 的横杠都在各自 band 顶上同一高度，相邻 node 的重叠、空档上下看得见。否认着的照见到的段画，左端白底黑字 `deny`；补认带了日期的另画一条，左端 `add`。没有事件的块不画；`dates` 收起的只是面板上块里的日期，横杠照画；几行、几块画出来一模一样的只画一条；同一条 band 上几条交叠时错行往下排。
    >   - 虚线：这只股票、当前 app 存下的切法记录里不在编辑的那几份（正在编辑的那一份存时不会改到它、行首上也没显示着它；拨过又把那个 node 从行首拿掉的，存时不写，照旧画虚线），`compare` 里一直画在各自 node 的 band 上：虚线、细一号，起止照用户那段，说过的那一头端头加粗；否认、补认同上带字，不带日期的补认没有段、不画。正在编辑的那一份显示着的那几份画成它的实线横杠，不重复画。
    >   - 画法只用黑与白（用户配色规则：靠深浅分，不用中蓝——它是没声明颜色的 node 的兜底色）：横杠与端头底下垫一道白边，压在深色的事件格、选中的深色粗框上也分得开；压在记号与粗框上面、轨名下面，不接鼠标。
    >   - 拖端头：当前行（光标在哪一行）拨得动的块的横杠，按住它的端头（左右约 5 像素以内，原子反馈 spec「agent 默认」D3，待验证）拖到哪根 K 线，这一头就拨到哪天（起点端头落在 K 线左边、终点端头在右边；点事件 node 起止一起挪；移动超过 4 像素才开始拨，按下时手一抖不算），鼠标停在端头上是左右拖的光标。拦法（不越过训练段末日、起点不越过终点）、拨回 app 那天等于没动、和同一 node 上另一份相交时 `need` 写 `cut`，都同「拨两头」。拖的时候不平移、不关面板、焦点留在面板里；按下不拖就松手也不关面板，图表随后那一次点击不换选中、不清选中。
    >   - 从 band 上起切法记录：`compare` 下点副图 band 上的一个事件选中它，按 Enter 或点显示栏的 `feedback`（没开着作答面板时；双击事件不开），打开一个只有一行的小面板，页头 `cut` 和股票：行首是这个事件的 node 块，下面一句话可写可不写（占位字 `optional`；一行纯文字，不另起行、不标原子，存进切法记录的 `note`）。块：node 取 hit 里绑它的那个 node；见到的段取绑着它的 hit（没有就候选）里含它的那一组，hit、候选都不绑它时就是它自己；`ref` 取那一组的基准 event 起止，hit、候选都不绑它时取和它共用 K 线的基准 node 事件，都没有就不带（这里有基准 node 的事件就存它的起止，没有就不存）。块上照样先点再滚 / ↑↓ 拨、空格认可、Backspace 回到没动、`deny`，band 上这一块的横杠端头照样拖；不给 `add`、`dates`、`to stretch`、现象时段，没有提示列表。同一只股票、同一个 app、同一个 node 上和这一块相交的已有那份就是它（那句话预填进来），之后在反馈、正样本里挂同一 node、相交的段，显示的也是这一份。Enter 或 `save` 存（只写切法记录，不碰反馈、样本），有没存的改动时页脚写 `unsaved`；这一块什么都没说（没拨、没认可、没否认）而且之前也没有那一份时 `need` 写 `end`、存不了；两头都回到没动、否认也点掉了，就删掉已有的那份。Esc、点面板外、换股票、换模式、app 重跑、开了作答面板时关，没存的丢掉。买点 node 的事件不开（买点 node 只能挂、不能拨）。按 Enter 打不开时 Enter 照常归别处。

  - 6.13「面板开着时不关面板」那条，不关的几种里加上：「在副图 band 上按住当前行横杠的端头去拖（按下不拖就松手也不关；2026-11-30 加，见下「副图 band 上的横杠、从 band 起切法记录」）」。
  - 6.13「拨两头」里加一句：「离得远的那一头在副图这个 node 的 band 上拖当前行横杠的端头（见下「副图 band 上的横杠、从 band 起切法记录」）。」
  - 「怎么点」里那句改成：「选中的是 event、样本、框时不能作答（副图 band 上选中的 event，Enter 和 `feedback` 打开的是只说切法的 `cut` 面板，双击它不开，见 6.13「副图 band 上的横杠、从 band 起切法记录」）。」
- **说明书 `.scratch/annotation-path2/manual.md`**：显示栏 `feedback` 按钮那句补上「选中副图 band 上的事件时开 `cut` 面板」；「挑哪一块」下「选中的是 event……不能作答」补上 band 事件这个例外（双击仍不做事）；「反馈」一节新写三条：「在副图上拖」「不写反馈也能说切法：在副图 band 上起」「虚线横杠是存下的切法记录」；面板「点别处不关」那条加上在 band 上拖横杠端头。
- **新上的固定文字**（给你过目；英文悬停照界面文字规则放解释）：
  - 面板上的：页头 `cut`、占位字 `optional`、`need` 一行的 `end` 与 `cut`、页脚 `unsaved`、按钮 `save`、存失败时的 `not saved`；横杠上的 `deny` / `add`。
  - 悬停：页头 `cut`「cut: how this node is cut on this shape here (an annotated cut). A record of its own, not tied to any feedback: a feedback or a pos sample here with the same node shows this same one」；`need` 的 `end`「move or agree at least one end of the dates first (click a date, then wheel or ↑ / ↓; Space agrees), or deny the event」；`cut`「the cut now overlaps another annotated cut of the same node on this symbol; only one may cover a stretch: move it back, or press Backspace on its dates」；`save`「save (Enter); Esc closes without saving」；`unsaved`「the cut here differs from what is saved」。
  - 显示栏：`feedback` 按钮选中 band 上的事件时悬停「say how to cut the selected event (Enter)」，`cut` 面板开着时「close the cut panel (Esc)」，灰着时原句后加「; or an event on a band to say how to cut it」；Esc 一格「Esc: close the cut panel」。
- **本票自定的**（D 表之外的界面细节，错了用起来看得出，归在下面票面原有的那行未安排人审里）：
  - 入口是 Enter 和显示栏的 `feedback`；双击 band 上的事件不开（双击原来的意思「点它再按 Enter，开作答面板」不变）。
  - 三份草稿同时在时横杠画谁：`cut` 面板 > 作答面板 > 样本 note；开了作答面板，`cut` 面板关掉。
  - `dates` 收起的块，横杠照画（`dates` 只管面板上的显示；替票 12 留下的口子在这里定了）。
  - 不是当前行的块，横杠照画实线但拖不动；两个端头都够得着时取近的那个；移动超过 4 像素才开始拨。
  - 横杠中线在 band 顶往下 4 像素，交叠的每行再往下 7 像素。
  - hit、候选都不绑选中的事件时，块就是它自己，`ref` 取和它共用 K 线的基准 node 事件。
  - 买点 node 的事件不开 `cut` 面板（买点 node 只能挂、不能拨）；选中挪离这个事件时面板关掉（没存的丢掉）。
- **spec 这一句本票没做到**：spec 第 2 节「也能……补认 app 漏掉的一次……反馈行首、正样本、盲看作答和副图 band 上都能说」可以读成 band 上也要能补认；本票照第 3 节入口「选中一个 event 直接拨」和票面，`cut` 面板没给 `add`，所以「还该有另一次」从 band 上说不出。不挡本票（验收不要求），已提问题 [Q03](../questions/Q03-band-cut-add.md) 交你定。
- **合回前核出并修掉的**（c60dd2c1，advisor 核出）：草稿里拨过、又把那个 node 从行首拿掉的切法，存时不写，原来却被当成「正在编辑」，图上实线、虚线都不画；现在只算存时会改到的，照画虚线（有单测）。显示栏 `feedback` 按钮与 Esc 一格的悬停原来只认作答面板，现在认 `cut` 面板（有单测）；Enter / 双击相关注释、旧 spec「怎么点」、说明书「不能作答」那句补上 band 事件的例外。
- **改到的共享机制**：
  - `annotate/lineHeads.ts` 块字段取法：「这一处」多一种——选中的一个事件（`HeadPlace.event`、`eventAt`、`eventPlace`），只追加；`headBlock` 里空白块的判断改成 `!g`、`seen_from` 只在有来源时写，对已有各种这一处等价；例子文件 `head_block_examples.json` 没动（和并行的票 22 的约定：只追加，不改已有例子的意思）。
  - `annotate/headCuts.ts`：`dialTo`（拨到某天，和 `dial` 共用一段）。
  - `stores/lineDraft.ts`：宿主多两个可选项 `addable`（不给补认）、`cutNote`（切法记录带的那句话）；交出 `bars`、`heldCuts`、`dialToHead`、`cutAt`。反馈面板、样本 note 照旧，各自交出横杠与 `dialToHead`。
  - `stores/annotation.ts`：`saveCuts`（只写切法记录的一批）。
  - `components/LinesEditor.vue`：prop `single`（一行纯文字：不显示 `to atom`，Alt+M、Shift+Enter 不做事，换行变空格）。
  - `components/annotateGestures.ts`：新手势 `cutend`（拖横杠端头），在副图按下时最先判；`components/pressKeep.ts` 登记「不算点面板外」的按下，`FeedbackPanel.vue` 也认它。
  - 核对过未开始的 23，票面没有哪条因此变假，不改票面。
- **没改的审查意见**（报告与处理在 `evidence/14/review-standards.md`、`review-spec.md`）：
  - `CutPanel.vue` 和 `FeedbackPanel.vue` 的点外关、拖页头、按键有重复：后者被 e2e 盖得很密，为抽公共部分改它超出本票，两份各自有测试。
  - 几个函数一起传的五个参数（数据泥团）：沿用已有写法，单改这里反而不一致。
  - `fb.panel || bandCut.draft` 判断出现几处：只有两种面板，横杠的宿主已经收在一处选。
  - band 宿主里 `add` 等几个空操作：`LinesEditor` 的操作表是它的契约，空着比改契约简单。
- **局限**：
  - e2e 里选中事件走页面的 e2e 钩子（`view.focusMark`，点 band 上的格调的就是它），不是真去点那一格。
  - 点事件拖端头只有单测（new_step 没有能拖的点事件 node）；样本 note 那份草稿拖端头没有 e2e（和作答面板走同一段代码）。
  - `subchart-band-zoom` / `subchart-blankclick-yaxis` / `subchart-scroll-drag` 三个 e2e 要外部真后端与历史扫描，基线、改后都没跑（前几张票也没跑）。
  - app 改版以后不再和任何事件相交的切法记录，从 band 上打不开（没有事件可选）；在反馈、正样本的行首里照常能改。
- **环境**：`configs/path2_web.yaml` 端口已改回 8001 / 5171 并取消 skip-worktree；e2e 只在临时后端 + 临时标注目录上跑（8094 / 5194，核过 5194 上的 vite 是本 worktree 起的），没碰 8001 / 5171，没写 `annotations/`，没用 playwright 碰你开着的标注工具；没有留下的后台进程（`锁 jobs 14` 为空，8094 / 5194 空着）。
- **验证契约**：`AF-V8` 参与（band 上与行首显示同一份：e2e 第 3 例与单测），家在 08，不收口，状态保持未验证。
- **产物**：证据都在 `evidence/14/`（git 跟踪）；scratchpad 里的日志是临时的，不引用。
- **词表信号**（项目 `CLAUDE.md` 信号 ③，提示一句、不改词表）：界面字 `cut`（面板页头）指「从副图 band 上起的切法记录」，词表里切法记录一条没有这个界面名，要不要进词表由你定。
- 未安排人审：横杠在你眼里分不分得清、拖起来顺不顺手；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
