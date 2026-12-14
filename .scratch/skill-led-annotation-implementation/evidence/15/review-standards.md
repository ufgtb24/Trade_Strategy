# 票 15 代码审查：Standards 轴（code-review 子代理原文，2026-12-14，固定点 f43f5ecc，审的是 ee8b4bbf）

**Standards 轴审查（票 15，f43f5ecc..HEAD）**

**硬违规（成文规范）**
1. `questions.py:93` 和 `ledger.py:48` 的模块说明把依据指向 `path2_web/annotation/round_end.py`，这个文件不存在，实际是 `backlog.py`。违反 CLAUDE.md「文档只反映当前代码状态」。
2. `revision.py` 的 `_lined_records` 加了「答「是」的作答」这一类，docstring 的种类说法没跟着补，排序上它也被排进了样本那一组。同违反上一条。

**疑似违规**
- round 文件 backlog 键里的 `only` 是副词。GLOSSARY-MAP 命名规则第 1 条要求数据字段里指东西的用名词。

**已核、合规的**
- 改动文件里没有 `skill-led-annotation` 或 `docs/research` 的引用。
- skill 文字里新写的规矩都标了防的错字母，字母都在表里。
- ledger 报错的中英两版都更新了。

**坏味道（都是判断题）**
- **Duplicated Code / Shotgun Surgery**
  - `backlog.Q_NAMES` 抄了 `scripts/questions.py` 的 `_TYPE_NAME`，而且已经对不上：orphan 一个写「什么都没做的反馈」，一个写「没去处的反馈」；还多了一个不在 TYPES 里的 `draft`。建议放到 `questions.TYPES` 旁边。
  - `round_order` 和 `round_checks.round_key` 一模一样。
  - 时刻格式串写了三处，`ledger` 里已有现成的。
  - 「摆着的题加上已结束的题」拼了 3 次，取待办列表写了 5 次。
- **Repeated Switches**：「盲看标记 / 反馈 / 答「是」的作答」这个三分支在 `revision._lined_records` 和 `round_checks._record_text` 里各写了一遍。
- **Mysterious Name**
  - `_destinations` 实际返回 bool。
  - `f` 在多数函数里指 Facts，在 `gather` 里又指反馈。
- **Speculative Generality**
  - `DAY_TYPES` 目前是空的，`close_unbought` 和 `unbought` 那条路现在走不到。
  - 计数里的 `notes` 永远是 null。
- **Primitive Obsession**：`closed` 用三元组传，到 `_numbers` 再转成字典。

## 怎么处理的（提交 8a1a7c9d、5eb6779b、dbe3f41f）

- 已修：`round_end.py` 的两处悬空引用改指 `backlog.py`；`_lined_records` 的说明补上答「是」的作答、排序改成反馈在前；
  三分支判断收成 `revision.feedback_kind` 一处，`round_checks._record_text` 改用它；`backlog.Q_NAMES` 删掉（标签直接用
  题型名）；`round_order` 删掉、改用 `round_checks.round_key`；时刻写法改用 `ledger.check_at`；「摆着的题加上已结束的」
  与待办列表收成 `Facts.every_question`、`Facts.todos`；`_destinations` 改名 `_has_destination`；`gather` 里的反馈变量
  改名 `fb`。
- `only` 是副词：round 文件的键改成名词 `single_task`（取值 cut / tuning，同处理清单 `@only` 的两种），定格参数
  `--single-task`。
- 没修及理由：
  - `DAY_TYPES` 为空、`unbought` 那条路走不到：逐天题的题型是票 11 的（spec §4.2 把逐天题与挑图出的「该不该买」分开），
    题型做出来时往 `questions.DAY_TYPES` 里加；本票测试用 monkeypatch 顶替走通这条路，交接写进票 11 的 Comments。
  - `notes` 恒为 null：页面上贴的「读成 X」说明还没有存法（票 10），数不了照规矩记 null 不记 0，交接写进票 10。
  - `closed` 用三元组：只在 `check` 与 `_numbers` 之间传一次，就近转字典，不值得另起类型。
