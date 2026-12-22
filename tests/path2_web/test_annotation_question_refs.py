"""题引的标注:分条、哪条过时、题还摆不摆(path2_web/annotation/question_refs.py)。

钉住的要求(他 2026-12-20、2026-12-22 定):
- 过时:反馈改了字、起止、挂的 node、现象时段、拨过的头尾,样本改了日期、正负、那句话,或整条删掉、挪到别的 pattern;不算的:
  样本增减框,给特征改名、合并带着换了字的,只换存法、只多空白,只认可切法没拨动;没同步到这台的不算删了;改回原样又有效;
- 要他判的几条全过时,题才收走;拿来比的不算在内,没有标注可指的永远不过时;没分条的旧题只标、不收;
- 分条由脚本照标注备齐:股票、日期、原话不由会话抄;引的一截要逐字在原话里;
- 旧题照题面认:写了股票、用「」照抄了一截原话的才算;起草题不认;同一只股票两条话一样的按题面的日子分;
- 会话侧命令:贴着图的选择题不分条不写稿,题干里写着股票和日期的不写;open 不列收走的、写改前改后;answers 写这个回答用在哪
  几条、哪几条他已改过不用。
"""
from __future__ import annotations

import datetime as dt
import json

import pytest

from path2_web.annotation import question_refs as R
from path2_web.annotation import questions as Q
from path2_web.annotation import store
from tests.path2_web.factcheck_helpers import cli_place, placed
from tests.path2_web.test_annotation_questions import _cli, _reply

P = "new_step"
REF = {"node": "step", "spans": [["2023-01-17", "2023-01-17"]]}
PUT = "2026-12-16T03:41:51Z"                     # 摆题的时刻
BEFORE, AFTER = "20261201T080615.692Z", "20261221T072038.605Z"


def _fb(note="波动率一直很大没有真的稳定", symbol="CBUS", start="2023-01-20", end="2023-03-15", **extra) -> dict:
    return {"symbol": symbol, "pattern": P, "app_id": P, "app_ver": "v1", "start": start, "end": end,
            "target": "range", "source": "picked", "note": note, "reference": REF, **extra}


def _smp(symbol="KULR", date="2024-04-01", judgment="pos", **extra) -> dict:
    return {"symbol": symbol, "date": date, "pattern": P, "judgment": judgment, "members": [], **extra}


def _cut(symbol="CBUS", **extra) -> dict:
    return {"symbol": symbol, "pattern": P, "node": "new_plat", "seen": [["2023-01-18", "2023-01-20"]], "ver": "v1", **extra}


def _h(records: dict, renames=(), cuts=None) -> dict:
    return {"records": records, "cuts": cuts or {}, "renames": list(renames)}


def _q(text="CBUS 2023-01-20～03-15 你写「波动率一直很大没有真的稳定」，还在买。差在哪？", **extra) -> dict:
    """一道没分条的旧题。"""
    return {"type": "escalation", "pattern": P, "created": PUT, "topic": "你标的「稳定」还在买", "text": text, **extra}


def _split(rows, h) -> dict:
    """照标注那一刻(h)分好条的一道题。"""
    items, words = R.build(rows, P, h)
    return {"type": "escalation", "pattern": P, "created": PUT, "topic": "还在买", "text": "{asked} 差在哪？", "app": "在买",
            "items": items, **({"words": words} if words else {})}


def _placed_before(rounds, **extra) -> dict:
    """题面分格之前摆的一道题(格式版本 1,题干是一整段字)。"""
    q = {"schema": 1, "id": "q-pc-1", "pattern": P, "type": "escalation", "created": PUT, "machine": "pc", "rank": 1, "topic": "t",
         "text": "CBUS 你写「波动率一直很大没有真的稳定」。差在哪？", "options": ["甲", "乙"], "recommendation": "a",
         "symbol": "CBUS", "date": "2023-01-20", **extra}
    folder = Q.question_dir(rounds, P)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"2026-12-15-{q['id']}.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
    return q


def _ids(q, h) -> list:
    return [x["ref"] for x in R.items_of(q, h)]


def _old(q, h, until=None) -> list:
    return [x["outdated"] for x in R.look(q, h, until)["items"]]


# ---------------------------------------------------------------- 过时

LINES = [{"body": ["波动率一直很大没有真的", {"atom": "稳定"}], "nodes": [{"node": "new_plat", "seen": [["2023-01-18", "2023-01-20"]], "ver": "v1"}]}]


