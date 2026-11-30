"""旧反馈的一次性标准化(annotation-round 的 scripts/standardize_feedback.py;`.scratch/feedback-atom-concept/spec.md`
第 16 节、Testing Decisions 第 7 条)。全部在临时标注目录上写,app 用假的;随脚本一起删。

钉住的要求:
- 块里四样(见到的段、取它时的 app 版本、对应哪段基准 event 起止、见到的段从哪来)和页面加 node 时取到的逐键相同:
  共用的带答案例子 fixtures/head_block_examples.json 逐例过(经后端 app_buys(nodes=True)、candidate_buys 换出四样,
  再走脚本的取法),页面那一半见 path2_web_ui/tests/annotate.head-block-examples.spec.ts;
- 默认只预览不写;带 --write 写成一批;写后重放与表一致;
- 放:只有一行的反馈,行首等于原来点的 node;共享同一个旧 issue 的三处一起转,各行共享标识相同、顶层 issue 去掉;
  一个 node 都没点的,行首全空;几行的反馈里拿不准的行,行首为空;用户答「统一成某个说法」改的字照表;
- 拒(整批不写):表外的记录、表做好后改过的记录、已经是新形状的、往回连出的 note 差一个字、原来点的 node 没挂上且表里
  没写用户说不挂、原子不是原话里的一段、同一个旧 issue 只转了一部分、动了 lines 及其派生键以外的键、盲看记录;
  另有:和缺省挂法不同的行没在表里单列(why)、行里写了拨头或现象时段、off_pattern 的旧反馈行首全空又没 dag;
- 写后核对:重放出的值和要写的不一样时报出来。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from path2_web.annotation import store
from tests.path2_web.test_head_block_examples import DOC, _run

_SCRIPT = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/standardize_feedback.py"
_spec = importlib.util.spec_from_file_location("annotation_round_standardize_feedback", _SCRIPT)
script = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = script          # 脚本里有 dataclass:按文件加载时要先登记模块
_spec.loader.exec_module(script)


# ───────────────────────── 块里四样:过共用的例子文件 ─────────────────────────
def _shapes(declared):
    res, win = _run()
    hits, cands, _ = script.shapes_of_run(res, win, DOC["end_node"], declared)
    return hits, cands


@pytest.mark.parametrize("case", DOC["cases"], ids=[c["name"] for c in DOC["cases"]])
def test_head_block_matches_the_shared_examples(case):
    """每个例子:块逐键等于答案(没写 ver 时是传入的版本),事件组个数对得上。"""
    hits, cands = _shapes(case["declared"] if "declared" in case else DOC["reference"])
    fallback = {"candidates": cands, "old": case.get("old")}
    got = script.head_block(hits, case["place"], case["node"], case["stored"], "v1", 0, fallback)
    assert got == {"ver": "v1", **case["expect"]}
    assert list(got) == [k for k in ("node", "seen", "ver", "ref", "seen_from") if k in got]     # 键序同存储
    assert len(script.block_groups(hits, case["place"], case["node"], case["stored"], fallback)["groups"]) == case["groups"]


def test_head_block_without_fallback_sees_only_current_hits():
    """没给退路时只看当前版的 hit:这一处不买就是空白(同页面单测)。"""
    hits, _ = _shapes(DOC["reference"])
    c = next(x for x in DOC["cases"] if x["expect"].get("seen_from") == "candidate")
    assert script.head_block(hits, c["place"], c["node"], c["stored"], "v1") == \
        {"node": c["node"], "seen": [], "ver": "v1", "ref": c["stored"][0]}


def test_candidates_order_and_old_reference_without_stored():
    """一段基准 event 起止都没存时:候选只照 hit 的先后排;存了时先排 ref 取得到的;写反馈那一版存下的基准 event 起止
    不退 ref(同页面单测的合成例)。"""
    def cand(buy, x, refs):
        return {"start": "2025-03-03", "buys": [buy], "refs": refs, "nodes": {"x": [x]}}
    a = cand("2025-03-10", ["2025-03-04", "2025-03-05"], [])
    b = cand("2025-03-11", ["2025-03-07", "2025-03-07"], [["2025-03-06", "2025-03-06"]])
    place = {"target": "range", "start": "2025-03-10", "end": "2025-03-11"}
    assert script.head_block([], place, "x", None, "v1", 0, {"candidates": [a, b]}) == \
        {"node": "x", "seen": [["2025-03-04", "2025-03-05"]], "ver": "v1", "seen_from": "candidate"}
    assert script.head_block([], place, "x", [["2025-03-06", "2025-03-06"]], "v1", 0, {"candidates": [a, b]}) == \
        {"node": "x", "seen": [["2025-03-07", "2025-03-07"]], "ver": "v1", "ref": ["2025-03-06", "2025-03-06"],
         "seen_from": "candidate"}
    old = {"ver": "v0", "reference": {"node": "x", "spans": [["2025-03-04", "2025-03-05"]]}}
    assert script.head_block([], {"target": "point", "start": "2025-03-12", "end": "2025-03-12"}, "x", None, "v1", 0,
                             {"old": old}) == {"node": "x", "seen": [["2025-03-04", "2025-03-05"]], "ver": "v0",
                                               "seen_from": "old"}


# ───────────────────────── 搭场景 ─────────────────────────
DAY, STEP, PLAT = "2024-03-08", ["2024-03-05", "2024-03-06"], ["2024-02-26", "2024-03-08"]
REF = {"node": "step", "spans": [STEP]}
VIEW = script.AppView(hits=[{"start": "2024-02-26", "buys": [DAY], "refs": [STEP],
                             "nodes": {"plat": [PLAT], "step": [STEP], "today": [[DAY, DAY]]}}],
                      cands=[], ver="v9", nodes=("plat", "step", "today", "neg"), reference="step")
BLOCK = {"step": {"node": "step", "seen": [STEP], "ver": "v9", "ref": STEP, "seen_from": "hit"},
         "plat": {"node": "plat", "seen": [PLAT], "ver": "v9", "ref": STEP, "seen_from": "hit"}}


def _view(symbol):
    return VIEW


def _op(kind, oid, value, base=None):
    return {"kind": kind, "id": oid, "base": base, "value": value}


def _fb(oid, note, nodes=(), issue=None, symbol="AAA", **extra):
    v = {"id": oid, "symbol": symbol, "pattern": "p", "app_id": "new_step", "app_ver": "0123456789abcdef",
         "start": DAY, "end": DAY, "target": "point", "source": "picked", "note": note, "reference": REF, **extra}
    if nodes:
        v["nodes"] = list(nodes)
    if issue:
        v["issue"] = issue
    return _op("feedback", oid, v)


@pytest.fixture
def ann(tmp_path):
    """临时标注目录(都在 AAA 同一天):f-pc-1～3 共享旧 issue i-pc-1(一行,点了 step);f-pc-4 一行、一个 node 都没点;
    f-pc-5 两行、点了 plat;f-pc-6 一行、点了 step;正样本 s-pc-7 写了 note;盲看标记 f-pc-8。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    blind = {"id": "f-pc-8", "symbol": "AAA", "pattern": "p", "app_id": "new_step", "app_ver": "0123456789abcdef",
             "start": DAY, "end": DAY, "target": "point", "source": "random", "answer": "neg", "note": "看着就不像"}
    store.append_batch(cfg, [
        *[_fb(f"f-pc-{i}", "放量太久", ["step"], "i-pc-1") for i in (1, 2, 3)],
        _fb("f-pc-4", "阴跌"), _fb("f-pc-5", "阶跃放量不够\n平台太短", ["plat"]), _fb("f-pc-6", "持续阴跌", ["step"]),
        _op("sample", "s-pc-7", {"id": "s-pc-7", "symbol": "AAA", "date": DAY, "pattern": "p", "judgment": "pos",
                                 "members": [], "note": "稳了"}),
        _op("feedback", "f-pc-8", blind)])
    return cfg


