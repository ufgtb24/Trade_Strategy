# 票 16 独立审查：编码规范一轴

审的范围：7b40ab4c..6832eb48（d08dc5ff、5259cd00、6832eb48），code-review skill（mattpocock-skills 1.3.1）派出的规范审查子代理，只读。下面是它的报告原文。末节是执行者的处理。

## 报告原文

我审的是 7b40ab4c..HEAD 这三个提交，只读，没改任何文件。结论：有两处明确违反了 CLAUDE.md「文档只反映当前代码状态」，另有一处是函数说明的轻度缺失；其余都是判断项。

**一、违反成文规范**

1. **`path2_web/api.py:882`（不在 diff 里）：`/remarks` 接口的说明过时了。** 它还写着只返回「读成 X」与其余说明、「已撤回的不在」。现在 `remarks.read()` 多返回一种 `deferred`，还会把下一轮已定格的旁注挪进 `expired`、不再投影。
2. **`path2_web/annotation/move_out.py` 模块说明里写了开发历史：** 「过去 21 次没有一次真走不下去」。
3. **函数说明缺失（轻度）。** 编码规范要求函数都有说明，下面这几个没有：
   - `move_out.py` 里的 `_empty_ledger`、`_deferred`、`_same_pin`；
   - 脚本 `scripts/move_out.py` 里的 `_parser`、`_pin`。

   同目录的 `remarks.py` 一个不缺，`backlog.py` 和 `tool_bugs.py` 各缺 5 个，所以算轻度。

**查过、没问题的：** 注释和文档是中文；skill 脚本用 argparse 是规范允许的；页面上的 `deferred` / `next_round` 是等宽固定文字，解释放在悬停提示里，没有用颜色；后端没有掺走势语义；改动文件里搜不到 `docs/research`。annotation-round 的 description 里没有「标注工具不对」这类触发词，但这个缺口在本次改动之前就有。

**二、代码坏味道（都是判断项）**

- **重复代码**
  - `remarks._round_order` 是第三份「按日期、当天第几轮排序」，另两份是 `round_checks.round_key` 和 `ledger._round_order`。ledger 那份写明了为什么不直接引用，新这份没写。
  - `check.py` 里的 `STOP` 和 `STOP_HANDBACK` 只差两三个字。
  - `_same_pin` 把贴的地方那几个键又硬写了一遍，和 `RA._PIN_KEYS` 一样。`backlog._landed` 另有一套「贴的地方对不对得上」的写法，比法还不一样（一个要求全部相等，一个只比 pin 里有的键）。
- **同一套四分支判断反复出现，那一处的键又是字符串：** 按反馈 / 题 / 样本 / 图分四路处理，分散在脚本的 `_pin`、`place_key`、`pin_of`、`_shown`、`chart_of_place`、`_carried_problems`、`scripts/remarks._line` 里。那一处的键是字符串，要靠正则或 `place.split()` 再解析回来。
- **一处改动要动好几个文件：** 「旁注不是读法、不能点不对」这条判断散在 `to_revoke`、`backlog._notes`、`backlog._landed`、`move_out._deferred` 里。前端已经收成一个 `canBeWrong`，Python 这边没收。
- **只转一手的别名：** backlog 里的 `_bug_round = MO.bug_round`、`moved_out_places = MO.places_moved`、`HANDBACK_SUFFIX = MO.HANDBACK_SUFFIX`。
- **用不上的字段：** `SecondTime.place` 没有任何地方读，调用方只用 `.chart` 和 `.reasons`；`Moved.already` 恒等于 `bug is None`。
- **一串参数总是一起传：** `step / reason / machine / quotes / errors / cost / category / now` 从脚本的 `run` 一路传到 `move` / `end_early`，再到 `record_moved_out`。
- **命名太近：** 旁注种类 `deferred`、题型 `deferral` 和 `@defer` 字形很接近，容易读混。`deferred`、`next_round` 是页面上新出现的词，词表里没有，按 CLAUDE.md 应该问用户「要不要进词表」。

## 执行者的处理

- 一 1：改了 `/remarks` 的说明（三种说明、已过了那一轮的旁注不投影、旁注没有「不对」）。
- 一 2：删掉那半句开发历史，只留防什么。
- 一 3：补上各函数说明（`_same_pin` 换成 `remarks.same_pin`）。
- 重复代码：`_round_order` 写明为什么不引 `round_checks`（同 ledger 的先例）；「贴的地方对不对得上」收成 `remarks.same_pin`，`move_out` 与 `backlog._landed` 都用它。`STOP` / `STOP_HANDBACK` 不收：两句差在「往下」「交还」，拼接反倒难读（坏味道，不改）。
- 四分支判断与字符串键：不改。键是毛病记录 place 字段的写法（接口 D20，15 的检查按 `place.split()` 认反馈编号），收成类型要改格式；分支各在不同的层（命令行参数、键的解析、给会话看的一句、找图）。
- 「旁注不能点不对」散在几处：不收。Python 这边四处各问的是不同的事（不进撤回清单、不算说明条数、不算着落、只取旁注），不是同一个判断。
- 只转一手的别名：删掉 `_bug_round`、`moved_out_places`，直接用 `move_out` 的；`HANDBACK_SUFFIX` 留着（测试与交还前的检查都按 `backlog.HANDBACK_SUFFIX` 读，定义只有一处）。
- 用不上的字段：删 `SecondTime.place`（它现在带记下的那条毛病 `bug`）；`Moved.already` 改成由 `bug` 算的属性。
- 一串参数：收成 `move_out.Problem`。
- 命名：`deferred` 是状态（过去分词）、`deferral` 是题型（名词），照 GLOSSARY-MAP「命名规则」第 1 条分；`deferred`、`next_round` 写进完成记录的新起名字，25 上线前给他过目，进不进词表那时一起提示。
