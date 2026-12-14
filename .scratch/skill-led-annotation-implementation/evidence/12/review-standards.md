# 票 12 代码审查：Standards 轴（code-review 子代理原文，2026-12-14，固定点 c95a09f1，审的是 1b93b2e9）

**一、违反成文规范（硬）**

1. **`agree` 一名两用**：`path2_web_ui/src/components/QuestionList.vue:93` 的起草题按钮叫 `agree`。可 `agree` 已经是切法记录里「认可」的界面词（`path2_web/GLOSSARY.md:133`，`LinesEditor.vue:23` 上看得见）。违反 `GLOSSARY-MAP.md` 命名规则 2「一个名字只占一格」。
2. **`new` 一词两义**：同一张题卡里，`QuestionList.vue:66` 的 `new` 表示新建特征，`:75` 的 `new` 是新句的字段名。违反同一条规则。
3. **改了票没点名的 references**：`references/questions.md` 新加了「起草题」一节，票 12 只点名了 `between-rounds.md`。违反 ticket-breakdown 边界 13。连带 `SKILL.md` 改了两行索引，边界 13 原文是「索引一行」，算擦边。
4. **同一句英文两种中文**：`src/annotate/lineAuthors.ts:42–46` 里，同一句英文一处译成「你点了 agree 的」，一处译成「你同意的」。另外 "before drafts were marked" 和「起草题出现之前」意思也对不上。违反 `ui-tip-bilingual.md` 翻译规则 5。
5. **重复显示**：`PatternPanel.vue:23–26` 的 drafted 块把上方定义里的整行文字又列了一遍。违反 `ui-text-style.md`「不重复界面上已显示的内容」。

另有一处不算违规：`CLAUDE.md:86` 还写着写定义「都在两轮之间」，和放开到开着的轮冲突。这句的修改已排给票 25。

**二、坏味道（判断题）**

- **可能是 Mysterious Name**：`path2_web/annotation/questions.py:430` 的 `agreed()` 在他点了「好」时返回 None，没点时返回原因句，真值和名字正好相反。
- **可能是 Speculative Generality**：`questions.py:106` 的 `DRAFT_ANSWERS` 定义了没人用。
- **可能是 Duplicated Code**，三处：
  - `draft.resolve` 和 `write_feature_definition._target` 是同一套认特征的逻辑。
  - 两个写定义脚本里处理 `--question` 的整段，加上合并对话记录那几行，三处重复（`write_definition.py:114`、`write_feature_definition.py:114`、`scripts/questions.py` 的 `_place_draft`）。
  - `changes.py:647` 把 `:399` 的循环又写了一遍。
- **可能是 Repeated Switches**：agree / disagree / drop / later 这串判断出现三处（`annotate/questions.ts:216`、`:248`，`stores/questions.ts:125`）。
- **可能是 Data Clumps**：state、history、ledger、transcripts 四个参数从 `draft.problems` 一路同传到 `_quote_problems`。
- **可能是 Feature Envy**：`draft.py:148–149` 和 `:266–269` 直接拿 `feature_write` 的私有函数 `FW._entries`、`FW._wording`。
- **可能是 Divergent Change**：`draft.py:316` 和 `:346` 两个只给命令行用的读文件函数，和起草题、规则二放在同一个模块里。

**三、查过、没有问题**

- 改动文件里 grep `skill-led-annotation` 和 `docs/research`，结果为空。
- 测试不 import 私有名，也不碰真标注目录。
