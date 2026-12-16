# 后端：`/progress` 给出第几轮和那一轮改了几处，交还时存下「改了几处」

Status: ready-for-agent
Progress: done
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

- [x] pytest（临时轮次目录上构造）：`ordinal` 在开着的轮、第 1 步、第 2 步还没定格、有旧流程的轮四种情况下取值对；`numbers_round` / `numbers_ordinal` / `changed` 在交还前、交还后、旧流程的轮、一个 round 文件都没有四种情况下取值对。
- [x] 交还后那一轮的「改了几处」存下来了，且和 `version_diff.py` ① 对同一轮算出的数相等（测试里两边各算一次比对）。
- [x] 重放的副本里带着这份记录（`test_annotation_replay.py` 加一例）。
- [x] 模拟还没更新代码的读法：用本票之前的提交（写进完成记录）的 `round_step` 读加了这份记录的轮次目录，不报错，认出的 round 文件、开着的轮与新代码一致。
- [x] `/progress` 跑一遍前后轮次目录与标注目录的文件清单、修改时间不变。
- [x] 本票改到的 Python 测试与全量照实施票规则跑；改到 `path2_web/`，合回前跑按改动挑出的页面测试。
- [x] 合回前在主目录跑 `uv run python .claude/skills/annotation-round/scripts/round_state.py`：有开着的轮就停在合回之前，照 parallel-tickets 的「停下或失败时」写暂停标记 `- 暂停 YYYY-MM-DD（parallel-tickets，等用户）：有开着的轮（pattern 与轮名），照合回时机约束等交还；恢复：用户说「继续 01」后重跑 round_state.py，确认没有开着的轮，再把调度分支合进来、跑全量后合回`（只是等，不写问题文件）；完成记录写明查的时间和结果。
- [x] 改动文件里 grep `docs/research` 为空。


## 完成记录

- **合回**：`74c81c71`（`--no-ff` 合 `impl/01-progress-round-ordinal-and-changed` 进 `annotation-path2`）。本票之前的提交（分叉点）：`404a234c3f5b92c45be5bfeb2e39691b0a3fa314`。全量与页面测试测的是 `61ea7784`，之后合进来的只有 `.scratch/` 下的改动。
- **做了什么**：
  - `GET /progress` 每个 pattern 多给 `ordinal`、`numbers_round`、`numbers_ordinal`、`changed`（`path2_web/api.py`）。取法在 `path2_web/annotation/round_step.py` 的 `numbers`：round 文件只经 `round_paths` / `open_rounds` 认，不止一轮开着按最后一轮（同 `status`）。
  - 「改了几处」存在 round 文件旁的 `<R 去掉 .json>.changed.yaml`，内容 `{schema, pattern, round, changed, at, machine}`，先写临时文件再改名。由交还前的检查全过、存交还那几句之前存（`backlog.check` → `_save_changed` → `round_step.save_changed`），数取 `version_diff.feedback_changes(compare(...))` 的条数；`compare` 报 `ValueError`（比不出上一版）时不存、不拦交还。`/progress` 只在那一轮由交还记录（`.handback.md`）走完时读；记录读不出时 `changed` 为 null，原因进 `problems` / `problems_bi`（与读不出的步记录同一句，文字抽成 `_unreadable_bi`）。
  - 重放：`.changed.yaml` 进 `later` 集合，交还前的检查跑完后与 `.handback.md` 一起放进副本；前几轮的随「<这一轮>.」前缀一起拷。
  - `check.py handback` 存下交还那几句后多印一行：改了几处存下了多少，或没存。
