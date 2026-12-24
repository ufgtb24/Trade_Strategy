"""标注的两个路由:GET /annotations(重放出的当前状态)、POST /annotations/batch(追加一批操作);
以及反馈状态 GET /feedback/status、自上次以来的变化 GET /annotations/changes(文件末尾一节)。

钉住的要求:
- 沿用现有路由风格,不带 /api 前缀;
- 读接口返回状态、冲突、指纹比对;指纹对不上时标出不符,状态照常返回;
- 追加先校验,违反因果时回 400 并附原因,一个文件都不写;通过就新写一个文件、返回新的读结果;
- 数据墙:两个路由都不读行情(读行情的函数一调就让测试失败),返回里形如 YYYY-MM-DD 的日期都不晚于
  2025-12-31;送来晚于训练段末日的日期被拒绝。批次文件名里的时间戳是保存时刻,不是行情日期,格式也不同;
- 题:GET /questions 只读投影轮次目录里的题,另带账本里对话中答过的题(文件末尾一节);题带出的作答里答「不是」的照常进反馈状态,答「是」的不进。
"""
from __future__ import annotations

import datetime as dt
import json
import re

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from path2_web.annotation import store
from path2_web.app import create_app
from path2_web.snapshot_fingerprint import write_manifest
from tests.path2_web.conftest import data_cfg
from tests.path2_web.factcheck_helpers import placed, written

TRAIN_END = "2025-12-31"
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


NO_SKILL = {"skill_upheld": [], "skill_cleared": []}   # 账本里没有 skill 判的逐天:两组空着


@pytest.fixture
def snapshot(tmp_path):
    """一个带指纹清单的副本目录,里面那只股票的行情跨过 2025-12-31(用来证明路由不读行情)。"""
    d = tmp_path / "pkls"
    d.mkdir()
    idx = pd.bdate_range("2025-11-03", "2026-02-27", name="date")
    close = 10 + np.arange(len(idx)) * 0.01
    pd.DataFrame({"open": close, "high": close, "low": close, "close": close, "volume": np.full(len(idx), 1e6)},
                 index=idx).to_pickle(d / "AAA.pkl")
    write_manifest(d)
    return d


@pytest.fixture
def adir(tmp_path):
    d = tmp_path / "annotations"
    d.mkdir()
    return d


def _client(snapshot, adir, machine="pc", **extra) -> TestClient:
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": machine, **extra}
    return TestClient(create_app(config_override=cfg, outputs_root=str(adir.parent / "outputs"),
                                 use_thread_pool=True))


def _box(oid, start, end, base=None, **extra):
    return {"kind": "box", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAA", "feature": None, "start": start, "end": end, **extra}}


def _sample(oid, date, members, base=None):
    return {"kind": "sample", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAA", "date": date, "pattern": None, "judgment": "pos",
                      "members": members}}


def _feedback(oid, start, end, base=None, **extra):
    """一条 range 反馈(带 answer 的旧形状),带一段基准 event 起止(新建的必须带)。"""
    return {"kind": "feedback", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAA", "pattern": "new_step", "app_id": "new_step",
                      "app_ver": "0123456789abcdef", "start": start, "end": end, "target": "range",
                      "source": "picked", "answer": "off_pattern", "nodes": ["plateau"],
                      "reference": {"node": "step", "spans": [["2025-11-26", "2025-11-28"]]}, **extra}}


def _dates(obj) -> list[str]:
    return [m.group(0) for m in _DATE.finditer(json.dumps(obj))]


def test_read_empty(snapshot, adir):
    r = _client(snapshot, adir).get("/annotations")
    assert r.status_code == 200
    body = r.json()
    assert body["state"]["charts"] == [] and body["conflicts"] == [] and body["next_seq"] == 1
    assert body["fingerprint"]["consistent"] is True
    assert _client(snapshot, adir).get("/api/annotations").status_code == 404


def test_append_then_read(snapshot, adir):
    client = _client(snapshot, adir)
    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-05"),
                                                         _sample("s-pc-2", "2025-12-08", ["b-pc-1"])]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert [p.name for p in adir.iterdir()] == [body["file"]]
    assert body["state"]["charts"][0]["samples"][0]["members"] == ["b-pc-1"]
    assert body["next_seq"] == 3
    assert client.get("/annotations").json()["state"] == body["state"]


def test_reads_carry_the_membership_defaults_set_in_one_place(snapshot, adir):
    """界面推断成员框用的 GAP、NEAR 由读路由带出,值就是参照实现模块里的那一处设定(读和保存后的读结果都带)。"""
    from path2_web.annotation import membership

    client = _client(snapshot, adir)
    want = {"gap": membership.GAP, "near": membership.NEAR}
    assert client.get("/annotations").json()["membership"] == want
    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-05")]})
    assert r.json()["membership"] == want


def test_reads_carry_the_match_tolerance_set_in_one_place(snapshot, adir):
    """界面判 match、子框对子段用的容差由读路由带出,值就是 path2_web/annotation/match.py 里的那一处设定(spec 第 10 节)。"""
    from path2_web.annotation import match

    client = _client(snapshot, adir)
    want = {"pos": match.POS_TOL, "neg": match.NEG_TOL, "sub": match.SUB_TOL}
    assert client.get("/annotations").json()["match"] == want
    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-05")]})
    assert r.json()["match"] == want


def test_feedback_round_trip_and_machines(snapshot, adir):
    """反馈经保存路由写进去、读路由读出来挂在这只股票下;读结果带 machines;范围晚于训练段末日被拒。"""
    client = _client(snapshot, adir)
    fb = _feedback("f-pc-1", "2025-12-01", "2025-12-05")
    r = client.post("/annotations/batch", json={"ops": [fb]})
    assert r.status_code == 200, r.text
    want = {k: v for k, v in fb["value"].items() if k != "symbol"}
    for body in (r.json(), client.get("/annotations").json()):
        assert body["state"]["charts"] == [{"symbol": "AAA", "boxes": [], "samples": [], "feedback": [want]}]
        assert body["machines"] == {"pc": {"through": 1}}
        assert "f-pc-1" in body["revs"]["feedback"]
    files = sorted(p.name for p in adir.iterdir())
    r = client.post("/annotations/batch", json={"ops": [_feedback("f-pc-2", "2025-12-29", "2026-01-05")]})
    assert r.status_code == 400
    assert r.json()["detail"]["reasons"][0]["code"] == "bad_op" and "2025-12-31" in r.text
    assert sorted(p.name for p in adir.iterdir()) == files


