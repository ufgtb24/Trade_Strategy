"""几种排法在真事上各要多久、叫他几次(粗算,不是预测)。一次性研究脚本。
到达时刻是真的(取证.md、回放.md);每件「查+改」多久是按真实提交与对话估的。一双手:查和改一件接一件;验证占机器,一次验一批。
报两个数:从说出口到「给他看」、到「能用上」(他点了头、验证也过了)。L 是给他看之后他多久回话:真实三次是 2、66、155+ 分。
三个量从第一次真跑来:SHOW 收口到能给他看(截图、试读)4 分,V 收口到验证全过 36 分,SLOW 两批同时验证各慢 1.7 倍(parallel 实测 174→299 秒)。
python3 policy_sim.py"""
SHOW, V, SLOW, CAP = 4, 36, 1.7, 20
T = lambda s: int(s[:2]) * 60 + int(s[3:])
DAYS = {"12-20 上午 6 件": [("B1", T("09:51"), 6), ("B2", T("09:59"), 25), ("B3", T("10:17"), 6), ("B2'", T("10:33"), 3), ("B4", T("10:38"), 10), ("B5", T("10:56"), 12)],
        "今天这 3 件(一起说的)": [("B6", 0, 4), ("B7", 0, 3), ("B8", 0, 3)]}

def one_by_one(xs):                       # 一件验完才开始下一件
    t, out = 0, []
    for n, a, w in xs:
        close = max(t, a) + w; t = close + V; out.append((close, t, [n]))
    return out
def all_parallel(xs):                     # 一来就单开一份,各自验;同时在验的互相拖慢
    out = []
    for n, a, w in xs:
        close = a + w; busy = any(c < close < e for c, e, _ in out); out.append((close, close + V * (SLOW if busy else 1), [n]))
    return out
def one_line(xs):                         # 一条线:一直改;验证空着,而且说过的都改完了或最早改好的等了 CAP 分,就收成一批去验
    left = sorted(xs, key=lambda x: x[1]); hands = free = 0; done = []; out = []
    while left or done:
        said = [x for x in left if x[1] <= hands]
        if done and free <= hands and (not said or hands - done[0][0] >= CAP):
            free = hands + V; out.append((hands, free, [n for _, n in done])); done = []
        elif said:
            hands += said[0][2]; done.append((hands, said[0][0])); left.remove(said[0])
        else: hands = min([x[1] for x in left] + ([free] if done else []))
    return out
for title, xs in DAYS.items():
    at = {n: a for n, a, _ in xs}; avg = lambda f: sum(f(c, e) - at[n] for c, e, b in out for n in b) / len(at)
    print(f"\n{title}\n{'':26}给他看   能用上:他 2 分回 / 30 / 66 / 155   叫他几次   分法")
    for name, plan, early in (("一件一件排,验完再给他看", one_by_one, 0), ("一件一份全并行,验完再看", all_parallel, 0), ("一条线,验完再给他看", one_line, 0), ("一条线,先给他看、同时验", one_line, 1)):
        out = plan(xs); look = (lambda c, e: c + SHOW) if early else (lambda c, e: e)
        use = [avg(lambda c, e: max(look(c, e) + L, e)) for L in (2, 30, 66, 155)]
        print(f"{name:22}{avg(look):6.0f} 分   " + " / ".join(f"{u:4.0f}" for u in use) + f"      {len(out)}      " + " | ".join("+".join(b) for *_, b in out))
