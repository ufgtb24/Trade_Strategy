# 票 22 独立审查：Standards 轴

审的是票分支 `e4b6663`（固定点 `70e0a7b`，`git diff 70e0a7b...HEAD`），由 mattpocock-skills:code-review 派出的独立子代理完成，它看不到执行过程。

**结论：没有硬违规。** 以下各项已核过，不算违反：
- 用 argparse 可以，脚本由会话调起。
- 没有 rm。最大的文件 41KB。
- JSON 里没有绝对路径、没有 note 原文，也没引用 `docs/research`。
- 没用到 `_Avoid_` 里的词。
- docstring 点名的前端函数都存在。
- dry-run 输出里的 `script_blob` 和 HEAD 上的脚本一致。

**成文标准，轻度**（依据 `docs/agents/implementation-tickets.md`「Completion artifacts」：证据要能认出跑的是哪份代码、读了哪些外部输入）
1. `old_reference.json` 只记了旧版提交 `739a2cf`，没记脚本自己的 blob，而这个脚本不在那个提交里。现在只能靠 `check_extraction.json` 的 `old_reference_blob` 间接对上。这份结果要永久写进用户标注，建议真写之前补上，成本很低。
2. `check_extraction.json` 没记行情指纹，同目录的 `old_reference.json` 和 `plan.json` 都记了。
3. `pytest.txt` 只写了「产品代码与 70e0a7b 相同」，没给核验命令，也没写工作区是否干净。票 18 写了 `git diff --quiet` 命令。

**坏味道（都是判断题）**
- **Duplicated Code**
  - 记代码身份的逻辑在三个文件里写了三遍，键名还不一样（`worktree_dirty` 和 `tracked_changes`）。
  - 写 JSON 再打印的步骤在 `old_reference.py:110`、`check_extraction.py:82` 又写了一遍，没复用 `_dump`。
- **照抄产品私有逻辑**：`backfill_reference.py:215` 内联了 `match._overlaps`；`REWRITE_PARTS` 是 `revision._REWRITE_PARTS` 的副本。现在两边一致，但以后会漂移。
- **Mysterious Name**：票 18 审查点过的 `fb_before[i][1]`（262-263 行）和 `o`、`bd` 这类名字，这次原样带过来了。
- 从票 18 整份复制过来的部分属于冻结证据，可以接受。
