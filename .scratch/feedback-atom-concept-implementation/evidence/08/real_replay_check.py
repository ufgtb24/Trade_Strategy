"""一次性只读核对:用改之前(cf0cda1)和改之后的 store 各重放一遍真标注(经 read_annotations,只读),
比 state / conflicts / unsynced / violations / revs / next_seq。用法:python3 -I <本文件> <worktree 根目录> <旧 store.py>"""
import hashlib, importlib.util, json, sys
root, base_path = sys.argv[1], sys.argv[2]
sys.path.insert(0, root)
from path2_web.config import load_config  # noqa: E402
from path2_web.annotation import store as new  # noqa: E402
spec = importlib.util.spec_from_file_location("store_base", base_path)
old = importlib.util.module_from_spec(spec); sys.modules["store_base"] = old; spec.loader.exec_module(old)
cfg = load_config()
a, b = old.read_annotations(cfg), new.read_annotations(cfg)
h = lambda x: hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:16]
for k in ("state", "conflicts", "unsynced", "violations", "next_seq", "ignored_files", "machines", "merges"):
    same = json.dumps(a[k], ensure_ascii=False) == json.dumps(b[k], ensure_ascii=False)
    print(f"{k}: {'逐键相同' if same else '不同!'} {h(a[k])} {h(b[k])}")
print("revs 新增的桶:", sorted(set(b["revs"]) - set(a["revs"])), "新桶内容:", b["revs"].get("annotated_cut"))
print("revs 旧桶:", "逐键相同" if all(a["revs"][k] == b["revs"][k] for k in a["revs"]) else "不同!")
st = b["state"]
print("charts", len(st["charts"]), "feedback", sum(len(c.get("feedback", [])) for c in st["charts"]),
      "samples", sum(len(c["samples"]) for c in st["charts"]), "boxes", sum(len(c["boxes"]) for c in st["charts"]),
      "带 annotated_cuts 键的图", sum("annotated_cuts" in c for c in st["charts"]),
      "带 lines 的记录", sum("lines" in x for c in st["charts"] for x in [*c.get("feedback", []), *c["samples"]]))
print("批次数", sum(m["through"] for m in b["machines"].values()), b["machines"])
