"""一次性：每条反馈第一次出现、最后一次改动的批次与时间（时间取自 read_annotations 的 revs 引用里的批次文件名）。只读。"""
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

cfg = load_config()
full = read_annotations(cfg)
n_max = full["machines"]["pc"]["through"]
first = {}
for n in range(150, n_max + 1):
    r = read_annotations(cfg, as_of={"pc": n})
    for fid, ref in r["revs"]["feedback"].items():
        first.setdefault(fid, (n, ref))
last = full["revs"]["feedback"]
for fid in sorted(first, key=lambda s: int(s.split("-")[-1])):
    print(fid, "first seq", first[fid][0], first[fid][1].split("#")[0], "| last", last[fid].split("#")[0])
