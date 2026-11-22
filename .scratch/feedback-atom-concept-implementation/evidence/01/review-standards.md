# 票 01 独立审查：规范轴（code-review skill 的 Standards 子代理原文）

固定点：`4cc08225a444d2445a6cc03a0498b9aeeb46e10f`（合并调度分支后的分叉点），审查对象：提交 `6541c2f` 为止的票分支。

**结论：** 代码层只有一处硬违规（docstring 写了还没实现的东西），一处界面文字属于半硬，另有一个词表上的不一致需要请用户定。其余都是判断题。

**硬违规**

1. `path2_web/annotation/feature_definition.py` 模块 docstring 第 3～6 行写着「会话经写入脚本代写」「写特征定义的脚本、例图考题与四项核对都照这一份格式读」。这些消费方分别属于票 02 和票 04，都还没实现：现有的 `write_definition.py` 只写 pattern 定义。这违反了项目 CLAUDE.md 的「文档只反映当前代码状态……不写未实现的设计」。

2. `DefinitionField.vue` 的 `PLACEHOLDER = 'gloss keeps its meaning · items: add / delete, never reword'` 算半硬。它是一句放在可见位置的说明句，内容又和 `TIP`、`EDIT_TIP` 重复；textarea 的 `:title` 也换成了和 `definition` 标签相同的 `TIP`。这触犯 `~/.claude/rules/ui-text-style.md` 的「不写口语化的说明句、不重复界面上已显示的内容，解释性文字放进悬停提示」。spec 6.14 G3 要求「写之前就提示」，所以可以留一个占位提示，但应当压短。

**词表与命名（不改文件，建议问用户「要不要进词表」）**

- 界面固定文字新出现了 `gloss`、`items`，接口里也新出现了 change 取值 `gloss`、`item_reworded`、`source`，词表里都没有对应词条。依据是 `GLOSSARY-MAP.md`「命名规则」第 6 条「词表跟界面走」。
- `path2/GLOSSARY.md:141-142` 的「定义 / 特征定义」仍写着「一句话……意思一旦定下就不改」，和本次改动冲突。`manual.md` 改过的那一行引的正是 `:141`，内容已经和出处对不上。

**已核对、通过**

- 代码和测试文件里 grep `docs/research` 为空。`spec.md` 里的命中都是原有内容，规格文档可以引研究目录。
- 注释用中文。后端没有带入走势语义，前端仍然类型无关。
- 没有新增颜色。`✎` 按钮有先例（`FeaturesPanel.vue` 的改名按钮）。定义原文用 `ann-biz` 浅灰底，符合「用户内容」的写法。

**坏味道（都是判断题）**

- **Duplicated Code**：`diff_definitions` 里的 `f"例图（{EXAMPLE_SIDES[0] if key[0] else EXAMPLE_SIDES[1]}）"` 和 `Example.side` 重复。store 里的 `editDefinition` 与 `setDefinition` 也重复，后者现在只剩 `tests/stores.annotation.spec.ts` 在调；协调者限定只能追加，只算坏味道。
- **Data Clumps**：`sources / session_added / line` 这三个字段在 Gloss、Measure、Item、Example 里各写一遍，`_attrs_text(obj)` 靠鸭子类型读它们。
- **Primitive Obsession**：`_Node.example` 用位置元组 `(counts, symbol, start, end, note)`，再用 `Example(*e.example[:4], ..., note=e.example[4])` 拆开。
- **Speculative Generality**：`_Node.kind` 赋了值但从来不读；`Definition.item()` 只有测试在用。例图拆成 symbol 和日期有票里的要求撑着，不算。
- **Mysterious Name**：`_texts` 实际是「条目与口径按位置的索引」；`revision.py` 里有个内部函数叫 `q`；`pattern_changes` 现在连全部特征都返回，名字已经不准。
- **排序拼接隐式**：`changes.py` 的 `_KIND_ORDER` 没加 feature，靠 `head + feature_changes(...) + out[len(head):]` 插进去，前提是排序后 pattern 一定排在最前。这能工作，但可读性差。
- **测试命名**：测试样例名叫 `DIST`、正文里带「派发必须伴随下跌迹象」。spec 第 0 节「代码里不出现派发」防的是产品代码里的开关，测试不算违规；改成中性名字更稳。
