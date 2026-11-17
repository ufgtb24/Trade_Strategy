# 已有 6 条一天、一段的反馈补存当时那次形状

Status: ready-for-agent
Progress: done
Claimed: 2026-11-17 parallel-tickets ticket-22 @ worktree impl/22-backfill-point-range-reference
Blocked by: 21

## Purpose

让决策票 17 结论 5 从第一天起就管得到用户已经写过的那 6 条。

## Source

- [spec](../../annotation-path2/spec.md) 6.13 记录字段（一天、一段也带形状起止），以及第 10 节随决策票 17 加的「一天、一段反馈的形状起止由前端取」一条 cc 默认（取哪几个 hit 的口径）。
- 决策：[决策票 17 同一次形状上你没标的买点：交你逐天判，红色只说真话](../../annotation-path2/issues/17-unreviewed-same-shape-days.md) 的 Answer（结论第 5、6、10 条，「拦什么、放什么」表里点一天的 CAPR 那一行，「实施阶段要验证的」V17-1）。
- 办法：[实施票 18 已有 4 条整族反馈补存基准 event 起止](18-backfill-family-reference.md) 及其完成记录、[`evidence/18/`](../evidence/18/) 下的脚本（`old_reference.py` 在旧版里算起止，`backfill_reference.py` 的 `plan` / `status` / `write`）；实施票 18 的人审闸是怎么问用户的，见 [Q03](../questions/Q03-backfill-reference-review.md)。
- 存储的写法：`path2_web/annotation/store.py` 模块说明（只追加批次文件、重放取最新、旧文件从不改）。
- 前置：[实施票 21 一天、一段的反馈也存当时那次形状](21-point-range-reference.md)。

## Inherited Direction

- **用户 2026-11-17 在决策票 17 同意这一次往 `annotations/` 补存。** 项目 CLAUDE.md 规定会话对 `annotations/` 只读不写，这是只限本票的例外；条件是真写之前列出内容、用户点头再写。用户的同意记在本票，不写进 CLAUDE.md。防的是：标注是用户手工做的、丢了补不回的东西，写错了用户在页面上也看不出来（同实施票 18）。
- **做法照实施票 18 及其 `evidence/18/` 下的脚本**（决策票 17 结论 6）。这一条整体防的是：不补的话，这 6 条永远只按范围判，结论 5 对它们不起作用。各步：
  - **用写反馈那一版 new_step 的代码算**（`app_ver` `1afa716bc5248d4b`；实施票 18 完成记录里，这个指纹取的是提交 `739a2cf`，开工时照 `path2_web/app_version.py` 的取法再核一次）：补进去的是当时页面要是已有这套逻辑会存下的值。防的是：用当前版算就等于把形状换成新版的，挪了位置再也认不出。
  - **旧版代码用临时 `git worktree` 检出**（照项目 CLAUDE.md「在 git worktree 里开发」准备），用完只删链接；不切主目录的分支、不用 `git stash`。防的是：主目录有用户未提交的改动会被一起收走。
  - **只经 `append_batch` 新写一个批次文件**：每条操作写这条反馈改完后的整条记录，`base` 取它当前最后一次修改；note、点出的 node、issue、日期范围、`app_ver` 一律照抄，只多出形状起止。已有文件一个不改。防的是：改旧文件撤不回、会倒着改写每轮定格读出的历史、还绕过保存校验。
  - 真写之前先在标注目录的字节拷贝（scratchpad 里）上走一遍同样的步骤，拷贝用完删掉（同实施票 18）。
