# 特征化：保存时补建特征记录，全部特征自动匹配，`all to text` 连同关掉自动匹配

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-10 @ worktree impl/10-featurize-backfill-automatch
Blocked by: 09

## Purpose

反馈里标下来的说法从此就是特征：有记录、有编号，和画框用的是同一份清单；收回一个标错的说法时，它不会靠自动匹配原样回来。

## Source

- spec `.scratch/feature-unification/spec.md`：第 1 节；第 5 节「每个被主动引用的说法都有特征记录」「升级那一刻的同名」「重名的两条」；第 2 节「全部特征都参与自动匹配」；第 4 节 `all to text` 一条；第 8 节「特征页」；D9、D10（`to feature`）、D17、D34；第 13 节动作表前几行；第 14 节；第 16 节第 2、3 条；`FU-V3`、`FU-V5`；「上线时同步改 · 词表」里特征词条、引用词条、`GLOSSARY-MAP.md` 三条。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **补建由页面在保存时做，不由会话做；不做转换按钮；原话一个字不动**。防的是：系统里长期并存「按编号认」和「按字认」两种特征；会话改掉用户手标的东西。
- **现在叫、或还在的特征改名前叫过这个名字的不建**，照名字历史认（票 03）；**名字只被已删的特征叫过时，这次保存里亲手新标的照建，已经存着的不建**，显示没接上（spec 第 5 节，Q01）。「还在的特征改名前叫过」取名字历史里没删的特征以前叫过的名字，「只被已删的特征叫过」取已删特征的。防的是：盲看标记里的旧名、被并掉的名字被当成新说法另建，同一样东西悄悄分成两个；也防删掉空特征之后，同样的字再也建不出新的。
- **补建和「`all to text` 关掉自动匹配」必须同一张票上线**。防的是：原子一有特征记录就参与自动匹配，`all to text` 留下的字马上全被认回去，等于没法一次收回。
- **`all to text` 管这个特征**：主动引用全部退回普通的字、字留着，自动匹配从此关着，亲手标的照算；这个状态在特征上看得见、能重新打开；特征记录、框、属性、定义不动；盲看标记里的改不了、照原样留着。
- **全部特征都参与自动匹配**，不分有没有定义、画没画框、属于哪个 pattern。防的是：用户要记住哪些会自动认。
- **新版碰真标注目录之前，`FU-V3` 先在拷贝上过**（第 16 节第 2 条）。
- **侧栏组头现有的 `rename` 在票 15 合回前点不了**。它只换原话里主动引用的字、不动特征记录：补建之后再用它，下一次保存会按新字另建一个特征，原来那个留成空记录，一样东西被悄悄分成两个（spec 第 6 节「没升级的机器」说的同一种分裂）。
- 重名的记录读得出，存储规则不为此收紧；照 spec 第 0 节的前提不会出现，万一出现由会话摘要列出（D16，票 04），用合并并掉。
- **票 16 合回前，有主动引用的特征点不了 merge**（Q01，用户批准）：特征页现有的 merge 只改框；对一个只有引用、没有框的特征点它（比如本票补建出的那些），那一批只有一条删除，原话里的引用都还写着被并掉的名字，照上面的补建规则从此显示没接上，这次合并也拆不回。和组头的 `rename` 一样先关掉，票 16 合回再开。

## What to build

- 页面每次保存时，把「被主动引用、却没有特征现在叫、也没有还在的特征改名前叫过这个名字」的说法各建一条只有名字的特征记录，和那次保存同一批；名字只被已删的特征叫过的，这次保存里亲手新标的照建，已经存着的不建。
- 特征页列出全部特征，含只有名字的。
- `all to text`（现有的组头入口照留）：
  - 确认行分开写明各类各几处（现有做法），确认后主动引用全部退回，并把这个特征的自动匹配关掉；
  - 可撤，撤回时引用和开关一起恢复（D17：和删除、改名共用「最近一次」）；
  - 特征页和组头显示 `auto_match: false`，点它重新打开；开着时不显示（D9）。
