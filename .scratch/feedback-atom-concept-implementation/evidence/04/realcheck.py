"""票 04 只读真数据核对:真标注读进内存、加一个带条目的假特征「派发」,跑 K6、被点名的特征、例图考题。不写任何文件。"""
import copy, importlib.util, sys
from pathlib import Path
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
from path2_web.annotation import feature_checks as FC
from path2_web.annotation.feature_definition import parse_definition
from path2_web.annotation.revision import _find_mapping
from path2_web.discovery import PatternRegistry

DUMP = """机构把股价拉上去赚了钱，在高位卖出离场
出处：账本 new_step 2026-11-22「机构把股价拉上去赚了钱」
都要有：
1. 必须伴随下跌迹象
出处：账本 new_step 2026-11-22「派发必须伴随下跌迹象」
有一种就算：
1. 几天之内快速、猛烈地跌回、吃掉拉升涨幅的大半
出处：f-pc-90「x」
2. 持续阴跌、回吐得多、没有支撑
出处：f-pc-107「x」
辅证：
1. 拉升涨幅过大
出处：f-pc-90「x」
反证：
1. 当天有稳住的迹象：收阳，或收盘高于前一日，只看当天及以前
出处：f-pc-90「x」
例图（算）：
IXHL 2025-07-24～2025-08-06
TNXP 2024-12-17 起
GOVX 2022-08-01 起
JZ 2023-01-13 起
例图（不算）：
IZM 2024-04-16
IXHL 2025-07-25
CAPR 2025-12-05"""
cfg = load_config()
state = copy.deepcopy(read_annotations(cfg)["state"])
state["features"].append({"id": "w-pc-999", "name": "派发", "definition": DUMP})
reg = PatternRegistry()
m, mod = _find_mapping("new_step", reg)
print("== K6 ==")
print("\n".join(FC.unlinked_lines(FC.unlinked_mentions(state["features"], m))) or "没有")
print("== 被点名的特征 ==")
for n in FC.named_features(state, "new_step"):
    print(n.fid, n.name, sorted({w for w, _ in n.places})[:12], len(n.places))
# 假设 no_dump 那一行引了派发第 1 种(只在内存里)
m2 = copy.deepcopy(m)
for r in m2["session"]["conditions"]:
    if r["where"] == "plateau.no_dump":
        r["state"] += "；2026-11-22 引特征条目（会话读出）：w-pc-999「派发」有一种就算 1，拿来挡"
print("== K6(no_dump 引了之后) ==")
print("\n".join(FC.unlinked_lines(FC.unlinked_mentions(state["features"], m2))) or "没有")
spec = importlib.util.spec_from_file_location("fc", ".claude/skills/annotation-round/scripts/feature_check.py")
fc = importlib.util.module_from_spec(spec); spec.loader.exec_module(fc)
res = FC.exam(parse_definition(DUMP), "w-pc-999", m2, fc._runner(mod, cfg))
print("\n".join(FC.exam_lines("派发", "w-pc-999", "new_step", res)))
print("== 四项核对(加一种有一种就算) ==")
print("\n".join(FC.four_checks(state, state["features"][-1], [FC.Change("add", "有一种就算")], [m2]).lines())[:3000])
