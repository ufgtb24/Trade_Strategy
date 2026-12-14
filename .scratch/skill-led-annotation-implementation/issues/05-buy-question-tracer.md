# 一道「该不该买」的题走通：skill 摆上页面，他点答，skill 读回

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-05 @ worktree impl/05-buy-question-tracer
Blocked by: 02

## Purpose

用户不用在会话和页面之间来回切：skill 挑的买点题贴着图摆在页面上，他一点就答、可附一句话，答了的 skill 读得到；同时钉下题与回答怎么存——页面、会话、重放共用的接口。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§4.1（答题那一块、不设上限、没答的一直摆着、两轮之间也能答）；§4.2 前两种结束（他答了；「不问了」「先放着」，先放着的进待办）；§7.1「答题那一块」「页面上点的回答……由页面写进标注」；§3.2 题干写哪天、图上标出那一根、「不是这个毛病、但有别的毛病」的去处；用户故事 11～13、15、17～19。
- D3、D4、D14、D15、D19。

## Inherited Direction

- 共用执行边界全部。
- **题放轮次目录、只经会话侧脚本写，后端只读投影给页面**（D15）；**回答由页面写进标注**，记到秒、记哪台机器（D14、§7.1）；会话不写标注目录（§0）。防：会话改掉他手标的东西；同一件事两边各存一个值。
- **答「不是」的作答**，连同这一天 / 这一族和那句话，作为一条反馈出现在侧栏里、他能照常改；作答记录带来源标记，区别于他自己挑的 `picked`（D14）。防：skill 挑来问的日子和他自己挑的混在一起。
- **「这一天 / 这一族」缺省不选、必须点一个**（D4）。防：只这天不对时把他没说过的日子记成他说的；整族不对时逼他一天天写。
- 每道「该不该买」的题都有「不是这个毛病、但有别的毛病」的去处（§3.2）。防：逼他在不对的选项里挑。
- **没标过的买点题不标推荐**（§4.1，11-17 用户定）。防：推荐等于替他在他自己的话里挑一句。
- **D14、D15 标「接口」**：格式写进模块说明，后面的票照它加题型；定下后改要走用户问题。
- 新记录两台机器读得了、现有批次重放逐键不变（共用边界 10）。

## What to build

- 题的存法（D15）；会话侧命令：摆题、列没答的题、读回回答。
- 回答的存法（D14）：该不该买的作答；「不问了」「先放着」；时刻到秒、机器名。
- 后端：只读投影题与回答；写回答经 `store.py`。
- 页面答题那一块：跨轮常驻；按要紧排、后面的折起（D3）；每道贴着图、图上标出那一根；点「是 / 不是」，「不是」之后在同一处选这一天 / 这一族；可附一句话，能引用特征（用现有的引用写法）；每道能答「不问了」「先放着」；没标过的买点题不显示推荐。界面名用 D19 候选。
- skill 文字：references 里新写一份「题与回答」（摆题、读回、没答的接着摆），SKILL.md 索引一行。

## Scope and exclusions

- 其余题型在 06（选择题）、11（逐天读不出的题）、12（起草题）；「读成 X」在 10；进度一格在 07。
- 第三种结束（被他后来的话盖掉）在 13；脚本算的结束与走完时的检查在 15。
- 不做页面其余的简化（spec Out of Scope）。

## Acceptance criteria

- [x] e2e（临时后端 + 临时轮次目录 + 临时标注目录）：会话侧命令摆两道题 → 答题那一块按排序显示、图上标出那一根 → 一道点「不是」选这一族、附一句带特征引用的话，另一道点「先放着」→ 会话侧命令读回两条回答，时刻到秒、机器名都在；答「不是」的那条在侧栏里显示成反馈、能改。
- [x] 关掉页面再开、换一轮之后，没答的题照旧在。
- [x] 「这一天 / 这一族」没点时提交不了。
- [x] 没标过的买点题不显示推荐。
- [x] 现有标注副本重放逐键不变；旧版代码读到新回答记录时的行为按共用边界 10 写明（读得出，或明确报错、不读错）。
- [x] 题与回答的格式写进模块说明；后端单测、vitest、挑出的页面测试通过。
- [x] 未安排人审：答题那一块好不好答（贴着图、一点就答、读不读得懂）；原因：后面的票只经这份接口加题型，改摆法不用重做它们；上线后第一轮由 SL-V2 看。