- **取哪几个 hit 和实施票 18 不同**（决策票 17 结论 5）：实施票 18 取的是起于 `family_start` 的那一族；本票取旧版里当天（`point`）或范围里（`range`）在买的各个 hit，取它们基准 node（new_step 是 `step`）的 event 起止，去重；范围跨了几次形状，就几次都存。取法和实施票 21 前端的口径相同（沿 hit 的事件和子段找声明的 node）。
- 写的时候提醒用户别在页面上同时改这 6 条反馈，否则会记成冲突。
- **用途划死**（决策票 17 结论 10）：补进去的形状起止只回答「用户说的是哪一次形状」，只影响反馈的颜色和改版报告；不进 app 的条件，不进门槛量取，不当正样本。防的是：跨版本的东西漏进版本内的判断。

## What to build

- 照实施票 18 的办法，给这 6 条补存当时那次形状：CAPR f-pc-104、IZM f-pc-101、IXHL f-pc-94、TNXP f-pc-93、KULR f-pc-89、INDO f-pc-72。前提核对照实施票 18 的 `plan`（记录都在、是 new_step 的一天或一段反馈、`app_ver` 相符、还没有形状起止、旧版在那天或那段里确有买点），核不过就停下报告、不写。
- 停下给用户看（见验收的人审闸），用户点头后经 `append_batch` 写一个批次文件。
- 脚本和输出存进 `evidence/22/`；写前写后的标注目录文件清单与哈希也存进去。

## Scope and exclusions

- 只动这 6 条反馈，只加形状起止。不补别的反馈，不改样本、框、定义，不记逐天判断。
- 不改代码库里的产品代码（存储校验是实施票 21 的，判法是实施票 19、21 的）。
- 不改 spec、词表、项目 CLAUDE.md。

## Blocked by

21

## Acceptance criteria

- 人审闸（停在写入标注目录之前）：列出 6 条各自要加的形状起止（股票、反馈编号、起止），用户点头才写，不点头就停下报告。这一关只确认要写的内容。
- 写完重放：这 6 条除了多出形状起止，其余字段和写之前逐字一样；已有文件一个没改，写前写后比对文件清单和哈希；下一轮摘要不把它们列成「内容改过」。
- 当前 new_step 下这 6 条的状态写进完成记录，交 V17-1 用。

## Validation responsibility

- V17-1（spec 第 7 节；决策票 17「实施阶段要验证的」）：本票只提供输入——6 条在当前 new_step 下的状态。V17-1 由 new_step 第 3 轮的会话在实施票 19～22 全部做完、补存写入之后收口，本票不收口；「补存后眼下只有 CAPR 一条出现浅黄」是 V17-1 要核的一句，不是本票的通过线。
- V16-1：不收口，仍由 new_step 第 3 轮的会话收口。

## 完成记录

- **合回**：`6ccf0d9`（`--no-ff` 合回 annotation-path2）；票分支最后一次提交 `11c429a`，合回后的树与它相同（`git diff --quiet 11c429a HEAD`）。
  - 人审所审版本：票分支 `331260f`（[Q04](../questions/Q04-backfill-point-range-review.md)，操作哈希 `128277b3e5baa5fb65c4221f025e05d1b6fabf59e4b022d99ada1c704583dcb5`，写入脚本 blob `6a0c04398b19b581935a2cf65a72355bac1151a8`）。
  - 真写就在这一版上跑：`write/write_result.json` 记的提交、脚本 blob 与送审相同，已跟踪文件无改动；写前重算的操作哈希与送审相同。
  - 之后只加了写入证据，并合入调度分支（只有票与问题文件），结果没有实质变化。
- **旧版提交与 app_ver**：`739a2cf`，即票 18 找出、核过的同一个提交。开工时在那一版上按 `path2_web/app_version.py` 重算 new_step 的 `app_ver`，是 `1afa716bc5248d4b`，与 6 条反馈记的相同（`old_reference.json` 也记了）。
- **怎么算的**（`evidence/22/old_reference.py`，blob `72ef1445…` → `old_reference.json`）：
  - 临时 `git worktree add --detach` 检出 `739a2cf`，只软链 `datasets`，没建标注目录软链，自己 `uv sync`。
  - 用那一版自己的 `run_app` 跑 6 只股票：全历史到 TRAIN_END（2025-12-31）、label_horizon 20、`load_params()`。行情读训练段副本 `datasets/pkls_until_20251231`，指纹 `40508e77…`，与票 18 相同。
  - 在买的 hit：买点日落在反馈 [start, end] 里的全部 hit，不论哪一族（同前端 `hitsBuyingIn` 与 `e2e/referenceOf.py` 的 `range_spans`）。
  - 基准 event：hit 绑定的事件及其直接子段里 node 是 `step` 的。起止去重、按起止排序、不合并（同前端 `referenceSpansIn`）。
