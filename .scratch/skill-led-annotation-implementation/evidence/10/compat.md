# 票 10 兼容核对（2026-12-14）

三件事：现有标注副本用新代码读逐键不变；旧版代码读到「不对」的回答记录时明确报错、不读错（共用边界：回答取值）；
轮次目录里多出的说明目录不碍旧代码读题。

- 副本：主目录 `annotations/` 当时的 346 个批次文件，整目录拷到 scratchpad（只读拷贝，真标注没动）。
- 旧代码：本票分叉点 `8956e902c0be063aaec9fddbe60576a9d825e0ba` 的 `path2_web`（`git archive` 解到 scratchpad，
  用 `PYTHONPATH` 指过去；`compat.py` 在 stderr 打出实际导入的是哪份 `path2_web`，每次都核对过）。
- 新代码：本票分支 `c17eae9f`；合进调度分支（含票 15）与审查修完之后，在 `ac83ed4a` 上第 1 节、第 2 节新代码一行、第 3 节新代码一行重跑，sha256 与读出的题、说明与下表一致。
- 脚本：`compat.py`，只读副本或写副本的拷贝、临时轮次目录。

## 1. 现有标注副本逐键不变

`compat.py dump <副本>`：`store.read_annotations` 的整个结果（去掉 fingerprint）按 JSON 取 sha256。

| 代码 | sha256 |
|---|---|
| 旧 | `f359bd559328da8ae4d6d3d3fcc041bb8dccc62faa726b9be02e866270ad8861` |
| 新 | `f359bd559328da8ae4d6d3d3fcc041bb8dccc62faa726b9be02e866270ad8861` |

（与票 12 记下的同一份副本的值相同。）

## 2. 旧版代码读到「不对」

用新代码往副本的拷贝写一条回答记录 `{question: x-pc-9001, value: wrong}`（页面上点说明的 wrong 写的就是这种），再分别读：

| 代码 | 结果 |
|---|---|
| 新 | 照读（回答记录 1 条）；题的作答里不算它（`questions.answers` 0 条） |
| 旧 | `AnnotationFileError: 批次文件读不懂: pc-20261215T000601.689Z-324.json: 第 0 条: reply r-pc-131: value 应为 drop / later / choice / approve / reject 之一,实为 'wrong'` |

即另一台机器没更新代码时，点过「不对」的标注目录整个读不出、页面报错并点名那个批次文件，不会悄悄少读。
没点过「不对」时写出的批次和以前一模一样（第 1 节）。store.py 模块说明的兼容一节已写上这一条。

## 3. 说明目录不碍读题

临时轮次目录里经题命令摆一道题（`new_step/questions/…-q-pc-1.json`）、经新代码写一条其余说明（`new_step/remarks/…-x-pc-1.json`）：

| 代码 | 读题 | 读说明 |
|---|---|---|
| 旧 | `q-pc-1`，读不出的文件 0 | （这份代码没有说明） |
| 新 | `q-pc-1`，读不出的文件 0 | `x-pc-1`，读不出的文件 0 |

旧代码只读每个 pattern 的 `questions/`，说明目录与它平级，不进题目清单、也不报成读不出的文件。
