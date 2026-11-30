# 票 24 审查：规范轴

审查对象：`impl/24-band-cut-add` 从分叉点 4831f328 到 6371b33c 的改动（code-review skill 派出的独立子代理，看不到执行过程）。下面是报告原文，最后一节是处理。

## 报告原文

**一、违反成文规范：没有硬性违规**

- **术语**：补认、切法记录、否认、现象时段都照 `path2_web/GLOSSARY.md:127`、`:132` 用，没有漂到 `_Avoid_` 里的说法。
- **界面文字**：两处新加的英文都在悬停提示里，符合 `ui-text-style.md`「解释性文字放进悬停提示」：
  - `CUT_TIP.waiting`
  - `PROBLEM_HINT.end` 改成的 `'deny the event, or add one more of it'`
- **配色**：这次没改颜色。
- **docstring**：新函数都写了，包括 `addAt`、`said`、`escTop`、`freeBarsNear`。
- **开发历史类标注**：`spec.md` 里的「2026-11-30 加……Q03 用户选『补上』」和 e2e 头注里的「票 24」，形式上碰 CLAUDE.md「不写开发历史」。但该 spec 里已有 8 处同款日期标注，e2e 里也有「实施票 16」「票 16」等先例，属于沿用本地惯例，不判违规。

**二、文档准确性（小问题）**

- `KlineChart.vue:3` 的模板注释这次被改过，但列举仍不全，与「文档只反映当前代码」不符：`data-feedback-await:反馈面板、cut 面板等你在主图上拖一段时…(FeedbackPanel.vue、CutPanel.vue)`。`SamplePanel.vue:259` 也读这个属性，注释漏了它。同一文件第 111 行的注释已经写全了三家。

**三、代码气味（都是判断题）**

1. **Shotgun Surgery + Duplicated Code（最明显）**：多接一个「等你在主图上拖一段」的面板，要在 4 个文件里各抄一份同样的写法：
   - `KlineChart.vue` 的 `awaitingSpan`：三个 store 各写一遍 `!!X.awaiting && X.<draft>?.symbol === symbol.value`。
   - `KlineChart.vue` 的 `spanDone`：`bandCut.takeSpan || fb.takeSpan || sampleNote.takeSpan` 一个接一个往下试。
   - `CutPanel.vue` 的 `onDocDown`：`(!!bc.awaiting && !!t.closest('[data-feedback-await]'))` 和 `FeedbackPanel.vue:391` 逐字一样。
   - `bandCut.ts` 的 `escSeq` / `createEscLayers(() => { escSeq.value++ })` / `escTop = computed(() => { void escSeq.value; … })` 和 `feedback.ts:151-156` 逐字一样。

   建议：把等拖的几家放进一张表（awaiting、symbol、takeSpan），KlineChart 逐个遍历；再在 stores 层抽一个 `useEscLayers(isOpen)` 包装。`escLayers.ts` 本身注明「不碰 Vue」，所以包装放在 stores 层，不动它。
2. **Duplicated Code**：`lineDraft.ts` 里新加的 `addAt` 和 `cutAt` 只差 `addOf` / `cutOf` 一处。
3. **Data Clumps**：类型 `{ draft: CutDraft | null; stored: AnnCut | null }` 现在内联写了 5 次，其中 2 次是这次新加的（`addAt`、`bandCut.ts` 的 `said`），建议起一个名字，比如 `CutPair`。
4. **Repeated Switches**：`WalkStatusBar.vue` 的 `escTip` 里，`if (fb.escTop) return ESC_LAYER_TIP[fb.escTop]` 和新加的 `if (bandCut.escTop) …` 同形状。`fbTip` 里又单独判了一次 `bandCut.escTop === 'await_drag'`。
5. **Mysterious Name**：`BandCutDraft.note0` 光看名字看不出是「打开时预填的那句话」，只能靠注释。`notePrefilled` 一类的名字更自解释。

## 处理

- 二（`KlineChart.vue` 第 3 行注释漏了样本的 note）：改了，三家都列上。
- 三-5（`note0`）：改名 `notePrefilled`。
- 三-1（四处照抄已有面板的写法）：不改。这几处是反馈面板、样本 note 已有的接法，本票只是第三家照着接；抽成一张表或 `useEscLayers` 要改反馈面板与样本 note 的 store 和 `KlineChart.vue` 的手势接线，超出本票（票面「不改反馈行首、正样本、盲看作答里的补认」），且两家各有 e2e 盖着，单为第三家去动它们不划算。
- 三-2（`addAt` 与 `cutAt`）：不改。两个是成对的取法（拨的那份、补认），各一行，合成带开关的一个反而要调用方传种类。
- 三-3（`{ draft, stored }` 起名）：不改。另三处是 `lineDraft.ts` 已有函数的签名，单给新加的两处起名会和旧的不一致，全改又超出本票。
- 三-4（`escTip` 两行同形）：不改。显示栏只认两种面板，两行比抽一张表清楚。
