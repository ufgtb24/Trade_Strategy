"""标注存储(path2_web/annotation/store.py)。

钉住的要求:
- 两台机器的文件交错重放,结果与文件的列举顺序无关,两台读出同一个状态;
- 两台各自新建的对象不撞号;重放以后,新编号接在本机最大序号之后(删掉的号也不复用);
- 任何一次保存都只新增一个文件,已有文件的内容哈希不变;没通过的保存一个文件都不写;
- 同一个对象被两台机器在同步前各改一次:后改的那次生效,冲突被记下、说得清是哪个对象;
  只同步到一半(某条修改依据的文件还没到)时不报假冲突,记成 unsynced,同步完就消失;
- 写的人看到过的修改一定排在它前面(两台机器的钟不准也一样);
- 两种因果违规(成员框终点晚于样本日、改框起止越过所属样本的样本日)被拒绝并报出原因;
  四种正常操作(不越界地改框起止、删样本、改名、合并)照常通过;
- 指纹对不上(或本机读不到指纹)时,读结果标出不符,状态照常返回;状态里的 data_fingerprint 是标注所依据的
  指纹(各批一致时),不是本机的;
- 旧文件读出来逐条不变:fixtures/annotation_store_v1 是一组固定的批次文件,重放结果必须与同目录
  expected.json 逐条一致。以后改格式时这组文件和期望都不许改,新版要原样读出它们(spec 4.5);
- 反馈(kind feedback):三种 target 写进去、重放出来原样;每条取值规则各有一例被拒;没有反馈的股票不出
  feedback 键,只有反馈的股票照样在 charts 里;
- 反馈存下的基准 event 起止(reference,三种 target 一样):新建的必须带;起止没变的修改原样带着,原来没有的照样
  存得进、也能补上;拖边改起止要带重取的;删掉再写回不查(test_reference_kept_once_written_and_retaken_on_resize);
- 反馈的两种形状都一直能存、能读:不带 answer 的(note 必写、不许带 dag)和带 answer 的(规则不变);带 answer 的
  记录能被改写成不带的;同一个 issue 的各处只要 pattern、note、nodes 相同就行,answer、dag 不同、形状混着都放行;
- 盲看标记(source 不是 picked 的反馈)保存时改不了、删不掉,别的操作照常;绕过保存(同步来的)删改,读结果
  的 violations 列出来、数据不改;
- 会话定格:machines.through 是每台机器从 1 起连续到齐的序号,缺号时停在缺口前;as_of 截出的状态等于
  「只重放到截止序号的批次」,没缺口时就是当时的状态;
- 新写法(一行一行的原话 lines、切法记录 annotated_cut)是加法:旧的 golden 重放逐键(连键的先后)不变,没有切法
  记录的股票不出 annotated_cuts 键;新写法的例子标注 fixtures/annotation_lines_v1 重放结果与它的 expected.json
  逐键一致(前端乐观重放的单测比同一份);
- lines:反馈、正样本、盲看标记带它合法写进去、重放原样;note / nodes 与 lines 派生的对不上、原话元素不是两种之一、
  现象时段与见到的段越过训练段末日,各一例被拒;共享的一行原话不同被拒(issue_diverged)、行首不同放行,旧形状的
  整段 issue 照旧;盲看标记的 lines 改不了、删不掉;
- 切法记录:三种写法写进去、重放原样;每条形状规则(否认带起止等)各一例被拒;用户那段相交的第二份被拒
  (annotated_cut_duplicate),不相交、不同 node / app / 股票、不带日期的补认放行;两台机器同步后才相交的列进
  violations;删反馈不删切法记录;
- 题带出的作答(反馈、source 为 asked)与回答记录(reply):写进去、重放原样,没用到时读结果不多出任何键;每条取值
  规则各一例被拒;新建的作答必须带 reference;答「不是」的那条能照常改、删(不按盲看标记拦);一道题只留一个作答
  (question_answered),同步来的第二条列进 violations。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import shutil
from pathlib import Path

import pytest

from path2_web.annotation import store
from path2_web.snapshot_fingerprint import write_manifest

FIXTURE = Path(__file__).parent / "fixtures" / "annotation_store_v1"
UTC = dt.timezone.utc


# ---------------------------------------------------------------- 搭场景的小工具

def _at(hh: int, mm: int = 0) -> dt.datetime:
    """2026-11-03 hh:mm UTC(保存时刻,不是行情日期)。"""
    return dt.datetime(2026, 11, 3, hh, mm, tzinfo=UTC)


def _snapshot(root: Path, name: str, payload: bytes) -> tuple[Path, str]:
    """一个只含一个假 pkl 的训练段副本目录(只为算指纹,内容不是行情),写好指纹清单。"""
    d = root / name
    d.mkdir()
    (d / "AAA.pkl").write_bytes(payload)
    return d, write_manifest(d)["fingerprint"]


def _cfg(adir: Path, machine: str, snapshot: Path | None = None) -> dict:
    cfg = {"annotation_dir": str(adir), "machine": machine}
    if snapshot is not None:
        cfg["view_dataset_dir"] = str(snapshot)
    return cfg


def _adir(root: Path, name: str = "annotations") -> Path:
    d = root / name
    d.mkdir()
    return d


def _op(kind, oid, value, base=None):
    return {"kind": kind, "id": oid, "base": base, "value": value}


def _feature(oid, name, base=None, **extra):
    return _op("feature", oid, {"id": oid, "name": name, **extra}, base)


def _box(oid, start, end, feature=None, symbol="AAPL", base=None, **extra):
    return _op("box", oid, {"id": oid, "symbol": symbol, "feature": feature, "start": start, "end": end, **extra},
               base)


def _sample(oid, date, members, symbol="AAPL", pattern="W底", judgment="pos", base=None, **extra):
    return _op("sample", oid, {"id": oid, "symbol": symbol, "date": date, "pattern": pattern, "judgment": judgment,
                               "members": members, **extra}, base)


# 反馈存下的基准 event 起止(reference):一段、两段(同一族起点相同、终点不同的两个阶跃)
REF_ONE = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}
REF_TWO = {"node": "step", "spans": [["2024-03-04", "2024-03-04"], ["2024-03-04", "2024-03-05"]]}
_PICKED_REF = object()      # _feedback 的 reference 缺省:picked 带 REF_ONE(新建的必须带),盲看标记不带


def _feedback(oid, start, end=None, target="point", source="picked", answer="neg", note="不该买", symbol="AAPL",
              base=None, reference=_PICKED_REF, **extra):
    """一条反馈;缺省是合法的 point / picked / neg,带一段基准 event 起止(新建的 picked 必须带)。note=None 表示
    不带 note;reference=None 表示不带(补存之前写下的旧记录);extra 可覆盖任何字段。"""
    v = {"id": oid, "symbol": symbol, "pattern": "new_step", "app_id": "new_step", "app_ver": "0123456789abcdef",
         "start": start, "end": end or start, "target": target, "source": source, "answer": answer}
    if note is not None:
        v["note"] = note
    if reference is _PICKED_REF:
        reference = REF_ONE if source == "picked" else None
    if reference is not None:
        v["reference"] = reference
    return _op("feedback", oid, {**v, **extra}, base)


def _plain(oid, start, end=None, note="不该买", **extra):
    """一条不带 answer 的反馈(界面写出的形状);缺省是合法的 point / picked。其余参数同 _feedback。"""
    op = _feedback(oid, start, end, note=note, **extra)
    del op["value"]["answer"]
    return op


def _write_raw(adir: Path, machine: str, ts: str, seq: int, ops: list[dict]) -> str:
    """绕过保存校验直接写一个批次文件(模拟同步来的、没经过本机校验的修改),返回文件名。"""
    name = f"{machine}-{ts}-{seq}.json"
    doc = {"schema": store.SCHEMA, "data_fingerprint": None,
           "ops": [{"ts": ts, "machine": machine, **op} for op in ops]}
    (adir / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return name


def _delete(kind, oid, base):
    return _op(kind, oid, None, base)


def _rev(cfg, kind, oid):
    return store.read_annotations(cfg)["revs"][kind][oid]


def _boxes(cfg, symbol="AAPL") -> dict:
    charts = {c["symbol"]: c for c in store.read_annotations(cfg)["state"]["charts"]}
    return {b["id"]: b for b in charts[symbol]["boxes"]}


def _hashes(adir: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in adir.iterdir()}


def _sync(a: Path, b: Path) -> None:
    """模拟 Syncthing 同步完:两个目录互相补齐对方有、自己没有的文件(不改已有文件)。"""
    for src, dst in ((a, b), (b, a)):
        for p in src.iterdir():
            if not (dst / p.name).exists():
                shutil.copy2(p, dst / p.name)


def _drop_machine(result: dict) -> dict:
    """读结果里只有 state.machine 随读的机器而变,去掉它再比两台的结果。"""
    out = json.loads(json.dumps(result))
    del out["state"]["machine"]
    del out["next_seq"]
    return out


# ---------------------------------------------------------------- 旧文件读出来逐条不变

def test_golden_v1_replays_to_fixed_state():
    got = store.read_annotations(_cfg(FIXTURE / "batches", "pc"))
    expected = json.loads((FIXTURE / "expected.json").read_text(encoding="utf-8"))
    assert got["state"] == expected["state"]
    assert got["conflicts"] == expected["conflicts"]
    assert got["unsynced"] == expected["unsynced"]
    assert got["violations"] == expected["violations"]
    assert got["next_seq"] == expected["next_seq"]
    assert got["fingerprint"]["recorded"] == expected["recorded_fingerprints"]
    assert got["ignored_files"] == expected["ignored_files"]


# ---------------------------------------------------------------- 重放确定

def _two_machine_history(tmp_path) -> tuple[Path, Path]:
    """pc、upc 各自标注、交错同步,含一次冲突、改名、合并、删除。返回同步完的两个标注目录。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_feature("w-pc-1", "放量"), _box("b-pc-2", "2024-03-01", "2024-03-05", "w-pc-1"),
                            _sample("s-pc-3", "2024-03-08", ["b-pc-2"])], now=_at(9))
    store.append_batch(upc, [_feature("w-upc-1", "缩量"), _box("b-upc-2", "2023-05-01", "2023-05-20", "w-upc-1",
                                                               symbol="MSFT")], now=_at(9, 5))
    _sync(pc_dir, upc_dir)
    base = _rev(pc, "box", "b-pc-2")
    store.append_batch(pc, [_box("b-pc-2", "2024-03-01", "2024-03-04", "w-pc-1", base=base)], now=_at(9, 10))
    store.append_batch(upc, [_box("b-pc-2", "2024-03-02", "2024-03-05", "w-pc-1", base=base, note="upc 改的")],
                       now=_at(9, 20))
    store.append_batch(upc, [_box("b-upc-2", "2023-05-01", "2023-05-20", "w-pc-1", symbol="MSFT",
                                  base=_rev(upc, "box", "b-upc-2")),
                             _delete("feature", "w-upc-1", _rev(upc, "feature", "w-upc-1"))], now=_at(9, 25))
    _sync(pc_dir, upc_dir)
    store.append_batch(pc, [_feature("w-pc-1", "放量突破", base=_rev(pc, "feature", "w-pc-1"))], now=_at(9, 30))
    _sync(pc_dir, upc_dir)
    return pc_dir, upc_dir


def test_replay_independent_of_listing_order(tmp_path, monkeypatch):
    pc_dir, _ = _two_machine_history(tmp_path)
    for adir in (pc_dir, FIXTURE / "batches"):
        cfg = _cfg(adir, "pc")
        baseline = store.read_annotations(cfg)
        names = sorted(p.name for p in adir.iterdir())
        rng = random.Random(0)
        for _ in range(20):
            shuffled = names[:]
            rng.shuffle(shuffled)
            monkeypatch.setattr(store, "_list_names", lambda d, s=shuffled: list(s))
            assert store.read_annotations(cfg) == baseline
        monkeypatch.undo()


def test_both_machines_replay_to_same_state(tmp_path):
    pc_dir, upc_dir = _two_machine_history(tmp_path)
    assert sorted(p.name for p in pc_dir.iterdir()) == sorted(p.name for p in upc_dir.iterdir())
    pc = store.read_annotations(_cfg(pc_dir, "pc"))
    upc = store.read_annotations(_cfg(upc_dir, "upc"))
    assert _drop_machine(pc) == _drop_machine(upc)
    assert (pc["state"]["machine"], upc["state"]["machine"]) == ("pc", "upc")
    # 合并:b-upc-2 改挂 w-pc-1,w-upc-1 已删;改名生效
    assert pc["state"]["features"] == [{"id": "w-pc-1", "name": "放量突破"}]
    assert pc["state"]["charts"][1]["boxes"][0]["feature"] == "w-pc-1"


# ---------------------------------------------------------------- 编号

