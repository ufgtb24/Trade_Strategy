"""开轮前那一问的样机(只读):拿真清单、真提交算一遍,看会打印什么。
    uv run python docs/research/2026-12-21_annotation-fix-window/repro/before_opening.py [截止时刻 ISO,缺省现在]
给了时刻就只看那时已有的条目和提交(回放用)。"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from path2_web.annotation import tool_bugs as tb

UNTIL = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(dt.timezone.utc).isoformat()
TOOL_PATHS = ("path2_web_ui/src", "path2_web", ".claude/skills/annotation-round")
git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout


def status_at(e):
    return [h["status"] for h in e["history"] if h["at"] <= UNTIL][-1]


entries = [e for e in tb.read(tb.rounds_dir_of(ROOT)).entries if e["created"] <= UNTIL]
effective = tb.effective_ids(ROOT)
left = [e for e in entries if status_at(e) == tb.RECORDED and e["id"] not in effective]
missing = [e for e in entries if status_at(e) == tb.FIXED and e["id"] not in effective]
print(f"截到 {UNTIL}:没修的 {len(left)} 条,标着修好而这台没有的 {len(missing)} 条")
for e in left:
    print("-", e["id"], (e["summary"] or e["quotes"][0]["text"])[:70])
if left:
    print("\n记下最早那条之后、动过标注工具、又没写编号的提交(给会话核,不给他看):")
    since = min(e["created"] for e in left)
    out = git("log", "--no-merges", f"--since={since}", f"--until={UNTIL}", "--format=%h %cI %s%x1f%b%x1e", "--", *TOOL_PATHS)
    for chunk in out.split("\x1e"):
        head, _, body = chunk.strip().partition("\x1f")
        if head and not tb.ids_in_message(body):
            print("-", head)
