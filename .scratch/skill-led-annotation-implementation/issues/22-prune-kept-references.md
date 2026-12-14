# 照留的几份说明删去说不出防什么的条款

Status: ready-for-agent
Progress: not-started
Blocked by: none

## Purpose

annotation-round 的规则不再堆到难懂：照留的几份说明只留能指出自己防哪类错的规矩，他定过的照留。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§6.1（含 19 类表）；§6.2「`reading-feedback.md`、`line-heads.md`、`market-behavior.md`、`writing-app.md`、`cutoff-chart.md` 照留、按 §6.1 删掉说不出防什么的条款」。
- D25、D30。

## Inherited Direction

- 共用执行边界全部。
- **删一条之前在三份旧 spec 里 grep 它的说法**（`.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md`、`.scratch/feature-unification/spec.md`），查到是他定的照留用意（§6.1）。防：悄悄丢掉他定过的规矩。
- **H、K、M 类照留**：用了当天之后的信息、切错段与改切法转 write-detector、app 声明写法不报错却悄悄错，§6.1 表写的是「照留」。写 app 与 detector 的规矩照留。
- 只动这五份，不动 SKILL.md 与别的说明（共用边界 13）。

## What to build

- 五份说明逐条判：留的标明防哪一类；删的列出 grep 结果。
- 数五份改前改后的字数（D25 的数法）。

## Scope and exclusions

- SKILL.md 与其余说明在 02 和各行为票。

## Acceptance criteria

- [ ] 五份里留下的每条能指出防 §6.1 表里哪一类。
- [ ] 删掉的每条的 grep 结果列进完成记录；查到是他定的都照留了用意。
- [ ] 字数改前改后进完成记录。
- [ ] 未安排人审：删掉的条款里有没有他在意而没查到出处的；原因：删前已在三份旧 spec 里查过是不是他定的，代码一侧由 24 兜底，靠模型的部分上线后用的时候看。

## Validation responsibility

- 无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）。