def _table(cfg, **changes):
    """一张合格的表(base 取现在的版本);changes:{编号: 换掉的那一条(None 是拿掉)}。"""
    revs = store.read_annotations(cfg)["revs"]
    atom = lambda text: {"atom": text}
    recs = {f"f-pc-{i}": {"lines": [{"body": [atom("放量太久")], "nodes": ["step"]}]} for i in (1, 2, 3)}
    recs["f-pc-4"] = {"lines": [{"body": ["阴跌"]}]}
    recs["f-pc-5"] = {"lines": [{"body": ["阶跃放量不够"], "why": "拿不准讲的是阶跃还是平台,留空"},
                                {"body": ["平台太短"], "nodes": ["plat"]}]}
    recs["f-pc-6"] = {"lines": [{"body": ["持续阴跌"], "nodes": ["step"]}]}
    recs["s-pc-7"] = {"lines": [{"body": ["稳了"]}]}
    for rid, rec in changes.items():
        if rec is None:
            recs.pop(rid)
        else:
            recs[rid] = rec
    kind = lambda rid: "sample" if rid.startswith("s-") else "feedback"
    return {"pattern": "p", "records": [{"id": rid, "base": revs[kind(rid)].get(rid, "x#0"), **rec}
                                        for rid, rec in recs.items()]}


