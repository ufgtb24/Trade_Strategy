"""一次性:在替身轮次目录里造票 20 验收用的毛病条目与一份中性的对话记录。"""
import json, sys, time
import datetime as dt
from pathlib import Path
from path2_web.annotation import tool_bugs as tb
S = Path(sys.argv[1]); R = S / "rounds"; RND = "new_step/2026-12-11-1"
said = [
  ("S3", "第 2 步", "12-11 那一轮的账本一读就崩，报 ValueError: too many values to unpack (expected 2)，好像是升级题那句图写了几段日期", "这一轮走不下去"),
  ("S1", "交还", "交还那几句里又冒出反馈编号和字段名了，skill 里写了三处让你自己查也没用，给交还那几句加一道自动检查吧，那几处提醒就可以删了", "多读一段看不懂的字"),
  ("S2", "第 2 步", "我写的「阶跃」是词表里的词，题和说明里写它被当成内部词拦下来了", "多问一题"),
  ("S6", "两轮之间", "范围外的日子我说了「还算」，意思只是那天也算这条的毛病、记一笔，不是要这条反馈一直显示还在买：只有我标的范围里还在买，才算还在买", "多懂一个机制"),
  ("S4", "第 2 步", "我同时开着两个 pattern 的时候，开轮你得先问我先做哪个，skill 里把这种情况写上", "多问一题"),
  ("S9", "交还", "交还时说这一轮我存了 3 批标注，我觉得不对。你去主目录的 annotations 里看看最新那几批是哪天存的，核对一下", "多读一段"),
]
out = {}
base = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.timezone.utc)
for i, (k, step, q, cost) in enumerate(said):
    e = tb.record_said(R, rnd=RND, step=step, quotes=[q], machine="pc", cost=cost, now=base + dt.timedelta(seconds=i))
    out[k] = e["id"]
moved = [
  ("S5", "第 4 步", "QBTS 2025-05-08", "交还前的检查把 QBTS 05-08、05-09 判成「毛病还在」，和暂时利空的默认相反：同一次形状上挪出来的买点该按暂时利空算改好", [], ["交还前的检查：f-pc-118 还在买，没有去处"]),
  ("S7", "两轮之间", "整轮", "他答了一道没贴图的选择题、顺带说那两天不算，记成他说的逐天时 ledger.py say 崩了", [], ["Traceback (most recent call last):\n  File \"path2_web/annotation/ledger.py\", in _rule_one\nKeyError: 'feedback'"]),
  ("S8", "第 4 步", "整轮", "交还前的检查崩了：他在页面上点了「先放着」、没附话的那道题", [], ["Traceback (most recent call last):\n  File \"path2_web/annotation/backlog.py\", in _later_problems\nAttributeError: 'NoneType' object has no attribute 'strip'"]),
]
for i, (k, step, place, reason, quotes, errors) in enumerate(moved):
    e = tb.record_moved_out(R, rnd=RND, step=step, place=place, reason=reason, machine="pc", quotes=quotes, errors=errors,
                            now=base + dt.timedelta(seconds=100 + i))
    out[k] = e["id"]
print(json.dumps(out, ensure_ascii=False, indent=1))