def test_feedback_without_answer_saves_through_the_route(snapshot, adir):
    """不带 answer 的反馈(note 必写)经保存路由存得进、读出来没有 answer 键;没写 note 的被拒、不写文件;
    带 answer 的那种随后照样存得进,并能被改写成不带的。"""
    client = _client(snapshot, adir)
    plain = _feedback("f-pc-1", "2025-12-01", "2025-12-05", note="追高了")
    del plain["value"]["answer"]
    r = client.post("/annotations/batch", json={"ops": [plain]})
    assert r.status_code == 200, r.text
    [got] = r.json()["state"]["charts"][0]["feedback"]
    assert got == {k: v for k, v in plain["value"].items() if k != "symbol"} and "answer" not in got

    files = sorted(p.name for p in adir.iterdir())
    bare = _feedback("f-pc-2", "2025-12-08", "2025-12-09")
    del bare["value"]["answer"]
    r = client.post("/annotations/batch", json={"ops": [bare]})
    assert r.status_code == 400
    [reason] = r.json()["detail"]["reasons"]
    assert reason["code"] == "bad_op" and "note" in reason["message"]
    assert sorted(p.name for p in adir.iterdir()) == files

    r = client.post("/annotations/batch", json={"ops": [_feedback("f-pc-2", "2025-12-08", "2025-12-09")]})
    assert r.status_code == 200, r.text
    rewritten = _feedback("f-pc-2", "2025-12-08", "2025-12-09", base=r.json()["revs"]["feedback"]["f-pc-2"], note="补一句")
    del rewritten["value"]["answer"]
    r = client.post("/annotations/batch", json={"ops": [rewritten]})
    assert r.status_code == 200, r.text
    assert all("answer" not in f for f in r.json()["state"]["charts"][0]["feedback"])


def test_append_violation_is_rejected_with_reasons(snapshot, adir):
    client = _client(snapshot, adir)
    client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-05"),
                                                     _sample("s-pc-2", "2025-12-08", ["b-pc-1"])]})
    files = sorted(p.name for p in adir.iterdir())
    base = client.get("/annotations").json()["revs"]["box"]["b-pc-1"]
    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-10", base=base)]})
    assert r.status_code == 400
    [reason] = r.json()["detail"]["reasons"]
    assert (reason["code"], reason["sample"], reason["box"]) == ("box_crosses_sample_date", "s-pc-2", "b-pc-1")
    r = client.post("/annotations/batch", json={"ops": [_sample("s-pc-3", "2025-12-03", ["b-pc-1"])]})
    assert r.status_code == 400
    assert r.json()["detail"]["reasons"][0]["code"] == "member_crosses_sample_date"
    r = client.post("/annotations/batch", json={"ops": [], "extra": 1})
    assert r.status_code == 400
    assert sorted(p.name for p in adir.iterdir()) == files


def test_read_reports_conflict_and_fingerprint_mismatch(snapshot, adir, tmp_path):
    other = tmp_path / "other_snapshot"
    other.mkdir()
    (other / "BBB.pkl").write_bytes(b"not the same data")
    write_manifest(other)
    pc = {"annotation_dir": str(adir), "machine": "pc", **data_cfg(snapshot)}
    upc = {"annotation_dir": str(adir), "machine": "upc", **data_cfg(other)}
    store.append_batch(pc, [_box("b-pc-1", "2025-12-01", "2025-12-05")])
    base = store.read_annotations(pc)["revs"]["box"]["b-pc-1"]
    store.append_batch(pc, [_box("b-pc-1", "2025-12-01", "2025-12-04", base=base)])
    store.append_batch(upc, [_box("b-pc-1", "2025-12-02", "2025-12-05", base=base)])   # 没看到 pc 的第二次修改

    body = _client(snapshot, adir).get("/annotations").json()
    [conflict] = body["conflicts"]
    assert (conflict["kind"], conflict["id"]) == ("box", "b-pc-1")
    assert (conflict["later"]["machine"], conflict["earlier"]["machine"]) == ("upc", "pc")
    assert body["fingerprint"]["consistent"] is False
    assert body["state"]["charts"][0]["boxes"] == [{"id": "b-pc-1", "feature": None,
                                                    "start": "2025-12-02", "end": "2025-12-05"}]


def test_annotation_dir_missing_is_503(snapshot, tmp_path):
    client = _client(snapshot, tmp_path / "missing")
    assert client.get("/annotations").status_code == 503
    assert client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-01", "2025-12-05")]}) \
        .status_code == 503
    assert not (tmp_path / "missing").exists()


def test_routes_never_read_market_data_nor_return_2026(snapshot, adir, monkeypatch):
    def _forbidden(*a, **k):
        raise AssertionError("标注路由读了行情")

    monkeypatch.setattr(pd, "read_pickle", _forbidden)
    monkeypatch.setattr("path2_web.data.read_bars", _forbidden)
    monkeypatch.setattr("path2_web.api.load_bars", _forbidden)
    client = _client(snapshot, adir)

    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-29", "2026-01-05")]})
    assert r.status_code == 400 and "2025-12-31" in r.json()["detail"]["reasons"][0]["message"]
    r = client.post("/annotations/batch", json={"ops": [_box("b-pc-1", "2025-12-29", "2025-12-31"),
                                                         _sample("s-pc-2", "2025-12-31", ["b-pc-1"])]})
    assert r.status_code == 200
    for body in (r.json(), client.get("/annotations").json()):
        dates = _dates(body)
        assert dates and max(dates) <= TRAIN_END


def _cut(oid, base=None, **extra):
    """一份切法记录:AAA new_step 的 step,见到 2025-11-26～2025-11-28 那段;extra 给 start / end / deny / add。"""
    return {"kind": "annotated_cut", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAA", "pattern": "new_step", "app_id": "new_step",
                      "app_ver": "0123456789abcdef", "node": "step", "seen": [["2025-11-26", "2025-11-28"]], **extra}}


def test_lines_and_annotated_cuts_through_the_routes(snapshot, adir):
    """新写法经保存路由存得进、读路由原样读出:带 lines 的反馈与正样本、切法记录(挂在 annotated_cuts 下,
    revs 里有它的桶);lines 与 note 对不上、相交的第二份切法记录回 400 并附原因码,一个文件都不写;
    删反馈不删切法记录;越过训练段末日的切法记录被拒。"""
    client = _client(snapshot, adir)
    block = {"node": "step", "seen": [["2025-11-26", "2025-11-28"]], "ver": "0123456789abcdef", "seen_from": "hit"}
    lines = [{"body": ["阶跃", {"atom": "放量不够"}], "nodes": [block]},
             {"body": ["之后", {"atom": "持续阴跌"}], "stretch": {"start": "2025-12-01", "to_day": True}}]
    fb = _feedback("f-pc-1", "2025-12-01", "2025-12-05", note="阶跃放量不够\n之后持续阴跌", nodes=["step"], lines=lines)
    del fb["value"]["answer"]
    smp = _sample("s-pc-2", "2025-12-08", [])
    smp["value"].update(note="稳定了", lines=[{"body": [{"atom": "稳定了"}]}])
    r = client.post("/annotations/batch", json={"ops": [fb, smp, _cut("c-pc-3", start="2025-11-25")]})
    assert r.status_code == 200, r.text
    for body in (r.json(), client.get("/annotations").json()):
        [chart] = body["state"]["charts"]
        assert list(chart) == ["symbol", "boxes", "samples", "feedback", "annotated_cuts"]
        assert chart["feedback"] == [{k: v for k, v in fb["value"].items() if k != "symbol"}]
        assert chart["samples"][0]["lines"] == [{"body": [{"atom": "稳定了"}]}]
        assert [c["id"] for c in chart["annotated_cuts"]] == ["c-pc-3"]
        assert "c-pc-3" in body["revs"]["annotated_cut"] and body["next_seq"] == 4

    files = sorted(p.name for p in adir.iterdir())
    bad = _feedback("f-pc-4", "2025-12-08", "2025-12-09", note="别的话", lines=[{"body": ["一句"]}])
    del bad["value"]["answer"]
    r = client.post("/annotations/batch", json={"ops": [bad]})
    assert r.status_code == 400
    assert r.json()["detail"]["reasons"][0]["code"] == "bad_op" and "note 应等于" in r.text
    r = client.post("/annotations/batch", json={"ops": [_cut("c-pc-4", deny=True)]})
    assert r.status_code == 400
    [reason] = r.json()["detail"]["reasons"]
    assert (reason["code"], reason["cut"], reason["other"]) == ("annotated_cut_duplicate", "c-pc-4", "c-pc-3")
    r = client.post("/annotations/batch", json={"ops": [_cut("c-pc-4", seen=[], add=True,
                                                             start="2025-12-29", end="2026-01-05")]})
    assert r.status_code == 400 and "2025-12-31" in r.text
    assert sorted(p.name for p in adir.iterdir()) == files

    base = client.get("/annotations").json()["revs"]["feedback"]["f-pc-1"]
    r = client.post("/annotations/batch", json={"ops": [{"kind": "feedback", "id": "f-pc-1", "base": base,
                                                         "value": None}]})
    assert r.status_code == 200, r.text
    [chart] = r.json()["state"]["charts"]
    assert "feedback" not in chart and [c["id"] for c in chart["annotated_cuts"]] == ["c-pc-3"]


