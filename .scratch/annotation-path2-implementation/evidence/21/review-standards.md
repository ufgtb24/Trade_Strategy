# 票 21 Standards 审查（c2b581b...HEAD，不含 evidence/）

## 硬违规：无

- 注释和 docstring 都是中文，新函数（`referenceSpansIn`、`referenceIn`、`putOld`、`backendRangeReference`、`_RANGE_KEYS`）都写了用途。
- 后端守住了纯投影层：`store.py` 只查形状和「起止变没变」，`match.py` 只比日期，起止由页面算。
- `PROBLEM_HINT` 放在 `:title` 悬停里，符合 `ui-text-style.md`。
- 旧记录没有 reference 也照读，这不违反 `scan-file-no-backcompat.md`：那条只管 scan 文件，标注是用户数据。
- 改动里没有 `docs/research` 引用。

**交主会话（不算本票违规）**：`path2/GLOSSARY.md:154` 仍写基准 node 是「判断整族反馈说的这一次」，而 `match.py` 和 `types.ts` 已引这条词说「三种反馈」。票 21 第 50 行明写「不改词表（主会话随决策票 17 改）」，所以记下待主会话改。

## 判断题（基线 smell，全部可商量）

1. **测试替身绕过生产规则**：`test_annotation_revision.py` 新增
   `monkeypatch.setattr(store, "_reference_kept", lambda r, ops: [])`。
   - 它关掉的是全部三条保存规则，包括「拖边必须带」，不只是「新建必带」。
   - 同一文件第 469 行已有 `_write_raw`，可以直接写旧记录。
   - 这样本 diff 里种旧记录就有三种做法：monkeypatch、`_write_raw`、e2e 的 `putOld`。
2. **Mysterious Name（`saveProblems(d, editing)`）**：`resize` 改的是已有记录，却按 `editing = false` 查。docstring 已改成「新建的、拖边改起止的按 editing 为假查」。参数名说的是「在改已有的」，实际意思是「起止没变」。可考虑改名，例如 `keepsRange`。
3. **Mysterious Name（store.py）**：
   - `_reference_kept` 现在也管「新建必带」「拖边必带」，名字只说了「保留」。
   - `_RANGE_KEYS = ("start", "end", "target")` 里含 `target`，不只是范围键。旁边有注释，问题不大。
4. **Duplicated Code**：「买点日落在 [start, end] 里的 hit 的起止」这段推导式写了两遍：
   - `e2e/referenceOf.py`：`in_range = sorted({tuple(sp) for hb in buys.hits if fb and any(fb["start"] <= d <= fb["end"] ...`
   - `test_annotation_match.py::test_reference_spans_of_a_day_or_range`

   两处都在测试一侧，后端本来不算起止，可以不抽。
5. **分散**：取 reference 的入口有三处：整族在 `selTarget`，一天、一段在 `open()`（`what.target === 'family' ? what.reference : what.reference ?? referenceIn(...)`），拖边在 `resize()`。三处口径相同，只是阅读时要跳着看。
6. **用词（提示一句「要不要进词表」）**：
   - 源码写「基准 event 起止」，测试和例子文件写「形状起止」，指的是同一个字段。两者都不在词表里，也都不在 `_Avoid_` 里；「形状起止」在 base 和票 21 里已在用。
   - 测试注释里的「票 22 补存的 6 条」把还没做的事当成已有事实写进代码，轻微碰到 CLAUDE.md「不写未实现的设计」。
