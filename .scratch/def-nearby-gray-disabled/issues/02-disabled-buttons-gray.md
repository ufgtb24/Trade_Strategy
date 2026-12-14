# 点不了的按钮变灰

Status: ready-for-agent
Progress: done
Claimed: 2026-12-08 parallel-tickets ticket-02 @ worktree impl/02-disabled-buttons-gray
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

用户看一眼就知道哪些按钮此刻点不了，不用点了没反应再去悬停找原因。

## Source

- spec `.scratch/def-nearby-gray-disabled/spec.md`：「四、点不了的按钮变灰」全节（用户定下的 1～2，D14～D17）；「各票共用的执行边界」。
- 用户级界面规则 `~/.claude/rules/ui-text-style.md`（2026-12-08 已改：灰字同时留给点不了的按钮）。
- 现状：见 spec「现状」第三、四条。用户实际撞到的两处：原话空着时工具行那一排与 `save` 看着都能点；侧栏 `feedback` 页一个没接上特征的组，组头 `rename` 点了没反应（它本来就是禁用的，只是不灰）。

## Inherited Direction

- 共用执行边界全部。
- **全界面统一，不是只改标注侧栏。** 用户的原话是「将整个界面当前不可用的按钮设为灰色」。
- **灰只表示点不了**（连同规则里原有的「空着」「没选上」）。按下的按钮照旧靠黑边加粗与下划线区分，不靠颜色；别的固定文字照旧一律黑。防的是：灰色再被拿去表示别的状态，用户又分不清。
- **配色照用户的辨色方式**：他靠深浅和冷暖分颜色，不靠色相。灰要和白底拉开深浅（太浅看不出），也要和能点的黑字拉开深浅。
- **悬停原因保留**：禁用的按钮照旧悬停说为什么点不了。

## What to build

- 一种全界面通用的「点不了」外观（D15）：字和边框变灰、鼠标指针不是手形。标注侧栏各页、反馈面板、框的面板、切法记录面板、对照窗、顶栏、扫描侧栏、主副图上的小按钮都用这一种。已经有自己禁用样式的几处（顶栏、扫描侧栏、图上放大缩小等）并到同一种上，或确认它们看着是同一回事，逐处写进完成记录。
- 扫一遍全界面的按钮，照 D14 的判据找出「此刻点了不会生效或一定被拒收、却没禁用」的，补上禁用与悬停原因。已知两处：
  - 反馈面板 `save`：原话没有一行有字时。
  - 原话编辑器 `+line`：有一行还空着时（D16）。
- `save` 灰着时 Enter 的行为不变（D17）。
- 文字（随本票改）：
  - 标注侧栏共用样式文件开头那段说明里「灰字只留给……」一句；
  - `.scratch/annotation-path2/manual.md`、`.scratch/annotation-path2/spec.md` 里说按钮「点不了」「是灰的」而与新外观对不上的句子（多数本来就写「灰的」，核对即可）。

## Scope and exclusions

- 不改任何按钮「什么时候该点不了」的已有判据，只补漏掉的和统一外观。
- 拒收原因只有后端才知道的操作不提前禁用（D14）。
- 不改输入框占位提示、`empty` / `no def` 这类空状态已有的灰。
- 不改 `~/.claude/rules/ui-text-style.md`（已改好）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 打开反馈面板、原话空着：工具行各按钮（含 `+line`）与 `save` 都是灰的、点了无事发生；打一个字后 `save` 与 `+line` 变黑能点。再点 `+line` 多出一行空的：`+line` 又变灰（D16），`save` 仍能点。
- 侧栏 `feedback` 页一个没接上特征的组：组头 `rename` 是灰的，悬停仍说原因。
- 截图里灰的按钮和能点的按钮，转成灰度图后仍分得开；灰的按钮上的字在白底上读得出。截图进 `.scratch/def-nearby-gray-disabled/evidence/02/`。
- 完成记录列出：全界面查过的按钮所在的各块；补了禁用的每一处及其判据；并到统一外观的每一处旧样式。
- 界面里不再有「禁用却和能点的外观一样」的按钮：给出查法（例如列出所有带禁用条件的按钮与对应样式）及结果。
- 新上的悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：这种灰看着舒不舒服、深浅合不合适；原因：没有建在它上面、会要返工的步骤，改一处共用样式就能调，日常使用就看得出。

