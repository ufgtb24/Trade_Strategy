"""特征协议研究:特征定义、pattern 定义的文字里出现了哪些别的特征名或原子的字(子串粗算,只读)。

运行:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/names_in_definitions.py
"""
from path2_web import config
from path2_web.annotation.store import read_annotations


def main():
    s = read_annotations(config.load_config())["state"]
    names = {f["name"]: f["id"] for f in s["features"]}
    atoms = set()
    for c in s["charts"]:
        for rec in c.get("feedback", []) + c["samples"]:
            for ln in rec.get("lines", []):
                for e in ln["body"]:
                    if isinstance(e, dict):
                        atoms.add(e["atom"])
    vocab = sorted(set(names) | atoms, key=len, reverse=True)
    def hits(text):
        found, t = [], text
        for w in vocab:          # 长的先认,认到的挖掉,免得「放量」被「平台交界放量」里重复数
            if w in t:
                found.append(w + ("(特征)" if w in names else "(原子)"))
                t = t.replace(w, "\0")
        return found
    for f in s["features"]:
        d = f.get("definition") or ""
        body = "\n".join(ln for ln in d.splitlines() if not ln.strip().startswith(("出处", "会话加")))
        print(f"特征 {f['name']}: 定义正文里 {hits(body.replace(f['name'], ''))}")
    for p in s["patterns"]:
        print(f"pattern {p['name']}: 定义里 {hits(p.get('definition') or '')}")
    print("原子:", sorted(atoms))


if __name__ == "__main__":
    main()