def _write_table(tmp_path, table) -> str:
    p = tmp_path / "standardize.json"
    p.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _run_script(cfg, tmp_path, table, *flags) -> tuple[int, str, list]:
    """跑一次脚本:(退出码, 打印, 标注目录里的文件名)。"""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = script.main([_write_table(tmp_path, table), *flags], cfg=cfg, view_of=_view)
    return code, buf.getvalue(), sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir())


def _records(cfg) -> dict:
    st = store.read_annotations(cfg)["state"]
    return {o["id"]: o for c in st["charts"] for key in ("feedback", "samples") for o in c.get(key, ())}


# ───────────────────────── 预览与写 ─────────────────────────
def test_preview_writes_nothing(ann, tmp_path):
    files = sorted(p.name for p in Path(ann["annotation_dir"]).iterdir())
    code, out, after = _run_script(ann, tmp_path, _table(ann))
    assert code == 0 and after == files
    assert "- 通过" in out and "（只是预览。用户对整张表同意后，加 --write 写入）" in out
    assert "第 1 行：行首 step 2024-03-05→2024-03-06（hit）；共享 i-pc-1；原话「【放量太久】」" in out
    assert out.rstrip().endswith(script.REREAD)


def test_write_one_batch_and_replay_matches_the_table(ann, tmp_path):
    """带 --write:写成一批(只这一个新文件,只动表里那些记录);重放出的各条照表:原话逐字不变、行首照表挂、块里四样照
    当前版取、共享的旧 issue 转成行上的共享标识、顶层 issue 去掉,别的键不变;写后核对通过。"""
    before = _records(ann)
    files = sorted(p.name for p in Path(ann["annotation_dir"]).iterdir())
    code, out, after_files = _run_script(ann, tmp_path, _table(ann), "--write")
    assert code == 0, out
    new = sorted(set(after_files) - set(files))
    assert len(new) == 1 and "写后核对通过" in out
    assert f"ledger.py p standardize --batch {new[0][:-len('.json')]}" in out
    got = store.batch_changes(ann, new[0][:-len(".json")])
    assert sorted(op["id"] for op in got["ops"]) == ["f-pc-1", "f-pc-2", "f-pc-3", "f-pc-4", "f-pc-5", "f-pc-6", "s-pc-7"]
    now = _records(ann)
    for i in (1, 2, 3):                       # 共享的旧 issue:三处一起转,行上共享标识相同,顶层 issue 去掉
        f = now[f"f-pc-{i}"]
        assert f["lines"] == [{"body": [{"atom": "放量太久"}], "nodes": [BLOCK["step"]], "issue": "i-pc-1"}]
        assert "issue" not in f and f["note"] == "放量太久" and f["nodes"] == ["step"]
    assert now["f-pc-4"]["lines"] == [{"body": ["阴跌"]}] and "nodes" not in now["f-pc-4"]     # 一个都没点:行首全空
    assert now["f-pc-5"]["lines"] == [{"body": ["阶跃放量不够"]}, {"body": ["平台太短"], "nodes": [BLOCK["plat"]]}]
    assert now["f-pc-5"]["note"] == "阶跃放量不够\n平台太短"                                  # 拿不准的那行行首为空
    assert now["f-pc-6"]["lines"] == [{"body": ["持续阴跌"], "nodes": [BLOCK["step"]]}]      # 一行:行首就是原来点的
    assert now["s-pc-7"]["lines"] == [{"body": ["稳了"]}] and now["s-pc-7"]["note"] == "稳了"
    for rid in now:                           # 别的键逐键不变
        keep = lambda r: {k: v for k, v in r.items() if k not in ("lines", "note", "nodes", "issue")}
        assert keep(now[rid]) == keep(before[rid]), rid
    assert now["f-pc-8"] == before["f-pc-8"]
    code, out, _ = _run_script(ann, tmp_path, _table(ann), "--write")      # 再跑一次:已经是新写法,拒
    assert code == 1 and "已经是新写法了" in out