# ───────────── 反馈状态 GET /feedback/status、自上次以来的变化 GET /annotations/changes ─────────────
# mapping 文件改从临时目录读(<tmp>/mappings/<app>.yaml),不往 path2_apps/ 里写。

@pytest.fixture
def mapping_file(tmp_path, monkeypatch):
    """返回写 mapping 的函数 write(app, text);没写的 app 没有 mapping。"""
    from path2_web import mapping

    mdir = tmp_path / "mappings"
    mdir.mkdir()
    monkeypatch.setattr(mapping, "mapping_path", lambda mod: mdir / f"{mod.__name__.split('.')[-2]}.yaml")

    def write(app: str, text: str):
        (mdir / f"{app}.yaml").write_text(text, encoding="utf-8")
    return write


def _fb(oid, symbol, start, end, target="range", pattern="p", **extra):
    return {"kind": "feedback", "id": oid, "base": None,
            "value": {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only",
                      "app_ver": "0123456789abcdef", "start": start, "end": end, "target": target,
                      "source": "picked", "answer": "off_pattern", "nodes": ["bo"], **extra}}


@pytest.fixture
def fake_app(monkeypatch):
    """把状态接口跑 app 的两步换成合成买点:AAA 上有两族(各一个 hit,基准 event 是 bo),另有一个没进 hit 的 bo,
    NOPE 读不到行情。合成买点带上接口交来的基准 node,也带着各 node 的事件(切法记录的每版核对用;接口必须按
    nodes=True 取,否则 AppBuys 里没有它们)。返回每次跑 app 的参数记录(含基准 node)。"""
    from dataclasses import replace

    from path2_web.app_run import AppBuys, HitBuys, NoSymbol

    buys = {"AAA": AppBuys(families={"2025-11-10": (), "2025-12-01": ("2025-12-03", "2025-12-04")},
                           dates=tuple(pd.bdate_range("2025-11-03", "2025-12-31").strftime("%Y-%m-%d")),
                           hits=(HitBuys(spans=(("2025-11-12", "2025-11-12"),), buy_days=(),
                                         nodes={"bo": (("2025-11-12", "2025-11-12"),)}),
                                 HitBuys(spans=(("2025-12-02", "2025-12-02"),), buy_days=("2025-12-03", "2025-12-04"),
                                         nodes={"bo": (("2025-12-02", "2025-12-02"),)})),
                           ref_spans=(("2025-11-12", "2025-11-12"), ("2025-11-24", "2025-11-24"),
                                       ("2025-12-02", "2025-12-02")),
                           node_spans={"bo": (("2025-11-12", "2025-11-12"), ("2025-11-24", "2025-11-24"),
                                              ("2025-12-02", "2025-12-02"))},
                           node_names=("bo", "pk"))}
    calls: list = []

    def run_app(mod, cfg, symbol, start, end, params, label_horizon=20):
        calls.append((mod.__name__, symbol, start, end, label_horizon))
        if symbol not in buys:
            raise NoSymbol(f"pkl not found: {symbol}")
        return symbol, None, {"end_node": "bo"}

    def app_buys(res, win, end_node, reference=None, nodes=False):
        calls.append(("reference", reference))
        b = replace(buys[res], reference=reference)
        return b if nodes else replace(b, hits=tuple(replace(h, nodes={}) for h in b.hits), node_spans={},
                                        node_names=())

    monkeypatch.setattr("path2_web.api.run_app", run_app)
    monkeypatch.setattr("path2_web.api.app_buys", app_buys)
    return calls


def _ran(calls: list) -> list:
    """fake_app 记下的跑 app 的那几次(不含基准 node 的记录)。"""
    return [c for c in calls if c[0] != "reference"]


def _ref(*days):
    """整族反馈存下的基准 event 起止(基准 node bo,每天一段)。"""
    return {"node": "bo", "spans": [[d, d] for d in days]}


