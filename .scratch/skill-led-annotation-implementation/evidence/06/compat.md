# 票 06 兼容核对（2026-12-14）

共用边界 10：现有标注副本用新代码重放逐键不变；另一台机器的旧代码读到新记录、新题文件时明确报错或列为读不出，不读错。
核对脚本 `compat.py`（同目录），旧代码与新代码各跑一遍；stderr 第一行打出用的是哪份 `path2_web`，两边都核对过。

- 旧代码：本票分叉点 `78dbe14c8d073e98929589decb3f615e3893e8b4`（调度分支 `ccf62970` 加认领提交，代码相同）的
  `path2_web`、`path2`、`path2_apps`、`configs`，`git archive` 解到 scratchpad，`PYTHONPATH` 指它、在它的目录里运行。
- 新代码：本票 worktree 的 `32c7cd4f`（页面测试提交之后；`compat.py` 当时还没提交，内容与提交的相同）。之后代码审查的
  修改在 Python 一侧只改了 `questions.py` 模块说明里的一句话，合进来的票 22 只改了 skill 文字，读写格式没变，没有重跑。
- 两边用同一个解释器（worktree 的 `.venv`）。

## 1. 现有标注副本重放逐键不变

- 副本：主目录 `annotations/` 当时的 346 个批次文件，`cp -rL` 整目录拷到 scratchpad（真标注没动）。
- 两份代码各跑 `compat.py dump <副本> datasets/pkls_until_20251231`（`read_annotations` 的整个结果按 JSON 打印），
  机器名都设 pc。
- 结果：两份输出逐字节相同，sha256 `0906d91d5c632731ff5ffd6c32b139bbd2d1c9202f122c88cbf5a16140e2fe53`（与票 05
  兼容核对第 1 节同一个数）；24 张图、revs 六种 kind（没有 reply）、next_seq 131、状态里没有 replies。

## 2. 旧代码读到选择题的回答记录

新代码 `compat.py reply` 往空的临时标注目录写一批：一条回答记录 `{value: choice, option: b, note}`。

- 新代码读出：`replies: [{id: r-pc-1, pattern: new_step, question: q-pc-1, value: choice, note: 按横盘里看, option: b}]`。
- 旧代码读：`AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: reply r-pc-1: 缺少 [],多出 ['option']`。

即另一台机器没更新代码时，整个标注目录读不出、点名那个批次文件，不会把选择题的作答读成别的、也不会悄悄少读。
没人答选择题时写出的批次和以前一模一样（第 1 节）。

## 3. 旧代码读到选择题的题文件

新代码 `compat.py place` 往空的临时轮次目录摆一道不带图的 `reading` 题。

- 新代码读：`questions: [[q-pc-1, reading]]`，`problems: []`。
- 旧代码读：`questions: []`，`problems: ["new_step/questions/2026-12-14-q-pc-1.json：题型 'reading' 这份代码不认识(只认 buy;另一台机器的代码更新?先更新这台)"]`。

即旧代码不把它当成「该不该买」的题摆出来，页尾记 `unreadable 1`，其余题照摆（票 05 定下的读法）。

## 4. 重放

本票没有改定格、round 文件、账本与检查脚本；会读题与回答的只有 `path2_web/annotation/questions.py`、`store.py`、
`api.py` 的 `/questions` 与会话侧 `scripts/questions.py`（`grep` 全部 `path2_web`、`.claude/skills` 下的 Python 文件
核过），04 的重放比的那几样（定格、脚本与检查的输出）读不到本票改的东西，没有重跑。
