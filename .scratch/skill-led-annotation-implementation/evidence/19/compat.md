# 票 19 兼容核对（共用边界 10）

脚本 `compat.py`（一次性，跑法：`git show 59763bf2:path2_web/annotation/tool_bugs.py > <临时>/tool_bugs_old.py`，再
`uv run python compat.py <本票 worktree> <临时>/tool_bugs_old.py <主目录>/outputs/annotation_rounds`），在 `c7ec0b25` 之后的工作区上跑：

- 毛病记录目录里同时有一条 `.bug` 和一份本票新加的说明记录 `.brief`：基线（本票之前，`59763bf2`）的 `tool_bugs.read`
  只读出那条 `.bug`，没有读不出的文件——还没更新代码的那台机器读毛病记录不受 `.brief` 影响。
  `round_state.py` 的总览整个跳过毛病记录目录（03 起），也不受影响。
- 主目录真轮次目录只读调 `open_rounds`：`[]`（现在没有开着的轮；各轮都有 `.report.md`）。
- 页面与标注不读毛病记录目录；本票不往标注里加记录、不改题与回答的格式（第三档的题用 06 的 `fix` 题型，字段照旧）。
