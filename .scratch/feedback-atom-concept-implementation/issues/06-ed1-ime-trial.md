# ED-1：用你的输入法在试验页上试打

Status: ready-for-human
Progress: in-progress
Claimed: 2026-11-30 ufgtb24 @ worktree impl/06-ed1-ime-trial
Blocked by: none

## Purpose

在动手造编辑器之前，确认「原话里嵌原子」的做法在你真实的输入法下能用，免得造完才发现打中文出错。

## Source

- [spec](../../feedback-atom-concept/spec.md)：「验证契约」`ED-1`；第 1 节「原话编辑器的做法」。
- 决定票：[票 02 原话里嵌原子：现有前端做得到吗、代价多大](../../feedback-atom-concept/issues/02-inline-atom-editor-cost.md)。
- 试验页：`.scratch/feedback-atom-concept/prototypes/02-inline-atom/index.html`，试法见同目录 `README.md` 的六步。

## Inherited Direction

- **这一步只能你来做**：自动测试只能模拟组字事件，证明不了真实输入法发出的按键序列（README「自动测试已经核过的」）。不得拿 `.scratch/feedback-atom-concept/scripts/02-auto-checks*` 的结果代替。
- **不过时的路**（spec ED-1「不过」与第 1 节）：`ta` 不过就改用 ProseMirror（同一试验页上的 `pm`）；`pm` 也不过，才回到「要不要退回纯表单式」，先问你。防的是：你定的编辑器形态（原话里嵌原子）被会话因代价自行退掉。

## What to build

- 你照 README 在 `ta` 上试打六步（有兴趣再试 `pm`），告诉会话每步过没过、用的浏览器和输入法，不过的那步贴日志。
- 会话把结果写进完成记录，并写下定下的做法：`ta`、`pm`，或都不过。

## Scope and exclusions

- 不改试验页、不写编辑器代码（15）。

## Acceptance criteria

- 你在试验页上真打了六步；完成记录写明日期、浏览器、输入法、每步结果，以及「灰底与字对齐」「相邻两个原子分得清」两项观察。
- 定下的做法写进完成记录，15 照它做。
- `ta`、`pm` 都不过：开一个问题文件问「要不要退回纯表单式」，列在 15 的 `Blocks` 里，本票照实记下、15 不开工。

## Validation responsibility

- `ED-1`：本票是家并在本票收口；完成之前状态保持未验证。
  - 前置：无。试验页已在；ED-1「验之前可以先做」列的是不必等它的那些票（07～14），不是它的前置。
  - 验得了靠：本票验收的第一条（你真打了六步、观察记下）。
  - 怎么判：照 ED-1「怎么判」（六步都照 README 写的「算过」；灰底与字对齐，相邻原子分得清）。

## Comments

- 角色 `ready-for-human`：试打只能由你用自己的输入法做（spec「验证契约」ED-1 已规定，照抄）。
