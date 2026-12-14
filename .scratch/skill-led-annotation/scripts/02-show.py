"""票 02：按会话 id 前缀从 02-user-msgs.txt 里列消息（只读）。用法：python3 02-show.py <id前缀,...> [每条最多字数]"""
import re, sys
ids = sys.argv[1].split(","); cap = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
txt = open("02-user-msgs.txt", encoding="utf-8").read()
for b in re.split(r"^===== ", txt, flags=re.M)[1:]:
    head, _, body = b.partition("\n")
    sid = head.split()[2].strip("[]")
    if any(sid.startswith(i) for i in ids):
        body = body.strip()
        more = f" …(共 {len(body)} 字)" if len(body) > cap else ""
        print(f"## {head.split()[0]} {head.split()[1]} [{sid}]\n{body[:cap]}{more}\n")