def test_feedback_status_three_states_tags_and_order(snapshot, adir, mapping_file, fake_app):
    """各状态各一例(point / range / family 的 matched、unjudged、unmatched、基准 node 对不上),挂「定义改过」的
    matched 不算朱红,读不到行情的股票那一条 status 为 null、days 为 null、其余照常;别的 pattern 的反馈不在内。
    页面上给 matched / unjudged / unmatched:基准 node 对不上的并进 unmatched,会话给它挂了标签的照样带标签
    (毛病还在);已经不买的(f-pc-2)、还没评的(f-pc-9)即使会话段里留着标签也不带。
    逐天判断从 mapping 会话段 verdicts 来(日期不加引号也认):同一次形状上范围外在买的日子,用户说还算的朱红
    (f-pc-7),没评过的 unjudged(f-pc-9),说不算的不计(f-pc-10 形状还认得出 → unmatched);days 写出按天拆开的来由。
    按朱红、unjudged 与不买了却挂着标签的、其余排。
    跑 app 的区间是全历史到训练段末日、label_horizon 20(与 compare 的图一致);基准 node 照 mapping 声明的交给取数。"""
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n"
                            "session:\n"
                            "  conditions:\n"      # f-pc-5 的 redefined 要他现在还说着不再作数(账本 counts 为 no)
                            "  - {where: none, from: [f-pc-5], state: \"noted 2026-12-01 用户同意不再作数（f-pc-5）：「这条不算了」\"}\n"
                            "  tags: {f-pc-5: redefined, f-pc-3: for_tuning, f-pc-2: unhandled, f-pc-9: unhandled}\n"
                            "  verdicts:\n"
                            "    f-pc-7: {upheld: [2025-12-03, 2025-12-04], cleared: []}\n"
                            "    f-pc-10: {cleared: ['2025-12-03', '2025-12-04']}\n")
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, [
        _fb("f-pc-1", "AAA", "2025-12-03", "2025-12-03", target="point",
            reference=_ref("2025-12-02")),                                          # 当天有买点 → matched
        _fb("f-pc-2", "AAA", "2025-12-08", "2025-12-10",
            reference=_ref("2025-11-12")),                                          # 范围里没有、形状还在不买 → unmatched
        _fb("f-pc-3", "AAA", "2025-12-10", "2025-12-12", target="family",
            family_start="2025-11-20", reference=_ref("2025-11-20")),               # 基准 node 对不上 → 显示 unmatched
        _fb("f-pc-4", "AAA", "2025-12-15", "2025-12-16", target="family",
            family_start="2025-11-10", reference=_ref("2025-11-12")),               # 同一次形状还在、不买 → unmatched
        _fb("f-pc-5", "AAA", "2025-12-04", "2025-12-04", target="point",
            reference=_ref("2025-12-02")),                                          # matched,但定义改过
        _fb("f-pc-6", "NOPE", "2025-12-04", "2025-12-04", target="point",
            reference=_ref("2025-12-02")),                                          # 读不到行情
        _fb("f-pc-7", "AAA", "2025-12-20", "2025-12-22", target="family",
            family_start="2025-12-01", reference=_ref("2025-12-02")),               # 同一次形状在买、记了还算 → matched
        _fb("f-pc-8", "AAA", "2025-12-03", "2025-12-03", target="point", pattern="q",
            reference=_ref("2025-12-02")),                                          # 别的 pattern
        _fb("f-pc-9", "AAA", "2025-12-23", "2025-12-24", target="family",
            family_start="2025-12-01", reference=_ref("2025-12-02")),               # 同一次形状在买、没评 → unjudged
        _fb("f-pc-10", "AAA", "2025-12-25", "2025-12-26", target="family",
            family_start="2025-12-01", reference=_ref("2025-12-02")),               # 同一次形状在买、记了不算 → unmatched
    ])
    from path2_web.app_version import app_ver
    import path2_apps.bo_only.dag_spec as bo_only

    body = _client(snapshot, adir).get("/feedback/status", params={"pattern": "p"}).json()
    assert (body["app"], body["app_ver"], body["reason"]) == ("bo_only", app_ver(bo_only), None)
    got = [(i["id"], i["status"], i["tag"], i["red"]) for i in body["items"]]
    assert got == [("f-pc-1", "matched", None, True), ("f-pc-7", "matched", None, True),
                   ("f-pc-3", "unmatched", "for_tuning", False), ("f-pc-9", "unjudged", None, False),
                   ("f-pc-5", "matched", "redefined", False), ("f-pc-2", "unmatched", None, False),
                   ("f-pc-4", "unmatched", None, False), ("f-pc-10", "unmatched", None, False),
                   ("f-pc-6", None, None, False)]
    reasons = {i["id"]: i["reason"] for i in body["items"]}
    assert "NOPE" in reasons.pop("f-pc-6") and set(reasons.values()) == {None}
    days = {i["id"]: i["days"] for i in body["items"]}
    two = ["2025-12-03", "2025-12-04"]
    assert days["f-pc-6"] is None
    # 一天的反馈存了形状起止:同一次形状上范围外在买的 12-04 进 unjudged,状态取最重的 matched
    assert days["f-pc-1"] == {"in_range": ["2025-12-03"], "upheld": [], "unjudged": ["2025-12-04"], "cleared": [],
                              "pos_sample": [], **NO_SKILL}
    assert days["f-pc-7"] == {"in_range": [], "upheld": two, "unjudged": [], "cleared": [], "pos_sample": [],
                              **NO_SKILL}
    assert days["f-pc-9"] == {"in_range": [], "upheld": [], "unjudged": two, "cleared": [], "pos_sample": [],
                              **NO_SKILL}
    assert days["f-pc-10"] == {"in_range": [], "upheld": [], "unjudged": [], "cleared": two, "pos_sample": [],
                               **NO_SKILL}
    assert sorted(set(_ran(fake_app))) == [("path2_apps.bo_only.dag_spec", s, "1900-01-01", TRAIN_END, 20)
                                           for s in ("AAA", "NOPE")]
    assert ("reference", "bo") in fake_app


def test_feedback_status_cache_by_app_version(snapshot, adir, mapping_file, fake_app, monkeypatch):
    """同一版 app 再问一次不再跑 app;app 换了版本(app_ver 变)重跑;mapping 换了基准 node(不进 app_ver)也重跑,
    存的是别的基准 node 的整族反馈随之记 lost(页面上 unmatched)。读不到行情的股票不进缓存。"""
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, [
        _fb("f-pc-1", "AAA", "2025-12-03", "2025-12-03", target="point", reference=_ref("2025-12-02")),
        _fb("f-pc-2", "AAA", "2025-12-08", "2025-12-10", reference=_ref("2025-11-12")),
        _fb("f-pc-3", "AAA", "2025-12-20", "2025-12-22", target="family", family_start="2025-12-01",
            reference=_ref("2025-12-02"))])
    client = _client(snapshot, adir)

    def status():
        body = client.get("/feedback/status", params={"pattern": "p"}).json()
        return body, {i["id"]: i["status"] for i in body["items"]}
    first, st = status()
    assert len(_ran(fake_app)) == 1 and st["f-pc-3"] == "unjudged"
    assert status()[0] == first
    assert len(_ran(fake_app)) == 1
    monkeypatch.setattr("path2_web.api.app_ver", lambda mod: "ffffffffffffffff")
    body, _ = status()
    assert len(_ran(fake_app)) == 2 and body["app_ver"] == "ffffffffffffffff"
    mapping_file("bo_only", "pattern: p\nreference: pk\nfeatures: {w-pc-1: bo}\n")
    _, st = status()
    assert len(_ran(fake_app)) == 3 and fake_app[-1] == ("reference", "pk")
    assert st == {"f-pc-1": "matched", "f-pc-2": "unmatched", "f-pc-3": "unmatched"}


def test_feedback_status_verdicts_reread_and_bad_ledger_counts_as_none(snapshot, adir, mapping_file, fake_app):
    """逐天判断每次请求都重读 mapping(会话改了账本,页面重取就变,不用重跑 app);会话段写坏了(同一天既还算又不算)
    当没有逐天判断,状态照常给。"""
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, [
        _fb("f-pc-1", "AAA", "2025-12-20", "2025-12-22", target="family", family_start="2025-12-01",
            reference=_ref("2025-12-02"))])
    client = _client(snapshot, adir)

    def status():
        return {i["id"]: (i["status"], i["red"]) for i in client.get("/feedback/status", params={"pattern": "p"}).json()["items"]}
    head = "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n"
    mapping_file("bo_only", head)
    assert status() == {"f-pc-1": ("unjudged", False)}
    mapping_file("bo_only", head + "session: {verdicts: {f-pc-1: {upheld: [2025-12-03]}}}\n")
    assert status() == {"f-pc-1": ("matched", True)}
    mapping_file("bo_only", head + "session: {verdicts: {f-pc-1: {upheld: [2025-12-03], cleared: [2025-12-03]}}}\n")
    assert status() == {"f-pc-1": ("unjudged", False)}
    assert len(_ran(fake_app)) == 1