@pytest.mark.parametrize("was, now, old", [
    (_fb(), _fb("平台超涨"), True),
    (_fb(), _fb(start="2023-02-01"), True),
    (_fb(), None, True),
    (_fb(), {**_fb(), "pattern": "other"}, True),
    (_fb(), _fb(nodes=["new_plat"]), True),
    (_fb(), _fb(lines=[{"body": ["波动率一直很大没有真的稳定"], "stretch": {"start": "2023-01-20", "end": "2023-01-31"}}]), True),
    (_fb(), _fb("波动率一直很大  没有真的稳定 "), False),
    (_fb(), _fb(app_ver="v2"), False),
    (_fb(nodes=["new_plat"]), _fb(nodes=["new_plat"], lines=LINES), False),              # 只换存法
    (_smp(), _smp(judgment="neg"), True),
    (_smp(), _smp(date="2024-04-02"), True),
    (_smp(), _smp(note="改过的一句"), True),
    (_smp(), None, True),
    (_smp(), _smp(members=["b-pc-1", "b-pc-2"]), False),                                  # 增减框
    (_fb(target="family"), _fb(target="point"), True),
    (_fb(source="asked", question="q-pc-1", answer="neg"), _fb(source="asked", question="q-pc-1", answer="pos"), True),   # 改成该买
    (_fb(source="asked", question="q-pc-1", answer="neg"), _fb(source="asked", question="q-pc-1", answer="neg", other=True), True),
    (_fb(lines=LINES), _fb(lines=[*LINES, {"body": [], "nodes": [{"node": "step", "seen": [["2023-01-17", "2023-01-17"]], "ver": "v1"}]}]), True),
    (_fb("甲\n乙"), _fb(lines=[{"body": ["甲"]}, {"body": ["乙"]}]), False),                 # 旧写法转成一行一行
])
def test_what_makes_an_item_outdated(was, now, old):
    ref = "f-pc-1" if "start" in was else "s-pc-1"
    h = _h({ref: [(BEFORE, was)]})
    q = _split([{"ref": ref}], h)
    assert R.look(q, h) == {"items": [{**q["items"][0], "outdated": False}], "gone": False}
    h["records"][ref].append((AFTER, now))
    x, = R.look(q, h)["items"]
    assert (x["outdated"], R.look(q, h)["gone"]) == (old, old)
    if old:
        assert (x["now"] is None) is (now is None or now["pattern"] != P)
        h["records"][ref].append(("20261222T000000.000Z", was))                          # 改回原样
        assert R.look(q, h)["gone"] is False


def test_moving_a_dial_is_a_change_but_accepting_is_not():
    """他拨过的头尾、否认、补认变了算改过;只认可(拨到的正是见到的那天)不算;别的股票的切法不相干。"""
    lines = [{"body": ["放量不够"], "nodes": [{"node": "new_plat", "seen": [["2023-01-18", "2023-01-20"]], "ver": "v1"}]}]
    fb = _fb(lines=lines)
    q = _split([{"ref": "f-pc-1"}], _h({"f-pc-1": [(BEFORE, fb)]}))
    after = lambda cut: _old(q, _h({"f-pc-1": [(BEFORE, fb)]}, cuts={"c-pc-1": [(AFTER, cut)]}))   # noqa: E731
    assert after(_cut(end="2023-01-19")) == [True]
    assert after(_cut(end="2023-01-20")) == [False]
    assert after(_cut(symbol="AAA", end="2023-01-19")) == [False]


def test_what_is_not_synced_here_yet_is_not_judged():
    """题先同步到这台、标注还没到:整条没有的、只有更早一版的,都不当他改过;那一版到了再照常比。"""
    old, new = (BEFORE, _fb("平台应该更早结束")), ("20261202T000000.000Z", _fb())
    q = _split([{"ref": "f-pc-1"}], _h({"f-pc-1": [old, new]}))
    assert [R.look(q, _h(x))["gone"] for x in ({}, {"f-pc-1": [old]}, {"f-pc-1": [old, new]})] == [False] * 3
    assert R.look(q, _h({"f-pc-1": [old, new, (AFTER, None)]}))["gone"] is True


@pytest.mark.parametrize("fb", [_fb(None), _fb(lines=[{"body": [], "nodes": LINES[0]["nodes"]}]),
                                _fb(lines=[{"body": []}, *LINES])])
def test_a_day_question_about_feedback_without_words_stays(fb):
    """逐天题问的反馈没附话、只挂了 node、带着空行:没改过就不算过时(题里照原样存着空行)。"""
    from path2_web.annotation.skill_days import lines_of
    fb = {k: v for k, v in fb.items() if v is not None}
    q = {"type": "day", "pattern": P, "created": PUT, "symbol": "CBUS", "date": "2023-04-03", "feedback": "f-pc-1",
         "marked": [fb["start"], fb["end"]], "lines": lines_of(fb)}
    assert R.look(q, _h({"f-pc-1": [(BEFORE, fb)]}))["gone"] is False
    assert R.look(q, _h({"f-pc-1": [(BEFORE, fb), (AFTER, _fb("平台超涨"))]}))["gone"] is True


@pytest.mark.parametrize("renames, now, old", [
    ([(AFTER, "稳定", "企稳")], "波动率一直很大没有真的企稳", False),
    ([(AFTER, "稳定", "真的稳定住")], "波动率一直很大没有真的真的稳定住", False),            # 新名字里带着旧名字
    ([(AFTER, "没有真的稳定", "稳定")], "波动率一直很大稳定", False),                       # 反过来
    ([(AFTER, "稳定", "企稳"), ("20261221T080000.000Z", "企稳", "站稳")], "波动率一直很大没有真的站稳", False),
    ([(AFTER, "稳定", "企稳")], "平台超涨，没有企稳", True),                                # 改了名,也改了话
])
def test_renaming_a_feature_is_not_a_change(renames, now, old):
    """他给特征改名(或合并),页面把引用它的原话一起换了字:不是改了反馈。"""
    h = _h({"f-pc-1": [(BEFORE, _fb()), ("20261221T090000.000Z", _fb(now))]}, renames)
    assert _old(_q(), h) == [old]


