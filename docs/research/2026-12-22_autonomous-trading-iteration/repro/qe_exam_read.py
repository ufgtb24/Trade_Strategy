"""读 qe_exam.py 的结果:①门槛按废策略校准到同样误放率后,各尺子认出同样本事要几年 ②开发段搜得越多,两种切法各漏多少 ③两种切法的开发段与送检段各有多大分辨力。几秒。"""
import numpy as np
from scipy.stats import norm
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"; z = np.load(Q + "exam.npz"); R = {k: z[k] for k in z.files}
nm = ["打分表", "持仓减同类(按时间)", "随机替身名次", "同类替身名次"]; J = ("打分类 没本事", "形态类 没本事"); rng = np.random.default_rng(0); W = 3.6
def fam(x, d, c, i, thr, per, M=3000, n=12):
    """x: 策略×口径×段×尺子; d/c=(口径,段)"""
    ix = rng.integers(0, len(x), (M, n, per)); b = np.take_along_axis(ix, x[ix, d[0], d[1], i].argmax(2)[..., None], 2)[..., 0]; return x[b, c[0], c[1], i].max(1) if thr is None else (x[b, c[0], c[1], i] > thr).any(1).mean()
print("一、把门槛调到「12 次送检放过任何废策略 ≤5%」(两类废策略 × 两个时间方向里取最严),再算 80% 把握认出同样本事要几年")
for i, a in enumerate(nm):
    th = max(np.quantile(fam(R[k], d, c, i, None, 20), .95) for k in J for d, c in (((0, 0), (0, 1)), ((0, 1), (0, 0))))
    out = []
    for k in list(R)[2:]:
        t = R[k][:, 0, 2, i]; m, s = t.mean(), t.std(); out.append(f"{k} {W * ((th + .84 * s) / m) ** 2:.0f} 年")
    print(f"  {a}: 校准后门槛 {th:.2f} | " + " | ".join(out))
print("\n二、开发段搜得越多,漏放越多?在甲半股票上挑,门槛 2.64,12 次里误放(两段时间各做一遍)")
for k in J:
    for i in (0, 1):
        row = []
        for per in (20, 100, 300):
            same = [fam(R[k], (1, s), (2, s), i, 2.64, per) for s in (0, 1)]; other = [fam(R[k], (0, s), (0, 1 - s), i, 2.64, per) for s in (0, 1)]
            row.append(f"每次先试 {per}: 换股票不换时间 {same[0]:.0%}/{same[1]:.0%}, 换时间 {other[0]:.0%}/{other[1]:.0%}")
        c = [np.corrcoef(R[k][:, 1, s, i], R[k][:, 2, s, i])[0, 1] for s in (0, 1)]; ct = np.corrcoef(R[k][:, 0, 0, i], R[k][:, 0, 1, i])[0, 1]
        print(f"  {k} {nm[i]}: 同段两半相关 {c[0]:+.2f}/{c[1]:+.2f}, 跨时间 {ct:+.2f} | " + " | ".join(row))
print("\n三、分辨力:只用一半股票时,把握值剩全部股票的多少")
k = "整张表都有本事 交整张表"; q = R[k][:, 1:, 2, 0].mean() / R[k][:, 0, 2, 0].mean(); k2 = "只最前面有本事 交0和1"; q2 = R[k2][:, 1:, 2, 0].mean() / R[k2][:, 0, 2, 0].mean()
print(f"  打分类 {q:.2f}  形态类 {q2:.2f}")
for s in (.5, 1.):
    a = 2.0 * s
    p = lambda Y, f=1., th=2.64: norm.sf(th - a * f * np.sqrt(Y))
    r = np.random.default_rng(1).normal(size=(200000, 2)); r[:, 1] = .37 * r[:, 0] + np.sqrt(1 - .37 ** 2) * r[:, 1]
    print(f"  真实超额夏普 {s}: 开发段把握值 按时间切(1998-2015 全部) {a*np.sqrt(18):.1f}, 对半切(1998-2019 一半) {a*q*np.sqrt(22):.1f} | 单次送检通过 按时间切(2016-2026) {p(11):.0%}, 对半切两份都要过(一半×22 年 且 2020-2026) {p(22, q) * p(7):.0%}")
