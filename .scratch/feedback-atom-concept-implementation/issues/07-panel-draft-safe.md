# 面板开着时草稿不丢

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-11-22 parallel-tickets ticket-07 @ worktree impl/07-panel-draft-safe
Blocked by: none

## Purpose

写反馈写到一半去平移、缩放、翻副图、复制日期时，草稿不再被关掉；焦点在面板里时按键不再误删框、误删整条反馈或换股票。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 1 节「按键」（Esc 的先后）、「面板开着时不关面板」（含「Shift+L / R 改图宽实施时核一次」）；Problem Statement 第 6 条；Testing Decisions 第 6 条里「面板开着时……都不关面板」「焦点在行首上时……不生效」「Esc 三档」。
- 地图 Notes「面板的几处必修」点名了今天关面板的位置（`path2_web_ui/src/components/FeedbackPanel.vue` 的 `onDocDown`），以代码为准。

## Inherited Direction

- 共用执行边界全部。
- **不关面板**：平移、缩放、副图滚动、在主图上按住 Shift 按下（照旧复制一天或一段）。在 band 上拖当前行横杠的端头那一种，横杠由 14 造，由 14 一并保证。防的是：写到一半去看图、复制时草稿丢失。
- **焦点在面板里（含以后的行首）时，这几个键只作用于面板里的输入、不触发全局快捷键**：Delete（今天会删框或整条反馈）、PageUp / PageDown（今天会换股）、Shift+F / Shift+B（今天会点亮工具）、空格的浏览器默认动作（今天会「点」按钮；以后空格在行首日期上是认可）。spec 写的是「焦点在行首上时」，行首还没有，本票先在今天的面板上守住，以后行首、编辑器都在这道守卫里面。
- **Esc 逐层退**：先关提示、再退出「等你在图上拖一段」、最后关面板（不存）。今天只有最后一层，本票造好逐层的机制，12（等你拖一段）、16（提示）接进来。
- 这是在今天的面板上做的准备，不改反馈的存法。

## What to build

- 上面几种操作不关面板；焦点守卫；Esc 逐层退的机制。
- Shift+L / R 改图宽在面板开着时会不会出事，核一次、结果写进完成记录（出事就照同样办法守住）。

## Scope and exclusions

- 不加行、行首、原子（09 起）；不改反馈存储。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：面板开着、写了半句时，平移、缩放、副图滚动、主图按住 Shift 复制一天、复制一段，面板都还开着、草稿原样，复制的内容照旧进了剪贴板。
- e2e：焦点在面板输入框里时，Delete 只删字、框和反馈都还在；PageUp / PageDown 不换股；Shift+F / Shift+B 不点亮工具；空格不触发按钮。
- e2e：Esc 关面板、不存；逐层机制有单测（构造两层时先退上面一层）。
- 旧 spec 6.13「作答面板」里面板不关与焦点按键的条款按本票改写，新文字列进完成记录。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：用起来顺不顺手；原因：没有建在它上面、会要返工的步骤，你日常使用就能看出`

## Validation responsibility

- 无（spec「验证契约」里没有只靠它的一条）。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