def test_ids_from_two_machines_never_collide_and_counter_continues(tmp_path):
    adir = _adir(tmp_path)
    pc, upc = _cfg(adir, "pc"), _cfg(adir, "upc")
    assert store.read_annotations(pc)["next_seq"] == 1
    store.append_batch(pc, [_feature("w-pc-1", "放量"), _box("b-pc-2", "2024-03-01", "2024-03-05", "w-pc-1")])
    store.append_batch(upc, [_feature("w-upc-1", "放量"), _box("b-upc-2", "2024-03-01", "2024-03-05", "w-upc-1")])
    state = store.read_annotations(pc)["state"]
    assert [f["id"] for f in state["features"]] == ["w-pc-1", "w-upc-1"]
    assert sorted(_boxes(pc)) == ["b-pc-2", "b-upc-2"]
    assert store.read_annotations(pc)["next_seq"] == 3
    assert store.read_annotations(upc)["next_seq"] == 3

    store.append_batch(pc, [_delete("box", "b-pc-2", _rev(pc, "box", "b-pc-2"))])
    assert store.read_annotations(pc)["next_seq"] == 3          # 删掉的号不复用

    with pytest.raises(store.BatchRejected) as e:              # 用过的号当新建再用
        store.append_batch(pc, [_box("b-pc-2", "2024-04-01", "2024-04-02")])
    assert [r["code"] for r in e.value.reasons] == ["id_taken"]
    with pytest.raises(store.BatchRejected) as e:              # 新建别的机器的号
        store.append_batch(upc, [_box("b-pc-9", "2024-04-01", "2024-04-02")])
    assert [r["code"] for r in e.value.reasons] == ["bad_new_id"]


# ---------------------------------------------------------------- 只新增文件

def test_saving_only_adds_files(tmp_path):
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    steps = [
        lambda: [_feature("w-pc-1", "放量"), _feature("w-pc-2", "爆量"),
                 _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1"),
                 _box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-2", attrs={"w-pc-1": True}),
                 _sample("s-pc-5", "2024-03-08", ["b-pc-3", "b-pc-4"])],
        lambda: [_feature("w-pc-1", "放量突破", base=_rev(cfg, "feature", "w-pc-1"))],                   # 改名
        lambda: [_box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-1", attrs={},                           # 合并
                      base=_rev(cfg, "box", "b-pc-4")),
                 _delete("feature", "w-pc-2", _rev(cfg, "feature", "w-pc-2"))],
        lambda: [_box("b-pc-3", "2024-03-02", "2024-03-05", "w-pc-1", base=_rev(cfg, "box", "b-pc-3"))],  # 拖框
        lambda: [_delete("sample", "s-pc-5", _rev(cfg, "sample", "s-pc-5"))],                             # 删样本
    ]
    for make_ops in steps:
        before = _hashes(adir)
        name = store.append_batch(cfg, make_ops())
        after = _hashes(adir)
        assert set(after) == set(before) | {name} and name not in before
        assert {k: after[k] for k in before} == before

    before = _hashes(adir)
    with pytest.raises(store.BatchRejected):                    # 没通过的保存一个文件都不写
        store.append_batch(cfg, [_sample("s-pc-6", "2024-03-03", ["b-pc-3"])])
    assert _hashes(adir) == before


# ---------------------------------------------------------------- 冲突

@pytest.mark.parametrize("pc_time, upc_time, winner", [((9, 10), (9, 20), "upc"), ((9, 20), (9, 10), "pc")])
def test_concurrent_edits_later_wins_and_conflict_is_reported(tmp_path, pc_time, upc_time, winner):
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05")], now=_at(9))
    _sync(pc_dir, upc_dir)
    base = _rev(pc, "box", "b-pc-1")
    # 同步前各改一次
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05", note="pc", base=base)], now=_at(*pc_time))
    store.append_batch(upc, [_box("b-pc-1", "2024-03-01", "2024-03-05", note="upc", base=base)],
                       now=_at(*upc_time))
    _sync(pc_dir, upc_dir)
    for cfg in (pc, upc):
        result = store.read_annotations(cfg)
        assert _boxes(cfg)["b-pc-1"]["note"] == winner
        [conflict] = result["conflicts"]
        assert (conflict["kind"], conflict["id"], conflict["base"]) == ("box", "b-pc-1", base)
        loser = "pc" if winner == "upc" else "upc"
        assert (conflict["later"]["machine"], conflict["earlier"]["machine"]) == (winner, loser)


def test_half_synced_edit_is_unsynced_not_a_conflict(tmp_path):
    """upc 连改两次;pc 先只收到第二次的文件:不报冲突,记成 unsynced;第一次的文件到了以后两者都为空。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05")], now=_at(9))
    _sync(pc_dir, upc_dir)
    first = store.append_batch(upc, [_box("b-pc-1", "2024-03-01", "2024-03-04", base=_rev(upc, "box", "b-pc-1"))],
                               now=_at(9, 10))
    second = store.append_batch(upc, [_box("b-pc-1", "2024-03-01", "2024-03-03", base=_rev(upc, "box", "b-pc-1"))],
                                now=_at(9, 20))
    shutil.copy2(upc_dir / second, pc_dir / second)
    half = store.read_annotations(pc)
    assert half["conflicts"] == []
    assert half["unsynced"] == [{"kind": "box", "id": "b-pc-1", "base": f"{first[:-5]}#0", "ref": f"{second[:-5]}#0"}]
    _sync(pc_dir, upc_dir)
    full = store.read_annotations(pc)
    assert full["conflicts"] == [] and full["unsynced"] == []
    assert _boxes(pc)["b-pc-1"]["end"] == "2024-03-03"


def test_edit_based_on_seen_change_is_ordered_after_it_despite_clock_skew(tmp_path):
    """upc 的钟比 pc 快:pc 看到 upc 的修改后再改,它的修改仍排在后面、生效,不算冲突。"""
    adir = _adir(tmp_path)
    pc, upc = _cfg(adir, "pc"), _cfg(adir, "upc")
    store.append_batch(upc, [_box("b-upc-1", "2024-03-01", "2024-03-05", note="upc")], now=_at(10))
    name = store.append_batch(pc, [_box("b-upc-1", "2024-03-01", "2024-03-05", note="pc",
                                        base=_rev(pc, "box", "b-upc-1"))], now=_at(9, 55))
    assert name.split("-")[1] > "20261103T100000.000Z"
    assert _boxes(pc)["b-upc-1"]["note"] == "pc"
    assert store.read_annotations(pc)["conflicts"] == []


def test_combined_edits_crossing_sample_date_are_listed_not_changed(tmp_path):
    """两台各自合规的修改,合起来让成员框越过了样本日:读结果列在 violations 里,数据照原样。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05")], now=_at(9))
    _sync(pc_dir, upc_dir)
    store.append_batch(pc, [_sample("s-pc-2", "2024-03-08", ["b-pc-1"])], now=_at(9, 10))
    store.append_batch(upc, [_box("b-pc-1", "2024-03-01", "2024-03-12", base=_rev(upc, "box", "b-pc-1"))],
                       now=_at(9, 20))
    _sync(pc_dir, upc_dir)
    result = store.read_annotations(pc)
    assert [(v["code"], v["sample"], v["box"]) for v in result["violations"]] == \
        [("member_crosses_sample_date", "s-pc-2", "b-pc-1")]
    assert _boxes(pc)["b-pc-1"]["end"] == "2024-03-12"


# ---------------------------------------------------------------- 因果校验

@pytest.fixture
def one_sample(tmp_path):
    """一张图:框 b-pc-1(03-01～03-05)是样本 s-pc-2(样本日 03-08)的成员;框 b-pc-3(03-10～03-12)不是任何样本的成员。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-4", "放量"), _feature("w-pc-5", "缩量"),
                             _box("b-pc-1", "2024-03-01", "2024-03-05", "w-pc-4"),
                             _box("b-pc-3", "2024-03-10", "2024-03-12", "w-pc-5", attrs={"w-pc-4": False}),
                             _sample("s-pc-2", "2024-03-08", ["b-pc-1"])])
    return cfg


def test_rejects_member_ending_after_sample_date(one_sample):
    cfg = one_sample
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, [_sample("s-pc-6", "2024-03-11", ["b-pc-3"])])
    [reason] = e.value.reasons
    assert (reason["code"], reason["sample"], reason["box"]) == ("member_crosses_sample_date", "s-pc-6", "b-pc-3")
    assert "2024-03-12" in reason["message"] and "2024-03-11" in reason["message"]

    with pytest.raises(store.BatchRejected) as e:              # 把样本日挪到成员框终点之前也一样
        store.append_batch(cfg, [_sample("s-pc-2", "2024-03-04", ["b-pc-1"], base=_rev(cfg, "sample", "s-pc-2"))])
    assert [r["code"] for r in e.value.reasons] == ["member_crosses_sample_date"]


@pytest.mark.parametrize("start, end", [("2024-03-01", "2024-03-09"), ("2024-03-09", "2024-03-12")])
def test_rejects_box_edit_crossing_its_sample_date(one_sample, start, end):
    cfg = one_sample
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, [_box("b-pc-1", start, end, "w-pc-4", base=_rev(cfg, "box", "b-pc-1"))])
    [reason] = e.value.reasons
    assert (reason["code"], reason["sample"], reason["box"]) == ("box_crosses_sample_date", "s-pc-2", "b-pc-1")
    assert "2024-03-08" in reason["message"]


def test_rejects_deleting_member_box_left_in_sample(one_sample):
    cfg = one_sample
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, [_delete("box", "b-pc-1", _rev(cfg, "box", "b-pc-1"))])
    assert [(r["code"], r["sample"], r["box"]) for r in e.value.reasons] == [("member_missing", "s-pc-2", "b-pc-1")]
    # 同一批把它从样本成员里拿掉就放行
    store.append_batch(cfg, [_delete("box", "b-pc-1", _rev(cfg, "box", "b-pc-1")),
                             _sample("s-pc-2", "2024-03-08", [], base=_rev(cfg, "sample", "s-pc-2"),
                                     members_edited=True)])


def test_normal_operations_pass(one_sample):
    cfg = one_sample
    # 不越界地改框起止:终点挪到样本日当天、起点往前
    store.append_batch(cfg, [_box("b-pc-1", "2024-02-26", "2024-03-08", "w-pc-4", base=_rev(cfg, "box", "b-pc-1"))])
    # 越过的是别的样本的样本日、它又不是那个样本的成员:放行
    store.append_batch(cfg, [_box("b-pc-3", "2024-03-06", "2024-03-12", "w-pc-5", attrs={"w-pc-4": False},
                                  base=_rev(cfg, "box", "b-pc-3"))])
    # 改名
    store.append_batch(cfg, [_feature("w-pc-4", "放量突破", base=_rev(cfg, "feature", "w-pc-4"))])
    # 合并:把 w-pc-5 并进 w-pc-4(框改挂、属性搬过去),删掉 w-pc-5
    store.append_batch(cfg, [_box("b-pc-3", "2024-03-06", "2024-03-12", "w-pc-4", base=_rev(cfg, "box", "b-pc-3")),
                             _delete("feature", "w-pc-5", _rev(cfg, "feature", "w-pc-5"))])
    # 删样本;之后它的旧成员框可以拖过原来的样本日
    store.append_batch(cfg, [_delete("sample", "s-pc-2", _rev(cfg, "sample", "s-pc-2"))])
    store.append_batch(cfg, [_box("b-pc-1", "2024-02-26", "2024-03-20", "w-pc-4", base=_rev(cfg, "box", "b-pc-1"))])

    result = store.read_annotations(cfg)
    assert result["conflicts"] == [] and result["violations"] == []
    assert result["state"]["features"] == [{"id": "w-pc-4", "name": "放量突破"}]
    chart = result["state"]["charts"][0]
    assert chart["samples"] == []
    assert [(b["id"], b["feature"], b["start"], b["end"]) for b in chart["boxes"]] == \
        [("b-pc-1", "w-pc-4", "2024-02-26", "2024-03-20"), ("b-pc-3", "w-pc-4", "2024-03-06", "2024-03-12")]


@pytest.mark.parametrize("ops, code", [
    ([_box("b-pc-1", "2025-12-30", "2026-01-05")], "bad_op"),                         # 晚于训练段末日
    ([_box("b-pc-1", "2024-03-05", "2024-03-01")], "bad_op"),                         # 起点晚于终点
    ([_box("b-pc-1", "2024-02-30", "2024-03-01")], "bad_op"),                         # 不存在的日期
    ([_box("b-pc-1", "2024-03-01", "2024-03-05", detach=True, attach="b-pc-9")], "bad_op"),
    ([_sample("s-pc-1", "2024-03-05", [], judgment="maybe")], "bad_op"),
    ([_box("b-pc-1", "2024-03-01", "2024-03-05", color="red")], "bad_op"),           # 多出的键
    ([_box("b-pc-1", "2024-03-01", "2024-03-05", symbol="../x")], "bad_op"),
    ([_op("box", "w-pc-1", {"id": "w-pc-1"})], "bad_op"),                             # 编号字母与种类不符
    ([_box("b-pc-1", "2024-03-01", "2024-03-05"), _box("b-pc-1", "2024-03-01", "2024-03-06")], "duplicate_op"),
    ([_delete("box", "b-pc-1", None)], "bad_op"),                                     # 删一个从没有过的框
    ([], "bad_op"),
])
def test_rejects_malformed_ops(tmp_path, ops, code):
    adir = _adir(tmp_path)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(_cfg(adir, "pc"), ops)
    assert code in {r["code"] for r in e.value.reasons}
    assert list(adir.iterdir()) == []


# ---------------------------------------------------------------- 指纹

def test_fingerprint_mismatch_is_flagged_and_state_still_returned(tmp_path):
    snap_a, fp_a = _snapshot(tmp_path, "snap_a", b"a")
    snap_b, fp_b = _snapshot(tmp_path, "snap_b", b"b")
    adir = _adir(tmp_path)
    store.append_batch(_cfg(adir, "pc", snap_a), [_box("b-pc-1", "2024-03-01", "2024-03-05")])
    same = store.read_annotations(_cfg(adir, "pc", snap_a))
    assert same["fingerprint"] == {"local": fp_a, "local_error": None, "local_error_bi": None,
                                   "recorded": [{"fingerprint": fp_a, "batches": 1}], "consistent": True}
    assert same["state"]["data_fingerprint"] == fp_a

    other = store.read_annotations(_cfg(adir, "pc", snap_b))
    assert other["fingerprint"]["consistent"] is False
    assert other["fingerprint"]["local"] == fp_b
    assert other["fingerprint"]["recorded"] == [{"fingerprint": fp_a, "batches": 1}]
    assert other["state"]["data_fingerprint"] == fp_a           # 标注依据的是 A,不是本机的 B
    assert other["state"]["charts"] == same["state"]["charts"]

    no_manifest = tmp_path / "snap_c"
    no_manifest.mkdir()
    missing = store.read_annotations(_cfg(adir, "pc", no_manifest))
    assert missing["fingerprint"]["consistent"] is False
    assert missing["fingerprint"]["local"] is None and "FINGERPRINT.json" in missing["fingerprint"]["local_error"]
    assert missing["state"]["charts"] == same["state"]["charts"]


# ---------------------------------------------------------------- 目录与坏文件

def test_missing_annotation_dir_is_reported_not_created(tmp_path):
    cfg = _cfg(tmp_path / "nope", "pc")
    with pytest.raises(store.AnnotationDirMissing):
        store.read_annotations(cfg)
    with pytest.raises(store.AnnotationDirMissing):
        store.append_batch(cfg, [_box("b-pc-1", "2024-03-01", "2024-03-05")])
    assert not (tmp_path / "nope").exists()


def test_unreadable_batch_file_names_the_file(tmp_path):
    adir = _adir(tmp_path)
    (adir / "pc-20261103T090000.000Z-1.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(store.AnnotationFileError, match="pc-20261103T090000.000Z-1.json"):
        store.read_annotations(_cfg(adir, "pc"))


def test_hidden_and_misnamed_files_are_skipped(tmp_path):
    adir = _adir(tmp_path)
    (adir / ".stfolder").mkdir()
    (adir / ".pc-20261103T090000.000Z-1.json.123.tmp").write_text("{", encoding="utf-8")
    (adir / "notes.txt").write_text("x", encoding="utf-8")
    result = store.read_annotations(_cfg(adir, "pc"))
    assert result["ignored_files"] == ["notes.txt"]
    assert result["state"]["charts"] == []


# ---------------------------------------------------------------- 还能拆回的合并

def test_golden_v1_lists_its_merge():
    """例子文件里 upc 把「缩量」并进「回踩」:读出这条合并,带被删的词和那个框改前改后的值。"""
    got = store.read_annotations(_cfg(FIXTURE / "batches", "pc"))["merges"]
    assert [(m["ref"], m["machine"], m["feature"], m["into"]) for m in got] == [
        ("upc-20261103T093000.000Z-2#1", "upc", {"id": "w-upc-1", "name": "缩量"}, "w-pc-2")]
    [b] = got[0]["boxes"]
    assert b["id"] == "b-upc-2"
    assert (b["before"]["feature"], b["after"]["feature"]) == ("w-upc-1", "w-pc-2")
    assert b["before"]["symbol"] == "MSFT"


def test_merge_listed_until_split_back_from_any_machine(tmp_path):
    """合并后另一台机器也读得到这条合并(刷新、换机器都能拆回);拆回后不再列出。属性里的那个词也算。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "量大", definition="比前段量大"),
                            _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-2"),
                            _box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-1", attrs={"w-pc-2": True})], now=_at(9))
    r = store.read_annotations(pc)
    store.append_batch(pc, [
        _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1", base=r["revs"]["box"]["b-pc-3"]),
        _box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-1", attrs={"w-pc-1": True}, base=r["revs"]["box"]["b-pc-4"]),
        _delete("feature", "w-pc-2", r["revs"]["feature"]["w-pc-2"]),
    ], now=_at(9, 5))
    _sync(pc_dir, upc_dir)
    [m] = store.read_annotations(upc)["merges"]
    assert m["feature"] == {"id": "w-pc-2", "name": "量大", "definition": "比前段量大"}
    assert m["into"] == "w-pc-1"
    assert [b["id"] for b in m["boxes"]] == ["b-pc-3", "b-pc-4"]

    r = store.read_annotations(upc)
    store.append_batch(upc, [
        _feature("w-pc-2", "量大", definition="比前段量大", base=r["revs"]["feature"]["w-pc-2"]),
        *[{**_op("box", b["id"], b["before"]), "base": r["revs"]["box"][b["id"]]} for b in m["boxes"]],
    ], now=_at(9, 10))
    assert store.read_annotations(upc)["merges"] == []
    assert _boxes(upc)["b-pc-3"]["feature"] == "w-pc-2"