- 特征页上有主动引用的特征，它自己的 merge 置成点不了，悬停写明：要连原话里的引用一起换，等带引用的合并做好（票 16）再开（中英两版）；没有主动引用的照旧能 merge。
- 侧栏组头的 `rename` 置成点不了，悬停写明：改名要连特征记录一起改，等特征改名做好（票 15）再开。
- 新版第一次读到「旧版里标的原子和某个已有特征同名」时出一条提示，列出特征名和处数，不拦（D34）。
- 按钮 `to atom` 改成 `to feature`；这一带悬停里的「原子」照 D10 换。
- 在现有标注的拷贝上验 `FU-V3`、`FU-V5`。
- 文字（随本票改，照 spec「上线时同步改」的定稿照抄）：
  - `path2/GLOSSARY.md` 特征词条整条换；
  - `path2_web/GLOSSARY.md` 原子词条整条换成引用（「pattern 定义」那半句留给票 17），并把现行文档里指到它后面各词条的 `path2_web/GLOSSARY.md:行号` 改对；
  - `GLOSSARY-MAP.md`「命名规则」第 2 条；
  - `.scratch/feedback-atom-concept/spec.md`、`.scratch/annotation-path2/spec.md`、`.scratch/annotation-path2/manual.md` 里分到本票的各句（见 `../ticket-breakdown.md`「文档改写分到哪张票」）；
  - `.claude/skills/annotation-round/references/between-rounds.md` 里「页面上只有给框选特征才建得出」一句。

## Scope and exclusions

- 删空着的特征、特征页分段在票 11。
- 侧栏按特征分组在票 12（本票之后、票 12 之前，侧栏仍按主动引用的字成组，只有自动匹配的特征暂时没有组）；提示在票 13；对照窗在票 14；改名在票 15（本票只把组头的 `rename` 关掉，由票 15 接回）。
- pattern 定义里的主动引用在票 17：本票的 `all to text` 只管 feedback 原话和 sample 原话。

## Acceptance criteria

除注明的以外，都在临时后端加临时标注目录上验：