## Validation responsibility

- 无收口；为 SL-V2、SL-V4 交付量得了的东西（没答的题数得出来）。

## 完成记录

合回提交 `71b8aa8d`（本票分支尖 `e7f841ee`）。全量与页面测试挑选在 `83865d26`（调度分支 `76943c4e` 合进来之后）上跑，之后只改了一个页面测试文件（单跑通过）和 `.scratch/` 下的证据。证据在 `evidence/05/`：`tests.md`（测试结果）、`compat.md`（兼容核对三节）、`replay-noq.brief.md` / `replay-q.brief.md` 与 `replay-questions.sh`（真跑 04 的重放；脚本是当时命令的留底）、`dump.py` / `write_new.py`（产生 `compat.md` 第 1、2 节的脚本）、`review-standards.md` / `review-spec.md`（两轴代码审查）、`questions-card.png`（答题那一块截图，临时后端）。

**做了什么**

- 题的存法（D15，接口）：新模块 `path2_web/annotation/questions.py`，格式写在模块说明。题放 `<轮次目录>/<pattern>/questions/<YYYY-MM-DD>-q-<机器名>-<n>.json`，一题一个文件；字段 `{schema, id, pattern, type, created, machine, rank, round?, text?}`，`type: buy` 另带 `{symbol, date, unannotated, about?, recommendation?}`。新题先写临时文件再硬链接成正式名，号带机器名、已存在就换号，两台机器不会撞、不会覆盖。读时格式版本更新、题型不认识、字段不对的文件逐个报出、其余照读。配置键 `rounds_dir`（缺省 `outputs/annotation_rounds`）。
- 回答的存法（D14，接口）：`path2_web/annotation/store.py` 加两样，格式写在模块说明「题带出的作答」「回答记录」。答「是 / 不是」存成一条反馈、`source: asked`，带 `question`（题号）与 `answer`（`pos` / `neg`，同盲看标记 answer 那一格的取值；`yes` / `no` 是题的选项名）；答「不是」的 target 是他点的 point / family，可带 `other`；之后能照常改、拖成 range、一行一行写。「不问了 / 先放着」存成新 kind `reply`（`{id, pattern, question, value: drop|later, note?}`）。一道题只留一个作答（整批拒收 `question_answered`；两台各答一次的读时列在 violations）。时刻与机器名不另存，取写它的那条操作（读回截到秒）。
- 会话侧命令 `.claude/skills/annotation-round/scripts/questions.py`：`place`（摆题）、`open`（还摆着的）、`answers`（每道题现在的作答，带到秒的时刻与机器名）。
- 后端：`GET /questions` 只读投影（附 `problems` 与悬停两版 `problems_bi`）；`/feedback/status` 把答「不是」的作答算进他的反馈。
- 页面：左栏找图清单加第四页 `questions`（答题那一块，跨轮常驻，页签上带没答的道数，PageUp / PageDown 挨个开题）。按 rank、摆题时刻、题号排，前 5 道摆开、其余折起（D3）；点一道落到那张图的 compare、当前日竖线停在题问的那天；`yes` / `no`（带 about 的多一个 `other`）/ `drop` / `later`，推荐的排第一、标 `rec`，没标过的买点不标；答 `no` / `other` 后同一格选 `point` / `family`，缺省不选、不选存不了（D4）；可附一句，写特征名就引用到它（`refs` 列出）；当前 app 那天不买时只能 `drop` / `later`；存后顶上一行 `answered … undo`。答「不是」的那条在侧栏 feedback 页显示成反馈（标 `asked`）、照常改。
- skill 文字：新写 `references/questions.md`（摆题、读回、没答的、题怎么结束）；SKILL.md 说明索引一行，「还没做出来的」里摆题那一行改成只剩 06 的其余题型。

**验收**

