# 后端：`/progress` 给出修工具的两个数，和开轮说明共用一套认法

Status: ready-for-agent
Progress: in-progress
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

- [ ] pytest（临时仓库与毛病记录上构造）：recorded、只修不了一次的 unfixable、连着两次修不了的 unfixable、fixed 已生效与没生效、修的运行在跑时它起跑之后才 fixed 的、asked、declined 各一例，`fixing` / `to_merge` 计数对。
- [ ] 同一份毛病记录上，`brief` 列成待合的条数与说「还在修」的 N，分别等于 `/progress` 的 `to_merge` 与 `fixing`（一个测试里两边都跑）。
- [ ] 读不出的毛病记录：不计数，`fixes_problems` 与 `fixes_problems_bi` 有原因，`/progress` 其余字段照常。
- [ ] `/progress` 跑前跑后：本地 git 引用、毛病记录、说明记录、轮次目录都没变；测试里断言没有调用远端（如把 `fetch` 换成会报错的桩）。
- [ ] `test_annotation_tool_fixes.py` 原有测试全过。
- [ ] 本票改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/`，合回前跑按改动挑出的页面测试。
- [ ] 合回前在主目录跑 `uv run python .claude/skills/annotation-round/scripts/round_state.py`：有开着的轮就停在合回之前，照 parallel-tickets 的「停下或失败时」写暂停标记 `- 暂停 YYYY-MM-DD（parallel-tickets，等用户）：有开着的轮（pattern 与轮名），照合回时机约束等交还；恢复：用户说「继续 02」后重跑 round_state.py，确认没有开着的轮，再把调度分支合进来、跑全量后合回`（只是等，不写问题文件）；完成记录写明查的时间和结果。
- [ ] 改动文件里 grep `docs/research` 为空。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断的部分（一致性由同一份记录上两边比对判明），不设人审闸。
- 暂停 2026-12-16（parallel-tickets，等用户）：Q01——spec 对 fixing 的「即 brief 里的 N」与「包括」清单，在「修过一次没修好、这次开轮说明单说的那条」上给出不同的数，要用户定；其余已做完：standing 抽出、/progress 顶层 fixes、测试、两路审查与修改都在 impl/02-progress-tool-fix-counts（4a6aa0dc），代码暂取 Q01 推荐的 A；见 [Q01](../questions/Q01-fixing-count-said-unfixable.md)。恢复：用户答 Q01 后，选 A 不改代码，选 B 改 tool_fixes.Standing 的 fixing 与两条相关测试；再跑 round_state.py 确认没有开着的轮（2026-12-16 查时没有），把调度分支合进来、跑全量后合回。
- 放行 2026-12-16（parallel-tickets）：Q01 用户选跟说明里那句同数（spec「包括」条已按修订措辞改，代码不用改）
- 恢复 2026-12-16（parallel-tickets）：ticket-02 继续