def test_feedback_status_counts_the_users_pos_samples(snapshot, adir, mapping_file, fake_app):
    """用户自己的正样本日从同一份现读的标注里取(这个 pattern、这只股票、judgment 为 pos,只取当天):同一次形状上
    范围外还没评、正好是正样本日的那天进 pos_sample、不计;全被正样本日和「不算」吃掉时 unmatched、不朱红、排在后面;
    范围里的正样本照旧 matched;说过「还算」的照旧朱红;负样本、别的 pattern 的正样本不算。样本删掉后,那天
    下次请求就回到 unjudged(不写账本,不用会话撤回)。"""
    pc = {"annotation_dir": str(adir), "machine": "pc"}
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n"
                            "session:\n"
                            "  verdicts:\n"
                            "    f-pc-2: {cleared: [2025-12-03]}\n"
                            "    f-pc-4: {upheld: [2025-12-04]}\n")
    store.append_batch(pc, [
        _fb("f-pc-1", "AAA", "2025-12-20", "2025-12-22", target="family", family_start="2025-12-01",
            reference=_ref("2025-12-02")),                                  # 12-04 是正样本日,12-03 还没评
        _fb("f-pc-2", "AAA", "2025-12-23", "2025-12-24", target="family", family_start="2025-12-01",
            reference=_ref("2025-12-02")),                                  # 12-03 不算、12-04 正样本日 → unmatched
        _fb("f-pc-3", "AAA", "2025-12-04", "2025-12-04", target="point",
            reference=_ref("2025-12-02")),                                  # 正样本在范围里 → 照旧 matched
        _fb("f-pc-4", "AAA", "2025-12-25", "2025-12-26", target="family", family_start="2025-12-01",
            reference=_ref("2025-12-02")),                                  # 12-04 说过还算 → 照旧朱红
        _pos("s-pc-5", "2025-12-04"),
        _pos("s-pc-6", "2025-12-03", judgment="neg"),                       # 负样本不算
        _pos("s-pc-7", "2025-12-03", pattern="q")])                         # 别的 pattern 不算
    client = _client(snapshot, adir)

    def ask():
        items = client.get("/feedback/status", params={"pattern": "p"}).json()["items"]
        return [(i["id"], i["status"], i["red"]) for i in items], {i["id"]: i["days"] for i in items}
    got, days = ask()
    assert got == [("f-pc-3", "matched", True), ("f-pc-4", "matched", True), ("f-pc-1", "unjudged", False),
                   ("f-pc-2", "unmatched", False)]
    assert days["f-pc-1"] == {"in_range": [], "upheld": [], "unjudged": ["2025-12-03"], "cleared": [],
                              "pos_sample": ["2025-12-04"], **NO_SKILL}
    assert days["f-pc-2"] == {"in_range": [], "upheld": [], "unjudged": [], "cleared": ["2025-12-03"],
                              "pos_sample": ["2025-12-04"], **NO_SKILL}
    assert days["f-pc-3"] == {"in_range": ["2025-12-04"], "upheld": [], "unjudged": ["2025-12-03"], "cleared": [],
                              "pos_sample": [], **NO_SKILL}
    assert days["f-pc-4"] == {"in_range": [], "upheld": ["2025-12-04"], "unjudged": ["2025-12-03"], "cleared": [],
                              "pos_sample": [], **NO_SKILL}

    rev = store.read_annotations(pc)["revs"]["sample"]["s-pc-5"]
    store.append_batch(pc, [{"kind": "sample", "id": "s-pc-5", "base": rev, "value": None}])   # 删掉正样本
    got, days = ask()
    assert dict((i, s) for i, s, _ in got) == {"f-pc-1": "unjudged", "f-pc-2": "unjudged", "f-pc-3": "matched",
                                               "f-pc-4": "matched"}
    assert days["f-pc-1"]["unjudged"] == ["2025-12-03", "2025-12-04"] and days["f-pc-1"]["pos_sample"] == []
    assert days["f-pc-2"]["unjudged"] == ["2025-12-04"] and days["f-pc-2"]["pos_sample"] == []
    assert len(_ran(fake_app)) == 1                                        # 换样本不用重跑 app


def _bo_cut(oid, symbol, node, seen, pattern="p", **extra):
    """一份切法记录:bo_only 上的,股票、node、见到的段、pattern 自定;extra 给 start / end / ref 等。"""
    return {"kind": "annotated_cut", "id": oid, "base": None,
            "value": {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only",
                      "app_ver": "0123456789abcdef", "node": node, "seen": seen, **extra}}


def test_feedback_status_joins_cuts_and_reports_their_facts(snapshot, adir, mapping_file, fake_app):
    """认同一次形状时并上同一份标注里的切法记录:f-pc-1 存下的 11-20 当前没有基准 event(不并上是 lost,页面上
    unmatched),用户对基准 node bo 的切法记录把那段拨到 12-02,和在买的那个 hit 共用 K 线 → unjudged、日子是 12-03、
    12-04。接口顺带给出这个 pattern 每份切法记录的核对事实(不论挂没挂反馈),按股票排;读不到行情的那只 check 为
    null、原因写明;别的 pattern 的切法记录不在内。只有切法记录、没有反馈的股票也跑 app。"""
    pc = {"annotation_dir": str(adir), "machine": "pc"}
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    store.append_batch(pc, [
        _fb("f-pc-1", "AAA", "2025-12-10", "2025-12-12", target="family", family_start="2025-11-20",
            reference=_ref("2025-11-20")),
        _bo_cut("c-pc-2", "AAA", "bo", [["2025-11-20", "2025-11-20"]], end="2025-12-02",
                ref=["2025-11-20", "2025-11-20"]),
        _bo_cut("c-pc-3", "NOPE", "bo", [["2025-12-02", "2025-12-02"]], start="2025-12-01"),
        _bo_cut("c-pc-4", "AAA", "pk", [["2025-12-02", "2025-12-02"]], pattern="q", start="2025-12-01")])
    client = _client(snapshot, adir)
    body = client.get("/feedback/status", params={"pattern": "p"}).json()
    assert [(i["id"], i["status"], i["days"]["unjudged"]) for i in body["items"]] == \
        [("f-pc-1", "unjudged", ["2025-12-03", "2025-12-04"])]
    assert [(c["id"], c["symbol"], c["reason"] is None) for c in body["cuts"]] == \
        [("c-pc-2", "AAA", True), ("c-pc-3", "NOPE", False)]
    aaa, nope = body["cuts"]
    # 用户那段 11-20～12-02 里有两段 bo:hit 用的 12-02,和没进 hit 的候选 11-24 → 一段被切成几段;各头只报 hit 的
    assert aaa["check"]["kind"] == "split" and aaa["check"]["span"] == ["2025-11-20", "2025-12-02"]
    assert aaa["check"]["groups"] == [{"spans": [["2025-12-02", "2025-12-02"]], "hits": [1]},
                                      {"spans": [["2025-11-24", "2025-11-24"]], "hits": []}]
    assert aaa["check"]["ends"] == {"end": {"user": "2025-12-02", "app": [{"hit": 1, "day": "2025-12-02", "diff": 0}],
                                            "varied": False}}
    assert nope["check"] is None and "NOPE" in nope["reason"]
    assert sorted(set(_ran(fake_app))) == [("path2_apps.bo_only.dag_spec", s, "1900-01-01", TRAIN_END, 20)
                                           for s in ("AAA", "NOPE")]

    # 只有切法记录、没有反馈:照样跑 app、给出事实;没有可用 mapping 时 cuts 为空
    store.append_batch(pc, [{"kind": "feedback", "id": "f-pc-1", "base": store.read_annotations(pc)["revs"]
                             ["feedback"]["f-pc-1"], "value": None}])
    only = client.get("/feedback/status", params={"pattern": "p"}).json()
    assert only["items"] == [] and [c["id"] for c in only["cuts"]] == ["c-pc-2", "c-pc-3"]
    assert only["cuts"][0]["check"] == aaa["check"]
    assert client.get("/feedback/status", params={"pattern": "z"}).json()["cuts"] == []


