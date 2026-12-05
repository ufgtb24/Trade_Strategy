# 原子退回普通文字：这一处、全部

Status: ready-for-agent
Progress: done
Claimed: 2026-12-05 parallel-tickets ticket-29 @ worktree impl/29-atom-to-text
Blocked by: none

## Purpose

标错的原子能撤掉而不丢字：一处标错了，就把这一处退回普通文字；整个原子都不该有，就在看过它用在哪几处之后，一次把所有地方都退回普通文字，它从提示里消失。

## Source

- spec `.scratch/feedback-atom-concept/spec.md` 第 1 节「标原子」「原子退回普通文字」、第 7 节侧栏 `feedback` 页（2026-12-06 随本票发布加的条文）；第 4 节「原子」（原子的身份就是它的字）、D12（原子库不另存，是全部记录里出现过的原子去重）。
- 用户 2026-12-06 在调度会话里定：
  - 加「这一处退回普通文字」；
  - 加「全部退回普通文字」，入口在侧栏 `feedback` 页那一组的组头上，改所有用到它的地方（所有 pattern 的反馈和正样本），点之前要看得到它被几处使用；
  - 不做原子的改字与合并。

## Inherited Direction

- 共用执行边界全部（`ticket-breakdown.md`「各票共用的执行边界」）。
- **只去掉原子的标记，字一个不动**：退回之后 `note` 逐字不变，相邻的字串并成一个（存储规则本来就要求）。防的是：撤一个标记顺带改了用户的原话。
- **存储格式与校验不动**：全部退回是一批普通的保存，照现有规则过校验；共享同一行的各处要在同一批里一起改，否则会被「共享的一行各处不一样」拒收。
- **盲看标记不能改**（存储规则 `blind_immutable`）：里面用着这个原子的照原样留下，确认时写明几处；不为它放宽规则。
- **悬停说明中英两版**照 `.claude/rules/ui-tip-bilingual.md`；界面固定文字照 `~/.claude/rules/ui-text-style.md`。

## What to build

这一处退回（原话编辑器，反馈、正样本 note、盲看作答共用）：

- `to atom` 旁边加一个 `to text`：光标挨着或落在一个原子上（或选区正好在一个原子里）时可点，点了这个原子变回普通文字，字和光标位置不变，记一步撤销（Ctrl+Z 撤回）。
- 这一行和别处共享时，存的时候照现有规矩问 `all` / `only this`（原子没了算内容变了）。

全部退回（侧栏 `feedback` 页，原子组的组头）：

- 组头加一个按钮 `all to text`。点了先在组头下出一行确认，写明这个原子一共用在几处，分开数：这一组列着的、正样本里的、别的 pattern 里的、盲看标记里的（改不了，会留下）；`confirm` / `cancel`。
- 确认后一批存完：各处原话里的这个原子都变回普通文字（盲看标记除外）。存完顶部出一行（同删除后的 `deleted … undo`），可以 `undo` 最近这一次：另写一批把各处写回原样；点 `ok` 或刷新后撤不了。
- 有反馈面板、正样本 note、band 起的面板开着没存时，按钮点不了，悬停写明先存或关掉（免得面板里那份草稿和刚改的记录对不上）。

文字：说明书 `.scratch/annotation-path2/manual.md`「原子只能整个删」那一条后面加 `to text`；侧栏 `feedback` 页那一条加 `all to text`。旧 spec `.scratch/annotation-path2/spec.md` 对应的两条各补一句，新文字列进完成记录。

## Scope and exclusions