def test_plain_delete_is_not_a_merge(tmp_path):
    """删一个没人用的词、或删框时顺带删词,都不是合并。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "备用"),
                             _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1")], now=_at(9))
    r = store.read_annotations(cfg)
    store.append_batch(cfg, [_delete("feature", "w-pc-2", r["revs"]["feature"]["w-pc-2"]),
                             _delete("box", "b-pc-3", r["revs"]["box"]["b-pc-3"]),
                             _delete("feature", "w-pc-1", r["revs"]["feature"]["w-pc-1"])], now=_at(9, 5))
    assert store.read_annotations(cfg)["merges"] == []


# ---------------------------------------------------------------- 反馈

def _value(op) -> dict:
    """状态里的样子:值去掉 symbol(状态里按它分到 charts)。"""
    return {k: x for k, x in op["value"].items() if k != "symbol"}


def test_feedback_round_trips_and_is_bucketed_per_chart(tmp_path):
    """三种 target 和几种边界上合法的写法写进去、重放出来原样;按(start、end、编号)排;
    没有反馈的股票不出 feedback 键,只有反馈的股票照样在 charts 里。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    fbs = [
        _feedback("f-pc-1", "2024-03-08"),                                                      # point
        _feedback("f-pc-2", "2024-03-06", "2024-03-12", target="family", family_start="2024-02-20",
                  answer="off_pattern", note=None, nodes=["plateau", "new_step"],
                  reference=REF_ONE),                                                          # family,只有 node
        _feedback("f-pc-3", "2024-03-06", "2024-03-08", target="range", answer="off_pattern",
                  note="整体都不像", dag=True),                                                   # range,点 dag 写一句
        _feedback("f-pc-4", "2024-03-06", "2024-03-08", target="family", family_start="2024-03-06",
                  nodes=["plateau"], reference=REF_TWO),                                     # neg 带 node 也行
        _feedback("f-pc-5", "2025-12-31", source="random", answer="pos", note=None),             # 盲看标记 pos 不用 note
        _feedback("f-pc-6", "2023-05-22", symbol="MSFT", source="removed", answer="off_pattern", note="不像"),
    ]
    store.append_batch(cfg, [*fbs, _box("b-pc-7", "2024-03-01", "2024-03-05"),
                             _box("b-pc-8", "2024-01-02", "2024-01-05", symbol="NVDA")])
    result = store.read_annotations(cfg)
    charts = {c["symbol"]: c for c in result["state"]["charts"]}
    assert list(charts) == ["AAPL", "MSFT", "NVDA"]
    by_id = {op["id"]: op for op in fbs}
    assert charts["AAPL"]["feedback"] == [_value(by_id[i]) for i in ("f-pc-3", "f-pc-4", "f-pc-2", "f-pc-1", "f-pc-5")]
    assert [b["id"] for b in charts["AAPL"]["boxes"]] == ["b-pc-7"]
    assert charts["MSFT"] == {"symbol": "MSFT", "boxes": [], "samples": [], "feedback": [_value(by_id["f-pc-6"])]}
    assert "feedback" not in charts["NVDA"]
    assert list(charts["AAPL"]) == ["symbol", "boxes", "samples", "feedback"]
    assert list(charts["AAPL"]["feedback"][1]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target",
                                                   "source", "answer", "note", "nodes", "family_start", "reference"]
    assert sorted(result["revs"]["feedback"]) == [f"f-pc-{n}" for n in range(1, 7)]
    assert result["next_seq"] == 9                              # 反馈和词、框、样本共用一个编号序列
    assert result["violations"] == []


def _family(oid, reference=REF_ONE, base=None, **extra):
    """一条不带 answer 的整族反馈(界面写出的形状);reference=None 表示不带。"""
    v = {"target": "family", "family_start": "2024-02-20", "note": "阶跃太缓", **extra}
    return _plain(oid, "2024-03-06", "2024-03-12", base=base, reference=reference, **v)


def _bare(*, source="picked", **drop) -> dict:
    """缺一个键的反馈(缺省 picked;source 可换成盲看标记的来源)。"""
    op = _feedback("f-pc-1", "2024-03-08", source=source)
    for k in drop:
        del op["value"][k]
    return op


@pytest.mark.parametrize("op, fragment", [
    (_feedback("f-pc-1", "2024-03-08", symbol="../x"), "非法代码"),
    (_feedback("f-pc-1", "2024-03-08", pattern=""), "pattern"),
    (_feedback("f-pc-1", "2024-03-08", app_id=""), "app_id"),
    (_feedback("f-pc-1", "2024-03-08", app_ver=None), "app_ver"),
    (_feedback("f-pc-1", "2024-03-12", "2024-03-08", target="range"), "晚于 end"),
    (_feedback("f-pc-1", "2025-12-29", "2026-01-05", target="range"), "2025-12-31"),       # 晚于训练段末日
    (_feedback("f-pc-1", "2024-02-30", "2024-03-08", target="range"), "不是真实日期"),
    (_feedback("f-pc-1", "2024-03-08", target="week"), "target"),
    (_feedback("f-pc-1", "2024-03-08", source="guess"), "source"),
    (_feedback("f-pc-1", "2024-03-08", answer="pos"), "answer"),                              # 反馈没有 pos
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12"), "point"),                               # point 不是一天
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="family"), "family_start"),
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="family", family_start="2024-03-09"), "family_start"),
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="family", family_start="2024-02-30"), "family_start"),
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="range", family_start="2024-03-01"), "family_start"),
    (_feedback("f-pc-1", "2024-03-08", source="random", answer="pos", note=None, reference=REF_ONE),
     "盲看标记不能带 reference"),
    (_family("f-pc-1", reference={"node": "step"}), "reference 应为 {node, spans}"),
    (_family("f-pc-1", reference={**REF_ONE, "x": 1}), "reference 应为 {node, spans}"),
    (_family("f-pc-1", reference=["step"]), "reference 应为 {node, spans}"),
    (_family("f-pc-1", reference={**REF_ONE, "node": ""}), "reference.node"),
    (_family("f-pc-1", reference={"node": "step", "spans": []}), "reference.spans 应为非空数组"),
    (_family("f-pc-1", reference={"node": "step", "spans": ["2024-02-26"]}), "每一段应为 [start, end]"),
    (_family("f-pc-1", reference={"node": "step", "spans": [["2024-02-26"]]}), "每一段应为 [start, end]"),
    (_family("f-pc-1", reference={"node": "step", "spans": [["2024-02-27", "2024-02-26"]]}), "晚于 end"),
    (_family("f-pc-1", reference={"node": "step", "spans": [["2025-12-30", "2026-01-02"]]}), "2025-12-31"),
    (_family("f-pc-1", reference={"node": "step", "spans": [["2024-02-30", "2024-03-01"]]}), "不是真实日期"),
    (_family("f-pc-1", reference=None), "必须带 reference"),                                 # 新建的整族反馈
    (_plain("f-pc-1", "2024-03-08", reference=None), "必须带 reference"),                    # 新建的一天
    (_plain("f-pc-1", "2024-03-06", "2024-03-08", target="range", reference=None), "必须带 reference"),   # 新建的一段
    (_feedback("f-pc-1", "2024-03-08", reference=None), "必须带 reference"),                 # 旧页面存的带 answer 的也一样
    (_feedback("f-pc-1", "2024-03-08", note=None), "note"),                                   # neg 必须写理由
    (_feedback("f-pc-1", "2024-03-08", note=""), "note"),
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", note=None, nodes=[]), "至少点一样"),
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", note="不像"), "至少点一样"),        # 只写理由不够
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", note=None, dag=True), "note"),     # 点 dag 必须写理由
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", note="不像", nodes=["plateau"], dag=False), "dag"),   # dag 只存 true
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", note="不像", nodes=["plateau"], dag="yes"), "dag"),
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", nodes=["plateau", "plateau"]), "nodes"),
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", nodes=[""]), "nodes"),
    (_feedback("f-pc-1", "2024-03-08", answer="off_pattern", nodes="plateau", dag=True), "nodes"),
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="family", family_start="2024-03-01", source="random",
               answer="pos"), "盲看标记的 target"),
    (_feedback("f-pc-1", "2024-03-08", "2024-03-12", target="range", source="added", answer="pos"),
     "盲看标记的 target"),
    (_feedback("f-pc-1", "2024-03-08", source="random", answer="maybe"), "盲看标记的 answer"),
    (_feedback("f-pc-1", "2024-03-08", source="random", note=None), "note"),                  # 盲看 neg 必须写理由
    (_feedback("f-pc-1", "2024-03-08", source="tuned_added", answer="off_pattern", note=None, nodes=["plateau"]),
     "note"),
    (_feedback("f-pc-1", "2024-03-08", issue=""), "issue"),                                  # 不共享就不带这个键
    (_feedback("f-pc-1", "2024-03-08", source="random", issue="i-pc-1"), "issue"),           # 盲看标记不能共享
    (_feedback("f-pc-1", "2024-03-08", color="red"), "多出"),
    (_bare(app_ver=None), "缺少"),
    (_plain("f-pc-1", "2024-03-08", note=None), "note"),                                      # 不带 answer:note 必写
    (_plain("f-pc-1", "2024-03-08", note=""), "note"),
    (_plain("f-pc-1", "2024-03-08", note=None, nodes=["plateau"]), "note"),                   # 点了 node 也要写
    (_plain("f-pc-1", "2024-03-08", dag=True), "dag"),                                        # 不带 answer 不许带 dag
    (_plain("f-pc-1", "2024-03-08", nodes=["plateau", "plateau"]), "nodes"),
    (_bare(source="random", answer=None), "盲看标记必有 answer"),
    (_feedback("s-pc-1", "2024-03-08"), "f-<机器名>-<序号>"),                                # 编号字母与种类不符
])
def test_rejects_malformed_feedback(tmp_path, op, fragment):
    """每条取值规则各一例:只违反这一条,整批拒收、一个文件都不写。"""
    adir = _adir(tmp_path)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(_cfg(adir, "pc"), [op])
    [reason] = e.value.reasons
    assert reason["code"] == "bad_op" and fragment in reason["message"]
    assert list(adir.iterdir()) == []


