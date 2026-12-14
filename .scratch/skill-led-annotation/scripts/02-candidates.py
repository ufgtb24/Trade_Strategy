"""票 02：从 02-user-msgs.txt 列出「可能是追问机制」的候选，供人工逐条归类（只读）。

数法：
- 去掉 PyCharm 插件那次会话（别的无关会话抽取时已去掉）；
- 去掉纯批示（好、同意、批准、提交、删、继续、做、A、选 X、开票…，正文 ≤ 6 字且不带问号）与 [答题]；
- 「改了再发」：同一会话里挂在同一个上一条记录下、开头 8 个字相同（去掉图片标记）的几条，视作用户回退改写后
  再发，只留最后一条，标「改写重发 n 次」。挂在同一个上一条下面、开头不同的，是用户回退到那里另问了别的
  （回退前那一问会话往往已答过），各算一条；会话回过话之后再问同一件事的不并，留给人工判「说了两遍」；
- 每条给编号 C<n>，时间为本机时区（EST）。
用法：python3 02-candidates.py > 02-candidates.txt
"""
import re, datetime
SKIP_SID = {"e177e894"}   # PyCharm 插件那次（别的无关会话抽取时已去掉）
txt = open("02-user-msgs.txt", encoding="utf-8").read()
rows = []
for b in re.split(r"^===== ", txt, flags=re.M)[1:]:
    head, _, body = b.partition("\n")
    p = head.split()
    t = datetime.datetime.strptime(p[0] + " " + p[1], "%Y-%m-%d %H:%M")
    sid = p[2].strip("[]")
    par = p[3][2:] if len(p) > 3 and p[3].startswith("p=") else None
    body = body.strip()
    if sid in SKIP_SID or body.startswith("[答题]"):
        continue
    if len(body) <= 6 and "?" not in body and "？" not in body:
        continue
    rows.append([t, sid, body, 1, par])
def head8(text):
    t = re.sub(r"\[Image #\d+\]", "", text)
    t = re.sub(r"^(另外|但是|我想知道|好，|算了，)", "", t.strip())
    return t.strip()[:8]

out, where = [], {}
for r in rows:
    k = (r[1], r[4], head8(r[2]))
    if r[4] and r[4] != "-" and k in where:
        i = where[k]
        r[3] = out[i][3] + 1
        out[i] = r
    else:
        where[k] = len(out)
        out.append(r)
for i, (t, sid, body, n, par) in enumerate(out, 1):
    flat = body.replace("\n", " / ")
    rep = f"（改写重发 {n} 次）" if n > 1 else ""
    print(f"C{i} {t:%m-%d %H:%M} [{sid}]{rep} {flat[:260]}{' …' if len(flat) > 260 else ''}")
