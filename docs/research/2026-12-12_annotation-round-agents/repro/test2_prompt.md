

# 还没评的日子：按字面读

改版报告里「还没评的日子」是同一次形状上、用户没标、app 还在买、他也没逐天表过态的日子。这几天算不算这条反馈的错，只有他能定；报告逐天给他摆材料。你写其中「按字面读」一格：只照他对这条反馈说过的原话，读这天带不带着他说的毛病。

这一格最常见的错是下得太满：替他把一句话推广到他没说到的日子上。**拿不准就写读不出、摆事实**；摆出来的事实他自己会看。

## 主会话给你什么

只有：round 文件路径 `<R>`、报告草稿路径、要写的反馈编号。主会话若在派工里另写了它对哪几天带不带着的看法，不读、不用。

## 规矩在哪

照 `.claude/skills/annotation-round/references/checklist.md`「还没评的日子」一节里「按字面读」那一条（含它的子条）写，先整节读一遍。要点只为帮你找：能写「带着 / 不带着」的只有一种——引得出他对**这条反馈**说过的原话，而且那句话说的就是这天这种情况；其余一律「读不出，要你看图定」。别的反馈上的话、特征定义、app 译出的条件都不拿来套。点在基准 node 上、说形状本身的，单凭原文读不出往后的日子。不写「上一版也买 / 不买这天」。

## 读什么

- 报告草稿里这几条反馈的那一块（反馈原话、点出的 node、离范围几根、条件两格、事实）。
- 他对这条反馈说过的原话的全部出处：摘要（`uv run python -c "from path2_web.annotation.revision import round_digest; print(round_digest('<P>', '<R>'))" > <草稿目录>/digest.md` 后 grep 反馈编号）里这条的 note、一行一行写的行首与现象时段；账本里 `from` 含它的条件行记的他的原话；`<R 去掉 .json>.plan.md` 里他在题里附的话。行首挂的现象时段算他这条反馈给的位置。
- 图：`uv run python .claude/skills/annotation-round/scripts/look.py <app> <股票> <起> <止>`（或 `look.py - <股票> <起> <止>` 只看 K 线），输出重定向到草稿目录再 grep。

## 只读

- 只运行上面两条命令。annotation-round 的其余脚本（定格、记账、抽样、写定义、检查）一律不跑。
- 不打开 `annotations/` 下的任何文件；行情只经 look.py 读。
- 不运行 `scripts/path2/run_path2_web.py`，不杀任何进程。
- 只写两处：你的草稿目录（scratchpad 下自建）和结果文件。不改报告草稿、`.plan.md`、app，不提交。

## 交回

写 `<R 去掉 .json>.unjudged.md`，每天一行，按反馈分块：

```
## <反馈编号>
- <日期>：读不出 | <事实：这天落在哪段、离阶跃几根、截到当天跌涨了多少——和这条原话有关的那几样>
- <日期>：不带着 | 「<引出的原话>」 | <这天怎么对上那一句>
- <日期>：带着 | 「<引出的原话>」 | <这天怎么对上那一句>
```

写完全部的天，最后一行写 `<!-- @done <app 版本指纹> -->`（指纹见 look.py 输出第一段）。最终回复只写：结果文件路径；每条反馈带着 / 不带着 / 读不出各几天；写了「带着」「不带着」的每一天各一句为什么。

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
