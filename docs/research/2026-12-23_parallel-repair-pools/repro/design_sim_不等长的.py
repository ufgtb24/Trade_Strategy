"""critic 的粗算:几种摆法从「说」到「能看图」「能用」各多久、测试跑几遍、他被叫几次、换上几次。一次性,不是预测。
按 0.5 分钟走。每件 = (说的时刻, 查和改几分钟)。R 审查和补改;V 一遍全量加页面测试(12-23 实测 62s+515s);两份同时测各慢 1.7 倍;
L 给他看之后几分钟点头。换上一批,别的没合的都要重新测(window.py 的 _up_to_date、_untested)。python3 critic_sim.py"""
R, V, SLOW, CAP, DT = 6, 10, 1.7, 20, 0.5
T = lambda s: int(s[:2]) * 60 + int(s[3:])
DAYS = {"12-20 上午 6 件(真的到达时刻)": [(T("09:51"), 6), (T("09:59"), 25), (T("10:17"), 6), (T("10:33"), 3), (T("10:38"), 10), (T("10:56"), 12)],
        "12-22 一起说的 3 件": [(0, 4), (0, 3), (0, 3)],
        "12-23 一起说的 2 件": [(0, 5), (0, 2)],
        "假想:每 5 分钟一件小的,共 5 件": [(5 * i, 6) for i in range(5)],
        "假想:先一件 40 分的,之后每 8 分一件小的": [(0, 40)] + [(8 * i, 5) for i in range(1, 5)]}


def run(xs, hands, shared, L, cold=0, big=None, patience=None):
    """hands 双手同时改(线上一件接一件 = 1);shared 合成一批测,否则一件一批。cold:不是第一双手做的,每件多花几分钟熟悉代码。
    big:要这么多分钟以上的单给第二双手、自己一批,别的照一条线(hands 给 2)。"""
    began={}; n = len(xs); left = [w for _, w in xs]; who = {}; done = {}; batches = []; t = min(a for a, _ in xs); show = {}; use = {}; runs = 0
    while len(use) < n:
        for i in range(n):                                          # 派活:先说的先做
            if i not in who and i not in done and xs[i][0] <= t and len(who) < hands:
                h = min(set(range(hands)) - set(who.values()))
                if big and (h := int(xs[i][1] >= big)) in who.values(): continue
                who[i] = h; began[i]=t; left[i] += cold if h else 0
        for i in list(who):
            left[i] -= DT
            if left[i] <= 0: done[i] = t + DT; del who[i]
        loose = [i for i in done if not any(i in b["xs"] for b in batches)]
        for i in [i for i in loose if big and xs[i][1] >= big]: batches.append(dict(xs=[i], at=done[i], need=V, merged=False)); loose.remove(i)
        if loose:
            waiting = any(xs[i][0] <= t and i not in done and not (big and xs[i][1] >= big) and not (patience is not None and i in began and t-began[i]>=patience) for i in range(n)); old = min(done[i] for i in loose)
            busy = any(not b["merged"] and b["need"] > 0 for b in batches)
            if not shared:
                for i in loose: batches.append(dict(xs=[i], at=done[i], need=V, merged=False))
            elif not busy and (not waiting or t - old >= CAP): batches.append(dict(xs=loose, at=t + DT, need=V, merged=False))
        act = [b for b in batches if not b["merged"] and b["need"] > 0 and t >= b["at"] + R]
        for b in act:
            if b["need"] == V: runs += 1
            b["need"] -= DT / (SLOW if len(act) > 1 else 1) if len(act) < 3 else DT / (SLOW * len(act) / 2)
        for b in batches:
            if not b["merged"] and b["need"] <= 0 and t >= b["at"] + R + L:
                b["merged"] = True
                for i in b["xs"]: show[i], use[i] = b["at"] + R, t + DT
                for o in batches:
                    if not o["merged"]: o["need"] = V                # 工作分支变了,重测
                break
        t += DT
    m = lambda d: sum(d[i] - xs[i][0] for i in range(n)) / n
    return m(show), m(use), max(use[i] - xs[i][0] for i in range(n)), runs, len(batches)


if __name__ == "__main__":
    for title, xs in DAYS.items():
        print(f"\n{title}\n{'':30}平均到看图  平均到能用  最慢一件  测几遍  叫他/换上几次")
        for L in (2, 30):
            for name, a in (("一条线,一双手", (1, True)), ("一条线,三双手(帮手多花 3 分)", (3, True, 3)), ("三双手,不等开工超过 10 分的", (3, True, 3, None, 10)), ("三双手,不等开工超过 15 分的", (3, True, 3, None, 15)), ("大件单开,小的一条线", (2, True, 0, 20)), ("一件一个窗口(各测各的)", (9, False, 3))):
                s, u, w, r, b = run(xs, a[0], a[1], L, *a[2:]); print(f"  他{L:>2}分回 {name:22}{s:8.0f}{u:10.0f}{w:10.0f}{r:8}{b:8}")
