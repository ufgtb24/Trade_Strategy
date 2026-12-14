# 票 06 代码审查 · Standards 轴

固定点 574de1810d0d（impl/06-family-line-tip 与 annotation-path2 的分叉点），审的提交 fb81200b、14895524。
审查子代理只读 diff 与成文规范（CLAUDE.md 编码规范 / 开发环境 / 上下文入口、.claude/rules/ui-tip-bilingual.md、
scan-file-no-backcompat.md、用户级 ui-text-style.md、color-vision.md）加 Fowler smell 基线，看不到执行过程。

## 报告原文

这次审查没有发现违反成文规范的硬伤。下面列的几处都是 Fowler 基线里的判断题，要不要改由你们定。

**硬违规：无**

逐条核过的规范：
- **注释与 docstring**（CLAUDE.md「编码规范」）：新增的注释、e2e 辅助函数的 docstring、测试标题都是中文。
- **悬停说明双语**（`.claude/rules/ui-tip-bilingual.md`）：没有新增或修改悬停说明。族摘要 `familySummary` 只有字段名加数据（`start:`、`members:` 等），按第 2 条规则中英两版本来就相同。
- **其余三份规则**：`scan-file-no-backcompat`、`ui-text-style`、`color-vision` 管的内容这次没碰。
- **术语**：「窗口」「屏幕」「记号」「摘要」都不是词表里的词头，也不在 `_Avoid_` 里，所以谈不上术语违规。

**判断题（基线 smell）**

1. **Duplicated Code**（`path2_web_ui/src/render/chart.ts`）：`viewportPlacement` 只是 `buildSubOption` 里的局部常量，`buildMainOption` 第 632-634 行仍留着一模一样的三个字段：
   `confine: false, position: opts?.getChartEl ? makeViewportAwarePosition(...) : viewportAwareTooltipPosition, extraCssText: '...'`
   结果「confine 必须关」的理由只写在副图这一处。主图那份是原来就有的，不在本次改动范围里。建议提成模块级的 `viewportPlacement(getChartEl?)`，主图和副图都调它。

2. **Duplicated Code**（`path2_web_ui/e2e/subchart-tooltip-crosshair.spec.ts`）：新的 `visibleTooltip` 是同一个文件里第四份「找提示框」的逻辑：
   `z >= 999999 && el.style.display !== 'none' && el.offsetHeight > 0`
   S1 的两例和 S2 各内联了一份，那三份是旧代码，不在本次改动里。既然已经有了具名的辅助函数，可以让旧的三处也改用它。

3. **Message Chains**（同一个 e2e 文件，`familyLineHoverPoints`）：
   `sub.getModel().getSeries()`、`s.getData().getItemGraphicEl(i).getBoundingRect()`
   这两条链伸进了 ECharts 的内部模型 API。文件里其余地方只用公开的 `getOption()` 和 `dispatchAction`，这一处跟着 ECharts 升级更容易坏。

4. **Mysterious Name**（同一个 e2e 文件）：`let hit: { x; y; tip } | null` 指的是「弹出族摘要的那个悬停点」，名字却撞上了词表里的 `hit`（`path2/GLOSSARY.md:95`，意思是 recognized pattern）。同一个文件第 5 行的头注释正是按词表意思用 `hit` 的。建议改成 `familyHover` 之类。

5. **Docstring 过时**（较轻，对应 CLAUDE.md「Docstrings 说明用途」）：`chart.ts` 第 1783 行 `viewportAwareTooltipPosition` 的 docstring 写「用于 markerTooltip 的 ECharts position 字段」，`makeViewportAwarePosition` 的 docstring 也只提「副图 markerTooltip」。这次改动之后族底线也在用它们，用途说明该补上一句。

6. **用词一致性**（较轻）：新注释和测试标题把浏览器可视区一会儿叫「屏幕」，一会儿叫「窗口」。比如 e2e 标题说「摘要框整个在屏幕里」，断言用的却是 `window.innerHeight`。「窗口」在同一个函数里离 `strictWindow` 没几行，而词表里的「窗口」常指一段日期范围，读的时候容易混。建议统一成一个说法，比如都写「窗口（浏览器可视区）」。

## 处理

- 4 改：变量改名 `familyHover`。
- 5 改：两个定位函数的 docstring 补上族底线摘要也用它。
- 6 改：chart.ts 新注释与 e2e 新增部分的说明文字统一说「屏幕」（与票面、Q02 一致）；量出来的像素仍写「窗口高」（`window.innerHeight`，与 Q02 的测量口径同名）。
- 1 不改：主图那份是原有代码，票面「不改别的系列的提示」；把它提成模块级函数要动主图记号的提示设置，超出本票，行为上也没有收益。
- 2 不改：旧三处取的东西不同（S1 取父元素、S2 数个数），并成一个函数要改它们的返回与断言，超出本票。
- 3 不改：ECharts 没有公开接口给出每个数据项图形的屏幕范围；这条链只用来挑候选点，挑中后用真实鼠标悬停、按提示框文字确认是族摘要，链若随升级坏掉，这一例会以「找不到点 / 没弹出族摘要」明确失败，不会悄悄通过。
