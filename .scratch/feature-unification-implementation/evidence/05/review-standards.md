# 票 05 规范审查（a85c800...HEAD）

`git diff a85c800...HEAD | grep -n 'docs/research'`：无匹配（exit 1）。

## 违反成文规范（硬，严重度低；依据 CLAUDE.md「文档只反映当前代码状态，不写……未实现的设计」）

1. **写了还没实现的页面行为。** `revision.py:1686` 摘要输出里写「页面保存时给主动引用补建的」，`SKILL.md:160` 写「多半是页面保存时给主动引用补建的」。保存时补建是票 10（Status: ready-for-agent）的内容，HEAD 上的页面没有这条路径（`stores/annotation.ts` 只在给框选特征时新建）。证据脚本自己也写明这一步是「页面以后第一次保存要做的事,这里手写」。
2. **docstring 过时。** `changes.pattern_changes` 的 docstring 仍写「只认……pattern 本身和全部特征的定义」，实际已经还报特征的新建、删除、改名、自动匹配开关和退出。
3. **引用落空。** `changes.feature_changes` 的 docstring 写「见模块说明『特征』」，但模块说明里没有叫「特征」的一节。

术语：我查的 `_Avoid_` 词在新增行里只命中沿用或泛指的用法，比如「账本条件行」「确认 app 注册上了」。`exit_added` / `exit_removed` 沿用已有的 `exit` 键，碰到 `path2/GLOSSARY.md:201` 的 `_Avoid_: exit`，算判断题。

## 坏味道（均为判断题）

- **Speculative Generality / 重复代码**：`RENAME_KINDS = ("feedback", "sample", "pattern_definition")` 没有任何地方用到。同样三个键又在 `revision._RENAME_PLACES` 和 `renamed_old` 的字面量里各写了一遍。
- **重复代码**：`_digest_definitions` 里的 `off_node = [fid for fid in uses if fid in listed and fid not in mapped]` 把 `unmapped_features` 的逻辑重写了一遍，没有调用它。`unmapped_features` 的 docstring 却写「摘要『定义』一节……都照它」。
- **Middle Man**：`round_checks._unmapped` 只有一行 `return unmapped_features(...)`，纯转手；`_state_history_at` 和 `_state_at` 也几乎一样。
- **Shotgun Surgery / 耦合**：「先把改名换进旧状态」散在三处：`pattern_changes` 内部、`revision_report:1214`、`round_digest:2422`。`revision_report` 先换过一遍，`pattern_changes` 里那次就空转，`places` 变成 `{}`。目前那条路径只读 sample 项，所以输出不受影响。另外，「只在 feedback / 负样本原话里用到的不进清单」这条规则在多处 docstring 和文档里重复写。
- **Data Clump**：`(state, history)` 一起传进 `used_features`、`unmapped_features`、`four_checks`、`mention_places`；`read["state"], read["name_history"]["by_name"]` 这样的拆包也写了 3 次。
- **Mysterious Name**：`changes._marks(lines)` 和 `feature_checks._marks(kind, value)` 同名但意思不同；`on_list` / `ON_LIST` 光看名字说不清是哪张清单。
- **Feature Envy**：`feature_checks._part_at` 逐层走 `Definition` 的内部字段，更适合放到 `feature_definition` 里。
