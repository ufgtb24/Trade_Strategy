"""在本机 cc 会话转录里按角色与内容类型搜正则（一次性脚本，研究用）。

用法：python3 transcript_grep.py <角色 assistant|user|tool_result|any> <正则> [项目目录名前缀，默认 Trade-Strategy] [--max N]
只搜指定角色的文字内容（assistant 只看 text 块，不看 tool_use 参数；tool_result 看工具返回）。
输出：文件（相对 projects 目录）、时间、命中片段前后 80 字。转录只保留约 14 天。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path.home() / ".claude/projects"


def texts(d, role):
    msg = d.get("message") or {}
    r = msg.get("role") or d.get("type")
    content = msg.get("content")
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    if not isinstance(content, list):
        return
    for b in content:
        if not isinstance(b, dict):
            continue
        t = b.get("type")
        if role in ("assistant", "user") and r == role and t == "text":
            yield b.get("text", "")
        elif role == "tool_result" and t == "tool_result":
            c = b.get("content")
            if isinstance(c, list):
                yield "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
            elif isinstance(c, str):
                yield c
        elif role == "any":
            yield json.dumps(b, ensure_ascii=False)


def main():
    role, pat = sys.argv[1], re.compile(sys.argv[2])
    prefix = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "-home-yu-PycharmProjects-Trade-Strategy"
    mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 30
    n = 0
    for d in sorted(ROOT.glob(prefix + "*")):
        for f in sorted(d.rglob("*.jsonl")):
            for line in f.open(encoding="utf-8", errors="replace"):
                try:
                    j = json.loads(line)
                except Exception:
                    continue
                for t in texts(j, role):
                    for m in pat.finditer(t):
                        a, b = max(0, m.start() - 80), m.end() + 80
                        print(f"{f.relative_to(ROOT)}\t{j.get('timestamp','')[:16]}\t{t[a:b]!r}")
                        n += 1
                        if n >= mx:
                            return
                        break


if __name__ == "__main__":
    main()
