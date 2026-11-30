# 现象时段与 `dates` / `to stretch`

Status: ready-for-agent
Progress: done
Blocked by: 10
Claimed: 2026-11-30 parallel-tickets ticket-12 @ worktree impl/12-phenomenon-stretch

## Purpose

派发这种横跨几段的事，你能说「现象出在这几天」而不表态切法；收起日期也不会把你的切法悄悄变成位置。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「两种槽」里的现象时段、「起一行」里点现象时段按钮后在主图上拖一段（点一根 = 一天）与「到当天」、「两个控件」、「图上」里现象时段画在主图顶上；第 1 节「按键」Esc 第二档（退出「等你在图上拖一段」）；第 5 节现象时段的存法；「agent 默认」D5（`+stretch`、`dates`、`to stretch`）、D7；Testing Decisions 第 6 条 `to stretch`、`dates`、Esc 三档。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **现象时段对任何 node 怎么切都不表态**，每行 0～1 段，终点可以是「到当天」。防的是：切法和现象位置混在一处、会话又要猜。
- **两个控件各管一件事**：`dates` 只管显示 / 收起行首里 node 的日期，会话不读；`to stretch` 把拨出的段搬成这一行的现象时段，并撤回那份切法。防的是：一个开关兼两义时，收起日期会把切法悄悄变成位置。
- Esc 接进 07 的逐层机制：先退出「等你在图上拖一段」，再关面板。
- 一行既挂 node 又挂现象时段时，原子按哪段读的悬停照 D7（会话怎么读在 20）。

## What to build

- `+stretch` 按钮 → 等你在主图上拖一段（点一根 = 一天）→ 存进这一行；终点可设「到当天」；画在主图顶上。
- `dates`、`to stretch` 两个控件。

## Scope and exclusions