def test_gone_only_when_everything_asked_is_outdated():
    """两条里过时一条:不收;要他判的都过时:收,拿来比的还有效也收;拿来比的过时:不收;没有标注可指的不过时。"""
    was = {"f-pc-1": [(BEFORE, _fb())], "f-pc-2": [(BEFORE, _fb("别的话", symbol="AAA"))], "s-pc-1": [(BEFORE, _smp())]}
    now = lambda *refs: _h({k: v + ([(AFTER, None)] if k in refs else []) for k, v in was.items()})   # noqa: E731
    q = _split([{"ref": "f-pc-1"}, {"ref": "f-pc-2"}, {"ref": "s-pc-1", "role": "compare"}], _h(was))
    assert R.look(q, now("f-pc-1"))["gone"] is False
    assert R.look(q, now("f-pc-1", "f-pc-2"))["gone"] is True
    assert R.look(q, now("f-pc-1", "s-pc-1"))["gone"] is False
    chart = _split([{"ref": "f-pc-1"}, {"chart": "KULR 2022-11-25"}], _h(was))
    assert R.look(chart, now("f-pc-1"))["gone"] is False
    day = {"type": "day", "pattern": P, "created": PUT, "symbol": "CBUS", "date": "2023-04-03", "feedback": "f-pc-1",
           "marked": ["2023-01-20", "2023-03-15"], "lines": [{"body": _fb()["note"]}]}
    assert [R.look(day, x)["gone"] for x in (_h(was), now("f-pc-1"))] == [False, True]
    plain = _q()
    assert (_old(plain, now("f-pc-1")), R.look(plain, now("f-pc-1"))["gone"]) == ([True], False)      # 没分条的只标
    left, gone = R.waiting([q, day, plain], now("f-pc-1"))
    assert (left, gone) == ([q, plain], [day])


def test_a_contradiction_is_gone_when_either_side_is():
    """他两处说法对不上:一边全过时就收(已经不打架了),一边还剩一条、或那边有他在对话里说的(没有标注可比)就照摆。"""
    was = {"f-pc-1": [(BEFORE, _fb())], "f-pc-2": [(BEFORE, _fb("别的话", symbol="AAA"))], "f-pc-3": [(BEFORE, _fb("反话", symbol="BBB"))]}
    now = lambda *refs: _h({k: v + ([(AFTER, None)] if k in refs else []) for k, v in was.items()})   # noqa: E731
    rows = [{"ref": "f-pc-1"}, {"ref": "f-pc-2"}, {"ref": "f-pc-3", "role": "against"}]
    gone = lambda more, *refs: R.look(_split([*rows, *more], _h(was)), now(*refs))["gone"]   # noqa: E731
    assert [gone([], *x) for x in (("f-pc-1",), ("f-pc-3",), ("f-pc-1", "f-pc-2"))] == [False, True, True]
    said = {"source": "对话 2026-11-22「不算派发」"}
    assert gone([{**said, "role": "against"}], "f-pc-3") is False
    assert gone([said], "f-pc-1", "f-pc-2") is False
    fact = [{"text": "会话写的一句"}, {"text": "另一句", "role": "against"}]                # 会话写的事实不让题留着
    assert [gone(fact, *x) for x in (("f-pc-1", "f-pc-2"), ("f-pc-3",))] == [True, True]


def test_until_the_moment_he_answered():
    h = _h({"f-pc-1": [(BEFORE, _fb()), (AFTER, _fb("平台超涨"))]})
    assert _old(_q(), h, "2026-12-20T15:00:00Z") == [False]
    assert _old(_q(), h, "2026-12-21T07:20:38Z") == _old(_q(), h, "2026-12-21") == [True]


# ---------------------------------------------------------------- 写稿时备齐

def test_build_copies_from_the_annotations():
    h = _h({"f-pc-1": [(BEFORE, _fb())], "s-pc-1": [(BEFORE, _smp(note="这天该买"))]})
    (a, b, c, d), words = R.build([{"ref": "f-pc-1", "quote": "没有真的稳定", "text": "还买 17 天"}, {"ref": "s-pc-1", "role": "compare"},
                                   {"chart": "KULR 2022-11-25"}, {"chart": "KULR 2022-11-25～2022-11-28"},
                                   {"source": "对话 2026-11-22「不算派发」", "role": "against"}, {"text": "定义里列成不算"}], P, h)
    assert (a["symbol"], a["start"], a["end"], a["quote"], a["text"], a["role"]) == (
        "CBUS", "2023-01-20", "2023-03-15", "没有真的稳定", "还买 17 天", "asked")
    assert (b["start"], b["quote"], b["was"]["judgment"], b["role"]) == ("2024-04-01", "这天该买", "pos", "compare")
    assert c == {"role": "asked", "symbol": "KULR", "start": "2022-11-25", "end": "2022-11-25"} and d["end"] == "2022-11-28"
    assert words == [{"role": "against", "quote": "不算派发", "source": "对话 2026-11-22「不算派发」", "said": "2026-11-22"},
                     {"role": "asked", "text": "定义里列成不算"}]