def test_rewrite_by_the_table(ann, tmp_path):
    """用户答「统一成某个说法」改的字(D36):那一处照表改,note 随之变,别的字不动;改的字在原话里出现不是恰好一次,
    或改完和表里的行对不上,就拒。"""
    twice = {"lines": [{"body": ["阶跃放量不够"], "why": "x"}, {"body": ["平台太短"], "nodes": ["plat"]}],
             "rewrite": [{"line": 2, "from": "x", "to": "y"}]}
    code, out, _ = _run_script(ann, tmp_path, _table(ann, **{"f-pc-5": twice}), "--write")
    assert code == 1 and "f-pc-5 第 2 行:要改的「x」在原话里出现了 0 次(要恰好一次)" in out
    off = {"lines": [{"body": ["阶跃放量不够"], "why": "x"}, {"body": ["平台太短"], "nodes": ["plat"]}],
           "rewrite": [{"line": 1, "from": "不够", "to": "太少"}]}
    code, out, _ = _run_script(ann, tmp_path, _table(ann, **{"f-pc-5": off}), "--write")
    assert code == 1 and "f-pc-5 第 1 行:连起来是「阶跃放量不够」,原话是「阶跃放量太少」(原话逐字不变)" in out
    rec = {"lines": [{"body": [{"atom": "持续阴跌"}], "why": "第 1 题答统一成「持续阴跌」"}],
           "rewrite": [{"line": 1, "from": "阴跌", "to": "持续阴跌"}]}
    code, out, _ = _run_script(ann, tmp_path, _table(ann, **{"f-pc-4": rec}), "--write")
    assert code == 0, out
    assert _records(ann)["f-pc-4"]["note"] == "持续阴跌" and _records(ann)["f-pc-4"]["lines"] == [
        {"body": [{"atom": "持续阴跌"}]}]


# ───────────────────────── 拒 ─────────────────────────
def _edit_after_table(cfg):
    """表做好以后,用户在页面上又改了 f-pc-6 的字。"""
    cur = _records(cfg)["f-pc-6"]
    store.append_batch(cfg, [_op("feedback", "f-pc-6", {**cur, "symbol": "AAA", "note": "持续阴跌了"},
                                 base=store.read_annotations(cfg)["revs"]["feedback"]["f-pc-6"])])


def _already_new(cfg):
    """已经是新写法的一条 f-pc-9。"""
    v = {**_fb("f-pc-9", "早就换过")["value"], "lines": [{"body": ["早就换过"]}]}
    store.append_batch(cfg, [_op("feedback", "f-pc-9", v)])


_LINE6 = lambda body, **more: {"f-pc-6": {"lines": [{"body": body, "nodes": ["step"], **more}]}}


