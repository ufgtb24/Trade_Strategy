# 后端：`/progress` 给出第几轮和那一轮改了几处，交还时存下「改了几处」

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-16 parallel-tickets ticket-01 @ worktree impl/01-progress-round-ordinal-and-changed
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

页头的流程导航能写出「这是第几轮」，流程面板能说出上一轮或这一轮改了几处，数和交还时说给用户的那个数是同一个。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「数据」节的「后端 `GET /progress` 加的字段」中 `ordinal`、`numbers_round`、`numbers_ordinal`、`changed` 四条，以及「`/progress` 不列的 pattern」一句；「『改了几处』怎么存下来」整节；「约束」的「后端是纯投影层」「合回时机」；「验收」的后端 pytest 前两项与「『改了几处』」一项。
- 现有代码：`path2_web/api.py` 的 `GET /progress`；`path2_web/annotation/round_step.py`（`round_paths`、`open_rounds`、`closing`，模块说明里的「认法只写一处」与存法约束）；`path2_web/annotation/version_diff.py` ①；`.claude/skills/annotation-round/scripts/check.py`（存交还记录那一步）；`.claude/skills/annotation-round/scripts/replay.py`。

## Inherited Direction

- **接口契约照 spec 定死**：字段名、类型、null 的时机、「从 1 数」「没有开着的轮时 = round 文件个数 + 1」「旧流程走完的轮（带 `.report.md`）也算」都照 spec 原文。票 08、09 照这份契约写前端，改契约要先问用户。
- **round 文件只用 `round_step.round_paths` 认**。防的是两处各认各的，页头和会话说两样（`round_step.py`「认法只写一处」）。
- **「改了几处」就是交还那几句里说的那个数**（`version_diff.py` ①：用户的反馈这一版状态变了的几条），由会话侧在交还时存、后端只读。防的是页面另算一个和会话说的对不上。
- **存法三条**（理由都在 `round_step.py` 模块说明）：轮次目录那一层不用 `.json` 结尾、不放日期打头的子目录（否则会被当成 round 文件）；重放拷一轮的文件时带上它；还没更新代码的那台机器读到它不报错（两台机器的代码版本可能不一致）。存在哪、什么格式由实施者定。
- **后端是纯投影层**：`/progress` 只读，不改任何文件，不含走势语义（CLAUDE.md 代码地图「边界红线」）。
- **合回时机**：本票改会话侧代码（`check.py`、`replay.py`，可能还有 `round_step.py`），只在没有开着的轮时合回。理由：annotation-round 的红线「开着的轮里不换规矩」，一轮进行中换了交还、计数的代码，这一轮前后就不是同一套规矩。
- 后端新加的说明句子另给 `_bi` 字段（`.claude/rules/ui-tip-bilingual.md`）。

## What to build

- `GET /progress` 每个 pattern 多给 `ordinal`、`numbers_round`、`numbers_ordinal`、`changed`，取值照 spec。
- 交还时（`check.py` 存交还记录那一步或它调用的代码）把这一轮「改了几处」存下来；`changed` 从这份记录读。还没交还的轮、旧流程的轮读不到，给 null。
- 重放拷一轮时把这份记录一起拷。

## Scope and exclusions

- 不碰 `fixes`（票 02）、不碰前端（票 08、09 用这些字段）。票 02 与本票并行，同样改 `/progress` 的处理函数和它的测试，合回时有冲突照常解。
- 不改四步的判法、不改交还流程本身，只在交还时多存一个数。
- 不给已经交还的旧轮补存这个数（它们就是 null）。

## Acceptance criteria

- [ ] pytest（临时轮次目录上构造）：`ordinal` 在开着的轮、第 1 步、第 2 步还没定格、有旧流程的轮四种情况下取值对；`numbers_round` / `numbers_ordinal` / `changed` 在交还前、交还后、旧流程的轮、一个 round 文件都没有四种情况下取值对。
- [ ] 交还后那一轮的「改了几处」存下来了，且和 `version_diff.py` ① 对同一轮算出的数相等（测试里两边各算一次比对）。
- [ ] 重放的副本里带着这份记录（`test_annotation_replay.py` 加一例）。
- [ ] 模拟还没更新代码的读法：用本票之前的提交（写进完成记录）的 `round_step` 读加了这份记录的轮次目录，不报错，认出的 round 文件、开着的轮与新代码一致。
- [ ] `/progress` 跑一遍前后轮次目录与标注目录的文件清单、修改时间不变。
- [ ] 本票改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/`，合回前跑按改动挑出的页面测试。
- [ ] 合回前在主目录跑 `uv run python .claude/skills/annotation-round/scripts/round_state.py`：有开着的轮就停在合回之前，照 parallel-tickets 的「停下或失败时」写暂停标记 `- 暂停 YYYY-MM-DD（parallel-tickets，等用户）：有开着的轮（pattern 与轮名），照合回时机约束等交还；恢复：用户说「继续 01」后重跑 round_state.py，确认没有开着的轮，再把调度分支合进来、跑全量后合回`（只是等，不写问题文件）；完成记录写明查的时间和结果。
- [ ] 改动文件里 grep `docs/research` 为空。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断的部分（数对不对由测试比对 `version_diff` 判明），不设人审闸。