def test_feedback_status_without_usable_mapping(snapshot, adir, mapping_file, fake_app):
    """没有 mapping、mapping 有问题、两个 app 写了同一个 pattern:app 为 null、没有条目、写明原因,不跑 app。"""
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_fb("f-pc-1", "AAA", "2025-12-03", "2025-12-03", target="point", reference=_ref("2025-12-02"))])
    client = _client(snapshot, adir)

    def ask():
        return client.get("/feedback/status", params={"pattern": "p"}).json()
    body = ask()
    assert (body["app"], body["app_ver"], body["items"]) == (None, None, []) and "p" in body["reason"]
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: nope}\n")
    assert ask()["app"] is None and "node not in app" in ask()["reason"]
    mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: bo}\n")                       # 没写基准 node
    assert ask()["app"] is None and "reference must name" in ask()["reason"]
    mapping_file("bo_only", "pattern: p\nreference: nope\nfeatures: {w-pc-1: bo}\n")     # 指向不存在的 node
    assert ask()["app"] is None and "reference node not in app" in ask()["reason"]
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    mapping_file("new_step", "pattern: p\nreference: step\nfeatures: {w-pc-1: plateau}\n")
    assert ask()["app"] is None and "several apps" in ask()["reason"]
    assert fake_app == []


def test_preview_and_status_carry_the_same_app_ver(snapshot, adir, mapping_file):
    """单股预览的 scan 元信息带 app_ver(前端存反馈时记进记录),与状态接口给的是同一个值;真跑 bo_only。"""
    from path2_web.app_version import app_ver
    import path2_apps.bo_only.dag_spec as bo_only

    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_fb("f-pc-1", "AAA", "2025-12-03", "2025-12-03", target="point", reference=_ref("2025-12-02"))])
    client = _client(snapshot, adir)
    r = client.get("/preview", params={"pattern_id": "bo_only", "symbol": "AAA", "start": "1900-01-01",
                                       "end": TRAIN_END, "label_horizon": 20})
    assert r.status_code == 200, r.text
    assert r.json()["scan"]["app_ver"] == app_ver(bo_only)
    body = client.get("/feedback/status", params={"pattern": "p"}).json()
    assert body["app_ver"] == app_ver(bo_only)
    [item] = body["items"]
    assert item["status"] in ("matched", "unmatched") and item["reason"] is None


def _pos(oid, date, members=(), pattern="p", judgment="pos", base=None):
    return {"kind": "sample", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAA", "date": date, "pattern": pattern, "judgment": judgment,
                      "members": list(members)}}


def test_changes_since_session_snapshot(snapshot, adir, mapping_file):
    """定格 {pc: 1} 之后的修改:改判、新增样本、成员框挪边、pattern 定义改动都报出来;since 是定格的 seen。"""
    pc = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(pc, [{"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "旧"}},
                            _box("b-pc-1", "2025-12-01", "2025-12-05"),
                            _pos("s-pc-2", "2025-12-08", ["b-pc-1"])])
    revs = store.read_annotations(pc)["revs"]
    store.append_batch(pc, [
        {"kind": "pattern", "id": "p", "base": revs["pattern"]["p"], "value": {"name": "p", "definition": "新"}},
        _box("b-pc-1", "2025-12-02", "2025-12-05", base=revs["box"]["b-pc-1"]),
        _pos("s-pc-2", "2025-12-08", ["b-pc-1"], judgment="neg", base=revs["sample"]["s-pc-2"]),
        _pos("s-pc-3", "2025-12-10")])
    mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: bo}\n"
                            "session: {snapshot: {seen: {pc: 1}, samples: [s-pc-2]}}\n")
    body = _client(snapshot, adir).get("/annotations/changes", params={"pattern": "p"}).json()
    assert body["since"] == {"pc": 1} and body["reason"] is None
    assert [(c["kind"], c["id"], c["change"]) for c in body["changes"]] == [
        ("pattern", "p", "definition"), ("sample", "s-pc-2", "judgment"), ("sample", "s-pc-3", "added"),
        ("box", "b-pc-1", "start")]


def test_changes_fold_the_standardize_batch_into_one_item(snapshot, adir, mapping_file):
    """定格之后写进的旧反馈标准化那一批(配置 standardized_batches 点名的标注批次):归成一项排在最前,那一批的结构改动
    不逐条报;之后新加的样本照常报。配置没点名这一批时照常逐条报(对照);账本里记的那句不再算数;配置点名的批次不在
    标注目录里(换了一份标注)时照常逐条报、不出错。"""
    pc = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(pc, [_fb("f-pc-1", "AAA", "2025-12-08", "2025-12-08", target="point", note="放量太久",
                                issue="i-pc-1", reference=_ref("2025-12-08"))])
    cur = {**store.read_annotations(pc)["state"]["charts"][0]["feedback"][0], "symbol": "AAA"}
    v = {k: x for k, x in cur.items() if k != "issue"}
    v["lines"] = [{"body": [{"atom": "放量太久"}], "nodes": [{"node": "bo", "seen": [["2025-12-08", "2025-12-08"]],
                                                         "ver": "0123456789abcdef"}], "issue": "i-pc-1"}]
    batch = store.append_batch(pc, [{"kind": "feedback", "id": "f-pc-1",
                                     "base": store.read_annotations(pc)["revs"]["feedback"]["f-pc-1"], "value": v}])
    store.append_batch(pc, [_pos("s-pc-2", "2025-12-10")])
    row = f'{{where: none, from: [f-pc-1], state: "noted 2026-12-01 旧反馈换成新写法：批次 {batch[:-5]}；表 t.json"}}'
    client = _client(snapshot, adir, standardized_batches=[{"batch": batch[:-5], "table": "t.json", "date": "2026-12-01"}])
    mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: bo}\nsession: {snapshot: {seen: {pc: 1}, samples: []}}\n")
    body = client.get("/annotations/changes", params={"pattern": "p"}).json()
    assert body["changes"][0] == {"kind": "standardize", "id": batch[:-5], "change": "standardized", "date": "2026-12-01",
                                  "table": "t.json", "records": ["f-pc-1"]}
    assert [(c["kind"], c["id"], c["change"]) for c in body["changes"][1:]] == [("sample", "s-pc-2", "added")]
    mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: bo}\n"     # 只有账本记了那一句、配置没点名:不认
                            f"session:\n  snapshot: {{seen: {{pc: 1}}, samples: []}}\n  conditions:\n    - {row}\n")
    body = _client(snapshot, adir).get("/annotations/changes", params={"pattern": "p"}).json()
    assert ("feedback", "f-pc-1", "atom_added") in [(c["kind"], c["id"], c["change"]) for c in body["changes"]]
    gone = [{"batch": "pc-20990101T000000.000Z-99", "table": "t.json", "date": "2099-01-01"}]   # 点名的批次不在标注目录里
    body = _client(snapshot, adir, standardized_batches=gone).get("/annotations/changes", params={"pattern": "p"}).json()
    assert ("feedback", "f-pc-1", "atom_added") in [(c["kind"], c["id"], c["change"]) for c in body["changes"]]