- `FU-V3`（现有标注的拷贝）：第一次保存恰好给现有的每个原子各建一条只有名字的特征记录（spec 量的是 9 条，名字见第 13 节动作表第一行；先重数）；所有记录的原话和主动引用逐字不变；再保存一次不再新增。
- `FU-V5`（同一份拷贝）：五种文字里自动匹配的各处和 spec 那一条逐处对得上（spec 量的是 19 处，先重数）；主动引用原样认回；派发的定义写到自己的不在内；对不上的逐处列进问题文件给用户。
- 一个写着旧名的主动引用（预置改过名的特征）：保存时不新建。
- 新标一个还没有的说法并保存：多一条只有名字的特征；没有新说法时保存不建。
- `all to text`：确认行各类处数对；之后新写的同样的字没标时不算、亲手标了才算；特征上显示 `auto_match: false`，点了重开后没标的字又照认；撤销后引用和开关都恢复；盲看标记里的原样留着。
- 两台机器各建了一条同名记录的状态读得出、页面不报错。
- 侧栏组头的 `rename` 点不了，悬停有说明（中英两版）。
- 有主动引用的特征 merge 点不了，悬停有说明（中英两版）；没有主动引用的照旧能 merge。
- 盲看标记里写着一个只被已删特征叫过的名字（预置）：保存时不建。
- 升级同名提示一例：预置旧版标的原子和已有特征同名，第一次读到时列出特征名和处数。
- 按钮是 `to feature`；新上的固定文字与悬停中英两版列进完成记录。
- 词表与文档照定稿改了；指到 `path2_web/GLOSSARY.md` 行号的现行文档逐处核过。
- 共用例句表两边照样逐处相同。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：用起来顺不顺手、`auto_match: false` 的标示看不看得清；原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V3`、`FU-V5`：本票是家，合回前在现有标注的拷贝上验。`FU-V3` 不过不合回；`FU-V5` 不过照 spec 那一条开问题文件。
- `FU-V8`：本票交付引用词条，是家；由上线后第一轮 annotation-round 起验。

## 完成记录

2026-12-06 ticket-10。合回：`eae17e8af6e8dd8fefc01d6291a91757b8f8e65f`（分支 `impl/10-featurize-backfill-automatch`；全量、构建和 `FU-V3` 重跑都在 `2f19879` 上，之后只改了 `.scratch` 下的测试记录）。证据在 `evidence/10/`：`FU-V3` 的页面保存脚本 `fu_v3_page_save.spec.ts` 与结果 `fu_v3_result.json`；`FU-V5` 的数法 `fu_v5_count.py`、前端逐段复核 `fu_v5_cross_check.ts` 与两边输出 `fu_v5_backend.txt`、`fu_v5_frontend.txt`；截图 `same-name-notice.png`、`all-to-text-confirm.png`、`feature-auto-match-off.png`；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**合回之后要告诉用户的（Q02 定的做法，这里重说一遍）**
- 合回后第一次保存（随便存点什么都算）会新增 9 条只有名字的特征：阶跃阶段涨幅过大、稳定、大阴线、回吐比例太大、持续阴跌、阶跃上涨耗时较久、持续放量、进入平台以来已经经历大幅上涨、连续阴线。原话、主动引用、框、现有 7 个特征都不变。这个数在合回前用 `read_annotations` 只读重数过一次：现有 7 个特征、名字历史为空、9 个被主动引用的说法共 36 处，9 个全要补建。
- 全部特征从此参与自动匹配：原话里和特征名一模一样、没标的字开始画线并算数（今天 feedback 8 处：派发 7、底部平稳 1；pattern 定义 2 处、补建后特征定义 9 处由会话照算，页面上画出来在票 17、18）。
- pc：合回后把开着的标注工具关掉重开一次（页面会自己换新，后端不会）。
- 两台机器：upc 先更新到本次合回之后的 annotation-path2 再用；第一次保存只在一台上做，存完等 Syncthing 同步到另一台、那台的标注工具重开一次，再在那台上保存（两台各先存一次会各建一条同名的：照算同一个特征，但 `features` 页上多一条，而且两条都有主动引用，票 16 合回之前并不掉）。改名（票 15）等两台都更新之后再用。说明书「六」的「升级次序」「新版第一次保存先在一台上做」两段写的就是这些。

**看得到的做法**
- 保存时补建：页面每次保存，同一批里给「被主动引用、却没有特征现在叫、也没有还在的特征改名前叫过」的说法各建一条只有名字的特征（`{id, name}`）。只被已删的特征叫过的名字：这一批里亲手新标的照建，已经存着的不建；字首尾带空白的不建；按股票、feedback 先于 sample、再 pattern 定义各行的先后排。编号在动作发生时取定（见「本票自己定的」）。
- `all to text`：同一批把这个说法指的特征的自动匹配关掉（特征上存 `auto_match: false`），确认行多一项 `auto_match → false`（已经关着时不写）；撤销时引用和开关一起恢复。图上方的通知行多一项 `auto_match: false`。这个说法还没有特征记录、也没有特征叫过它时（新版第一次保存之前），同一批建一条带 `auto_match: false` 的。
- `auto_match: false` 在 `features` 页的特征上和侧栏那一组的组头下各显示为一个按钮，点了重新打开（同名的几条一起开）。
- `features` 页：有主动引用的特征（盲看标记里的、照名字历史认出的旧名也算）merge 点不了，悬停写明处数和原因；没有的照旧能 merge，也能被并进有主动引用的那个。
- 侧栏组头的 `rename` 点不了，悬停写明原因。
- 原话编辑器按钮 `to atom` 改成 `to feature`；这一带的悬停照 D10 改说特征、主动引用、引用。
- 升级时的同名提示（D34）：新版在这个浏览器第一次读到标注时，若旧版标的说法和一个已有特征（有框、属性或定义的）同名，图上方列 `same_name ×n`、各特征名与 `places n`，点 `ok` 收起、这个浏览器里不再显示。今天的真标注里是 0 处（9 个说法都不是现有 7 个特征的名字），pc 合回后第一次打开不会出现；upc 的浏览器到它第一次打开新版时才数，那时 pc 上若已给补建的特征画了框或写了定义，upc 会把那几处列出来一次（见「本票自己定的」D34 的限制）。

**验收逐条**（除注明的以外都在临时后端加临时标注目录上）
- `FU-V3`：真标注的只读拷贝（325 个批次文件），走真的页面保存；先在审查前跑过一次，审查修正改了补建收集名字用的函数，又在 `2f19879` 上用重新拷的一份（内容指纹与第一次相同）重跑，结果逐键相同。第一次保存补建 9 条只有名字的特征，名字与 spec 第 13 节动作表第一行一致；原来 7 个特征、全部 53 条记录、pattern 定义逐字不变；再存一次那批只有 pattern 那一项、不再新增。见 `fu_v3_result.json`。
- `FU-V5`：同一份拷贝上照认引用的规则数。自动匹配合计 19 处：feedback 8（派发 7、底部平稳 1）、sample 0、pattern 定义 2（放量 1、站上新平台 1）、特征定义 9（放量 4、持续阴跌 2、稳定 2、回吐比例太大 1）、框的 note 0；派发的定义写到自己的 8 处不算；主动引用认回 36 处（feedback 34、sample 2），没接上的 0 处；前端规则在全部 28 段上逐段复核，不同 0 段。和 spec 逐处对得上，没有要开的问题文件；后端计数在 `2f19879` 的重跑拷贝上再数一次，逐字相同。注：这是用两边认引用的函数在存下的拷贝上数的，不是从页面画线读的。
- 写着旧名的主动引用（预置「稳定」改名「企稳」）保存时不新建；盲看标记里只被已删特征叫过的「连续阴线」不建；两条同名「平台」（两台各建一条的样子）读得出、页面不报错、不再建：e2e `feedback-featurize.spec.ts` 第 2 条，另有单测 `annotate.feature-records.spec.ts`。
- 新标一个还没有的说法并保存多一条只有名字的特征，只改字再存不再新增：同文件第 3 条。
- `all to text`：确认行各类处数对（group 2 · samples 0 · other_patterns 0 · blind_kept 1 · auto_match → false）；之后新写的同样的字没标时不画线、亲手标了才画；特征上显示 `auto_match: false`，点了重开后没标的字又画线；撤销后引用和开关都恢复；盲看标记原样：同文件第 5 条，另有 `feedback-atom-to-text.spec.ts`、单测 `components.feedback-page.spec.ts`。
- 侧栏组头 `rename` 点不了、有中英两版悬停；有主动引用的特征 merge 点不了、有悬停，没有的照旧能 merge：同文件第 4 条，单测 `components.feedback-page-rename.spec.ts`、`components.features-mentions.spec.ts`。
- 升级同名提示一例：同文件第 1 条（截图 `same-name-notice.png`），单测 `components.annotation-notices-same-name.spec.ts`。
- 按钮 `to feature`：`feedback-atoms.spec.ts`、单测 `FeedbackPanel.spec.ts`。
- 词表与文档照定稿改了；指到 `path2_web/GLOSSARY.md` 行号的现行文档逐处核过（引用词条比原子词条多一行，其后各词条的行号加一，`line-heads.md`、`manual.md`、`annotation-path2/spec.md`、`feedback-atom-concept/spec.md`、`feature-unification/spec.md` 里的都改了）。
- 共用例句表两边照样逐处相同：全量里两边的例句表测试都过。
- 构建、类型检查、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的已知失败。没跑成的两处：`columns.spec.ts:428`（直接请求 `localhost:8001`，即平常开着的后端，为不碰用户的工具不对着它跑）、`shift-pair-feedback.spec.ts`（写死端口 5171 和一份旧扫描文件，同样只能对着平常的工具跑）；两处都不经过本票改的代码。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：`to feature`（原 `to atom`）；`auto_match: false`（`features` 页特征上、侧栏组头下的按钮，图上方通知行）；`auto_match → false`（`all to text` 确认行）；`same_name ×n`、`places n`、`ok`（升级同名提示）。
- `auto_match: false` 按钮：`auto_match: false — words equal to the name of this 特征 count only where you marked them by hand. Click to turn its 自动匹配 back on: such words count again without marking` / `auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：没标的同样的字又照算`
- 确认行 `auto_match → false`：`auto_match → false: confirming also turns off the 自动匹配 of this 特征: the same words left unmarked no longer count; words you mark by hand later still count. The features page shows auto_match: false and can turn it back on; undo turns it back on too` / `auto_match → false：确认后这个特征的自动匹配也关掉：留下的同样的字不再算它；以后亲手标的照算。features 页上显示 auto_match: false，点它能重新打开；undo 也会一起打开`
- 通知行：`all to text` 一项改为 `the last all to text: the 主动引用 with these words were turned back into plain words in every place (blind marks kept them), and the 自动匹配 of their 特征 was turned off` / `最近一次 all to text：这几个字的主动引用在所有地方退回了普通文字（盲看标记照原样留着），它们那个特征的自动匹配关掉了`；`auto_match: false` 一项 `auto_match: false — the 特征 now counts only where marked by hand; undo turns its 自动匹配 back on` / `auto_match: false：这个特征现在只有亲手标的才算；undo 会把自动匹配一起重新打开`；`undo` 一项 `bring the 主动引用 back in those places (lines changed since then are left as they are) and turn the 自动匹配 of their 特征 back on` / `在那几处恢复主动引用（之后又改过的行不动），并重新打开它们那个特征的自动匹配`。
- 升级同名提示：`same_name: in these places words you marked by hand (主动引用) have the same name as a 特征 you already had, so they count as that 特征 (same name, same 特征). Nothing was changed; if they are not the same thing, take those places out with to text` / `same_name：这几处你亲手标的字（主动引用）和你已有的一个特征同名，所以算到了那个特征上（同名就是同一个特征）。什么都没改；不是同一样东西的话，用 to text 把这几处退掉`；`places n`：`places that count as this 特征 this way (feedback, samples, blind marks)` / `这样算到这个特征上的处数（feedback、sample、盲看标记）`；`ok`：`seen; do not show this again in this browser` / `看过了；这个浏览器里不再显示`。
- `features` 页 merge 点不了：`merge: off for this 特征 for now. In your own words it is marked by hand (主动引用) at n places; a merge now only changes boxes, so those words would keep the old name, no longer connect to any 特征 and could not be split back. It comes back when merging can change those words too (ticket 16). Other 特征 can still be merged into this one` / `merge：这个特征暂时不能并进别的。原话里有 n 处亲手把字标成了它（主动引用）；合并现在只改框，那几处的字还写着被并掉的名字，从此接不上任何特征，也拆不回。要连原话里的引用一起换，等带引用的合并做好（票 16）再开。别的特征照样能并进它`
- 侧栏组头 `rename` 点不了：`rename: off for now. It would only change the words you wrote, not the 特征 record, so the next save would make a new 特征 from the new words and split one thing into two. A rename has to change the 特征 together; it comes back when renaming a 特征 is done (ticket 15)` / `rename：暂时点不了。它只换原话里的字、不改特征记录，下次保存就会按新字另建一个特征，一样东西被分成两个。改名要连特征记录一起改，等特征改名做好（票 15）再开`
- 侧栏 `all to text` 与 `confirm` 的悬停各加一句关掉自动匹配：`Also turns off the 自动匹配 of its 特征, so the words left do not count again by themselves.` / `同时关掉它那个特征的自动匹配，留下的字不会再被自己认回去。`；`turn it back into plain words in all these places and turn off the 自动匹配 of its 特征, saved in one batch (undo is at the top of the chart)` / `在这些地方一起退回普通文字，并关掉它那个特征的自动匹配，一批存完（图上方有 undo）`
- 原话编辑器一带改说特征、主动引用、引用（全文见合回后的 `LinesEditor.vue`，节选）：
  - `to feature`：`to feature (Alt+M): mark the words you selected in a line as the 特征 with this name (a 主动引用), to pick again at other places; if there is no such 特征 yet, saving makes one with only the name. Its words cannot be edited afterwards, only deleted whole.` / `to feature（Alt+M）：把你在一行里选中的字标成叫这个名字的特征（主动引用），可以在别处再挑来用；还没有这个特征的，保存时就建一个只有名字的。标完里面的字就改不了，只能整个删。`，后接 D6 那句 `Mark as a 特征 what can be seen on the chart; write why it is bad in this place's own words` / `标成特征的是图上看得见的东西；为什么不好，用这一处自己的话写`
  - 灰底上：`主动引用: these words are marked by hand as the 特征 with this name, to pick again at other places. Its words cannot be edited, only deleted whole (Backspace / Delete next to it; Ctrl+Z brings it back).` / `主动引用：这几个字亲手标成了叫这个名字的特征，可以在别处再挑来用。里面的字改不了，只能整个删（在它旁边按 Backspace / Delete；Ctrl+Z 恢复）。`
  - `to text` 没挨着：`to text: with the cursor next to a 引用 (words marked by hand, or underlined words equal to a 特征名), make that one place plain words that do not count` / `to text：光标挨着一处引用（亲手标的字，或画着线、和特征名一样的字）时，让这一处退成普通的字、不算`；挨着主动引用、按下两种同样把「原子」换成「主动引用」。
  - `places`、`locate` 各态同样换成「主动引用」；`locate` 的整组处理只写 `all to text`。
  - D7 行首与现象时段的悬停：`引用 are read against the 现象时段; whole-span 引用 against the node` / `引用按现象时段读；说整段的引用按 node 读`
