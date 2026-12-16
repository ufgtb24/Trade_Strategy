# 后端：`/progress` 给出修工具的两个数，和开轮说明共用一套认法

Status: ready-for-agent
Progress: done
Blocked by: none
Claimed: 2026-12-16 parallel-tickets ticket-02 @ worktree impl/02-progress-tool-fix-counts

本文件中所有项目内路径均相对 repo root。

## Purpose

用户在页头一眼看到工具有几条毛病还在修、几条修好了等他回「好」才合，这两个数和开轮时给他看的那段说明永远一致。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「数据」节「顶层再给」的 `fixes`、`fixes_problems`、`fixes_problems_bi` 全部条目（含「认法只写一处」）；「约束」的「后端是纯投影层」「合回时机」；「验收」的后端 pytest 中 `fixes`、「`brief` 与 `/progress` 一致」、「读不出的毛病记录」三项。
- 现有代码：`path2_web/annotation/tool_fixes.py`（`brief` 及它决定列不列成待合、算不算还在修的那段判断；`open_entries`）；`path2_web/annotation/fix_run.py`（`running_since`）；`path2_web/api.py` 的 `GET /progress` 与 `/questions` 的 `problems_bi` 写法。

## Inherited Direction

- **认法只写一处**：把 `brief` 里决定「这一条这次列不列成待合、算不算还在修」的判断抽成一个不写任何东西、不取远端的函数，`brief` 和 `/progress` 共用。防的是两处各认各的，一处改了另一处没跟上，页头和开轮说明说两样（同 `round_step.py` 的理由）。
- **`to_merge` 与 `fixing` 的口径照 spec 原文**：计哪些、不计哪些（asked、declined、unfounded、连着两次修不了的 unfixable 都不计），以及修的运行在跑时它起跑之后才改成 fixed 的那几条算在修。
- **`/progress` 不 `fetch`、不存说明记录、不记等回话；修的分支只看本地已有的引用。** 防的是一个只读接口在后台改仓库状态或卡在网络上。
- **读不出的毛病记录不计数**，原因进顶层 `fixes_problems` 与 `fixes_problems_bi`，写法同 `/questions` 的 `problems_bi`。
- **`fixes` 放在顶层，不放在 pattern 下**：毛病记录各 pattern 共用一份。
- **后端是纯投影层**（CLAUDE.md 代码地图「边界红线」）。
- **合回时机**：本票改会话侧代码 `tool_fixes.py`，只在没有开着的轮时合回。理由：annotation-round 的红线「开着的轮里不换规矩」。

## What to build

- 从 `brief` 抽出判断函数，`brief` 改为调用它，行为不变。
- `GET /progress` 顶层多给 `fixes: {fixing, to_merge}`、`fixes_problems`、`fixes_problems_bi`。

## Scope and exclusions

- 不改 `brief` 输出的说明文字、不改 apply / decline / revert 等写操作。
- 不碰每个 pattern 下的字段（票 01）、不碰前端（票 08、09）。票 01 与本票并行，同样改 `/progress` 的处理函数和它的测试，合回时有冲突照常解。

## Acceptance criteria