## Comments

- 2026-12-08 发布。人审规划照 `docs/agents/review-planning.md` 写：没有 build-on point，不设人审闸；发布时已在对话里告知用户。
- 待决 2026-12-08（parallel-tickets，ticket-03）：见 [Q01](../questions/Q01-news-model-download.md)
- 放行 2026-12-08（parallel-tickets）：Q01 用户选照常合回、两个新闻情绪测试文件记为没跑

## 完成记录

2026-12-08 ticket-02。分支 `impl/02-disabled-buttons-gray` 最后一次提交 `0b28e16f`（审查修正与补查之后；调度分支没有前进，合进来是 Already up to date，构建、全量与最后一轮 e2e 都在它上面跑），合回提交 `5436a332`（`--no-ff`）。

### 做成了什么

- **全界面一种「点不了」的样子**（`path2_web_ui/src/components/App.vue` 的全局样式）：
  - 禁用的按钮（连同按钮里的字）字色 `--ink-off`（`#888888`），边框 `--line`（`#d1d5db`），白底，指针不是手形；悬停照旧说原因。
  - 各组件的按钮样式是 scoped 的、优先级更高，这里用 `!important` 压住，组件里不再各写一套禁用样式。
  - 按下的按钮（`.on`）的下沿线改写成 `currentColor`，随字一起变灰（`.ann-btn.on`、顶栏 `.entry.on`、显示栏 `.fb-open.on`）。
- **点灰按钮无事发生**（`components/disabledPress.ts`，App.vue 在 window 捕获阶段挂上）：
  - 实测（本机 Chrome 154）：点禁用的按钮，浏览器不派发 mousedown / click（按钮或外层上的 `@mousedown.prevent` 都碰不到），却照样把焦点从原话里拿走、落到 body。pattern 定义那一块「焦点离开就存」，会因此存一次。
  - pointerdown 照常派发、照常冒泡，在这里取消它的默认动作，焦点就留在原处。只管禁用的按钮。
  - e2e 里强行点灰的 `+line`、`save`：行数不变、不标缺什么、面板开着、光标还在原话里。
- **补了禁用的每一处及其判据**（D14：照面板上此刻看得见的状态，点了不会生效或一定被拒收）：
  1. 原话编辑器 `+line`：有一行空着——没字（只有空白也算没字），行首也没挂 node、没挂现象时段（D16，取值见下）。反馈、样本 note、pattern 定义三处同一个编辑器。
  2. 反馈面板 `save`，以及换成二选一时的 `all`、`only this`。两种情况点不了：
     - 还没有一行有字：取 store 里 `problems` 的 `note`，和 `save()` 用同一份判据。
     - 面板上正写着存不进去的原因：`app running`、`app failed`、`no app_ver`、`no pattern`。核过 `saveFeedback`，这四种一定存不进；`not saved` 除外，它只说上次没存成。
  3. 样本 note 的 `save`：要存成一行一行的写法、却没有一行有字（`problems` 的 `note`）。
  4. `cut` 面板的 `save`：这一块什么都没说（`problems` 的 `end`）。
  5. 框面板起名那一行的 `+`：输入框空着（只有空白也算）。
  6. 框面板的 `+ attr`：输入框空着。
  7. 主图右键菜单「复制 driver 脚本」：没有 active pattern（没加载扫描，如 `app` 档）。原来点了只关菜单、什么都不复制。
  8. 右键 debug 菜单里没定位到的那几项：原来就点不了，靠 `pointer-events: none` 加半透明。那样连悬停原因都出不来，改成真的 `disabled`。
