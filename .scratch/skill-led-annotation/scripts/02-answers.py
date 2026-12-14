"""票 02：列出 AskUserQuestion 作答里用户没选现成选项、自己打字的答案，以及「我想先澄清」式的拒答（只读）。
数法：从 02-user-msgs.txt 的 [答题] 条目里，按 "问题"="答案" 拆对；答案不以「(推荐)」结尾、且长于 12 字的算自己打字；
正文含 "wants to clarify" 的算「先澄清」（答完的问题照列 Answer 行）。用法：python3 02-answers.py"""
import re
txt = open("02-user-msgs.txt", encoding="utf-8").read()
n_ask = n_clar = n_free = 0
for b in re.split(r"^===== ", txt, flags=re.M)[1:]:
    head, _, body = b.partition("\n")
    if not body.startswith("[答题]"):
        continue
    n_ask += 1
    t = " ".join(head.split()[:3])
    if "wants to clarify" in body:
        n_clar += 1
        print(f"{t} 先澄清（拒答）")
        continue
    if "STOP what you are doing" in body:
        print(f"{t} 拒答并叫停")
        continue
    for q, a in re.findall(r'"([^"]*)"="([^"]*)"', body):
        if not a.endswith("(推荐)") and len(a) > 12:
            n_free += 1
            print(f"{t} 自己打字：问「{q[:60]}…」 答「{a[:220]}」")
print(f"共 [答题] {n_ask} 次；先澄清 {n_clar} 次；自己打字的答案 {n_free} 条")
