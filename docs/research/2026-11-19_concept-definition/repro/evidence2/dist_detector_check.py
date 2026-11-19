"""一次性：重跑 11-16 研究的派发 detector 对照（path2/atoms/distribution.py 默认参数，单根高位放量收阴带长上影）。
- 用户写了「派发 / 机构盈利」的反馈各处：前 6 处（i-pc-2 2 处、i-pc-3 3 处、f-pc-90）窗口沿用 11-16 研究的（该处所在 hit 的
  阶跃起点到反馈止日）；另加 11-19 写的 GOVX、JZ 两处，窗口取反馈存下的基准阶跃起点到反馈止日；
- 16 张正样本：样本日前 25 根到样本日。
行情只经 path2_web.app_run.load_bars 读训练段副本。只读。
"""
from path2_web.config import load_config
from path2_web.app_run import load_bars
from path2_web.annotation.store import read_annotations
from path2.atoms.distribution import DistributionDetector

cfg = load_config()
cache = {}
def dist_days(sym):
    if sym not in cache:
        df = load_bars(cfg, sym)
        days = [str(x)[:10] for x in df.index]
        d = df[["open", "high", "low", "close", "volume"]].reset_index(drop=True)
        cache[sym] = (days, {days[e.start_idx] for e in DistributionDetector().detect(d)})
    return cache[sym]

PLACES = [("f-pc-94 i-pc-2", "IXHL", "2025-07-14", "2025-07-25"), ("f-pc-95 i-pc-2", "LUMN", "2024-07-16", "2024-10-02"),
          ("f-pc-104 i-pc-3", "CAPR", "2025-12-03", "2025-12-05"), ("f-pc-101 i-pc-3", "IZM", "2024-04-08", "2024-04-16"),
          ("f-pc-93 i-pc-3", "TNXP", "2024-12-16", "2024-12-30"), ("f-pc-90", "IXHL", "2025-07-14", "2025-09-26"),
          # 11-19 新写的两处（11-16 研究没有）：窗口取反馈存下的基准阶跃起点到反馈止日
          ("f-pc-107 GOVX", "GOVX", "2022-07-25", "2022-09-12"), ("f-pc-108 JZ", "JZ", "2023-01-04", "2023-03-08")]
n_hit = 0
for name, sym, a, b in PLACES:
    days, dd = dist_days(sym)
    got = sorted(x for x in dd if a <= x <= b)
    n_hit += bool(got)
    print(name, sym, a, b, "派发根:", got)
print(f"反馈 {len(PLACES)} 处里报出派发根的：{n_hit} 处（前 6 处 = 11-16 研究那一组）")
st = read_annotations(cfg)["state"]
pos = [(c["symbol"], s["date"]) for c in st["charts"] for s in c["samples"] if s["judgment"] == "pos"]
n_pos = 0
for sym, d in sorted(pos):
    days, dd = dist_days(sym)
    i = days.index(d)
    got = sorted(x for x in dd if days[max(0, i - 25)] <= x <= d)
    n_pos += bool(got)
    print(" 正样本", sym, d, "前 25 根内派发根:", got)
print(f"正样本 {len(pos)} 张里前 25 根内有派发根的：{n_pos} 张")
