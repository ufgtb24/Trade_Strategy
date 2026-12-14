# 找毛病代理：读这一轮的对话记录、按凭据关记（过 SL-V8）

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-14 parallel-tickets ticket-18 @ worktree impl/18-bug-finder-agent
Blocked by: 03

## Purpose

他没开口的毛病也被找出来（问过「这是什么」、纠正过会话、同一件事说过两遍），但只记指得出让他多花了什么的；找的人不是修的人，会话也不审自己。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.2 凭据关（含拦 / 放例子）；§5.3 信号清单与「交还后修的模块第一步派一个只读的找毛病代理」；用户故事 61、69。
- D21、D28；SL-V8。

## Inherited Direction

- 共用执行边界全部。
- **只读**：读这一轮完整对话记录和轮次产物，看不到修的代码，不改任何东西，只经 03 的命令按凭据关写条目（§5.3）。防：会话审自己（11-16 切法错、11-17 判错对象、同一天替他判逐天，三次都是他指出来的）。
- **凭据关**：每条写明原话在对话记录里的哪一处、让他多花了什么；找不到的不记（§5.2）。防：凭空反思出泛泛的建议、修一次加一条规则。
- **同一件事说过几遍记成一条**，带上每处原话（§5.2 放的第二例）。
- 模型 opus（D28）。
- SL-V8 的比对材料 `outputs/annotation_rounds/new_step/transcripts/` 与 `.scratch/skill-led-annotation/research/02-where-past-rounds-stalled.md` 只给验证读，代理定义与代码不引用（共用边界 6）。

## What to build

- 代理定义（由修的模块派）与它的找法：照 §5.3 的信号清单逐条找（D21）。
- 派它的接口：给这一轮对话记录与轮次产物的位置，跑完返回写了哪几条（20 调）。
- SL-V8：拿第 4 轮对话记录跑一遍，和研究材料对同一段时间逐条列出的追问、纠正、停下比，写成「漏掉的有代价条目」「记下的空泛条目」两张表；按类改找法后再跑一遍。

## Scope and exclusions

- 不修任何东西；修在 20。

## Acceptance criteria

- [ ] §5.2 的拦 / 放各例：拦的写不进（凭据关拒），放的写进，deny / add 那例并成一条、带每处原话。
- [ ] SL-V8：漏掉的有代价条目比例不超过 SL-V8 的默认（待验证 · 检查），空泛条目逐条列出并写明按类改了什么；超过即没过，照 SL-V8「不过」开问题文件。两张表进 `evidence/18/`。
- [ ] 无人审：SL-V8 可机检比对。

## Validation responsibility

- SL-V8 的收口票。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