def test_issue_members_must_share_one_content(tmp_path):
    """带同一个 issue 值的各处内容(pattern、note、nodes,nodes 不论顺序)必须相同:新加一处不一样的、只改其中
    一处都被拒;各处一起改、一处去掉 issue 另写、不带 issue 的各写各的,照常放行。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    off = dict(answer="off_pattern", note="阶跃太缓", nodes=["step", "plateau"], issue="i-pc-1")
    store.append_batch(cfg, [_feedback("f-pc-1", "2024-03-08", **off),
                             _feedback("f-pc-2", "2023-05-22", symbol="MSFT", **{**off, "nodes": ["plateau", "step"]}),
                             _feedback("f-pc-3", "2024-03-11", note="各写各的"),
                             _feedback("f-pc-4", "2024-03-12", note="不带 issue 的不查")])

    def rejected(ops):
        before = _hashes(adir)
        with pytest.raises(store.BatchRejected) as e:
            store.append_batch(cfg, ops)
        assert [(r["code"], r["issue"]) for r in e.value.reasons] == [("issue_diverged", "i-pc-1")]
        assert _hashes(adir) == before

    rejected([_feedback("f-pc-5", "2024-03-13", **{**off, "note": "另一句"})])               # 新加一处,理由不同
    rejected([_feedback("f-pc-5", "2024-03-13", **{**off, "nodes": ["step"]})])               # 点的 node 不同
    rejected([_feedback("f-pc-5", "2024-03-13", **{**off, "pattern": "别的 pattern"})])        # 不是同一个 pattern
    rejected([_plain("f-pc-5", "2024-03-13", note="另一句", nodes=["step", "plateau"], issue="i-pc-1")])
    rejected([_plain("f-pc-5", "2024-03-13", note="阶跃太缓", issue="i-pc-1")])               # 一个 node 都没点
    rejected([_feedback("f-pc-1", "2024-03-08", **{**off, "note": "只改这一处"},
                        base=_rev(cfg, "feedback", "f-pc-1"))])

    store.append_batch(cfg, [                                                                  # 各处一起改
        _feedback("f-pc-1", "2024-03-08", **{**off, "note": "说准一点"}, base=_rev(cfg, "feedback", "f-pc-1")),
        _feedback("f-pc-2", "2023-05-22", symbol="MSFT", **{**off, "note": "说准一点"},
                  base=_rev(cfg, "feedback", "f-pc-2"))])
    store.append_batch(cfg, [                                                                  # 这一处另立:去掉 issue
        _feedback("f-pc-2", "2023-05-22", symbol="MSFT", note="其实是另一回事",
                  base=_rev(cfg, "feedback", "f-pc-2")),
        _feedback("f-pc-5", "2024-03-13", **{**off, "note": "说准一点"})])                    # 复用:和现有的一样
    charts = {c["symbol"]: c for c in store.read_annotations(cfg)["state"]["charts"]}
    assert [(f["id"], f.get("issue")) for f in charts["AAPL"]["feedback"]] == [
        ("f-pc-1", "i-pc-1"), ("f-pc-3", None), ("f-pc-4", None), ("f-pc-5", "i-pc-1")]
    assert "issue" not in charts["MSFT"]["feedback"][0]
    assert list(charts["AAPL"]["feedback"][0]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target",
                                                   "source", "answer", "note", "nodes", "issue", "reference"]


def test_issue_ignores_answer_and_dag_and_mixes_shapes(tmp_path):
    """answer、dag 不属于 issue 内容:同一个 issue 的各处这两个键不同、带不带 answer 混着,只要 pattern、note、
    nodes 相同就放行;其中一处被单独改写成不带 answer 的(内容没变)也放行。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    same = dict(note="阶跃太缓", nodes=["step", "plateau"], issue="i-pc-1")
    store.append_batch(cfg, [_feedback("f-pc-1", "2024-03-08", answer="off_pattern", **same)])
    store.append_batch(cfg, [
        _feedback("f-pc-2", "2024-03-11", answer="off_pattern", dag=True, **same),            # 多点了 dag
        _feedback("f-pc-3", "2024-03-12", answer="neg", **same),                              # 答案不同
        _plain("f-pc-4", "2024-03-13", **{**same, "nodes": ["plateau", "step"]})])            # 不带 answer
    store.append_batch(cfg, [_plain("f-pc-1", "2024-03-08", base=_rev(cfg, "feedback", "f-pc-1"), **same)])
    fbs = {f["id"]: f for f in store.read_annotations(cfg)["state"]["charts"][0]["feedback"]}
    assert {i: (f.get("answer"), f.get("dag"), f["issue"]) for i, f in fbs.items()} == {
        "f-pc-1": (None, None, "i-pc-1"), "f-pc-2": ("off_pattern", True, "i-pc-1"),
        "f-pc-3": ("neg", None, "i-pc-1"), "f-pc-4": (None, None, "i-pc-1")}

    with pytest.raises(store.BatchRejected) as e:              # 混着形状的 issue 照样查内容
        store.append_batch(cfg, [_plain("f-pc-4", "2024-03-13", base=_rev(cfg, "feedback", "f-pc-4"),
                                        **{**same, "note": "只改这一处"})])
    [reason] = e.value.reasons
    assert (reason["code"], reason["issue"]) == ("issue_diverged", "i-pc-1")
    assert "pattern、note、nodes" in reason["message"]


def test_plain_feedback_round_trips_without_answer_key(tmp_path):
    """不带 answer 的反馈:三种 target、点没点 node 都收,重放出来原样、没有 answer 键;键序里 answer 的位置
    (source 之后、note 之前)留给带 answer 的记录,两种形状并存时各自原样。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    fbs = [
        _plain("f-pc-1", "2024-03-08"),                                                         # 只写一句
        _plain("f-pc-2", "2024-03-06", "2024-03-12", target="family", family_start="2024-02-20",
               note="阶跃太缓", nodes=["plateau", "new_step"], reference=REF_TWO),
        _plain("f-pc-3", "2024-03-06", "2024-03-08", target="range", note="整体都不像", issue="i-pc-1"),
        _feedback("f-pc-4", "2024-03-11", answer="off_pattern", note="整体都不像", dag=True),     # 带 answer 的并存
    ]
    store.append_batch(cfg, fbs)
    got = {f["id"]: f for f in store.read_annotations(cfg)["state"]["charts"][0]["feedback"]}
    assert got == {op["id"]: _value(op) for op in fbs}
    assert all("answer" not in got[i] and "dag" not in got[i] for i in ("f-pc-1", "f-pc-2", "f-pc-3"))
    assert list(got["f-pc-2"]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target", "source",
                                   "note", "nodes", "family_start", "reference"]
    assert list(got["f-pc-3"]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target", "source",
                                   "note", "issue", "reference"]
    assert list(got["f-pc-4"]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target", "source",
                                   "answer", "note", "dag", "reference"]


def test_feedback_with_answer_can_be_rewritten_without_it(tmp_path):
    """带 answer、带 issue 的一条 range 反馈(picked / neg / 有 note)先存进去,再用同一个编号改成不带 answer 的:
    收,重放出新值;之后还能照旧形状再存别的反馈(旧页面发来的保存一直收)。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    old = _feedback("f-pc-1", "2024-03-06", "2024-03-12", target="range", note="这一段不该买", issue="i-pc-1")
    store.append_batch(cfg, [old])
    new = _plain("f-pc-1", "2024-03-06", "2024-03-12", target="range", note="这一段不该买", nodes=["plateau"],
                 issue="i-pc-1", base=_rev(cfg, "feedback", "f-pc-1"))
    store.append_batch(cfg, [new])
    result = store.read_annotations(cfg)
    assert result["state"]["charts"][0]["feedback"] == [_value(new)]
    assert "answer" not in result["state"]["charts"][0]["feedback"][0]
    assert result["conflicts"] == [] and result["violations"] == []

    store.append_batch(cfg, [_feedback("f-pc-2", "2024-03-13", answer="off_pattern", note=None, nodes=["plateau"])])
    assert len(store.read_annotations(cfg)["state"]["charts"][0]["feedback"]) == 2


def test_files_with_every_old_feedback_shape_still_replay_and_can_be_edited(tmp_path):
    """读文件和保存用的是同一套取值规则:文件里带 answer 的各种写法(neg + note、off_pattern 只点 node、
    off_pattern + dag + note、三样都有并共享 issue、neg 带 node,都没存基准 event 起止)原样读得出;每一条都能
    作为修改的基础,改写成不带 answer 的(没写 note 的那条补上一句;起止没变,不补 reference),重放出改后的值。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    olds = [
        _feedback("f-pc-1", "2024-03-08", reference=None),
        _feedback("f-pc-2", "2024-03-11", answer="off_pattern", note=None, nodes=["plateau"], reference=None),
        _feedback("f-pc-3", "2024-03-12", answer="off_pattern", note="整体都不像", dag=True, reference=None),
        _feedback("f-pc-4", "2024-03-13", answer="off_pattern", note="阶跃太缓", nodes=["step"], dag=True,
                  issue="i-pc-1", reference=None),
        _feedback("f-pc-5", "2024-03-14", answer="off_pattern", note="阶跃太缓", nodes=["step"], dag=True,
                  issue="i-pc-1", reference=None),
        _feedback("f-pc-6", "2024-03-06", "2024-03-07", target="family", family_start="2024-02-20",
                  nodes=["plateau"], reference=None),
    ]
    _write_raw(adir, "pc", "20261103T090000.000Z", 1, olds)        # 直接写文件:只经过读文件时的校验
    result = store.read_annotations(cfg)
    assert {f["id"]: f for f in result["state"]["charts"][0]["feedback"]} == {op["id"]: _value(op) for op in olds}
    assert result["violations"] == []

    def plain_of(op, **changes):
        v = {k: x for k, x in op["value"].items() if k not in ("answer", "dag")}
        return _op("feedback", op["id"], {**v, **changes}, _rev(cfg, "feedback", op["id"]))

    with pytest.raises(store.BatchRejected) as e:                  # 没写 note 的那条:不补一句存不成不带 answer 的
        store.append_batch(cfg, [plain_of(olds[1])])
    assert "note" in e.value.reasons[0]["message"]
    news = [plain_of(olds[0]), plain_of(olds[1], note="补一句"), plain_of(olds[2]),
            plain_of(olds[3]),                                     # 只改写共享 issue 的其中一处:内容没变,放行
            plain_of(olds[5])]
    store.append_batch(cfg, news)
    got = {f["id"]: f for f in store.read_annotations(cfg)["state"]["charts"][0]["feedback"]}
    assert got == {**{op["id"]: _value(op) for op in news}, "f-pc-5": _value(olds[4])}
    assert [i for i, f in got.items() if "answer" in f] == ["f-pc-5"]


def test_blind_marks_cannot_be_changed_or_deleted(tmp_path):
    """盲看标记改 answer、改 note、改成 picked、删掉都被拒;改、删 picked 的反馈和别的操作照常放行。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    blind = _feedback("f-pc-1", "2024-03-08", source="random", answer="pos", note=None)
    store.append_batch(cfg, [blind, _feedback("f-pc-2", "2024-03-11")])
    v, base = blind["value"], _rev(cfg, "feedback", "f-pc-1")
    for value in ({**v, "answer": "neg", "note": "看着不像"},
                  {**v, "note": "补一句"},
                  {**v, "source": "picked", "answer": "neg", "note": "先改成 picked"},
                  None):
        before = _hashes(adir)
        with pytest.raises(store.BatchRejected) as e:
            store.append_batch(cfg, [_op("feedback", "f-pc-1", value, base),
                                     _box("b-pc-3", "2024-03-01", "2024-03-05")])
        assert [(r["code"], r["feedback"]) for r in e.value.reasons] == [("blind_immutable", "f-pc-1")]
        assert _hashes(adir) == before

    store.append_batch(cfg, [_feedback("f-pc-2", "2024-03-11", answer="off_pattern", note=None, nodes=["plateau"],
                                       base=_rev(cfg, "feedback", "f-pc-2")),
                             _box("b-pc-3", "2024-03-01", "2024-03-05")])
    store.append_batch(cfg, [_delete("feedback", "f-pc-2", _rev(cfg, "feedback", "f-pc-2"))])
    result = store.read_annotations(cfg)
    assert result["violations"] == []
    assert result["state"]["charts"][0]["feedback"] == [_value(blind)]


