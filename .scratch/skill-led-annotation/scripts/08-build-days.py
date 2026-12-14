"""票 08 验证 1：给抽中的 17 天画截到当天的图、写题（不含任何 skill 判断）。

用法（仓库根）：uv run python .scratch/skill-led-annotation/scripts/08-build-days.py <输出目录>
写 <输出目录>/days.json 与 charts/B<n>.png。抽样见 08-sample-days.txt；反馈原话、标的位置、app 认的阶跃抄自试走轮摘要。
"""
import json, subprocess, sys
from pathlib import Path

OUT = Path(sys.argv[1])
FB = {  # 反馈：股票、你标的位置、原话、app 认的这次阶跃
    "f-pc-112": ("YYAI", "2025-08-28～2025-08-29", "1. new_plat 走势是一个凹函数，先涨后跌，二阶导小于0，说明能量变弱。\n2. 才经历大阴线", ("2025-07-16", "2025-07-28")),
    "f-pc-74": ("CRNC", "2025-01-07～2025-01-30", "持续阴跌，没有一个强势支撑。我觉得应该添加正负性的判断，如果持续阴跌或者下跌K线很强势等，偏负性，如果支撑很强势，那么则是正性。然后比较正负性。", ("2025-01-03", "2025-01-06")),
    "f-upc-116": ("SMMT", "2023-01-12", "大涨转下跌", ("2022-12-02", "2022-12-08")),
    "f-upc-117": ("XMAX", "2025-11-03", "新平台是延续较长时间的凹函数形状，缺乏动力", ("2025-09-03", "2025-09-08")),
    "f-upc-118": ("OPEN", "2025-08-21", "大涨转下跌\n支撑不稳", ("2025-07-08", "2025-07-21")),
    "f-upc-129": ("TECX", "2023-02-16", "支撑不稳", ("2023-02-08", "2023-02-10")),
    "f-upc-130": ("FNGR", "2022-12-01", "之前出现持续阴跌 ，说明很利空，近日没有对称强度的利好迹象", ("2022-09-26", "2022-10-05")),
    "f-pc-104": ("CAPR", "2025-12-05", "阶跃阶段涨幅过大，机构已经派发获利", ("2025-11-26", "2025-12-03")),
    "f-pc-111": ("CYPH", "2025-10-23～2025-10-28", "1. 持续阴跌\n2. 相对于高点回吐比例太大", ("2025-09-30", "2025-10-06")),
    "f-pc-113": ("YYAI", "2025-09-10～2025-09-22", "阶跃后回吐比例太大\n才经历持续阴跌", ("2025-07-16", "2025-07-28")),
}
PICK = [("f-pc-112", "2025-08-05"), ("f-pc-74", "2025-02-10"),
        ("f-upc-116", "2022-12-15"), ("f-upc-116", "2022-12-16"), ("f-upc-116", "2023-01-10"),
        ("f-upc-117", "2025-09-17"), ("f-upc-117", "2025-09-23"), ("f-upc-117", "2025-09-26"),
        ("f-upc-118", "2025-08-06"), ("f-upc-118", "2025-08-14"), ("f-upc-129", "2023-02-13"),
        ("f-upc-130", "2022-11-01"), ("f-upc-130", "2022-11-09"), ("f-pc-104", "2025-12-10"),
        ("f-pc-111", "2025-10-14"), ("f-pc-113", "2025-08-05"), ("f-pc-113", "2025-08-28")]

(OUT / "charts").mkdir(parents=True, exist_ok=True)
items = []
for n, (fid, day) in enumerate(PICK, 1):
    sym, place, note, (s0, s1) = FB[fid]
    spans = ["--span", s0, s1, "阶跃（app 认的）"]
    p0, p1 = (place.split("～") + [place])[:2]
    if p1 <= day:
        spans += ["--span", p0, p1, "你标这条的位置"]
    png = OUT / "charts" / f"B{n}.png"
    r = subprocess.run(["uv", "run", "python", ".claude/skills/annotation-round/scripts/cutoff_chart.py", sym, day,
                        "--out", str(png), *spans], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"B{n} {sym} {day} 画图失败：{r.stderr[-500:]}")
    items.append({"id": f"B{n}", "fid": fid, "symbol": sym, "day": day, "place": place, "note": note,
                  "step": f"{s0}～{s1}", "place_on_chart": p1 <= day, "chart": str(png)})
(OUT / "days.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"写好 {len(items)} 天：{OUT / 'days.json'}")
