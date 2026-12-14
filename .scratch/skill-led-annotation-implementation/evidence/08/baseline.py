"""留底：用改前代码读真账本拷贝与旧 4 轮 mapping-before.yaml，存下各块的值与每行的解析；账本拷贝上跑反馈状态。
用法：cd <worktree> && uv run python <本文件> <输出目录>"""
import dataclasses
import json
import sys
from pathlib import Path

import yaml

S = Path(__file__).parent
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

try:
    from path2_web.annotation import ledger_legacy as L  # noqa: E402  (改后:旧格式的识别在这里)
except ImportError:
    from path2_web.annotation import ledger as L  # noqa: E402


def dc(x):
    if dataclasses.is_dataclass(x):
        return {k: dc(v) for k, v in dataclasses.asdict(x).items()}
    if isinstance(x, (list, tuple)):
        return [dc(v) for v in x]
    return x


def norm(v):
    return json.loads(json.dumps(v, default=str))


for f in sorted((S / "inputs").glob("*.yaml")):
    raw = yaml.safe_load(f.read_text(encoding="utf-8"))
    sess = raw.get("session") or {}
    rows = []
    for i, r in enumerate(sess.get("conditions") or []):
        st = r.get("state")
        rows.append({"i": i, "where": r.get("where"), "from": r.get("from"), "head": L.head_of(st),
                     "decisions": dc(L.decisions(st)), "cites": dc(L.cites(st)), "readings": dc(L.readings(st)),
                     "reads": dc(L.reads(st)), "renames": dc(L.renames_in(st)), "cut_refs": dc(L.cut_refs(st)),
                     "feature_sources": dc(L.feature_sources(st)), "std": dc(L.standardizations_in(st)),
                     "sentences": L._split_sentences(st)})
    out = {"snapshot": norm(sess.get("snapshot")), "tags": norm(sess.get("tags")),
           "verdicts": norm(sess.get("verdicts")), "rows": rows, "renames": L.renames(sess)}
    (OUT / (f.stem + ".json")).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    print(f.name, len(rows), "rows")

if len(sys.argv) > 2 and sys.argv[2] == "--status":
    from fastapi.testclient import TestClient
    from path2_web.app import create_app
    from path2_web.config import load_config
    cfg = load_config()
    cfg = {**cfg, "annotation_dir": str(S / "annotations-copy"), "machine": "pc"}
    c = TestClient(create_app(config_override=cfg, outputs_root=str(S / "outputs")))
    r = c.get("/feedback/status", params={"pattern": "new_step"})
    (OUT / "feedback-status.json").write_text(json.dumps(r.json(), ensure_ascii=False, indent=1))
    m = c.get("/mappings").json()
    (OUT / "mappings.json").write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print("status", r.status_code, len(r.json().get("items", [])))
