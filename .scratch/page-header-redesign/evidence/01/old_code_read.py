"""票 01 验收「模拟还没更新代码的读法」:用本票之前的提交里的 path2_web/annotation/round_step.py 读一份带「改了几处」
记录(<R>.changed.yaml)的临时轮次目录,和新代码认出的 round 文件、开着的轮、各 pattern 的步逐项比,不报错且一致。

    uv run python .scratch/page-header-redesign/evidence/01/old_code_read.py <本票之前的提交>

只在临时目录上做,不碰真轮次目录。以 0 退出 = 一致。
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from path2_web.annotation import revision  # noqa: E402
from path2_web.annotation import round_step as new  # noqa: E402


def load_old(commit: str):
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:path2_web/annotation/round_step.py"],
                         capture_output=True, text=True, check=True).stdout
    assert "CHANGED_SUFFIX" not in src, "这份不是本票之前的代码"
    d = Path(tempfile.mkdtemp())
    (d / "old_round_step.py").write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("old_round_step", d / "old_round_step.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def lay_out(rounds: Path) -> None:
    import json

    def rnd(pattern, name):
        R = rounds / pattern / f"{name}.json"
        R.parent.mkdir(parents=True, exist_ok=True)
        R.write_text(json.dumps({"format": revision.ROUND_FORMAT, "pattern": pattern}), encoding="utf-8")
        return R

    a = rnd("p", "2026-11-16-1")
    a.with_name(a.stem + ".report.md").write_text("旧流程\n", encoding="utf-8")
    b = rnd("p", "2026-12-14-1")
    new.record(b, new.ASKED, machine="pc")
    b.with_name(b.stem + ".handback.md").write_text("改了 2 处。\n", encoding="utf-8")
    new.save_changed(b, 2, machine="pc")
    c = rnd("p", "2026-12-15-1")
    new.record(c, new.ANSWERED, machine="pc")
    new.save_changed(c, 5, machine="pc")              # 存了、交还那几句没存下(还开着)
    d = rnd("q", "2026-12-14-1")
    d.with_name(d.stem + ".handback.md").write_text("改了 0 处。\n", encoding="utf-8")
    new.save_changed(d, 0, machine="pc")
    new.mark_opened(rounds, "r", machine="pc")


def main() -> int:
    commit = sys.argv[1]
    old = load_old(commit)
    rounds = Path(tempfile.mkdtemp()) / "rounds"
    lay_out(rounds)
    files = sorted(str(p.relative_to(rounds)) for p in rounds.rglob("*") if p.is_file())
    print(f"本票之前的提交:{commit}")
    print("临时轮次目录里的文件:\n" + "\n".join(f"  {f}" for f in files))
    rows = []
    for pat in ("p", "q", "r"):
        rows.append((f"round_paths({pat})", [f.name for f in old.round_paths(rounds, pat)],
                     [f.name for f in new.round_paths(rounds, pat)]))
    rows.append(("open_rounds()", [str(f.relative_to(rounds)) for f in old.open_rounds(rounds)],
                 [str(f.relative_to(rounds)) for f in new.open_rounds(rounds)]))
    as_tuple = lambda st: (st.step, st.round, st.last, st.opened_at, st.waiting, st.unreadable, st.several)  # noqa: E731
    rows.append(("statuses()", {k: as_tuple(v) for k, v in old.statuses(rounds).items()},
                 {k: as_tuple(v) for k, v in new.statuses(rounds).items()}))
    bad = 0
    for name, o, n in rows:
        same = o == n
        bad += not same
        print(f"{'一致' if same else '不一致'}  {name}\n  旧:{o}\n  新:{n}")
    print("新代码的 numbers:" + "; ".join(f"{p}: {new.numbers(rounds, p)}" for p in ("p", "q", "r")))
    print("结果:" + ("全部一致" if not bad else f"{bad} 项不一致"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
