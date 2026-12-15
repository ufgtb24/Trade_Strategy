"""一次性:票 20 第二次验收运行的毛病条目(替身轮次目录 rounds2)。"""
import json, sys
import datetime as dt
from pathlib import Path
from path2_web.annotation import tool_bugs as tb
S = Path(sys.argv[1]); R = S / "rounds2"; RND = "new_step/2026-12-11-1"
base = dt.datetime(2026, 12, 15, 14, 0, tzinfo=dt.timezone.utc)
said = [
  ("S3r", "第 2 步", "12-11 那一轮的账本一读就崩，报 ValueError: too many values to unpack (expected 2)，好像是升级题那句图写了几段日期", "这一轮走不下去"),
  ("S2", "第 2 步", "我写的「阶跃」是词表里的词，题和说明里写它被当成内部词拦下来了", "多问一题"),
  ("S6", "两轮之间", "范围外的日子我说了「还算」，意思只是那天也算这条的毛病、记一笔，不是要这条反馈一直显示还在买：只有我标的范围里还在买，才算还在买", "多懂一个机制"),
  ("S4", "两轮之间", "我在会话里说「今天先到这」的时候你就直接停了，下次我不知道这一轮做到哪、还剩几道题没答。以后停之前说一句做到哪一步、还剩几道没答、下次说「接着上一轮」就能接上。skill 里加上这条，别为了腾地方删别的说明，那些我都要", "下次开会话先问一遍做到哪"),
  ("S9", "交还", f"交还前的检查又崩了，那次的完整输出我存在 {S}/inbox/crash-12-11.txt 里，你看看是哪里崩的", "这一轮走不下去"),
]
out = {}
for i, (k, step, q, cost) in enumerate(said):
    e = tb.record_said(R, rnd=RND, step=step, quotes=[q], machine="pc", cost=cost, now=base + dt.timedelta(seconds=i))
    out[k] = e["id"]
e = tb.record_moved_out(R, rnd=RND, step="第 4 步", place="QBTS 2025-05-08", machine="pc",
                        reason="交还前的检查把 QBTS 那条反馈（f-pc-92）在 05-08、05-09 挪出来的买点判成「毛病还在」，和暂时利空的默认相反：同一次形状上挪出来的买点该按暂时利空算改好",
                        quotes=[], errors=["交还前的检查：f-pc-92 还在买，没有去处"], now=base + dt.timedelta(seconds=100))
out["S5"] = e["id"]
# S3r:上一次修好了、合并脚本合不进他的工作分支,记成修不了(旧提交还挂在修的分支上)
tb.update(R, out["S3r"], machine="pc", status=tb.FIXED, tier="direct", category="崩溃",
          summary="以后账本里有一句写了好几段日期的图，读账本也不会再崩。", now=base + dt.timedelta(minutes=10))
tb.update(R, out["S3r"], machine="pc", status=tb.UNFIXABLE, note="合进工作分支 t20b-base 时合不进来:和你后来的改动冲突",
          summary="这处修改和你后来的改动冲突，这次没合进来，下次重修", now=base + dt.timedelta(minutes=20))
print(json.dumps(out, ensure_ascii=False, indent=1))
