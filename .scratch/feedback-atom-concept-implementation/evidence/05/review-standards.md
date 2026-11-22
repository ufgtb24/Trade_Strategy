# 票 05 代码审查：编码规范（code-review 的 Standards 子代理报告，原样）

固定点 d84aaf47d372ad33f6446f6aae5dc61f90083f09，审到 733a6b9。

## 标准审查：票 05（d84aaf4...HEAD）

整份 diff 里查不到 `docs/research` 的引用，这一项合规。

### 硬违规（违反文档规范）

1. **写了还没实现的设计。** `round_checks._note_line_needs` 的 docstring 写着「一行一行写的新写法(带 lines)按行首核,不归这里」，测试 `test_plan_new_shape_lines_are_not_checked_here` 的 docstring 也说「它的行按行首核」。HEAD 上 `round_checks.py` 里只有这句 docstring 提到行首，没有任何按行首核的代码。这违反了 CLAUDE.md「注」里「文档只反映当前代码状态，不写…未实现的设计」。改法：写成「带 lines 的新写法这里不核」。
2. **skill 文档说的范围比代码宽。** 下面几处都没限定只说旧反馈：
   - `reading-feedback.md` 第 1 节：「摘要给多行 note 逐行标了行号」「多行 note 的每一行写 `line:`」；
   - SKILL.md 第 3 步；
   - `checklist.md` 里讲 `@covers` 的那条；
   - `ledger.md`「读法」：「照摘要里标的行号」。

   代码里，带 `lines` 的反馈 `_note_block` 不标行号，`_note_line_needs` 也直接跳过。违反的是同一条规范。几处都应加上「旧反馈」。

### 判断项（代码异味）

- **重复代码**：「note 没有第 K 行(有字的行是第…行)」在 `ledger.reading_sentence` 和 `round_checks._bad_line_tokens` 里各拼了一遍。`_stale_readings` 又用 `dict(note_lines(...)).get(line)` 自己查了一次。建议在 `plan_marks` 里放一个按行号取行、取不到就报错的函数。
- **重复判断**：`"lines" in fb` 加上 `len(rows) < 2` 在 `revision._note_block` 和 `round_checks._note_line_needs` 里各写一遍。摘要标行号和清单核对靠这两份保持同步，改一处漏一处就会对不上。
- **用字符串代替领域概念**：`line:<反馈编号>/<行号>` 由 `plan_marks.line_address` 解析，生成却是在 `round_checks` 里用 `f"line:{fid}/{k}"` 拼，摘要里又手写一遍。生成函数宜放在解析函数旁边。另外 `_RE_READING` 把反馈编号的写法内联了，这是第三份（另两份是 `ledger._FID` 和 `plan_marks._FID`）。
- **同一意思写在几个文件里**（违反 skill 写作要求「单一出处」）：
  - JZ「原话已写差别就先量」这段，`checklist.md` 和 `reading-feedback.md` 第 4 节几乎逐字相同；
  - `line:` 的写法在 SKILL.md、`checklist.md`（两处）、`reading-feedback.md` 里各讲一遍；
  - 「读法过时就照现在的字重读、重记」在 SKILL.md、`reading-feedback.md`、`ledger.md` 里各讲一遍。

  宜只留在 `reading-feedback.md`，其他地方只放链接。
- **禁止式写法**：SKILL.md 第 4 步的「回忆、复述…的题不出」，`checklist.md` 的「『会被第 N 条挡掉』不算去处」。这两处正面的说法其实已经写了，禁止的那半句可以删。
- **命名**：
  - `_check_plan` 里的 `lines = _note_line_needs(picked)`：`lines` 正是新写法的字段名，宜改叫 `line_needs`；
  - `_stale_readings(rows, …)` 里的 `rows` 指账本的条件行，紧挨着的 `_note_block` 里 `rows` 指 note 的行。
- **词表**：「读法」用 grep 会命中 `path2/GLOSSARY.md:143` 里「释义」词条的 `_Avoid_`。diff 的用法正是那条注里说的另一层意思（会话怎么读一条反馈），所以不算违规。但它现在成了固定句和子命令，可以问用户一句要不要进词表。
- **跨模块调私有函数**：新增了对 `_pattern_objects` 和 `revision._short` 的调用。这和现有的写法一致，只记一笔。
