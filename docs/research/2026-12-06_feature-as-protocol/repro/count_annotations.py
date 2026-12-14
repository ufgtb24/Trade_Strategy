"""特征协议研究:只读盘点标注里「一样走势语义」出现的每一种地方。

读法只经 read_annotations;不写任何东西。输出到 stdout,另存 count_annotations.out.txt(由调用方重定向)。
运行:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/count_annotations.py
"""
from collections import Counter, defaultdict

from path2_web import config
from path2_web.annotation.store import read_annotations


def main():
    r = read_annotations(config.load_config())
    s = r["state"]
    feats = {f["id"]: f for f in s["features"]}
    name = lambda fid: feats[fid]["name"] if fid in feats else f"<缺:{fid}>"

    print("== 特征 ==")
    for f in s["features"]:
        d = f.get("definition")
        print(f"  {f['id']}  {f['name']}  定义={'有' if d else '无'}({len(d) if d else 0} 字)")
    print(f"  共 {len(feats)} 个")

    print("\n== pattern ==")
    for p in s["patterns"]:
        print(f"  {p['name']}  定义={'有' if p.get('definition') else '无'}  flags={p.get('flags')}")
        if p.get("definition"):
            print("    定义原文:", p["definition"].replace("\n", " / ")[:400])

    boxes = [(c["symbol"], b) for c in s["charts"] for b in c["boxes"]]
    samples = [(c["symbol"], x) for c in s["charts"] for x in c["samples"]]
    fbs = [(c["symbol"], x) for c in s["charts"] for x in c.get("feedback", [])]
    cuts = [(c["symbol"], x) for c in s["charts"] for x in c.get("annotated_cuts", [])]
    print(f"\n== 规模 ==  图 {len(s['charts'])}  框 {len(boxes)}  样本 {len(samples)}  反馈记录 {len(fbs)}  切法记录 {len(cuts)}")

    print("\n== 框 ==")
    by_feat = Counter(b["feature"] for _, b in boxes)
    for fid, n in by_feat.most_common():
        print(f"  框的 feature = {name(fid) if fid else 'null(未起名)'}: {n}")
    with_attrs = [(sym, b) for sym, b in boxes if b.get("attrs")]
    print(f"  带 attrs 的框: {len(with_attrs)} / {len(boxes)}")
    tf = Counter()
    per_attr = defaultdict(Counter)
    for _, b in with_attrs:
        for k, v in b["attrs"].items():
            tf[v] += 1
            per_attr[(b["feature"], k)][v] += 1
    print(f"  attrs 键值: true {tf[True]}  false {tf[False]}  (null 不存)")
    for (host, k), c in sorted(per_attr.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"    框特征 {name(host) if host else 'null'} 上判属性 {name(k)}: true {c[True]} false {c[False]}")
    # null 的实际量:同一特征的框用过的属性(界面会列出)里,这个框没判的
    used_attr_by_host = defaultdict(set)
    for _, b in boxes:
        for k in (b.get("attrs") or {}):
            used_attr_by_host[b["feature"]].add(k)
    null_n = Counter()
    for _, b in boxes:
        for k in used_attr_by_host[b["feature"]]:
            if k not in (b.get("attrs") or {}):
                null_n[(b["feature"], k)] += 1
    for (host, k), n in null_n.items():
        print(f"    框特征 {name(host) if host else 'null'} 上属性 {name(k)} 列出但未判(null): {n}")
    with_note = [(sym, b) for sym, b in boxes if b.get("note")]
    print(f"  带 note 的框: {len(with_note)}")
    for sym, b in with_note:
        print(f"    {sym} {b['start']}~{b['end']} [{name(b['feature']) if b['feature'] else 'null'}] note={b['note']!r}")
    print(f"  detach 的框: {sum(1 for _, b in boxes if b.get('detach'))}  attach 的框: {sum(1 for _, b in boxes if b.get('attach'))}")

    # 特征既当框的 feature 又当属性
    as_box = {b["feature"] for _, b in boxes if b["feature"]}
    as_attr = {k for _, b in boxes for k in (b.get("attrs") or {})}
    print(f"\n  既当框的特征又当属性: {[name(x) for x in as_box & as_attr]}")
    print(f"  只当属性: {[name(x) for x in as_attr - as_box]}  只当框: {[name(x) for x in as_box - as_attr]}")
    print(f"  两样都没用到的特征: {[name(x) for x in set(feats) - as_box - as_attr]}")

    # 框套框以 nesting_detail.py(参照实现 chart_parents)为准,这里不粗算

    print("\n== 样本 ==")
    sc = Counter((x["pattern"], x["judgment"]) for _, x in samples)
    for k, n in sc.items():
        print(f"  pattern={k[0]} judgment={k[1]}: {n}")
    with_lines = [x for _, x in samples if x.get("lines")]
    with_note_only = [x for _, x in samples if x.get("note") and not x.get("lines")]
    print(f"  带 lines 的样本: {len(with_lines)}  只有 note(旧写法): {len(with_note_only)}")
    members = Counter(len(x["members"]) for _, x in samples)
    print(f"  成员框数分布: {dict(sorted(members.items()))}")
    for sym, x in samples:
        if x.get("lines") or x.get("note"):
            body = x.get("note", "").replace("\n", " / ")
            atoms = [e["atom"] for ln in x.get("lines", []) for e in ln["body"] if isinstance(e, dict)]
            print(f"    {sym} {x['date']} {x['judgment']} note={body!r} atoms={atoms}")

    print("\n== 反馈与盲看标记 ==")
    src = Counter(x["source"] for _, x in fbs)
    print(f"  source: {dict(src)}")
    lines_rows = 0
    atom_rows = 0
    atom_count = Counter()
    head_nodes = Counter()
    stretch_rows = 0
    for _, x in fbs:
        for ln in x.get("lines", []):
            lines_rows += 1
            a = [e["atom"] for e in ln["body"] if isinstance(e, dict)]
            if a:
                atom_rows += 1
            for t in a:
                atom_count[t] += 1
            for nd in ln.get("nodes", []):
                head_nodes[nd["node"]] += 1
            if ln.get("stretch"):
                stretch_rows += 1
    print(f"  反馈里的行: {lines_rows}  含原子的行: {atom_rows}  声明现象时段的行: {stretch_rows}")
    print(f"  原子用量: {dict(atom_count)}")
    print(f"  行首 node: {dict(head_nodes)}")
    print(f"  旧写法(无 lines)反馈: {sum(1 for _, x in fbs if not x.get('lines'))}")

    # 原话里按名字一字不差认出的特征(同 find_names 的规则,这里只粗算子串)
    print("\n== 原话里出现特征名(子串粗算,长名优先不处理) ==")
    texts = []
    for sym, x in fbs:
        for ln in x.get("lines", []):
            texts.append(("feedback", "".join(e if isinstance(e, str) else e["atom"] for e in ln["body"])))
    for sym, x in samples:
        for ln in x.get("lines", []):
            texts.append(("sample", "".join(e if isinstance(e, str) else e["atom"] for e in ln["body"])))
    for fid, f in feats.items():
        n_fb = sum(1 for k, t in texts if k == "feedback" and f["name"] in t)
        n_s = sum(1 for k, t in texts if k == "sample" and f["name"] in t)
        print(f"  {f['name']}: 反馈行 {n_fb}  样本行 {n_s}")

    print("\n== 原子与特征名重名 ==")
    names = {f["name"] for f in feats.values()}
    print(f"  {[a for a in atom_count if a in names]}")


if __name__ == "__main__":
    main()
