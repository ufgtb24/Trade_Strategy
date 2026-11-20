# round-side 回放用到的命令（一次性，只读）

都从 repo root 运行。`look.py` 跑的是工作区里的 app（本研究时版本指纹 `5b25f7264e95fc23`，即第 3 轮改过的 new_step），行情只到训练段末日 2025-12-31。app 改过之后再跑，「这一版」的各段会变。

| 用在 | 命令 | 看什么 |
|---|---|---|
| 各回放的标注（反馈 note、node、存下的基准 event 起止，「底部平稳」框，正样本） | `uv run python docs/research/2026-11-20_line-head-node-period/repro/round-side/dump_cases.py` | 只经 `read_annotations` 读 |
| R1、R5、C8、C10、C11、C13（GOVX 各段，两次形状） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step GOVX 2022-07-20 2022-09-12 --no-bars --max-rows 40` | 买点只有 08-09、08-15（07-28 那次）；候选里 07-25～07-26 那次的各段 |
| R1（反馈范围里没有 hit，取候选） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step GOVX 2022-09-09 2022-09-12 --no-bars --max-rows 20` | 一天都没买；09-09、09-12 有三次形状的候选 |
| R1、12.2（GOVX 的 K 线） | `uv run python .claude/skills/annotation-round/scripts/look.py - GOVX 2022-07-22 2022-08-05 --before 0` | 07-26 最高 930，07-27、07-28 没越过，07-29 创新高，08-01 最高 1612 |
| 12.2（停顿上限 1 对 2，这一版） | `uv run python docs/research/2026-11-20_line-head-node-period/repro/round-side/govx_pause_now.py` | 上限 1：07-25～07-26、07-28～08-01、08-04；上限 2：07-25～07-26、07-25～08-01 |
| R2、C14（JZ 各段） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step JZ 2023-02-17 2023-02-21 --no-bars --max-rows 20` | 阶跃 01-04～01-11，旧平台 2022-12-12～2023-01-03，新平台 01-12 起 |
| R2、12.2（JZ 的 K 线） | `uv run python .claude/skills/annotation-round/scripts/look.py - JZ 2023-01-03 2023-01-20 --before 2` | 01-04 涨 5.6%；01-11 最高 2115，01-12 回落到 1926，01-13 最高 2052、收盘 1998 最高 |
| R3（CPOP 各段，两次形状） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step CPOP 2024-02-28 2024-03-01 --no-bars --max-rows 5` | 02-16～02-21 那次的新平台从 02-22 起；另有 02-08 单根阶跃那次 |
| R6（底部平稳框对旧平台） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step CRNC 2024-11-27 2024-12-13 --no-bars --max-rows 12` | 旧平台 2024-10-31～11-20，框 2024-05-08～11-19 |
| R6、C2（KULR 两次） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step KULR 2024-03-27 2024-04-02 --no-bars --max-rows 12`；`... KULR 2024-11-27 2024-12-17 ...` | 2024-03 阶跃 03-20～03-26；2024-11 阶跃 11-20～12-02 |
| C3（YYAI 新平台与 K 线） | `uv run python .claude/skills/annotation-round/scripts/look.py new_step YYAI 2025-08-28 2025-08-29 --before 25` | 新平台 07-29 起；08-25 跌 15.1%、08-27 跌 19.5% |