- 不改存储格式与校验、会话侧（「上一轮以来的变化」已经会报原子的增删）。
- 不做原子的改字、合并；不做只在正样本里用着的原子的「全部退回」入口（它没有侧栏的组，逐处用 `to text`）。
- 不做同原子的对照窗（票 30）。
- 不动 `docs/research/` 与已关闭的票里的历史文字。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- `to text`：光标挨着原子时可点，点后高亮层里这个原子没了、文本区的字不变、`note` 不变；Ctrl+Z 恢复成原子；没挨着原子时是灰的。存下的 `body` 里相邻字串并成一个。共享的一行上点了再存，出 `all` / `only this`。反馈面板与正样本 note 各一例。
- `all to text`：预置一个原子用在当前 pattern 的两条反馈（其中两处共享同一行）、一张正样本、另一个 pattern 的一条反馈、一条盲看标记里。确认行上各类处数对；确认后重读标注：盲看标记之外各处都没有这个原子、原话逐字不变、共享的那一行各处仍一致且共享标识不变；后端没有拒收；提示列表里这个原子的处数只剩盲看那一处；侧栏那一组没了，原来的各处按各自那一行成组。
- `undo`：点了之后各处恢复成原子（重读标注逐条对），那一组回来；点 `ok` 后没有 `undo`。
- 有面板开着没存时 `all to text` 点不了、悬停有说明。
- 前端构建（`npm run build`，含类型检查）通过；前端、后端单测全过；e2e 比基线没有新增失败；全量 `run_suite.py run` 只剩登记过的已知失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## 完成记录

合回提交 e6741c9（`--no-ff` 合 `impl/29-atom-to-text`，分支尖 c4a7954；测过的代码是 6499cab，之后只加了 `.scratch/` 下的证据）。证据在 [evidence/29/](../evidence/29/)：`test-runs.md`（全部命令与结果）、`review-standards.md`、`review-spec.md`、两张截图。

**做了什么**

- `to text`（原话编辑器，反馈面板、正样本 note、盲看作答共用；`path2_web_ui/src/components/LinesEditor.vue`）：`to atom` 右边一个按钮。光标紧贴原子（前后都算）、落在原子里，或选区整个在一个原子里时可点，点了这个原子变回普通文字，字和光标不动，记一步撤销（Ctrl+Z 恢复成原子）；没挨着原子时是灰的。存的时候走原来的共享规矩：这一行和别处共享、原子没了，问 `all` / `only this`。认哪个原子、去标记是 `annotate/atomText.ts` 的 `atomAt` / `unmarkAtom`。
- `all to text`（侧栏 `feedback` 页原子组的组头；`components/FeedbackPage.vue`）：点了在组头下出一行确认，分开写 `group n`（这一组列着的，当前 pattern 用户自己挑的反馈）、`samples n`（sample 的 note）、`other_patterns n`（别的 pattern 用户自己挑的反馈）、`blind_kept n`（盲看标记，照原样留下），`confirm` / `cancel`。confirm 一批存完（`stores/annotation.ts` 的 `atomToText`，改哪几处、怎么撤见新模块 `annotate/atomToText.ts`）：各处原话里这个原子换成同样的字、和前后字串并成一个，note 不变，行首、共享标识不动；共享的一行各处在同一批里改，改完仍一样，后端照常校验。
- 撤销：图上方一行 `to text <原子> places n undo ok`（`components/AnnotationNotices.vue`）。undo 另写一批，把退回时改的那几行换回原来的原话；ok 或刷新后撤不了。
- 有面板开着没存时（新模块 `stores/openDrafts.ts`：反馈面板开着、`cut` 面板开着、选中的 sample 的 note 有没存的改动），`all to text`、`confirm`、`undo` 都点不了，悬停写先存或关掉哪一样。
- 说明书、旧 spec 的条文（见下）。

**验收逐条**（数字见 `test-runs.md`）