def test_the_day_he_wrote_it():
    """他写下这句的日子取最早带着这截原话的那版:后来改了日子、加了别的话不算重写;没有原话的取第一版。"""
    day = lambda ts: dt.datetime.strptime(ts[:15], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc).astimezone().date().isoformat()   # noqa: E731
    first, later = "20261116T150000.000Z", "20261121T150000.000Z"
    h = _h({"f-pc-1": [(first, _fb("别的话")), (later, _fb("已经派发")), (BEFORE, _fb("已经派发。另一句", start="2023-01-21"))],
            "s-pc-1": [(first, _smp())]})
    (a, b), _ = R.build([{"ref": "f-pc-1", "quote": "已经派发"}, {"ref": "s-pc-1"}], P, h)
    assert (a["said"], b["said"]) == (day(later), day(first))
    renamed = _h({"f-pc-1": [(first, _fb("新平台很稳定")), (BEFORE, _fb("新平台很企稳"))]}, renames=[(BEFORE, "稳定", "企稳")])
    assert R.build([{"ref": "f-pc-1"}], P, renamed)[0][0]["said"] == day(first)            # 改名时页面换的字不算重写


@pytest.mark.parametrize("rows, why", [
    ([{"ref": "f-pc-9"}], "没有这条反馈或样本"),
    ([{"ref": "f-pc-1", "quote": "没有稳定"}], "不是 f-pc-1 的原话"),
    ([{"ref": "f-pc-2"}], "没有这条反馈或样本"),                                  # 别的 pattern 的
    ([{"chart": "KULR"}], "chart 写成"),
    ([{"ref": "f-pc-1", "chart": "KULR 2022-11-25"}], "之一"),
    ([{"ref": "f-pc-1", "role": "main"}], "role"),
    ([{"source": "f-pc-1「没有真的稳定」"}], "标注里的话用 ref 引"),
    ([{"source": "对话 2026-11-22「找不到的话」"}], "逐字找不到"),
    ([{"source": "对话 2026-11-22「不算派发」", "text": "一句"}], "只写 text"),
    ([{"role": "against"}], "只写 text"),
    ([], "非空列表"),
])
def test_build_refuses(rows, why):
    h = _h({"f-pc-1": [(BEFORE, _fb())], "f-pc-2": [(BEFORE, {**_fb(), "pattern": "other"})]})
    with pytest.raises(Q.Refused, match=why):
        R.build(rows, P, h, lambda raw: ["逐字找不到"] if "找不到" in raw else [])


def test_question_file_with_items(tmp_path):
    """选择题的格式版本是 3(没更新的那台会说先更新);早先摆的 1 照样读得出;形状不对的摆不下去。"""
    items, _ = R.build([{"ref": "f-pc-1"}], P, _h({"f-pc-1": [(BEFORE, _fb())]}))
    base = {"type": "reading", "topic": "t", "text": "{asked} 差在哪？", "app": "{asked} 在买", "options": ["甲", "乙"], "recommendation": "a",
            "items": items}
    word = {"role": "against", "quote": "不算", "source": "对话 2026-11-22「不算」", "said": "2026-11-22"}
    q = placed(tmp_path, P, {**base, "words": [word, {"role": "against", "text": "一句"}]}, machine="pc")
    old = _placed_before(tmp_path, id="q-pc-9", rank=2)
    assert (q["schema"], Q.read(tmp_path, P).questions) == (3, [q, old])
    assert "没有 ['app']" in Q.problems({**old, "app": "在买"})[0]
    for bad in ([], [{**items[0], "role": "x"}], [{k: v for k, v in items[0].items() if k != "was"}],
                [{**items[0], "end": "2022-01-01"}], [{**items[0], "said": "昨天"}]):
        assert Q.check(P, {**base, "items": bad})
    for bad in ([], [{**word, "said": "昨天"}], [{**word, "text": "又一句"}], [{"role": "against", "quote": "没出处"}], [{"role": "x", "text": "甲"}]):
        assert "words 应为" in Q.check(P, {**base, "words": bad})[0]


@pytest.mark.parametrize("extra, why", [
    ({"app": None}, "没写 app"),
    ({"text": "{asked} 你标了不该买。差在哪？"}, "只写最后那一句问话"),
    ({"text": "{asked} 差在哪"}, "只写最后那一句问话"),
    ({"text": "差在哪？"}, "问话里要写 {asked}"),
    ({"app": "{compare} 也买"}, "不写这几条没有的花括号"),
    ({"items": [], "words": [{"role": "against", "text": "一句"}]}, "至少一条是要他判的"),
    ({"topic": "{asked} 还在买"}, "topic、选项和几条事实里不写"),
    ({"words": [{"role": "against", "text": "一句"}, {"role": "compare", "text": "一句"}]}, "另一边只有一种"),
])
def test_what_the_layout_asks_for(extra, why):
    items, _ = R.build([{"ref": "f-pc-1"}], P, _h({"f-pc-1": [(BEFORE, _fb())]}))
    q = {"type": "reading", "topic": "t", "text": "{asked} 差在哪？", "app": "在买", "options": ["甲", "乙"], "recommendation": "a",
         "items": items, **extra}
    assert any(why in x for x in Q.check(P, {k: v for k, v in q.items() if v}))


