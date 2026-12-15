"""一次性:用当前目录的代码读 compat16/rounds,打印说明与毛病记录读成了什么。"""
import sys
from pathlib import Path
from path2_web.annotation import remarks, tool_bugs
rounds = Path(sys.argv[1])
r = remarks.read(rounds, "p")
print("remarks:", [(n["id"], n["kind"]) for n in r.remarks])
print("expired:", [(n["id"], n["kind"]) for n in getattr(r, "expired", [])])
print("unreadable:", r.unreadable)
b = tool_bugs.read(rounds)
print("bugs:", [(e["place"], e["moved_out"], e.get("deferral")) for e in b.entries])
print("bug problems:", getattr(b, "unreadable", None) or getattr(b, "problems", None))
