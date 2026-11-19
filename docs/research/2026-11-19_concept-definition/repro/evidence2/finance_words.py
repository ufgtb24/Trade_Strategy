"""一次性：数金融解读用词在各处出现几次、落在几只股票上。只读。
来源：当前标注（反馈 note、样本 note、特征定义、pattern 定义，只经 read_annotations 读）、pattern 定义的历次版本
（as_of 重放）、mapping 账本（path2_apps/new_step/mapping.yaml 的 session.conditions，只数引号「」内的用户原话）。
关键词表与「同一个意思没用这个词」的归类都是 evidence2 个人的归类，不是用户的。
用法：uv run python finance_words.py
"""
import re
from collections import defaultdict
import yaml
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

WORDS = ["派发", "出货", "机构", "获利", "盈利", "离场", "套现", "吸筹", "套牢", "阻力", "筹码", "支撑",
         "资金", "注入", "充值", "能量", "买卖双方", "意见分歧", "大举买入"]
cfg = load_config()
st = read_annotations(cfg)["state"]

def hits(text):
    return [w for w in WORDS if w in (text or "")]

print("== 反馈 note（按不同 note 文字去重；处 = 落在几处反馈上）")
by_note = defaultdict(list)
for c in st["charts"]:
    for f in c.get("feedback", []):
        by_note[f["note"]].append((c["symbol"], f["id"], f.get("issue")))
word_notes, word_places, word_syms = defaultdict(int), defaultdict(int), defaultdict(set)
for note, places in by_note.items():
    ws = hits(note)
    for w in ws:
        word_notes[w] += 1; word_places[w] += len(places); word_syms[w] |= {p[0] for p in places}
    print(f"  {len(places)} 处 {[p[0] for p in places]} 词={ws} | {note[:60]}")
print("  按词：", {w: (word_notes[w], word_places[w], len(word_syms[w])) for w in WORDS if word_notes[w]},
      "（不同 note 数, 处数, 股票数）")
notes_any = [n for n in by_note if hits(n)]
print(f"  带任一金融词的不同 note：{len(notes_any)} / {len(by_note)}；处 {sum(len(by_note[n]) for n in notes_any)}；"
      f"股票 {len({p[0] for n in notes_any for p in by_note[n]})}")
lit = [n for n in by_note if "派发" in n]
print(f"  字面写了「派发」的不同 note：{len(lit)}，处 {sum(len(by_note[n]) for n in lit)}，股票 {sorted({p[0] for n in lit for p in by_note[n]})}")

print("== 样本 note")
for c in st["charts"]:
    for s in c["samples"]:
        if s.get("note"):
            print(f"  {c['symbol']} {s['date']} 词={hits(s['note'])} | {s['note']}")
print("== 特征定义")
for f in st["features"]:
    print(f"  {f['name']} 词={hits(f.get('definition'))}")
print("== pattern 定义（当前）")
for p in st["patterns"]:
    print(f"  {p['name']} 词={hits(p.get('definition'))}")
print("== mapping 账本里「」内的用户原话")
m = yaml.safe_load(open("path2_apps/new_step/mapping.yaml"))
for row in m["session"]["conditions"]:
    quotes = re.findall(r"「([^「」]*(?:「[^」]*」[^「」]*)*)」", row["state"])
    for q in quotes:
        ws = hits(q)
        if ws:
            print(f"  {row['where']} 词={ws} | {q[:90]}")
print("== mapping notes（会话写给用户看的说明）")
for k, v in m["notes"].items():
    if hits(v):
        print(f"  {k} 词={hits(v)} | {v}")
