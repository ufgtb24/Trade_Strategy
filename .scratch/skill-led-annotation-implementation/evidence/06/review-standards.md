# 票 06 代码审查 · Standards 轴（code-review，2026-12-14，固定点 78dbe14c，审的是 360db209）

子代理原文（路径相对 worktree）：

**硬违规 2 处，都轻**

1. `path2_web/annotation/questions.py:30` 写「15 的检查…要用」，票 15 还没开工，违反 CLAUDE.md:47「不写未实现的设计」。
2. `QuestionList.vue:30` 与 `:37`：题开着时 topic 在行头和答题格里各显示一遍（截图里能看到），违反 ui-text-style「不重复界面上已显示的内容」。

**已过**：边界 6 的 grep 为空；悬停说明中英两版齐全，术语用了词表第一名称；等宽字和浅灰底分得开；截图用 device；SKILL.md 只动了索引行；兼容证据齐全。

**判断题（基线坏味道）**

- **Mysterious Name**（碰到命名规则第 2 条）：`choice` 一个名字占了两格。`questions.ts:166` 是 `d.choice === 'choice'`，而 `choiceOrder`、`CHOICE_TIP` 里的 choice 指的是「答法」。
- **Shotgun Surgery**：11 种来源抄了好几处：`questions.py:91` 及其模块说明、`scripts/questions.py:65`、`questions.ts:29`、`QuestionList.vue:153`、`questions.md` 的表。Python 与 TS 各一份难免，其余可以收拢。
- **Duplicated Code**：`QuestionList.vue` 第 48 行和第 67 行的 drop/later 按钮行重复。`questions-choice.spec.ts` 里的 `shot`、`putFixture` 与 `questions.spec.ts` 一字不差，宜挪进 `annotateHelpers.ts`。
- **Repeated Switches**（轻）：「该不该买 / 选择题」的分支散在 `_head`、`_show`、place，以及前端状态里的 `ranges` / `save`。
- **Speculative Generality**（轻）：`answers` 的参数 `questions=None`，可生产调用方每次都传。

## 处理

- 硬违规 1：改。模块说明改成现行说法（type 说这道题从哪来，读的人按它分来源），不提还没做的票；顺手把「spec §4.1 列的那些」改成 §4.1、§4.2（Spec 轴 b1）。
- 硬违规 2：改。题开着时行头不再显示 topic，只在答题格里显示整句。
- `choice` 占两格：改。页面内部的答法里「点了一个选项」改叫 `option`（`QuestionChoice` 的成员），存进标注时才写成回答记录的 `value: choice`；`choice` 只剩存储里那一个意思。
- Shotgun Surgery：不改。各处放的不是同一样东西：Python 与 TS 各一份取值（两种语言），会话侧命令里是中文名，页面里是悬停说明，skill 文字里是给会话看的「从哪来」。取值的同步由测试守着（命令的中文名与 `Q.TYPES` 对得上；vitest 数 11 种）。
- 页面里 drop / later 一行重复：不改。「该不该买」的那一行是票 05 定的摆法（yes / no 与 drop / later 同一行），选择题的选项一行一个、drop / later 另起一行；合成一处要改 05 的摆法。
- e2e 的 `shot`、`putFixture` 重复：不改。本仓库页面测试的惯例是每个 spec 自带这类小函数（二十多个 spec 各有一份）。
- Repeated Switches：不改。两类题的形状不同（一类贴着买点、答案是一条反馈，一类答案是一条回答记录），分支是这件事本身。
- `answers(read_result, questions=None)`：不改。票 05 定下的读回接口是 `answers(read_result)`，票 08 正照它读作答；加成可选参数才不改它。
