# 票 11 审查：规范（code-review 子代理原文，固定点 8e03f087，审的 HEAD 0122fc0a）

这次改动共发现 3 处违反成文规范，其中只有第 1 处是确凿的。另外记了 5 条坏味道，都是判断题。下面的路径都相对 worktree 根目录。

**硬违规**
1. `path2_web_ui/src/components/QuestionList.vue:278/279/313/315`：悬停说明的中文版写的是「那条反馈」「这条反馈的错」。词表第一名称是 `feedback`（`path2_web/GLOSSARY.md:78`），旧代码也一律写「这条 feedback」（`annotate/feedback.ts:342`），违反 `.claude/rules/ui-tip-bilingual.md` 翻译规则 1、5。同一句英文在 `FeedbackPanel.vue` 里却译成「还算这条的错」，两处不一致。`NODES_TIP`（:280）把 node 说成 the stage /「哪一段」，疑似同一类问题。
2. 新出现在界面上的 `skill_upheld`、`skill_cleared`、行标签 `skill` / `said`、题型 `day` 都没进词表，违反 `GLOSSARY-MAP.md` 命名规则 6。`GLOSSARY.md:93` 那一条还只列了两种「亲口说」的来路，少了面板上的改判。按 CLAUDE.md，这条该提示用户拍板，不该由实施者自己改词表。
3. 几个函数缺 docstring（CLAUDE.md 编码规范）：`skill_days._stretch_text`、`questions._is_date`、`days.py` 的 `_label` 和 `run`。

**判断题**
- Duplicated Code：upheld / cleared 这一对取值在 5 处各定义一遍，其中 `questions.DAY_ANSWERS`（:146）没有任何地方用到。
- Repeated Switches：`d.choice === …` 这条判断链在 `annotate/questions.ts:253、286` 和 `stores/questions.ts:126` 各加了一遍，现成的 `isDayReply` 没复用。
- Primitive Obsession：`f"days {fid} {d}"` 这个键在四个地方拼，`say` 里又用 split 拆回来。
- Mysterious：`scripts/ledger.py:234` 用 `("",)` 当哨兵；`skill_days._fact` 直接把 day_cells 输出里的「你标的」替换成「他标的」。
- 新增了跨模块调私有函数：`L._instant`、`revision._day_runs`。

最该修：把 `QuestionList.vue` 悬停中文版里的「反馈」改回「feedback」。
