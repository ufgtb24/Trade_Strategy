# 票 10 代码审查：Standards

审 `8956e902...HEAD`（HEAD `f76e59d1`）。

**成文规范**
1. 硬违规：skill 的 `references/remarks.md:40` 说页面上用 `undo` 撤回「不对」，实际是再点一次 `wrong`（`answered … undo` 只管题）。违反 CLAUDE.md「文档只反映当前代码状态」。
2. 判断题：`annotation/remarks.py:376` 用 `getattr(qr, "ended", ())` 去探 `ended`，但目标分支的 `Reading` 已经有它。合回后应直接读这个属性，`Facts` 说明里「已结束的都在」到那时才成立。
3. 判断题（命名规则 2）：`remark` 一个名字占两格：`remarks` 包括 read_as，`kind: remark` 只指其余说明。英文悬停把说明叫 note（RemarkItem:57/64、QuestionList:286/290），和界面上已有的 `note` 字段撞名（BoxPanel:117）。
4. 判断题：`read_as`、`read`、`change` 用动词指东西（命名规则 1）；`_chart_problems`、`_day_problems`、`_seq` 缺 docstring。

**坏味道（都是判断题）**
- 可能的 Shotgun Surgery：回答记录的 `question` 兼装说明编号，按题号读的 `questions.py:407`、`questions.ts:121` 都得各自跳过 `wrong`。`feature_write.py:183` 没跳过，但它按编号取 note，不受影响。store.py「回答记录」原本按题型扩 value。
- 可能的 Duplicated Code：`remarks.write` 的取号加硬链接、`_seq`，抄自 `questions.place`；`WRONG` 和 `x-` 编号正则在 store.py:367/369 与 remarks.py:90/99 各有一份。
- 可能的 Repeated Switches：「贴在哪」四选一的 if 链出现在 `_pin_problems`、`chart_of`、`place_of`，脚本里的 `_draft`、`_line`，前端的 `pinOf`、`remarkChart`。
- 可能的 Primitive Obsession：脚本 `remarks.py:163` 靠 `startswith("省掉")` 区分「省」和「拒写」；`reach(d, f)[1]` 按位置取元组。

## 处理（执行者补记）

1. 修：`references/remarks.md` 撤回「不对」写成页面上再点一次 `wrong`。
2. 合回前把调度分支合进来后，`facts()` 直接读 `Reading.ended`（票 15 已加），不再 `getattr`。
3. 修：英文悬停里的 note 一律改成 remark（与界面上已有的 `note` 字段分开）；`remarks` 包括两种、`kind: remark` 只指其余说明，这是界面词，留给票 25 上线前过目（完成记录里列出）。
4. 修：`_chart_problems`、`_day_problems`、`_seq` 补 docstring。`read_as`、`read`、`change` 照票面与 D19 前后的界面词，不改。
- 坏味道都不改，理由：回答记录的 `question` 兼装说明编号是票 12 留言定的走法（「不对」进 D14 的回答记录），两处读题的代码各跳过 `wrong` 是向后兼容扩展的代价；取号与硬链接抄 `questions.place` 是两份文件各自的写法，抽共用要改票 05 的代码，不在本票；四选一的 if 链在 Python、脚本、前端三层各有一处，三层本来就各管各的；`startswith("省掉")` 与 `reach(...)[1]` 是模块内部用法。
