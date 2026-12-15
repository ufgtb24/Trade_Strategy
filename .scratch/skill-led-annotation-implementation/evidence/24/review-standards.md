# 票 24 独立审查：Standards（code-review，固定点 22078525，审的是 1c02ae5c）

这次改动有 2 处违反仓库成文规范的硬违规，证据文件另有 2 处不合证据标准，其余是判断题。

**一、硬违规（成文规范）**
1. `path2_web/annotation/backlog.py` 模块说明第 12 项末尾写了「(旧流程由处理清单要每条有没评日子的反馈都有逐天题兜着)」。这是已删掉的流程，属于开发历史，违反 CLAUDE.md「文档只反映当前代码状态，不写开发历史」。
2. `path2_web/annotation/version_diff.py` 新加的 `_key` 没有 docstring，违反 CLAUDE.md 编码规范的 Docstrings 一条。

**二、证据文件（`evidence/24/`）**
- `README.md` 引的 `test_flips_take_dialog_samples_with_the_previous_rounds_ledger` 不存在，实际叫 `test_flips_take_dialog_samples_with_freeze_time_ledgers`，照着跑不出来，不可复现。
- `README.md`「重放之外」表里有一段用户原话片段，证据里不该有。
- `tally.py` 第 175–176 行的 `if …: pass` 是死代码（判断题）。

**三、坏味道（全是判断题）**
- Duplicated Code：
  - `version_diff._key` 已是第三份同样的排序，前两份是 `round_checks.round_key` 和 `round_step._round_key`。`round_paths` 本来就排好序，取 R 的前一个即可。
  - `backlog._unjudged_problems` 自己重算 `places_moved`，没用 `check()` 里已有的 `moved`；「有没答的题」「挪出去了」两条不拦的判断也和 `_has_destination` 重复。
- 参数过长 / Data Clumps：`_with_said` 有 9 个参数，就地改 `changes` 又返回三元组；里面「换用另一份账本 + 提醒一句」写了两遍。
- Mysterious Name：
  - `_session_at` 读起来像时刻，实际是从 mapping 原样里读会话段。
  - `revision.py` 的 `pos_samples` 现在也喂「样本」一节，里面含负样本。变量是旧的，这次扩大了用途。

**四、合规处**
- 第 12 项检查标了 `# check: verdict`。
- `questions.md` 新加的一行带「(B)」，写明了防哪类。
- 产品代码、测试、skill 文字里没有引用 `.scratch` 或 `docs/research`。

## 处理

- 硬违规两处：改了（去掉第 12 项说明末尾讲旧流程的半句；`_key` 删掉，改按 `round_paths` 排好的次序取这一轮前面那一个）。
- 证据两处：测试名改对；原话片段改成转述。`tally.py` 的死代码删掉。
- 坏味道：`_unjudged_problems` 改用 `check()` 里的 `moved`；`_session_at` 改名 `_session_in`；`round_digest` 里并好的样本变量改名 `merged_samples`。不改的：`_with_said` 的参数数（是 `compare()` 里一段拆出来的私有函数，参数都是那里现成的量，合成一个类型只为它一处用）；两次「换用另一份账本 + 提醒」的说法不同（一个是新的一边、一个是旧的一边，各自提醒的后果不同），留着；第 12 项与 `_has_destination` 的两条例外相同但去处集合不同（第 12 项不认「这一轮改了」「有待办」「升级题答了接受」：那几样不判那几天），不并。
