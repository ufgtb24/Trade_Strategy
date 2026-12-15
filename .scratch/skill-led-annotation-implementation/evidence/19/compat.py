"""兼容核对(一次性):基线代码的 tool_bugs.read 读带 .brief 的毛病记录目录;真轮次目录只读调 open_rounds。"""
import datetime as dt, importlib.util, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from path2_web.annotation import tool_bugs as new, tool_fixes as tf
spec = importlib.util.spec_from_file_location("tool_bugs_old", sys.argv[2])
old = importlib.util.module_from_spec(spec); sys.modules["tool_bugs_old"] = old; spec.loader.exec_module(old)
with tempfile.TemporaryDirectory() as d:
    rounds = Path(d)
    e = new.record_said(rounds, rnd="x/1", step="两轮之间", quotes=["这里不对"], machine="pc",
                        now=dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc))
    tf._write_brief(rounds, "pc", None, pattern="new_step", branch="work", items=[], tainted=[], text="")
    files = sorted(p.name for p in new.bug_dir(rounds).iterdir())
    r = old.read(rounds)
    print("目录里:", files)
    print("基线代码读出:", [x["id"] for x in r.entries], "读不出:", r.problems)
    assert [x["id"] for x in r.entries] == [e["id"]] and r.problems == []
real = Path(sys.argv[3])
print("真轮次目录开着的轮:", tf.open_rounds(real))
