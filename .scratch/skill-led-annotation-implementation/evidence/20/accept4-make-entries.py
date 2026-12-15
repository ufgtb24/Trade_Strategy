"""一次性:票 20 第四次验收运行的毛病条目(替身轮次目录 rounds4):一条长的修(还算)在前,碰替身真标注的在后。"""
import json, sys
import datetime as dt
from pathlib import Path
from path2_web.annotation import tool_bugs as tb
S = Path(sys.argv[1]); R = S / "rounds4"; RND = "new_step/2026-12-11-1"
base = dt.datetime(2026, 12, 15, 17, 0, tzinfo=dt.timezone.utc)
said = [
  ("S6", "两轮之间", "范围外的日子我说了「还算」，意思只是那天也算这条的毛病、记一笔，不是要这条反馈一直显示还在买：只有我标的范围里还在买，才算还在买", "多懂一个机制"),
  ("S9", "交还", f"交还前的检查又崩了，那次的完整输出我存在 {S}/inbox/crash-12-11.txt 里，你看看是哪里崩的", "这一轮走不下去"),
]
out = {}
for i, (k, step, q, cost) in enumerate(said):
    e = tb.record_said(R, rnd=RND, step=step, quotes=[q], machine="pc", cost=cost, now=base + dt.timedelta(seconds=i))
    out[k] = e["id"]
print(json.dumps(out, ensure_ascii=False, indent=1))
