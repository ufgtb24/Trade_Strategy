"""拿真事走一遍第 1 稿第 2 节那张表:分成几批、叫他几次、隔多久;再把测试时长、他多久回话换几种,看同样几件的分法变不变。
模型(简化):一个窗口,手上几件一起查清再一件一件改;没有新来的就收口开始测,测的时候可以接新的;测完等他 R 分钟回「好」就合。
规则文字算同一个文件(表第 2 行)。时间都是分钟。只读,不碰正式代码。"""
import datetime as dt, io, contextlib, itertools, sys
with contextlib.redirect_stdout(io.StringIO()):
    import bug_pairs as P
def T(s): return (dt.datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M") - dt.datetime(2026, 12, 18)).total_seconds() / 60
def H(m): return (dt.datetime(2026, 12, 18) + dt.timedelta(minutes=m)).strftime("%H:%M")
RULE = lambda f: "annotation-round/" in f and f.endswith(".md")
PAGE = lambda f: f.startswith("path2_web_ui/") or f == ".test-suite-e2e"
def files(k):
    fs = {f.lstrip("*") for f in P.F[k][0]} - {".test-suite-e2e"}
    return {"规则" if RULE(f) else f for f in fs}, all(PAGE(f) for f in fs)
CHANGE, SMALL = {"B2": 20}, [6]
SPEED = [1]
def walk(items, rounds, look, test, reply):
    """一次把手上已经说了的都查清(第一件 look 分,每多一件加 1),照表分批,逐件改;改完又来了新的就再查一次,没有才收口开始测。
    接在别人后面的:在那批上面接着改、接着测,只有合要等那批。返回每批的几件、改好、合、接在谁后面、等不等交还。"""
    todo = sorted(items, key=lambda k: T(P.C[k][1])); batches = []; t = 0
    while todo or any(b["closed"] is None for b in batches):
        now = [k for k in todo if T(P.C[k][1]) <= t]
        if not now:
            opened = [b for b in batches if b["closed"] is None]
            if opened:                                   # 手上没有新的:收口,开始测
                for b in sorted(opened, key=lambda b: any(x['closed'] is None for x in b['after'])):
                    b["closed"] = t; b["ready"] = t + test; done = max([b["ready"] + reply] + [x.get("merged", 0) for x in b["after"]])
                    b["merged"] = max([done] + [z for a, z in rounds if b["held"] and a <= t < z])
                continue
            t = T(P.C[todo[0]][1]); continue
        todo = [k for k in todo if k not in now]
        t += look + len(now) - 1
        for k in now:
            fs, page = files(k)
            live = [b for b in batches if b["closed"] is None or b["merged"] > t]
            hit = [b for b in live if b["files"] & fs]
            held = not page and any(a <= t < z for a, z in rounds)
            opened = [b for b in hit if b["closed"] is None]
            if opened: b = opened[0]                      # 第 2 行:同文件、还没开始测 → 并进去
            elif hit: b = None                            # 第 2 行:已经在测 → 接在后面
            elif held: b = next((x for x in live if x["closed"] is None and x["held"]), None)      # 第 4 行
            else: b = next((x for x in live if x["closed"] is None and not x["held"]), None)       # 第 5 行
            if b is None:
                b = dict(items=[], files=set(), after=[], held=False, closed=None); batches.append(b)
            b["after"] += [x for x in hit if x is not b and x not in b["after"]]
            b["items"].append(k); b["files"] |= fs; b["held"] |= held
            t += CHANGE.get(k, SMALL[0]) * SPEED[0]
    return batches
def show(name, items, rounds):
    print(f"\n## {name}")
    seen = {}
    for sp, test, reply in itertools.product((0.5, 1, 2), (20, 36, 45), (5, 30, 160)):
        SPEED[0] = sp
        bs = walk(items, rounds, 4.5, test, reply)
        key = " | ".join("+".join(b["items"]) for b in bs)
        seen.setdefault(key, []).append((sp, test, reply))
        if (sp, test, reply) == (1, 36, 30):
            print("改的快慢照真事、测 36 分、他 30 分后回话:")
            for b in bs: print(f"   {'+'.join(b['items']):20} 改好 {H(b['ready'])} 合 {H(b['merged'])}" + (f"  接在 {'、'.join('+'.join(x['items']) for x in b['after'])} 后面" if b["after"] else "") + ("  等交还" if b["held"] else ""))
    print(f"27 种时长组合(改的快慢 0.5/1/2 倍、测 20/36/45、他回话 5/30/160),分出 {len(seen)} 种分法:")
    for k, v in seen.items(): print(f"   {len(v):2} 种  {k}")
if __name__ == "__main__":
    show("12-20 上午扎堆(没有开着的轮)", ["B1", "B2", "B3", "B2'", "B4", "B5"], [])
    show("12-20 夜里到 12-21(没有开着的轮)", ["B6", "B7", "B8"], [])
    show("12-18 上午(10:24～11:42 开着一轮)", ["A1", "A2", "A3", "A4"], [(T("12-18 10:24"), T("12-18 11:42"))])
    for order, what in ((["B6", "B7", "B8"], "先查 B6"), (["B8", "B6", "B7"], "先查 B8"), (["B8", "B7", "B6"], "先查 B8、再查 B7")):
        for k in order: P.C[k] = (P.C[k][0], "12-21 22:06", P.C[k][2])
        if what == "先查 B6": show("今天这三件,一起给它,没有开着的轮", order, [])
        show(f"今天这三件,假如开着一轮,{what}", order, [(T("12-21 21:00"), T("12-22 01:00"))])
