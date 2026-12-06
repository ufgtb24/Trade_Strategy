# 票 02 代码审查：Standards 轴（code-review skill，固定点 989dd02，审到 71295ab）

结论：没有硬性违规。有 2 处轻度违反文档规范，其余是可改可不改的代码异味。

## 一、违反文档规范（轻度）

1. `path2_web/annotation/store.py` 的 `_line_issue_diverged`（判断项，最接近硬性）：英文版拒收理由写成 `(原子 and 退出 included)`。依据 `.claude/rules/ui-tip-bilingual.md` 翻译规则 1、7：只有词表词头的第一名称能在英文版里照写中文。「原子」在 `path2_web/GLOSSARY.md:109`，可以照写；「退出」目前不是词头，应按普通词翻成 `exits`。
2. 新存储键 `was`（`{exit: 字, was: "atom"}`）（判断项）：`GLOSSARY-MAP.md`「命名规则」第 1 条也管数据字段，名词指东西，过去分词或形容词指状态。`was` 是动词，单看键名读不出它存的是「退出前原来是原子」。
3. `docs/research` 自查：字面 grep 改动文件命中 14 处，全是两份 `.scratch/*/spec.md` 里原有的行；本 diff 新增行命中 0 处，不构成违规。

## 二、代码异味（都是判断项）

- 同一种分支到处手写（Repeated Switches，连带 Shotgun Surgery）：「字串 / 原子 / 退出」三种元素的区分在 `store._element_text`、`store.body_marks`、`store._body_problems`、`heads.line_atoms`、`heads.outside_text`、`changes._line_key` 各写了一遍；`changes._line_key` 的嵌套三元式最难读。`heads.line_text` 改成调用 `store.body_marks`，同模块另两个函数没走这条路。
- `store.text_marks` 里按 kind 分支散落：三处分开的 `kind` 判断，一个没加括号的 `A and B or C`；`kind != "box"` 这道防护永远不会生效。建议改成按 kind 查的表。
- 重复代码：`_definition_lines_problems` 照抄 `_lines_problems` 的骨架；退出项的规范化键 `json.dumps(e, sort_keys=True, ensure_ascii=False)` 在 `_issue_content` 与 `_exit_items_problems` 各写一次；`_exit_items_problems` 的报错分支把 `_starts(line, text)` 又算了一遍。
- 为将来预留（次要）：`_BLIND_FREE_KEYS` 是只有一个元素的元组，docstring 写着「将来……也加进」，擦着「不写未实现的设计」的边。

## 三、查过、没问题的

注释与 docstring 中文、新函数写了用途；新加的形状报错只有中文，符合 `_envelope_reasons` 的现有约定；测试从别的测试模块导入私有帮手有先例；存储只查形状、不认名字，没有越过「后端是纯投影层」。