- **已经禁用、但悬停没说原因的，补上原因**（D14「悬停说原因」）：
  - 顶栏 `random`（取的时候）；
  - 扫描侧栏 `扫描 ⚙`、`开始扫描`；
  - 扫描列表的 `Rename`、`Copy Name`、`Open`；
  - 副图缩放的 `−`、`+`、`↺`；
  - 对照窗 `‹` `›`（只有一处时）；
  - Working Copy 的 `Save As`；
  - 行首块上的 `deny`、`add` 与 add 的日期；
  - 反馈面板、样本 note 挂不上时的 node 按钮；
  - `to feature`。
  - 补完后照 `:disabled=` 的清单逐处核过：其余禁用按钮的悬停原来就随同一个条件换成原因。
    - 行首的 `×n`、现象时段的日期与 `to_day` 只在编辑器没给行首改动时禁用，而三处有行首的编辑器都给了，界面上走不到，没补。
- **并进统一样子的旧样式**（逐处）：
  - `annotationPanel.css`：`.ann-btn:disabled { cursor: default }` 删。这一处原来只换指针，就是用户撞到的「看着能点」。
  - `LinesEditor.vue`：`.ln-ctl:disabled { cursor: default }` 删。
  - `TopBar.vue`：`.entry:disabled { cursor: progress }`、`.entry.off`（`--ink-off` 字）连同 `compare`、`app` 按钮上的 `off` 类一起删。
    - 勾选框 `peaks` 的标签 `.chk.off` 不是按钮，留着，用的是同一种灰。
  - `WalkStatusBar.vue`：显示栏 `feedback` 的 `.fb-open.off`（`#6b7078` 字、`#c3c8d0` 边、`#eef0f3` 底）连同 `off` 类删。
  - `KlineChart.vue`：
    - 副图缩放按钮 `.band-zoom-btn:disabled { opacity: 0.4 }` 删；
    - debug 菜单 `.debug-menu-item-disabled { opacity: 0.5; pointer-events: none }` 删。
  - `SidebarScanPanel.vue`：`.topbar button:disabled { opacity: 0.4 }` 删。
  - `ScanConfigDialog.vue`：`开始扫描` 的灰蓝底 `#94a3b8` 删。蓝底按钮灰了也是白底灰字。
  - `BoxPanel.vue`：`member_of` 按钮上的 `ann-off`（半透明）删。
  - `ScanResultDialog.vue`、`WorkingCopyDrawer.vue` 里靠浏览器默认样式的原生按钮：由全局规则覆盖。
  - 图上方通知里的 `undo`（`.ok`）：由全局规则覆盖。
  - 侧栏「跨过样本日收不进」的块 `.ann-chip.crosses`：它是 span、不是按钮。原来是半透明，改成同一种灰字、浅边，和旁边点不了的按钮一个样子。例子数据里没有这样的块，这一处没截图、没目视。
- **全界面查过的按钮所在的各块**：
  - 顶栏：`TopBar`、`PatternPicker`；
  - 左栏：找图清单页签、扫描列表的搜索 `×`、扫描侧栏、扫描设置与扫描列表两个对话框、停止扫描对话框、草稿横幅、参数抽屉入口、Working Copy 抽屉；
  - 图区：档位与面板开关、主图标题的复制、`框选`、右键菜单、副图缩放、显示栏、拓扑面板、诊断侧栏、漏检卡片；
  - 标注侧栏：页签、框面板、成员链、样本面板、聚焦样本、diagnose、样本卡片、计数按钮、`features` 页、改名、合并预览、`to current`、看得见已有的、定义格、pattern 页、`feedback` 页；
  - 面板：反馈面板、`cut` 面板、原话编辑器（工具行、行首、提示列表、`former_name` 一行）、票 03 的定义面板（页头 ✎、`×`）、票 01 的 `def`、对照窗；
  - 图上方的通知。
  - 票 03、01 新加的：
    - 定义面板的 ✎、`×` 出现时总能点，没有禁用态；
    - `def` 原来就有禁用和原因，现在灰了；
    - 提示列表里特征那一条的数字按钮只在处数大于 0 时出现。