- **取法核对**（`check_extraction.py` → `check_extraction.json`）：旧版没有 `app_buys`，取法是照抄的。把同一份取法放到当前代码上跑，与当前 `app_buys` 比 6 只股票上全部 109 个在买的 hit，逐个比买点日与阶跃起止，全等。票 21 已逐例核过 `app_buys` 与前端同口径。
- **写入的内容**（6 条在旧版里都确有买点：4 条一天的当天就是买点日；KULR 那段 7 个买点日，INDO 18 个）：

  | 股票 | 反馈 | 类型与日期 | 补存的 `reference.spans`（node `step`） |
  |---|---|---|---|
  | CAPR | f-pc-104 | 一天 2025-12-05 | 2025-12-03～12-03 |
  | IZM | f-pc-101 | 一天 2024-04-16 | 2024-04-08～04-09；2024-04-08～04-10 |
  | IXHL | f-pc-94 | 一天 2025-07-25 | 2025-07-18～07-21 |
  | TNXP | f-pc-93 | 一天 2024-12-30 | 2024-12-19～12-19 |
  | KULR | f-pc-89 | 一段 2024-04-12～05-20 | 2024-04-02～04-02 |
  | INDO | f-pc-72 | 一段 2022-03-08～05-03 | 2022-03-02～03-04；2022-03-02～03-07 |

  - IZM、INDO 是同一次阶跃的两个前缀：起点相同、终点不同，同票 18 的 LUMN，不是两次形状。
- **写入**（Q04 获批后，一次）：
  - 用 `evidence/22/backfill_reference.py write --approved Q04`，只经 `append_batch`。
  - 新批次文件 `pc-20261117T140630.597Z-305.json`，sha256 `4d15fd54d2f34507dc8a21378b0de8a1b723ee519c53d57271c07c5ff116551c`。
  - 每条操作的 value 是这条反馈当时的整条记录加 `reference`；base 取它当时的最后一次修改。
- **写后机器核对**（`evidence/22/write/write_result.json`，11 项全过）：
  - 已有的 304 个文件，大小与 sha256 一个没变，只多了这一个（`before_files.json` / `after_files.json`）。
  - 经 `read_annotations` 重放：去掉这 6 条的 `reference` 后，整份状态与写前逐字相同；6 条的 `reference` 与计划相同。
  - 冲突、未同步、越界、不合格文件名四份列表与写前相同；数据指纹一致性不变。
  - 6 条的 note、点出的 node、issue 不变。核对直接用 `path2_web/annotation/revision.py` 的 `_REWRITE_PARTS`，annotation-round 摘要判「内容改过」只比这三样；`path2_web/annotation/changes.py` 不比反馈。所以下一轮摘要不会把这 6 条列成「内容改过」。
