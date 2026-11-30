# 票 20 独立审查：Standards 轴

- 审查对象：worktree 分支 `impl/20-round-ledger-and-head-rules`，`git diff 9cc825ecce796ea02708b6704dfb9275a2f68477...HEAD`，HEAD = 7da7290
- 规范来源：项目 `CLAUDE.md`（= `AGENTS.md`）、`.claude/rules/scan-file-no-backcompat.md`、用户级 `CLAUDE.md`，加 mattpocock-skills code-review 1.3.1 的坏味道基线
- 子代理原文（未改动）：

**硬违规（成文规范）**
1. 单说「时段」，违反 `path2_web/GLOSSARY.md:121` 的 _Avoid_：`SKILL.md:156`「默认按时段」，`line-heads.md:45`「这段时段」，`.scratch/annotation-path2/spec.md:1101`。
2. 「两头的陈述」贴近 _Avoid_ 词「切法陈述」（web:130），是疑似漂移：`line-heads.md` §8 标题、`SKILL.md:172`、`checklist.md:18`。
3. `test_annotation_ledger.py:23` 的 docstring 写「随手写」，代码里是「随手拨的」，违反「文档只反映当前代码」。
4. 缺 docstring（编码规范）：`AtomSource.part`、`_esc`、`test_switch_accepts_no_app`。

**坏味道（判断）**
- 可能是 Mysterious Name：`reads`/`Reads` 和已有的 `readings` 容易混；`record_rename` 的 `new_row` 和别处的 `new` 意思不同；`current_node(name, mapping)` 的 `mapping` 撞上 mapping 文件；作答键 `text` 说不出含义，且作答键词性混杂（GLOSSARY-MAP 命名规则 1）。
- 可能是 Primitive Obsession：`to:`/`prevail:` 这套字符串约定由 `_cut_answer`、`_RE_CUT`、`decisions` 各解一遍；「编号/行号」有三处 `rsplit`。
- 可能是 Duplicated Code：`_NODE` 与 `_NODE_RE` 是同一个式子；三个编号正则字符类不一致，只有 `_CUT_ID_RE` 排除「」；条目写法「段 n / 口径 m」拼了三次；`generic()` 复制了 `bars_only()` 的读行情。
- 可能是 Speculative Generality：`_row_ids` 的 `new`/`from_ids` 分支从没用过，`record_atom` 又把它内联重写了一遍。
- 可能是 Shotgun Surgery：作答清单散在 `CUT_ANSWERS`、docstring、argparse help 和两份 md 里，`--choice` 去掉 `choices=` 后也没用 `CUT_CHOICE_FORMS` 校验。