def test_blind_mark_changed_by_sync_is_listed_not_changed(tmp_path):
    """同步来的批次不经保存校验:改了或删了盲看标记,读结果在 violations 里列出来,数据照原样;
    这之后保存时只许把它改回原样。"""
    adir = _adir(tmp_path)
    pc = _cfg(adir, "pc")
    blind = _feedback("f-upc-1", "2024-03-08", source="random", answer="pos", note=None)
    v = blind["value"]
    store.append_batch(_cfg(adir, "upc"), [blind], now=_at(9))
    _write_raw(adir, "upc", "20261103T091000.000Z", 2,
               [_op("feedback", "f-upc-1", {**v, "answer": "neg", "note": "改了"}, _rev(pc, "feedback", "f-upc-1"))])
    result = store.read_annotations(pc)
    [viol] = result["violations"]
    assert (viol["code"], viol["feedback"]) == ("blind_immutable", "f-upc-1")
    assert "answer" in viol["message"] and "note" in viol["message"]
    assert result["state"]["charts"][0]["feedback"][0]["answer"] == "neg"

    with pytest.raises(store.BatchRejected) as e:              # 接着改:拒
        store.append_batch(pc, [_op("feedback", "f-upc-1", {**v, "answer": "off_pattern", "note": "再改"},
                                    _rev(pc, "feedback", "f-upc-1"))], now=_at(9, 20))
    assert [r["code"] for r in e.value.reasons] == ["blind_immutable"]
    store.append_batch(pc, [_op("feedback", "f-upc-1", v, _rev(pc, "feedback", "f-upc-1"))], now=_at(9, 20))
    assert store.read_annotations(pc)["violations"] == []      # 改回原样:放行,不再列

    _write_raw(adir, "upc", "20261103T093000.000Z", 3, [_delete("feedback", "f-upc-1", _rev(pc, "feedback", "f-upc-1"))])
    result = store.read_annotations(pc)
    [viol] = result["violations"]
    assert (viol["code"], viol["feedback"]) == ("blind_immutable", "f-upc-1") and "删" in viol["message"]
    assert result["state"]["charts"] == []


# ---------------------------------------------------------------- 会话定格:machines 与 as_of

def test_schema_unchanged_and_golden_v1_machines():
    assert store.SCHEMA == "path2_web.annotation/1"
    got = store.read_annotations(_cfg(FIXTURE / "batches", "pc"))
    assert got["machines"] == {"pc": {"through": 3}, "upc": {"through": 2}}
    assert all("feedback" not in c for c in got["state"]["charts"])


def test_machines_through_counts_only_contiguous_seqs(tmp_path):
    """序号从 1 起连续到哪算到哪:pc 有 1、1、2、4(同号两个文件不影响)→ 2;upc 缺 1 号 → 0。"""
    adir = _adir(tmp_path)
    for n, (machine, ts, seq) in enumerate([("pc", "20261103T090000.000Z", 1), ("pc", "20261103T090500.000Z", 1),
                                            ("pc", "20261103T091000.000Z", 2), ("pc", "20261103T092000.000Z", 4),
                                            ("upc", "20261103T091500.000Z", 2)], start=1):
        _write_raw(adir, machine, ts, seq, [_box(f"b-{machine}-{n}", "2024-03-01", "2024-03-05")])
    assert store.read_annotations(_cfg(adir, "pc"))["machines"] == {"pc": {"through": 2}, "upc": {"through": 0}}


def test_as_of_without_gap_reads_back_the_state_at_that_time(tmp_path):
    """两台交错写同一个目录:定格时记下 {机器: through},之后再怎么改,按它截出来的状态都等于当时读到的。"""
    adir = _adir(tmp_path)
    pc, upc = _cfg(adir, "pc"), _cfg(adir, "upc")
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05")], now=_at(9))
    store.append_batch(upc, [_feedback("f-upc-2", "2024-03-08")], now=_at(9, 5))
    store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-04", base=_rev(pc, "box", "b-pc-1"))],
                       now=_at(9, 10))
    then = store.read_annotations(pc)
    assert then["machines"] == {"pc": {"through": 2}, "upc": {"through": 1}}
    frozen = {m: x["through"] for m, x in then["machines"].items()}

    store.append_batch(upc, [_box("b-pc-1", "2024-03-01", "2024-03-03", base=_rev(upc, "box", "b-pc-1")),
                             _delete("feedback", "f-upc-2", _rev(upc, "feedback", "f-upc-2"))], now=_at(9, 20))
    store.append_batch(pc, [_feedback("f-pc-3", "2024-03-12")], now=_at(9, 30))
    now = store.read_annotations(pc)
    assert now["machines"] == {"pc": {"through": 3}, "upc": {"through": 2}}
    assert now["state"] != then["state"]

    past = store.read_annotations(pc, as_of=frozen)
    assert past["state"] == then["state"]
    assert past["conflicts"] == [] and past["unsynced"] == []
    assert past["machines"] == now["machines"]                  # machines 照全部文件算,不受 as_of 影响


def test_as_of_with_gap_replays_only_batches_up_to_the_cut(tmp_path):
    """upc 的 2 号还没同步到、3 号先到了:through 停在 1;按它截出的状态等于只重放 pc 1 号与 upc 1 号,
    3 号被截掉(下一轮会被当成新的再报一次)。as_of 里没有的机器整台截掉。"""
    pc_dir, upc_dir, want_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc"), _adir(tmp_path, "want")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    p1 = store.append_batch(pc, [_box("b-pc-1", "2024-03-01", "2024-03-05")], now=_at(9))
    u1 = store.append_batch(upc, [_box("b-upc-1", "2023-05-01", "2023-05-20", symbol="MSFT")], now=_at(9, 5))
    u2 = store.append_batch(upc, [_box("b-upc-1", "2023-05-01", "2023-05-19", symbol="MSFT",
                                       base=_rev(upc, "box", "b-upc-1"))], now=_at(9, 10))
    u3 = store.append_batch(upc, [_feedback("f-upc-2", "2023-05-22", symbol="MSFT")], now=_at(9, 15))
    for name in (u1, u3):
        shutil.copy2(upc_dir / name, pc_dir / name)
    shutil.copy2(pc_dir / p1, want_dir / p1)
    shutil.copy2(upc_dir / u1, want_dir / u1)

    full = store.read_annotations(pc)
    assert full["machines"] == {"pc": {"through": 1}, "upc": {"through": 1}}
    assert "feedback" in full["state"]["charts"][1]           # 3 号已到,不截时照常重放
    frozen = {m: x["through"] for m, x in full["machines"].items()}
    cut = store.read_annotations(pc, as_of=frozen)
    assert cut["state"] == store.read_annotations(_cfg(want_dir, "pc"))["state"]
    assert "feedback" not in cut["state"]["charts"][1]

    only_pc = store.read_annotations(pc, as_of={"pc": 1})
    assert [c["symbol"] for c in only_pc["state"]["charts"]] == ["AAPL"]

    shutil.copy2(upc_dir / u2, pc_dir / u2)                     # 缺的 2 号到了:through 接到 3
    full = store.read_annotations(pc)
    assert full["machines"] == {"pc": {"through": 1}, "upc": {"through": 3}}
    assert store.read_annotations(pc, as_of={"pc": 1, "upc": 3})["state"] == full["state"]


def test_batch_changes_gives_values_before_and_after_that_batch(tmp_path):
    """一个批次改了什么:按重放顺序,这一批之前的值(新建为 None)与这一批写的值,连同写它的机器和序号;之后的批次
    不影响。批次不在 → KeyError。"""
    pc = _cfg(_adir(tmp_path), "pc")
    store.append_batch(pc, [_plain("f-pc-1", "2024-03-08", note="第一句")], now=_at(9))
    b2 = store.append_batch(pc, [_plain("f-pc-1", "2024-03-08", note="改过", base=_rev(pc, "feedback", "f-pc-1")),
                                 _box("b-pc-2", "2024-03-01", "2024-03-05")], now=_at(9, 5))
    store.append_batch(pc, [_plain("f-pc-1", "2024-03-08", note="又改", base=_rev(pc, "feedback", "f-pc-1"))],
                       now=_at(9, 10))
    got = store.batch_changes(pc, b2[:-len(".json")])
    assert (got["machine"], got["seq"]) == ("pc", 2)
    assert [(o["kind"], o["id"]) for o in got["ops"]] == [("feedback", "f-pc-1"), ("box", "b-pc-2")]
    fb, box = got["ops"]
    assert (fb["before"]["note"], fb["after"]["note"]) == ("第一句", "改过")
    assert box["before"] is None and box["after"]["start"] == "2024-03-01"
    with pytest.raises(KeyError):
        store.batch_changes(pc, "pc-20261103T000000.000Z-9")


# 三种 target 的旧记录(补存之前写下的,不带 reference):整族、一天、一段
_OLD_SHAPES = {
    "family": lambda oid, **kw: _family(oid, **kw),
    "point": lambda oid, **kw: _plain(oid, "2024-03-08", **kw),
    "range": lambda oid, **kw: _plain(oid, "2024-03-06", "2024-03-12", target="range", **kw),
}


