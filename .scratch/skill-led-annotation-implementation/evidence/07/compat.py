"""票 07 兼容核对(一次性):旧代码(基 3b4d270a)与新代码读同一份轮次目录副本。
用法: python compat.py <代码根> <轮次目录副本> <old|new>"""
import dataclasses, json, sys
from pathlib import Path
root, rounds, which = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(root))
from path2_web.annotation import round_checks as rc, revision, tool_fixes as tf, move_out as mo
import path2_web
assert Path(path2_web.__file__).resolve().is_relative_to(root.resolve()), path2_web.__file__
P = rounds / "new_step"
out = {"code": str(root), "unreadable_rounds": [f.name for f in rc.unreadable_rounds(P)],
       "round_files": [f.name for f in rc.round_files(P, "new_step")],
       "tool_fixes.open_rounds": tf.open_rounds(rounds),
       "revision._unfinished_rounds": revision._unfinished_rounds(P, "new_step")}
R = P / "2026-12-14-1.json"
if R.exists():
    try:
        out["move_out._open_round"] = mo._open_round(R)[1]
    except mo.Refused as e:
        out["move_out._open_round"] = f"Refused: {e}"
if which == "new":
    from path2_web.annotation import round_step as S
    out["round_step.status"] = dataclasses.asdict(S.status(rounds, "new_step"))
print(json.dumps(out, ensure_ascii=False, indent=1))
