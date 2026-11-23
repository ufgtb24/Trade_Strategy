"""D25:有行首或切法记录的股票另存各 node 的事件,round 文件会变多大。真标注里还没有 lines、切法记录,量上限:
当前 new_step 有标注的全部股票都按 nodes=True 跑。只读标注、只跑 app,不写任何项目文件。"""
import json, sys, time
from pathlib import Path
from path2_web.annotation import revision
from path2_web.annotation.store import read_annotations
from path2_web.config import load_config

cfg = load_config()
m, mod = revision._find_mapping("new_step", revision._registry())
state = read_annotations(cfg)["state"]
samples, feedback = revision._pattern_objects(state, "new_step")
syms = revision._symbols(samples, feedback)
rnd = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
t0 = time.time()
plain, _ = revision._run_all(mod, cfg, syms, m["reference"])
t1 = time.time()
full, miss = revision._run_all(mod, cfg, syms, m["reference"], set(syms))
t2 = time.time()
def size(b): return len(json.dumps({s: x.to_dict() for s, x in b.items()}, ensure_ascii=False, indent=1))
base = len(json.dumps({**rnd, "buys": {}}, ensure_ascii=False, indent=1))
print(f"stocks {len(syms)} (missing {len(miss)}); run plain {t1-t0:.1f}s, with nodes {t2-t1:.1f}s")
print(f"round file today {Path(sys.argv[1]).stat().st_size} bytes")
print(f"buys plain {size(plain)} bytes; buys with nodes for all {size(full)} bytes; rest of file {base} bytes")
per = {s: len(json.dumps(full[s].to_dict(), indent=1)) - len(json.dumps(plain[s].to_dict(), indent=1)) for s in full}
print("extra per stock: max", max(per.values()), "median", sorted(per.values())[len(per)//2], "min", min(per.values()))
print("node_names", full[next(iter(full))].node_names)
comp = lambda b: len(json.dumps({s: x.to_dict() for s, x in b.items()}, ensure_ascii=False, separators=(",", ":")))
print(f"compact: plain {comp(plain)} bytes, with nodes {comp(full)} bytes")
x = full[next(iter(full))]
print({k: len(v) for k, v in x.node_spans.items()}, "dates", len(x.dates), "hits", len(x.hits))
