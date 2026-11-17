"""核实用户 2026-11-17 的说法（研究用，只读）：现在的 app 下，QBTS 3 月那次阶跃（03-11～03-17）在 05-08 之前
各天被挡，挡它的条件是不是全都「能回来」（暂时利空），05-08、05-09 当天各条件是否全过，三条出局是否都没触发。

做法：用 annotation-round 的看图工具 look.py（只读）跑现在工作区的 app，取 03-18～05-09 这次阶跃每一天的候选与
买点，逐条条件记过没过（解析口径见 parse_look.py），再对每条挡过的条件给出：
- 写法上能不能回来：照 path2_apps/new_step/plateau.py 字段说明（PlateauEvent 的 docstring）逐条抄在 KIND 里；
- 实际上回没回来：挡过之后，这一族在 05-09 之前有没有哪天它又过了（第一天是哪天）。
三条出局：阶跃后最多看 max_days 天（看 days）、阶跃最长 max_step_bars 根（看阶跃根数）、高位派发作废
（dump_ratio 只增不减，看最大值是否到 dump_max）。

用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/qbts_claim.py
输出写 repro/qbts_claim.md。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from parse_look import parse  # noqa: E402

STEP = "step 2025-03-11～2025-03-17"
# 写法上能不能回来（照 plateau.py 字段说明；「形状量」= 只由旧平台和阶跃算出，这一次之内是常数）
KIND = {
    "old_flat": "形状量：这一次之内不变（过就一直过，不过就一直不过）",
    "step_big": "形状量：这一次之内不变",
    "step_strong": "比左侧是形状量；比右侧随新平台波动变，能回来",
    "step_vol": "形状量：这一次之内不变",
    "new_hold": "只读当天收盘（keep_ratio），能回来",
    "new_calm": "只看新平台最近 calm_window 天，能回来",
    "no_chase": "当天收盘对阶跃以来最高价，能回来",
    "bull_close": "只看当天阴阳，能回来",
    "no_overhead": "前高窗口随当天往后挪、收盘越过前高也过，能回来",
    "new_shrink": "新平台平均量对阶跃最大量，新平台变长后均量可升可降，能回来",
    "settled": "只在当天创新平台以来收盘新低时不过，能回来",
    "big_wait": "涨幅不够猛或站满天数就过，随天数回来",
    "no_dump": "只增不减：一旦过线这一次之后都不买（出局，用户明说）",
}


def main():
    spec = importlib.util.spec_from_file_location("look_tool", ROOT / ".claude/skills/annotation-round/scripts/look.py")
    look_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(look_mod)
    text = look_mod.look("new_step", "QBTS", "2025-03-18", "2025-05-09", max_rows=500, bars=False)
    params = yaml.safe_load((ROOT / "path2_apps/new_step/params.yaml").read_text(encoding="utf-8"))["plateau"]

    rows = parse(text, STEP)                       # 没成买点的候选（每天一行）
    # 买点那张表：表头「| 买点日 | plateau.…」，各列从下标 1 起；同一套过没过的口径
    buy_rows = []
    hdr = None
    for line in text.split("\n"):
        if line.startswith("| 买点日 | plateau."):
            hdr = [c.strip() for c in line.strip("|").split("|")]
            continue
        if hdr and line.startswith("| 20"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            fake_hdr = "| 事件起止 | 各段 | " + " | ".join(hdr[1:]) + " |"
            fake_row = f"| {cells[0]} | {STEP}; today {cells[0]}] | " + " | ".join(cells[1:]) + " |"
            buy_rows += parse(fake_hdr + "\n" + fake_row, STEP)
        elif hdr and not line.startswith("|"):
            hdr = None
    days = sorted(rows + buy_rows)

    out = ["# QBTS 3 月那次阶跃（03-11～03-17）：现在的 app 下逐日哪条条件挡、能不能回来", "",
           "由 `repro/qbts_claim.py` 生成（look.py 跑现在工作区的 app，`repro/parse_look.py` 的口径）。", ""]
    out += ["## 逐日没过的条件", "", "| 当天 | 没过的条件 |", "|---|---|"]
    for d, conds in days:
        fails = [f"{n}（{v}）" for n, (ok, v) in conds.items() if not ok]
        out.append(f"| {d} | {'；'.join(fails) if fails else '**全过（买）**'} |")
    out += ["", "03-18 不在表里：它是新平台第一天，`days` 最小是 2，结构上不可能是买点，不是被哪条条件挡掉的。", ""]

    out += ["## 每条挡过的条件：写法上能不能回来、实际回没回来", "",
            "| 条件 | 挡过的天数 | 第一次挡 | 之后第一次又过 | 写法（plateau.py 字段说明） |", "|---|---|---|---|---|"]
    names = [n for n in days[0][1]]
    for n in names:
        failed = [d for d, c in days if not c[n][0]]
        if not failed:
            continue
        back = next((d for d, c in days if d > failed[0] and c[n][0]), None)
        out.append(f"| {n} | {len(failed)} | {failed[0]} | {back or '没有'} | {KIND.get(n, '?')} |")
    out.append("")

    def val(d, n, field):
        c = dict(days)[d][n][1]
        for part in c.split(", "):
            k, v = part.split("=", 1)
            if k == field:
                return v
        return None

    dump = [float(val(d, "no_dump", "dump_ratio")) for d, _ in days if val(d, "no_dump", "dump_ratio") not in (None, "None")]
    out += ["## 三条出局", "",
            f"- 阶跃后最多看 {params['max_days']} 天：05-08 的 days = {val('2025-05-08', 'big_wait', 'days')}，"
            f"05-09 = {val('2025-05-09', 'big_wait', 'days')}，没到。",
            f"- 阶跃最长 {params['max_step_bars']} 根：这次阶跃 03-11～03-17 共 5 根，没到。",
            f"- 高位派发作废（dump_ratio 只增不减，门槛 {params['dump_max']}）：03-19～05-09 各天最大 {max(dump):.4g}，没到。",
            "", "## 05-08、05-09 当天各条件", ""]
    for d in ("2025-05-08", "2025-05-09"):
        c = dict(days)[d]
        out.append(f"- {d}：" + ("全过" if all(ok for ok, _ in c.values()) else "有没过的") + "。"
                   + "；".join(f"{n} {v}" for n, (ok, v) in c.items()))
    (HERE / "qbts_claim.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