def test_the_question_names_its_stocks():
    """问话和 app 里的 {asked}、{compare} 换成股票名:过时的不列,全过时的照列,同一只股票有几条的带日子。"""
    h = _h({"f-pc-1": [(BEFORE, _fb())], "f-pc-2": [(BEFORE, _fb("别的话", symbol="AAA"))], "s-pc-1": [(BEFORE, _smp())]})
    q = {**_split([{"ref": "f-pc-1"}, {"ref": "f-pc-2"}, {"ref": "s-pc-1", "role": "compare"}], h), "text": "{asked} 和 {compare} 差在哪？"}
    assert R.filled(q) == "CBUS、AAA 和 KULR 差在哪？"
    assert R.filled({**q, "app": "{compare} 也买"}, key="app") == "KULR 也买"
    look = lambda *gone: R.look(q, _h({k: v + ([(AFTER, None)] if k in gone else []) for k, v in h["records"].items()}))["items"]   # noqa: E731
    assert R.filled(q, look("f-pc-1")) == "AAA 和 KULR 差在哪？"
    assert R.filled(q, look("f-pc-1", "f-pc-2")) == "CBUS、AAA 和 KULR 差在哪？"
    two = _split([{"ref": "f-pc-1"}, {"chart": "CBUS 2024-01-02"}], h)
    assert R.filled(two) == "CBUS 2023-01-20～2023-03-15、CBUS 2024-01-02 差在哪？"


# ---------------------------------------------------------------- 旧样子的题照题面认

@pytest.mark.parametrize("text, note, hit", [
    ("CBUS 你写「波动率一直很大没有真的稳定」", "波动率一直很大没有真的稳定", True),
    ("CBUS 你写「持续阴跌，没有一个强势支撑……」", "持续阴跌，没有一个强势支撑。我觉得应该加判断", True),
    ("CBUS 你写『回吐比例太大』", "1. 持续阴跌 \n2. 相对于高点回吐比例太大", True),
    ("CBUS 你写「阴跌」", "阴跌", True),                                  # 短词,但就是它的一整行
    ("CBUS 你写「稳定」", "波动率一直很大没有真的稳定", False),             # 短词,只是其中一截
    ("CBUS 这天还在买", "波动率一直很大没有真的稳定", False),               # 没抄原话
    ("XCBUS 你写「波动率一直很大」", "波动率一直很大没有真的稳定", False),   # 不是这只股票
])
def test_recognised_needs_symbol_and_quoted_words(text, note, hit):
    assert _ids(_q(text), _h({"f-pc-1": [(BEFORE, _fb(note))]})) == (["f-pc-1"] if hit else [])


def test_recognised_by_chart_and_about_and_not_draft():
    """题贴在这只股票上就不必在题面里写股票,about 整句算一截;起草题、别的 pattern、盲看标记不认。"""
    h = _h({"f-pc-1": [(BEFORE, _fb("放量不够大"))], "f-pc-2": [(BEFORE, _fb("别的话", symbol="AAA"))],
            "f-pc-3": [(BEFORE, {**_fb("放量不够大"), "pattern": "other"})],
            "f-pc-4": [(BEFORE, {**_fb("放量不够大"), "source": "random", "answer": "neg"})]})
    buy = {"type": "buy", "pattern": P, "created": PUT, "symbol": "CBUS"}
    assert _ids({**buy, "about": "放量不够大"}, h) == _ids({**buy, "about": "你写的「放量不够大」"}, h) == ["f-pc-1"]
    assert _ids({**_q("CBUS「放量不够大」"), "type": "draft"}, h) == []


def test_recognised_tells_apart_feedback_with_the_same_words():
    """同一只股票两条写着同样的话:题面写了哪条的起点(省了年份也行)、或题贴着的那天落在哪条里,就是哪条;分不出的都算;
    另抄了没点日子的那条自己的话的,那条照算。"""
    h = _h({"f-pc-1": [(BEFORE, _fb("持续阴跌", start="2023-01-20", end="2023-01-31"))],
            "f-pc-2": [(BEFORE, _fb("持续阴跌\n放量不够大", start="2023-02-06", end="2023-02-10"))]})
    assert _ids(_q("CBUS 2023-02-06 你写「持续阴跌」"), h) == _ids(_q("CBUS 02-06 你写「持续阴跌」"), h) == ["f-pc-2"]
    assert _ids(_q("你写「持续阴跌」", symbol="CBUS", date="2023-01-25"), h) == ["f-pc-1"]
    assert _ids(_q("CBUS 你写「持续阴跌」"), h) == ["f-pc-1", "f-pc-2"]
    assert _ids(_q("CBUS 2023-01-20 你写「持续阴跌」，另一处写「放量不够大」"), h) == ["f-pc-1", "f-pc-2"]


def test_recognised_version_the_question_quotes():
    """摆题之前改成题上引的那版:没过时;稿写好之后、摆之前改的:题上引的是旧话,过时;摆题前就删掉的不认;摆题之前他把话挪到
    另一条的,认现在写着它的那条。"""
    old, new = _fb("平台应该更早结束"), _fb()
    assert _old(_q(), _h({"f-pc-1": [("20261119T142810.177Z", old), (BEFORE, new)]})) == [False]
    assert _old(_q(), _h({"f-pc-1": [(BEFORE, new), ("20261216T033000.000Z", old)]})) == [True]
    assert _old(_q(), _h({"f-pc-1": [(BEFORE, new), ("20261216T033000.000Z", None)]})) == []
    moved = _h({"f-pc-1": [("20261119T142810.177Z", new), (BEFORE, old)], "f-pc-2": [(BEFORE, _fb(start="2023-02-06"))]})
    assert _ids(_q("CBUS 你写「波动率一直很大没有真的稳定」"), moved) == ["f-pc-2"]


