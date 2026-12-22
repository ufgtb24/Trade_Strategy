"""「一条线」的走法拿真事算一遍:一件接一件改;同时只有一批在测;测的位子空着、已经说过的都改完,才收成一批去测。报分成几批、各几时改好,换几种快慢看稳不稳。
同一个简化模型的口径见 walk_table.py。"""
import itertools
import walk_table as W
from walk_table import P, T, H, CHANGE
def line(items, speed, test, look=4.5):
    """测的位子空着、而且已经说过的都改完了,就把改完的收成一批去测;不然接着改下一件。"""
    todo = sorted(items, key=lambda k: T(P.C[k][1])); t = free = 0; done = []; out = []
    while todo or done:
        said = [k for k in todo if T(P.C[k][1]) <= t]
        if said:
            k = said[0]; todo.remove(k); t += look + CHANGE.get(k, 6) * speed; done.append(k)
        elif done and (free <= t):
            free = t + test; out.append((done, free)); done = []
        else:                                   # 等:测完空出来,或又说了一件
            t = min([T(P.C[k][1]) for k in todo] + ([free] if done else []))
    return out
for name, items in (("12-20 上午", ["B1", "B2", "B3", "B2'", "B4", "B5"]), ("12-20 夜里", ["B6", "B7", "B8"]), ("12-18 上午", ["A1", "A2", "A3", "A4"]), ("今天三件", None)):
    if items is None:
        items = ["B6", "B7", "B8"]
        for k in items: P.C[k] = (P.C[k][0], "12-21 22:06", P.C[k][2])
    print("##", name); seen = {}
    for sp, test in itertools.product((0.5, 1, 2), (20, 36, 45)):
        r = line(items, sp, test); seen.setdefault(" | ".join("+".join(b) for b, _ in r), []).append((sp, test))
        if (sp, test) == (1, 36): print("  照真事:", "；".join(f"{'+'.join(b)} 改好 {H(e)}" for b, e in r))
    for k, v in seen.items(): print(f"  {len(v)}/9  {k}")