- **6 条在当前 new_step 下的状态**（`app_ver` `32dd64edf923d266`，交 V17-1；`write/status_after.json`，与试写后的 `dry-run/status_after.json` 逐条相同；用户开着的页面后端 8001 写前写后各只读查了一次 `/feedback/status`，与此一致，见 `write/live_backend_status_before.json`、`_after.json`）：

  | 反馈 | 写前（页面） | 写后（判法原始态 / 页面） | 存下的阶跃这一版认不认得出 | 范围里不买了会是 |
  |---|---|---|---|---|
  | CAPR f-pc-104 | `unmatched` 常色 | `unjudged` / 浅黄：12-05 不买了，同一次阶跃上 12-10、12-15、12-17、12-18、12-19、12-22、12-24、12-26、12-29、12-31 共 10 天在买、没评过 | 认得出 | `unjudged` |
  | IZM f-pc-101 | `unmatched` | `unmatched` / 常色（app 在 IZM 一天都不买） | 认得出 | `unmatched` |
  | IXHL f-pc-94 | `unmatched` | `unmatched` / 常色 | 认得出 | `unmatched` |
  | TNXP f-pc-93 | `matched` 朱红 | `matched` / 朱红（12-30 还在买） | 认不出：这一版 12-30 那次用的阶跃是 12-12～12-17 | `lost` |
  | KULR f-pc-89 | `matched` 朱红 | `matched` / 朱红（范围里 5 天在买） | 认得出，但范围里在买的那几次用的是另一次阶跃（03-20～03-26） | `unmatched` |
  | INDO f-pc-72 | `matched` 朱红 | `matched` / 朱红（范围里 18 天在买；同一次阶跃上的买点日都在范围里） | 认得出 | `unjudged` |

  - 6 条里只有 CAPR 出现浅黄，与决策票 17「拦什么、放什么」表 CAPR 那行一致。「补存后眼下只有 CAPR 一条出现浅黄」说的是全部 10 条，由 V17-1 收口，本票不收口。
  - 6 条都没有会话账本的逐天判断（`verdicts`），三条朱红都挂着会话的 `unhandled` 原因标签。
- **试写**：真写前，在标注目录的字节拷贝（scratchpad）上走过同一套 status / plan / write / status。驱动脚本是 `dry_run.sh`，产物在 `dry-run/`。拷贝用完已删。审查修过后重做过一次，操作哈希不变。
- **独立审查**（`evidence/22/review-standards.md`、`review-spec.md`，审的是 `e4b6663`）：
  - 改了（`8c8acd7`～`331260f`）：
    - 旧版结果记脚本 blob；
    - 取法核对记行情指纹；
    - 「内容改过」直接用 `revision._REWRITE_PARTS`，判共用 K 线直接用 `match._overlaps`，不再各抄一份；
    - 改名（`old_row`、拆开 `fb_before[i][1]`）；
    - 试写驱动脚本入证据；
    - `pytest.txt` 写明产品代码未改的核验命令与跑测试的提交；
    - 代码身份不把脚本自己的输出目录算作改动；
    - 旧版临时 worktree 已删。
  - 没改：
    - 三份脚本各写一份记代码身份、写 JSON 的小段：旧版脚本要在旧版代码里单独跑，不能 import 本票脚本；同票 18。
    - 键名 `worktree_dirty`（旧版 worktree 的状态）与 `tracked_changes`（本票 worktree）分开：说的是两个不同的检出。
    - Spec 轴（c）「停下报告，不写这一条」与脚本「任一条不过整批不写」：比 spec 严，与票面「核不过就停下报告、不写」一致；6 条都过了前提核对，没有触发。
- **测试**：本票不改产品代码（`git diff --quiet 70e0a7b HEAD -- . ':!.scratch'` 退出码 0）。存储、判法、改版报告三份测试 248 过：审查修后在 `29b3b32` 上跑过（`evidence/22/pytest.txt`），合入调度分支后在 `11c429a` 上重跑，仍 248 过。
- **改了的共享机制与先前结论**：
  - 没改代码。
  - 共享数据：主目录 `annotations/` 多了上面那一个批次文件（304 → 305）。这 6 条从此带 `reference`。页面上 CAPR 这条从常色变成浅黄「还没评」，其余 5 条显示不变。
  - 未开始的票：12（两台机器的环境准备）核过，条文没有变假。
