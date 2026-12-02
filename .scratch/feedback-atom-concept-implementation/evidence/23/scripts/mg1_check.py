"""票 23 写后核对(MG-1 前四样),只读:用 store.batch_changes 取这一批写之前、之后的值,对照用户认过的表。"""
import json, sys
from path2_web.config import load_config
from path2_web.annotation.store import batch_changes, read_annotations

batch, table_path = sys.argv[1], sys.argv[2]
cfg = load_config()
table = json.load(open(table_path, encoding="utf-8"))
recs = {r["id"]: r for r in table["records"]}
got = batch_changes(cfg, batch)
ops = {op["id"]: op for op in got["ops"]}
out, bad = [], []
def check(name, ok, detail=""):
    (out if ok else bad).append(f"{'过' if ok else '没过'}  {name}{('：' + detail) if detail else ''}")

check("这一批恰好是表里的记录", sorted(ops) == sorted(recs), f"{len(ops)} 条")
# 1. 原话逐字(D36 那几处按表)
for rid, op in ops.items():
    b, a, r = op["before"], op["after"], recs[rid]
    lines = b["note"].split("\n")
    for x in r.get("rewrite", []):
        lines[x["line"] - 1] = lines[x["line"] - 1].replace(x["from"], x["to"], 1)
    joined = ["".join(e if isinstance(e, str) else e["atom"] for e in l["body"]) for l in a["lines"]]
    check(f"{rid} 原话逐字（改字处按表）", joined == lines and a["note"] == "\n".join(lines))
    if not r.get("rewrite"):
        check(f"{rid} 没改字的原话与换之前完全相同", a["note"] == b["note"])
# 2. 原来点的 node 都还在行首(用户说不挂的除外)
for rid, op in ops.items():
    b, a, r = op["before"], op["after"], recs[rid]
    hung = {blk["node"] for l in a["lines"] for blk in l.get("nodes", [])}
    old = set(b.get("nodes") or []) if op["kind"] == "feedback" else set()
    miss = old - hung - set(r.get("keep_off", []))
    check(f"{rid} 原来点的 node 都在行首", not miss, f"原来 {sorted(old)}，挂上 {sorted(hung)}，你说不挂 {r.get('keep_off', [])}")
# 3. 共享同一个旧 issue 的各处仍共享同一行
groups = {}
for rid, op in ops.items():
    if op["before"].get("issue"):
        groups.setdefault(op["before"]["issue"], []).append(rid)
for iss, ids in sorted(groups.items()):
    bodies = {json.dumps([l["body"] for l in ops[i]["after"]["lines"]], ensure_ascii=False) for i in ids}
    marks = {json.dumps([l.get("issue") for l in ops[i]["after"]["lines"]]) for i in ids}
    check(f"旧 issue {iss}（{'、'.join(ids)}）仍共享同一行", len(bodies) == 1 and len(marks) == 1 and None not in json.loads(next(iter(marks))),
          f"行上共享标识 {next(iter(marks))}")
    check(f"旧 issue {iss} 的各处都不再带顶层 issue", all("issue" not in ops[i]["after"] for i in ids))
# 4. 会话加或减了 node 的每一行都在用户过目的表里单列过(带 why)
for rid, op in ops.items():
    b, a, r = op["before"], op["after"], recs[rid]
    old = set(b.get("nodes") or []) if op["kind"] == "feedback" else set()
    for k, (l, tl) in enumerate(zip(a["lines"], r["lines"]), 1):
        mine = {blk["node"] for blk in l.get("nodes", [])}
        if mine != old:
            check(f"{rid} 第 {k} 行行首与原来不同（{sorted(old)} → {sorted(mine)}），表里单列过", bool(tl.get("why")))
# 其余键逐键不变
for rid, op in ops.items():
    b, a = op["before"], op["after"]
    diff = sorted(k for k in set(b) | set(a) if k not in {"lines", "note", "nodes", "issue"} and b.get(k) != a.get(k))
    check(f"{rid} 其余键逐键不变", not diff, ",".join(diff))
# 重放出的现值就是这一批写的值,没有新冲突
read = read_annotations(cfg)
now = {}
for c in read["state"]["charts"]:
    for o in c["samples"] + c.get("feedback", []):
        now[o["id"]] = {**o, "symbol": c["symbol"]}
check("重放出的现值等于这一批写的值", all(now.get(rid) == op["after"] for rid, op in ops.items()))
check("没有冲突、没有没同步的", not read["conflicts"] and not read["unsynced"])
print(f"批次 {batch}（机器 {got['machine']}，第 {got['seq']} 批）")
print("\n".join(out + bad))
print(f"\n合计：{len(out)} 项过，{len(bad)} 项没过")
json.dump({"batch": batch, "machine": got["machine"], "seq": got["seq"], "ops": got["ops"]},
          open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.exit(1 if bad else 0)