1. e2e `path2_web_ui/e2e/questions.spec.ts`（临时后端、临时轮次目录、临时标注目录）：命令摆三道题 → 按 rank 排、图上落到那天、推荐标 `rec`、没标过的买点不标 → 一道答 `no` 不选 point / family 存不了、选 `family` 附一句带特征引用的话存下，一道答 `later` → 命令读回两条，时刻到秒、机器名 `e2e` 都在 → 侧栏里那条显示成反馈（`asked`）、改了附话仍是 asked、题号不丢 → 刷新页面、轮次目录里多一个新 round 文件之后没答的那道照旧在 → 一个写坏的题文件（没标过的买点带了推荐）不当题摆、页尾 `unreadable 1` → undo 撤回作答、题摆回来。
2. 兼容（共用边界 10，`compat.md`）：现有标注副本（346 个批次）新旧代码 `read_annotations` 整个结果逐字节相同；旧代码读到新记录：作答报 `AnnotationFileError …多出 ['question']`，回答记录报 `kind 应为 … 实为 'reply'`，整个目录读不出、点名批次文件，不读错。
3. 重放（lead 要求）：真跑 04 的重放，A = 调度分支、B = 本票，旧 4 轮，轮次目录有无题文件各一次，处处「一样」，两次的原始输出逐字相同。**本票没有改定格与检查的输出。**
4. 测试（`tests.md`）：全量通过 206 个单元、已知失败 5 个单元，全是清单里登记过的；vitest 198 个文件 2836 个测试通过；页面测试挑中全部 57 个单元，通过 55、已知失败 1（清单已登记），失败 1：`e2e-columns` 因本票失败（见下条），改了它的期望后单跑 7 个全过。
6. 用户看得见的连带变化：左栏找图清单多了第四个页签 `questions`，页签那一行自己有约 256px 宽，所以内容窄的页（random 空页等）左栏最窄从 220 变成约 256；`e2e/columns.spec.ts` 里写死的 220 改成按「220 与页签那一行的宽度取大的」算。
5. 计数（共用边界 5）：本票验收不拿 spec 里的计数当判据，没有要重数的。

**改了的共享机制与先前结论（给后续票）**

- `store.py`：新 source `asked`、新 kind `reply`、一题一个作答；`EDITABLE_SOURCES`（picked、asked：可改、可删、能带 reference / issue / 行里的退出）；三分判法 `own_feedback`（他的反馈：picked 与答「不是」的作答）、`blind_mark`（盲看标记），答「是」的作答两样都不是。前端同名的 `isOwnFeedback` / `isBlindMark`（`annotate/model.ts`），页面上原来只认 picked 的地方（侧栏、图上反馈带、面板改与删、共享的一行、引用、找特征）改成按它们分。
- `feature_checks.py`：题带出的作答（答「是」「不是」都算）在按特征分组里暂归单列、不进「因它失败」。会话侧 `revision.py`、`round_checks.py`、`standardized.py` 没改，仍按 `source == "picked"` 认他的反馈，题带出的作答在那边当盲看标记读（实测：处理清单摘要、改版报告与「每一句都有去处」的取句照常出、不报错；答「不是」的那条不进 issue 一节，附了话的作答被列成要给去处的「盲看标记」）。前端 `annotate/hints.ts` 的来源标签反过来把作答全记成 picked（能不能共享另按 `isOwnFeedback`）。新骨架的 SKILL.md 与 `references/questions.md` 已是现行，合回后下一轮就能摆题：那一轮的处理清单与改版报告会把作答写成盲看标记、答「不是」的不进 issue 一节，会话读作答要以 `questions.py answers` 为准。写进了票 15、21 的 Comments，由 15 对齐。
- `config.py` 新键 `rounds_dir`；`/questions` 新路由；`/feedback/status` 把答「不是」的作答算进来（`api.py` 只调 `own_feedback`，不含走势语义）。
- `.claude/rules/ui-tip-bilingual.md`、`path2_web/tip_text.py`：后端 `_bi` 字段清单加 `/questions` 的 `problems_bi`，并把「形状原话两版原样带着」的例外扩到读不出的题文件。原例外的理由是「只在开发期出现」，而格式版本更新、题型不认识这两种在另一台机器正常使用时就会出现，套不上这条理由：en 档下悬停里的原因仍是中文。要两版得让 `problems()` 给出结构化的原因，本票没做；这条例外请用户认或否。
- 核对了用到这些的未开始票 06、07、10、11、12、13、14、15、16、21：条文仍成立；给 14（答「是」的作答现在什么都不算，算不算整天判断按 D13 在这里定）、15、21（会话侧仍按 picked 分）加了 Comments，没改条文。