@pytest.mark.parametrize("target", list(_OLD_SHAPES))
def test_reference_kept_once_written_and_retaken_on_resize(tmp_path, target):
    """反馈的 reference(spec 6.13 记录字段、改起止,第 10 节「反馈存基准 event 的记录形状」),三种 target 一样:
    - 新建的必须带(见 test_rejects_malformed_feedback 里「必须带 reference」各例);
    - 没带它的旧记录(直接写文件)读得出,改 note 照样存得进(不补),也能补上(补存走这条路);
    - 带着它的,起止没变时改 note、nodes 原样带着就收;改了、去掉了都拒;
    - 删掉再按原值写回(撤销删除:base 是删除那次修改,不算新建)照收,没带它的旧记录删了再写回也收;
    - 拖竖带的边改起止(start、end、target 变了,改成 range、去掉 family_start):带着按当前版重取的起止就收,
      旧值丢弃;不带的拒(没补存过的旧记录拖边也一样要带)。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    make = _OLD_SHAPES[target]
    _write_raw(adir, "pc", "20261103T090000.000Z", 1, [make("f-pc-1", reference=None), make("f-pc-2", reference=None)])
    assert all("reference" not in f for f in store.read_annotations(cfg)["state"]["charts"][0]["feedback"])

    def rejected(op, fragment):
        before = _hashes(adir)
        with pytest.raises(store.BatchRejected) as e:
            store.append_batch(cfg, [op])
        [reason] = e.value.reasons
        assert reason["code"] == "bad_op" and fragment in reason["message"]
        assert _hashes(adir) == before

    def rev(oid):
        return _rev(cfg, "feedback", oid)

    def resized(oid, reference):
        return _plain(oid, "2024-03-05", "2024-03-14", target="range", note="再改", nodes=["step"],
                      reference=reference, base=rev(oid))

    def current(oid):
        return {f["id"]: f for f in store.read_annotations(cfg)["state"]["charts"][0]["feedback"]}[oid]

    store.append_batch(cfg, [make("f-pc-1", reference=None, note="改一句", base=rev("f-pc-1"))])       # 改 note 不补
    assert "reference" not in current("f-pc-1")
    store.append_batch(cfg, [make("f-pc-1", reference=REF_ONE, note="改一句", base=rev("f-pc-1"))])    # 补上
    store.append_batch(cfg, [make("f-pc-1", reference=REF_ONE, note="再改", nodes=["step"], base=rev("f-pc-1"))])
    assert current("f-pc-1")["reference"] == REF_ONE and current("f-pc-1")["note"] == "再改"

    rejected(make("f-pc-1", reference=REF_TWO, base=rev("f-pc-1")), "写下后不能改")
    rejected(make("f-pc-1", reference=None, base=rev("f-pc-1")), "写下后不能改")

    store.append_batch(cfg, [_delete("feedback", "f-pc-1", rev("f-pc-1"))])
    store.append_batch(cfg, [make("f-pc-1", reference=REF_ONE, note="再改", nodes=["step"], base=rev("f-pc-1"))])
    assert current("f-pc-1")["reference"] == REF_ONE
    store.append_batch(cfg, [_delete("feedback", "f-pc-2", rev("f-pc-2"))])                         # 没补存过的
    store.append_batch(cfg, [make("f-pc-2", reference=None, base=rev("f-pc-2"))])
    assert "reference" not in current("f-pc-2")

    rejected(resized("f-pc-1", None), "改了起止")
    rejected(resized("f-pc-2", None), "改了起止")
    store.append_batch(cfg, [resized("f-pc-1", REF_TWO)])                                           # 重取,旧值丢弃
    store.append_batch(cfg, [resized("f-pc-2", REF_TWO)])
    for oid in ("f-pc-1", "f-pc-2"):
        fb = current(oid)
        assert (fb["target"], fb["start"], fb["end"], fb["reference"]) == ("range", "2024-03-05", "2024-03-14", REF_TWO)
        assert "family_start" not in fb


# ---------------------------------------------------------------- 新写法:一行一行的原话(lines)与切法记录

LINES_FIXTURE = Path(__file__).parent / "fixtures" / "annotation_lines_v1"
_V = "0123456789abcdef"
_STEP = {"node": "step", "seen": [["2024-02-26", "2024-02-27"]], "ver": _V, "ref": ["2024-02-26", "2024-02-27"],
         "seen_from": "hit"}


def _line(*body, **extra) -> dict:
    """一行:body 是字串与原子交替(原子写成 {"atom": …});extra 是 nodes、stretch、issue、from。"""
    return {"body": list(body), **extra}


def _lfb(oid, start, lines, end=None, *, note=None, nodes=None, **extra):
    """一条带 lines 的反馈(不带 answer 的形状);note、nodes 缺省按 lines 派生(要造对不上的就显式给)。"""
    op = _plain(oid, start, end, note=store.lines_note(lines) if note is None else note, **extra)
    v = op["value"]
    derived = store.lines_nodes(lines) if nodes is None else nodes
    if derived:
        v["nodes"] = derived
    v["lines"] = lines
    return op


def _lsample(oid, date, lines, *, note=None, **extra):
    """一个带 lines 的正样本;note 缺省按 lines 派生,派生为空串时不带。"""
    n = store.lines_note(lines) if note is None else note
    op = _sample(oid, date, [], pattern="new_step", **extra)
    if n:
        op["value"]["note"] = n
    op["value"]["lines"] = lines
    return op


def _lblind(oid, date, lines, answer="neg", **extra):
    """一条带 lines 的盲看标记(source random);note、nodes 按 lines 派生(空的不带)。"""
    n = store.lines_note(lines)
    op = _feedback(oid, date, source="random", answer=answer, note=n or None, **extra)
    if store.lines_nodes(lines):
        op["value"]["nodes"] = store.lines_nodes(lines)
    op["value"]["lines"] = lines
    return op


def _cut(oid, node="step", seen=(("2024-02-26", "2024-02-27"),), symbol="AAPL", base=None, **extra):
    """一份切法记录;缺省是 AAPL new_step 的 step、见到一段,extra 里给 start / end / deny / add / ref / note。"""
    v = {"id": oid, "symbol": symbol, "pattern": "new_step", "app_id": "new_step", "app_ver": _V, "node": node,
         "seen": [list(s) for s in seen], **extra}
    return _op("annotated_cut", oid, v, base)


def _cuts(cfg, symbol="AAPL") -> list[dict]:
    charts = {c["symbol"]: c for c in store.read_annotations(cfg)["state"]["charts"]}
    return charts[symbol].get("annotated_cuts", [])


def _rejected(adir, cfg, ops, code, fragment="") -> list[dict]:
    """这一批整批被拒、一个文件都不写;每条原因的 code 都是给的那个,其中至少一条的话里有 fragment。"""
    before = _hashes(adir)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, ops)
    assert {r["code"] for r in e.value.reasons} == {code}
    assert any(fragment in r["message"] for r in e.value.reasons)
    assert _hashes(adir) == before
    return e.value.reasons


def _rejected_alone(tmp_path, op, fragment) -> None:
    """只有这一条的一批被拒:恰好一条 bad_op,话里有 fragment;一个文件都不写。"""
    adir = _adir(tmp_path)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(_cfg(adir, "pc"), [op])
    [reason] = e.value.reasons
    assert reason["code"] == "bad_op" and fragment in reason["message"], reason
    assert list(adir.iterdir()) == []


def test_golden_v1_still_replays_key_for_key_and_has_no_cut_key():
    """新写法是加法:旧的 golden 批次重放结果逐键(连键的先后)不变,没有切法记录的股票不出 annotated_cuts 键。"""
    got = store.read_annotations(_cfg(FIXTURE / "batches", "pc"))
    expected = json.loads((FIXTURE / "expected.json").read_text(encoding="utf-8"))
    assert json.dumps(got["state"], ensure_ascii=False) == json.dumps(expected["state"], ensure_ascii=False)
    assert all("annotated_cuts" not in c for c in got["state"]["charts"])
    assert got["revs"]["annotated_cut"] == {}


def test_lines_fixture_replays_to_fixed_state():
    """新写法的例子标注(fixtures/annotation_lines_v1):带 lines 的反馈、正样本、盲看标记,共享的一行,
    各种切法记录,删掉的反馈留下的切法记录,只有切法记录的股票——重放结果与 expected.json 逐键(连键的先后)一致。
    前端单测(path2_web_ui/tests/annotate.lines-store.spec.ts)用同一份批次文件比乐观重放。"""
    got = store.read_annotations(_cfg(LINES_FIXTURE / "batches", "pc"))
    expected = json.loads((LINES_FIXTURE / "expected.json").read_text(encoding="utf-8"))
    assert json.dumps(got["state"], ensure_ascii=False) == json.dumps(expected["state"], ensure_ascii=False)
    assert got["next_seq"] == expected["next_seq"]
    assert got["conflicts"] == [] and got["unsynced"] == [] and got["violations"] == []
    charts = {c["symbol"]: c for c in got["state"]["charts"]}
    assert list(charts["AAPL"]) == ["symbol", "boxes", "samples", "feedback", "annotated_cuts"]
    assert charts["TSLA"] == {"symbol": "TSLA", "boxes": [], "samples": [],
                              "annotated_cuts": charts["TSLA"]["annotated_cuts"]}       # 只有切法记录的股票
    assert "annotated_cuts" not in charts["MSFT"] and "annotated_cuts" not in charts["NVDA"]
    assert [c["id"] for c in charts["AAPL"]["annotated_cuts"]] == ["c-pc-8", "c-pc-13", "c-pc-7", "c-pc-10"]
    assert "f-pc-1" not in {f["id"] for c in got["state"]["charts"] for f in c.get("feedback", [])}


def test_lines_round_trip_for_feedback_sample_and_blind(tmp_path):
    """带 lines 的反馈、正样本、盲看标记合法写进去、重放原样;lines 排在键序最后(旧记录的键序不变);
    note、nodes 等于由 lines 派生的(note 不 trim:只挂行首的空行也照样连上换行)。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    lines = [_line("阶跃", {"atom": "放量不够"}, nodes=[_STEP], issue="i-pc-1"),
             _line({"atom": "持续阴跌"}, "🙂𠀀", stretch={"start": "2024-03-01", "to_day": True}),
             _line(nodes=[{"node": "plateau", "seen": [], "ver": _V, "show": False}, _STEP])]
    ops = [_lfb("f-pc-1", "2024-03-08", lines, nodes=["step", "plateau"]),
           _lfb("f-pc-2", "2024-03-06", [_line("一句")], end="2024-03-08", target="range"),
           _lsample("s-pc-3", "2024-03-12", [_line({"atom": "稳定了"}, nodes=[{**_STEP, "seen_from": "candidate"}],
                                                   **{"from": "f-pc-1"})]),
           _lsample("s-pc-4", "2024-03-13", [_line(nodes=[_STEP])]),                     # 只挂行首:note 为空不带
           _lblind("f-pc-5", "2024-04-02", [_line("看着像", {"atom": "持续阴跌"})]),
           _lblind("f-pc-6", "2024-04-03", [_line(stretch={"start": "2024-03-25", "end": "2024-03-29"})],
                   answer="pos")]
    store.append_batch(cfg, ops)
    st = store.read_annotations(cfg)["state"]
    [chart] = st["charts"]
    fbs = {f["id"]: f for f in chart["feedback"]}
    smps = {s["id"]: s for s in chart["samples"]}
    for op in ops:
        assert {**fbs, **smps}[op["id"]] == _value(op)
    assert fbs["f-pc-1"]["note"] == "阶跃放量不够\n持续阴跌🙂𠀀\n"
    assert list(fbs["f-pc-1"]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target", "source",
                                   "note", "nodes", "reference", "lines"]
    assert list(smps["s-pc-3"]) == ["id", "date", "pattern", "judgment", "members", "note", "lines"]
    assert "note" not in smps["s-pc-4"]
    assert store.lines_nodes(lines) == ["step", "plateau"]


@pytest.mark.parametrize("op, fragment", [
    # note、nodes 与 lines 对不上
    (_lfb("f-pc-1", "2024-03-08", [_line("一句")], note="别的话"), "note 应等于"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句"), _line("两句")], note="一句两句"), "note 应等于"),   # 少了换行
    (_lfb("f-pc-1", "2024-03-08", [_line(" 一句 ")], note="一句"), "note 应等于"),            # 不 trim
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[_STEP])], nodes=[]), "nodes 应为"),     # 挂了 node 没派生
    (_lfb("f-pc-1", "2024-03-08", [_line("一句")], nodes=["step"]), "nodes 应为"),               # 没挂却点了
    (_lfb("f-pc-1", "2024-03-08", [_line("一", nodes=[_STEP]), _line("二", nodes=[{**_STEP, "node": "plateau"}])],
          nodes=["plateau", "step"]), "nodes 应为"),                                            # 先后不对
    (_lsample("s-pc-1", "2024-03-12", [_line("稳定了")], note="稳住了"), "note 应等于"),
    # 整条至少一行有字
    (_lfb("f-pc-1", "2024-03-08", [_line(nodes=[_STEP]), _line(nodes=[_STEP])]), "note 不能为空"),
    # 原话元素
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", 3)], note="一句3"), "元素只能是"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", {"atom": ""})], note="一句"), "元素只能是"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"atom": "放量", "start": 0})], note="放量"), "元素只能是"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"text": "放量"})], note="放量"), "元素只能是"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", "")], note="一句"), "字串应非空"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句\n两句")], note="一句\n两句"), "不含换行"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"atom": "放\n量"})], note="放\n量"), "元素只能是"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", "两句")], note="一句两句"), "相邻两个字串"),
    (_lfb("f-pc-1", "2024-03-08", [{"body": "一句"}], note="一句"), "body 应为数组"),
    # 行与 lines 的结构
    (_lfb("f-pc-1", "2024-03-08", [], note="x"), "lines 应为非空数组"),
    (_lfb("f-pc-1", "2024-03-08", [{"nodes": [_STEP]}], note="x"), "缺少 ['body']"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", color="red")]), "多出 ['color']"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[])]), "nodes 应为非空数组"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", **{"from": ""})]), "from"),
    # 行首挂的 node
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "node": ""}])], nodes=[]), "node 应为非空字符串"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "seen": [["2025-12-30", "2026-01-02"]]}])]),
     "2025-12-31"),                                                                              # 见到的段越过训练段末日
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "seen": [["2024-02-27", "2024-02-26"]]}])]),
     "晚于 end"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "seen": [["2024-02-26"]]}])]), "[start, end]"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "ref": ["2024-02-30", "2024-03-01"]}])]),
     "不是真实日期"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{k: v for k, v in _STEP.items() if k != "ver"}])]),
     "缺少 ['ver']"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "show": True}])]), "show 只存 false"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", nodes=[{**_STEP, "seen_from": "guess"}])]), "seen_from"),
    # 现象时段
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", stretch={"start": "2025-12-29", "end": "2026-01-05"})]),
     "2025-12-31"),                                                                              # 越过训练段末日
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", stretch={"start": "2024-03-05", "end": "2024-03-01"})]), "晚于 end"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", stretch={"start": "2024-03-01", "to_day": False})]), "to_day"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", stretch={"start": "2024-03-01", "end": "2024-03-05",
                                                          "to_day": True})]), "应为 {start, end}"),
    (_lsample("s-pc-1", "2024-03-12", [_line("一句", stretch={"start": "2024-03-01", "end": "2024-03-05"})]),
     "正样本的行不挂现象时段"),
    # 共享标识
    (_lfb("f-pc-1", "2024-03-08", [_line("一句", issue="")]), "issue 应为非空字符串"),
    (_lfb("f-pc-1", "2024-03-08", [_line("一句")], issue="i-pc-1"), "不带顶层 issue"),
    (_lsample("s-pc-1", "2024-03-12", [_line("一句", issue="i-pc-1")]), "只有用户自己挑的反馈的行能带 issue"),
    (_lblind("f-pc-1", "2024-03-08", [_line("一句", issue="i-pc-1")]), "只有用户自己挑的反馈的行能带 issue"),
])
def test_rejects_malformed_lines(tmp_path, op, fragment):
    """lines 的每条形状规则各一例:只违反这一条,整批拒收、一个文件都不写。"""
    _rejected_alone(tmp_path, op, fragment)


