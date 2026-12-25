"""他在对话里对整天下的判断(「这天就该买」「这天整个不该买」)和页面上放的样本同样算数(spec §2.3 最后一条、D13;
path2_web/annotation/ledger.py 模块说明「对话里的整天判断」)。

只用合成数据:mapping、标注、对话记录都在临时目录;状态接口与交还前检查的买点用合成的(同 test_annotation_api 的
fake_app、test_annotation_revision 的 env)。不读真标注、不写真账本。

钉住的要求:
- 账本里一种整天判断的值 `sample <股票> <日期>`:pos / neg,带原话、时刻,形状照一处的值校验;
- 记成他说的要有依据(照规则一的写法):原话逐字落在他打的字里,题贴着的、或那条消息点到的就是这一天;
- 和页面上同一天的样本取晚的:页面上的不比它早 → 以页面为准、不另算;它更晚 → 它算、页面上那几张不再算;
  页面上正以一张一样的样本为准时 say 不记(一天不留两份);
- 对照(交还前检查的「挡掉了他的正样本」)、反馈状态(正样本日)把它和页面样本同样算;/mappings 带出它给页面画。
"""
from __future__ import annotations

import datetime as dt

import pytest
import yaml

from path2_web.annotation import ledger as L
from path2_web.annotation import store
from tests.path2_web.draft_helpers import transcript
from tests.path2_web.test_annotation_api import (  # noqa: F401  adir、snapshot、mapping_file、fake_app 是 fixture
    NO_SKILL, _client, _fb, _pos, _ref, adir, fake_app, mapping_file, snapshot)
from tests.path2_web.test_annotation_revision import env  # noqa: F401  env 是 fixture

P = "p"
HEAD = "pattern: p\nreference: bo\nfeatures: {}\n"
UTC = dt.timezone.utc
DAY = "2025-12-04"
SAID = "AAA 12-04 这天就该买"


def _at(minute: int) -> dt.datetime:
    return dt.datetime(2026, 12, 15, 10, minute, tzinfo=UTC)


def _iso(minute: int) -> str:
    return _at(minute).strftime("%Y-%m-%dT%H:%M:%SZ")


def _places(mp) -> dict:
    return ((yaml.safe_load(mp.read_text(encoding="utf-8")).get("session") or {}).get("user") or {}).get("places") or {}


def _session(mp):
    return yaml.safe_load(mp.read_text(encoding="utf-8")).get("session")


def _words(*texts) -> L.DayEvidence:
    return L.DayEvidence(messages=tuple(texts))


@pytest.fixture
def mp(tmp_path):
    p = tmp_path / "mapping.yaml"
    p.write_text(HEAD, encoding="utf-8")
    return p


@pytest.fixture
def cfg(tmp_path):
    d = tmp_path / "ann"
    d.mkdir()
    return {"annotation_dir": str(d), "machine": "pc"}


# ───────────────────────── 形状 ─────────────────────────
def test_sample_place_shape(mp):
    """对象是股票与日期、值只收 pos / neg;写进去的会话段照一处的值的形状校验(原话、时刻必有)。"""
    assert L.place_key("sample", "AAA", DAY) == f"sample AAA {DAY}"
    for target, why in ((("../x", DAY), "股票代码"), (("AAA", "2025-13-01"), "日期"), (("AAA",), "要写 2 段")):
        with pytest.raises(L.LedgerError, match=why):
            L.place_key("sample", *target)
    with pytest.raises(L.LedgerError, match="pos"):
        L.say(mp, [f"sample AAA {DAY}"], "yes", SAID, evidence=_words(SAID), at=_iso(0))
    assert "session" not in mp.read_text(encoding="utf-8")
    ok = {"format": 2, "user": {"places": {f"sample AAA {DAY}": {"value": "pos", "quote": SAID, "at": _iso(0)}}}}
    assert L.shape_problems(ok) == []
    bad = {"format": 2, "user": {"places": {f"sample AAA {DAY}": {"value": "pos", "at": _iso(0)}}}}
    assert L.shape_problems(bad)