- 代码里新加的名字：testid `feature-auto-match`、`feedback-group-auto-match`、`feedback-to-text-auto-match`、`notice-to-text-auto-match`、`notice-same-name`（`-ok`、`-row`、`-feature`、`-places`）；store 动作 `reopenAutoMatch`、`ackSameName`，状态 `sameName`；纯函数模块 `annotate/featureRecords.ts`（`backfillNames`、`backfillOps`、`markedPlaces`、`featuresOfWord`、`wordIsNew`、`autoMatchOps`、`upgradeSameName`）；`ToTextRecord.auto`；浏览器本地存储键 `path2_web_ui.annotation.upgrade_same_name_seen.v1`。

**本票自己定的（detail）**
- 补建的编号：动作发生时（`commit`）按当时显示的状态算出这一批要补建几条、预留那么多序号；显示和保存跑同一个意图，再接上补建。保存时要补建的名字比预留的多（另一台同步来了新的），多出的留给下一次保存。意图本身不包一层，删除、退回的「最近一次」照旧按意图认。
- `all to text` 时这个说法还没有特征记录（新版第一次保存之前）：同一批建一条带 `auto_match: false` 的，编号在点的那一刻取定。理由：开关只存在特征记录上。
- D34 的做法：存储里分不出哪处是旧版标的，所以在这个浏览器第一次读到时数一遍、记在浏览器里；「已有特征」只算有框、属性或定义的（只有名字的多半是补建出来的）；列表为空时当场记下看过。限制：换一个浏览器或清掉浏览器存的东西会再数一次，那时新版里亲手标在已有特征上的也会被列进来（审查 spec 第 (c)4 条）。今天真标注里是 0 处。
- 词表引用词条照定稿逐字抄，只在「能主动引用」那一列里空出「、pattern 定义」（票 17 补上）；其余与定稿一字不差。
- 侧栏改字那一行（打新字、四类处数、`merge n`，confirm 交给 store 的 `atomRename`）的代码保留着，眼下没有入口；票 15 接回 `rename` 时可用可删。
- 悬停英文版里「引用」「主动引用」「自动匹配」照 D10 写中文术语；「原话」不在词表里，英文写 your own words。

