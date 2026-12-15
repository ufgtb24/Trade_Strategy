# 代码审查·规范一轴（票 13）

固定点 `96d3a29e`（本票分支与 `annotation-path2` 的分叉点），审到 `89013b13`。审查代理只读 diff 与成文规范，看不到执行过程。下面是报告原文，处理写在末尾。

---

这次的规范审查只找到 1 处算得上违反成文规范，而且偏差很轻；其余都是基线坏味道，属于判断。禁用路径的 grep 结果为空（`skill-led-annotation`、`docs/research`）。

**硬违规（成文规范）**
- **`README.md` 超出票的范围。** 依据是拆分文件「各票共用的执行边界」第 13 条：行为票只写票里点名的那份 references，SKILL.md 至多改自己那一步一两行、索引一行。票 13 没点名 README，这次却在里面加了一句新说明。`between-rounds.md`、`questions.md` 和 SKILL.md「还没做出来的」表里删的那一行，都只是替换原来写着「票 13」的占位，算配套改动，偏差轻。
- 顺带一个次要的：`path2_web/annotation/attach.py` 的 `_todo_entries`、`_skill_entries` 没有 docstring，后者带着挂法的算法。依据是 CLAUDE.md「编码规范」里「函数说明用途、参数、算法逻辑」。不过既有的 `ledger.py` 缺的比例差不多。

**基线坏味道（判断）**
1. **可能是 Duplicated Code**
   - 外壳 `scripts/attach.py` 的 `_sentence` 按行切文字的回退，和 `store.text_marks` 里那句逐字相同，还把文字键写死成 `note`。
   - `run` 里的 `same = …` 自己按同名并组。模块说明把同名合并归给 attach 模块，并说外壳「只是外壳」。
   - `_question_fids` 重写了 `backlog.covers`，它自己的 docstring 写着是「同一个认法」。
2. **可能是 Primitive Obsession**
   - `_object_fids`、`_said_entries` 两处手拆一处的键（`key.split(" ")`），而 `ledger.parse_place` 已经有了。另外靠 `f-` / `w-` 前缀猜对象种类。
   - `MISJUDGED = "误盖"` 拿自由文字的 category 当行为开关，会话传 `--category` 时打错一个字就静默失效。
3. **可能是 Duplicated Code**
   - 外壳的 `_SECTIONS`、`_PATTERN_SECTIONS` 用字面串重写了住处名，没用 `A.FEATURE_DEF` 这些常量。
   - 「页面上/对话里（时刻不明）」这段格式在两个文件里各写了一遍。
   - 模块里写的是 `stored.get("features")`，没用 `L.PLACE_FEATURES`。
4. **可能是 Mysterious Name**：`mine` 在三处各指一样东西；`_names` 返回的是引用，不是名字；`_Ctx.fix` 和 `gone` 的意思看不出来。

**小问题**
- `attach.py` 第 61 行导入了 `store`，但没用到。
- `_misjudged(a, rounds)` 的参数 `a` 没用到。
- `ledger.py` 里「一处的值:种类 → …」这句注释现在落在 `PLACE_FEATURES` 上方，而不是 `PLACE_KINDS` 上方。

**看过、按惯例不报**：SL-V3、spec §、D 编号都沿用 `backlog.py` 的既有写法；「只带原子的写法」「自动匹配」是照抄 `mentions.py`；「票 14 补」这种占位和既有 references 一样；防的错的字母都在 SKILL.md 的表里。

---

## 处理（提交 `0c766786`）

- README：撤回，恢复成分叉点的样子。SKILL.md 三处（第 4 步那一行加链接、索引一行、删「还没做出来的」里 13 那一行）照 08、06 的先例留着：后两处是每张票合回都做的，第一处只把已有的名字换成链接。
- 补了 `_todo_entries`、`_skill_entries` 的 docstring；`_Ctx` 的 docstring 写明 `gone`。
- `_question_fids` 改用 `backlog.covers`；一处的键改用 `ledger.parse_place`，对象种类按种类认、不靠前缀猜（escalation 的组名是反馈编号的照反馈认，是特征编号的照特征认，别的丢掉）；`PLACE_FEATURES` 改用常量。
- 外壳的小节表改用 attach 的住处常量；同名几条改由 `attach.same_name` 给（加了单测）。
- 改名：`_names` → `_counted`，`fix` → `resolve`，`mine` → `recorded` / `skill_side`。删了没用的 `store` 导入、`_misjudged` 的参数 `a`；`PLACE_FEATURES` 挪到 `PLACE_KINDS` 之后。
- 没改：
  - `_sentence` 的按行回退：存储没有对外的「取一条记录第几行」的函数，`_TEXT_KEYS` 是私有的；反馈、样本的文字键就是 `note`（store 模块说明），回退只在没有 `lines` 的旧记录上走。为一个外壳加存储的公开函数不值。
  - 「页面上 / 对话里」两处格式：一处是命令外壳打印「同一处现在的值」，一处是模块里一条句子的附注，字相同、用处不同，抽出来反而要多传一层。
  - `MISJUDGED` 用 category 认：毛病记录的类本来就是自由文字（tool_bugs 模块说明），说明里给的是整条命令、类照抄；改类或标成不是毛病就不再提醒，正是想要的（他后来说不是误盖）。
