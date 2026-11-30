# 票 12 独立审查：规范轴（Standards）

审查对象：`impl/12-phenomenon-stretch`，`git diff e1c6a3fa...1f6b85dc`（3 个提交：8d34cd42、b2b3d4ea、1f6b85dc）。依据：项目 `CLAUDE.md`、`.claude/rules/UI.md`、用户级 `ui-text-style.md`、`color-vision.md`、`path2_web/GLOSSARY.md`，加 code-review 自带的坏味道清单。审查子代理看不到执行过程。

## 报告原文

**审查结论：没有确定的硬性违规。下面列出的是值得改的判断项和代码味道。**

**一、对照项目规范**

逐条核过、符合的有：
- **path2_web 边界红线**：新代码没有按事件类型写分支。
- **术语**：注释和文档统一用「现象时段」，没出现被 _Avoid_ 掉的光秃「时段」。界面固定字 `stretch` 和词表别名一致。
- **docs/research**：改动里没有引用。`D7` 和「原子反馈 spec 第 N 节」指向 `.scratch/feedback-atom-concept/spec.md`（`D7` 在第 619 行），旧代码里也这样引过 `D6`。
- **色盲配色**：主图顶上的横杠和等待态虚线框都只用黑白，没用中蓝。
- **字体与字色**：按钮沿用 `ann-btn` / `ln-ctl` 两个样式类。解释都放在悬停提示里。

判断项：
1. **`.scratch/annotation-path2/spec.md` 新增条目写了「（2026-11-30 加，……）」**。字面上碰了 CLAUDE.md「文档只反映当前代码状态，不写开发历史」。但这份 spec 通篇都这样标日期，属于既有惯例，算轻度。
2. **界面固定字的标识符风格不统一**（`~/.claude/rules/ui-text-style.md`）。同一个面板里，`to_day` 用下划线，`to stretch` 和既有的 `to atom` 用空格，`+stretch` 还带前缀符号。建议统一成一种写法。

**二、代码味道（都是判断项）**

- **重复逻辑**：「到当天的现象时段，末日早于起点就取起点」这条规则写了两遍（`render/stretchBars.ts`、`stores/lineDraft.ts` 的 `stretchToDay`）。
- **e2e 辅助函数重复**：`e2e/feedback-stretch.spec.ts` 自己又定义了 `flushed`，它和 `annotateHelpers.ts` 已导出的 `settled` 完全相同。其他 e2e 文件也有同样的复制。
- **神秘数字**：`stretchLabelText` 里的 `t.length * STRETCH_FONT_PX * 0.62 + 2 * STRETCH_TEXT_PAD + 4`，`0.62` 和 `4` 都没有说明。
- **null 兼作模式开关**：`SpanWait` 的 `{ kind: 'stretch'; line: number | null }` 用 null 表示「新挂一段」，用行号表示「重拖」。
- **绕一道转换**：`KlineChart.vue` 先用 `storedStretch` 把草稿转成存储形状，只是为了喂给 `stretchBarsOf`。
- **纯转发层（Middle Man）**：`stores/feedback.ts` 把 9 个 `lineDraft` 成员改名后原样转出，这是既有模式。加一个现象时段要改 7 个文件，属于固有的分层成本。
- **同名不同义**：`FeedbackPanel.vue` 和 `LinesEditor.vue` 各有一个 `stretchTitle`，一个是 `+stretch` 按钮的悬停，一个是行首块的悬停。
- **注释排版残留**：`stretchBars.ts` 模块说明第 6 行超长；`stretchBarsOf` 说明里断行断得怪；`feedback.ts` 模块说明新增的一行过长。

## 处理（提交 08b4f77b）

- 已改：
  - 到当天的终点收成一个函数 `toDayEnd`（`annotate/draftLines.ts`），主图画法与 `to_day` 关掉时都用它；
  - 字宽估法的 `0.62`、`4` 命名成 `CHAR_EM`、`TEXT_BG_PAD`（白底左右各垫的那 2 像素与画字时的 padding 是同一个常数）；
  - `FeedbackPanel.vue` 的悬停改名 `plusStretchTitle`；
  - 三处注释折行理顺。
- 没改，理由：
  - 旧 spec 的「（2026-11-30 加，……）」：这份旧 spec 每条改动都这样标出处与日期（前几张票同样写法），照它自己的惯例；
  - `to_day` 与 `to stretch` 写法不一：`to stretch` 是 D5 里用户批过的字，`to_day` 是本票新起的，取存储键 `to_day` 好和数据对上（界面文字规则允许用英文与代码符号对上）；作为新上的固定文字列进完成记录给用户过目；
  - e2e 里自己定义 `flushed`：同目录几份反馈 e2e 都这样写，照邻居；
  - `SpanWait` 用 `line: null` 表示新挂：类型说明写明两种意思，只有 `lineDraft.ts` 一处读，拆成两种 kind 不省代码；
  - 主图那里先转存储形状：`stretchBarsOf` 只收一种形状，面板草稿和存下的反馈两个来源共用它；
  - `feedback.ts` 的转发：既有分层（反馈与正样本共用 `lineDraft`、各自对外命名），不在本票动。
