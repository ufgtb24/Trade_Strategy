"""critic:pairs.py 的 135 对里,同一段日子说的(会同时在手上的)单拿出来数。一次性,只读。python3 critic_sameday.py"""
import io, contextlib, collections
with contextlib.redirect_stdout(io.StringIO()):
    import pairs as P
DAY = {**dict.fromkeys(("B1","B3","B4","B5","B6"), "12-18(后台自动拆开修的)"), "B7": "12-19", **dict.fromkeys(("B8","B9","B10"), "12-21"),
       **dict.fromkeys(("B11","B12","B13"), "12-22 早"), **dict.fromkeys(("B14","B15"), "12-22 午"), **dict.fromkeys(("B16","B17","B18"), "12-23")}
f = P.R['只比文件(肯定的)']
for name, sel in (("全部", lambda a, b: True), ("不同段", lambda a, b: DAY[a] != DAY[b]), ("同一段", lambda a, b: DAY[a] == DAY[b]),
                  ("同一段,去掉 12-18", lambda a, b: DAY[a] == DAY[b] and "12-18" not in DAY[a])):
    ps = [p for p in P.tr if sel(*p)]; go = [p for p in ps if not f(*p)]; c = collections.Counter(P.tr[p] for p in ps)
    print(f"{name}: {len(ps)} 对,真撞 {c['撞']}、同文件但合得上 {c['同文件不撞']}、文件都不同 {c['不同文件']};照清单判成能并行 {len(go)},其中真撞 {[a+b for a, b in go if P.tr[a, b] == '撞']}")