- [x] pytest（临时仓库与毛病记录上构造）：recorded、只修不了一次的 unfixable、连着两次修不了的 unfixable、fixed 已生效与没生效、修的运行在跑时它起跑之后才 fixed 的、asked、declined 各一例，`fixing` / `to_merge` 计数对。
- [x] 同一份毛病记录上，`brief` 列成待合的条数与说「还在修」的 N，分别等于 `/progress` 的 `to_merge` 与 `fixing`（一个测试里两边都跑）。
- [x] 读不出的毛病记录：不计数，`fixes_problems` 与 `fixes_problems_bi` 有原因，`/progress` 其余字段照常。
- [x] `/progress` 跑前跑后：本地 git 引用、毛病记录、说明记录、轮次目录都没变；测试里断言没有调用远端（如把 `fetch` 换成会报错的桩）。
- [x] `test_annotation_tool_fixes.py` 原有测试全过。
- [x] 本票改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/`，合回前跑按改动挑出的页面测试。
- [x] 合回前在主目录跑 `uv run python .claude/skills/annotation-round/scripts/round_state.py`：有开着的轮就停在合回之前，照 parallel-tickets 的「停下或失败时」写暂停标记 `- 暂停 YYYY-MM-DD（parallel-tickets，等用户）：有开着的轮（pattern 与轮名），照合回时机约束等交还；恢复：用户说「继续 02」后重跑 round_state.py，确认没有开着的轮，再把调度分支合进来、跑全量后合回`（只是等，不写问题文件）；完成记录写明查的时间和结果。
- [x] 改动文件里 grep `docs/research` 为空。

## 完成记录

合回：30f1437d（分支 `impl/02-progress-tool-fix-counts`，全量与页面测试在 094d7699 上跑；之后合进来的只有 `.scratch/` 下的改动）。

**做了什么**
- `path2_web/annotation/tool_fixes.py`：把 `brief` 里「这一条这次列不列成待合、算不算还在修」的判断抽成只读函数 `standing`（返回 `Standing`：会列进说明的、查到内部词没列的、待合的提交、这次新说到的批次清单变了的、`fixing`、给会话的注意行、读不出的毛病记录；`to_merge` 是列进说明的 fixed 条数）。`brief` 改为调它，只做写的那几件（拼说明、存说明记录、记等回话、把带内部词的那句记成毛病）。模块说明加「认法只写一处」一节。
- `GET /progress` 顶层加 `fixes {fixing, to_merge}`、`fixes_problems`、`fixes_problems_bi`（`path2_web/api.py` 的 `_tool_fix_counts`；仓库取本仓库主目录 `_main_checkout`，同命令行外壳）。
- `path2_web/annotation/fix_run.py` 加 `brief_inputs`：修的运行那一侧的两样输入（批次清单变了的那几次、本机正在跑的那次起的时刻），开轮命令与 `/progress` 共用；开轮命令照旧先补比（settle），`/progress` 不补。
- `path2_web/annotation/tool_bugs.py`：`Reading` 改存成对的 `unreadable`（文件名、原因），`problems` 变成由它拼出的属性，原值不变。
- 悬停两版清单：`path2_web/tip_text.py` 的例外清单、`.claude/rules/ui-tip-bilingual.md` 的后端清单补上 `fixes_problems_bi`。

**验收结果**
- 各状态计数：`tests/path2_web/test_annotation_tool_fixes.py::test_progress_fixes_follow_each_state`（recorded、只修不了一次的 unfixable——单说时不算、回过话后算，照 Q01 定的口径——、连着两次修不了、fixed 已生效与没生效、他没见过的 fixed、修的运行起跑之后才 fixed 的、asked、declined、unfounded）。
- 与开轮说明一致：`test_progress_fixes_equal_what_the_brief_says`，同一份记录上回话前、回话后、运行结束后各比一次（含批次清单变了的那次运行、正在跑的运行、句子带内部词的、会动他东西却没写会变什么的）。
- 读不出的毛病记录：`test_progress_fixes_skip_unreadable_records_and_report_them`。数不出时降级：`test_progress_fixes_degrade_when_git_cannot_be_read`。
- 只读：`test_progress_reads_only`——本地引用、HEAD、`git status`、轮次目录全部文件（含说明记录、运行记录、等回话记号、各 pattern 目录）前后逐字节相同；`tool_fixes.fetch` 与带 fetch / push / pull / ls-remote 的子进程都换成会报错的桩。
- `brief` 行为不变：`evidence/02/compare_brief.py` 与输出（基准 40870e8f，四个场景上说明正文、给会话的行、带内部词的、说明记录、再跑一次的结果、轮次目录全部文件逐字相同；唯一差别是场景里 `decline` 取墙上时钟写的那条 history 时刻，与 `brief` 无关）。`test_annotation_tool_fixes.py` 原有测试全过。
- 变异核对（一次性，不入库）：让 `/progress` 取远端、让它记毛病、让 `to_merge` 不去掉带内部词的、把 `fixing` 换成 Q01 的 B 数法，相应测试各自失败。
- 全量：`run_suite.py run` 在 094d7699 上 ok=225、known=5，失败的都是清单里已登记的已知失败（共用数据里没有 `datasets/pkls/`、throwback_v4 的期望值、path2 自含检查），没有新登记。
- 页面测试：`select_tests.py --manifest .test-suite-e2e --run` 挑中全部 64 个，ok=63、known=1（`e2e-miss-detection-walkthrough`，同样是共用数据里没有 `datasets/pkls/`，已登记）。
- 合回时机：2026-12-16 08:35（EST）在主目录跑 `round_state.py`，结论「新开一轮」，`tool_fixes.open_rounds` 为空——没有开着的轮。
- 改动文件里 grep `docs/research` 为空（两份审查报告原文里的路径已换成文字）。

**自定的行为（实施时取的，没有问用户）**
- 数不出（认不出主目录、git 出错或跑不起来、机器名不合格、读不了文件）时两个数当作 0，原因进 `fixes_problems`（两版：`fixes: cannot be counted, shown as 0: …` / `fixes：数不出，当作 0：…`），各 pattern 的步照常。
- 查内部词放过轮次目录里各 pattern 的名字与 node 名（并集）：页头不分 pattern，开轮说明按开轮的那个 pattern 放。给他看的那句只点了另一个 pattern 的 node 名时，`/progress` 与那次开轮说明会差这一条；只有一个 pattern 在走时两边完全一样（`test_progress_fixes_pass_node_names_of_listed_patterns`）。
- `/progress` 不取远端、不跑 `settle_answers`、不补比没跑完的修的运行：远端刚推上来的修改、他在页面上刚答的工具题、补比出来的批次清单，要等下一次开轮 `brief` 跑过才数进去。
- `fixes_problems` 只收读不出的毛病记录（`.bug`）；读不出的说明记录（`.brief`）不收，`brief` 照旧报给会话。

**审查**（两份报告在 `evidence/02/`）
- 改了：`standing` 去掉 `# check: none` 标记（它不是会拦人的检查，标 none 会让 rules.py 把对它的改动报成不受管）；`Standing` 只留 `fixing` 一个名字；修的运行那侧的输入收成 `fix_run.brief_inputs`；说明里不写还没做的页面行为。
- 没改：`api.py` 里 `bi(f"{where}: {why}", …)` 一行式的第三处——照 spec「写法同 /questions 的 problems_bi」，抽共用函数要动另外两个路由，不在本票；需求一路提的内部词并集差别与 git 出错降级——见上一节，代价小，留作已知差别。

