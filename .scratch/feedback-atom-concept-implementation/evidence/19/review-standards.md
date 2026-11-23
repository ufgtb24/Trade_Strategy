# 票 19 独立审查：规范一轴（code-review，固定点 1c0e6cf，审的是 ac5043b）

这次改动有 4 处违反文档规范。我判为硬违规（前两条最实），另有 5 处属判断题，还有 3 处看着像问题、其实不算。

**硬违规（违反有文档的规范）**

1. **文档引用了不存在的代码**：`path2_web/annotation/heads.py:16` 的模块说明写「和界面行首认切法记录用的是同一条规矩（`path2_web_ui/src/annotate/headCuts.ts` 的 `sameCut`）」。这个文件只在还没合回的 `impl/10-head-endpoint-cuts` 分支上，本分支 HEAD 和 `annotation-path2` 都没有。违反 CLAUDE.md「文档只反映当前代码状态，不写…未实现的设计」。
2. **写了开发历史**（同一条规范的「不写开发历史」）：
   - 运行时输出文字：`revision._check_text` 里的「或 round 文件是在这项改动之前定的」，几轮之后读的人不知道「这项改动」指哪一次。
   - docstring 和注释：`changes.py` 的「结果和以前逐项相同」，`revision.py` 的「round 文件里逐键和以前一样」「旧标注上摘要和以前逐项相同」。
   - SKILL.md 的「第 2 步的新几节要用」。
3. **用了词表回避的词**：「转成时段」里单说「时段」，出现在 `changes.py` 模块说明、`_cut_items`、`revision._cut_change_lines`、`round_digest` 的 docstring 和 SKILL.md。`path2_web/GLOSSARY.md:121` 把单说「时段」列为 `_Avoid_`，应写「转成现象时段」。
4. **同一个名字占了两格**（GLOSSARY-MAP「命名规则」第 2 条），都在 `heads.py`：
   - `landing()` 返回的 `seen` 指「截到当天的那部分」，而存储里的 `seen` 指「见到的段」。
   - `pos_conflicts()` 返回的 `ref` 指一份切法记录或 `(反馈编号, 行号)`，而同一模块 `shape_groups` 里的 `ref` 指基准 event 起止。
   - `relation(a, b, bars)` 的参数 `bars` 是交易日对象，返回值里的 `"bars"` 却是根数。

**判断题**

- **「块」接近回避词**：`_hanging_lines` 的 docstring「行首里这个 node 的块」、`heads.py` 的「这一块」「块没有见到的段」、`changes.py` 的「第几块同名」，都接近 `path2_web/GLOSSARY.md:116` 回避的「node 块」，规范说法是「行首挂的 node」。
- **新函数缺 docstring**：`_cut_form`、`_mk`、`_landing_text`、`_against_text`、`_stretch_text`、`_spans_text`、`_bars_diff`。基础版本的 `_span` 也没有，算有先例，问题较轻。
- **模块说明里写了实测数**：`revision.py` 的「new_step 上一只约多 6～22 万字节…19 只…3.8 MB」是某个 pattern 当时量的数，会过时。基础版本里只在示例命令中出现 new_step，没有这类实测数。
- **重复代码**（Duplicated Code）：
  - 否认 / 补认 / 切法的三选一写了三次：`changes._cut_form`、`heads.pos_conflicts` 的 `"deny" if c.get("deny") else "add" if c.get("add") else "cut"`、`_digest_cuts` 里内联一份。
  - 已经有 `heads.stretch_span`，「到当天」的起止却在 `pos_conflicts`、`_line_dates`、`_line_landing` 里又内联了三次，形如 `(st["start"], fb["end"] if st.get("to_day") else st["end"])`。
  - `ends = {sp[0 if key == "start" else 1] for sp in cut["seen"]}` 加上同样的三种分支，在 `changes._end_agree` 和 `revision._cut_end_text` 里各写一份。
  - 「没比 / 读不到行情 / 核不了」三段判断在 `_check_text` 和 `_line_landing` 里重复。
  - 「哪些股票算标过」的判定在 `pool_sample._annotated_symbols` 里又写了一份，没用 `heads.cut_symbols`。
- **新旧两种取法并存**：`round_digest` 新算的 `conds` 会考虑 `session_problem`，但 `_digest_samples` 那次调用仍用旧的内联写法 `((m or {}).get("session") or {}).get("conditions") or []`，没考虑它。

**核对过、不算违规**

- 按规范在改动文件里 grep `docs/research`，会命中 `.scratch/annotation-path2/spec.md`，但那是原有内容，这次 diff 新增 0 处。
- 测试数据里有「派发」，基础版本的测试里已有先例，红线管的是机制代码。
- docstring 引用 `.scratch/…/spec.md` 的写法，和 `cut_check.py` 等现有模块一致。
