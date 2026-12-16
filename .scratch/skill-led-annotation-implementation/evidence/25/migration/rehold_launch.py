"""票 25：照真跑的核对结果（launch-fc-F）改 Q4、Q6 两份稿，同名覆盖（不改 23 的决定表）。"""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("migrate", ".scratch/skill-led-annotation-implementation/evidence/23/migrate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
out = Path(sys.argv[1])
plan = m._plan()
q4 = dict(plan["questions"]["Q4"])
a = "回落占阶跃涨幅的比例超过一条线就不买"
assert a in q4["text"]
q4["text"] = q4["text"].replace(a, "回落占「阶跃把价位从旧平台抬高的幅度」（按对数算）的比例超过一条线就不买")
q6 = dict(plan["questions"]["Q6"])
q6["topic"] = "你说阶跃「上涨耗时较久，且经历持续放量」的几处"
for a, b in [("（GOVX、JZ 按你的切法记录量也一样）", ""),
             ("第 1 轮你对这件事点过「先放着」，第 3 轮选了去图上标", "第 3 轮你选了去图上标")]:
    assert a in q6["text"], a
    q6["text"] = q6["text"].replace(a, b)
opts = list(q6["options"])
assert opts[1] == "差在阶跃本身：这几处阶跃拉得比正样本久"
opts[1] = "差在阶跃本身：这几处阶跃上涨耗时比正样本久"
q6["options"] = opts
for name, q in (("Q4", q4), ("Q6", q6)):
    print(name, m._hold(out, name, q))