- `to text`：e2e `feedback-atom-to-text` 第 1 例（反馈面板：没挨着原子是灰的；挨着点了高亮层里原子没了、文本区的字不变；Ctrl+Z 恢复；共享的一行存时出 `shared by 2 places` 与 `all` / `only this`，选 only this 后存下 `['阶跃量能萎缩']`、不带共享标识、note 不变，另一处不动）、第 2 例（正样本 note：存下的字串并成一个、note 不变）；单测管认哪个原子、两个原子挨着、Ctrl+Z。
- `all to text`：e2e 第 3 例照票面预置（当前 pattern 两条反馈、其中两处共享一行；一张正样本；别的 pattern 一条反馈；一条盲看标记）：确认行 `group 2 · samples 1 · other_patterns 1 · blind_kept 1`；confirm 后从临时后端重读：盲看标记之外各处都没有这个原子、各行的字逐字不变、共享的那一行各处仍一样且共享标识与行首不变、`violations` 为空、没有被拒的批次；提示列表（打触发字 `[`）里这个原子的处数是 1；侧栏那一组没了，A、B 的第一行按共享标识成一组，A 的第二行自成一组。
- `undo`：重读后各处逐条和退回之前完全一样，那一组回来；再退一次点 `ok`，没有 `undo`。
- 面板开着：反馈面板开着时 `all to text` 是灰的、悬停写 `save or close first: the feedback panel …`；单测另核 sample note 有没存的改动时一样，`confirm` 与 `undo` 同样点不了。（离开 compare、换股时反馈面板本来就关掉，annotate 下不会有看不见的面板挡着。）
- 前端构建 `npm run build` 通过；前端单测 165 个文件 2400 例全过；e2e 17 个 spec 比基线没有新增失败（唯一失败的 feedback-atoms 第 1 例在基线 20c1a09 上同样失败，见下）；全量 `run_suite.py run`（6499cab）`ok=206 known=5`、没有新失败；改动新加的行里 `docs/research` 只出现在两份审查报告「没有引用它」的陈述里。

**执行者定下的做法（`detail`，不改 spec）**

- 光标夹在两个挨着的原子中间时，`to text` 退回前面那个（同 Backspace 整个删的那个）。待验证 · 用起来。
- `to text` 没加快捷键（票没要；`to atom` 的 Alt+M 不变）。
- 「正样本 note 开着没存」读成「选中的 sample 的 note 有没存的改动」：选中一个 sample 时它的草稿一直在，按「草稿在」算会让按钮几乎总是灰的。没改动的那份草稿在 confirm、undo 之后按存下的重开（不然草稿里还带着原子，一存又写回去）。
- 同一个理由扩到 `confirm` 和 `undo`：面板开着时它们也点不了（undo 一样会改掉面板草稿底下的原话）。
- undo 只换回现在还是退回后那样的行（之后又改过的行、删掉的记录不动，同撤销删除「之后做的修改都保留」）；换回的一行带共享标识时，之后又挑来共享这一行的别处一起换回，否则那几处不一样、整批被拒。
- `to text … undo` 和 `deleted … undo` 是同一份「最近一次」：退回之后再删东西，换成那次删除；删了之后再退回，换成这次退回（说明书写明了）。
- 负样本的 note 也算进 `samples`、一起退回：后端存储对样本的 `lines` 不分正负（`path2_web/annotation/store.py` 的 sample 可选键），sample 的 note 编辑器正负共用；不退的话这个原子留在提示里，「从提示里消失」做不到。spec 审查说「后端只许正样本带 lines」，核过不对，没照改注释。

**改了的共享机制**（核过未开始的票 30，没有条文变假，不改）

- `annotate/model.ts` 新加 `copyBody`，`copyAnnLine` 改用它（行为不变）。
- `stores/annotation.ts`：新 `lastToText`、`atomToText`、`undoToText`；`commitDeletion` 记下删除时清掉 `lastToText`，`pump` 里保存没成、或没什么可改时清掉 `lastToText`（同 `lastDeletion`）。
- `components/LinesEditor.vue`：工具行多 `to text`（`<tid>-unmark`）；`mark` 改走和 `to text` 共用的 `setAtoms`（行为不变）。票 30 的 `places n` 放在这一行，`to text` 右边。
- `components/FeedbackPage.vue`：原子组组头第一行末尾多 `all to text`（`feedback-group-to-text`），组头下可出确认行（`feedback-to-text-confirm`）；票 30 的组头 `places` 放在 `all to text` 旁边。
- `components/AnnotationNotices.vue`：多一行 `notice-to-text`。
- 新模块 `stores/openDrafts.ts`（开着没存的面板与它的悬停）、`annotate/atomToText.ts`。

