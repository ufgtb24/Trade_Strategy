# 原话里嵌原子的编辑器

Status: ready-for-agent
Progress: done
Claimed: 2026-11-30 parallel-tickets ticket-15 @ worktree impl/15-inline-atom-editor
Blocked by: 06, 09

## Purpose

你选中自己打的一段字就能标成原子，以后在别处挑来插进话里；原子的字改不了、只能整个删，改过字的说法不会冒充原来那件事。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 1 节「原话编辑器的做法」「四条不变量」「标原子」「按键」里组字那一句、「一个组件三处用」；第 4 节「原子」；第 5 节原话的存法；「验证契约」`ED-1`「不过」；「agent 默认」D2、D5、D6；Testing Decisions 第 5 条、第 6 条（组字只能用模拟）。
- 决定票：[票 02](../../feedback-atom-concept/issues/02-inline-atom-editor-cost.md)；试验页 `.scratch/feedback-atom-concept/prototypes/02-inline-atom/`（只作参照，代码照票 02 研究的结论重写，不搬原型）。
- 前置结果：06 的完成记录里定下的做法。

## Inherited Direction

- 共用执行边界全部。
- **做法照 06 的结论**：`ta` 过 → 原生 textarea + 字底下的灰底高亮层，不加依赖；`ta` 不过、`pm` 过 → ProseMirror；都不过 → 本票不开工，等 06 开出的问题有答案。不得因代价自行退回纯表单式。防的是：你定的编辑器形态被会话因代价自行退掉。
- **textarea 做法的硬要求**：高亮层与 textarea 的字体、字号、行高、内边距、折行规则必须一致；原子不加粗、不换字体、不加边距；相邻两个原子要分得清。光标、选区落进原子就吸到边上；碰到原子的改动整个删掉这个原子；撤销用自己的快照栈（截下 Ctrl+Z / Ctrl+Y 与右键菜单撤销）。
- **标原子不问「要不要入库」**，标了即可挑；原子里的字不能改，只能整个删；挑来的原子改了字就是新原子。防的是：挑一条「差不多的」，造出假的同一件事。
- **中文输入法组字期间 Enter、Esc、弹提示一概不截。**
- **四条不变量**照守；原话存成字串与原子交替的列表（08 的格式）。
- **一个组件三处用**：做成反馈面板、正样本 note、盲看作答都能装的组件（18 装进正样本）。

## What to build

- 原话编辑器组件，替换 09 里每行的纯文字输入；标原子（D2 键位默认）、吸附、整删、撤销快照、组字保护。
- 存下原子元素、往回连出的 `note` 不变。

## Scope and exclusions

- 不做提示列表与整行挑选（16）；不装进正样本面板（18）。

## Acceptance criteria

