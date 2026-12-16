# 票 02 代码审查：规范一路（Standards）

审查范围：`git diff 40870e8f4dc67a1e16e38ea91b63671ad2e8d806...a361cb94`（mattpocock-skills:code-review，独立子代理，原文照录）。

这次改动里没有硬违规。成文规范方面有两处软问题，另有三处坏味道（都是判断题）。没发现问题的几项：没有引用 docs/research，注释和说明都是中文，`fixes_problems` 等于 `_bi` 的中文版，原因只有中文也已写进例外清单。检查标记的测试能跑过，不另报。

**成文规范**
1. `path2_web/annotation/tool_fixes.py:308`，`standing` 标了 `# check: none`。按 rules.py「检查分两种」，none 只给「会拒但不是规矩」的函数，拿不准的要标 verdict。可 `standing` 里有决定列不列的规矩：查到内部词的不列、notice 档没写会变什么的不合、question 档的不合。标成 none，rules.py 的 touched 会把对它的改动报成不受管。它本来不会被自动找出，所以干脆不标也可以。
2. `api.py` 里 `_tool_fix_counts` 的说明写了「页头不显示」，`tool_fixes` 模块说明也写了「页头的两个数」。但前端 `path2_web_ui/src` 里还搜不到 fixing、to_merge，这违反 CLAUDE.md「不写未实现的设计」。

**坏味道**
3. Duplicated Code 加 Feature Envy：`api.py:155-156` 拼 `tainted` 和 `running_since` 的写法，与 `.claude/skills/annotation-round/scripts/tool_fixes.py:65-66` 逐字相同。认法只写在一处，输入却在两处拼，违背模块说明自己的「认法只写一处」。另外 api 为此伸手进 annotation 下的四个模块，可以把这段收成 `tool_fixes` 的一个函数。
4. Duplicated Code：`bi(f"{where}: {why}", f"{where}：{why}")` 这个推导式在 `api.py` 里已经是第三处（162、926、937 行）。
5. Mysterious Name 加 Middle Man：`Standing.still` 和属性 `fixing`（只是 `return self.still`）是同一个值的两个名字，字段直接叫 `fixing` 就够了。
