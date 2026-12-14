"""07 票：只读。按 4 个 round 文件里 snapshot.seen 截出定格当时的标注（store.read_annotations 的 as_of），
只报行情指纹相关的两项：各批记下的训练段副本指纹（fingerprint.recorded）、和本机现在的副本一不一致（consistent），
外加本机现在的指纹（fingerprint.local）。不打印任何标注内容。

用法（仓库根）：uv run python .scratch/skill-led-annotation/scripts/07-round-data-fingerprint.py
"""
import json
from pathlib import Path

from path2_web.annotation.store import read_annotations
from path2_web.config import load_config

ROUNDS = ["2026-11-16-1", "2026-11-16-2", "2026-11-19-1", "2026-12-11-1"]
cfg = load_config()
for r in ROUNDS:
    d = json.loads(Path(f"outputs/annotation_rounds/new_step/{r}.json").read_text())
    fp = read_annotations(cfg, as_of=d["snapshot"]["seen"])["fingerprint"]
    print(r, "seen", d["snapshot"]["seen"], "recorded", fp["recorded"], "consistent", fp["consistent"])
print("本机现在的副本指纹", read_annotations(cfg)["fingerprint"]["local"])