- **临时 worktree**：旧版 worktree（`Trade_Strategy-22-old-739a2cf`）已删：先删 `datasets` 软链，再 `git worktree remove --force`。主目录一直在 annotation-path2、工作区没动，没用 `git stash`。
- **共享位置与产物**：标注目录只经本票的那一次写入改动（只多一个文件）。试写拷贝在 scratchpad、已删。引用的文件都已入库；`git status --porcelain --ignored` 只剩 `__pycache__`、`.venv` 与两个软链。
- **要转告用户的一条**：写入时页面后端开着（8001 端口），标注目录只多了一个文件、序号接在 304 后面，说明写入那一刻页面没有并发保存。若页面没刷新、还拿着写入前的这 6 条去改：改 note 或点出的 node，保存会被拒（存储不许去掉已写下的 `reference`），刷新后再改就行；拖边改起止存得进，但会记一条冲突。
- **验证责任**：
  - V17-1 不收口：本票交上面 6 条的状态，由 new_step 第 3 轮的会话在实施票 19～22 都做完、补存写入之后收口。
  - V16-1 不收口。
- **没有新的「未安排人审」**：本票没定只有用户判得了的值。TNXP 将来范围里不买了会记 `lost`，这个读法是票 21 那一行「未安排人审」，Q04 已向用户说明。

## Comments

- 2026-11-17 由决策票 17 的 Answer「实施票草稿」起草，用户批准时选「批准，发票」：只发布、不开工，要不要接着实施由用户说。人审安排来自决策票 17 的人审规划，经用户 2026-11-17 批准；人审闸来自用户在决策票 17 的回答（写进标注前再点一次头），照原样写入。

- 2026-11-17 主会话补：发布时子代理列出的几处含糊，已作为会话默认（detail）写进 spec 第 10 节，照那里办：红的来由不引原话、逐天判断管到哪、起名含子键、浅黄不挂原因标签、「连续两轮没走到改好了」怎么数、旧的一天一段反馈改 note 不补形状起止、补存时旧版找不到在买的 hit 就停下报告。主目录里有未提交的改动（`checklist.md`、`writing-app.md`、`mapping.yaml`、spec、`manual.md` 等），开工前须先提交，否则 worktree 看不到、合回会撞。
- 暂停 2026-11-17（parallel-tickets，等用户）：人审闸 [Q04](../questions/Q04-backfill-point-range-review.md)。6 条要补存的形状起止已用旧版 739a2cf（app_ver 1afa716bc5248d4b）算好，取法在当前代码上与 app_buys 逐 hit 核过，标注目录字节拷贝上试写通过，独立审查已修（票分支 impl/22-backfill-point-range-reference 331260f，操作哈希 128277b3e5baa5fb65c4221f025e05d1b6fabf59e4b022d99ada1c704583dcb5）；旧版临时 worktree 已删；真写尚未做，标注目录仍是 304 个文件。恢复：只有调度会话转告「用户已批准写入 Q04」才写——先只读确认标注目录文件数与 8001 页面后端，再在票 worktree 根目录跑 `.venv/bin/python .scratch/annotation-path2-implementation/evidence/22/backfill_reference.py write --annotation-dir annotations --out-dir .scratch/annotation-path2-implementation/evidence/22/write --expect-ops-sha256 128277b3e5baa5fb65c4221f025e05d1b6fabf59e4b022d99ada1c704583dcb5 --approved Q04 > /dev/null`，再跑 `status --annotation-dir annotations --out .scratch/annotation-path2-implementation/evidence/22/write/status_after.json --expect-backfilled --expect-same-as .scratch/annotation-path2-implementation/evidence/22/dry-run/status_after.json`（不同时先看是不是会话账本 verdicts 或 app 版本在此期间变了），之后合回、写完成记录（含 6 条当前状态，交 V17-1）、删票 worktree。
- 恢复 2026-11-17（parallel-tickets）：ticket-22 继续（调度会话转告「用户已批准写入 Q04」，Q04 已 resolved，主目录 90721ef）