**代码审查**（两份报告在 evidence/29）

- 规范轴：修了 `Touched` 的说明与字段对不上、两处悬停措辞（`confirm` 的中文写出 `undo`、sample note 那一项两版对齐）、复制原话抽成 `copyBody`、退回记录改在 `currentLines` 上算、`LastToText` 去掉重复存的原子字、标原子与退回共用 `setAtoms`、确认行代码里的 `here` 改叫 `group`（和界面一致）、`askToText` 补说明。没改的两条：FeedbackPage 与 AnnotationNotices 各有一行「改完重开 sample note 草稿」——每处一行、前面的「点不了」判断属于各自的界面，抽出去不更清楚；`lastDeletion` / `lastToText` 合成一个——要改撤销删除的全部读写处，超出本票，两者互清只在 store 两处和 `pump`，已写进 store 模块说明。
- 需求轴：没有缺失、没有做错；超出票面的几处见上「执行者定下的做法」。它问的 ff180bb：基线 20c1a09 上同一例同样失败（843d7c0 起「突破」画成特征名、悬停写定义），不是 `to text` 挤动布局，是顺手修。

**改了票外的测试**

- `path2_web_ui/e2e/feedback-atoms.spec.ts` 第 1 例：离开原子后鼠标落点从左 40px（落在特征名「突破」上）改到左 6px（普通字「续」）。基线上就失败，843d7c0 引入。

**新上的界面固定文字与悬停**（给用户过目，未安排人审）

- 编辑器工具行 `to text`；悬停：`to text：把光标挨着（或落在上面）的那个原子退回普通文字，字不动（Ctrl+Z 恢复成原子）。光标没挨着原子时是灰的。`
- 原子组组头 `all to text`；悬停：`all to text：把这个原子在所有用到它的地方（所有 pattern 的 feedback、sample 的 note）一起退回普通文字，字不动；盲看标记改不了，照原样留着。先列出各处的数、问一下；最近这一次可以撤销`
- 确认行：`group n`（这一组列着的处数（当前 pattern 的 feedback））、`samples n`（note 里用着这个原子的 sample 数（不分 pattern））、`other_patterns n`（别的 pattern 里用着这个原子的 feedback 数）、`blind_kept n`（用着这个原子的盲看标记数：盲看标记创建后不能改，照原样留着这个原子）；`confirm`（在这些地方一起退回普通文字，一批存完（图上方有 undo））、`cancel`（不改）。
- 图上方一行：`to text <原子> places n undo ok`；悬停：整行「最近一次 all to text：这个原子在所有用到它的地方退回了普通文字（盲看标记照原样留着）」、`places`「改了的处数（feedback 与 sample）」、`undo`「在那几处恢复成原子（之后又改过的行不动）」、`ok`「收起；这次 all to text 就不能再撤销了」。
- 点不了时：`先存或关掉：feedback 面板、cut 面板、选中的 sample 的 note 里没存的改动（它的草稿是按打开时存下的原话取的，这时改了原话就和它对不上）`（只列开着的那几样）。
- 英文版两版齐全，见代码。截图：evidence/29 的 `atom-to-text-panel.png`、`atom-to-text-confirm.png`。

**旧 spec `.scratch/annotation-path2/spec.md` 的新文字**