- vitest（Testing Decisions 第 5 条）：原话 ↔ 存储格式往返一致；去掉标记后等于 `note`；碰到原子的改动整个删；吸附；撤销快照。
- e2e（临时后端加临时标注目录）：选中自己打的两个字标成原子、存、刷新后原样；光标在原子后 Backspace 整个删、Ctrl+Z 整个回来；从原子中间拖选时选区包住整个原子；模拟组字期间 Enter、Esc 不触发存与关。
- 「上线时同步改」分给本票的条目改好：旧 spec 1.11 里原子的部分；说明书「反馈」一节原子的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字与原子位置的悬停（D5、D6）列进完成记录给你过目。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：真面板在你的输入法下好不好用（ED-1 试的是试验页）；原因：之后的票只经组件接口用它，23 写原子靠脚本、不经输入法，你第一次在真面板上写反馈时就会看到，没有在你看到之前要返工的步骤`

## Validation responsibility

- `ED-1`：消费 06 的结果，不在本票收口。

## 完成记录

- **日期**：2026-11-30。合并提交 903c5d7a（`--no-ff` 合回 `impl/15-inline-atom-editor` 尖 ec3666cf；开发到 65ac7b5d，之后只加证据文字与 e2e 注释，db29383f 合进过调度分支 87984cf8）。
- **做法**：照票 06 定下的 `ta`——每行原话仍是原生 textarea，原子画在字底下的灰底高亮层上，不加依赖。两层共用 `.ann-area` 与 `.ln-text` 的字体、字号、行高、内边距、边框宽与折行；高亮层边框透明、不接鼠标；文本区在框里滚动时高亮层跟着滚，出了竖滚动条时高亮层右边让出同样宽（e2e 量过：长到滚动的一行，两层去掉内边距后的折行宽、内容高、滚动位置相等）。原子不加粗、不换字体、不加边距。
- **做了什么**（`path2_web_ui/`）：
  - `src/annotate/atomText.ts`（新）：原话 ↔ 存储格式（`bodyOf` / `fromBody`）；认改动（`findEdit`，参照改动前的选区与删的方向）；按改动挪原子、碰坏的整个删（`applyEdit` + `removeRanges`）；光标、选区吸附（`snapCaret` / `snapSelection`）；标原子（`markAtom`：去首尾空白，碰到已有原子不标）。
  - `src/annotate/editHistory.ts`（新）：编辑器自己的撤销栈。
  - `src/annotate/draftLines.ts`：草稿行多一个可选的 `atoms`；另起一行、并回上一行、粘贴拆行时原子跟着走；存回时原话（字连同原子）没改的行原样存回、改了的存成现在的字与原子并不再带共享标识；标了原子就存成新形状（`needsLines`，D11）。
  - `src/components/LinesEditor.vue`：换成两层；`to atom` 按钮与 Alt+M 标原子；Backspace / Delete 紧贴原子整个删（走浏览器编辑命令）、←/→ 一下跨过原子；组字中不截按键、不改值，碰坏的原子当场去标记、残字等组字结束再删；Ctrl+Z / Ctrl+Y / Ctrl+Shift+Z 与 `beforeinput` 的 `historyUndo` / `historyRedo` 走自己的快照栈，浏览器自己撤销了也在 `input` 里换成快照栈；悬停在原子上写原子的提示。
  - `src/stores/feedback.ts`、`src/components/FeedbackPanel.vue`：接上原子与撤销（`setLineText` 带原子、新加 `replaceLines`、`historyKey` 给 `fb.opens`）。
- **撤销的规则**（写在 `editHistory.ts` 模块说明）：快照只装原话（每行的字、原子、原来的样子），撤销 / 重做只换回原话，行首照现在的（拨过的头、挂上的 node、`×n` 绑的组都留着；整份回滚会和面板的切法草稿对不上）。行按编辑器给的编号认：快照里有、现在没有的照快照重建、不带行首；现在有、快照里没有的，没有行首的去掉，有行首的留下、字清空（另起一行后又挂上 node 的那行，字在快照里已在别的行里，留着就重复）。编辑器之外改了各行：只改了行首、或多了一行空着的（点 node 按钮另起）时栈顶换成现在的样子、不算一步；认不出的（挑 issue 整个换掉）清空重来；面板关旧开新清空重来。连着打字（同一行、间隔不到 800 毫秒）并成一步，输入法每上屏一次、整删、标原子、另起、并行、粘贴各自成一步。
- **验收**：
  - vitest（Testing Decisions 第 5 条）：往返一致、去掉标记后等于 `note`、碰到原子的改动整个删、吸附、撤销快照，见 `tests/annotate.atom-text.spec.ts`、`tests/annotate.edit-history.spec.ts`、`tests/annotate.draft-lines.spec.ts`「原子」一组、`tests/components.lines-editor-atoms.spec.ts`。过。
  - e2e `e2e/feedback-atoms.spec.ts`（临时后端加临时标注目录）：选中自己打的两个字标成原子、存、刷新后原样（不挂行首的一例；旧形状标原子换新形状一例）；光标在原子后 Backspace 整个删、Ctrl+Z 整个回来；从原子中间拖选松手后包住整个原子；模拟组字期间 Enter、Esc 不触发存与关，原子紧前、紧后、两个原子之间组字字落在原子外。3 例过。组字照试验页自动核对的做法用 CDP 模拟（`Input.imeSetComposition` / `insertText`、keyCode 229 的按键）；票 06 没真打的第 1 步、第 2 步 ①、第 5、6 步对应的行为都在这里或单测里覆盖。
  - 前端单测全过；e2e 比基线没有新增失败（基线 32 例 31 过、1 偶发失败 `feedback.spec.ts:640` 第 905 行光标形状；改后同 8 个 spec 加新 spec 35 例 34 过、失败的仍是那一行）；全量 `run_suite.py run` 在 db29383f 上 `ok=206`，只剩清单里登记的已知失败。改动文件新加的行里 grep `docs/research` 为空。明细见 `evidence/15/test-runs.md`。
  - 代码审查：两份报告与处理见 `evidence/15/review-standards.md`、`evidence/15/review-spec.md`。修了：撤销另起一行后挂了行首的新行时字重复；普通字紧跟同字原子时往回删误删原子（改成参照改动前选区与删的方向）；整删后右键「撤销」可能变灰（整删改走浏览器编辑命令、加 `input` 兜底）；旧 spec 1.11「评多大」补原子；模块说明只写现状等。没改的坏味道：原子两种灰没另立全局变量（只此一处用）；「字 + 原子」没另立类型（`DraftLine` 已是它的容器）。
- **新上的固定文字与悬停**（D5、D6，给你过目）：
  - 按钮 `to atom`（D5 清单之外新起的名字，照 `to stretch` 的「转成」写法）：在 `lines` 下面靠右；没选中字、只选了空白、碰到已有原子时是灰的。悬停：`to atom (Alt+M): mark the words you selected in a line as an atom, one thing to pick again at other places; its words cannot be edited afterwards, only deleted whole.` 换行 `Put in an atom what can be seen on the chart; write why it is bad in this place's own words`。
  - 原子的悬停（D6，鼠标停在原子那几个字上时文本区的悬停换成它，移开就没有）：`atom: one thing, to pick again at other places. Its words cannot be edited, only deleted whole (Backspace / Delete next to it; Ctrl+Z brings it back).` 换行同上一句。D6 原值是中文「放图上看得到的东西；为什么不好，写在这一处自己的话里」，界面的悬停一律英文，照意思译成上面那句，挂在 `to atom` 与原子两处。
  - `dropped`、`issue leaving` 两条悬停（票 09 的）里「with line heads」改成「with line heads or atoms」。