- **查过、判为不禁用的**（D14 管不到或有可见结果）：
  - 扫描改名框的 `OK`：名字空着或没改时点了等于取消，改名框关上，有可见的结果。
  - 扫描设置的 `全选`、`清空`、`反选`：结果在列表上看得见，重复点是同样的结果。
  - pattern 下拉里点当前那个：它是按下的样子，不是点不了。
  - 没开股票时顶栏的 `box`、`point`：点亮本身就是生效。
  - 反馈 `save` 的其余缺项（node 重复、日期范围、基准 event 起止、切法相交等）：面板上事先看不出，照旧「试存之后 `need` 一行标出」，按钮不灰。理由：灰了以后，缺什么只能去悬停里找，反而更难发现；D14 的「此刻看得见」管不到它们。
  - 漏检卡片下拉里的 `<option disabled>`：不是按钮，留原样。
  - 拓扑面板的 `.node.off`：是「没选上」的开关、能点，留原样。
- **「界面里不再有禁用却和能点的外观一样的按钮」的查法与结果**：
  - 运行时：e2e `disabled-buttons-gray` 在 5 个场景里，取页面上全部 `button:disabled`（连同子元素）的计算样式，逐个断言字色 `rgb(136, 136, 136)`、边框 `rgb(209, 213, 219)`、白底、指针 `default`，而且带悬停。
    - 全部通过。结果在 `evidence/02/disabled-sweep.json`。
    - 看过的有：`band-zoom-reset`、`sel-feedback`、`feedback-group-rename`、工具行 6 个加 `save`、`attr-add`。
  - 静态：`grep -rn ':disabled\b' path2_web_ui/src --include=*.vue --include=*.css | grep -v ':disabled="'`。
    - 剩下的只有：App.vue 的统一规则、几处指向它的注释、两处 `:hover:not(:disabled)`、漏检卡片的 `option:disabled`。
    - 和禁用、`.off` 同行的 `opacity` / `pointer-events` 只剩拓扑面板 `.node.off`（见上）。

### agent 默认的取值（detail）

- **D14**：照默认，取值写在上面「补了禁用」「判为不禁用」两节。反馈 `save` 多了一种：面板上正写着存不进去的原因时也灰。
- **D15**：
  - 灰取 `--ink-off` `#888888`，在白底和黑字之间的中间深度。它是用户确认过的安全色板里的灰（兜底灰），顶栏原来就用它表示「现在用不了」，没有另挑新色值。
  - 边框取 `--line` `#d1d5db`，比所有能点的按钮的边都浅。能点的 `.ann-btn` 的边本来就是 `--line-strong` 灰，边框若取得更深，禁用的反而显得更重。
  - 白底，指针 `default`。
  - 原值：各处不一样——只换指针、半透明 0.4 / 0.5、`#6b7078` 灰字加灰底、灰蓝底、`not-allowed` / `progress` 指针。
- **D16**：改了。
  - 原值：「有一行还空着时点不了」，没说空着怎么算。
  - 新值：没字（只有空白也算没字），而且行首没挂 node、没挂现象时段。
  - 理由：反馈本来就允许只挂行首、不写字的行（「写没写字都挂这一行」）。这样的行有内容，算成空的话，给一行挂了 node 之后就加不了下一行。
- **D17**：照默认。`save` 灰着时 Enter 照旧试存、标出缺什么。
  - 反馈面板：新单测和 e2e 按过。
  - 样本 note、`cut` 面板：读代码核对，Enter 直接走保存、不看按钮灰不灰。e2e 只验了它们的 `save` 灰着、写了或拨了才能点，没按 Enter。
- **按下又点不了的按钮**：边框跟着变浅灰；加粗、下沿线（有的才有）还在，跟着字变灰。
  - 行首块上的 `deny`、`add` 原来只靠黑边加粗表示按下、没有下沿线，灰了以后只剩加粗能分。
  - 这只出现在「这条反馈存过 deny，这只股票现在又没有现算结果」时。没为它改能点时的样子，审查也评为影响小。
