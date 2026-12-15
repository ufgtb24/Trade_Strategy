# 票 17 独立审查：编码规范轴（code-review skill 派的子代理，2026-12-15，固定点 45f95b37369e，审到 e1b625bb）

**硬违反（成文规范）**
1. 违反 CLAUDE.md「Docstrings」：有 5 个非平凡函数没有 docstring。
   - `path2_web/annotation/fix_run.py` 的 `_prepare`（351 行）、`_run_claude`（567 行）
   - `path2_web/annotation/fix_guard.py` 的 `_check_shell`（98 行）、`_inside_annotations`（306 行）、`main`（320 行）
   - 短 helper 不写 docstring 是同包的惯例，不计。
2. 违反 CLAUDE.md「文档只反映当前代码」：
   - `fix_run.py` 模块说明里的「运行记录字段」漏了 `carried` 和 `claude_pid`。
   - `FIX_SKILL` 那行注释写「票 20 建」，写的是还没实现的事。
3. 违反 SKILL.md「对他说话」的 N（不出现文件名）：`between-rounds.md` 105 行让会话把运行前那份标注的保存路径告诉他。要么在 skill 里写明这是例外，要么换成业务说法。

**判断题（基线坏味道）**
- Duplicated Code
  - `fix_guard.py` 里「要跑 run_path2_web.py…」这句和同一个判定共出现 4 处（125、131、163、171 行）。
  - `fix_run._BATCH_RE` 照抄了 `store._FILE_RE`，注释自己写着「同 store」。
  - `_write_record` 与 `_queue`、`_records` 与 `_waits` 各是同一形状写了两遍。
- Speculative Generality
  - `_check_interpreter` 的 `line` 参数没有用到，`_check_segment` 收它只为转手。
  - `start --reason` 在 skill 文字里没有任何地方传。
- Feature Envy：`scripts/tool_fixes.py` 从 67 行起，这个自称「只是外壳」的脚本自己算 `told`、去翻 `r["tainted"]["kept"]`。
- Mysterious Name：`_provision` 里的局部变量 `manifest` 遮住了同名的模块函数。
- Primitive Obsession：运行记录用的是裸 dict 加字符串状态。

字母标注、argparse 用法和 rm 条款都没有问题。另外有一处正确性问题不属于本轴：`Stop` 的报错会显示成「没起:没起:」，前缀重复了一次。
