"""一句话挂在哪个特征下、和哪些句子比(path2_web/annotation/attach.py 与它的命令行外壳)。

只用合成数据:标注写在临时目录(store.append_batch),mapping、轮次目录也在临时目录,不读真实标注、不读行情。

钉住的要求(票 13 验收第 1 条):
- 带特征名的配到对的特征:照认引用的规则,一处取能对上的最长名字(「平台交界放量」里不另算「放量」);
- 改过名的照现在的名字配:对话里的纯文字写现名配得上、写旧名配不上;页面上写着旧名的主动引用照名字历史认;
- 两处可挂、点名几个的分别列出:点名的特征的范围里既有它的定义,也有 pattern 定义里点名它的那一行;一句点名几个
  特征,每个各列各的;同名的几条特征(合并成同一个名字)并成一个、句子并在一处;
- 比较范围只含当下有效的句子:定义删旧加新后旧条不在、删掉的反馈不在、账本同一处说两次只剩后一次、拿掉的待办不在、
  页面上更晚的作答盖掉账本里的值;
- 存着的句子各挂在哪:账本一处的值挂在会话记下的特征(features)、原话点名的、对象那条反馈点名的;没挂任何特征的
  进 pattern 的范围;题挂在题面点名的与贴着的反馈点名的;skill 的条件挂在出自的特征与推出它的反馈点名的;
- 账本一处的值可带 features(特征编号数组),写法不对的拒写、形状检查报;
- 命令行:点名了的列出各节;一个都没点名的列出现有特征、要你判;--feature、--pattern、--place;毛病记录里有误盖那
  一类的,开头提醒一律出题。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
from pathlib import Path

import pytest
import yaml

from path2_web.annotation import attach as A
from path2_web.annotation import ledger as L
from path2_web.annotation import store
from path2_web.annotation import tool_bugs as T
from tests.path2_web.draft_helpers import transcript
from tests.path2_web.test_annotation_store import _delete, _feature, _feedback, _op, _reply, _rev

UTC = dt.timezone.utc
DEF_DIST = ("机构拉升后在高位卖出离场。\n  出处：f-pc-9「拉升完就会套现离场」\n都要有：\n1. 必须伴随下跌迹象。\n"
            "有一种就算：\n1. 几天之内跌回大半。\n例图（不算）：\nCAPR 2025-12-05")
FEATURES = [{"id": "w-pc-1", "name": "放量"}, {"id": "w-pc-2", "name": "平台交界放量"},
            {"id": "w-pc-3", "name": "派发", "definition": DEF_DIST}, {"id": "w-pc-4", "name": "大涨转下跌"}]
HISTORY = {"套利空间过大": ["w-pc-4"]}
MAPPING = "pattern: new_step\nreference: step\nfeatures: {}\n"



def _ev(quote, *places):
    """规则一的依据(测试造的):他打的一条消息,含原话、点名这几处的日子。"""
    return L.DayEvidence(messages=(" ".join(p.split(" ")[2] for p in places) + " " + quote,))

def _ids(items) -> list:
    return [e.ref for e in items]


def _fb(fid, note, symbol="AAPL", start="2024-03-08", end=None) -> dict:
    return {"id": fid, "symbol": symbol, "pattern": "new_step", "start": start, "end": end or start,
            "source": "picked", "answer": "neg", "target": "point", "note": note}


def _state(*feedback, definition="类似阶跃。\n有派发就不买", features=FEATURES) -> dict:
    charts = {}
    for fb in feedback:
        charts.setdefault(fb["symbol"], {"symbol": fb["symbol"], "boxes": [], "samples": [], "feedback": []})
        charts[fb["symbol"]]["feedback"].append(fb)
    return {"features": list(features), "patterns": [{"name": "new_step", "definition": definition}],
            "charts": list(charts.values())}


# ───────────────────────── 点名了谁 ─────────────────────────
def test_named_by_current_names_longest_first():
    """带特征名的配到对的特征:「平台交界放量」整个认成一个,不另算里面的「放量」;几处点名同一个只列一次。"""
    got = A.named("平台交界放量够了，也不算派发，派发要有下跌", FEATURES)
    assert [(n.fids, n.name, n.words) for n in got] == [(("w-pc-2",), "平台交界放量", ("平台交界放量",)),
                                                        (("w-pc-3",), "派发", ("派发",))]
    assert A.named("这只后面涨得太急了", FEATURES) == []


def test_renamed_feature_matches_by_current_name():
    """改过名的照现在的名字配:纯文字写现名配得上、写旧名配不上;主动引用写着旧名的照名字历史认成现在那个特征。"""
    assert [n.fids for n in A.named("大涨转下跌了", FEATURES, history=HISTORY)] == [("w-pc-4",)]
    assert A.named("套利空间过大了", FEATURES, history=HISTORY) == []
    got = A.named(["这天", {"atom": "套利空间过大"}], FEATURES, kind="feedback", history=HISTORY)
    assert [(n.fids, n.name, n.words) for n in got] == [(("w-pc-4",), "大涨转下跌", ("套利空间过大",))]


# ───────────────────────── 范围 ─────────────────────────
def test_named_feature_scope_has_both_places():
    """两处可挂:派发的范围里既有它自己的定义(释义、条目、例图),也有 pattern 定义里点名它的那一行;没点名它的那一行
    不在;别的特征的不在。"""
    items = A.entries(_state(), "new_step")
    scope = A.in_scope(items, ["w-pc-3"])
    assert _ids(scope) == ["「派发」释义", "「派发」都要有 1", "「派发」有一种就算 1", "「派发」例图（不算）",
                           "pattern 定义第 2 行"]
    assert scope[0].note == "出处：f-pc-9「拉升完就会套现离场」"
    assert "pattern 定义第 1 行" in _ids(A.pattern_scope(items))
    assert A.in_scope(items, ["w-pc-1"]) == []


def test_several_named_each_listed():
    """点名几个的分别列出:一句点名派发与放量,各自的范围各列各的,页面上那一行两边都在。"""
    items = A.entries(_state(_fb("f-pc-5", "放量不够，像派发")), "new_step")
    named = A.named("放量不够，又像派发", FEATURES)
    assert [n.fids for n in named] == [("w-pc-1",), ("w-pc-3",)]
    dist, vol = A.in_scope(items, named[1].fids), A.in_scope(items, named[0].fids)
    assert "反馈 f-pc-5（AAPL 2024-03-08）第 1 行" in _ids(dist) and "「派发」释义" in _ids(dist)
    assert _ids(vol) == ["反馈 f-pc-5（AAPL 2024-03-08）第 1 行"]


def test_same_name_features_join_one_group():
    """他把两个特征改成同一个名字(合并):点名它就是这两条,范围里两边的定义并在一处。"""
    feats = [*FEATURES, {"id": "w-upc-9", "name": "派发", "definition": "放量下跌就是派发的一种"}]
    named = A.named("这不算派发", feats)
    assert [n.fids for n in named] == [("w-pc-3", "w-upc-9")]
    scope = A.in_scope(A.entries(_state(features=feats), "new_step"), named[0].fids)
    assert "「派发」第 1 行" in _ids(scope) and "「派发」释义" in _ids(scope)
    assert A.same_name(feats, "w-upc-9") == ("w-pc-3", "w-upc-9")      # 会话判挂在其中一条下,同样并在一处


def _adir(tmp_path) -> dict:
    adir = tmp_path / "annotations"
    adir.mkdir()
    return {"annotation_dir": str(adir), "machine": "pc"}


def _at(hh, mm=0) -> dt.datetime:
    return dt.datetime(2026, 12, 14, hh, mm, tzinfo=UTC)


def test_scope_holds_only_current_sentences(tmp_path):
    """比较范围只含当下有效的句子:定义删旧加新后旧条不在,删掉的反馈不在,账本同一处说两次只剩后一次,拿掉的待办
    不在,页面上更晚的作答盖掉账本里的同一处。"""
    cfg = _adir(tmp_path)
    old_def = "派发是拉升后卖出。\n有一种就算：\n1. 几天之内跌回大半。"
    new_def = "派发是拉升后卖出。\n有一种就算：\n2. 持续阴跌回吐得多。"
    store.append_batch(cfg, [_feature("w-pc-3", "派发", definition=old_def),
                             _feedback("f-pc-5", "2024-03-08", note="机构已经派发获利"),
                             _feedback("f-pc-6", "2024-03-11", note="也是派发")], now=_at(10))
    store.append_batch(cfg, [_feature("w-pc-3", "派发", base=_rev(cfg, "feature", "w-pc-3"), definition=new_def),
                             _delete("feedback", "f-pc-6", _rev(cfg, "feedback", "f-pc-6"))], now=_at(11))
    mp = tmp_path / "mapping.yaml"
    mp.write_text(MAPPING, encoding="utf-8")
    L.say(mp, ["days f-pc-5 2024-03-08"], "upheld", "这天还算派发", evidence=_ev("这天还算派发", "days f-pc-5 2024-03-08"), at="2026-12-14T09:00:00Z")
    L.say(mp, ["days f-pc-5 2024-03-08"], "cleared", "这天不算派发", evidence=_ev("这天不算派发", "days f-pc-5 2024-03-08"), at="2026-12-14T09:30:00Z")
    L.add_todo(mp, "下一轮看派发", "派发下一轮再说", "next", at="2026-12-14T09:00:00Z")
    L.add_todo(mp, "派发的例图补一张", "派发补一张图", "next", at="2026-12-14T09:01:00Z")
    L.remove_todo(mp, "t-1")
    L.say(mp, ["answer q-pc-1"], "a", "派发按第一种读", carried="reading", at="2026-12-14T09:00:00Z")
    page = {"answer q-pc-1": L.Value("answer q-pc-1", "b", "2026-12-14T12:00:00Z", "page", "派发按第二种读", "r-pc-7")}
    read = store.read_annotations(cfg)
    led = L.load(mp)
    items = A.entries(read["state"], "new_step", session=led.session, values=L.now(led.session, page),
                      questions=[{"id": "q-pc-1", "type": "reading", "topic": "派发怎么读", "text": "按哪种",
                                 "options": ["一", "二"]}])
    scope = A.in_scope(items, ["w-pc-3"])
    texts = [e.text for e in scope]
    assert "持续阴跌回吐得多。" in texts and "几天之内跌回大半。" not in texts
    assert "机构已经派发获利" in texts and "也是派发" not in texts
    assert "这天不算派发" in texts and "这天还算派发" not in texts
    assert "派发补一张图" in texts and "派发下一轮再说" not in texts
    said = [e for e in scope if e.ref == "answer q-pc-1"]
    assert [(e.text, e.note) for e in said] == [
        ("派发按第二种读", "= b（页面上 2026-12-14T12:00:00Z）；选了「二」；题：派发怎么读")]
    assert "q-pc-1" not in _ids(scope)          # 答了的题不再列成还摆着的


def test_said_places_attach_by_recorded_features_quote_and_object(tmp_path):
    """账本一处的值挂在哪:会话记下的 features;原话点名的;对象那条反馈原话点名的;都没有的进 pattern 的范围。"""
    mp = tmp_path / "mapping.yaml"
    mp.write_text(MAPPING, encoding="utf-8")
    L.say(mp, ["days f-pc-7 2024-03-08"], "cleared", "这两天不算", evidence=_ev("这两天不算", "days f-pc-7 2024-03-08"), features=["w-pc-4"], at="2026-12-14T09:00:00Z")
    L.say(mp, ["days f-pc-8 2024-03-08"], "cleared", "放量其实够了", evidence=_ev("放量其实够了", "days f-pc-8 2024-03-08"), at="2026-12-14T09:00:00Z")
    L.say(mp, ["days f-pc-5 2024-03-08"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-5 2024-03-08"), at="2026-12-14T09:00:00Z")
    L.say(mp, ["days f-pc-6 2024-03-08"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-6 2024-03-08"), at="2026-12-14T09:00:00Z")
    led = L.load(mp)
    state = _state(_fb("f-pc-5", "机构已经派发获利"), _fb("f-pc-6", "相对成交量不够大"),
                   _fb("f-pc-7", "相对成交量不够大"), _fb("f-pc-8", "量不够"))
    items = {e.ref: e for e in A.entries(state, "new_step", session=led.session)}
    assert items["days f-pc-7 2024-03-08"].fids == ("w-pc-4",)
    assert items["days f-pc-8 2024-03-08"].fids == ("w-pc-1",)
    assert items["days f-pc-5 2024-03-08"].fids == ("w-pc-3",)
    assert items["days f-pc-6 2024-03-08"].fids == ()
    assert "days f-pc-6 2024-03-08" in _ids(A.pattern_scope(list(items.values())))


def test_questions_todos_and_skill_attach():
    """还摆着的题挂在题面点名的、贴着的图落进的那条反馈点名的;待办挂在原话、做什么、管的反馈点名的;skill 的条件挂在
    出自的特征、读的条目、推出它的反馈点名的,读法挂在它读的那一行点名的。"""
    session = {"format": 2,
               "by_session": {"conditions": {"plateau.no_dump": {"from": ["f-pc-5"], "at": "2026-12-14"},
                                             "plateau.big": {"sources": ["w-pc-4"], "at": "2026-12-14"}},
                              "readings": {"f-pc-6/1": {"mark": "000000", "text": "读作量不够", "at": "2026-12-14"}}},
               "user": {"todos": [{"id": "t-1", "what": "下一轮改", "quote": "先放着", "when": "next",
                                   "at": "2026-12-14T09:00:00Z", "feedback": ["f-pc-6"]}]}}
    qs = [{"id": "q-pc-1", "type": "buy", "symbol": "AAPL", "date": "2024-03-08", "about": "量不够"},
          {"id": "q-pc-2", "type": "reading", "topic": "大涨转下跌怎么读", "text": "按哪段", "options": ["一", "二"]},
          {"id": "q-pc-3", "type": "reading", "topic": "这句还算不算", "text": "怎么办？", "options": ["一", "二"],
           "words": [{"role": "asked", "quote": "这里大涨转下跌", "source": "对话 2026-12-01「这里大涨转下跌」", "said": "2026-12-01"}]}]
    state = _state(_fb("f-pc-5", "机构已经派发获利"), _fb("f-pc-6", "放量不够", start="2024-04-01"))
    items = {e.ref: e for e in A.entries(state, "new_step", session=session, questions=qs)}
    assert items["q-pc-1"].fids == ("w-pc-3",)
    assert items["q-pc-2"].fids == items["q-pc-3"].fids == ("w-pc-4",)      # 题里引的原话点名的也算
    assert items["t-1"].fids == ("w-pc-1",)
    assert items["条件 plateau.no_dump"].fids == ("w-pc-3",)
    assert items["条件 plateau.big"].fids == ("w-pc-4",)
    assert items["读法 f-pc-6/1"].fids == ("w-pc-1",)


def test_deleted_feature_resolves_to_survivor():
    """账本记下的特征被并掉了:照名字历史换成留下的那一个;认不出去向的丢掉。"""
    session = {"format": 2, "user": {"places": {"days f-pc-5 2024-03-08": {
        "value": "cleared", "quote": "不算", "at": "2026-12-14T09:00:00Z", "features": ["w-pc-8", "w-pc-9"]}}}}
    gone = A.survivors({"features": [{"id": "w-pc-8", "former_names": ["套现"], "deleted": True, "survivor": "w-pc-3"},
                                     {"id": "w-pc-9", "former_names": ["别的"], "deleted": True}]})
    items = A.entries(_state(), "new_step", session=session, gone=gone)
    assert [e.fids for e in items if e.ref == "days f-pc-5 2024-03-08"] == [("w-pc-3",)]


# ───────────────────────── 账本的 features ─────────────────────────
def test_ledger_place_features_are_checked(tmp_path):
    """一处的值可带 features:写进去、读得出;写法不对拒写、文件不动;形状检查报。"""
    mp = tmp_path / "mapping.yaml"
    mp.write_text(MAPPING, encoding="utf-8")
    L.say(mp, ["days f-pc-5 2024-03-08"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-5 2024-03-08"),
          features=["w-pc-3"], at="2026-12-14T09:00:00Z")
    raw = yaml.safe_load(mp.read_text(encoding="utf-8"))["session"]
    assert raw["user"]["places"]["days f-pc-5 2024-03-08"]["features"] == ["w-pc-3"]
    before = mp.read_bytes()
    with pytest.raises(L.LedgerError):
        L.say(mp, ["days f-pc-5 2024-03-09"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-5 2024-03-09"),
              features=["派发"])
    with pytest.raises(L.LedgerError):
        L.say(mp, ["days f-pc-5 2024-03-09"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-5 2024-03-09"),
              features=["w-pc-3", "w-pc-3"])
    assert mp.read_bytes() == before
    raw["user"]["places"]["days f-pc-5 2024-03-08"]["features"] = []
    assert L.shape_problems(raw)


def test_ledger_features_survive_resay_and_revert(tmp_path):
    """同一处再记、没给 features 的沿用原来挂的特征;误盖之后改回:直接照原来的时刻再记会被更晚那句挡住,先拿掉
    (说明里带着原话、时刻、挂的特征)再照原样记,就回到原来那个值,挂哪也带回来。"""
    mp = tmp_path / "mapping.yaml"
    mp.write_text(MAPPING, encoding="utf-8")
    key = "days f-pc-5 2024-03-08"
    L.say(mp, [key], "upheld", "原来那句", at="2026-12-14T09:00:00Z", features=["w-pc-3"], evidence=_ev("原来那句", key))
    L.say(mp, [key], "cleared", "误盖的新话", at="2026-12-14T10:00:00Z", evidence=_ev("误盖的新话", key))

    def place():
        return yaml.safe_load(mp.read_text(encoding="utf-8"))["session"]["user"]["places"].get(key)

    assert place()["features"] == ["w-pc-3"] and place()["value"] == "cleared"
    assert "没记" in L.say(mp, [key], "upheld", "原来那句", at="2026-12-14T09:00:00Z", features=["w-pc-3"],
          evidence=_ev("原来那句", key))
    msg = L.unsay(mp, [key])
    assert "原来 cleared「误盖的新话」,他 2026-12-14T10:00:00Z 说的,挂在 w-pc-3" in msg
    L.say(mp, [key], "upheld", "原来那句", at="2026-12-14T09:00:00Z", features=["w-pc-3"],
          evidence=_ev("原来那句", key))
    assert place() == {"value": "upheld", "quote": "原来那句", "at": "2026-12-14T09:00:00Z", "features": ["w-pc-3"]}


# ───────────────────────── 命令行 ─────────────────────────
def _cli():
    path = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/attach.py"
    spec = importlib.util.spec_from_file_location("_ars_attach", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def setup(tmp_path):
    cfg = _adir(tmp_path)
    store.append_batch(cfg, [_feature("w-pc-3", "派发", definition=DEF_DIST), _feature("w-pc-1", "放量"),
                             _op("pattern", "new_step", {"name": "new_step", "definition": "类似阶跃\n有派发就不买"}),
                             _feedback("f-pc-5", "2024-03-08", note="机构已经派发获利")], now=_at(10))
    mp = tmp_path / "mapping.yaml"
    mp.write_text(MAPPING, encoding="utf-8")
    L.say(mp, ["days f-pc-5 2024-03-08"], "cleared", "这天不算派发", evidence=_ev("这天不算派发", "days f-pc-5 2024-03-08"),
          at="2026-12-14T09:00:00Z")
    rounds = tmp_path / "rounds"
    rounds.mkdir()
    base = ["new_step", "--mapping", str(mp), "--rounds-dir", str(rounds)]
    return cfg, base, rounds


def test_cli_lists_named_feature_scope(setup, capsys):
    cfg, base, _ = setup
    assert _cli().main([*base, "--text", "这天也不算派发"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "- 「派发」（w-pc-3）：对上「派发」" in out
    for title in ("### 它的定义", "### pattern 定义里点名它的", "### 他在页面上写的", "### 账本里他说的"):
        assert title in out
    assert "- days f-pc-5 2024-03-08：这天不算派发（= cleared（对话里 2026-12-14T09:00:00Z））" in out
    assert "误盖" not in out


def test_cli_without_names_feature_pattern_place(setup, capsys):
    """一个特征名都没点到:列出现有特征、要你判;--feature 列那个特征的;--pattern 列 pattern 的;--place 列同一处。"""
    cfg, base, _ = setup
    cli = _cli()
    assert cli.main([*base, "--text", "后面涨得太急了"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "没有：挂哪由你判" in out and "- 派发：机构拉升后在高位卖出离场。" in out and "- 放量：（没有定义）" in out
    assert cli.main([*base, "--text", "后面涨得太急了", "--feature", "派发", "--pattern",
                     "--place", "days f-pc-5 2024-03-08"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "## 你判的：挂在「派发」下" in out
    assert "## 挂 pattern「new_step」" in out and "- pattern 定义第 1 行：类似阶跃" in out
    assert "- days f-pc-5 2024-03-08：cleared（对话里 2026-12-14T09:00:00Z）「这天不算派发」" in out
    assert cli.main([*base, "--text", "x", "--feature", "没有这个"], cfg=cfg) == 1
    assert "读不了：" in capsys.readouterr().out


def test_cli_reads_a_record_line(setup, capsys):
    cfg, base, _ = setup
    assert _cli().main([*base, "--record", "f-pc-5", "--line", "1"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "原话：机构已经派发获利" in out and "- 「派发」（w-pc-3）" in out


def test_cli_reads_a_line_of_an_answer_note(setup, capsys):
    """答题附的话能写几行:--line 只取那一行;写着旧名的只告知,不当点名(没标的字只认现在的名字)。"""
    cfg, base, _ = setup
    store.append_batch(cfg, [_reply("r-pc-20", note="没有派发\n放量那天不算"),
                             _feature("w-pc-1", "平台放大量", base=_rev(cfg, "feature", "w-pc-1"))], now=_at(11))
    assert _cli().main([*base, "--record", "r-pc-20", "--line", "2"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "原话：放量那天不算\n" in out and "- 「派发」（w-pc-3）" not in out
    assert "- 附话里的「放量」是「平台放大量」以前的名字：" in out
    assert _cli().main([*base, "--record", "r-pc-20"], cfg=cfg) == 0
    assert "- 「派发」（w-pc-3）" in capsys.readouterr().out
    assert _cli().main([*base, "--record", "r-pc-20", "--line", "3"], cfg=cfg) == 1
    assert "没有第 3 行" in capsys.readouterr().out


def test_former_names_are_only_told_where_they_really_stand():
    """旧名的提示:认出来的名字里的字不算、长的旧名先占、一个字的不提;几条同名一起改成同一个新名的照提。"""
    fs = [{"id": "w-1", "name": "高位派发"}, {"id": "w-2", "name": "机构派发"}, {"id": "w-3", "name": "放量"},
          {"id": "w-4", "name": "平台放大量"}, {"id": "w-5", "name": "平台放大量"}]
    old = {"派发": ["w-1"], "量": ["w-3"], "大量": ["w-4", "w-5"], "放量": ["w-4"]}
    say = lambda text: _cli()._renamed(text, fs, old)
    assert say("高位派发了") == say("机构派发了") == say("放量那天") == say("质量不行") == []
    assert say("派发那天有大量") == [("派发", "高位派发"), ("大量", "平台放大量")]


def test_cli_warns_after_a_misjudged_supersede(setup, capsys):
    """毛病记录里有误盖那一类的(不是毛病的不算),开头提醒一律出题。"""
    cfg, base, rounds = setup
    e = T.record_said(rounds, rnd="new_step/2026-12-14-1", step="两轮之间", quotes=["这句不是改口"], machine="pc",
                      category=A.MISJUDGED)
    assert _cli().main([*base, "--text", "不算派发"], cfg=cfg) == 0
    assert f"**你误盖过一次**（毛病记录 {e['id']}）" in capsys.readouterr().out
    T.update(rounds, e["id"], machine="pc", status=T.UNFOUNDED, note="他后来说这次判得对")
    assert _cli().main([*base, "--text", "不算派发"], cfg=cfg) == 0
    assert "误盖" not in capsys.readouterr().out


def test_ledger_cli_say_records_judged_feature(setup, tmp_path, capsys):
    """ledger.py say 带 --feature(名字或编号)写进那一处的 features;attach.py 照它把这一处列在那个特征下。"""
    cfg, base, _ = setup
    path = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/ledger.py"
    spec = importlib.util.spec_from_file_location("_ars_ledger_13", path)
    ledger_cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ledger_cli)
    mp = base[2]
    talk = transcript(tmp_path / "talk.jsonl", [("2026-12-14", "2024-03-11 这天也不算")])
    assert ledger_cli.main(["new_step", "--mapping", mp, "say", "days", "f-pc-5", "2024-03-11", "--value", "cleared",
                            "--quote", "这天也不算", "--feature", "放量", "--at", "2026-12-14T09:10:00Z",
                            "--transcript", str(talk)], cfg=cfg) == 0
    raw = yaml.safe_load(Path(mp).read_text(encoding="utf-8"))["session"]
    assert raw["user"]["places"]["days f-pc-5 2024-03-11"]["features"] == ["w-pc-1"]
    capsys.readouterr()
    assert _cli().main([*base, "--text", "放量够了"], cfg=cfg) == 0
    assert "- days f-pc-5 2024-03-11：这天也不算" in capsys.readouterr().out
