"""一次性:列出回放要用的真实标注(只经 read_annotations 读,只读,不写任何文件)。

    uv run python docs/research/2026-11-20_line-head-node-period/repro/round-side/dump_cases.py

输出:new_step 的几条反馈(note、nodes、reference)、特征「底部平稳」等的框与收它的样本。
"""
import json
import yaml
from path2_web.annotation.store import read_annotations

FIDS = {"f-pc-107", "f-pc-108", "f-pc-109", "f-pc-110", "f-pc-111", "f-pc-112", "f-pc-113", "f-pc-90", "f-pc-92",
        "f-pc-95", "f-pc-93"}


def main():
    cfg = yaml.safe_load(open("configs/path2_web.yaml"))
    st = read_annotations(cfg)["state"]
    feats = {f["id"]: f for f in st.get("features", [])} if isinstance(st.get("features"), list) else st.get("features", {})
    print("features:", {k: (v.get("name") if isinstance(v, dict) else v) for k, v in (feats.items() if isinstance(feats, dict) else [])})
    for ch in st.get("charts", []):
        sym = ch.get("symbol")
        for f in ch.get("feedback", []) or []:
            if f.get("id") in FIDS:
                print(f"\n[{sym}] {f['id']} {f['target']} {f['start']}~{f['end']} nodes={f.get('nodes')} "
                      f"ref={json.dumps(f.get('reference'), ensure_ascii=False)}")
                print("  note:", (f.get("note") or "").replace("\n", " / "))
        for b in ch.get("boxes", []) or []:
            if b.get("feature") in ("w-pc-8", "w-pc-40", "w-pc-88"):
                print(f"[{sym}] box {b.get('id')} feature={b.get('feature')} {b.get('start')}~{b.get('end')} "
                      f"attrs={b.get('attrs')} note={b.get('note')}")
        for s in ch.get("samples", []) or []:
            if s.get("pattern") == "new_step" and s.get("members"):
                mem = s.get("members")
                print(f"[{sym}] sample {s.get('id')} {s.get('date')} {s.get('judgment')} members={mem}")


if __name__ == "__main__":
    main()
