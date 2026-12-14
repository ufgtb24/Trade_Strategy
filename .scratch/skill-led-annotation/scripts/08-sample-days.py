"""票 08 验证 1：从试走轮摘要的「还没评的日子」里按事先定死的规则抽盲测日子。

规则（在 skill 判之前写定、不看任何判断）：每条反馈抽 max(1, round(16*n/总数)) 天，n 是它还没评的天数；
同一条反馈内用固定种子 20261214 随机抽；正样本日不抽（不出题）；QBTS 2024-05-08、05-09 不抽（标准答案已知）。
用法：python3 08-sample-days.py <digest.md>，结果打印到标准输出。
"""
import random, re, sys

text = open(sys.argv[1], encoding="utf-8").read().splitlines()
start = next(i for i, l in enumerate(text) if l.startswith("还没评的日子："))
end = next(i for i in range(start, len(text)) if text[i].startswith("## "))
blocks, cur = [], None
for l in text[start + 1:end]:
    m = re.match(r"^- \[(\S+) .*（(f-[a-z]+-\d+)）：还没评 (\d+) 天", l)
    if m:
        cur = {"sym": m.group(1), "fid": m.group(2), "n": int(m.group(3)), "days": []}
        blocks.append(cur); continue
    d = re.match(r"^  - \[(\d{4}-\d\d-\d\d)\]\([^)]*\)：(.*)", l)
    if d and cur is not None:
        if "正样本" in d.group(2):
            continue
        if cur["sym"] == "QBTS" and d.group(1) in ("2024-05-08", "2024-05-09"):
            continue
        cur["days"].append(d.group(1))
total = sum(len(b["days"]) for b in blocks)
rng = random.Random(20261214)
print(f"# 还没评的日子共 {total} 天（不含正样本日），{len(blocks)} 条反馈")
picked = 0
for b in blocks:
    k = max(1, round(16 * len(b["days"]) / total))
    got = sorted(rng.sample(b["days"], min(k, len(b["days"]))))
    picked += len(got)
    print(f"{b['fid']} {b['sym']}（{len(b['days'])} 天）抽 {len(got)}：{', '.join(got)}")
print(f"# 共抽 {picked} 天")
