"""悬停说明的两版(path2_web/tip_text.py 的 bi)在后端接口里的样子。

钉住的要求:
- bi 两版都要有,任一版为空串即 ValueError;
- 接口里每个新加的 `<字段>_bi`(/mappings 的 problem_bi、session_problem_bi;/feedback/status 顶层与 items[] 的
  reason_bi;保存被拒的 reasons[].message_bi;/annotations 的 fingerprint.local_error_bi)在出错路径上都在、
  两版非空,原字段等于同一个 bi 里原来那种语言的版本(英文来源取 en,中文来源取 zh);原字段为 None 时 _bi 也在、
  也为 None;
- 说明里的术语两版都写词表第一名称,原字段跟着英文版(如 mapping 的 `features must map 特征 ids to node ids`)、
  中文版(如保存被拒的 `sample …的 member box …`)一起变,文字只写一处;
- 读不到行情的两种原因带两版:没有这只股票(英文原话)、代码名不合格(中文原话)。
测试不往 path2_apps/ 里写文件:mapping_path 换成临时目录里的文件。
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from path2_web import app_run
from path2_web import mapping as mapping_mod
from path2_web.annotation import store
from path2_web.app import create_app
from path2_web.snapshot_fingerprint import write_manifest
from path2_web.tip_text import bi
from tests.path2_web.conftest import data_cfg


def _both(b) -> None:
    """一条说明的两版:正好 en、zh 两个键,都是非空字符串。"""
    assert set(b) == {"en", "zh"} and all(isinstance(v, str) and v for v in b.values()), b


def test_bi_requires_both_versions():
    assert bi("a", "甲") == {"en": "a", "zh": "甲"}
    for en, zh in (("", "甲"), ("a", ""), ("", "")):
        with pytest.raises(ValueError):
            bi(en, zh)


# ---------------------------------------------------------------- /mappings

class _Registry:
    def __init__(self, mods: dict):
        self._mods = mods

    def ids(self):
        return sorted(self._mods)

    def get(self, app):
        return self._mods.get(app)


def _fake(app: str, nodes=("a", "b")):
    """只有 build_pattern 的假 app 模块,dag 里的 node 是 nodes(都是独立 node,没有 where)。"""
    topo = SimpleNamespace(nodes=[SimpleNamespace(node_id=n) for n in nodes])
    specs = [SimpleNamespace(node_id=n, where=(), produced_by=None) for n in nodes]
    return SimpleNamespace(__name__=f"path2_apps.{app}.dag_spec", load_params=lambda: None,
                           build_pattern=lambda p: SimpleNamespace(to_topology=lambda: topo, nodes=specs))


@pytest.fixture
def mapping_file(tmp_path, monkeypatch):
    """返回写 mapping 的函数 write(app, text);没写的 app 没有 mapping。"""
    mdir = tmp_path / "mappings"
    mdir.mkdir()
    monkeypatch.setattr(mapping_mod, "mapping_path", lambda mod: mdir / f"{mod.__name__.split('.')[-2]}.yaml")

    def write(app: str, text: str):
        (mdir / f"{app}.yaml").write_text(text, encoding="utf-8")
    return write


@pytest.mark.parametrize("text", [
    "pattern: p\nreference: a\nfeatures: {w-pc-1: nope}\n",            # node 不在 app 里
    "pattern: p\nfeatures: {w-pc-1: a}\n",                              # 没写 reference
    "pattern: p\nreference: zz\nfeatures: {w-pc-1: a}\n",               # reference 指向不存在的 node
    "pattern: [p]\nreference: a\nfeatures: {w-pc-1: a}\n",              # pattern 不是字符串
    "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nnotes: {zz: 说明}\n",   # notes 的键找不到
    "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nnotes: [x]\n",    # notes 形状不对
    "pattern: p\nfeatures: [\n",                                          # 读不懂
])
def test_mapping_problem_has_both_versions_and_original_is_en(mapping_file, text):
    mapping_file("x", text)
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    _both(m["problem_bi"])
    assert m["problem"] == m["problem_bi"]["en"]


def test_mapping_problem_rewritten_term_goes_into_original_field(mapping_file):
    """features 那一句的英文版按术语写「特征」,原字段就是这一版。"""
    mapping_file("x", "pattern: p\nreference: a\nfeatures: [a]\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    _both(m["problem_bi"])
    assert m["problem"] == m["problem_bi"]["en"] == "features must map 特征 ids to node ids"
    assert "特征" in m["problem_bi"]["zh"]


def test_mapping_also_mapped_and_session_problem(mapping_file):
    """两个 app 写了同一个 pattern(read_mappings 里后补的那句)、会话段写坏了:两版都在;
    _session_problem(开轮检查与账本读它)仍返回原来那一句英文。"""
    mapping_file("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nsession: {tags: {f-pc-1: wat}}\n")
    mapping_file("y", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n")
    mx, my = mapping_mod.read_mappings(_Registry({"x": _fake("x"), "y": _fake("y")}))
    for m in (mx, my):
        _both(m["problem_bi"])
        assert m["problem"] == m["problem_bi"]["en"]
    _both(mx["session_problem_bi"])
    assert mx["session_problem"] == mx["session_problem_bi"]["en"] == \
        mapping_mod._session_problem({"tags": {"f-pc-1": "wat"}})
    assert my["session_problem"] is None and my["session_problem_bi"] is None


def test_mapping_without_problem_has_null_bi(mapping_file):
    mapping_file("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert (m["problem"], m["problem_bi"], m["session_problem"], m["session_problem_bi"]) == (None, None, None, None)


# ---------------------------------------------------------------- /feedback/status

@pytest.fixture
def snapshot(tmp_path):
    """一个带指纹清单的副本目录,里面只有 AAA 的行情。"""
    d = tmp_path / "pkls"
    d.mkdir()
    idx = pd.bdate_range("2025-06-02", "2025-12-31", name="date")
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


def _client(snapshot, adir) -> TestClient:
    cfg = {**data_cfg(snapshot), "annotation_dir": str(adir), "machine": "pc"}
    return TestClient(create_app(config_override=cfg, outputs_root=str(adir.parent / "outputs"),
                                 use_thread_pool=True))


def _fb(oid, symbol, day):
    """一条 point 反馈(带 answer 的旧形状),带一段基准 event 起止。"""
    return {"kind": "feedback", "id": oid, "base": None,
            "value": {"id": oid, "symbol": symbol, "pattern": "p", "app_id": "bo_only",
                      "app_ver": "0123456789abcdef", "start": day, "end": day, "target": "point",
                      "source": "picked", "answer": "off_pattern", "nodes": ["bo"],
                      "reference": {"node": "bo", "spans": [[day, day]]}}}


def test_feedback_status_reason_has_both_versions(snapshot, adir, mapping_file):
    """找不到可用的 app(没有 mapping、mapping 有问题):顶层 reason_bi 两版都在,reason 是它的英文版;
    mapping 的问题拼进去时,中文版拼的是 problem_bi 的中文版。"""
    client = _client(snapshot, adir)

    def ask():
        return client.get("/feedback/status", params={"pattern": "p"}).json()
    body = ask()
    _both(body["reason_bi"])
    assert body["reason"] == body["reason_bi"]["en"]
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: nope}\n")
    body = ask()
    _both(body["reason_bi"])
    assert body["reason"] == body["reason_bi"]["en"] and "node not in app" in body["reason"]
    assert "node 不在 app" in body["reason_bi"]["zh"]
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: [bo]\n")          # 术语改写的那一句
    body = ask()
    _both(body["reason_bi"])
    assert body["reason"] == body["reason_bi"]["en"] and body["reason"].endswith("features must map 特征 ids to node ids")


def test_feedback_status_item_reason_has_both_versions(snapshot, adir, mapping_file):
    """真跑 bo_only:没有行情的股票那一条 reason_bi 两版都在,reason 是英文版(原话 pkl not found 是英文);
    读得到的那一条 reason、reason_bi 都为 None,顶层也都为 None。"""
    mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_fb("f-pc-1", "AAA", "2025-12-03"), _fb("f-pc-2", "ZZZ", "2025-12-03")])
    body = _client(snapshot, adir).get("/feedback/status", params={"pattern": "p"}).json()
    assert (body["reason"], body["reason_bi"]) == (None, None)
    items = {i["id"]: i for i in body["items"]}
    assert (items["f-pc-1"]["reason"], items["f-pc-1"]["reason_bi"]) == (None, None)
    zzz = items["f-pc-2"]
    _both(zzz["reason_bi"])
    assert zzz["reason"] == zzz["reason_bi"]["en"] == "ZZZ: pkl not found: ZZZ"
    assert zzz["reason_bi"]["zh"].startswith("ZZZ：")


def test_bars_unavailable_tip(snapshot):
    """读不到行情的两种原因带两版:原话等于原来那种语言的那一版。"""
    cfg = data_cfg(snapshot)
    with pytest.raises(app_run.NoSymbol) as e:
        app_run.load_bars(cfg, "ZZZ")
    _both(e.value.tip)
    assert str(e.value) == e.value.tip["en"]
    with pytest.raises(app_run.BadSymbol) as e:
        app_run.load_bars(cfg, "../x")
    _both(e.value.tip)
    assert str(e.value) == e.value.tip["zh"]


# ---------------------------------------------------------------- 保存被拒、指纹

def _sample(oid, date, members):
    return {"kind": "sample", "id": oid, "base": None,
            "value": {"id": oid, "symbol": "AAA", "date": date, "pattern": None, "judgment": "pos",
                      "members": members}}


def _box(oid, start, end):
    return {"kind": "box", "id": oid, "base": None,
            "value": {"id": oid, "symbol": "AAA", "feature": None, "start": start, "end": end}}


@pytest.mark.parametrize("ops", [
    [],                                                                              # 空的一批
    [{"kind": "box"}],                                                              # 一条形状不对
    [_box("b-pc-1", "2025-01-06", "2025-01-03")],                                   # 字段取值不对(内层原话)
    [_box("b-pc-1", "2025-01-02", "2025-01-03"), _box("b-pc-1", "2025-01-02", "2025-01-03")],   # 一批里重复
    [_box("b-pc-1", "2025-01-02", "2025-01-10"), _sample("s-pc-2", "2025-01-08", ["b-pc-1"])],  # 成员框晚于样本日
    [_sample("s-pc-2", "2025-01-08", ["b-pc-9"])],                                  # 成员框不存在
])
def test_rejected_reasons_have_both_versions(adir, ops):
    """保存被拒的每条原因:message_bi 两版都在,message 是中文版(原话)。"""
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, ops)
    assert e.value.reasons
    for r in e.value.reasons:
        _both(r["message_bi"])
        assert r["message"] == r["message_bi"]["zh"]


def test_rejected_reason_terms_use_first_names(adir):
    """被拒原因的两版都照词表第一名称写术语(sample、member box、sample date),原字段就是中文版。"""
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                           [_box("b-pc-1", "2025-01-02", "2025-01-10"), _sample("s-pc-2", "2025-01-08", ["b-pc-1"])])
    [r] = e.value.reasons
    assert r["message"] == r["message_bi"]["zh"] == \
        "框 b-pc-1 改成 2025-01-02～2025-01-10，跨过了以它为 member box 的 sample s-pc-2 的 sample date 2025-01-08"
    assert r["message_bi"]["en"] == ("box b-pc-1 changed to 2025-01-02～2025-01-10 crosses the sample date 2025-01-08 "
                                     "of sample s-pc-2, which has it as a member box")


def test_rejected_body_shape_over_http(snapshot, adir):
    """接口自己拦下的 body 形状不对:400 的原因同样带两版。"""
    r = _client(snapshot, adir).post("/annotations/batch", json={"x": 1})
    assert r.status_code == 400
    [reason] = r.json()["detail"]["reasons"]
    _both(reason["message_bi"])
    assert reason["message"] == reason["message_bi"]["zh"]


def test_local_error_has_both_versions(tmp_path, adir, snapshot):
    """本机指纹读不到:配置里没写副本目录(固定的中文原话)、副本没有指纹清单(异常原文,两版相同);
    读得到时 local_error 与 local_error_bi 都为 None。"""
    no_dir = store.read_annotations({"annotation_dir": str(adir), "machine": "pc"})["fingerprint"]
    _both(no_dir["local_error_bi"])
    assert no_dir["local_error"] == no_dir["local_error_bi"]["zh"]
    bare = tmp_path / "bare"
    bare.mkdir()
    missing = store.read_annotations({"annotation_dir": str(adir), "machine": "pc",
                                      "view_dataset_dir": str(bare)})["fingerprint"]
    _both(missing["local_error_bi"])
    assert missing["local_error"] == missing["local_error_bi"]["zh"] == missing["local_error_bi"]["en"]
    ok = store.read_annotations({"annotation_dir": str(adir), "machine": "pc",
                                 "view_dataset_dir": str(snapshot)})["fingerprint"]
    assert (ok["local_error"], ok["local_error_bi"]) == (None, None)