- **未安排人审**：这种灰看着舒不舒服、深浅合不合适（票面已有这一行）。改 App.vue 一处就能调。

### 新上的悬停（中英两版）

- `+line` 灰：`+line: a line is still empty (no words, nothing on its 行首); write in that one first` / 「+line：还有一行空着（没写字，行首也没挂东西），先用那一行」
- `to feature` 灰：`to feature (Alt+M): select some words you typed in one line first (not only spaces, not overlapping a 主动引用)` / 「to feature（Alt+M）：先在一行里选中你自己打的字（不能只有空白，不能碰到已经标过的主动引用）」
- 行首 `deny`、`add`、add 的日期灰：`not now: changing a 行首 needs the app of the current pattern run on this symbol (in compare)` / 「现在点不了：改行首要有当前 pattern 的 app 在这只股票上现算的结果（在 compare 下）」
- 反馈、样本 note、`cut` 的 `save`（及 `all`、`only this`）灰：`cannot save yet: ` / 「还存不了：」，后接原有的那句原因。
  - 没字：`write something on at least one line first`；样本 note 是它自己那句「有一行挂了行首或有主动引用……」；
  - `app running` 等：照 `REASON_HINT`；
  - `cut` 的 `end`：照原来那句。
- 样本 note 的 node 按钮挂不上：照用同一面板里 `none` 那一句原因（不在 compare / 不在当前 pattern / app 还在跑或跑不起来）。
- 反馈面板 node 按钮挂不上：`cannot put it on a 行首 yet: the app is still running on this symbol, or could not run` / 「还挂不上行首：app 还在这只股票上跑，或者跑不起来」
- 框面板 `+` 灰：`type a name in the input first` / 「先在输入框里打一个名字」
- 框面板 `+ attr` 灰：`type the name of an attribute in the input first` / 「先在输入框里打属性的名字」
- 顶栏 `random` 正在取时：照用原有的 `loading` 那一句。
- 右键「复制 driver 脚本」灰：`the driver script needs the active pattern of a loaded 扫描; no 扫描 is loaded` / 「driver 脚本要用加载的扫描的 active pattern；现在没加载扫描」
- 副图缩放灰：
  - `−`：`already at the smallest, 1.0×` / 「已经最小（1.0×）」
  - `+`：`already at the largest this window has room for, N×` / 「已经到这个窗口放得下的最大（N×）」
  - `↺`：`already at N×` / 「已经是 N×」
- 对照窗 `‹` `›` 灰：`only one place; nothing to page through` / 「只有一处，没有可翻的」
- Working Copy `Save As` 灰：`the editor does not parse (the error is shown below the editor)` / 「编辑区解析不了（错误写在编辑区下面）」
- `扫描 ⚙` 灰：`a 扫描 is running; wait for it to finish, or stop it below` / 「正在扫描；等它跑完，或在下面停止」
- `开始扫描` 灰，按先后：
  - `select at least one pattern first` / 「先至少选一个 pattern」
  - `a 扫描 is already running` / 「已经有一个扫描在跑」
  - `some filter fields are not numbers (the line above names them)` / 「有过滤字段不是数字（上面那一行写着是哪几个）」
- `Rename`、`Copy Name`、`Open` 灰：`select exactly one 扫描 in the list` / 「在列表里只选中一个扫描」

### 改了的文档句子

- 标注侧栏共用样式 `annotationPanel.css` 开头那段说明：「灰字只留给……」一句补上点不了的按钮。顺手改了 `.ann-chip.crosses` 那句。
- `App.vue` 的 `:root` 变量说明：`--ink-off` 也用于点不了的按钮。
- `.scratch/annotation-path2/manual.md`：
  - 「四、界面一览」加一段「灰的按钮」；
  - ② 起名、加属性的 `+`、`+ attr`；
  - ② 样本 note 的 `save`；
  - ⑤ `+line`；
  - ⑤ `save` 与 `app running`；
  - ⑤ `cut` 面板的 `end`。
  - 原有写「是灰的」的句子（`to feature`、`to text`、`def`、`places 0`、`locate`、`compare` / `app`、显示栏 `feedback`、跨过样本日）现在都和界面对得上，没改。