**过渡期的样子（到后面的票为止）**
- 提示列表（`[` 弹出）在票 13 之前，左列 `atoms` 与右列特征列出同样的名字：补建之后每个说法都是特征，两列重复。
- 侧栏在票 12 之前仍按主动引用的字成组；只有自动匹配、没有主动引用的特征没有组。
- 页面上自动匹配的画线只在 feedback、sample 原话里；pattern 定义、特征定义、框的 note 里的在票 17、18。

**改了的现行文字**（节选；全文见合回后的文件）
- `path2/GLOSSARY.md` 特征词条整条换成定稿（行数不变）；`path2_web/GLOSSARY.md` 原子词条整条换成引用（见上一节）；`GLOSSARY-MAP.md`「命名规则」第 2 条表格与其后一句。
- `.scratch/feedback-atom-concept/spec.md`：Solution 第 1、3 条，User Stories 29、30、48；第 1 节「标字（主动引用）」；第 4 节改成「主动引用就是特征」、会话不建特征记录；第 7 节 `all to text` 加关自动匹配、`rename` 点不了；第 8、15 节；第 16 节节首注；agent 默认 D2、D5 的注、D6、D7（「引用按哪段读的悬停」，悬停实文）、D8；D12 写成作废并指到新 spec。
- `.scratch/annotation-path2/spec.md`：1.11（主动引用、`to feature`、自动匹配）；5.5 `selection` 页；6.5 盲看·存储；6.13 记录与 `{atom}`；特征页一节加 merge 点不了、只有名字的特征与 `auto_match: false`；侧栏 `rename` 点不了、`all to text` 关自动匹配；现象时段一节里 D7 的悬停跟着改说引用（原属票 19 的扫除范围，随悬停一起改）。
- `.scratch/annotation-path2/manual.md`：二、先认几个词（特征一行改、加引用一行）；② 放样本；⑤ 标成特征、特征名底下的线（自动匹配）、`to feature`、`all to text`、`rename` 点不了；侧栏 `all to text` 的 `auto_match`；「六」的「升级次序」加 `auto_match` 一句，新加「新版第一次保存先在一台上做」一段；现象时段一条里 D7 的悬停同上。
- `.claude/skills/annotation-round/references/between-rounds.md` 第 110 行：改成「页面上给框选特征、或在原话里把字标成特征都建得出；他既没画过框、也没在原话里标过的才建不出来」。

