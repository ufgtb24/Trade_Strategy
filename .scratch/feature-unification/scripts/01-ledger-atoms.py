"""票 01 第 4 项:各 app 账本(mapping.yaml 会话段)里「出自原子」「引特征条目」和组名里 atom: 的条数,
以及标注里现在有哪些原子、特征(只经 read_annotations 读;只读,不写任何文件)。
在仓库根目录运行: uv run python .scratch/feature-unification/scripts/01-ledger-atoms.py
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import yaml

from path2_web import config
from path2_web.annotation import heads
from path2_web.annotation.ledger import ATOM_MARK, CITE_MARK, atom_sources, cites, decisions
from path2_web.annotation.store import read_annotations

ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    files = sorted(ROOT.glob("path2_apps/*/mapping.yaml"))
    print(f"mapping.yaml 共 {len(files)} 份: {[str(f.relative_to(ROOT)) for f in files]}")
    for f in files:
        text = f.read_text(encoding="utf-8")
        raw = yaml.safe_load(text)
        session = raw.get("session") or {}
        rows = session.get("conditions") or []
        print(f"\n== {f.relative_to(ROOT)}")
        print(f"pattern={raw.get('pattern')!r} features={raw.get('features')!r}")
        print(f"session 的键: {sorted(session)}")
        print(f"conditions 行数: {len(rows)}")
        n_atom = n_cite = 0
        for i, r in enumerate(rows, 1):
            st = r.get("state")
            a, c = atom_sources(st), cites(st)
            n_atom += len(a)
            n_cite += len(c)
            for x in a:
                print(f"  第 {i} 行 where={r.get('where')!r} 出自原子: {x}")
            for x in c:
                print(f"  第 {i} 行 where={r.get('where')!r} 引特征条目: fid={x.fid} name={x.name!r} part={x.part!r} use={x.use} by={x.by}")
            kinds = Counter(getattr(d, "kind", None) for d in decisions(st)) if isinstance(st, str) else {}
            if kinds:
                print(f"  第 {i} 行 where={r.get('where')!r} from={r.get('from')} decisions 种类: {dict(kinds)}")
        print(f"用账本自己的识别函数数: 出自原子 {n_atom} 句, 引特征条目 {n_cite} 句")
        print(f"原始字面计数(全文件): '{ATOM_MARK}' {text.count(ATOM_MARK)} 次, '{CITE_MARK}' {text.count(CITE_MARK)} 次, "
              f"'atom:' {text.count('atom:')} 次, 'atom-group:' {text.count('atom-group:')} 次, "
              f"'原子' {text.count('原子')} 次, 'w-' 编号 {sorted(set(re.findall(r'w-[a-z]+-[0-9]+', text)))}")
        other = {k: v for k, v in session.items() if k != "conditions"}
        blob = repr(other)
        print(f"会话段 conditions 之外的键里: 'atom' {blob.count('atom')} 次, '原子' {blob.count('原子')} 次, "
              f"'w-' 编号 {sorted(set(re.findall(r'w-[a-z]+-[0-9]+', blob)))}")

    state = read_annotations(config.load_config())["state"]
    print("\n== 标注现在的状态(read_annotations)")
    print("特征:")
    boxes = [b for c in state["charts"] for b in c["boxes"]]
    for ft in state["features"]:
        as_f = sum(b["feature"] == ft["id"] for b in boxes)
        as_a = sum(ft["id"] in (b.get("attrs") or {}) for b in boxes)
        d = ft.get("definition") or ""
        print(f"  {ft['id']} {ft['name']!r} 定义 {len(d)} 字; 当特征的框 {as_f} 个, 当属性的框 {as_a} 个")
    print("pattern 的 flags:", [(p["name"], p.get("flags")) for p in state["patterns"]])
    atoms: Counter = Counter()
    where: dict = {}
    n_lines = Counter()
    for c in state["charts"]:
        for kind, recs in (("feedback", c.get("feedback") or []), ("sample", c.get("samples") or [])):
            for r in recs:
                tag = kind if kind == "sample" else ("feedback:picked" if r["source"] == "picked" else "feedback:blind")
                for k, line in enumerate(r.get("lines") or (), 1):
                    n_lines[tag] += 1
                    got = heads.line_atoms(line)
                    if got:
                        n_lines[tag + " 含原子"] += 1
                    for a in got:
                        atoms[a] += 1
                        where.setdefault(a, Counter())[(r.get("pattern"), tag)] += 1
    print("带 lines 的行数:", dict(n_lines))
    print(f"原子(按字去重) {len(atoms)} 个:")
    names = {f["name"] for f in state["features"]}
    for a, n in atoms.most_common():
        print(f"  {a!r}: 出现 {n} 次; 分布 {dict(where[a])}; 与某个特征名一字不差: {a in names}")
    print("旧写法(不带 lines)的 picked 反馈:",
          sum(1 for c in state["charts"] for r in c.get("feedback") or [] if r["source"] == "picked" and not r.get("lines")))


if __name__ == "__main__":
    main()


def literal_mentions() -> None:
    """补充:原子的字、特征名在各 mapping.yaml 里作为普通字面出现的次数(不是固定句),以及升级题里写的组名。"""
    state = read_annotations(config.load_config())["state"]
    atoms = sorted({a for c in state["charts"] for key in ("feedback", "samples") for r in c.get(key) or []
                    for line in r.get("lines") or () for a in heads.line_atoms(line)})
    names = [f["name"] for f in state["features"]]
    for f in sorted(ROOT.glob("path2_apps/*/mapping.yaml")):
        text = f.read_text(encoding="utf-8")
        raw = yaml.safe_load(text)
        rows = (raw.get("session") or {}).get("conditions") or []
        print(f"\n== {f.relative_to(ROOT)} 字面出现次数(全文件 / 其中在会话段 conditions 的 state 里)")
        states = "\n".join(r.get("state") or "" for r in rows)
        for a in atoms:
            print(f"  原子 {a!r}: {text.count(a)} / {states.count(a)}")
        for n in names:
            print(f"  特征名 {n!r}: {text.count(n)} / {states.count(n)}")
        print("  升级题里写的组名:", re.findall(r"升级题（([^）]*)）", states))
        print("  会话段 tags:", (raw.get("session") or {}).get("tags"))
        print("  会话段 verdicts 的键:", sorted((raw.get("session") or {}).get("verdicts") or {}))


if __name__ == "__main__":
    literal_mentions()
