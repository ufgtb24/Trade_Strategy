"""defender 一次性：经 read_annotations(as_of) 重放，找 new_step 定义里「新平台缩量」那句和 f-pc-92 各自从哪一批起出现。只读。"""
from path2_web.annotation.store import read_annotations
from path2_web.config import load_config
cfg = load_config()
full = read_annotations(cfg)
top = full["machines"]["pc"]["through"]
def at(n):
    st = read_annotations(cfg, as_of={"pc": n})["state"]
    d = next((p.get("definition") or "" for p in st["patterns"] if p["name"] == "new_step"), "")
    fb = None
    for c in st["charts"]:
        for f in c.get("feedback", []):
            if f["id"] == "f-pc-92":
                fb = f
    return ("成交量缩小" in d), fb
def first(pred):
    lo, hi = 0, top
    while lo < hi:
        mid = (lo + hi) // 2
        if pred(mid): hi = mid
        else: lo = mid + 1
    return lo
n_def = first(lambda n: at(n)[0])
n_fb = first(lambda n: at(n)[1] is not None)
print("top", top, "定义句首次出现于批次", n_def, "f-pc-92 首次出现于批次", n_fb)
print("f-pc-92 首次出现时:", at(n_fb)[1])
# f-pc-92 的 note 有没有改过
seen = set()
for n in range(n_fb, top + 1, 5):
    fb = at(n)[1]
    if fb: seen.add((fb.get("note"), tuple(fb.get("nodes") or ()), fb.get("issue")))
print("note/nodes/issue 出现过的取值:", seen)
