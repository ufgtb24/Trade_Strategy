"""特征协议研究(Q3 的代理量):特征名、特征定义正文(不含出处、会话加)、原子的字里带 new_step 部位词的有几个。只读。

部位词取 new_step 的 node 在用户话里的叫法:阶跃、新平台、旧平台、平台(含前几个)、交界。
运行:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/pattern_words.py
"""
from path2_web import config
from path2_web.annotation.store import read_annotations

WORDS = ("阶跃", "新平台", "旧平台", "平台", "交界")


def words_in(t):
    return [w for w in WORDS if w in t]


def main():
    s = read_annotations(config.load_config())["state"]
    print("特征(名字 / 定义正文):")
    n_name = n_def = 0
    for f in s["features"]:
        d = "\n".join(l for l in (f.get("definition") or "").splitlines()
                      if not l.strip().startswith(("出处", "会话加")))
        a, b = words_in(f["name"]), words_in(d)
        n_name += bool(a)
        n_def += bool(b)
        print(f"  {f['name']}: 名字 {a}  定义 {b}")
    atoms = sorted({e["atom"] for c in s["charts"] for r in c.get("feedback", []) + c["samples"]
                    for l in r.get("lines", []) for e in l["body"] if isinstance(e, dict)})
    n_atom = 0
    print("原子:")
    for t in atoms:
        a = words_in(t)
        n_atom += bool(a)
        print(f"  {t}: {a}")
    print(f"合计:特征名带部位词 {n_name}/{len(s['features'])},特征定义正文带 {n_def}/{len(s['features'])},"
          f"原子带 {n_atom}/{len(atoms)}")


if __name__ == "__main__":
    main()