- **默认值**：
  - D2「键位待定」→ Alt+M（`detail`）：试验页用的就是它，Chrome / Edge 在 Linux 上不占这个键；面板根上的守卫本来就挡住它往页面快捷键传。
  - 原子灰底 `#d6d6d6`、框与左边竖条 `#555`：照你在 ED-1 试打时认过的试验页取值（相邻两个原子靠竖条分开），没用中蓝。
  - 连着打字并成一步的间隔 800 毫秒（`COALESCE_MS`）、撤销栈最多 200 步（`HISTORY_MAX`）：待验证，用起来嫌并得太粗或太细再调。
- **上线时同步改**（分给本票的条目，新文字原样列出）：
  - 旧 spec `.scratch/annotation-path2/spec.md` 1.11「评什么」新加一条：「原话里你自己打的一段字可以标成原子（11-22 定，`.scratch/feedback-atom-concept/spec.md` 第 1、4 节）：一个原子就是一件事，以后在别处挑来用（挑法另做）；标了就是，不问要不要入库。原子里的字改不了、只能整个删，改了字的说法是另一个原子，不冒充原来那件事。原子里放图上看得到的东西；为什么不好，写在原子外、这一处自己的话里。旧反馈标了原子，和挂了行首一样换成一行一行的存法；」
  - 1.11「评多大」：「存下来都是「一段日期 + 一行行原话（各带行首，原话里可以嵌原子）」」；「挂了行首或标了原子的一处暂不共享，原来共享的一处挂上行首或标上原子时离开那个 issue（等于 `only this`，6.13）。」
  - 1.11「怎么点」在「Shift+Enter 另起一行。」后加：「在一行里选中自己打的字，点 `to atom`（或 Alt+M）标成原子，原子画成字底下的灰底；光标、选区进不到原子里面（落进去就吸到边上），紧贴着按 Backspace / Delete 整个删，Ctrl+Z 撤回（撤销只撤原话，不撤行首）。」
  - 6.13「检查」界面（e2e）一条末尾加：「原话里选中自己打的两个字标成原子、存、刷新后原样（不挂行首的、旧形状换成新形状的各一例），光标在原子后 Backspace 整个删、Ctrl+Z 整个回来，从原子中间拖选松手后包住整个原子，一行长到在框里滚动时高亮层与文本区折行宽、内容高、滚动位置一样，模拟组字（原子紧前、紧后、两个原子之间组字字落在原子外，组字中 Enter 不存、Esc 不关）；原话 ↔ 存储格式往返、碰到原子的改动整个删、吸附、撤销快照（撤销不动行首）由单测管；」
  - 6.13「说明书」加：「原话里怎么标原子、原子只能整个删、Ctrl+Z 撤回；」
  - 说明书 `.scratch/annotation-path2/manual.md`「反馈」一节：`lines` 下加「标原子」「原子只能整个删」两段、组字一句、存法一句；`issues` 一行与「改以前存下的反馈」里「挂了行首」改成「挂了行首或标了原子」。