# ---------------------------------------------------------------- 标注的历次修改

def _write(cfg, oid, value, hh, base=None):
    kind = "feedback" if oid.startswith("f-") else "sample"
    store.append_batch(cfg, [{"kind": kind, "id": oid, "base": base, "value": value and {"id": oid, **value}}],
                       now=dt.datetime(2099, 1, 1, hh, tzinfo=dt.timezone.utc) if hh else dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc))


def test_history_reads_renames_and_merges(tmp_path):
    """store.record_history:改名、合并(被并的名字 → 留下的名字)都列出来;新建、改定义不算;反馈、样本的各版按先后。"""
    cfg = {"annotation_dir": str(tmp_path), "machine": "pc"}
    word = lambda n, name, base=None, **kw: {"kind": "feature", "id": f"w-pc-{n}", "base": base,   # noqa: E731
                                             "value": {"id": f"w-pc-{n}", "name": name, **kw}}
    at = lambda hh: dt.datetime(2026, 1, 1, hh, tzinfo=dt.timezone.utc)   # noqa: E731
    revs = lambda: store.read_annotations(cfg)["revs"]   # noqa: E731
    store.append_batch(cfg, [word(1, "企稳"), word(2, "站稳"), {"kind": "box", "id": "b-pc-3", "base": None, "value": {
        "id": "b-pc-3", "symbol": "CBUS", "feature": "w-pc-2", "start": "2023-01-20", "end": "2023-01-31"}}], now=at(1))
    store.append_batch(cfg, [word(1, "稳定", revs()["feature"]["w-pc-1"])], now=at(2))
    store.append_batch(cfg, [word(1, "稳定", revs()["feature"]["w-pc-1"], definition="不再创新低")], now=at(3))
    store.append_batch(cfg, [{"kind": "feature", "id": "w-pc-2", "base": revs()["feature"]["w-pc-2"], "value": None},
                             {"kind": "box", "id": "b-pc-3", "base": revs()["box"]["b-pc-3"], "value": {
                                 "id": "b-pc-3", "symbol": "CBUS", "feature": "w-pc-1", "start": "2023-01-20", "end": "2023-01-31"}}], now=at(4))
    h = store.record_history(cfg)
    assert h["records"] == h["cuts"] == {} and [x[1:] for x in h["renames"]] == [("企稳", "稳定"), ("站稳", "稳定")]
    _write(cfg, "s-pc-4", _smp(), 1)
    _write(cfg, "s-pc-4", None, 2, base=revs()["sample"]["s-pc-4"])
    assert [v and v["judgment"] for _ts, v in store.record_history(cfg)["records"]["s-pc-4"]] == ["pos", None]


# ---------------------------------------------------------------- 会话侧命令

@pytest.fixture
def desk(tmp_path, capsys):
    """一份标注(两条反馈、一张样本)与轮次目录,连同跑命令、看输出的两个函数。"""
    cli, rounds, adir = _cli(), tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    _write(cfg, "f-pc-1", _fb(), 0)
    _write(cfg, "f-pc-2", _fb("下跌还没稳定", symbol="CYPH", start="2025-10-14", end="2025-10-14"), 0)
    _write(cfg, "s-pc-3", _smp(), 0)

    class Desk:
        def __init__(self):
            self.cfg, self.n = cfg, 0

        def run(self, *argv):
            code = cli.main([*argv, *base])
            return code, capsys.readouterr().out

        def place(self, *extra, text=None):
            items = extra[extra.index("--items") + 1] if "--items" in extra else ""
            text = text or ("{asked} 比 {compare} 差在哪？" if "compare" in items else "{asked} 差在哪？" if items else "差在哪？")
            extra = (*extra, *(("--app", "都在买") if items and "--app" not in extra else ()))
            code = cli_place(cli.main, ["place", P, "--type", "escalation", "--topic", "你标的「稳定」还在买", "--text", text,
                                        "--option", "差在幅度", "--option", "差在天数", "--recommendation", "a", *extra, *base],
                             rounds, tmp_path)
            return code, capsys.readouterr().out

        def edit(self, oid, value, hh):
            kind = "feedback" if oid.startswith("f-") else "sample"
            _write(cfg, oid, value, hh, base=store.read_annotations(cfg)["revs"][kind][oid])

        def answer(self, qid, hh):
            self.n += 1
            store.append_batch(cfg, [_reply(f"r-pc-{10 + self.n}", qid, "choice", option="a")],
                               now=dt.datetime(2099, 1, 1, hh, tzinfo=dt.timezone.utc))

        def questions(self):
            return Q.read(rounds, P).questions
    return Desk()


THREE = "[{ref: f-pc-1, text: 还买 17 天}, {ref: f-pc-2}, {ref: s-pc-3, role: compare}]"


