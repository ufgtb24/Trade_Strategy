# 票 01 独立审查：编码规范（Standards）

审查范围：`git diff 51bb197...HEAD`（提交 7ef3292、b247ed8、a0c7ced、dd9f631、c8856b4），code-review skill 派出的子代理，看不到执行过程。

**硬违规：没找到。** 新加的悬停说明都用 bi() 写了中英两版。术语用的是词表第一名称（特征、定义、引用）。`def (on):` 的写法和已有的 `to text (on):` 一致。✎ 和 × 按钮都是等宽的 .ann-btn，灰字只用在空格子的占位提示上。改动的文件里没有引用 docs/research。

**判断题**（路径都在 path2_web_ui/ 下）：

1. 可能的 Duplicated Code（最明显）：
   - src/components/DefinitionPanel.vue 里的 fit、startEdit、取消后失焦即存、占位提示的样式，都照抄了 DefinitionField.vue，只把文字抽到了 definitionTips.ts。
   - src/annotate/featureRecords.ts 的 definitionTarget 重写了 featuresOfWord「先看同名、再看名字历史」的判据。
   - e2e/def-in-lines-editor.spec.ts 的 waitChart、postOps 和 definition-panel.spec.ts 里的一字不差，可以放进 annotateHelpers.ts。
2. 可能的 Speculative Generality：LinesEditor 的 define 写成可选，留了「不给就只读」的分支。可三处非 single 的调用方都传了 define，这条分支只有单测走到。
3. 可能的 Data Clumps / Middle Man：(name, fid, text) 这三个参数一路经过 emit write、onDefWrite、define 和 writeDefinition。onDefWrite 只是往下转交。
4. 可能的 Divergent Change：LinesEditor.vue 已有 1617 行，这次又加了一整套面板状态；anchorDef 和 anchorPanel 是同一个形状。
5. 可能的 Mysterious Name：FeedbackPanel.onKey 里的 own；以及 testid 里的 -def 和 -mention-def，名字上不好区分。
