# 票 05 兼容核对（2026-12-14）

两件事：现有标注副本用新代码重放逐键不变；旧版代码读到新回答记录时明确报错、不读错（共用边界 10）。

## 1. 现有标注副本重放逐键不变

- 副本：主目录 `annotations/` 当时的 346 个批次文件，整目录拷到 scratchpad（只读拷贝，真标注没动）。
- 旧代码：本票分叉点 `3038e9cef05a9f416db68868a96cc05d0a805f8b` 的 `path2_web` 等目录（`git archive` 解到 scratchpad）。
- 新代码：本票分支（worktree）。
- 两份代码各跑 `dump.py <副本>`（`store.read_annotations` 的整个结果按 JSON 打印：state、conflicts、unsynced、violations、
  fingerprint、merges、name_history、revs、next_seq、ignored_files、machines），机器名都设 pc、副本指纹目录都指主目录的
  训练段副本。
- 结果：两份输出逐字节相同（sha256 `0906d91d5c632731ff5ffd6c32b139bbd2d1c9202f122c88cbf5a16140e2fe53`）；
  24 张图、revs 六种 kind（没有 reply）、next_seq 131。

## 2. 旧版代码读到新记录

用新代码（`write_new.py`）往两个空的临时标注目录各写一批：一条题带出的作答（反馈、source asked、带 question），
一条回答记录（kind reply）。旧代码读：

- 题带出的作答：`AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: feedback f-pc-1: 缺少 [],多出 ['question']`
- 回答记录：`AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: kind 应为 feature / pattern / box / sample / feedback / annotated_cut 之一,实为 'reply'`

即：另一台机器没更新代码时，整个标注目录读不出、页面报错并点名那个批次文件，不会悄悄少读一块；新代码照常读出。
没用到新功能（没人答题）时写出的批次和以前一模一样，旧代码照读（第 1 节）。

## 3. 题文件对旧代码与重放

题放在 `<轮次目录>/<pattern>/questions/<日期>-<题号>.json`。旧代码里扫轮次目录的几处（`round_checks.py`、`revision.py`、
`ledger.py`、`round_state.py` 的 `<pattern>/*.json`；`round_state` / `round_checks` 对轮次目录下一层目录的遍历）
都不往子目录里看，题文件不进它们的结果；重放（`replay.py`）按「子目录里日期打头、不晚于那一轮」拷子目录文件，
旧 4 轮没有题文件，重放结果不变。