def test_shared_line_must_keep_one_body_while_heads_differ(tmp_path):
    """共享的一行(行上带同一个 issue):各处原话连同原子必须相同,行首、from 各处不同照样放行;新加一处原话不同、
    只改其中一处、原子换成同样的字都被拒(issue_diverged);各处一起改、一处去掉 issue 另立,放行。
    行上的 issue 和旧形状的顶层 issue 各比各的。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    body = ("阶跃", {"atom": "放量不够"})
    store.append_batch(cfg, [
        _lfb("f-pc-1", "2024-03-08", [_line(*body, nodes=[_STEP], issue="i-pc-1"), _line("这一处自己的话")]),
        _lfb("f-pc-2", "2023-05-22", [_line(*body, issue="i-pc-1", stretch={"start": "2023-05-15", "to_day": True},
                                            **{"from": "f-pc-1"})], symbol="MSFT"),
        _feedback("f-pc-3", "2024-03-11", note="旧形状、顶层同名", issue="i-pc-1")])     # 不和行上的比

    reasons = _rejected(adir, cfg, [_lfb("f-pc-4", "2024-03-13", [_line("阶跃", {"atom": "放量太少"}, issue="i-pc-1")])],
                        "issue_diverged", "共享的一行 i-pc-1")
    assert [r["issue"] for r in reasons] == ["i-pc-1"]
    _rejected(adir, cfg, [_lfb("f-pc-4", "2024-03-13", [_line("阶跃放量不够", issue="i-pc-1")])],
              "issue_diverged")                                                       # 字一样、没标原子也不算同一行
    _rejected(adir, cfg, [_lfb("f-pc-1", "2024-03-08", [_line("阶跃", {"atom": "放量不足"}, issue="i-pc-1")],
                               base=_rev(cfg, "feedback", "f-pc-1"))], "issue_diverged")      # 只改一处

    new_body = ("阶跃", {"atom": "放量不足"})
    store.append_batch(cfg, [                                                         # 各处一起改,行首照旧各管各的
        _lfb("f-pc-1", "2024-03-08", [_line(*new_body, nodes=[_STEP], issue="i-pc-1"), _line("这一处自己的话")],
             base=_rev(cfg, "feedback", "f-pc-1")),
        _lfb("f-pc-2", "2023-05-22", [_line(*new_body, issue="i-pc-1")], symbol="MSFT",
             base=_rev(cfg, "feedback", "f-pc-2"))])
    store.append_batch(cfg, [                                                         # 这一处另立:去掉 issue
        _lfb("f-pc-2", "2023-05-22", [_line("其实是另一回事")], symbol="MSFT", base=_rev(cfg, "feedback", "f-pc-2")),
        _lfb("f-pc-4", "2024-03-13", [_line(*new_body, issue="i-pc-1")])])             # 复用:和现有的一样
    fbs = {f["id"]: f for c in store.read_annotations(cfg)["state"]["charts"] for f in c["feedback"]}
    assert [line.get("issue") for line in fbs["f-pc-1"]["lines"]] == ["i-pc-1", None]
    assert fbs["f-pc-4"]["lines"][0]["body"] == list(new_body) and "issue" not in fbs["f-pc-2"]["lines"][0]
    assert fbs["f-pc-3"]["issue"] == "i-pc-1"
    _rejected(adir, cfg, [_feedback("f-pc-5", "2024-03-14", note="另一句", issue="i-pc-1")],
              "issue_diverged", "pattern、note、nodes")                                  # 旧形状的整段校验照旧


def test_annotated_cut_round_trip_and_bucketing(tmp_path):
    """切法记录三种写法(拨过或认可过的、否认、补认带不带日期、带不带样本日)写进去、重放原样,挂在各自股票下;排序按
    node、用户那段、编号;只有切法记录的股票照样在 charts 里;没有的股票不出 annotated_cuts 键;编号和别的对象共用
    序列;不带样本日的补认(旧形状)照收。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    cuts = [
        _cut("c-pc-1", start="2024-02-23", ref=["2024-02-26", "2024-02-27"], note="起点早一天"),
        _cut("c-pc-2", node="plateau", seen=[("2024-02-28", "2024-03-05")], deny=True),
        _cut("c-pc-3", seen=[], add=True),
        _cut("c-pc-4", seen=[], add=True, start="2024-03-20", end="2024-03-22"),
        _cut("c-pc-5", seen=[("2024-01-02", "2024-01-10"), ("2024-01-02", "2024-01-12")], end="2024-01-15",
             symbol="TSLA"),                                                          # 开口的一族
        _cut("c-pc-6", seen=[("2024-03-04", "2024-03-06")], start="2024-03-04", end="2024-03-07"),   # 认可起点
        _cut("c-pc-8", node="plateau", seen=[], add=True, start="2024-04-01", end="2024-04-03",
             sample_date="2024-04-05", note="这里该有"),                                # 补认记下样本日
    ]
    store.append_batch(cfg, [*cuts, _box("b-pc-7", "2024-01-02", "2024-01-05", symbol="NVDA")])
    result = store.read_annotations(cfg)
    charts = {c["symbol"]: c for c in result["state"]["charts"]}
    assert list(charts) == ["AAPL", "NVDA", "TSLA"]
    by_id = {op["id"]: _value(op) for op in cuts}
    assert charts["AAPL"]["annotated_cuts"] == [by_id[i] for i in ("c-pc-2", "c-pc-8", "c-pc-3", "c-pc-1", "c-pc-6", "c-pc-4")]
    assert list(charts["AAPL"]) == ["symbol", "boxes", "samples", "annotated_cuts"]
    assert charts["TSLA"] == {"symbol": "TSLA", "boxes": [], "samples": [], "annotated_cuts": [by_id["c-pc-5"]]}
    assert "annotated_cuts" not in charts["NVDA"]
    got = {c["id"]: c for c in charts["AAPL"]["annotated_cuts"]}
    assert list(got["c-pc-1"]) == ["id", "pattern", "app_id", "app_ver", "node", "seen", "start", "ref", "note"]
    assert list(got["c-pc-8"]) == ["id", "pattern", "app_id", "app_ver", "node", "seen", "start", "end", "add", "note",
                                   "sample_date"]
    assert sorted(result["revs"]["annotated_cut"]) == [f"c-pc-{n}" for n in (1, 2, 3, 4, 5, 6, 8)]
    assert result["next_seq"] == 9
    assert store.cut_span(by_id["c-pc-5"]) == ("2024-01-02", "2024-01-15")
    assert store.cut_span(by_id["c-pc-2"]) == ("2024-02-28", "2024-03-05")
    assert store.cut_span(by_id["c-pc-3"]) is None


@pytest.mark.parametrize("op, fragment", [
    (_cut("c-pc-1", deny=True, start="2024-02-26"), "否认(deny)不带起止"),
    (_cut("c-pc-1", deny=True, end="2024-02-27"), "否认(deny)不带起止"),
    (_cut("c-pc-1", seen=[], deny=True), "否认(deny)要带见到的段"),
    (_cut("c-pc-1", add=True, start="2024-02-26", end="2024-02-27"), "补认(add)不绑事件组"),
    (_cut("c-pc-1", seen=[], add=True, start="2024-03-20"), "start、end 都要带"),
    (_cut("c-pc-1", start="2024-02-20", sample_date="2024-03-01"), "sample_date 只跟补认"),     # 拨过的不带样本日
    (_cut("c-pc-1", deny=True, sample_date="2024-03-01"), "sample_date 只跟补认"),
    (_cut("c-pc-1", seen=[], add=True, sample_date="2024/03/01"), "sample_date 应为 YYYY-MM-DD"),
    (_cut("c-pc-1", seen=[], add=True, sample_date="2024-02-30"), "不是真实日期"),
    (_cut("c-pc-1", seen=[], add=True, sample_date="2026-01-02"), "2025-12-31"),
    (_cut("c-pc-1", deny=True, add=True), "互斥"),
    (_cut("c-pc-1", deny=False), "deny 只存 true"),
    (_cut("c-pc-1", seen=[], add="yes"), "add 只存 true"),
    (_cut("c-pc-1"), "至少有动过的一头"),
    (_cut("c-pc-1", seen=[], start="2024-02-26"), "要带见到的段"),
    (_cut("c-pc-1", start="2026-01-02"), "2025-12-31"),                                  # 晚于训练段末日
    (_cut("c-pc-1", seen=[], add=True, start="2025-12-30", end="2026-01-02"), "2025-12-31"),
    (_cut("c-pc-1", start="2024-02-30"), "不是真实日期"),
    (_cut("c-pc-1", start="2024-03-01"), "用户那段"),                                    # 起点拨过了见到的终点
    (_cut("c-pc-1", seen=[], add=True, start="2024-03-22", end="2024-03-20"), "用户那段"),
    (_cut("c-pc-1", seen=[("2024-02-27", "2024-02-26")], start="2024-02-20"), "晚于 end"),
    (_cut("c-pc-1", seen=[("2024-02-26", "2026-01-02")], start="2024-02-20"), "2025-12-31"),
    (_op("annotated_cut", "c-pc-1", {**_cut("c-pc-1", start="2024-02-20")["value"], "seen": "2024-02-26"}),
     "seen 应为数组"),
    (_cut("c-pc-1", start="2024-02-20", ref=["2024-02-27", "2024-02-26"]), "晚于 end"),
    (_cut("c-pc-1", start="2024-02-20", note=""), "note 应为非空字符串"),
    (_cut("c-pc-1", node="", start="2024-02-20"), "node 应为非空字符串"),
    (_cut("c-pc-1", symbol="../x", start="2024-02-20"), "非法代码"),
    (_cut("c-pc-1", start="2024-02-20", color="red"), "多出"),
    (_op("annotated_cut", "c-pc-1", {"id": "c-pc-1", "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step",
                                      "node": "step", "seen": [], "add": True}), "缺少 ['app_ver']"),
    (_cut("f-pc-1", start="2024-02-20"), "c-<机器名>-<序号>"),                         # 编号字母与种类不符
])
def test_rejects_malformed_annotated_cut(tmp_path, op, fragment):
    """切法记录的每条形状规则各一例:只违反这一条,整批拒收、一个文件都不写。"""
    _rejected_alone(tmp_path, op, fragment)


def test_second_cut_whose_user_span_intersects_is_rejected(tmp_path):
    """切法记录的身份(同一只股票、同一个 app、同一个 node,用户那段共用至少一根 K 线就是同一份,只比日期):
    - 拦:相交的第二份(拨过的、否认同一个 event、带日期的补认)、app 版本或 pattern 不同的照样拦、同一批两份相交、
      把已有的那份改得盖住另一份;每对只报一条,cut 是本批动到的那份;
    - 放:改已有的那份自己、首尾挨着不共用 K 线、不同 node / app / 股票、不带日期的补认(没有段)。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    store.append_batch(cfg, [_cut("c-pc-1", start="2024-02-23")])                      # 用户那段 02-23～02-27

    def dup(ops, cut, other):
        reasons = _rejected(adir, cfg, ops, "annotated_cut_duplicate", "只存一份")
        assert [(r["cut"], r["other"]) for r in reasons] == [(cut, other)]

    dup([_cut("c-pc-2", seen=[("2024-02-26", "2024-02-28")], end="2024-03-01")], "c-pc-2", "c-pc-1")
    dup([_cut("c-pc-2", deny=True)], "c-pc-2", "c-pc-1")                               # 否认同一个 event
    dup([_cut("c-pc-2", seen=[], add=True, start="2024-02-20", end="2024-02-23")], "c-pc-2", "c-pc-1")
    dup([_op("annotated_cut", "c-pc-2", {**_cut("c-pc-2", seen=[("2024-02-27", "2024-03-04")], end="2024-03-05")["value"],
                                          "app_ver": "fedcba9876543210", "pattern": "别的 pattern"})],
        "c-pc-2", "c-pc-1")                                                           # 不随 app 版本、pattern 变
    dup([_cut("c-pc-2", seen=[("2024-03-04", "2024-03-06")], start="2024-03-01"),
         _cut("c-pc-3", seen=[("2024-03-05", "2024-03-08")], end="2024-03-12")], "c-pc-2", "c-pc-3")   # 同一批

    store.append_batch(cfg, [
        _cut("c-pc-1", start="2024-02-22", base=_rev(cfg, "annotated_cut", "c-pc-1")),   # 改已有的那份自己
        _cut("c-pc-2", seen=[("2024-02-28", "2024-03-01")], end="2024-03-04"),           # 首尾挨着:02-28 起
        _cut("c-pc-3", node="plateau", deny=True),                                     # 别的 node
        _op("annotated_cut", "c-pc-4", {**_cut("c-pc-4", start="2024-02-23")["value"], "app_id": "bb_v1"}),
        _cut("c-pc-5", start="2024-02-23", symbol="MSFT"),                             # 别的股票
        _cut("c-pc-6", seen=[], add=True), _cut("c-pc-7", seen=[], add=True)])          # 不带日期的补认
    dup([_cut("c-pc-1", start="2024-02-22", end="2024-02-28", base=_rev(cfg, "annotated_cut", "c-pc-1"))],
        "c-pc-1", "c-pc-2")                                                           # 改得盖住另一份
    assert [c["id"] for c in _cuts(cfg)] == ["c-pc-3", "c-pc-6", "c-pc-7", "c-pc-1", "c-pc-4", "c-pc-2"]
    assert store.read_annotations(cfg)["violations"] == []


def test_intersecting_cuts_from_two_machines_are_listed_not_changed(tmp_path):
    """两台机器同步前各建一份、同步后才相交的切法记录:读的时候列在 violations 里,数据照原样;之后这两份里任一份
    被改(仍相交)都拒,改到不相交就放行、不再列。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_cut("c-pc-1", start="2024-02-23")], now=_at(9))
    store.append_batch(upc, [_cut("c-upc-1", end="2024-03-01")], now=_at(9, 5))
    _sync(pc_dir, upc_dir)
    result = store.read_annotations(pc)
    [viol] = result["violations"]
    assert (viol["code"], viol["cut"], viol["other"]) == ("annotated_cut_duplicate", "c-pc-1", "c-upc-1")
    assert [c["id"] for c in _cuts(pc)] == ["c-pc-1", "c-upc-1"]
    _rejected(pc_dir, pc, [_cut("c-pc-1", start="2024-02-22", base=_rev(pc, "annotated_cut", "c-pc-1"))],
              "annotated_cut_duplicate")
    store.append_batch(pc, [_cut("c-upc-1", seen=[("2024-03-04", "2024-03-06")], end="2024-03-08",
                                 base=_rev(pc, "annotated_cut", "c-upc-1"))], now=_at(9, 20))
    assert store.read_annotations(pc)["violations"] == []


