"""用 annotation-round 的看图工具 look.py 看**旧版** new_step（研究用，只读）。

把指定提交的 path2_apps/new_step/ 取到临时目录，组成包 apps_<ver>/new_step/，再以 apps_pkg='apps_<ver>' 调 look.py 的
look()。其余口径与 look.py 相同（全历史跑、训练段副本行情）。

用法（repo 根目录）：
    uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/look_version.py v1 QBTS 2025-05-01 2025-05-20 [--fields]
ver 取 v1 / v2 / v3（提交见 replay_versions.VERSIONS）。
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from replay_versions import VERSIONS, FILES  # noqa: E402
import subprocess  # noqa: E402


def main() -> None:
    ver, symbol, start, end = sys.argv[1:5]
    fields = "--fields" in sys.argv[5:]
    commit = VERSIONS[ver][0]
    with tempfile.TemporaryDirectory() as td:
        top = Path(td) / f"apps_{ver}"
        pkg = top / "new_step"
        pkg.mkdir(parents=True)
        (top / "__init__.py").write_text("")
        for f in FILES:
            data = subprocess.run(["git", "show", f"{commit}:path2_apps/new_step/{f}"], cwd=ROOT,
                                  check=True, capture_output=True).stdout
            (pkg / f).write_bytes(data)
        sys.path.insert(0, td)
        spec = importlib.util.spec_from_file_location(
            "look_tool", ROOT / ".claude/skills/annotation-round/scripts/look.py")
        look_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(look_mod)
        print(f"<!-- 版本 {ver}（提交 {commit}）-->")
        print(look_mod.look("new_step", symbol, start, end, fields=fields, max_rows=300, apps_pkg=f"apps_{ver}"), end="")


if __name__ == "__main__":
    main()