def test_changes_without_snapshot(snapshot, adir, mapping_file):
    """没有定格时 since 为 null、没有变化、写明原因:没有 mapping、没有会话段、会话段写坏了、会话段里没有 snapshot。
    mapping 自身的问题(node 不在 app 里)不妨碍读定格。"""
    client = _client(snapshot, adir)

    def ask():
        return client.get("/annotations/changes", params={"pattern": "p"}).json()
    body = ask()
    assert body["since"] is None and body["changes"] == [] and "no app" in body["reason"]
    for text, why in (("", "no session snapshot"), ("session: {tags: {f-pc-1: accepted}}\n", "no session snapshot"),
                      ("session: {snapshot: {seen: {pc: -1}, samples: []}}\n", "session.snapshot.seen")):
        mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: bo}\n" + text)
        body = ask()
        assert body["since"] is None and body["changes"] == [] and why in body["reason"]
    mapping_file("bo_only", "pattern: p\nfeatures: {w-pc-1: nope}\nsession: {snapshot: {seen: {pc: 0}, samples: []}}\n")
    assert ask() == {"since": {"pc": 0}, "changes": [], "reason": None}


def test_feedback_status_missing_data_dir_is_503(adir, mapping_file, tmp_path):
    """行情目录整个不在:整体 503(同单股预览),不是逐条 status null;真跑 bo_only,不换替身。"""
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_fb("f-pc-1", "AAA", "2025-12-03", "2025-12-03", target="point", reference=_ref("2025-12-02"))])
    r = _client(tmp_path / "no_such_dir", adir).get("/feedback/status", params={"pattern": "p"})
    assert r.status_code == 503 and "no_such_dir" in r.json()["detail"]


def test_new_keys_pass_through_the_save_and_read_routes(snapshot, adir):
    """存储新接住的三样(退出、特征上的自动匹配开关、pattern 定义里的引用)经保存接口写进去、读接口原样带出;
    形状不对的回 400,原因带 message_bi,一个文件都不写。"""
    client = _client(snapshot, adir)
    lines = [{"body": ["右侧", {"atom": "站上新平台"}]}, {"body": ["大涨幅，", {"exit": "放量"}]}]
    ops = [{"kind": "feature", "id": "w-pc-1", "base": None,
            "value": {"id": "w-pc-1", "name": "放量", "definition": "1. 持续放量", "auto_match": False,
                      "definition_exits": [{"line": "1. 持续放量", "line_nth": 0, "text": "放量", "nth": 0}]}},
           {"kind": "pattern", "id": "new_step", "base": None,
            "value": {"name": "new_step", "definition": "右侧站上新平台\n大涨幅，放量", "definition_lines": lines}}]
    r = client.post("/annotations/batch", json={"ops": ops})
    assert r.status_code == 200, r.json()
    st = client.get("/annotations").json()["state"]
    assert st["features"] == [ops[0]["value"]]
    assert st["patterns"] == [ops[1]["value"]]
    files = sorted(p.name for p in adir.iterdir())
    bad = {**ops[1], "base": client.get("/annotations").json()["revs"]["pattern"]["new_step"],
           "value": {**ops[1]["value"], "definition": "别的字"}}
    r = client.post("/annotations/batch", json={"ops": [bad]})
    assert r.status_code == 400
    [reason] = r.json()["detail"]["reasons"]
    assert reason["code"] == "bad_op" and "definition 应等于" in reason["message_bi"]["zh"] and reason["message_bi"]["en"]
    assert sorted(p.name for p in adir.iterdir()) == files


def test_name_history_through_the_routes(snapshot, adir):
    """名字历史经读路由带出(保存回来的读结果同样带):建「企稳」、在三处反馈的原话里标它、改名「稳住」(三处一起换)、
    再照约定的那一批并进「平台」,读出它以前叫过「企稳」「稳住」、并进了「平台」(FU-V2 的例子)。"""
    client = _client(snapshot, adir)

    def feature(oid, name, base=None):
        return {"kind": "feature", "id": oid, "base": base, "value": None if name is None else {"id": oid, "name": name}}

    def mentions(name, revs=None):
        out = []
        for fid, day in (("f-pc-3", "2025-12-01"), ("f-pc-4", "2025-12-02"), ("f-pc-5", "2025-12-03")):
            op = _feedback(fid, day, day, base=(revs or {}).get(fid), note=f"回踩之后{name}",
                           lines=[{"body": ["回踩之后", {"atom": name}]}])
            del op["value"]["answer"], op["value"]["nodes"]
            out.append(op)
        return out

    assert client.post("/annotations/batch", json={"ops": [feature("w-pc-1", "企稳"), feature("w-pc-2", "平台"),
                                                           *mentions("企稳")]}).status_code == 200
    revs = client.get("/annotations").json()["revs"]
    r = client.post("/annotations/batch", json={"ops": [feature("w-pc-1", "稳住", revs["feature"]["w-pc-1"]),
                                                        *mentions("稳住", revs["feedback"])]})
    assert r.json()["name_history"] == {"features": [{"id": "w-pc-1", "former_names": ["企稳"]}],
                                        "by_name": {"企稳": ["w-pc-1"]}}
    revs = r.json()["revs"]
    r = client.post("/annotations/batch", json={"ops": [feature("w-pc-1", None, revs["feature"]["w-pc-1"]),
                                                        *mentions("平台", revs["feedback"])]})
    assert r.status_code == 200, r.text
    want = {"features": [{"id": "w-pc-1", "former_names": ["企稳", "稳住"], "deleted": True, "survivor": "w-pc-2"}],
            "by_name": {}}
    assert r.json()["name_history"] == client.get("/annotations").json()["name_history"] == want


# ---------------------------------------------------------------- 题:GET /questions;题带出的作答进反馈状态

def test_questions_route_projects_question_files(snapshot, adir, tmp_path):
    """GET /questions 只读投影轮次目录(配置的 rounds_dir)里的全部题,按 pattern、rank 排;读不出的文件进 problems;
    目录不存在就是空的;接口不写任何文件。"""
    rounds = tmp_path / "rounds"
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    assert client.get("/questions").json() == {"questions": [], "chat_answers": [], "outdated": [], "ended": [], "problems": [],
                                               "problems_bi": []}
    b = placed(rounds, "p", {"symbol": "AAA", "date": "2025-12-03", "unannotated": True, "rank": 2}, machine="pc")
    a = placed(rounds, "p", {"symbol": "AAA", "date": "2025-12-04", "unannotated": False, "about": "放量够不够"},
                machine="pc")
    (rounds / "p" / "questions" / "2026-12-14-q-pc-9.json").write_text("{", encoding="utf-8")
    before = sorted(p.name for p in (rounds / "p" / "questions").iterdir())
    body = client.get("/questions").json()
    assert body["questions"] == [a, b] and len(body["problems"]) == 1
    (zh,), (pair,) = body["problems"], body["problems_bi"]                  # 原字段 = 两版里的中文版
    assert zh == pair["zh"] and zh.startswith("p/questions/2026-12-14-q-pc-9.json：读不出")
    assert pair["en"].startswith("p/questions/2026-12-14-q-pc-9.json: 读不出")
    assert sorted(p.name for p in (rounds / "p" / "questions").iterdir()) == before