# ───────────────────────── 依据 ─────────────────────────
def test_say_sample_needs_his_words_about_that_day(mp):
    """他打的字总要给、原话要逐字落在里面,含原话的那条消息要点到这一天。对不上一律拒、不写文件。"""
    key = f"sample AAA {DAY}"
    for ev, why in ((None, "要给依据"), (L.DayEvidence(), "要给依据"),
                    (_words("别的话说了很多"), "逐字找不到"),
                    (_words("这天就该买，不用再问"), "没点到 AAA 2025-12-04")):
        with pytest.raises(L.LedgerError, match=why):
            L.say(mp, [key], "pos", "这天就该买", evidence=ev, at=_iso(0))
    assert "session" not in mp.read_text(encoding="utf-8")
    L.say(mp, [key], "pos", "这天就该买", evidence=_words("AAA 12-04 这天就该买，不用再问"), at=_iso(0))
    L.say(mp, ["sample AAA 2025-12-05"], "neg", "12月5日这天整个不该买", evidence=_words("12月5日这天整个不该买"),
          at=_iso(1))
    assert {k: (v["value"], v["quote"]) for k, v in _places(mp).items()} == {
        key: ("pos", "这天就该买"), "sample AAA 2025-12-05": ("neg", "12月5日这天整个不该买")}


