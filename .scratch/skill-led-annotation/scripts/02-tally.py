"""票 02：照 02-mechanism-questions.tsv 的人工归类，从原话文件里取出每条原话（核对归类表没抄错），再按类型、机制计数（只读）。
原话来源：hist 行查 02-history-nov.txt（11 月输入历史），其余查 02-user-msgs.txt 与 02-user-msgs-side.txt（会话记录里用户的字）；
按「同一分钟 + 原话里含归类表给的那一段」对回，对不回的列出来。
另用正则把问「现在该干啥」一类、问「打开工具的命令」一类单独数一遍，和归类表互相核对（这两类在归类表里记作「流程」）。
用法：python3 02-tally.py > 02-tally.txt"""
import re, collections
def load(path, has_sid):
    out = []
    for b in re.split(r"^===== ", open(path, encoding="utf-8").read(), flags=re.M)[1:]:
        head, _, body = b.partition("\n")
        p = head.split()
        out.append((p[0][5:] + " " + p[1], p[2].strip("[]") if has_sid else "hist", body.strip()))
    return out
msgs = load("02-user-msgs.txt", True) + load("02-user-msgs-side.txt", True) + load("02-history-nov.txt", False)
rows = []
for line in open("02-mechanism-questions.tsv", encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    when, src, kind, tag, frag = line.rstrip("\n").split("\t")
    hit = [m for m in msgs if m[0] == when and (src == "hist") == (m[1] == "hist")
           and (src == "hist" or m[1] == src) and frag in m[2]]
    rows.append((when, src, kind, tag, frag, hit[0][2] if hit else None))
bad = [r for r in rows if r[5] is None]
print(f"归类表 {len(rows)} 条；对不回原话的 {len(bad)} 条")
for r in bad:
    print("  对不回：", r[:5])
def tab(rs, title):
    k = collections.Counter(r[2] for r in rs)
    t = collections.Counter(r[3] for r in rs)
    print(f"\n## {title}：{len(rs)} 条；类型 " + "，".join(f"{a} {b}" for a, b in k.most_common()))
    for tag, n in t.most_common():
        sub = collections.Counter(r[2] for r in rs if r[3] == tag)
        print(f"  {tag}: {n}（" + "，".join(f"{a} {b}" for a, b in sub.most_common()) + "）")
tab(rows, "全部（11-15～12-14）")
tab([r for r in rows if r[1] == "hist"], "11 月（输入历史，11-15～11-22 上午）")
tab([r for r in rows if r[1] != "hist"], "11-22 下午～12-14（会话记录）")
WHERE = re.compile(r"^(现在|接下来|那我现在|我现在)?(应该|该|需要我)?(干啥|干嘛|做什么)|该干啥|该干嘛|需要我干啥|现在在干啥")
CMD = re.compile(r"(打开|运行).{0,6}(标注工具|web_ui).{0,4}命令|标注工具(的)?命令")
for name, rx in (("问「现在该干啥」一类", WHERE), ("问「打开标注工具的命令」", CMD)):
    hits = [m for m in msgs if rx.search(m[2]) and len(m[2]) < 60 and not m[2].startswith("[")]
    print(f"\n## {name}：{len(hits)} 条")
    for m in hits:
        print(f"  {m[0]} [{m[1]}] {m[2][:40]}")
def shown(body, frag):
    """选择题作答只显示用户自己打的那个答案。"""
    if body and body.startswith("[答题]"):
        for q, a in re.findall(r'"([^"]*)"="([^"]*)"', body):
            if frag in a:
                return "（选择题里自己打字）" + a
    return body or ""
print("\n## 逐条")
for r in rows:
    print(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{shown(r[5], r[4]).replace(chr(10), ' / ')[:120]}")
