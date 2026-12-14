# 票 05 兼容核对（2026-12-14，用审查修完、并入调度分支之后的代码重跑）

三件事：现有标注副本用新代码重放逐键不变；旧版代码读到新回答记录时明确报错、不读错（共用边界 10）；
题文件放进轮次目录不改变定格、脚本与检查的结果（重放只比这些）。

## 1. 现有标注副本重放逐键不变

- 副本：主目录 `annotations/` 当时的 346 个批次文件，整目录拷到 scratchpad（只读拷贝，真标注没动）。
- 旧代码：本票分叉点 `3038e9cef05a9f416db68868a96cc05d0a805f8b` 的 `path2_web` 等目录（`git archive` 解到 scratchpad，
  核对过 `import path2_web.annotation.store` 取的是这份）。
- 新代码：本票分支（worktree，并入调度分支 `76943c4e` 之后）。
- 两份代码各跑 `dump.py <副本> <训练段行情目录>`（`store.read_annotations` 的整个结果按 JSON 打印：state、conflicts、
  unsynced、violations、fingerprint、merges、name_history、revs、next_seq、ignored_files、machines），机器名都设 pc、
  行情目录都给主目录的 `datasets/pkls_until_20251231`。
- 结果：两份输出逐字节相同（sha256 `0906d91d5c632731ff5ffd6c32b139bbd2d1c9202f122c88cbf5a16140e2fe53`，与审查前那次
  也相同）；24 张图、revs 六种 kind（没有 reply）、next_seq 131。

## 2. 旧版代码读到新记录

用新代码（`write_new.py`）往两个空的临时标注目录各写一批：一条题带出的作答（反馈、source asked、带 question），
一条回答记录（kind reply）。新代码照常读出；旧代码读：

- 题带出的作答：`AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: feedback f-pc-1: 缺少 [],多出 ['question']`
- 回答记录：`AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: kind 应为 feature / pattern / box / sample / feedback / annotated_cut 之一,实为 'reply'`

即：另一台机器没更新代码时，整个标注目录读不出、页面报错并点名那个批次文件，不会悄悄少读一块。
没用到新功能（没人答题）时写出的批次和以前一模一样，旧代码照读（第 1 节）。

## 3. 题文件对定格、脚本与检查（真跑 04 的重放）

题放在 `<轮次目录>/<pattern>/questions/<日期>-<题号>.json`。重放（`.claude/skills/annotation-round/scripts/replay.py`）
把子目录里文件名日期不晚于那一轮的文件拷进副本，所以题文件会出现在重放的轮次目录里。

- 一次性源仓库：主目录的 `git clone --shared`，`annotations/` 与 `outputs/annotation_rounds/new_step/` 是主目录的拷贝，
  `datasets` 软链主目录那份，`path2_apps/new_step/mapping.yaml` 拷主目录现在的。主目录没写。
- 跑两次，都是 A = 调度分支 `annotation-path2`（`76943c4e`，没有本票）、B = 本票 worktree（`af5b4724`），旧 4 轮全跑
  （`replay-questions.sh`，当时命令的留底，路径是那次的 worktree 与一次性源仓库）：
  1. 轮次目录里没有题文件：`replay-noq.brief.md`，退出码 0，四轮每步「一样」（其中 features、report、report.original
     在前几轮是「两边都没走到实质内容」，与 04 的自检相同）。
  2. 用新代码摆一道题、时刻设在 2026-11-16 之前（文件 `questions/2026-11-15-q-pc-1.json`，四轮都会拷进去）：
     `replay-q.brief.md`，退出码 0，同样处处「一样」。
- 两次的 `--save` 原始输出（A、B 两边每轮每步）逐字相同：题文件在不在，两份代码的定格、各项脚本与检查的输出都不变。
  本票没有改定格与检查的输出。
