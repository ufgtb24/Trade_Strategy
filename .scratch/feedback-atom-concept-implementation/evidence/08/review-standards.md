# 票 08 代码审查：规范一轴（code-review skill，固定点 f270da4，审的版本 c535a8a）

**规范轴审查**（路径都相对 worktree 根目录。store.py 指 `path2_web/annotation/store.py`，model.ts 指 `path2_web_ui/src/annotate/model.ts`，测试指 `tests/path2_web/test_annotation_store.py`）

**硬违规：无。**
核过的项：注释用中文、docstring 齐全，没有引用研究目录（docs 下的 research），后端只查形状、不认事件类型，没碰边界红线。scan-file-no-backcompat 只管扫描文件，不管标注批次。

**判断题：**
1. **术语**：store.py:141、225、1057 和 model.ts:61 用了「行首块」。这贴着 `path2_web/GLOSSARY.md:116` 里 `_Avoid_` 掉的「node 块」，规范说法是「行首挂的 node」。其中 1057 在拒收原因里，会经 saveError 显示到页面上。
2. **可能的 Mysterious Name**：
   - model.ts:242 新导出的 `copyLine` 和 `annotate/copyRef.ts:79` 的 `copyLine` 同名，意思却不同，违背命名规则 2「一个名字只占一格」。
   - store.py:1025 `_lines_problems` 的布尔参数 `stretch`、`share` 和字段同名，报错文字却写死了「正样本」。
3. **可能的 Duplicated Code**：
   - store.py:883 和 928 的 note 比对整句相同。
   - `b` 加 `nonlocal ok` 的包装有两份（1035、1157）。
   - 「缺少/多出」键检查有三份（827、1048、1103）。
   - `_line_issue_diverged`（666）照抄了 `_issue_diverged`（648）的骨架。
   - 测试 1216、1324 的函数体和 679 相同，同一改动新加的 `_rejected` 没用上。
4. **可能的 Repeated Switches**：
   - model.ts 加了 `CHART_KEY` 表，`applyOps` 的放入和排序仍按 kind 走 if 级联。
   - `canonicalChart`、末尾过滤、拷数组三处各自手列一遍键。
   - `findCut` 是第 4 份同形的查找函数，`stores/annotation.ts` 的 `storedValue` 又按 kind 级联一次。
5. **可能的 Speculative Generality**：`sameCut`（model.ts:276）在 src 里零调用，只有测试用，或许是给票 10、14 预备的。`_check_pairs` 的返回值没人读。
6. **类型契约变宽**：`revs` 改成 Partial（model.ts:189），像是为了让测试能写 `revs: {}`，削弱了「每种 kind 都有桶」这条契约。
7. **nit**：store.py:110「规则不收紧」是描述改动的口吻，不是描述当前状态。
