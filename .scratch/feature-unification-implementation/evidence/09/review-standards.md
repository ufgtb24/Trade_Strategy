# 票 09 代码审查:Standards 轴

审查范围:`git diff ee362fd00a8e4c2afc7167565bab3d3621f04b6d...HEAD`(分支 impl/09-exit-one-place,审查时分支尖 0dae4cd)。由 code-review skill 派出的独立子代理写,下面照录。

**一、文档化规范的违反（依据 CLAUDE.md「文档只反映当前代码状态，不写未实现的设计」）**

1. 悬停说明过期:对照窗现在能在盲看标记上退出/恢复,但仍写 `read-only` / `只读`:
   - `path2_web_ui/src/components/AtomPeek.vue:168` `PEEK_TIP`
   - `path2_web_ui/src/components/LinesEditor.vue:367-370`(PLACES_HINT)
   - `path2_web_ui/src/components/FeedbackPage.vue:385-388`(PEEK_TIP)
   - 词表 `path2_web/GLOSSARY.md:138` 的「对照窗」词条也写只读(词表不由实施者改,应向用户提一句)。
2. 注释过期:`atomText.ts:19` 模块说明仍说 `to text` 是 unmarkAtom「去掉标记」(实际改走 exitAtom);`LinesEditor.vue:193`「撤销只换回原话(字与原子)」漏了退出。
3. 写了未实现的设计:`draftLines.ts:38`「页面还没有这一处;blindNoteContent 先备着」,`blindNoteContent`(:311)只有测试调用。是否票面要求归 Spec 轴判断。

**二、坏味道(均为判断项)**

- Data Clumps / Shotgun Surgery:`text, atoms, exits` 三样一起穿过 withText、setText、splitByNewlines、removeRanges、RowSnap、LinesOps.setText、commitLine;参数位置不一致(`removeRanges(…, caret, exits)` 把 exits 放在 caret 后;`LinesOps.setText` 的 exits 可选而 atoms 必填)。
- Duplicated Code:`x.prior ? { exit, prior } : { exit }` 在 bodyOf、fromBody、bodyWithoutAtom、bodyRenamed、copyExits、model.ts copyBody、LinesEditor segmentsOf 出现 7 次;copyBody 仍用 `'atom' in e` 而同文件新加了 isAtomPart。逐行累计偏移在 fromNote、recordMentionLines、noteExitsOf、peekLineSegs 各写一遍。
- 重复谓词 + Middle Man:spanAt 重写了 atomInside/atomEndingAt/atomStartingAt 的判断,atomAt 成了一行转调。
- Primitive Obsession:`exits.ts` 的 `Span = [number, number]` 同时承载 UTF-16 下标(exitSpans)和码位下标(bodyMarks),单位只靠注释区分;又与 `AtomSpan {s,e}` 并存,来回换。
- Speculative Generality:`hints.ts` featureMarks 新增参数 `outside`,唯一调用处 `LinesEditor.vue:566` 不传它。
- Mysterious Name:`unmark` / `unmarkable` / `-unmark` 现在做「退出/恢复」切换,名不副实;`SEG_EXIT_TIP` vs `SEG_ON_TIP` 看名字分不清;`toggle`、`m0`。
- 一格两名 / Repeated Switches:同一状态在 `data-target` / `PeekSeg.kind` 叫 `auto`,在 `data-state` / `FeatureMark.state` 叫 `auto_matched`(可软引 GLOSSARY-MAP 命名规则 2「一格只用一个名字」);「按种类分支」在 segClass、segTip、toTextTip、unmark 和模板里各写一遍。

**三、小问题**

- `AtomPeek.vue:28` 写成 `g.click ? tipText(…) : undefined`,规则写法是 `tipText(cond ? A : null)`(仓库有先例)。
- 新 e2e 复制了约 20 个辅助函数(仓库既有惯例)。
- `.scratch` spec 新增「同日改成逐处退出」类开发史(该 spec 本就按日期记改动)。

**已核对、合规的:** 注释中文;悬停均 `bi` 双语,原子/特征名/盲看标记照词表与既有译法;界面标签原样;退出用黑色删除线、不靠颜色;改动里无新增 `docs/research` 引用;证据脚本经 `read_annotations` 读标注。
