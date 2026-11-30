# 票 16 代码审查：标准（code-review skill 的 Standards 子代理，固定点 07ba93f7，审到 c68c16ad）

原样保存子代理的报告；处理见文末。

## 标准符合性审查（票 16，07ba93f7..HEAD）

没有确定的硬违规。下面两条最接近违反文档标准：

**1. 悬停底色把用户内容的灰底盖掉了**
- 违反的规则：`~/.claude/rules/ui-text-style.md`（「两类文字靠字体和浅灰底区分」），其次是 `color-vision.md`（「着色区域和底色拉开深浅」）。
- 位置：`LinesEditor.vue` 的 `.ln-hint:hover { background: #f2f2f2; }`。
- 后果：特征、整行候选用 `.ann-biz` 显示，底色是 `--chip-bg: #f4f4f5`。鼠标一悬停，那块浅灰底和整行底色几乎一样，灰底就看不出来了。

**2. 词表跟不上新用法，需要提示一句「要不要进词表」，不能直接改**
- 依据：CLAUDE.md「上下文入口」里的信号 ③。
- 本次的 `spec.md` 和代码已经把 issue 当成「共享的一行原话」（行上的共享标识）。`path2_web/GLOSSARY.md:88` 却还写着 issue 是「the note and nodes that one or more feedback share」。
- 「提示列表」「整行挑选」「共享的一行」这三个新词也都不在词表里。

## 判断类（文档标准，偏软）
- **缺 docstring**（CLAUDE.md「编码规范」）：`hints.ts` 的 `recordsOf`、`Entry`，以及 `LinesEditor.vue` 的 `foreignTitle`、`closeHint`。
- **行下 `dates from` 重复列出日期**：这些日期在原话里已经画了波浪线，和 ui-text-style「不重复界面上已显示的内容」有冲突。不过这是 spec 明文要求的。另外这些日期取自用户自己的话，却用了标识符字体 `ann-sym`。
- **spec 里新加的「（11-22 改成行一级的共享…）」**：沿用了这份 spec 原有的写法，算不上违反「不写开发历史」。

## 代码异味（都是判断题）
- **Duplicated Code / Data Clumps**
  - `draftLines.ts` 已经导出了 `LineShare`，`sharedLines.ts` 里却又手写了两遍 `{ issue?: string; from?: string }`。
  - `stores/feedback.ts` 的 `panelForeign`、`panelHints` 用匿名类型把 `ForeignSource` 和 `HintSource` 又写了一遍。
  - 「找出带某个 issue 的各行」写了三份，过滤条件还不一致：`membersOf` 和 `lineShareOps` 只取 `source === 'picked'`，`undoOps` 新加的那段不过滤。
  - 别的股票日期的标记模板，原子和普通字两个分支各抄了一份。
  - `.ln-hint-text.is-atom` 抄了 `.ln-atom` 的整套样式声明。
  - `buildHintPool` 里 `const base: HintPlace = {...}` 构造了两次。
  - `HINTS_MAX_H = 244` 是手动对着 CSS 的 `max-height: 240px` 写的。
- **Mysterious Name**
  - `typedHints(pool, ctx, lineText, q)` 的参数名 `lineText` 遮住了同文件导入的 `lineText`。
  - `saveFeedback(..., lines: readonly LineShareWrite[])` 和 `draft.lines` 撞名，容易混。
  - `FeedbackPanel.vue` 里的 hint 一词两用：`shareHint` 指悬停提示，`:hints` 指提示列表。
- **Repeated Switches**：`panelNew ? … : …` 分岔出现在两个按钮的 title、`shareHint`、`panelNeedsChoice`、`panelPlaces` 共五处。
- **依赖方向**：`idSeq` 从 `feedback.ts` 挪进了 `hints.ts`，结果通用的 `feedback.ts` 反过来依赖 `hints.ts`。它更适合放在 `model.ts`。
- **测试**：`fb`、`blk`、`picked` / `pickOf` 这几个造数据的小函数在几份新测试文件里各写了一遍，影响很小。

## 查过、没有问题的
- 后端没改动，「纯投影」红线不受影响。
- 前端没有为某种具体 event 写分支：`pickLine` 按拓扑统一取 node。
- diff 里 `docs/research` 出现 0 次。
- 注释都是中文。
- e2e 用的是临时后端和临时标注目录，碰不到真的 `annotations/`。
- 三份 store / 组件的单测和 e2e 只读了开头说明和造数据的部分，没有逐条看断言。
