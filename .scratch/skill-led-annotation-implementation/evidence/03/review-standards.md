# 票 03 代码审查：Standards 轴

审查范围：`git diff 359f7575e44c8e2fbacaa7348813e6bcc77e51af...44b2a794`（code-review skill 派出的独立子代理，看不到执行过程）。以下为子代理报告原文。

**硬违规（成文标准）**
1. GLOSSARY-MAP「命名规则」第 1、2 条：verbatim.py:47 的字段 `where` 和 path2/GLOSSARY.md:79 的 where 撞名，而且随 quotes[].found 存进了文件。`found` 一个名字占了两格，既是来源值，又是 tool_bugs.py:157 存位置列表的键。状态值 `not_bug` 是名词，档值 `tell`/`ask` 是动词，见 tool_bugs.py:65-69。
2. CLAUDE.md「文档只反映当前代码状态」：verbatim.py 模块说明和 `__init__.py` 写着「写定义的出处核对共用它，尺度一样」。实际上 feature_write.py:207 还是自己比，也不去空白。这是票 12 才做的设计。
3. CLAUDE.md「Docstrings」（轻）：`_shape_problems`、`_replace`、`_list`、`_find_quote` 没有说明。对照的 `store._op_problems` 是有的。

**判断题（坏味道）**
- Duplicated Code：tool_bugs.py:310-336 的 `_write_new` 把 `store._write_new` 的「临时文件加硬链接」重写了一遍。tool_bug.py:89/100/166/170 手写了四遍引文截断，和 `_short` 重复，而且省略号加法不一致。
- Shotgun Surgery：跳过毛病记录目录的过滤分两处补，在 round_state.py:148 和 round_checks.py:2248，别名也不一样（`bugs` / `BUGS_DIR`）。
- Repeated Switches：`run` 里的 if 链和 `main` 里的 `verb` 字典都按子命令分支。
- Speculative Generality：`verbatim.contains` 只有测试在调。
- Mysterious Name：tool_bug.py:44/50 的内层函数 `where(p)`、`texts(p)`，名字说不清它们是在加参数。
- Primitive Obsession（弱，store 也是这个写法）：条目是裸 dict，字段表散在 `_KEYS`、`_write_new` 的字面量和模块说明三处。

**没发现问题的**：argparse、rm、单个文件超 1 MB、注释语言、path2_web 边界红线、引用 docs/research 都没问题。夹具里还留着研究子目录的名字，但那是对话记录原文。