def test_deleting_feedback_keeps_its_annotated_cut(tmp_path):
    """删反馈不删切法记录:同一批写下的反馈与切法记录,删掉反馈后切法记录还在,这只股票照样在 charts 里;
    切法记录自己也能删,删光了就不出 annotated_cuts 键。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_lfb("f-pc-1", "2024-03-08", [_line("阶跃起点早一天", nodes=[_STEP])]),
                             _cut("c-pc-2", start="2024-02-23")])
    store.append_batch(cfg, [_delete("feedback", "f-pc-1", _rev(cfg, "feedback", "f-pc-1"))])
    [chart] = store.read_annotations(cfg)["state"]["charts"]
    assert "feedback" not in chart and [c["id"] for c in chart["annotated_cuts"]] == ["c-pc-2"]
    store.append_batch(cfg, [_delete("annotated_cut", "c-pc-2", _rev(cfg, "annotated_cut", "c-pc-2"))])
    assert store.read_annotations(cfg)["state"]["charts"] == []


def test_blind_mark_lines_cannot_be_changed_or_deleted(tmp_path):
    """盲看标记的 lines 创建后和 answer、note 一样不能改、不能删:改一行原话(连 note 一起改)、行首多挂一个 node、去掉 lines
    (只留 note)、删整条都拒;原样写回放行。行首拨的切法照常存成切法记录(另一种记录,不动盲看标记)。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    lines = [_line("看着像", {"atom": "持续阴跌"}, nodes=[_STEP])]
    blind = _lblind("f-pc-1", "2024-03-08", lines)
    store.append_batch(cfg, [blind])
    v, base = blind["value"], _rev(cfg, "feedback", "f-pc-1")
    changed_body = [_line("看着不像", nodes=[_STEP])]
    for value in ({**v, "lines": changed_body, "note": store.lines_note(changed_body)},
                  {**v, "lines": [{**lines[0], "nodes": [_STEP, {**_STEP, "node": "plateau"}]}],
                   "nodes": ["step", "plateau"]},
                  {k: x for k, x in v.items() if k != "lines"},
                  None):
        reasons = _rejected(adir, cfg, [_op("feedback", "f-pc-1", value, base)], "blind_immutable")
        assert [r["feedback"] for r in reasons] == ["f-pc-1"]
    store.append_batch(cfg, [_op("feedback", "f-pc-1", v, base), _cut("c-pc-2", start="2024-02-23")])
    [chart] = store.read_annotations(cfg)["state"]["charts"]
    assert chart["feedback"] == [_value(blind)] and [c["id"] for c in chart["annotated_cuts"]] == ["c-pc-2"]


# ---------------------------------------------------------------- 题带出的作答(asked)与回答记录(reply)

def _asked(oid, date="2024-03-08", answer="neg", question="q-pc-1", base=None, **extra):
    """一条题带出的作答:缺省答「不是」、这一天(point)、带一段基准 event 起止、没附话;extra 覆盖任何字段。"""
    v = {"id": oid, "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step", "app_ver": _V,
         "start": date, "end": date, "target": "point", "source": "asked", "answer": answer,
         "reference": REF_ONE, "question": question, **extra}
    return _op("feedback", oid, {k: x for k, x in v.items() if x is not None}, base)


def _reply(oid, value="later", question="q-pc-2", base=None, **extra):
    return _op("reply", oid, {"id": oid, "pattern": "new_step", "question": question, "value": value, **extra}, base)


def test_asked_answers_and_replies_round_trip(tmp_path):
    """答「是」(一天、可附话)、答「不是」(这一族、附话、别的毛病)、「先放着」「不问了」(回答记录,可附话)写进去、重放原样;
    作答的键排在反馈旧键之后、回答记录在顶层 replies(按 pattern、题号、编号);回答记录和别的对象共用编号序列,
    revs 里多出 reply 一项。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    yes = _asked("f-pc-1", answer="pos", note="放量够了")
    no = _asked("f-pc-2", question="q-pc-3", target="family", family_start="2024-02-20", start="2024-03-06",
                end="2024-03-12", note="不是放量的事，是派发", other=True)
    later, drop = _reply("r-pc-3", note="等改切法"), _reply("r-pc-4", value="drop", question="q-pc-4")
    store.append_batch(cfg, [yes, no, later, drop])
    result = store.read_annotations(cfg)
    [chart] = result["state"]["charts"]
    assert chart["feedback"] == [_value(no), _value(yes)]           # 按 start 排
    assert list(chart["feedback"][0]) == ["id", "pattern", "app_id", "app_ver", "start", "end", "target", "source",
                                          "answer", "note", "family_start", "reference", "question", "other"]
    assert result["state"]["replies"] == [{k: x for k, x in later["value"].items()},
                                          {k: x for k, x in drop["value"].items()}]
    assert sorted(result["revs"]["reply"]) == ["r-pc-3", "r-pc-4"] and result["next_seq"] == 5
    assert result["violations"] == []


def test_choice_reply_round_trip(tmp_path):
    """选择题点了一个选项:回答记录 value 为 choice、option 是选项键,可附一句;重放原样,option 排在旧键之后。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    pick = _reply("r-pc-1", value="choice", option="b", question="q-pc-7", note="按横盘里看，阶跃冲高不算")
    store.append_batch(cfg, [pick])
    result = store.read_annotations(cfg)
    assert result["state"]["replies"] == [pick["value"]]
    assert list(result["state"]["replies"][0]) == ["id", "pattern", "question", "value", "note", "option"]
    assert result["violations"] == []


def test_no_reply_key_when_unused(tmp_path):
    """没用到回答记录时,读结果的 revs 不出 reply、状态不出 replies(旧标注读出的结果逐键不变);删光之后 replies
    也不出。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_plain("f-pc-1", "2024-03-08")])
    result = store.read_annotations(cfg)
    assert set(result["revs"]) == {"feature", "pattern", "box", "sample", "feedback", "annotated_cut"}
    assert "replies" not in result["state"]
    store.append_batch(cfg, [_reply("r-pc-2")])
    store.append_batch(cfg, [_delete("reply", "r-pc-2", _rev(cfg, "reply", "r-pc-2"))])
    assert "replies" not in store.read_annotations(cfg)["state"]


@pytest.mark.parametrize("op, fragment", [
    (_asked("f-pc-1", question=None), "必有 question"),
    (_asked("f-pc-1", answer="off_pattern"), "answer 应为 pos / neg"),
    (_asked("f-pc-1", answer=None), "answer 应为 pos / neg"),
    (_asked("f-pc-1", answer="pos", target="family", family_start="2024-03-01"), "target 只能是 point"),
    (_asked("f-pc-1", answer="pos", nodes=["step"]), "不带 nodes"),
    (_asked("f-pc-1", other=True), "必须附一句"),
    (_asked("f-pc-1", answer="pos", note="放量够了", other=True), "other 只跟答「不是」"),
    (_asked("f-pc-1", note="x", other=False), "other 只存 true"),
    (_asked("f-pc-1", note=""), "没附话就不带这个键"),
    (_asked("f-pc-1", dag=True, note="x"), "不带 dag"),
    (_plain("f-pc-1", "2024-03-08", question="q-pc-1"), "只有题带出的作答"),
    (_feedback("f-pc-1", "2024-03-08", source="random", other=True), "只有题带出的作答"),
    (_reply("r-pc-1", value="yes"), "value 应为 drop / later"),
    (_reply("r-pc-1", value="choice"), "value 为 choice 的必带 option"),
    (_reply("r-pc-1", value="choice", option="d"), "value 为 choice 的必带 option"),
    (_reply("r-pc-1", value="choice", option=1), "value 为 choice 的必带 option"),
    (_reply("r-pc-1", value="later", option="a"), "只有 value 为 choice 的才带 option"),
    (_reply("r-pc-1", question=""), "question 应为非空字符串"),
    (_reply("r-pc-1", note=""), "没附话就不带这个键"),
    (_reply("r-xx-1"), ""),
])
def test_rejects_malformed_answers(tmp_path, op, fragment):
    """题带出的作答、回答记录的每条取值规则各一例被拒。"""
    adir = _adir(tmp_path)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(_cfg(adir, "pc"), [op])
    assert {r["code"] for r in e.value.reasons} <= {"bad_op", "bad_new_id"}
    assert any(fragment in r["message"] for r in e.value.reasons), e.value.reasons
    assert list(adir.iterdir()) == []


def test_new_asked_answer_must_carry_reference(tmp_path):
    """题带出的作答和 picked 一样:新建的必须带 reference(页面只在 app 买那天时让答「是 / 不是」)。"""
    adir = _adir(tmp_path)
    _rejected(adir, _cfg(adir, "pc"), [_asked("f-pc-1", reference=None)], "bad_op", "必须带 reference")


def test_asked_answer_is_editable_like_feedback(tmp_path):
    """答「不是」的那条是他的反馈:能改附的话、挂行首、拖成 range(带重取的 reference)、删掉,不按盲看标记拦;改完
    仍是 asked、带着题号。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    store.append_batch(cfg, [_asked("f-pc-1")])
    lines = [_line("阶跃放量不够", nodes=[_STEP])]
    edited = _asked("f-pc-1", base=_rev(cfg, "feedback", "f-pc-1"), note=store.lines_note(lines), lines=lines,
                    nodes=["step"])
    store.append_batch(cfg, [edited])
    resized = _asked("f-pc-1", base=_rev(cfg, "feedback", "f-pc-1"), target="range", start="2024-03-07",
                     end="2024-03-08", reference=REF_TWO, note="阶跃放量不够")
    store.append_batch(cfg, [resized])
    [chart] = store.read_annotations(cfg)["state"]["charts"]
    assert chart["feedback"] == [_value(resized)] and chart["feedback"][0]["question"] == "q-pc-1"
    store.append_batch(cfg, [_delete("feedback", "f-pc-1", _rev(cfg, "feedback", "f-pc-1"))])
    assert store.read_annotations(cfg)["violations"] == []


def test_one_answer_per_question(tmp_path):
    """一道题只留一个作答:再答一次(回答记录或题带出的作答)整批被拒;同一批里删掉原来那条再答放行;两台机器同步
    前各答一次的,读的时候列进 violations、数据不改。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    store.append_batch(cfg, [_reply("r-pc-1", question="q-pc-1")])
    for op in (_reply("r-pc-2", question="q-pc-1", value="drop"), _asked("f-pc-2", question="q-pc-1")):
        reasons = _rejected(adir, cfg, [op], "question_answered", "q-pc-1")
        assert reasons[0]["question"] == "q-pc-1"
    store.append_batch(cfg, [_delete("reply", "r-pc-1", _rev(cfg, "reply", "r-pc-1")), _asked("f-pc-2", question="q-pc-1")])
    store.append_batch(cfg, [_reply("r-pc-3", question="q-pc-9")])        # 别的题照常
    _write_raw(adir, "upc", "20990101T000000.000Z", 1,
               [{"kind": "reply", "id": "r-upc-9", "base": None,
                 "value": {"id": "r-upc-9", "pattern": "new_step", "question": "q-pc-9", "value": "drop"}}])
    result = store.read_annotations(cfg)
    assert [v["code"] for v in result["violations"]] == ["question_answered"]
    assert [x["id"] for x in result["state"]["replies"]] == ["r-pc-3", "r-upc-9"]
