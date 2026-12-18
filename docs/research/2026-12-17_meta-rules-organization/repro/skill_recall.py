"""用户说了某个 skill 的触发词之后，同一主会话里那个 skill 有没有被调起（一次性脚本）。
用法：python3 skill_recall.py <skill 名> <用户消息正则> <项目目录名前缀>...
只看主会话转录（不含 subagents/），用户消息只取纯文字、去掉系统提醒；调起只认 Skill 工具调用或用户敲的 /名字。"""
import json, re, sys
from pathlib import Path
ROOT = Path.home() / ".claude/projects"
skill, pat = sys.argv[1], re.compile(sys.argv[2])
for prefix in sys.argv[3:]:
    hit = called = 0
    for d in sorted(ROOT.glob(prefix)):
        for f in sorted(d.glob("*.jsonl")):
            said = False; ok = False
            for line in f.open(encoding="utf-8", errors="replace"):
                try: j = json.loads(line)
                except Exception: continue
                m = j.get("message") or {}
                c = m.get("content")
                if m.get("role") == "user" and j.get("type") == "user":
                    txt = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
                    txt = re.sub(r"<system-reminder>.*?</system-reminder>", "", txt, flags=re.S)
                    if f"/{skill}" in txt or f"<command-name>/{skill}" in txt: ok = True
                    if not said and pat.search(txt) and "<teammate-message" not in txt and "<task-notification" not in txt: said = True
                if isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill" and skill in json.dumps(b.get("input", {})):
                            if said: ok = True
            if said:
                hit += 1; called += ok
                print(f"  {f.parent.name[-30:]}/{f.name[:8]} 调起={ok}")
    print(prefix, "说了触发词的会话", hit, "其中调起", called)
