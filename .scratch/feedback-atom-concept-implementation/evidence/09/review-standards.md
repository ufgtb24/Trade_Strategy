# 票 09 代码审查：规范轴（Standards）

固定点：e557d2a（本票分支与调度分支 annotation-path2 的分叉点）；审的是 3ed457b…075f23f 六个提交。审查子代理的报告原文如下，后面附处理。

---

No hard red-line violations; one likely documented-rule breach plus cleanup and several judgement calls.

Red lines checked and passing (cited because the brief names them): frontend stays type-agnostic (CLAUDE.md 代码地图 path2_web) — `lineHeads.ts` only compares dates and reads node names, no pattern/event-type branch; backend projection untouched (no backend source in diff); no `docs/research` reference anywhere in src/tests; `headShapesOf.py` uses `sys.argv`, allowed for test-invoked scripts (CLAUDE.md 编码规范 入口脚本); no new colors — borders use `--line-strong`/`--ink` only (color-vision.md); comments are Chinese.

**(a) Documented-standard breaches**

1. Likely hard — CLAUDE.md 「文档只反映当前代码状态，不写开发历史、不写未实现的设计」 (and CLAUDE.md routes mechanism detail to docstrings, so it applies there). Several docstrings describe not-yet-built work: `draftLines.ts` 「本票…原话里嵌原子由编辑器那张票接上」, 「由整行挑选那张票接上,这里先等于只改这一处」; `lineHeads.ts` 「当前版已不买时退到候选、旧段的退路归另一张票,扩在这里」, 「旧反馈的一次性标准化脚本也要和它取得一模一样」; `LinesEditor.vue` 「正样本 note、盲看作答以后装同一个组件」, 「沿用只有一段 note 时的名字」 (history); `headShapesOf.py` 「脚本以后取到的」.
2. Cleanup under the same rule — `components/feedbackPanel.ts` still exports `noteHeight` with module doc line 16 "NOTE_MAX_H / noteHeight:note 文本区…"; it is no longer used anywhere (`LinesEditor.grow` re-implements it inline), so it is now dead code with a stale docstring.
3. Judgement (ui-text-style.md: 字段名用名词，状态用枚举或布尔值) — fixed label `leaves shared issue` is a verb phrase, not an enum/noun; spec wording drives it, so flag rather than fault. `old nodes`/`dropped` are new fixed UI words; per CLAUDE.md, ask the user whether they go in the glossary.

**(b) Baseline smells (all judgement calls)**

- **Repeated Switches / Shotgun Surgery:** old-shape vs new-shape branching recurs across three files: `saveProblems` (`d.lines ? … : …` ×2), `draftToFeedback` (×2), `draftOf`, `save`, `resize` (`if (f.lines) draft.lines = f.lines`), `panelIssues`/`panelNeedsChoice` (`!panelNew.value`), `issueChoices` (`!r.feedback.lines`), `annotation.ts` (`|| o.feedback.lines`).
- **Duplicated Code:** "line has a head" written twice — `hasHeads` (`l.nodes.length > 0 || !!l.base?.stretch`) and `mergeUp` (`lines[i].nodes.length || lines[i].base?.stretch`); worth a one-line helper. `hitShapes` repeats `if (refNode !== null && x.node_id === refNode) { const s = span(x); if (s) refs.push(s) }` for bound events and children. `LinesEditor` default `maxLineH: 160` duplicates `NOTE_MAX_H = 160`. `headShapesOf.py` copies `e2e/referenceOf.py`'s setup (sys.path, PatternRegistry, `getattr(mod,"load_params")`) and hardcodes `run_app(..., "1900-01-01", TRAIN_END, ..., 20)` while `annotation/revision.py` already defines `FIRST_DAY` / `LABEL_HORIZON`.
- **Mysterious Name:** `stored` means two things — `FeedbackPanel.stored?: true` ("record was already new-shape") vs the `stored` param of `eventGroups`/`headBlock` (saved reference spans). Same concept has three names: `legacy` (code) / `old nodes` (UI) / `oldContent`. Pure-function names collide with store methods, forcing three import aliases (`mergeUp as mergeLineUp`, `splitLine as splitDraftLine`, `toggleNode as toggleLineNode`).
- Not Speculative Generality: `LinesEditor`'s `tid`/`placeholder`/`maxLineH` props are justified by atom-feedback spec §1 「一个组件三处用」.

---

## 处理（提交 cb2d0fd）

- (a)1 改了：各处说「哪张票接上」「以后」「沿用旧名」的话删掉或改成只写现状；`lineHeads.ts` 改说「取法的答案写在前后端共用的例子文件里：前端单测逐例核这里，后端测试核后端取到的四样与它的一致」。
- (a)2 改了：`LinesEditor` 的行高改用 `noteHeight`，默认上限改用 `NOTE_MAX_H`；`feedbackPanel.ts` 的说明改成「原话每一行的文本区」。
- (a)3 改了 `leaves shared issue`：改成键 `issue`、状态 `leaving`、`others n`（名词键 + 状态值）。`old nodes`、`dropped` 是否进词表，列进完成记录请用户定（这两个词只是界面固定字，没进词表）。
- 「行首判断写两遍」改了：提成 `draftLines.ts` 里一个 `headed`，`hasHeads`、`mergeUp`、`toStoredLines` 共用。
- `headShapesOf.py` 改用 `FIRST_DAY` / `LABEL_HORIZON`；和 `referenceOf.py` 共用开头三行没有合并（两个都是 e2e 专用小脚本，合并要另起一个模块，不值）。
- `stored` 两义改了：面板上的标记改名 `storedNew`；`headBlock` 的 `stored` 参数（存下的基准 event 起止）不改，它和例子文件的字段名一致。
- 不改的坏味道及理由：旧形状 / 新形状的分支散在几处——两种形状是 spec 定的过渡期并存（旧的照旧读、照旧存），每一处分支对应一条不同的规矩（能不能存、存成什么、列不列 issue、拖边带不带 lines），收成一个多态对象反而要把这些规矩挪离它们各自的调用点；`legacy` / `old nodes` / `oldContent` 三名：`legacy` 是面板状态里那一列 node，`oldContent` 是「按旧形状存时的内容」，不是同一个东西，`old nodes` 是 `legacy` 的界面字；三个 import 别名：纯函数与 store 动作同名是有意的（store 动作就是对纯函数的包装），别名只在 store 一个文件里；`hitShapes` 里两处取基准段只有两行，不提。
