# 票 08 独立审查：编码规范（Standards）

审查范围：`git diff 02fd5a6435be9366291bb6b4d9ba6a00208f7126...HEAD`（分支 `impl/08-flow-nav`，审查时 HEAD = `effd0119`）。子代理只读，看不到执行过程。以下为报告原文（路径相对 `path2_web_ui/src/`）。

这次标准审阅找到 3 处违反文档规范，其中 1 处较硬；另有 6 处坏味道，都属于判断题。

**一、违反文档规范**

1. **`components/NoticeDetail.vue:84`、`:197`，硬违规，最重要的一条。**
   - other 下拉里那句「切到它才看得到它的全貌」是直接显示在页面上的，代码用 `{{ tipText(OTHER_SAY) }}` 让它跟着 tip 语言切换。
   - `.claude/rules/ui-tip-bilingual.md` 开头一段写明：tip 开关只切悬停说明，别的界面文字不随之改变。
   - 全部源码里只有这一处让显示文字走 `tipText`，没有先例。
   - spec 只规定下拉里有这句中文，「随 tip 的语言」切换是实施者自己加的。票面要求「不要编 spec 没定的行为」，这也违反票面。
   - 同一处还有字体问题：`.say` 用了自然字体 `system-ui`。`~/.claude/rules/ui-text-style.md` 规定程序固定文字用等宽字体，自然字体只留给用户自己的内容。

2. **`components/PatternPicker.vue:101`，偏轻。** CSS 注释里写了「(待验证)」，这是开发中的状态，不是代码现状。对应 CLAUDE.md「文档只反映当前代码状态」。

3. **`components/noticeLayout.ts:87`，轻。** 新加的 `joinPieces` 没有说明注释，对应 CLAUDE.md 编码规范里 Docstrings 那条。

**二、坏味道（都是判断题）**

- **多余的参数和字段（Speculative Generality），`annotate/progress.ts:123/137/147`：** `FlowNav.open` 和 `flowNav(…, open)` 只被测试读到。组件模板两处都直接读 `prog.open`，这个字段只是原样转一手。
- **伸手去管别人的数据（Feature Envy），`components/FinderList.vue:282-291`：** 这个 watch 直接读写答题列表的 `qs.shown`、`visible`、`unfolded`，再用 `querySelectorAll('[data-testid="question-row"]')[i]` 按序号去找 QuestionList 的行。等于把测试用的标记当成运行时的选择器，滚动的逻辑应该放回拥有这些行的 QuestionList。
- **重复代码（Duplicated Code），`annotate/progress.ts:131/143/162`：** 「第 2 步并且在等回话时该 you」这条规则写了三遍，可以抽成一个小函数。
- **含义不清的命名（Mysterious Name），`components/noticeLayout.ts:122`：** `otherRound.step: string` 存的是步名；而 `OtherRound.step` 是步号（数字），步名放在 `.name`。同一个词在两处指不同的东西，`NoticeChip.value` 也被借来装步名。
- **重复代码（Duplicated Code）：**
  - `NoticeArea.vue:17-18` 和 `NoticeDetail.vue:6-7` 把「种类词、浅灰底名字、其余」这段模板各写了一遍，每处都调了两次 `chipPieces`。`chipPieces` 返回的 `name`，模板也没用上。
  - 最长宽度 `140px` 在 `NoticeArea.vue:240` 和 `PatternPicker.vue:102` 各写一次，两处只靠一句注释对应。
- **译法不统一（ui-tip-bilingual 翻译规则第 5 条，属判断题）：** 已有的悬停说明（第 2 步说明、等回话说明）把 "tool fixes" 译成「工具修改」。新的 `TO_MERGE_TIP` 把 "tool fixes" 译成了「工具毛病」。
- **「旧后端」的措辞：** 同仓库的后端已经一定会带上 `ordinal` 和 `fixes`。票面要求能容忍缺字段，所以这样写可以接受，但这个说法偏向开发历史。

**不算问题的地方**

- `round`、`fixing`、`to_merge`、`other` 这几个名字由 spec 第 134 行和 D8 定下，不进词表。
- `next-*` 这几个测试标记沿用旧名，是 D6 规定的。
- 当前一步靠黑框和底部粗线认出，不靠颜色。
- 悬停里的 sample、pattern、app 都用了词表的第一名称。
