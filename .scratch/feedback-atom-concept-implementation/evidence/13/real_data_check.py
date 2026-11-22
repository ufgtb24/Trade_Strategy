"""真数据核一次接通(实施票 13;spec Testing Decisions「真数据核一次接通」):只读当前 new_step,结果不进例子文件。

做法:经 read_annotations 只读真标注,取 GOVX、JZ 上 new_step 的反馈与样本,连同两份临时写的切法记录
(GOVX 阶跃 07-25→08-01、JZ 阶跃 01-05→01-13)写进临时标注目录(不在 annotations/ 之下,写前断言),
再用临时标注目录 + 真行情 + 真 mapping 起 web 后端,经 GET /feedback/status 走一遍:
- GOVX f-pc-107:不带切法记录与带上时的状态和按天拆开的日子(spec:08-09、08-15 应成为「还没评」);
- 两份切法记录的核对事实(spec:JZ 应报起点差 1 根、终点差 2 根)。
用法:python3 -I <本文件> <worktree 根目录> <临时目录>"""
import json
import sys
from pathlib import Path

root, tmp = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root))
from fastapi.testclient import TestClient  # noqa: E402

from path2_web.annotation import store  # noqa: E402
from path2_web.app_version import app_ver  # noqa: E402
from path2_web.config import annotation_dir, load_config  # noqa: E402
from path2_web.app import create_app  # noqa: E402
import path2_apps.new_step.dag_spec as new_step  # noqa: E402

cfg = load_config()
real = annotation_dir(cfg).resolve()
state = store.read_annotations(cfg)["state"]           # 只读真标注
charts = {c["symbol"]: c for c in state["charts"] if c["symbol"] in ("GOVX", "JZ")}
ver = app_ver(new_step)
print("new_step app_ver:", ver)


def ops_of(symbol):
    c = charts[symbol]
    out = []
    for s in c["samples"]:
        if s["pattern"] == "new_step":
            out.append({"kind": "sample", "id": s["id"], "base": None, "value": {**s, "symbol": symbol}})
    for f in c.get("feedback", []):
        if f["pattern"] == "new_step":
            out.append({"kind": "feedback", "id": f["id"], "base": None, "value": {**f, "symbol": symbol}})
    return out


CUTS = [
    {"id": "c-pc-901", "symbol": "GOVX", "pattern": "new_step", "app_id": "new_step", "app_ver": ver, "node": "step",
     "seen": [["2022-07-25", "2022-07-26"]], "end": "2022-08-01", "ref": ["2022-07-25", "2022-07-26"]},
    {"id": "c-pc-902", "symbol": "JZ", "pattern": "new_step", "app_id": "new_step", "app_ver": ver, "node": "step",
     "seen": [["2023-01-04", "2023-01-11"]], "start": "2023-01-05", "end": "2023-01-13",
     "ref": ["2023-01-04", "2023-01-11"]},
]


def status(adir, with_cuts):
    adir.mkdir(parents=True)
    assert real not in adir.resolve().parents and adir.resolve() != real, "临时标注目录不能在真标注目录之下"
    tcfg = {**cfg, "annotation_dir": str(adir), "machine": "pc"}
    ops = ops_of("GOVX") + ops_of("JZ")
    if with_cuts:
        ops += [{"kind": "annotated_cut", "id": c["id"], "base": None, "value": c} for c in CUTS]
    store.append_batch(tcfg, ops)
    client = TestClient(create_app(config_override=tcfg, outputs_root=str(adir.parent / "outputs")))
    return client.get("/feedback/status", params={"pattern": "new_step"}).json()


plain = status(tmp / "plain" / "annotations", False)
joined = status(tmp / "joined" / "annotations", True)
print("app:", joined["app"], joined["app_ver"], "reason:", joined["reason"])
for name, body in (("不带切法记录", plain), ("带上切法记录", joined)):
    print(f"\n== {name} ==")
    for it in body["items"]:
        print(it["id"], it["status"], json.dumps(it["days"], ensure_ascii=False))
print("\n== 切法记录的核对事实 ==")
for c in joined["cuts"]:
    print(json.dumps(c, ensure_ascii=False, indent=1))
govx = {i["id"]: i for i in joined["items"]}["f-pc-107"]
govx0 = {i["id"]: i for i in plain["items"]}["f-pc-107"]
jz = {c["id"]: c for c in joined["cuts"]}["c-pc-902"]["check"]
print("\n== 对照 spec ==")
print("GOVX f-pc-107 不带:", govx0["status"], "unjudged", govx0["days"]["unjudged"])
print("GOVX f-pc-107 带上:", govx["status"], "unjudged", govx["days"]["unjudged"],
      "| 08-09、08-15 都在还没评里:", {"2022-08-09", "2022-08-15"} <= set(govx["days"]["unjudged"]))
print("JZ 起点:", [(r["day"], r["diff"]) for r in jz["ends"]["start"]["app"]],
      "终点:", [(r["day"], r["diff"]) for r in jz["ends"]["end"]["app"]], "kind:", jz["kind"])