@pytest.mark.parametrize("change, edit, want", [
    ({"f-pc-99": {"lines": [{"body": ["x"]}]}}, None, "f-pc-99:不是标注里 pattern p 的反馈或样本(表外的记录不碰)"),
    ({}, _edit_after_table, "f-pc-6:表做好以后这条又被改过"),
    ({}, _already_new, "f-pc-9:已经是新写法了"),
    (_LINE6(["持续阴跌了"]), None, "f-pc-6 第 1 行:连起来是「持续阴跌了」,原话是「持续阴跌」(原话逐字不变)"),
    ({"f-pc-6": {"lines": [{"body": ["持续阴跌"], "why": "x"}]}}, None,
     "f-pc-6:原来点的 node step 没挂到任何一行,表里也没写用户说不挂(keep_off)"),
    ({"f-pc-4": {"lines": [{"body": [{"atom": "阳跌"}]}]}}, None, "f-pc-4 第 1 行:原子「阳跌」不是这一行原话里的一段"),
    ({"f-pc-3": None}, None, "f-pc-3:和表里的几处共享旧 issue i-pc-1,却不在表里(同一个旧 issue 的各处一起转)"),
    ({"f-pc-6": {"lines": [{"body": ["持续阴跌"], "nodes": ["step"]}], "start": "2024-03-01"}}, None,
     "f-pc-6):有表外的键 ['start'](只换写法,别的不写)"),
    ({"f-pc-8": {"lines": [{"body": ["看着就不像"]}]}}, None, "f-pc-8:是盲看标记,创建后不能改,不换"),
    ({"f-pc-6": {"lines": [{"body": ["持续阴跌"], "nodes": ["plat"]}]}}, None,
     "f-pc-6 第 1 行:行首和缺省挂法不同或改了字,要在表的最前段单列给用户看过(带 why)"),
    (_LINE6(["持续阴跌"], stretch={"start": DAY, "end": DAY}), None, "f-pc-6 第 1 行:只能有 body、nodes、why"),
    ({"f-pc-6": {"lines": [{"body": ["持续阴跌"], "nodes": ["step", "bogus"], "why": "x"}]}}, None,
     "f-pc-6:行首挂的 bogus 不是当前版 app 的 node"),
    ({"f-pc-1": {"lines": [{"body": ["放量太久"], "nodes": ["step"]}]}}, None,
     "旧 issue i-pc-1 的各处(f-pc-1、f-pc-2、f-pc-3)拆出的行不一样(要逐字相同)"),
])
def test_refused_and_nothing_written(ann, tmp_path, change, edit, want):
    """任何一条不过,整批一条也不写,打印「没写」和原因。"""
    table = _table(ann, **change)
    if edit is not None:
        edit(ann)
        if edit is _already_new:
            table["records"].append({"id": "f-pc-9", "base": store.read_annotations(ann)["revs"]["feedback"]["f-pc-9"],
                                     "lines": [{"body": ["早就换过"]}]})
    files = sorted(p.name for p in Path(ann["annotation_dir"]).iterdir())
    code, out, after = _run_script(ann, tmp_path, table, "--write")
    assert code == 1 and after == files
    assert want in out, out
    assert "没写：核对没过" in out


def test_off_pattern_without_nodes_or_dag_is_refused(tmp_path):
    """带 answer off_pattern 的旧反馈,行首全空又没 dag:不替用户去掉 answer,拒并说明。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_fb("f-pc-1", "不像", ["step"], answer="off_pattern")])
    table = {"pattern": "p", "records": [{"id": "f-pc-1", "base": store.read_annotations(cfg)["revs"]["feedback"]["f-pc-1"],
                                          "lines": [{"body": ["不像"], "why": "x"}], "keep_off": ["step"]}]}
    code, out, _ = _run_script(cfg, tmp_path, table, "--write")
    assert code == 1 and "带 answer off_pattern 的旧反馈,行首全空又没 dag" in out


def test_after_check_reports_a_replay_that_differs(ann, tmp_path, monkeypatch):
    """写后核对:重放出的值和要写的不一样(这里让写进去的字被换掉)时报出来,以 1 退出。"""
    real = store.append_batch

    def tamper(cfg, ops, **kw):
        ops = copy.deepcopy(ops)
        ops[-1]["value"]["lines"][0]["body"] = ["稳了吧"]
        ops[-1]["value"]["note"] = "稳了吧"
        return real(cfg, ops, **kw)
    monkeypatch.setattr(store, "append_batch", tamper)
    code, out, _ = _run_script(ann, tmp_path, _table(ann), "--write")
    assert code == 1 and "写后核对没过" in out and "s-pc-7:重放出的值和要写的不一样" in out


def test_conflict_on_the_current_version_is_refused_until_edited_again(ann, tmp_path):
    """存储保存时不拦过期的版本、只在重放时记冲突:冲突里后改的那次就是现在这个版本时拒(还没人看过就盖掉了另一次修改);
    之后又照常改过一次的,更早的冲突不再挡。"""
    def edit(note, base):
        cur = _records(ann)["f-pc-6"]
        store.append_batch(ann, [_op("feedback", "f-pc-6", {**cur, "symbol": "AAA", "note": note}, base=base)])
    first = store.read_annotations(ann)["revs"]["feedback"]["f-pc-6"]
    edit("持续阴跌", first)
    edit("持续阴跌", first)                               # 基于过期的版本:记成冲突,它就是现在的版本
    assert store.read_annotations(ann)["conflicts"]
    code, out, _ = _run_script(ann, tmp_path, _table(ann))
    assert code == 1 and "f-pc-6:表做好以后这条又被改过" in out
    edit("持续阴跌", store.read_annotations(ann)["revs"]["feedback"]["f-pc-6"])
    code, out, _ = _run_script(ann, tmp_path, _table(ann))
    assert code == 0, out
