"""整条关卡的推演:一批候选(本事大小按假设分布),依次过 送检 → 实时虚拟盘,看最后放行的里面有多少是真有本事的。
本事 = 扣成本后超额夏普(持仓);整张排名的超额夏普按实测约为持仓的 2.0 倍。全部是假设下的推演,不是历史实测。"""
import numpy as np
from scipy.stats import norm
rng = np.random.default_rng(0)
AMP = 2.0; SIM = 20000


def world(sd_true, mean_true, years_check, n_submit, live_m, dev_years=8, dev_trials=300, rho=0.5):
    """每次大循环:开发段试 dev_trials 个,把开发段最好的 n_submit 个(粗略:每批 dev_trials/n_submit 个里最好的)送检;门槛按 n_submit 抬;过的第一个进虚拟盘。"""
    b = dev_trials // n_submit
    s = rng.normal(mean_true, sd_true, (SIM, n_submit, b)); dev = s * AMP + rng.normal(0, 1 / np.sqrt(dev_years), s.shape)
    k = dev.argmax(2); s = np.take_along_axis(s, k[..., None], 2)[..., 0]
    e1, e2 = rng.normal(size=s.shape), rng.normal(size=s.shape)
    zr = s * AMP * np.sqrt(years_check) + e1                                   # 整张排名证据
    zh = s * np.sqrt(years_check) + rho * e1 + np.sqrt(1 - rho ** 2) * e2      # 持仓净超额
    ok = (zr > norm.isf(.05 / n_submit)) & (zh > 0)
    any_ = ok.any(1); first = ok.argmax(1); st = s[np.arange(SIM), first]
    y = live_m / 12; e1, e2 = rng.normal(size=SIM), rng.normal(size=SIM)
    lr = st * AMP * np.sqrt(y) + e1; lh = st * np.sqrt(y) + rho * e1 + np.sqrt(1 - rho ** 2) * e2
    live = any_ & (lr > norm.isf(.10)) & (lh > 0)
    f = lambda m: (m.mean(), np.mean(st[m] <= 0) if m.any() else np.nan, np.median(st[m]) if m.any() else np.nan)
    return f(any_), f(live)


print("列: 候选本事分布 | 送检段年数 | 实时月数 || 送检放行率, 其中其实没本事的占比, 放行者真实超额夏普中位 || 实时也过的 同三项")
for lab, sd, mu in (("全都没本事(均值-0.3)", 0.0, -0.3), ("接近实测:常见因子乱配(-0.2,离散0.1)", 0.1, -0.2), ("偶有好货(-0.2,离散0.2)", 0.2, -0.2), ("多数没有(均值-0.2,离散0.3)", 0.3, -0.2), ("稍乐观(均值0,离散0.3)", 0.3, 0.0)):
    for yc in (1.5, 8):
        for m in (3, 6, 12):
            a, b = world(sd, mu, yc, 20, m, dev_years=2.5 if yc < 2 else 12)
            print(f"{lab:20s} | {yc:>4} | {m:2d} || {a[0]:6.1%} {a[1]:6.1%} {a[2]:5.2f} || {b[0]:6.1%} {b[1]:6.1%} {b[2]:5.2f}")
print("\n实时阶段单看:真实超额夏普 s 的策略,跑 m 个月后 [持仓累计超额为正 / 持仓 t>1.64 / 整张排名 t>1.28 / 整张排名 t>1.64] 的概率")
for s in (0, .5, 1, 1.5, 2):
    for m in (3, 6, 12, 24):
        y = np.sqrt(m / 12); print(f"s={s:3} {m:2d}月: {norm.cdf(s*y):.0%} / {norm.sf(1.645-s*y):.0%} / {norm.sf(1.28-s*AMP*y):.0%} / {norm.sf(1.645-s*AMP*y):.0%}")
print("\n戳穿虚高:回测说超额夏普 c、其实是 0,跑 m 个月后『实时成绩低于回测说法 1.28 个标准差以上』的概率")
for c in (1, 2, 3): print(c, {m: f"{norm.sf(1.28 - c*np.sqrt(m/12)):.0%}" for m in (3, 6, 12)})
print("\n要认出来(单侧5%把握、80%概率)需要的年数 = ((z(1-5%/N)+0.84)/s)^2")
for N in (1, 20, 100, 1000): print("试", N, "次 门槛 t=%.2f" % norm.isf(.05/N), {s: round(((norm.isf(.05 / N) + .8416) / s) ** 2, 1) for s in (.5, 1, 1.5, 2, 3)})