def test_cli_answer_applies_only_to_what_still_stands(desk):
    """真走一遍:分条摆上(贴着第一条的图);改了一条 → open 写改前改后;答了 → answers 写用在哪条、不用在哪条;答之后又改的照新话。"""
    code, out = desk.place("--items", THREE)
    assert code == 0 and "要他判的：CBUS 2023-01-20～2023-03-15 f-pc-1、CYPH 2025-10-14 f-pc-2" in out and "话不一样" in out
    q, = desk.questions()
    assert (q["schema"], q["symbol"], q["date"], [x["quote"] for x in q["items"] if "quote" in x]) == (
        3, "CBUS", "2023-01-20", ["波动率一直很大没有真的稳定", "下跌还没稳定"])
    assert "过时" not in desk.run("open", P)[1]
    desk.edit("f-pc-1", _fb("平台超涨", start="2023-02-01"), 1)
    out = desk.run("open", P)[1]
    assert "过时，他改过：f-pc-1 CBUS 2023-01-20～2023-03-15「波动率一直很大没有真的稳定」 → 2023-02-01～2023-03-15「平台超涨」" in out
    assert f"{q['id']} 过时的那几条页面上已划掉" in out and "没分格的旧题" not in out
    desk.answer(q["id"], 2)
    out = desk.run("answers", P)[1]
    assert "用在：CYPH 2025-10-14 f-pc-2" in out and "不用在：f-pc-1 CBUS" in out
    row, = json.loads(desk.run("answers", P, "--json")[1])
    assert [(x["ref"], x["outdated"]) for x in row["items"]] == [("f-pc-1", True), ("f-pc-2", False), ("s-pc-3", False)]
    desk.edit("f-pc-2", None, 3)
    desk.edit("s-pc-3", _smp(judgment="neg"), 4)
    out = desk.run("answers", P)[1]
    assert "用在：CYPH 2025-10-14 f-pc-2" in out and "答之后他又改了：f-pc-2 CYPH" in out and "拿来比的" not in out   # 答的时候都还在


def test_cli_withdrawn_question_is_not_waiting(desk):
    """要他判的全改了:open 不列它、说一句不用管;仍被他答了的,回答照用、和新话对不上以新话为准。"""
    desk.place("--items", "[{ref: f-pc-1}, {ref: s-pc-3, role: compare}]")
    q, = desk.questions()
    desk.edit("f-pc-1", None, 1)
    desk.edit("s-pc-3", None, 2)
    out = desk.run("open", P)[1]
    assert "还没答的题 0 道" in out and "另有 1 道问的事他后来改没了" in out and "重摆一道" in out
    assert q["id"] in out and "f-pc-1 CBUS 2023-01-20～2023-03-15「波动率一直很大没有真的稳定」 → （删掉或挪走了）" in out
    assert json.loads(desk.run("open", P, "--json")[1]) == []
    desk.answer(q["id"], 3)
    out = desk.run("answers", P)[1]
    assert "回答照用，和他的新话对不上的以新话为准" in out and "拿来比的那条他改过：s-pc-3 KULR" in out and "用在：" not in out


@pytest.mark.parametrize("extra, text, why", [
    (("--symbol", "CBUS", "--date", "2023-01-20"), "差在哪？", "要分条"),
    (("--items", THREE), "两边差在哪？", "问话里要写 {asked}、{compare} 代股票名"),
    (("--items", "[{ref: f-pc-1}]"), "{asked} 和 {compare} 差在哪？", "问话里要写 {asked} 代股票名"),
    (("--items", THREE), "CBUS 2023-01-20 那处差在哪？", "写着「CBUS 2023-01-20」"),
    (("--items", "[{ref: f-pc-1}]", "--app", "CBUS 2023-01-20 在买"), "{asked} 差在哪？", "写着「CBUS 2023-01-20」"),
    (("--items", "[{ref: f-pc-1}, {source: 对话 2026-11-22「这句他没说过」, role: against}]"), "{asked} 作不作数？", "第 2 条"),
    (("--items", "[{ref: f-pc-1}]", "--app", "见 f-pc-2"), "{asked} 差在哪？", "内部词"),
    (("--items", "[{ref: f-pc-9}]"), "差在哪？", "没有这条反馈或样本"),
    (("--items", "没有这个文件.yaml"), "差在哪？", "读不出"),
    (("--items", "[{ref: f-pc-1, text: 见 f-pc-2}]"), "差在哪？", "内部词"),
])
def test_cli_refuses_a_question_not_split(desk, extra, text, why):
    code, out = desk.place(*extra, text=text)
    assert code == 1 and "没摆：" in out and why in out and desk.questions() == []


def test_cli_reminds_of_words_that_break_when_one_is_outdated(desk):
    out = desk.place("--items", "[{ref: f-pc-1}, {ref: f-pc-2}]", text="{asked} 这两条和 CYPH 那天差在哪？")[1]
    assert "写着「这两条」" in out and "直接写了 CYPH" in out
    out = desk.place(text="按哪种算？")[1]
    assert "没引他的标注：" in out                                    # 不带图的照样摆得上,只提醒


def test_cli_old_question_is_to_be_replaced(desk, tmp_path):
    """早先摆的没分格的旧题:不收走,open 末尾说开轮时照新样子重摆。"""
    q = _placed_before(tmp_path / "rounds")
    desk.edit("f-pc-1", None, 1)
    out = desk.run("open", P)[1]
    assert "还没答的题 1 道" in out and "过时，他改过：f-pc-1" in out
    assert f"题面没分格的旧题 1 道（{q['id']}）" in out and f"replaced {P} <旧题号>" in out