- 6.13「怎么点」那条，「Ctrl+Z 撤回（撤销只撤原话，不撤行首）。」之后加：「光标挨着原子（或选中整个原子）时点 `to atom` 旁边的 `to text`，这个原子退回普通文字，字和光标都不动，记一步撤销；这一行和别处共享时，存的时候照共享的规矩问 `all` / `only this`（12-06 加，`.scratch/feedback-atom-concept/spec.md` 第 1 节「原子退回普通文字」）。」
- 「侧栏 `feedback` 页」新加一条（在「以后盲看标记也进这一页」之前）：「原子组的组头另有 `all to text`（12-06 加，`.scratch/feedback-atom-concept/spec.md` 第 7 节）：把这个原子在所有用到它的地方（所有 pattern 用户自己挑的反馈、sample 的 note）一起退回普通文字，字不动；点了先在组头下出一行确认，分开写这一组列着的（`group`）、sample 里的（`samples`）、别的 pattern 里的（`other_patterns`）、盲看标记里的（`blind_kept`，盲看标记不能改，照原样留着）各几处，`confirm` 后一批存完（共享的一行各处同一批改，改完仍一样），图上方出一行 `to text … undo`，可撤最近这一次（另写一批换回，之后又改过的行不动；和 `deleted … undo` 同一份「最近一次」），点 `ok` 或刷新后撤不了；反馈面板、`cut` 面板开着，或选中的 sample 的 note 有没存的改动时，按钮、`confirm` 与 `undo` 都点不了；」
- 「检查」的界面（e2e）一条，补认那句之后加：「`to text`：反馈面板与正样本 note 上光标挨着原子才点得了，点后高亮层里没了这个原子、字不变，Ctrl+Z 恢复，共享的一行存时问 `all` / `only this`，存下的字串并成一个；`all to text`：确认行分四类的处数对，确认后重读标注盲看标记之外各处都没有这个原子、原话逐字不变、共享的一行各处仍一样且共享标识不变、后端不拒收，提示列表里只剩盲看那一处，侧栏那一组没了，`undo` 后逐条换回、`ok` 后没有 `undo`，面板开着时点不了；认哪个原子、改哪几处与撤销由单测管；」
- 「说明书」一条末尾改为：「……想说「还该有另一次」改用拨日期、现象时段或原话；原子标错了用 `to text` 退回一处，整个原子不该有用侧栏组头的 `all to text`（先看确认行里用在几处，盲看标记留着，可撤最近一次）。」
- 说明书 `.scratch/annotation-path2/manual.md`：「原子只能整个删」之后新加一条「退回普通文字（`to text`）」；「侧栏 `feedback` 页」那一条末尾加 `all to text` 的用法（确认行四个数、confirm / cancel、undo / ok、面板开着点不了）。

**写到共享位置的东西**：没有。e2e 只写临时标注目录；`annotations/` 没碰。worktree 里 `configs/path2_web.yaml` 的临时端口已改回。

- 未安排人审：确认行与 `to text`、`all to text`、撤销那一行的文字读起来顺不顺（上面列着）；负样本 note 里的这个原子也一起退回、算进 `samples`。原因：没有后续票建在它上面，界面文字不对只改文字。

## Comments

- 2026-12-06 调度会话：用户 2026-12-06 访谈后定下、同意开票。人审：不设闸。未安排人审：确认行与两个按钮的文字读起来顺不顺（没有 build-on point；新上的界面固定文字与悬停列进完成记录给用户过目）。`Blocked by: none`，没有上游票要回头核。
- 2026-12-06 调度会话：票 30（同原子的对照窗）也改原话编辑器的工具行和侧栏 `feedback` 页的组头，两票不同时跑：先做本票，合回后再派 30。这是排期，不是技术前置。
- 2026-12-05 ticket-29：完成，合回 e6741c9。未安排人审：确认行与 `to text`、`all to text`、撤销那一行的文字读起来顺不顺（上面列着）；负样本 note 里的这个原子也一起退回、算进 `samples`。原因：没有后续票建在它上面，界面文字不对只改文字。
