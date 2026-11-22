# 票 02 独立审查：编码规范轴

审查范围：`git diff e557d2a1d0b8f7e238a94b5e672b2d5fd1848ebd...HEAD`（本票分支 `impl/02-feature-definition-writer`，审的代码到 `7edfa9e`）。审查子代理只读，看不到执行过程。以下为它的报告原文。

---

**编码规范轴审查结果（只读，未改任何文件）**

**硬违规（成文规范）**
1. `scripts/write_feature_definition.py:113` 的核对输出里打印「每条挂了出处（K7）」。K7 只在 `.scratch/feedback-atom-concept/spec.md` 里有定义，skill 和代码里都查不到，内部编号就这样进了运行时输出。违反项目 CLAUDE.md「创作 skill · 运行时只对用户暴露业务层」。这条偏软：输出先给会话看，但会话可能原样转述给用户。
2. `feature_write.py` 里的 `_format_problems`、`_notices` 没有 docstring，违反 CLAUDE.md「编码规范 · Docstrings」。程度轻，同级的旧脚本也缺。
3. 三处口径不齐。CLAUDE.md 的 `annotations/` 那行只写了「写特征定义」，没写 `store.py` 说明和 SKILL.md 红线 4 都写了的「或新建特征」。

**判断题（坏味道基线）**
- 可能是 Duplicated Code：
  - `feature_write._keyed` 几乎照抄 `feature_definition._parts_by_key`，键一样，「/ 口径 n」标签也一样。
  - 冲突与未同步那段判断、`REREAD` 照抄 `write_definition.py`。
  - `_ledger` 里取 `session.conditions` 写了两遍。
  - 一元素列表的缓存又写了一遍 `revision._registry` 的活。
- 可能是 Primitive Obsession：
  - `_attached_problems` 用 `part.startswith("例图")` 认例图。
  - `_lock_problems` 靠下标读元组键，如 `k[0]=="item"`、`k[3]` 为 0 表示「不是口径」。
  - `Source.kind` 是字符串，`fid`、`pattern`、`date` 几个字段只对某一种 kind 有效。
- 可能是 Repeated Switches：同一组变化种类在 `_CHANGE_TEXT`、`_print_changes` 的分支、`item_changes` 里各判了一次。
- 可能是 Speculative Generality：票里没有 `--mapping`，只有测试用它。
- 可能是 Mysterious Name：`_ledger_line` 的说明写「MB-V3」，测试文件头写「第 13 节」，都没给文件路径，读者找不到出处。对应 Completion artifacts 一节「Document where readers look」。

**看过但不报**
- 「措辞」：`feature_definition.py` 里原来就这样用。
- 跨模块导入私有的 `_find_mapping`：`ledger.py`、`pool_sample.py` 早有先例。
- skill 脚本用 argparse：规范明文豁免。
- 改动行里没有引用 `docs/research`。