- 正样本不挂现象时段（18 照第 8 节）。会话读现象时段的规矩在 20。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：点 `+stretch` → 拖一段 → 存；点一根 = 一天；「到当天」存成起点加到当天；刷新后原样，主图顶上画着。
- e2e：等你拖一段时按 Esc 只退出等待、面板还开着；再按 Esc 才关面板。
- e2e：`to stretch` 后这一行多了现象时段、那份切法记录撤回了；`dates` 切换前后存下的记录除显示开关外逐键不变。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.13「node 按钮」里现象时段的部分；说明书「反馈」一节现象时段的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5、D7）列进完成记录给你过目。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：现象时段画得清不清楚、两个控件好不好分；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V2`、`AF-V5`：参与（现象时段是它们的输入）；家在 20。

## 完成记录

- **合回**：`impl/12-phenomenon-stretch` 用 `--no-ff` 合进 `annotation-path2`，合并提交 94e0777b。测过的版本 1b9c677f（全量、相关 e2e、前端单测都在这一版上跑过；其后 7d208231 只改证据文件）。拿合回锁后核过：调度分支停在 e1c6a3fa，是本票分支的祖先，没有前进。证据在 `evidence/12/`：`test-runs.md`、两份审查报告与处理、四张截图。
- **做成的样子**（`path2_web_ui/`，后端存储在票 08 已收 `stretch` 与 `show`，本票没动后端）：
  - `+stretch`：反馈面板 `nodes` 一行末尾的按钮。点了等你在主图 K 线区拖一段（按钮虚线框），点一根 = 一天；和补认同一层（不平移、不弹新面板、不算点面板外；起点越过训练段末日的那一下不收、接着等，终点截到末日）。拖完那一刻照当前行定挂到哪一行：当前行还没写字、也还没有现象时段就挂这一行，否则在它下面另起一行；光标落进那一行。按 Esc 只退出等待、什么都不留，再按才关面板；等着时再点 `+stretch` 也是不等了。当前行挂着现象时段时按钮亮着，再点拿掉。
  - 行首最后一块写 `stretch` 和起止（单日一个日子；终点到当天写 `MM-DD→`）：点起止重拖；点 `to_day` 切换终点到当天，存成 `{start, to_day: true}`，否则 `{start, end}`。
  - `dates`：每块上一个按钮，只显示 / 收起这一块的日期（块上存 `show: false`），收起时日期、`none`、`old`、补认的日期不画，悬停写切法还在；`≠app`、`deny`、`add`、切法记录都不变，不写切法记录。
  - `to stretch`：对着一份拨过或认可过的切法的块上才有；把那份切法的用户那段搬成这一行的现象时段 `{start, end}`（和后端变化求差认「转成现象时段」的口径一字不差），并撤回那份切法（两头回到没动，已有的那份随这一次保存删掉）；块留在行首。这一行已有现象时段时灰着。
  - 主图顶上（`render/stretchBars.ts`，系列名 `feedback-stretch`）：K 线区最上面那条空白里，黑色横杠、两头竖端头，左端白底黑字 `stretch`（几行时 `stretch N`，横杠短放不下时只写行号或不写），面板的当前行加粗；到当天的画到这一处范围的末日、右端开口箭头；交叠的错行。面板开着时画草稿各行的（没存的也画），关着时画选中的那条反馈存下的。只用黑白。
  - 一行既挂 node 又挂现象时段时，行首与现象时段块的悬停另写 D7。
  - 正样本没有这些：`+stretch` 只在反馈面板；共用的编辑器按宿主给不给现象时段（`stretchable`）决定块上出不出 `to stretch`，正样本拨过也不出。`dates` 是共用组件上的，正样本 note 的块上也有（只管显示）。
- **验收对照**：
  - e2e `e2e/feedback-stretch.spec.ts`（临时后端加临时标注目录）4 例：`+stretch` 拖一段存下、点一根 = 一天、`to_day` 存成起点加 `to_day`，刷新后面板里原样、选中这条时主图顶上画着存下的三段（面板开着时画草稿的）；等你拖一段时 Esc 只退出等待、面板还开着，再按关面板；`to stretch` 后这一行多了现象时段、那份切法记录删了；`dates` 切换前后存下的记录除 `show` 外逐键不变、切法记录逐键不变，再展开与最初逐键相同。
  - Esc 三档（提示、等拖、面板）在 `tests/stores.feedback-stretch.spec.ts` 有一例。
  - 前端、后端单测全过；e2e 13 个现有 spec 加新的 1 个共 58 例，只有基线上就挂的 `columns.spec.ts:428`（要常驻后端，环境性）；改了的 4 处现有断言是行为有意改变（按钮、块上多了 `+stretch` / `dates`，等拖的状态多了种类，现象时段从行的 base 挪到行上），见 `evidence/12/test-runs.md`。全量 `known=3 ok=207`，2405 例全跑完。
  - `docs/research`：代码、测试、说明书、旧 spec 新加的行里 0 处；旧 spec 原有 12 处不是本票加的；两份审查报告原文里作为话题出现。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（照抄）：
  - 6.13「node 按钮」末尾「没有可点的 node 时写灰字 `none`。」后加：「node 按钮后面另有一个 `+stretch`，给当前行挂现象时段（见下「现象时段与 `dates` / `to stretch`」；只有反馈有，正样本不挂）。」
  - 6.13 在「否认、补认」后新加一条：
    > **现象时段与 `dates` / `to stretch`**（2026-11-30 加，原子反馈 spec 第 2 节「两种槽」「起一行」「两个控件」「图上」、第 1 节「按键」、第 5 节）：行首的另一种槽是现象时段（`stretch`，`path2_web/GLOSSARY.md:118`）：「这一行说的事出在这几天」，对任何 node 怎么切都不表态，每行至多一段。点 `nodes` 一行末尾的 `+stretch`（按钮虚线框）后等你在主图 K 线区拖一段，点一根 = 一天：同补认的那一层（不平移、不弹新面板、不算点面板外；起点越过训练段末日的那一下不收、接着等，终点截到末日），显示栏的 Esc 写这一层；拖完那一刻照当前行定挂到哪一行——当前行还没写字（去首尾空白后为空）、也还没有现象时段时挂在这一行，否则在它下面另起一行、行首是它——光标落到那一行。按 Esc 只退出等待，什么都不留，再按才关面板；等着时再点 `+stretch` 也是不等了。当前行挂着现象时段时 `+stretch` 亮着，再点拿掉。挂上后行首最后一块写 `stretch` 和起止（单日只写一个日子）：点起止重新拖一段；点 `to_day` 切换终点「到当天」（每个买点日各到那一天；块上写 `MM-DD→`），关掉时回到上一次拖出的终点，打开的是存下的「到当天」时取这一处范围的末日（早于起点取起点）。存法：`{start, end}`，或 `{start, to_day: true}`。另起一行时现象时段留在前一行；挂了现象时段的行算有行首（存成新形状、不并回上一行）；整行挑来时不带挑来那一处的现象时段。一行既挂 node 又挂现象时段时，行首与现象时段的悬停写 `atoms: stretch; whole-span atoms: node`（D7：原子默认按现象时段读，整段长短、整段量的原子按 node 读）。两个控件各管一件事：块上的 `dates` 只显示 / 收起这一块的日期（块上存 `show: false`，会话不读）；收起时日期、`none`、`old`、补认的日期都不画，块的悬停写明只是没显示、切法还在，别的（`≠app`、`deny`、`add`、切法记录）都不变，切换前后存下的记录除这个开关外逐键不变。块上的 `to stretch`（对着一份拨过或认可过的切法时才有；否认、补认、买点 node、正样本没有）把那份切法的用户那段（动过的头取用户的，没动的取见到的段的外包络）搬成这一行的现象时段 `{start, end}`，并撤回那份切法（两头回到没动，已有的那份随这一次保存删掉；同一次形状上别处显示着的也一起撤回，悬停写明）；块留在行首。这一行已有现象时段时它是灰的（先拿掉）。图上：面板开着、对着图上这只股票时，主图 K 线区最上面那条空白里画面板草稿各行的现象时段（没存的也画）：黑色横杠、两头竖端头，左端白底黑字写 `stretch`（几行时带行号），当前行加粗；到当天的画到这一处范围的末日、右端换成开口箭头；交叠的错行往下排。面板关着时画选中的那条反馈（竖带画的那条）存下的。只用黑白，不用中蓝。
- **说明书 `.scratch/annotation-path2/manual.md`**：「先认几个词」加「现象时段 / stretch」一行（`path2_web/GLOSSARY.md:118`）；「反馈」一节 `nodes` 那条末尾加 `+stretch` 一句；新写三条：「现象时段（`+stretch`）」（怎么挂、挂到哪一行、Esc、重拖、`to_day`、拿掉、D7 的读法、主图顶上的画法）、「`to stretch`」（搬哪一段、撤回、对所有处、灰着时怎么办）、「`dates`：只管显示」（收起不改任何意思；想说「我说的是这几天」用 `to stretch`）。
- **新上的固定文字**（给你过目；英文悬停照界面文字规则放解释）：
  - D5 里的：`+stretch`、`dates`、`to stretch`；D7：`atoms: stretch; whole-span atoms: node`（行首与现象时段块的悬停，一行既挂 node 又挂现象时段时）。
  - 本票新起（D5 没列）：行首块上的 `stretch`、起止写法 `MM-DD→MM-DD` / `MM-DD` / `MM-DD→`（到当天）、按钮 `to_day`（取存储键 `to_day`，和数据对上）；主图顶上的 `stretch` / `stretch N` / 只写 `N`。
  - 悬停：`+stretch`「+stretch: say on which days the thing this line describes happened, without saying how any node is cut: click, then drag a span on the main chart (a click is one day); it goes on the current line (on a new line below if the current one already has text)」，挂着时「+stretch: the current line has a stretch; click to take it off」，等着时「waiting for a drag on the main chart (a click is one day) for a stretch on the current line; Esc or a click here stops waiting」；现象时段块「stretch: the thing this line describes happened on these days; it says nothing about how any node is cut (起 → 止 / 起 → each buy day)」；起止「the days of this stretch; click, then drag a new span on the main chart (a click is one day)」，重拖时「waiting for a drag on the main chart (a click is one day) for this stretch; Esc stops waiting and keeps it as it was」；`to_day`「to_day: this stretch runs up to each buy day here, its end follows the day. Click to end it on a fixed day」／「to_day: let this stretch run up to each buy day here instead of ending on a fixed day」；`dates`「dates: hide this block's dates (only on screen: nothing this line says changes, a cut on it is kept)」／「dates: show this block's dates again (they are only hidden on screen: nothing this line says changed)」，收起时块的悬停末尾「dates hidden on screen only; a cut on it is kept」；`to stretch`「to stretch: move the span you set on this node to this line's stretch and take the cut back: the line then says the thing happened on those days, not how the node is cut. The cut is taken back at every place showing it」，灰着时「to stretch: this line already has a stretch; take it off first (+stretch on this line)」；行首「this line's head: the nodes this line is about, each with the dates the app cuts it at here, and its stretch (the days the thing happened)」。显示栏 Esc 一格的悬停沿用补认那一句「Esc: stop waiting for a drag on the chart」。
- **本票自定的**（都是界面上的做法，错了用起来看得出，归在下面票面原有的那行未安排人审里）：
  - `+stretch` 照 node 按钮的开关：当前行挂着时再点是拿掉，不是另起一行；挂到哪一行在拖完那一刻照当前行定（等的时候另起了行、挪了光标，落到眼下那一行）。
  - 现象时段的起止可以重拖；重拖时行数变了就不再等（记着的行号对不上了）。
  - `to_day` 关掉时终点回到上一次拖出的那天；打开的是存下的「到当天」时取这一处范围的末日（早于起点取起点）。
  - `to stretch` 认可过的也给（认可也存成切法记录）；这一行已有现象时段时灰着（不替换，免得悄悄丢掉那一段）。
  - 面板关着时主图只画选中的那条反馈（竖带画的那一条）的现象时段，不选不画：一只股票上几条反馈的现象时段一起画会分不清是哪条的。到当天的起点晚于范围末日时画到起点。
- **要你知情的几处**（spec 字面允许，界面上有提示）：
  - `to stretch` 撤回的是同一次形状、同一 node 上那一份切法记录，别的反馈、正样本上显示着它的一起撤回（悬停写着）。
  - 点 `to stretch` 以后再用 `+stretch` 拿掉这一行的现象时段，存后切法记录没了、现象时段也没有；面板里没有撤销这一步，要反悔按 Esc 整个不存。
  - 已存的切法在这一次面板里先又拨了几格、再点 `to stretch`（或搬完再点 `to_day`），存下的现象时段不等于原来那份记录的用户那段，会话的「上一轮以来的变化」会报成「加了现象时段 + 删了切法记录」，不报「转成现象时段」。
- **合回前核出并修掉的一处**（1b9c677f，advisor 核出）：`to stretch` 之后再把那个 node 从行首拿掉，原来存时会漏删那份切法记录（只存行首上还挂着的块对得上的草稿）。现在 `to stretch` 撤回的草稿记下 `withdrawn`，拿掉 node 也照样删；之后在同一块上再拨，照常是拨过的那一份。两例单测。
- **改到的共享机制**：
  - `annotate/draftLines.ts`：现象时段从行的 `base` 挪到行自己的 `stretch`（`DraftStretch`；`fromStored` 取出、`toStoredLines` 写回，`headed` 认它）；新函数 `placeStretch`、`setStretch`、`draftStretch`、`storedStretch`、`toDayEnd`。
  - `stores/lineDraft.ts`：等你拖一段的状态 `awaiting` 带种类（`{kind: 'add', node, ref?}` / `{kind: 'stretch', line}`）；宿主多一个可选 `stretchable`（反馈给，正样本不给）；`usedCuts` 算上 `withdrawn` 的草稿；新 `toggleStretch`、`stretchDates`、`stretchToDay`、`toStretchHead`、`toggleShow` 等。
  - `annotate/headCuts.ts`：`HeadView.toStretch`、`CutDraft.withdrawn`。
  - `components/LinesEditor.vue`：`HeadOps` 多四个可选项（`show`、`toStretch`、`stretchDates`、`stretchToDay`）、prop `stretchRedrag`；新 data-testid `<tid>-head-show`、`<tid>-head-to-stretch`、`<tid>-head-stretch`、`<tid>-stretch-dates`、`<tid>-stretch-to-day`，块上 `data-show`。
  - `components/FeedbackPanel.vue`：`feedback-stretch` 按钮；`components/KlineChart.vue`：主图 `feedback-stretch` 系列；`annotate/escLayers.ts` 的 `await_drag` 说明补上现象时段。
  - 核对过未开始的 14、22、23，没有哪条票面因此变假，不改票面。
- **给后续票的提示**（只是信息）：
  - 14：每块上多了 `dates` 按钮（和 `×n`、`deny`、`add` 同是 `.ln-ctl`），读块上按钮或文字的 e2e 要算上它；收起日期的块（`show: false`）不画日期，副图横杠要不要跟着收由 14 定。等你拖一段的 `awaiting` 现在带 `kind`。
- **词表信号**（项目 `CLAUDE.md` 信号 ③，提示一句、不改词表）：界面字 `to_day` 与「到当天」不在 `path2_web/GLOSSARY.md`（现象时段词条 `:118` 没提终点到当天），要不要进词表由你定。
- **审查**（报告与处理在 `evidence/12/review-standards.md`、`review-spec.md`）：已改：到当天的终点收成一个函数、主图字宽估法命名、悬停改名、注释折行、补 Esc 三档单测。没改的判断项与理由写在报告的「处理」里（旧 spec 照它自己的标日期惯例；`to_day` 取存储键；e2e 照邻居写法等）。
- **环境**：`configs/path2_web.yaml` 端口已改回 8001 / 5171 并取消 skip-worktree；e2e 只在临时后端 + 临时标注目录上跑，没碰 8001 / 5171，没写 `annotations/`；没有留下的后台进程。
- **验证契约**：`AF-V2`、`AF-V5` 参与（现象时段是它们的输入），家在 20，都不收口，状态保持未验证。
- **产物**：证据都在 `evidence/12/`（git 跟踪）；scratchpad 里的日志是临时的，不引用。
- 未安排人审：现象时段画得清不清楚、两个控件好不好分；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