- **改了的共享机制**（给 16～18 用）：`LinesEditor` 的 `LinesOps.setText` 多一个 `atoms` 参数、新加 `restore(lines, cur)`；新属性 `historyKey`（换了一份草稿时给个新值，撤销栈清空）；`DraftLine` 多一个可选的 `atoms`（`AtomSpan`，UTF-16 下标，只在页面里用）；存成新形状的判据从 `hasHeads` 换成 `needsLines`（行首或原子）。核过没开始的 16、17、18、12、14：没有变假的条文，不改票。给 16 一句：提示、整行挑选插进原话要经编辑器做（编辑器加一个插入接口，像标原子那样走 `expectChange` + `ops.setText`），才进撤销栈、行编号跟得上；从 store 直接改字会被当成编辑器之外的改动，认不出就清空撤销栈。组件现在没有插入接口。
- **局限**：撤销 / 重做本身、组字结束删残字、碰坏原子删残字这几处仍是程序改值，浏览器自己的撤销记录随之清掉，之后右键菜单的「撤销」可能是灰的，Ctrl+Z 照用（说明书写了）。整删后右键「撤销」不变灰与兜底由 e2e 的 `execCommand('undo')` 证明；真右键菜单多半走 `beforeinput` 那条，自动测试点不到，没测。粘进来的都是普通字，原子不随剪贴板走。合进票 21 之后没重跑整批 e2e（21 不碰前端），只重跑了改过注释的 `feedback-atoms.spec.ts`。
- **验证契约**：`ED-1` 由 06 收口，本票只消费它的结论（`ta`）。
- **词表**：界面上原子的固定文字用 `atom` / `to atom`，`path2_web/GLOSSARY.md:109` 词头是「原子 / atom」（规范词中文、atom 只作别名）。要不要照「命名规则」把英文提到词头前面，交你定，本票没改词表。
- **产物**：代码与测试在 `path2_web_ui/`；证据 `evidence/15/`（两份审查、测试记录、原子特写截图 `feedback-atoms-zoom.png`）。没有写共享位置；e2e 只写系统临时目录。
- 未安排人审：真面板在你的输入法下好不好用（ED-1 试的是试验页）；原因：之后的票只经组件接口用它，23 写原子靠脚本、不经输入法，你第一次在真面板上写反馈时就会看到，没有在你看到之前要返工的步骤
- 未安排人审：`to atom` 这个名字与 Alt+M 这个键位；原因：D5 清单之外新起的界面固定文字，只有你能定；你第一次标原子时就会看到，改名只动按钮文字和悬停

## Comments

- 照 `docs/agents/review-planning.md` Step 2 找过 build-on point：16～18 只经组件接口用它；23 写原子靠脚本、不经输入法；你第一次用就是你看到结果，不是在那之前的步骤。所以不设闸，记成未安排人审；用户 2026-11-22 批准拆分时一并认可。