**Q01**：用户 2026-12-16 选 A（跟说明里那句同数），代码不用改。

**改了的共享机制**：`tool_fixes.brief` 的内部结构（行为不变）、`tool_bugs.Reading` 的字段、`/progress` 响应多三个顶层键、`fix_run.brief_inputs`。核对未开始的 08、09：条文（`fixes` 取 `/progress` 顶层、为 0 不显示、`fixes_problems` 非空时 spec 没定就不加新样子）仍成立，不改。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断的部分（一致性由同一份记录上两边比对判明），不设人审闸。
- 暂停 2026-12-16（parallel-tickets，等用户）：Q01——spec 对 fixing 的「即 brief 里的 N」与「包括」清单，在「修过一次没修好、这次开轮说明单说的那条」上给出不同的数，要用户定；其余已做完：standing 抽出、/progress 顶层 fixes、测试、两路审查与修改都在 impl/02-progress-tool-fix-counts（4a6aa0dc），代码暂取 Q01 推荐的 A；见 [Q01](../questions/Q01-fixing-count-said-unfixable.md)。恢复：用户答 Q01 后，选 A 不改代码，选 B 改 tool_fixes.Standing 的 fixing 与两条相关测试；再跑 round_state.py 确认没有开着的轮（2026-12-16 查时没有），把调度分支合进来、跑全量后合回。
- 放行 2026-12-16（parallel-tickets）：Q01 用户选跟说明里那句同数（spec「包括」条已按修订措辞改，代码不用改）
- 恢复 2026-12-16（parallel-tickets）：ticket-02 继续
