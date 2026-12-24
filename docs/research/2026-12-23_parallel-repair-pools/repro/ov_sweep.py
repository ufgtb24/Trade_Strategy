"""派一个代理多花几分钟,结论到哪翻;另算「别的批合了不用整套重测(只补 1 分钟全量)」。一次性。"""
import policy_sim2 as P
N = {"一条线": "一条线(现行规矩)", "按需派": "窗口自己改,手上有活才派代理", "几个窗口": "几个窗口,各管一堆", "各测各合": "一个窗口并行,各自测各自合"}
def row(**kw): t = P.table(**kw); return {k: (round(t[v]["看"], 1), round(t[v]["用"], 1)) for k, v in N.items()}
for lab, kw in [("真实节奏", {}), ("每件查改 20 分钟", dict(K=2.5)), ("攒着一起说", dict(GAP=0)), ("来得密一倍", dict(GAP=.5))]:
    base = row(**kw)["一条线"]; print(f"\n{lab}: 一条线 能看 {base[0]} 能用 {base[1]}")
    for ov in (0, 1, 2, 3, 5, 8, 12): r = row(OV=ov, **kw)["按需派"]; print(f"   派一个多花 {ov:2} 分: 能看 {r[0]:5} ({r[0]-base[0]:+.1f})  能用 {r[1]:5} ({r[1]-base[1]:+.1f})")
for rule, lab0 in (("strict", "现在:内容变了就整套重测"), ("hit", "放宽,照每件真动到的文件"), ("best", "放宽,往好里算:只补 1 分钟全量")):
    print("\n" + lab0)
    for lab, kw in [("真实节奏", {}), ("每件查改 20 分钟", dict(K=2.5)), ("攒着一起说", dict(GAP=0))]: print("  ", lab, row(rule=rule, **kw))