**审查**（两份报告在 `evidence/10/`）
- 已修：新写的悬停里的「原子」换成主动引用（通知行三条、同名提示），同名提示去掉「给其中一个另起名字」（改名带不上引用，这条建议会误导）；英文版的「原话」改成 your own words；页签照界面写 `features`；自动匹配在英文版写中文术语；D7 文档与悬停改说引用；说明书补「新版第一次保存先在一台上做」；词表引用词条改成只空出「pattern 定义」；注释里的开发史措辞；认主动引用的两处共用一个函数 `markedIn`；`setAutoMatch(fid, on)` 只有打开一种用法，收成 `reopenAutoMatch(fid)`；改名 `places` → `done`、`offOf` → `autoOffOf`。
- 没改的、各一句理由：`AUTO_MATCH_OFF_TIP` 在两个组件里各写一份——仓库没有共用悬停的模块，为一个常量新起模块不划算，侧栏组头那一份票 12 会重做；侧栏改字那一行的代码没有入口——票 15 接回 `rename` 时要用；`ATOM_WHAT` / `ATOM_HINT` 等名字——`atom` 仍是主动引用的内部存法（D8「`{atom}` 不改」），名字的扫除归票 19；`stores/annotation.ts` 一个文件为三件事改——它是页面全部标注动作的唯一入口，拆分超出本票；两份测试里各有一个小辅助函数——仓库的测试文件都自带辅助函数；悬停里写票号——票面明文要求写。
- `review-spec` 第 (c)4 条见上「本票自己定的」D34 的限制。

