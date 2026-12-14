# 独立审查：Standards 轴（code-review，固定点 fc334974，审的是 b35a29bb）

子代理原文：

**成文规范**

- **硬违规（轻）**：`transcript.py` 的 22 个函数里有 11 个没写 docstring，其中逻辑不简单的是 `_render`（:316）、`_assistant`（:240）、`_answers`（:292）、`main`（:356）。`_events` 有 12 个参数，docstring 里一个都没说明。依据是项目 CLAUDE.md「编码规范」的 Docstrings 条；同类的 `verbatim.py` 每个函数都有。
- **核过、没有违反**：第 6 条，diff 里 grep 不到 `skill-led-annotation`、`docs/research`；第 11 条，本 diff 里没有派子代理的地方，同类的 `annotation-unjudged-days.md` 也不带纪律片段，这事归派工那张票。代理红线已写进代理定义；注释和文档都是中文。有一点留意：代理定义里写了「只认这两样…一律不读不用」，派工方照规矩附上的纪律片段也可能被它丢掉。

**坏味道（都是判断题）**

1. **Duplicated Code**：`_result_text`（:310）和 `verbatim.py:169` 一字不差；`_load`（:98）和 :206 的内容归一，又把 `verbatim` 的解析做了一遍；登记工具调用在 :180 和 :250 各写一遍。两份解析一旦各改各的，文件头承诺的「和凭据关同一尺度」就保不住。
2. **Mysterious Name**：类名 `Event`、函数名 `_span` 撞上 `path2/GLOSSARY.md:44`、`:47` 的词条（GLOSSARY-MAP「命名规则」第 2 条）；`full` 在 `timeline` 里是三元组，传到 `_events` 就成了布尔；`_resent` 听着像判断函数，其实返回的是标签。
3. **Data Clumps**：`(where, at, order)`、`(asks, tool_names, siblings)`、`(marks, verbatim)` 总是成组传，`_events` 因此有 12 个参数。
4. **Primitive Obsession**：用 `who==""` 当「只计数」的暗号（:257、:326）；测试 `_his_bodies` 只能靠前缀和缩进去反解输出。
5. **Speculative Generality**（最弱）：`--clip` 这个参数，代理定义里没有一步用到。

## 处理（51110e71）

- 改了：缺的 docstring 全补；`_events` 等收进一个读取器类 `_Reader`，跨条目的状态挂在它身上，位置三件并成 `Spot`；登记工具调用只留 `_remember_tools` 一处；`Event`→`Item`、`_span`→`_gap`、`_resent`→`_speaker_label`，`full` 只在读取器里是三元组；只计数的工具调用改用 `Item.tool_call` 标记位；去掉 `--clip`；代理定义「只认这两样……一律不读不用」改成「派工给你这两样；……看法、预判……一律不用」。重构前后在第 4 轮记录上输出逐字相同。
- 没改：`_result_text`、`_load` 与 `verbatim` 里的同名私有函数相似——他的字直接取 `verbatim.texts`（凭据关用的同一个函数），本脚本自己解析的只有不算他的话的那几样，两份不会在「他的话」上走样；共用要么从脚本里引私有函数，要么改 `path2_web/` 把它变成公开接口（会挑中全部页面测试），为三五行不值。测试靠前缀和缩进反解输出（第 4 条后半）：测的就是代理看到的那份文字，照留。
