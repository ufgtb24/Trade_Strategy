# 票 14 代码审查 · 规范轴

范围：`git diff c5f9b023...HEAD`（审查时 HEAD = d8ee061d），不含 png。审查子代理只读代码，看不到执行过程。下面是它的报告原文，「处理」一节是执行者写的。

## 报告原文

**一、成文规范的违反**

没有硬违反。逐项核过：
- 注释和文档都用中文。
- 没有引用 `docs/research`，也没有用到被 `_Avoid_` 掉的词。
- 新增的固定文字（`cut`、`need`、`unsaved`、`save`）走等宽字体、黑字，说明都放在悬停里，符合 `ui-text-style.md`。
- 横杠只用黑白两色，底下垫白边，压在深色格上也分得开，符合 `color-vision.md`。
- 前端只读 node 名和日期，没有为具体走势写分支，没碰「类型无关渲染器」红线。
- `agent 默认 D3,待验证` 沿用了 `lineHeads.ts` 已有的写法。

一处软偏离：CLAUDE.md「编码规范」要求函数写 docstring。`CutPanel.vue` 的 `onDocDown`、`onDocUp`、`editable`、`trySave`，以及 `annotate/cutBars.ts` 的 `keyOf` 都没写；`FeedbackPanel.vue` 里对应的函数是有的。

**二、代码坏味道（都是判断题）**

1. **重复代码**
   - `CutPanel.vue` 把 `FeedbackPanel.vue` 那套「定位、拖页头、点面板外就关、按键守卫」几乎整段抄了一遍，约 90 行：`anchorOr`/`size`/`place`、`onHdrDown`/`onDragMove`/`endDrag`、`onDocDown`/`onDocUp`/`arm`/`disarm`、`editable`/`onKey`/`onInsideKey`。模块说明写的是「判法共用 ./feedbackPanel.ts」，但共用的只有判断逻辑，这套接线没有共用，适合抽成一个公共的组合函数。
   - `stores/bandCut.ts` 的 `target` 和 `open` 里，同一组前置判断（是否 `comparing`、`run?.symbol === sym`、有没有 `app_ver`、`eventAt`、是不是买点 node）写了两遍。
   - `open` 里查已有那份切法记录（`had`）时，注释自称「同 lineDraft 的认法」，等于把 `cutOf` 的认法又写了一份。
   - `KlineChart.vue` 的 `cutEndAt` 和 `cutBarsNow` 各写了一遍 `toPx`/`bw` 的算法。
2. **数据团**：`(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)` 这五个参数一起出现了 4 处。
3. **依恋情结**：`cutEndAt` 大量读写 `cutLayout.placed`、`cutBarY`、`cutBarEnds`，这些都是 `render/cutBars.ts` 的数据。它更适合作为纯函数放进 `render/cutBars.ts`，放过去也能单测。
4. **重复分支 / 霰弹式修改**：`fb.panel || bandCut.draft` 这种判断散在 `walkFeedback`、`toggleFeedbackPanel`、`syncPanelAnchor`、`onKeyDown`、一个 watch，加上 `barHost` 的三选一里。以后再加一种面板，又得改这六处。
5. **拒绝继承**：`bandCut.lineOps` 和 `headOps` 用空函数填满接口（`focus: () => {}`、`split: () => {}`、`mergeUp: () => null`、`add: () => {}`、`addDates: () => {}`），同时 `LinesEditor` 靠 `single` 开关把对应功能关掉。等于同一份裁剪做了两次。
6. **为想象中的需求留口子**：`LineDraftHost.cutNote?: (d, c) => string | undefined` 唯一的调用方既不用参数 `c`，也不会返回 `undefined`。
7. **含义不清的名字**
   - `CutGrab = unknown` 加上调用处的 `g as CutGrabAt` 强转，等于放弃了类型检查；`GestureDeps` 可以改成泛型。
   - `rec`、`full`、`cutClick`（真实含义是「吞掉拖完后的那次点击」），以及 `CutBar` 字段里的 `startOn`/`endOn`。
8. **魔数**：`Math.abs(y - cy) > CUT_TICK_H / 2 + 2` 里的 `+ 2` 没起名。

建议优先处理第 1 条里 CutPanel 抄 FeedbackPanel 那段（收益最大），再把 `cutEndAt` 挪到 `render/cutBars.ts`。其余可留到之后清理。

## 处理（执行者）

见本目录 `test-runs.md`「审查之后」一节与完成记录。
