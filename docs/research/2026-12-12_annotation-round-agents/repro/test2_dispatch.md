
## 本次派工

- `<R>` = outputs/annotation_rounds/new_step/2026-12-11-1.json；`<P>` = new_step；app = new_step。
- 报告草稿：docs/research/2026-12-12_annotation-round-agents/repro/test2_input.md（从草稿里摘出的三块，「译出的条件」那几格已填好；「按字面读」一格待填）。
- 要写的反馈：f-upc-130（FNGR）、f-upc-118（OPEN）、f-upc-117（XMAX），共 47 天。
- 这是一次重放：这一轮已经走完，app 自定格后没改过，look.py 给的就是那一版。所以和正式派工有两处不同：
  1. 结果写到 docs/research/2026-12-12_annotation-round-agents/repro/test2_unjudged.md（不写在 .plan.md 旁边）；
  2. 摘要已经打印好在 /tmp/claude-1000/s/874442984737/scratchpad/digest.md（同一轮、同一个函数的输出），直接 grep 它，不用重跑。账本在 path2_apps/new_step/mapping.yaml 末尾的会话段（只读）。
- 不读：这一轮的报告（outputs/annotation_rounds/new_step/2026-12-11-1.report.md）、/tmp/claude-1000/s/874442984737/scratchpad/ 下除 digest.md 以外的文件、docs/research/ 下除 test2_input.md 和你自己结果文件以外的文件、~/.claude/projects/ 下的任何文件（会话记录与记忆）。
- 草稿目录：/tmp/claude-1000/s/874442984737/scratchpad/unjudged_test/（自己建）。
- 碰到代理 / Clash / 换出口：停下报告，不做任何操作。
- 调工具纪律：中途消息正文至多一句状态行（无代码 token、不预告"我去调用 X"），随后直接发调用；长篇解释只放不再调工具的收尾消息。若发现自己把调用写成了正文文字，不要停笔，在同一条消息里立即发出真正的调用。
- 不空等：几分钟内跑得完的命令在前台跑，timeout 设够，看完结果再继续。
