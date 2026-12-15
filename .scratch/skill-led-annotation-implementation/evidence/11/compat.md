# 票 11 兼容核对（共用边界 10）

## 1. 现有标注副本重放逐键不变

- 副本：主目录 `annotations/` 现在的 346 个批次文件，整目录拷到 scratchpad（只读拷贝，真标注没动）。
- 旧代码：本票分叉点 `8e03f087` 的 `path2_web`、`path2`、`path2_apps`、`configs`（`git archive` 解到 scratchpad，核对过
  `import path2_web.annotation.store` 取的是这份）；新代码：本票分支。
- 两份代码各跑 `dump.py <副本> <训练段行情目录>`（`store.read_annotations` 的整个结果按 JSON 打印；同 05 那份脚本）。
- 结果：两份输出逐字节相同，sha256 `0906d91d5c632731ff5ffd6c32b139bbd2d1c9202f122c88cbf5a16140e2fe53`（与 05 当时的也相同：
  那之后真标注没再变）。

## 2. 旧版代码读到新记录

用新代码（`write_new.py`）往空的临时目录各写一样，新代码照常读出，旧代码（`read_any.py`）读：

| 新记录 | 旧代码 |
|---|---|
| 页面上改判（回答记录，不挂题，带 `feedback`、`date`、值 `upheld`） | `AnnotationFileError: 批次文件读不懂: pc-…-1.json: 第 0 条: reply r-pc-1: 缺少 [],多出 ['date', 'feedback']` |
| 答逐天题（回答记录，挂题，带 `feedback`、`date`） | 同上 |
| 轮次目录里的逐天题（`type: day`） | 题不读进来，列进 problems：「题型 'day' 这份代码不认识(…另一台机器的代码更新?先更新这台)」 |

即：另一台机器没更新代码时，标注目录整个读不出、页面报错并点名那个批次文件；逐天题点名报「先更新这台」，
不会悄悄少读一块。没用到新功能（没人改判、没摆逐天题）时写出的批次和以前一样，旧代码照读（第 1 节）。

账本这边：skill 判的逐天写 08 已有的 `by_session.days`，形状没变；审查后加了一处 `by_session.overruled`（他在对话里
改判时，skill 原来判的挪到这里留着）。用新代码在临时 mapping 上判一天、再记他说的同一天，旧代码读：
`ledger.read_session` 报 `LedgerError: 会话段读不了：session.by_session 要写成键值表，键只能是 conditions / readings / days / tags`；
`mapping.py` 读 mapping 时把它放进 `session_problem`（页面照常报会话段的问题）。没人在对话里改过 skill 判的那天时不写这一块，旧代码照读。
