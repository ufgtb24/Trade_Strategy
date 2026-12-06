"""票 01 的事实核对:照现在的规则(feature_checks.named_features / find_names),各 pattern 的原话里哪些特征被按名字认出,
其中多少处的名字落在某个原子的字里面。只读;标注只经 read_annotations 读。
在仓库根目录运行: uv run python .scratch/feature-unification/scripts/01-named-now.py
"""
from path2_web import config
from path2_web.annotation import heads
from path2_web.annotation.feature_checks import find_names, name_index, named_features
from path2_web.annotation.store import read_annotations

state = read_annotations(config.load_config())["state"]
index = name_index(state["features"])
for p in state["patterns"]:
    print(f"== pattern {p['name']}: named_features")
    for n in named_features(state, p["name"]):
        ids = [w for w, _ in n.places]
        print(f"  {n.fid} {n.name!r}: {len(n.places)} 处命中, 涉及 {len(set(ids))} 条记录或 pattern 定义")

print("== 原子的字里含特征名的(find_names 作用在原子的字上)")
atoms = sorted({a for c in state["charts"] for key in ("feedback", "samples") for r in c.get(key) or []
                for line in r.get("lines") or () for a in heads.line_atoms(line)})
for a in atoms:
    hit = [(name, sorted(fids)) for name, fids in find_names(a, index)]
    print(f"  {a!r}: {hit or '无'}")

print("== 带 lines 的行里, 特征名命中落在原子里面 / 原子外面的次数")
inside = outside = 0
for c in state["charts"]:
    for key in ("feedback", "samples"):
        for r in c.get(key) or []:
            for line in r.get("lines") or ():
                for e in line["body"]:
                    n = len(find_names(e if isinstance(e, str) else e["atom"], index))
                    if isinstance(e, str):
                        outside += n
                    else:
                        inside += n
print(f"  原子里面 {inside} 次, 原子外面(普通字串) {outside} 次  (逐段找;跨段的名字不计)")
print("== 同名特征:", {k: sorted(v) for k, v in index.items() if len(v) > 1} or "无")
