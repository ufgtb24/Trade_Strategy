
## 本次派工

- `<R>` = outputs/annotation_rounds/new_step/2026-12-11-1.json；`<P>` = new_step；app = new_step。
- 要核的条：清单第 11～13 条。
- 这是一次重放：清单是已经走完的一轮里的，app 自那一轮定格后没改过，look.py 给的就是出题时那一版。所以和正式派工有三处不同：
  1. 结果写到 docs/research/2026-12-12_annotation-round-agents/repro/test3_factcheck_11_12_13.md（不写在 .plan.md 旁边）；
  2. 不写 `<!-- @factcheck … -->` 那一行（打印它的命令还不存在）；
  3. 摘要已经打印好在 /tmp/claude-1000/s/874442984737/scratchpad/digest.md（同一轮、同一个函数的输出），直接 grep 它，不用重跑。
- 不读：这一轮的报告（outputs/annotation_rounds/new_step/2026-12-11-1.report.md）、/tmp/claude-1000/s/874442984737/scratchpad/ 下除 digest.md 以外的文件、docs/research/ 下除你自己结果文件以外的文件、~/.claude/projects/ 下的任何文件（会话记录与记忆）。
- 草稿目录：/tmp/claude-1000/s/874442984737/scratchpad/factcheck_test_11_12_13/（自己建）。
- 碰到代理 / Clash / 换出口：停下报告，不做任何操作。
- 调工具纪律：中途消息正文至多一句状态行（无代码 token、不预告"我去调用 X"），随后直接发调用；长篇解释只放不再调工具的收尾消息。若发现自己把调用写成了正文文字，不要停笔，在同一条消息里立即发出真正的调用。
- 不空等：几分钟内跑得完的命令在前台跑，timeout 设够，看完结果再继续。
