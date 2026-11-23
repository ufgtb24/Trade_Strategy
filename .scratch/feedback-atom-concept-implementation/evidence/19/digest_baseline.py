import sys, hashlib
from pathlib import Path
from path2_web.annotation.revision import round_digest
S = Path(sys.argv[1]); out = Path(sys.argv[2])
for name in ("2026-11-16-1", "2026-11-16-2", "2026-11-19-1"):
    t = round_digest("new_step", S / "rounds/new_step" / f"{name}.json")
    (out / f"{name}.digest.md").write_text(t, encoding="utf-8")
    print(name, len(t), hashlib.sha256(t.encode()).hexdigest()[:16])