def test_cli_a_held_question_he_changed_meanwhile_is_not_placed(desk, tmp_path):
    """写成稿、核对的工夫里他改了引的标注:不摆,说改了什么;照现在的标注重写就摆得上。"""
    from path2_web.annotation import factcheck as FC
    from tests.path2_web.factcheck_helpers import vouch
    hold = tmp_path / "h.json"
    argv = ["place", P, "--type", "escalation", "--topic", "t", "--text", "{asked} 差在哪？", "--option", "甲", "--option", "乙",
            "--recommendation", "a", "--app", "在买", "--items", "[{ref: f-pc-1}]", "--hold", str(hold)]
    place = lambda: desk.run("place", P, "--from", str(hold), "--factcheck", str(   # noqa: E731
        vouch(tmp_path / "rounds", P, FC.read_hold(hold).content)[0]))
    assert desk.run(*argv)[0] == 0
    desk.edit("f-pc-1", _fb("平台超涨"), 1)
    code, out = place()
    assert code == 1 and "写稿以后他改过 f-pc-1 CBUS" in out and desk.questions() == []
    assert desk.run(*argv)[0] == 0 and place()[0] == 0


def test_cli_words_already_kept_in_a_definition_need_no_other_proof(desk):
    """他在对话里说的一句,特征定义里已经挂着这条出处的:照抄就行(写下定义时核过),说的日子取出处上的。"""
    src = "对话 2026-11-22「CBUS 那天不算派发」"
    store.append_batch(desk.cfg, [{"kind": "feature", "id": "w-pc-1", "base": None, "value": {
        "id": "w-pc-1", "name": "派发", "definition": f"高位卖出。\n  出处：{src}"}}])
    code, out = desk.place("--items", f"[{{ref: f-pc-1}}, {{source: {src}, role: against}}]", text="{asked} 这句还作不作数？")
    assert code == 0 and "对不上的 2026-11-22「CBUS 那天不算派发」" in out and "app「都在买」" in out
    q, = desk.questions()
    assert q["words"] == [{"role": "against", "quote": "CBUS 那天不算派发", "source": src, "said": "2026-11-22"}]


def test_cli_help_shows_items_that_can_be_placed(desk, capsys):
    """place --help 末尾的写法例子照抄就摆得上(换成这里有的标注)。"""
    with pytest.raises(SystemExit):
        _cli().main(["place", "--help"])
    out = capsys.readouterr().out
    assert "三种样子" in out and "{ref: s-pc-7, role: compare}" in out and "必须写 {asked}" in out
    rows = "[{ref: f-pc-1, quote: 没有真的稳定}, {ref: f-pc-2, role: against}, {text: 定义把这天列成「不算」的例图, role: against}]"
    assert desk.place("--items", rows, text="{asked} 还作不作数？")[0] == 0


def test_cli_a_question_without_his_stock_is_not_pinned_to_the_example(desk):
    """要他判的只是一句话、拿来比的才有股票:题不贴到例子那张图上。"""
    src = "对话 2026-11-22「刚止跌的不算稳」"
    store.append_batch(desk.cfg, [{"kind": "feature", "id": "w-pc-1", "base": None, "value": {
        "id": "w-pc-1", "name": "稳定", "definition": f"站住了。\n  出处：{src}"}}])
    assert desk.place("--items", f"[{{source: {src}}}, {{ref: s-pc-3, role: compare}}]", text="{compare} 照这句算不算稳？")[0] == 0
    assert "symbol" not in desk.questions()[0]


def test_cli_dropped_answer_is_used_nowhere(desk):
    desk.place("--items", THREE)
    q, = desk.questions()
    store.append_batch(desk.cfg, [_reply("r-pc-9", q["id"], "drop")], now=dt.datetime(2099, 1, 1, 1, tzinfo=dt.timezone.utc))
    out = desk.run("answers", P)[1]
    assert "不问了" in out and "用在" not in out


def test_cli_old_question_about_a_deleted_feedback_can_be_closed(desk, tmp_path, capsys):
    """没分条的旧题引的反馈他删了:原话找不到、写不成 superseded,用 outdated 结束;还没全改过的不写。"""
    from tests.path2_web.test_annotation_move_out import _script
    end = _script("question_end")
    q = _placed_before(tmp_path / "rounds")
    argv = ["outdated", P, q["id"], "--rounds-dir", str(tmp_path / "rounds"), "--annotation-dir", desk.cfg["annotation_dir"]]
    assert end.main(argv) == 1 and "没改过,还在问" in capsys.readouterr().out
    desk.edit("f-pc-1", None, 1)
    assert end.main(argv) == 0 and desk.questions() == []


def test_cli_buy_question_says_whether_feedback_is_recognised(desk, tmp_path):
    hold = ["place", P, "--date", "2023-01-20", "--hold", str(tmp_path / "h.json")]
    assert "没认出问的是他哪条反馈" in desk.run(*hold, "--symbol", "AAPL")[1]
    assert "没认出" not in desk.run(*hold, "--symbol", "AAPL", "--unannotated")[1]   # 没标过的买点本来就不冲着哪条反馈
    assert "问到的反馈" in desk.run(*hold, "--symbol", "CBUS", "--about", "没有真的稳定")[1]
