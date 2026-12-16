# 票 29 规范审查（Standards）

范围：`git diff 6d00c32d...HEAD`。结论：**没有硬性违规**。下面分两类：第一类是写成文字的规范，但违反得轻；第二类是按经验判断的代码异味，改不改都可以。

## 一、写成文字的规范（轻微）

- **`path2_web/annotation/tool_fixes.py` 的 `brief()`、`apply()`**：两个函数现在多做了一件事，一个记下等回话记号，一个去掉它。但两者的函数说明都没写，只有模块说明和行内注释提到。依据：CLAUDE.md「编码规范」要求函数说明写清算法逻辑。
- **`round_step.py` 的 `_WAITING_HEAD`**：文件头写的是「apply 与 round_step.py replied 去掉」，漏了另一个出口：`clear_opened` 会顺带去掉这个记号（定格、提前结束、cancel 都走它）。依据：CLAUDE.md「文档只反映当前代码状态」。

## 二、判断题（代码异味，不强制）

- **重复代码**
  - `waiting()` 和 `opened()` 的形状校验几乎一样。
  - `clear_waiting` 和 `clear_opened` 的函数体相同。
  - `mark_waiting` 和 `pending_waiting` 重复写了同一个前提：`mark is None or open_rounds(...)`。
- **名字看不出内容**
  - `Status.waiting` 和 `/progress` 的 `waiting` 字段装的是说明记录的编号，名字却读起来像一个布尔状态。GLOSSARY-MAP「命名规则」第 1 条规定：名词指东西，分词指状态。
  - `WAITING_WHO` 放在「该谁」那个位置，装的却是一句指令。
- **为了拼文字临时造对象**：`scripts/round_step.py` 写了 `words(S.Status(step=1))` 和 `words(S.Status(step=S.STEP_OF[...]))`，只是为了拼出步名就造一个假的 Status。
- **为用不到的情况预留**：`progress.ts` 的 `waiting?:` 和单测「旧后端没有这个字段」照顾的是「新前端配旧后端」，但前后端从同一份代码启动。票里要的兼容是「旧代码读新记录」，不是这个。另外 `step === 2 &&` 这道判断，后端已经保证过了。
- **一处改动要改很多地方，skill 文字也变多了**
  - 「brief 记、apply 去掉、没表态就用 replied」这套说法写了六处：SKILL.md 第 2 步第 1 条、resume.md、`scripts/round_step.py` 的说明、模块说明、tool_fixes 的说明、`_WAITING_HEAD`。
  - `rules.py compare` 显示 skill 文字净增 366 字，检查道数没变（净增的限制只管修的运行）。
  - SKILL.md 里「页头随之写第 2 步该他」是在讲机制，删掉它 agent 的做法不会变（按用户「机制说明只在删了会改变做法时才留」的偏好）。
  - between-rounds.md 第 8 节没改：「他没表态就不跑」那条没提要跑 `replied`，而 SKILL.md 把这种情况交给了第 8 节。

## 看过、没问题的

- 会拦人的检查的分类标记：测试通过。
- 悬停说明：中英两版齐全、标点全角，和第 2 步原有的译法一致。
- 后端仍只做投影，符合边界红线。
- 给他看的话里只出现四步之内的步骤号。
- 票号写进注释：仓库里已经普遍这样做，没算问题。