def test_ledger_command_records_a_whole_day_with_its_transcript(mp, cfg, tmp_path, capsys):
    """命令行 say sample:--transcript 给他的话,几天同一个值一次记;页面上这天已有一样的样本时不另记。"""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/ledger.py"
    spec = importlib.util.spec_from_file_location("_ars_ledger_14", path)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    talk = transcript(tmp_path / "talk.jsonl", [("2026-12-15", "12-03、12-04 这两天就该买")])
    base = [P, "--mapping", str(mp), "--rounds-dir", str(tmp_path / "rounds")]
    store.append_batch(cfg, [_pos("s-pc-1", "2025-12-03")], now=_at(0))
    assert cli.main([*base, "say", "sample", "AAA", "2025-12-03", DAY, "--value", "pos", "--quote", "这两天就该买",
                     "--at", _iso(5), "--transcript", str(talk)], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "页面上这天已有他" in out and "s-pc-1" in out and "不另记" in out
    assert list(_places(mp)) == [f"sample AAA {DAY}"]
    assert cli.main([*base, "show"], cfg=cfg) == 0
    assert f"他说的 sample AAA {DAY} = pos" in capsys.readouterr().out


# ───────────────────────── 和页面上的样本取晚的 ─────────────────────────
def test_page_and_dialog_whole_day_take_the_later_and_never_count_twice(mp, cfg):
    """同一天:页面上正以一张一样的样本为准 → 不记;对话里更晚、判断相反 → 它算,页面上那张(covers)不再算、说明里
    写明盖掉了哪张;之后页面上同一天又放了(或改了)样本 → 以页面为准,对话那条不再另算;时刻一样取页面的。"""
    key = f"sample AAA {DAY}"
    store.append_batch(cfg, [_pos("s-pc-1", DAY)], now=_at(0))
    read = store.read_annotations(cfg)
    page = L.page_sample_values(read, P)
    assert {k: (v.value, v.at, v.record) for k, v in page.items()} == {key: ("pos", _iso(0), "s-pc-1")}
    before = mp.read_bytes()
    out = L.say(mp, [key], "pos", SAID, evidence=_words(SAID), at=_iso(5), page=page)
    assert "已有他" in out and "s-pc-1" in out and "不另记" in out and mp.read_bytes() == before

    out = L.say(mp, [key], "neg", "AAA 12-04 这天整个不该买", evidence=_words("AAA 12-04 这天整个不该买"),
                at=_iso(5), page=page)
    assert "也盖掉了页面上" in out and "s-pc-1" in out
    said = L.said_samples(_session(mp), read, P)
    assert [(s["id"], s["judgment"], s["covers"]) for s in said] == [(key, "neg", ["s-pc-1"])]
    page_samples = {"s-pc-1": {**read["state"]["charts"][0]["samples"][0], "symbol": "AAA"}}
    merged = L.merge_samples(page_samples, _session(mp), read, P)
    assert list(merged) == [key] and merged[key]["judgment"] == "neg"          # 一天只算一份

    store.append_batch(cfg, [_pos("s-pc-2", DAY)], now=_at(9))                 # 页面上同一天又放了一张,更晚
    read = store.read_annotations(cfg)
    assert L.said_samples(_session(mp), read, P) == []
    page_samples = {s["id"]: {**s, "symbol": "AAA"} for s in read["state"]["charts"][0]["samples"]}
    assert set(L.merge_samples(page_samples, _session(mp), read, P)) == {"s-pc-1", "s-pc-2"}

    L.say(mp, ["sample AAA 2025-12-05"], "pos", "AAA 12-05 这天就该买", evidence=_words("AAA 12-05 这天就该买"),
          at=_iso(9))
    store.append_batch(cfg, [_pos("s-pc-3", "2025-12-05", judgment="neg")], now=_at(9))   # 同一秒:取页面的
    assert L.said_samples(_session(mp), store.read_annotations(cfg), P) == []
    assert [s["id"] for s in L.said_samples(_session(mp), None, P)] == [key, "sample AAA 2025-12-05"]  # 标注读不出


def test_other_patterns_and_old_ledgers(mp, cfg):
    """别的 pattern 的页面样本不挡它;旧格式的账本没有这种值;会话段读不了为空。"""
    store.append_batch(cfg, [_pos("s-pc-1", DAY, pattern="q")], now=_at(9))
    L.say(mp, [f"sample AAA {DAY}"], "pos", SAID, evidence=_words(SAID), at=_iso(0))
    assert [s["covers"] for s in L.said_samples(_session(mp), store.read_annotations(cfg), P)] == [[]]
    assert L.said_samples({"verdicts": {}}, None, P) == []
    assert L.said_samples({"format": 9}, None, P) == []


# ───────────────────────── 反馈状态、/mappings ─────────────────────────
def test_feedback_status_counts_a_dialog_whole_day_as_a_pos_sample(snapshot, adir, mapping_file, fake_app):
    """反馈状态把对话里的正判断算进正样本日(pos_sample 沿用);页面上同一天又放了正样本时不重复、照旧一天;对话里更晚的
    负判断盖掉页面上的正样本,那天回到还没评。/mappings 带出现在作数的那几条。"""
    pc = {"annotation_dir": str(adir), "machine": "pc"}

    def write(places: str):
        mapping_file("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\nsession:\n  format: 2\n"
                                "  user:\n    places:\n" + places)
    write(f"      sample AAA {DAY}: {{value: pos, quote: 这天就该买, at: '{_iso(5)}'}}\n")
    store.append_batch(pc, [_fb("f-pc-1", "AAA", "2025-12-20", "2025-12-22", target="family",
                                family_start="2025-12-01", reference=_ref("2025-12-02"))], now=_at(0))
    client = _client(snapshot, adir)

    def days():
        [item] = client.get("/feedback/status", params={"pattern": "p"}).json()["items"]
        return item["status"], item["days"]

    def said():
        [m] = [m for m in client.get("/mappings").json() if m["app"] == "bo_only"]
        return [(s["id"], s["judgment"], s["quote"], s["covers"]) for s in m["said_samples"]]
    assert days() == ("unjudged", {"in_range": [], "upheld": [], "unjudged": ["2025-12-03"], "cleared": [],
                                   "pos_sample": [DAY], **NO_SKILL})
    assert said() == [(f"sample AAA {DAY}", "pos", "这天就该买", [])]
    store.append_batch(pc, [_pos("s-pc-5", DAY)], now=_at(9))                 # 页面上同一天又放了正样本
    assert days()[1]["pos_sample"] == [DAY] and said() == []
    write(f"      sample AAA {DAY}: {{value: neg, quote: 这天整个不该买, at: '{_iso(20)}'}}\n")
    assert days()[1]["pos_sample"] == [] and days()[1]["unjudged"] == ["2025-12-03", DAY]
    assert said() == [(f"sample AAA {DAY}", "neg", "这天整个不该买", ["s-pc-5"])]


# ───────────────────────── 对照:交还前的「挡掉了他的正样本」 ─────────────────────────
def test_a_blocked_dialog_pos_needs_a_collision_question_like_a_page_sample(env):
    """定格时账本里他对整天说过「该买」的那天,这一轮改完买不到了 → 同页面正样本一样要一道 collision 题;
    同一天页面上有更晚的负样本时以页面为准,不拦。"""
    from tests.path2_web.test_annotation_backlog import _check, _freeze, _has
    from tests.path2_web.test_annotation_revision import D, _buys, _sample, _save
    said = {"value": "pos", "quote": "这天就该买", "at": "2026-01-05T09:00:00Z"}
    env.write_mapping(session={"format": 2, "user": {"places": {f"sample AAA {D[21]}": said,
                                                                f"sample AAA {D[22]}": said}}})
    env.app.buys["AAA"] = _buys({D[18]: [D[20], D[21], D[22]]})
    _save(env, _sample("s-pc-9", "AAA", D[22], judgment="neg"))              # 比账本里那句晚(保存时刻是现在)
    R, _ = _freeze(env, "2026-12-15-1")
    env.app.buys["AAA"] = _buys({D[40]: [D[40]]})
    out = _check(env, R)
    assert _has(out.problems, "正样本 AAA " + D[21], "collision")
    assert not _has(out.problems, "正样本 AAA " + D[22])


# ───────────────────────── 审查补的:旧话不复活、页面时刻、凭据的题型、读法冲突 ─────────────────────────
def test_his_latest_word_equal_to_the_page_drops_the_older_dialog_one(mp, cfg):
    """对话里先说 neg(T1)、页面上后放了 pos(T2)、他又在对话里说 pos(T3):不另记,账本里 T1 的 neg 一并拿掉——页面上
    那张以后删了,T1 那句也不会回来。"""
    key = f"sample AAA {DAY}"
    L.say(mp, [key], "neg", "AAA 12-04 这天整个不该买", evidence=_words("AAA 12-04 这天整个不该买"), at=_iso(0))
    store.append_batch(cfg, [_pos("s-pc-1", DAY)], now=_at(5))
    page = L.page_sample_values(store.read_annotations(cfg), P)
    out = L.say(mp, [key], "pos", SAID, evidence=_words(SAID), at=_iso(9), page=page)
    assert "不另记" in out and "一并拿掉" in out and _places(mp) == {}


def test_once_the_page_has_no_sample_that_day_the_dialog_one_counts(mp, cfg):
    """两边都有值时才比(同 days):页面上这天的样本删了、挪走了,页面一侧没有值,对话里那句照算——他删掉被盖掉的那张,
    对话样本不跟着没;say 打印的、said_samples 算的是同一件事。挪进来的那张更晚,以页面为准。"""
    key = f"sample AAA {DAY}"
    store.append_batch(cfg, [_pos("s-pc-1", DAY, judgment="neg"), _pos("s-pc-2", "2025-12-05")], now=_at(9))
    read = store.read_annotations(cfg)
    out = L.say(mp, [key], "pos", SAID, evidence=_words(SAID), at=_iso(5), page=L.page_sample_values(read, P))
    assert "不比这句早" in out and "仍以页面为准" in out                  # 页面上那张更晚
    assert L.said_samples(_session(mp), read, P) == []
    revs = read["revs"]["sample"]
    s2 = next(s for s in read["state"]["charts"][0]["samples"] if s["id"] == "s-pc-2")
    store.append_batch(cfg, [{"kind": "sample", "id": "s-pc-1", "base": revs["s-pc-1"], "value": None},
                             {"kind": "sample", "id": "s-pc-2", "base": revs["s-pc-2"],
                              "value": {**s2, "symbol": "AAA", "date": DAY}}], now=_at(12))   # 删一张、挪一张进来
    read = store.read_annotations(cfg)
    assert L.said_samples(_session(mp), read, P) == []                 # 挪进来的那张更晚:以页面为准
    store.append_batch(cfg, [{"kind": "sample", "id": "s-pc-2", "base": read["revs"]["sample"]["s-pc-2"],
                              "value": None}], now=_at(15))            # 这天页面上一张都没了
    read = store.read_annotations(cfg)
    assert [(s["id"], s["covers"]) for s in L.said_samples(_session(mp), read, P)] == [(key, [])]
    assert L.page_sample_values(read, P) == {}
    assert [(j["date"], j["ref"][:23]) for j in read["sample_judged"]] == [
        ("2025-12-04", "pc-20261215T101500.000Z"), ("2025-12-05", "pc-20261215T101200.000Z")]


def test_editing_members_or_note_of_a_covered_page_sample_does_not_bring_it_back(mp, cfg):
    """被对话里更晚的话盖掉的那张页面样本,只改成员框或 note 不算改口:对话那条照旧算;改了正负才算页面上的新判断。"""
    key = f"sample AAA {DAY}"
    store.append_batch(cfg, [_pos("s-pc-1", DAY, judgment="neg")], now=_at(0))
    L.say(mp, [key], "pos", SAID, evidence=_words(SAID), at=_iso(5))
    read = store.read_annotations(cfg)
    s1 = read["state"]["charts"][0]["samples"][0]
    edit = {"kind": "sample", "id": "s-pc-1", "base": read["revs"]["sample"]["s-pc-1"],
            "value": {**s1, "symbol": "AAA", "note": "补一句"}}
    store.append_batch(cfg, [edit], now=_at(9))
    read = store.read_annotations(cfg)
    assert [s["covers"] for s in L.said_samples(_session(mp), read, P)] == [["s-pc-1"]]
    flip = {**edit, "base": read["revs"]["sample"]["s-pc-1"], "value": {**edit["value"], "judgment": "pos"}}
    store.append_batch(cfg, [flip], now=_at(12))
    assert L.said_samples(_session(mp), store.read_annotations(cfg), P) == []


def test_what_the_page_also_asks_is_pointed_out():
    """他这句照记、页面上还有没答的题也问着同一只股票那天(或那条反馈)的:一道一句,请他去页面上答;不分题型,问一段日子的落在里面就
    算。拿来比的、别的日子的不提;逐天题只认它问的那一天。答过的只提问那天该不该买的。"""
    item = lambda role, ref, start, end=None: {"role": role, "ref": ref, "symbol": "AAA", "start": start, "end": end or start}      # noqa: E731
    asked = [{"id": "q-pc-1", "type": "buy", "symbol": "AAA", "date": DAY}, {"id": "q-pc-2", "type": "escalation", "items": [item("asked", "f-pc-1", DAY)]},
             {"id": "q-pc-3", "type": "day", "symbol": "AAA", "date": DAY, "items": [item("asked", "f-pc-2", "2025-12-01")]},
             {"id": "q-pc-4", "type": "buy", "symbol": "BBB", "date": DAY}, {"id": "q-pc-5", "type": "cap"},
             {"id": "q-pc-6", "type": "reading", "items": [item("compare", "f-pc-1", DAY), item("asked", "f-pc-3", "2025-12-01", "2025-12-30")]}]
    ids = lambda *a: [x.split("(")[0].removeprefix("页面上 ") for x in L.also_asked(asked, [], *a)]      # noqa: E731
    assert ids([], [("AAA", DAY)]) == ["q-pc-1", "q-pc-2", "q-pc-3", "q-pc-6"]
    assert ids(["f-pc-1"], []) == ["q-pc-2"] and ids(["f-pc-2"], [("AAA", "2025-12-01")]) == ["q-pc-6"]
    assert ids([], [("AAA", "2025-12-29")]) == ["q-pc-6"]
    assert "这句不算答了它,请他去页面上答" in L.also_asked(asked, [], ["f-pc-3"], [])[0]
    (line,) = L.also_asked([], asked, ["f-pc-1"], [("AAA", DAY)])
    assert "q-pc-1 问的也是" in line and "请他在页面上改那道" in line


def test_a_reading_against_his_dialog_whole_day_becomes_a_question(mp, cfg, tmp_path):
    """「读成 X」判这天不该买,而他在对话里说过这天就该买:同页面上的正样本一样改成题(remarks.facts 并进对话样本)。"""
    from path2_web.annotation import remarks as RA
    L.say(mp, [f"sample AAA {DAY}"], "pos", SAID, evidence=_words(SAID), at=_iso(0))
    f = RA.facts(store.read_annotations(cfg), L.load(mp), tmp_path / "rounds", P)
    assert [(s["symbol"], s["date"], s["judgment"]) for s in f.samples.values()] == [("AAA", DAY, "pos")]
    reasons = RA.day_conflicts({"days": [{"symbol": "AAA", "date": DAY, "value": "upheld"}]}, f)
    assert reasons == [f"AAA {DAY}：读成不该买，他在对话里说过这天就该买"]