- **验收**：
  - pytest：`tests/path2_web/test_annotation_round_step.py` 新增 5 个（`ordinal` 在没有 round 文件、第 1 步、第 2 步没定格、开着的轮、旧流程的轮、不止一轮开着；`numbers_round` / `numbers_ordinal` / `changed` 在交还前、交还后、交还了没存、旧流程、没有 round 文件；读不出与形状不对；记录不碰 round 文件与开着的轮的读法；路由的四个字段），原路由测试只改期望值；`tests/path2_web/test_annotation_backlog.py` 新增 2 个（与 `version_diff` ① 两边各算一次比对，数为 2；比不出上一版不存、交还那几句照存）；`tests/path2_web/test_annotation_replay.py` 新增 1 个（前几轮的记录进副本，这一轮的等交还前的检查之后放），原有一条断言随列表改写。
  - 旧代码读法：`evidence/01/old_code_read.py` 用 `404a234c` 的 `round_step` 读带记录的临时轮次目录，`round_paths`、`open_rounds`、`statuses` 与新代码全部一致，不报错（输出 `evidence/01/old_code_read.txt`）。
  - 只读：路由测试在跑 `/progress` 前后比轮次目录与标注目录下每个文件和目录（含目录本身）的修改时刻（纳秒）与大小，一致。
  - 真轮次目录只读核对（2026-12-16T13:10:51Z，只调读函数）：`numbers(new_step)` 为 ordinal 5、numbers_round `2026-12-11-1`、numbers_ordinal 4、changed null，与 spec 写的现状一致；目录列表前后相同。
  - 全量（`61ea7784`，`run_suite.py run`）：225 个文件通过，5 个文件共 8 条是已登记的旧失败（缺 `datasets/pkls/`、throwback_v4、self_contained），没有新失败。页面测试按改动挑出 64 个（改到 `path2_web/` 挑中全部）：63 个通过，1 个已登记（`e2e-miss-detection-walkthrough`，缺 `datasets/pkls/`）。
  - 合回时机：2026-12-16T12:58:20Z 与合回前 2026-12-16T13:12:10Z 两次在主目录跑 `round_state.py`，都没有开着的轮（new_step 四轮都已交还，结论是新开一轮）。
  - 改动文件里 grep `docs/research` 为空。
- **独立审查**：`evidence/01/review-standards.md`、`evidence/01/review-spec.md`。照审查改了：说明里不写还没实现的页头面板，改写成「GET /progress 读」；`_count` 改名 `_is_count`；`.claude/rules/ui-tip-bilingual.md` 的 `/progress` 那条补上读不出的改了几处记录；测试说明不指向票的证据。没改的坏味道与理由：
  - `status` 与 `numbers` 各取一次「最后一个开着的轮」：开着的轮的认法都经 `open_rounds` 一处，取最后一个只是下标；
  - `Numbers` / `numbers` 与 `backlog` 的 `numbers` 重名：在不同模块，名字照 spec 的 `numbers` 节与 `numbers_round` 字段；
  - `changed_of` 的形状校验与 `marks_of`、`opened` 相似：沿用本模块每种记录一个 `shape` 的写法，抽出来反而要多传参数；
  - `round_step` 多管一样记录：它本来就管 round 文件旁的交还记录、改版报告的认法，第几轮由 round 文件推；
  - `replay.py` 两处写字面量 `.changed.yaml`：重放同时跑两份代码，不从任何一份导常量，原有 `.handback.md`、`.steps.yaml` 也这样写。
- **需求审查报的「null 多出两种」**：提前结束的一轮、在还没更新代码的那台机器上交还的一轮，交还了也没有这个数（定格时没有 app 的一轮比不出上一版，代码里同样不存，但真流程里过不了交还前的检查）。值照样是 null（没说过的数不编），只影响票 09 悬停原因的措辞：已提 Q02（挡 09），票 01 按现行 spec 验收。
- **口径**：这个数是交还前的检查用现在的 app 重算的，正常流程下就是会话照 `version_diff.py` 说进交还那几句的那个数；按注册的 app 的 mapping 算，不用 `check.py` 试跑另给的 `--mapping`。
- **改到的共用机制**：`/progress` 的返回结构（每个 pattern 多四个字段，`problems` 可多出读不出的改了几处记录）；`backlog.Outcome` 多 `changed`；新记录文件 `<R>.changed.yaml`；重放的 `later` 集合与交还后拷贝；`round_step.Status.problems_bi` 的文字抽成 `_unreadable_bi`（文字不变）；`.claude/rules/ui-tip-bilingual.md` 一处括注。核对用到它们的未开始票：08、09 用这几个字段，条文仍成立（09 的 null 悬停那句见 Q02）；02 在做，同改 `/progress` 处理函数与 `test_annotation_round_step.py` 的路由测试（整体相等断言多了四个字段），后合回的解冲突。
- **未安排人审**：无。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断的部分（数对不对由测试比对 `version_diff` 判明），不设人审闸。