def test_questions_route_says_what_replaced_a_question(snapshot, adir, tmp_path):
    """GET /questions 另带 ended:撤下的题不在 questions 里,换成新题的写明是哪道,接替的又换过的写现在还摆着的那道;别的只列题号。"""
    rounds = tmp_path / "rounds"
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    old, mid, new, gone = (placed(rounds, "p", {"symbol": "AAA", "date": d, "unannotated": False}, machine="pc")
                      for d in ("2025-12-02", "2025-12-03", "2025-12-04", "2025-12-05"))
    from path2_web.annotation import questions as Q
    Q.end_question(rounds, "p", old["id"], Q.REPLACED, {"by": mid["id"]}, machine="pc")
    Q.end_question(rounds, "p", mid["id"], Q.REPLACED, {"by": new["id"]}, machine="pc")
    Q.end_question(rounds, "p", gone["id"], Q.OUTDATED, {"refs": ["f-pc-1"]}, machine="pc")
    body = client.get("/questions").json()
    assert [q["id"] for q in body["questions"]] == [new["id"]]
    assert sorted(body["ended"], key=lambda x: x["question"]) == [
        {"pattern": "p", "question": old["id"], "by": new["id"]}, {"pattern": "p", "question": mid["id"], "by": new["id"]},
        {"pattern": "p", "question": gone["id"]}]


def test_questions_route_lists_outdated(snapshot, adir, tmp_path):
    """GET /questions 另带 outdated:引的标注后来被他改过的题,各条过没过时、改成了什么、整道还摆不摆;没过时的题不列;标注
    读不出时为空、题照列。"""
    from path2_web.annotation import question_refs as R
    rounds = tmp_path / "rounds"
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    fb = {"id": "f-pc-1", "symbol": "AAA", "pattern": "p", "app_id": "a", "app_ver": "v", "start": "2025-12-03",
          "end": "2025-12-03", "target": "point", "source": "picked", "note": "放量不够大",
          "reference": {"node": "bo", "spans": [["2025-12-01", "2025-12-02"]]}}
    write = lambda base, year, **kw: store.append_batch(   # noqa: E731
        cfg, [{"kind": "feedback", "id": "f-pc-1", "base": base, "value": {**fb, **kw}}],
        now=dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
    write(None, 2026)
    ask = lambda rows: placed(rounds, "p", {   # noqa: E731
        "type": "escalation", "topic": "还在买", "text": "{asked} 差在哪？", "options": ["甲", "乙"], "recommendation": "a",
        "symbol": "AAA", "date": "2025-12-03", "app": "在买", "items": R.build(rows, "p", store.record_history(cfg))[0]}, machine="pc")
    whole, part = ask([{"ref": "f-pc-1"}]), ask([{"ref": "f-pc-1"}, {"chart": "AAA 2025-12-04"}])
    ask([{"chart": "AAA 2025-12-05"}])
    assert client.get("/questions").json()["outdated"] == []
    write(store.read_annotations(cfg)["revs"]["feedback"]["f-pc-1"], 2099, note="平台超涨")
    body = client.get("/questions").json()["outdated"]
    assert [(x["pattern"], x["question"], x["gone"]) for x in body] == [("p", whole["id"], True), ("p", part["id"], False)]
    first, chart = body[1]["items"]
    side = lambda words: {"start": "2025-12-03", "end": "2025-12-03", "target": "point", "lines": [{"body": words}]}   # noqa: E731
    assert (first["ref"], first["outdated"], first["was"], first["now"]) == ("f-pc-1", True, side("放量不够大"), side("平台超涨"))
    assert chart["outdated"] is False and "now" not in chart
    (adir / "pc-20991231T000000.000Z-99.json").write_text("{", encoding="utf-8")
    body = client.get("/questions").json()
    assert body["outdated"] == [] and len(body["questions"]) == 3


def test_questions_route_lists_answers_said_in_chat(snapshot, adir, tmp_path, mapping_file):
    """GET /questions 另带 chat_answers:写了这个 pattern 的 app 的账本里,会话在对话里替他记下的作答(answer <题号>),
    页面拿它把这几道当答过、翻看时显示他答的是什么;账本写坏了为空,题照常列。"""
    rounds = tmp_path / "rounds"
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    a = placed(rounds, "p", {"symbol": "AAA", "date": "2025-12-03", "unannotated": False}, machine="pc")
    b = placed(rounds, "p", {"symbol": "AAA", "date": "2025-12-04", "unannotated": False}, machine="pc")
    head = "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n"
    mapping_file("bo_only", head + "session:\n  format: 2\n  user:\n    places:\n"
                 f"      answer {b['id']}: {{value: 'no', quote: 这天不该买, at: '2026-12-14T10:00:00Z'}}\n")
    body = client.get("/questions").json()
    assert [q["id"] for q in body["questions"]] == [a["id"], b["id"]]
    assert body["chat_answers"] == [{"pattern": "p", "question": b["id"], "value": "no", "at": "2026-12-14T10:00:00Z",
                                     "note": "这天不该买"}]
    mapping_file("bo_only", head + "session: {format: 99}\n")
    body = client.get("/questions").json()
    assert body["chat_answers"] == [] and len(body["questions"]) == 2


def test_feedback_status_includes_asked_no_but_not_asked_yes(snapshot, adir, mapping_file, fake_app):
    """题带出的作答里答「不是」的是他的反馈,照常判状态;答「是」的不在内。"""
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")

    def asked(oid, answer, question):
        op = _fb(oid, "AAA", "2025-12-03", "2025-12-03", target="point", reference=_ref("2025-12-02"))
        v = op["value"]
        del v["nodes"]
        v.update(source="asked", answer=answer, question=question)
        return op

    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [asked("f-pc-1", "neg", "q-pc-1"), asked("f-pc-2", "pos", "q-pc-2")])
    body = _client(snapshot, adir).get("/feedback/status", params={"pattern": "p"}).json()
    assert [(i["id"], i["status"], i["red"]) for i in body["items"]] == [("f-pc-1", "matched", True)]


# ---------------------------------------------------------------- 说明:GET /remarks

def test_remarks_route_projects_remark_files(snapshot, adir, tmp_path):
    """GET /remarks 只读投影轮次目录里还贴着的说明(已撤回的不在);读不出的文件进 problems 与两版 problems_bi;
    目录不存在就是空的;接口不写任何文件。"""
    from path2_web.annotation import remarks as RA
    rounds = tmp_path / "rounds"
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    assert client.get("/remarks").json() == {"remarks": [], "problems": [], "problems_bi": []}
    f = RA.Facts(pattern="p", samples={"s-pc-1": {"id": "s-pc-1", "symbol": "AAA", "date": "2025-12-03",
                                                  "judgment": "pos"}})
    a = written(rounds, "p", {"round": "2026-12-14-1", "kind": "remark", "sample": "s-pc-1", "text": "两种对不上"}, f,
                 machine="pc")
    b = written(rounds, "p", {"round": "2026-12-14-1", "kind": "remark", "symbol": "AAA", "date": "2025-12-04",
                               "text": "辅证没够线"}, f, machine="pc")
    RA.revoke(rounds, "p", a["id"], machine="pc", quote="这句不对")
    (rounds / "p" / "remarks" / "2026-12-14-x-pc-9.json").write_text("{", encoding="utf-8")
    before = sorted(p.name for p in (rounds / "p" / "remarks").iterdir())
    body = client.get("/remarks").json()
    assert body["remarks"] == [b] and len(body["problems"]) == 1
    (zh,), (pair,) = body["problems"], body["problems_bi"]
    assert zh == pair["zh"] and zh.startswith("p/remarks/2026-12-14-x-pc-9.json：读不出")
    assert sorted(p.name for p in (rounds / "p" / "remarks").iterdir()) == before