- `.scratch/annotation-path2/spec.md`：
  - 界面文字一节「文字一律黑色」；
  - 6.13 保存条件；
  - 6.13 `+line`；
  - `cut` 面板的 `end`；
  - 样本 note 的保存；
  - 起名、加属性；
  - `member_of` 别的 pattern 的「变淡、只读」改「灰、点不了」。
- 代码说明：
  - `BoxPanel.vue`、`LinesEditor.vue`、`FeedbackPanel.vue`、`SamplePanel.vue`、`CutPanel.vue`、`TopBar.vue` 的模块说明；
  - `annotate/samples.ts` 的 `member_of` 说明；
  - `feedbackPanel.ts` 的模块说明（新的 `cannotSaveYet`）。

### 验收与测试

- **前端构建**：`npm run build`（含 `vue-tsc -b`）都通过。
  - 开工前在 `d1a5ebb` 上跑过一次。这一次已经覆盖票 01 审查修正之后的代码，没报错。
  - 审查修正后在 `5cf77f36` 上又跑了一次。
- **单测**：前端 192 个文件 2772 例全过（`5cf77f36`；`0b28e16f` 只改了样本面板一句悬停与 e2e，全量里的前端单测照样全过）。开工前基线是 191 个文件 2767 例。新增与改动：
  - `tests/components.disabled-press.spec.ts`（新，2 例）；
  - `tests/components/FeedbackPanel.spec.ts`：`+line` 灰的一例（新）；没字时 save 灰、Enter 照旧试存；`all`、`only this` 灰；`app running` 时 save 灰；
  - `tests/components.box-naming.spec.ts`：`+`、`+ attr` 一例（新）；
  - `tests/components.lines-editor-atoms.spec.ts`：`to feature` 灰着时的悬停；
  - 断言 `off` 类的 5 处随样式删除去掉了，禁用断言照旧：显示栏、顶栏 mode、scan 档、图上 feedback 按钮。
- **e2e**：
  - 新增 `e2e/disabled-buttons-gray.spec.ts`，3 例，逐条对着票面验收：
    1. `feedback` 页没接上特征的那一组：组头 `rename` 灰、强行点无事发生、悬停写原因，同一行的 `all to text` 是黑的；
    2. 反馈面板原话空着：工具行 6 个（含 `+line`）与 `save` 灰、点了无事发生（行数、面板、焦点都不动）。打一个字后 `save` 与 `+line` 变黑；再点 `+line` 多出一行空的，`+line` 又灰、`save` 能点。删光字后 `save` 又灰，Enter 照旧标出缺 `text`；
    3. 显示栏 `feedback`（没选中东西）、副图 `↺`（在复位值上）、框面板 `+ attr`（输入框空着）灰，悬停说原因。
    - 三例都逐个查页面上全部禁用按钮的计算样式。
  - `e2e/feedback.spec.ts` 一处改了：原来点空着时的 `save` 看缺什么，现在先断言它灰、再按 Enter 看缺什么。
  - `e2e/sample-note.spec.ts`、`e2e/band-cuts.spec.ts` 各加了几行：挂了行首没写字时样本 note 的 `save` 灰、写了字能点；`cut` 面板什么都没说时 `save` 灰、拨了一头能点；悬停写原因。
  - 回归（17 个文件，加上新的共 18 个）：
    - 开工前在 `d1a5ebb` 上 82 例全过；
    - 实现后（`76b6fbd`）85 例全过；
    - 审查修正后（`5cf77f36`）85 例全过；补查后（`0b28e16f`）85 例全过。
  - 没跑的三个：`dev-ui-replication`、`subchart-band-zoom`、`scan-dialog`。它们要外部起一个连着真扫描输出的在线后端，`subchart-band-zoom` 还要一份固定的历史扫描。
    - `dev-ui-replication` 的截图基线里有灰着的 `↺`：从半透明改成灰字白底，像素差可能超过它允许的 300。这一处没在那个环境里重新生成基线，留给下次跑它时核对。
  - 环境：
    - 本机没有 playwright 自带的 chromium，用系统 Chrome 加一份不入库的临时配置；
    - 端口临时改成 5282 / 8092，跑完已还原，临时配置已删；
    - 后端起法用 `PATH2_E2E_PYTHON` 指向 worktree 的 `.venv`：`uv sync` 联网被镜像 403，改用 `uv sync --offline` 从本地缓存装好；
    - 全程是临时后端加临时标注目录，没碰真标注。