**agent 默认（共用边界 8）**

- D3：首屏摆 5 道（`FIRST_SCREEN`，待验证 · 检查），先后由摆题时给的 rank 定；「逐天题排后、按反馈归组、能并的并」等逐天题（11）来了再做。
- D4：照默认（答「不是」后同一处两个按钮，缺省不选、必须点一个）。
- D14、D15：照接口钉下，格式在两个模块说明里。
- D19：用了 `questions`、`drop`、`later`；`wrong` 属票 10，没用。

**界面新词（25 上线前给用户过目，共用边界 7）**：`path2_web/GLOSSARY.md` 的 feedback 词条还写「来源记 `picked`」，现在答「不是」的作答（`asked`）也是 feedback，词条要不要改由用户定（没改文件）。页签 `questions`；侧栏反馈行的 `asked`；答题格里的 `about`、`other`、`rec`、`scope`、`refs`、`answered`、`unreadable`、`more`（`yes` / `no` / `point` / `family` / `note` / `save` / `undo` / `ok` 是已有用法）。数据字段：题的 `unannotated`、`recommendation`、`about`，作答的 `question`、`other`，kind `reply`。

**实施中自己改的**（实现上的选择，不是决策）

- 题文件放 `<pattern>/questions/` 子目录、文件名日期打头：`<pattern>/*.json` 是 round 文件，读各轮的代码按它扫；日期打头让重放按日期拷。
- code-review 后：特征分组里题带出的作答从「算 picked」改成单列（原先答「是」会被算成因它失败，处理清单里还会按 picked 的状态取它而出错）；可改来源改名 `EDITABLE_SOURCES` 并加 `blind_mark`（原 `OWN_SOURCES` 与 `own_feedback` 同叫 own 却是两个集合）；题字段 `recommend` → `recommendation`、`unlabeled` → `unannotated`（命名规则 1、3）；`/questions` 加 `problems_bi`；去掉读题失败时的灰字；注释按现在的判法改写；`isCurrent` 由题的 store 给出、两处共用；读回表「是」那一行改成不当成他放的正样本（D13 归 14）、「先放着」写明待办还没有记法时的去处。
- 存储里作答取值留 `pos` / `neg` 不随题改成 `yes` / `no`：反馈这种记录的 `answer` 那一格已经用 `pos` / `neg` 说「这天该不该买」（盲看标记），同一格一个名字。
- 没改的坏味道：`saveProblems` 连着两个布尔参数；`_seq_key` 与 `_seq` 形状相同但分处 store 与 questions 两个模块。
- 证据目录留着两个一次性脚本（`dump.py`、`write_new.py`）：实施票规则「Keep … the scripts that produced it」；路径改成参数。

**局限**

- 答题格里附的那句只认自动匹配（写特征名就引用），没有亲手标引用的编辑器；关掉了自动匹配的特征要在侧栏那条反馈的原话编辑器里标。
- 作答时刻取最后一次写那条记录的时刻：他之后在侧栏改了那条反馈，时刻就是改的时刻（「取晚的」要的正是他最后一次说的）。
- 「先放着」只留一条回答记录；进待办等票 08 的账本，交还时由会话照 `questions.md` 列出。
- 摆题命令不核对那天是不是当前 app 的买点日；页面上那天不买时只能答 `drop` / `later`。
- 页签上带没答的道数，这一行随之再宽几个字：内容窄的页上，题来了、答完了，左栏露出宽度会跟着变几像素。

**写到共享位置的**：主目录票 05、14、15、21 的票文件（锁内提交）。真标注、主目录轮次目录、`datasets/` 没写。临时源仓库与重放的临时 checkout 在 scratchpad 与 `~/.cache/annotation-replay/` 下（重放自己删）。

未安排人审：答题那一块好不好答（贴着图、一点就答、读不读得懂）；原因：后面的票只经这份接口加题型，改摆法不用重做它们；上线后第一轮由 SL-V2 看。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）。
