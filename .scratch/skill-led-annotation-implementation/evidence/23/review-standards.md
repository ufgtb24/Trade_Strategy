# 代码审查：规范轴（code-review，固定点 37df46c4，审的是 62f2e297）

结论：没有违反红线或硬性规范的地方。有四处文档没跟上代码，另有几处属于判断题的坏味道，都不挡合回。

**一、文档没跟上（依据 `docs/agents/implementation-tickets.md`「Completion artifacts → Document」：模块用法写在模块自己的文档里，测试要求写在测试文件头）**

1. `path2_web/annotation/ledger.py`：模块文档的「公开的东西」清单没有列出新增的 `answer_of`、`chat_answers`、`question_answers`。这三个已经有三处在调用。
2. `path2_web/annotation/questions.py`：「给读的人的取法」没有列 `answer_from_value`。同一段里 `answers()` 仍写作「每道题现在的作答」，其实它现在只算页面这一半（这条可商榷）。
3. `tests/path2_web/test_annotation_ledger.py`：文件头「钉住的要求」没有补「对话里答过的题算答过」。另外四个测试文件都补了，只漏了这一个。
4. `path2_web/api.py` 里 `/questions` 的文档：一句写「同一份判法见 questions.answers」，后面又写「对法照 ledger.answer_of」，同一个判法指向了两处。

**二、坏味道（都是判断题）**

- **重复代码，最值得改**：`chat_answers` 和 `question_answers` 的循环逐字相同。`chat_answers(s, qs)` 和 `question_answers(s, None, …)` 结果完全一样；`question_answers` 里「read_result 为 None」那条分支没有调用方用到。保留一个函数就够了。
- **多余的通用性**：后端给 `chat_answers` 下发了 `value/at/quote`，前端也为它定义了 `ChatAnswer` 类型，但 store 拿到后只留下 `pattern + 题号` 当键，那三个字段页面不用。
- **账本「一处」的写法散落在外**：`answer <题号>` 的键名在 `ledger.py` 之外又写了两遍（会话侧 `scripts/questions.py` 的 `v.place == f"answer {q['id']}"`、`answer_from_value` 的 `v.place.startswith("answer ")`）。会话侧脚本里「页面上的作答和账本里的取晚的」合并逻辑宜搬进库里。
- **小问题**：会话侧脚本里 `mine = [...]` 重复按 pattern 过滤了一遍，`Q.read(rounds, a.pattern)` 已经按 pattern 读过。

**三、核过不算问题的**：前后端边界（后端只拿题号、日期去账本里对，不含走势语义；前端只认后端给的键）；会话侧脚本与 `migrate.py` 用 argparse（限制只针对人手动跑的入口脚本）；`answer_of` 在函数内部 import（`ledger.py` 原有写法）；代码里引用 `spec §`（改动前已有）。

**四、`migrate.py` 和证据目录**：合规（读标注只经 `read_annotations`；护栏拦住在主目录或任何 worktree 里运行；没有带变量的 rm；不引用 `docs/research/`；没有超过 1MB 的文件）。一处判断题：`evidence/23/run2/draft.yaml` 记的是会话临时目录里的路径，改成指向证据目录里那份更干净。
