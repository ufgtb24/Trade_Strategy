# 票 11 独立审查：规范轴（Standards）

审查对象：`impl/11-deny-add-seen-fallback`，`git diff 9cc825e...9642704`（7 个提交）。依据：项目 `CLAUDE.md`、`.claude/rules/UI.md`、用户级 `ui-text-style.md`、`color-vision.md`，加 code-review 自带的坏味道清单。审查子代理看不到执行过程。

## 报告原文

**Standards 评审结论：没有找到硬违规。** 下面的问题全是可商量的判断项。

**已核对、没有问题的项**
- 注释和 docstring 都用中文。
- 新增行里没有 `_Avoid_` 掉的词（确认、node 块、形状起止、切法陈述等），也没有引用 `docs/research`。
- 后端新加的 `candidate_events` 只按 node_id 和事件有没有被 hit 绑着来筛，没有走势语义。前端 `buyNodeOf` 从拓扑里解析出买点 node，源码里没有写死 `today` / new_step 的分支。
- 界面固定文字 `deny` / `add` / `old` 走等宽字体，字是黑的。按下、等待和否认靠加粗、虚线框、划线来区分，不靠色相。说明文字都放在悬停里。

**规范边缘（`GLOSSARY-MAP.md` 命名规则第 2 条和第 6 条，交用户定要不要进词表）**
- 界面新增的状态 `old` 和「没成买点的候选」都不在 `path2_web/GLOSSARY.md` 里。
- 而且「没成买点的候选」现在一个名字指两样东西：
  - `look.py:293` 里指参与求解的任意 node 上、没进 hit 的事件；
  - 新的 `app_run.py` `candidate_events` 和 `lineHeads.ts` `candidateShapes` 只指买点 node 所属的复合事件，并且要求买点那个槽不空。
- 按项目 CLAUDE.md 的信号 ③，这里该提示用户「要不要进词表」，不该直接改文件。

**基线代码坏味（全是判断项）**
1. **Duplicated Code**
   - `feedback.ts` 里 `putCut` 和 `putAdd` 的骨架一样：都是按 `draft ? draft.id : stored?.id`、`base`、`ref` 拼出 `CutDraft`，再「替换草稿或追加」。
   - `cutOf` 和 `addOf` 也是同一个形状：先找草稿，再找已有、没被草稿顶替的那份。
   - `LinesEditor.vue` 新加的 `.ln-ctl` 和 `.ln-groups` 的声明逐字相同。
   - `sameRef` 和 `sameAdd` 里比 ref 的表达式（`a && b ? overlaps : !a && !b`）一样。
2. **Data Clumps**：(node, ref) 总是一起传。`awaiting.node === b.node && sameRef(awaiting.ref, b.ref)` 在 `feedback.ts:516`、`:615`、`:634` 重复了三次，应该收成一个「这块是不是正在等的那块」的判断函数。
3. **Speculative Generality**：`HeadOps` 的 `deny?` / `add?` / `addDates?` 设成可选，注释写「不给时不出这个按钮」。但唯一调用方 `FeedbackPanel.vue` 三个都给了，也没有测试不传它们。
4. **Primitive Obsession**：`HeadView.deny: boolean | null` 是三态（null 表示不适用），所以模板里要写 `deny !== null && deny !== undefined`。改成显式的枚举更清楚。
5. **Divergent Change**：`stores/feedback.ts` 本来管切法草稿，这次又收进了主图拖一段的等待状态（`awaiting` / `takeSpan` / Esc 那一层）、候选退路和买点 node 判定，一个文件因为好几件不相干的事在改。
6. **小问题**：`addDatesHead` 里调了两次 `addOf(p, b)`。后端 `candidate_buys` 只有测试在用，但 spec 写明后端测试要核每个候选取到的那些段，所以不算多余。

## 处理

- 已改：
  - 比 ref 的规矩只留一处：`headCuts.ts` 导出 `sameRef`，`sameAdd` 与 store 都用它（第 1 条第 4 点）；
  - 「这块是不是正在等的那块」收成 store 里一个 `isAwaited`（第 2 条）；
  - `.ln-groups` 并进 `.ln-ctl`，`×n` 用同一个类（第 1 条第 3 点）；
  - `HeadOps` 的 `deny` / `add` / `addDates` 改成必给（第 3 条）；
  - 模板里否认按钮的条件改成 `typeof deny === 'boolean'`（第 4 条，取值仍是 null 表示不给，见下）；
  - `addDatesHead` 只取一次（第 6 条）。
- 没改：
  - `putCut` / `putAdd`、`cutOf` / `addOf` 骨架相近（第 1 条第 1、2 点）：两边认记录的规矩不同（按日期 / 按形状），草稿里的键也不同（见到的段 + 动过的头 / 否认，与空的见到的段 + 补认 + 日期），并成一个要多带一个分支参数，读起来更绕；
  - `HeadView.deny` 不改枚举（第 4 条）：null / false / true 正好对应「不给 / 没否认 / 否认着」，和同一个类型里 `start`、`add` 用 null 表示不给的写法一致；
  - `stores/feedback.ts` 不拆（第 5 条）：等你在图上拖一段、退路、买点 node 都是作答面板的状态，拆出去要把面板状态传来传去；票 12 也要往同一个等待层里加现象时段；
  - 词表：`old` 是 D5 定的界面固定字；「没成买点的候选」的两种用法写进完成记录，由用户定要不要进词表（项目 `CLAUDE.md`「碰到这三个信号提示一句」，不直接改词表）。
