# 已有 6 条一天、一段的反馈补存当时那次形状

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-11-17 由决策票 17 的 Answer「实施票草稿」起草，用户批准时选「批准，发票」：只发布、不开工，要不要接着实施由用户说。人审安排来自决策票 17 的人审规划，经用户 2026-11-17 批准；人审闸来自用户在决策票 17 的回答（写进标注前再点一次头），照原样写入。

- 2026-11-17 主会话补：发布时子代理列出的几处含糊，已作为会话默认（detail）写进 spec 第 10 节，照那里办：红的来由不引原话、逐天判断管到哪、起名含子键、浅黄不挂原因标签、「连续两轮没走到改好了」怎么数、旧的一天一段反馈改 note 不补形状起止、补存时旧版找不到在买的 hit 就停下报告。主目录里有未提交的改动（`checklist.md`、`writing-app.md`、`mapping.yaml`、spec、`manual.md` 等），开工前须先提交，否则 worktree 看不到、合回会撞。
- 暂停 2026-11-17（parallel-tickets，等用户）：人审闸 [Q04](../questions/Q04-backfill-point-range-review.md)。6 条要补存的形状起止已用旧版 739a2cf（app_ver 1afa716bc5248d4b）算好，取法在当前代码上与 app_buys 逐 hit 核过，标注目录字节拷贝上试写通过，独立审查已修（票分支 impl/22-backfill-point-range-reference 331260f，操作哈希 128277b3e5baa5fb65c4221f025e05d1b6fabf59e4b022d99ada1c704583dcb5）；旧版临时 worktree 已删；真写尚未做，标注目录仍是 304 个文件。恢复：只有调度会话转告「用户已批准写入 Q04」才写——先只读确认标注目录文件数与 8001 页面后端，再在票 worktree 根目录跑 `.venv/bin/python .scratch/annotation-path2-implementation/evidence/22/backfill_reference.py write --annotation-dir annotations --out-dir .scratch/annotation-path2-implementation/evidence/22/write --expect-ops-sha256 128277b3e5baa5fb65c4221f025e05d1b6fabf59e4b022d99ada1c704583dcb5 --approved Q04 > /dev/null`，再跑 `status --annotation-dir annotations --out .scratch/annotation-path2-implementation/evidence/22/write/status_after.json --expect-backfilled --expect-same-as .scratch/annotation-path2-implementation/evidence/22/dry-run/status_after.json`（不同时先看是不是会话账本 verdicts 或 app 版本在此期间变了），之后合回、写完成记录（含 6 条当前状态，交 V17-1）、删票 worktree。
- 恢复 2026-11-17（parallel-tickets）：ticket-22 继续（调度会话转告「用户已批准写入 Q04」，Q04 已 resolved，主目录 90721ef）
