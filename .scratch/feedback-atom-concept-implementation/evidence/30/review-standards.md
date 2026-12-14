# 票 30 规范轴审查（code-review，mattpocock-skills 1.3.1）

固定点 3bc6ace2f1cd0fd172f8e4842f160e999c5ce6c1，审到 6eb8a08（提交 354970a、0adcbae、5c02179、02247a4、7c264df、6eb8a08）。审查子代理原文：

研究目录检查通过：新增的行里引用 `docs/research` 的次数为 0。改动文件里能 grep 到的几处，都是 `.scratch/annotation-path2/spec.md` 里原有的行。e2e 走临时后端加 `mkdtempSync` 临时标注目录，测试注释都是中文。前端没有按 node 或事件类型写分支。

**硬违规（有成文规范）**

1. `AtomPeek.vue` 的 `RANGE_TIP` 中文版写的是「sample 是样本日」。词表词头是 `sample date / 样本日`，按 `ui-tip-bilingual.md` 第 1 条，中文版也要写第一名称，应为「sample 是 sample date」。
2. `FeedbackPage.vue` 的 `PEEK_TIP` 英文版写 "the chart and an open panel stay as they are"，中文版写「主图和开着的面板都不动」。同一条第 1 条明确举了 `the 主图` 的例子，英文版应改成 "the 主图"。
3. `AtomPeek.vue` 的 `.peek-body` 显示的是用户原话，只读、不在输入框里，却没有浅灰底。这违反 `ui-text-style.md`「不在输入框里的再加浅灰底」，侧栏显示同类内容用的是 `ann-biz`（`--chip-bg`）。可能的反驳是原子本身已经是灰底；若因此不加，请在注释里写明理由。
4. `KIND_TIP.sample = bi('sample', 'sample')` 和界面上已显示的标签一模一样，违反 `ui-text-style.md`「不重复界面上已显示的内容」。
5. 提醒，不算违规：执行边界第 4、7 条要求把新起的名字（对照窗、`places`、`as_written`、`bars load_failed`、`deleted`、`blind`）列进完成记录给用户过目。票 30 的完成记录还没写。

**代码坏味道（都属判断题）**

- **重复代码**
  - `AtomPeek.vue` 的 `stretchText` 和 `stretchTip`，与 `LinesEditor.vue` 里的 `stretchText`、`spanText`、`STRETCH_WHAT` 以及 "`→ each buy point`" 那段是同一套逻辑，句子也重打了一遍。
  - `PeekChart.vue` 的 `updateShown` 自己注明「同 zoomedAxesPatch 的取法」，又把 visStart/visEnd 的算法写了第三遍。
  - `.peek-atom` 和 `.peek-block` 硬编码 `#d6d6d6`、`#555`、`#fff`，抄的是 `.ln-hint-text.is-atom` 的样式。
- **霰弹式修改**：一个功能要在三个面板的 `onDocDown` 里各加 `[data-feedback-aside]`，又要在三个 store 里各传 `[useAtomPeekStore().escLayer]`。
- **用不上的通用设计**：`PeekChart.vue` 的 `defineExpose({ chart: () => chart })` 测试和 e2e 都没用，它们只用 `window.__e2ePeek`。`useFloatingPanel` 的 `unsaved` 是票 30 自己写明要的，不算。
- **起名不清**：`AtomPeek.vue` 里 `st` 既当状态（computed）又当现象时段（`stretchText` 的参数），`atomPeek.ts` 里也有 `const st = l.stretch`。
- **成团出现的数据**：`{ start: number; end: number }` 这个图窗百分比，在 `atomPeek.ts`、`peekChart.ts`、`PeekChart.vue`、`viewWindow.ts` 里都是匿名写的，没有命名类型。
- **伸手去拿别人的东西**：`initialRect` 靠类名 `.kline-wrap-v2 .sub-outer` 去量 KlineChart 内部的 DOM，耦合比较脆。
- **说法不一致**：`LinesEditor.vue` 的 `PLACES_HINT` 说处数来自 "feedback and samples"，对照窗的 `PEEK_TIP` 却写 "feedback, blind marks and samples"。

**转交 Spec 审查**：旧 spec 第 1 节写的是「反馈和正样本」，但 `allPlaces` 把负样本也收了进来。
