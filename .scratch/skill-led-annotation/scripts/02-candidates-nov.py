"""票 02：11 月（会话记录已不在、只有输入历史）的追问候选，供人工归类（只读）。
数法：读 02-history-nov.txt；去掉纯批示（≤6 字且不带问号）与斜杠命令里没参数的；输入历史没有「上一条记录」可比，
同一分钟段里开头 12 个字相同、相隔 ≤15 分钟的连续几条按「改了再发」并成一条（启发式，标「近似重发 n 次」）。
用法：python3 02-candidates-nov.py <起 MM-DD> <止 MM-DD> > 输出"""
import re, sys, datetime
a, b = sys.argv[1], sys.argv[2]
txt = open("02-history-nov.txt", encoding="utf-8").read()
rows = []
for blk in re.split(r"^===== ", txt, flags=re.M)[1:]:
    head, _, body = blk.partition("\n")
    t = datetime.datetime.strptime(head[:16], "%Y-%m-%d %H:%M")
    if not (a <= t.strftime("%m-%d") <= b):
        continue
    body = body.strip()
    if len(body) <= 6 and "?" not in body and "？" not in body:
        continue
    if re.fullmatch(r"/\S+", body):
        continue
    rows.append([t, body, 1])
out = []
for r in rows:
    if out and (r[0] - out[-1][0]).total_seconds() <= 900 and out[-1][1][:12] == r[1][:12]:
        r[2] = out[-1][2] + 1
        out[-1] = r
    else:
        out.append(r)
for i, (t, body, n) in enumerate(out, 1):
    flat = body.replace("\n", " / ")
    rep = f"（近似重发 {n} 次）" if n > 1 else ""
    print(f"H{i} {t:%m-%d %H:%M}{rep} {flat[:260]}{' …' if len(flat) > 260 else ''}")