- **截图**（`evidence/02/`，截图与 `disabled-sweep.json` 都由 `5cf77f36` 的代码生成；之后只改了样本面板一句悬停，不在截图和逐个查的范围里）：
  - `feedback-panel-empty-gray.png`（原话空着）、`feedback-panel-typed.png`（打了字、加了一行空的）、`feedback-page-rename-gray.png`（`rename` 灰）；
  - 各带一张 `-grayscale.png`：整页去色后，灰的按钮和能点的按钮仍分得开，灰字在白底上读得出。
- **全量**：在 `5cf77f36` 和 `0b28e16f` 上各跑了一次，结果相同：`complete=true`，198 个文件通过；5 个文件只剩登记过的已知失败（8 例，都是清单里原有的），没有新失败。
- **`docs/research`**：本票加的行里没有。改动过的文件里有命中，都是原有的行：
  - `.scratch/annotation-path2/spec.md` 的 4.4 配色等多处原有引用；
  - `WorkingCopyDrawer.vue` 第 10 行的模块说明（`d1a5ebb` 上就有）；
  - 两份审查报告里，是引述「grep `docs/research`」这件事。
- 本票没改任何 Python。

### 独立审查

两份报告：`evidence/02/review-standards.md`、`evidence/02/review-spec.md`。

修了的（`5cf77f36`；样本 note 的 node 按钮在 `0b28e16f`）：
- 灰着的按钮补上悬停原因（两份报告都提了）：副图缩放、对照窗、`Save As`、行首 `deny` / `add` / add 的日期、反馈与样本 note 的 node 按钮、`to feature`；e2e 加了「禁用按钮都带悬停」的断言。
- 框面板两句悬停里的「框」改成「输入框」：这一页的「框」指标注的框。
- 扫描设置的悬停不再用颜色指位置：原来写「见上面的红字」。
- App.vue 注释「灰也不拿去表示别的状态」改顺，和 `--ink-off` 也用于「没选上」不再矛盾；去掉了指向仓库外私有路径的引用。
- 三个面板重复的「还存不了：」前缀抽成 `feedbackPanel.ts` 的 `cannotSaveYet`。
- 扫描列表三个按钮的条件收成一个 `oneOff`。
- `+line` 的判断从下标改成布尔 `hasEmptyLine`。

没改的（坏味道，权衡后不改）：
- `.ann-chip.crosses` 和顶栏 `.chk.off` 手写了同一种灰：它们不是按钮，用不上 `:disabled`。注释都指向 App.vue，两处都只用同一个变量 `--ink-off`。
- 原话编辑器、框面板里同一个短条件在 `disabled` 和悬停两处各写一次：条件就一行，收成 computed 不更好读。
- 右键菜单两个分支里的「复制 driver 脚本」按钮原来就整段相同，这次各加一份同样的绑定。没顺手合并分支，免得改动扩到菜单结构。
- 按下又点不了的 `deny` / `add` 只剩加粗能分（见上「agent 默认」）。

### 改了的共享机制

- App.vue 的全局 `button:disabled` 规则与 pointerdown 守卫：从此全界面的禁用按钮都是这一个样子，点了焦点不动。以后新写的禁用按钮不用另写样式。
- `feedbackPanel.ts` 的 `cannotSaveYet`。
- 原话编辑器 `+line` 的禁用。
- 核对过：全仓所有实施存储里没有未开始的票，不用改条文。