**改了的共享机制，核过的未开始票**：`model.ts` 的 `featureValue`（多写 `auto_match: false`、只和非空定义一起写 `definition_exits`）、`AnnFeature` / `AnnPattern` 类型（`AnnPattern` 多 `definition_lines`）；`stores/annotation.ts` 的 `commit` / 显示 / 保存在每个意图之后接上补建；`ToTextRecord.auto`；原话编辑器一带的悬停。核了 11～19，没有哪一条因此变得不对；改了票 16 一条（见下）。给后面的票：
- 给 11：删特征的那一批同样会接上补建；名字只被已删特征叫过的、已经存着的不建，所以删掉一个空着的特征不会被补回来。判断「空着」可用 `featureRecords.ts` 的 `markedPlaces`（含盲看标记和照名字历史认出的旧名）。
- 给 12：store 的 `atomToText(atom)` 在这个说法一处主动引用都没有时什么都不做，所以「只有自动匹配的特征点组头的 `all to text`」要另走按特征的一条（关开关可用 `autoMatchOps(r, [fid], false)`，记进 `ToTextRecord.auto` 让撤销一起打开）；组头下的 `auto_match: false` 一行眼下挂在原子组上，说法到特征用 `featuresOfWord`。
- 给 13：提示列表两列重复的过渡样子（见上）。
- 给 15：侧栏改字那一行与 `RENAME_OFF_TIP` 在 `FeedbackPage.vue`；`features` 页现有的改特征名不动主动引用，引用留着旧名、照名字历史认到改名后的特征（补建也不另建）。
- 给 16：`FeaturesPanel.vue` 的 merge 选择框按 `markedPlaces` 置成点不了（`mergeOffTip`），带引用的合并做好后去掉；票 16 的 What to build 补了这一条。
- 给 17：补建已经读 pattern 的 `definition_lines`，pattern 定义里标的说法保存时同样补建；`all to text` 的处数与退回（`atomToText.ts`）只管 feedback 与 sample；引用词条的「、pattern 定义」那半句由 17 补。
- 给 18：`featureValue` 只在定义非空时写 `definition_exits`。
- 给 19：悬停里余下的「原子」（侧栏 `all to text`、`places`、各计数的悬停等原有句子）与 `ATOM_*` 这类内部名字留给扫除。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只经 `read_annotations` 读，拷到会话暂存区验 `FU-V3`、`FU-V5`，合回前又只读重数一次；拷贝都已删。e2e 都用临时后端加临时标注目录；跑 e2e 的临时 playwright 配置（系统 Chrome、端口 5301）没入库，已删。

**未安排人审：** 用起来顺不顺手、`auto_match: false` 的标示看不看得清（截图 `evidence/10/all-to-text-confirm.png`、`feature-auto-match-off.png`、`same-name-notice.png`）；原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。本票合回时不再停下告知：票 09 合回前已把 spec 第 14 节整张表告诉用户。
- 待决 2026-12-06（parallel-tickets，ticket-03）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（Source、继承方向、What to build、Scope、验收；第二项「有主动引用的特征先关 merge」写进本票）。
- 放行 2026-12-06（parallel-tickets）：Q01
