# 票 07 代码审查：规范轴（Standards）

- 审查对象：`git diff c471f0530b06c68c28f6d7f65139ad7f840b39b1...99c9250`（分支 `impl/07-panel-draft-safe`）
- 审查方式：mattpocock-skills code-review 1.3.1 派出的独立子代理，对照项目 `CLAUDE.md`、`.claude/rules/scan-file-no-backcompat.md`、`~/.claude/rules/ui-text-style.md`、`~/.claude/rules/color-vision.md` 与 Fowler 坏味道基线。
- 下面是子代理报告原文。

---

我按项目的成文规范审了这次改动，有 2 处硬违规，主要是注释写的和代码现在的行为对不上；另有几处属于判断项，可改可不改。

## 一、违反成文规范（硬违规）

1. **改动没碰到的旧注释现在写错了**，违反 `CLAUDE.md`「文档只反映当前代码状态」。
   - 位置：`path2_web_ui/e2e/feedback.spec.ts:168` 写「缩放会收起反馈面板」，`:235` 写「滚动会收起反馈面板」。
   - 本次之后平移、缩放、副图滚动都不再关面板，这两句已经不成立，要改写。
2. **注释写了还没实现的功能**，违反同一条里的「不写未实现的设计」。
   - `feedbackPanel.ts`：`keepsKeyInPanel` 写「以后的行首与原话编辑器」「以后行首日期上 ↑↓ 是拨」，`typesText` 写「以后的行首」。
   - `FeedbackPanel.vue`：`onInsideKey` 写「以后行首上的空格认可、↑↓ 拨」。
   - 改法：只改措辞、留着机制本身（逐层退是票里要求预留的）。
   - 程度较轻：`e2e/feedback-panel-keep.spec.ts` 里「Delete 今天会删它」这种「今天会……」的说法，算在写改动前的情况。

## 二、判断项（不是硬违规）

- **注释里的「spec」指的是哪份说不清**：`feedbackPanel.ts:85` 和 `KlineChart.vue:1520` 写「spec 第 1 节」，指的是 `.scratch/feedback-atom-concept/spec.md`。
  - 可同一文件开头又写「spec 6.13」（指 annotation-path2 那份），别处已有的「spec 第 10 节」指的又是另一份。
  - 建议写明是哪一份 spec。
- **名字看不出用途**：`onScrollbar` 其实是「按下处是不是落在滚动条上」的判断，可同一处改动里 `onDocDown`、`onDocUp`、`onInsideKey` 都是事件处理函数，它混在里面像个处理函数。建议改叫 `isOnScrollbar`。参数 `x`、`y` 也没写说明。
- **同样的判断写了几遍**：
  - 判断「这个元素能不能输入文字」，现在有三份写法相近的：`FeedbackPanel.vue` 的 `editable`、新加的 `typesText`、`KlineChart.vue:1109` 里直接写的那段。
  - 新 e2e 又抄了一份 `putFixture`，加上它已经有 9 份，属于沿袭旧习惯。`zoomOf`、`lastText`、`datesOf` 和 `shift-copy-dates` 里的重复；`feedbackOf`、`focusInPanel` 和 `feedback.spec.ts` 里的重复。
- **模块依赖方向反了**：`stores/feedback.ts` 新加了从 `components/feedbackPanel` 引入的语句，目前所有 store 里只有这一处。
- **文件开头的说明不再准确，文件也越管越杂**：
  - `feedbackPanel.ts` 开头写「纯函数（不碰 Vue、ECharts、store）」，但新加的 `createEscLayers` 是有状态的登记处。
  - 这个文件现在同时管按键守卫、Esc 逐层退、滚动条命中判断和面板落位，几件事互不相关，可以考虑把 Esc 层拆出去。
- **手动触发界面刷新**：`escSeq` 加上 `void escSeq.value` 是在手动让界面重算，因为登记表本身不是响应式的。
- **动作名的命名方式不一致**：`PanelKeyAction` 里的 `'esc'` 用的是按键名，旁边的 `'save'` 和 `'ignore'` 都是动作名，可以考虑叫 `'back'` 之类。
- **小毛病**：`KlineChart.vue` 约 1606 行，一段注释被并成了一行二百多字的长行。

## 三、检查过、没问题的

- `holdEsc` 和 Esc 悬停提示 `ESC_LAYER_TIP` 目前没有正式代码调用，但票 12、16 会接上，这在交代的范围内，不算多余设计。
- 注释都是中文；改动里没有任何对 `docs/research` 的引用。
- 前端没有为某种具体事件类型写分支。
- 悬停提示用的是简短的英文标识符风格，和已有的写法一致。
- 配色、扫描文件不做兼容这两条规则这次没涉及。
