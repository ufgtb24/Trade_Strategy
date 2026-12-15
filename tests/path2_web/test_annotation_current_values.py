"""几样判断读现在的值(spec §2.7):他先说 A、后改口 B,判断按 B 走,不翻全部历史、不只认最早一句。

只用合成数据:mapping 写在临时目录,账本只经 path2_web/annotation/ledger.py 的写命令写(say / unsay / tag / cond /
rename / todo),标注用临时目录(store.append_batch 写),不读真实标注、不读行情。

§2.7 每条一组,旧 4 轮里没有材料的几条(还作不作数、node 改名)只能由这里核(重放报「一样」不算核过):
- 升级题怎么答过:每条反馈一个现在的答法,先答「接受」后改「换个译法」,交还前的检查与旧的升级计数都按后一句走;
  答法只按反馈记,写组名拒写;
- 还作不作数:同意后能撤回,撤回后反馈状态照常算(redefined 不再起作用);没带原话写不进;
- 回不来的写法:只看 pattern 定义里有没有他明说的那句,定义里删掉之后不再被认可,账本里的旧出局核对句不算;
- 条件的译法:读定义的那句被改了 → 要重译;照新句重记一次就不再报;读法同样;
- node 改名:a → b → c 之后账本里引它的地方都是 c,不留改名链;
- 切法题答了改切法、下一轮只改切法:存成待办上的结构(single_task),开头判断照它,做完拿掉就不再判;
- 旧反馈换新写法那一批:由配置点名的标注批次认,不读账本;
- 增删特征定义条目前找他以前的话:四项核对 ② 只列三个住处现在的话,账本里被换掉的旧话不列。
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from path2_web.annotation import ledger as L
from path2_web.annotation import match

HEAD = """# compare 用的 mapping(合成)
pattern: p
reference: bo    # 基准 node
features:
  w-pc-1: bo
notes:
  bo: 放量突破
"""
T1, T2, T3 = "2026-12-14T10:00:00Z", "2026-12-14T10:05:09Z", "2026-12-14T10:10:00Z"


@pytest.fixture
def mp(tmp_path):
    p = tmp_path / "mapping.yaml"
    p.write_text(HEAD, encoding="utf-8")
    return p


def _session(p) -> dict:
    return yaml.safe_load(Path(p).read_text(encoding="utf-8")).get("session")


def _red(p, fid: str, status: str = "matched", read=None) -> bool:
    """反馈在这份账本下算不算朱红(后端 /feedback/status 的判法:status_inputs 的原因标签 + match.is_red)。"""
    tags, _ = L.status_inputs(_session(p), read, "p")
    return match.is_red(status, tags.get(fid))


# ───────────────────────── 还作不作数 ─────────────────────────

def test_counts_withdrawn_after_consent_makes_the_feedback_count_again(mp):
    assert _red(mp, "f-pc-1")
    L.say(mp, ["counts f-pc-1"], "no", "这条不作数了", at=T1)
    L.set_tag(mp, "f-pc-1", "redefined")
    assert not _red(mp, "f-pc-1")                       # A:他同意不再作数,在买也不红
    L.say(mp, ["counts f-pc-1"], "yes", "还是作数吧", at=T2)
    assert _red(mp, "f-pc-1")                           # B:他撤回,照常算
    assert "tags" not in (_session(mp).get("by_session") or {})


def test_counts_removed_by_unsay_also_stops_redefined(mp):
    L.say(mp, ["counts f-pc-1"], "no", "这条不作数了", at=T1)
    L.set_tag(mp, "f-pc-1", "redefined")
    assert "redefined 一并拿掉了" in L.unsay(mp, ["counts f-pc-1"])
    assert _red(mp, "f-pc-1")


def test_a_stored_redefined_without_his_current_no_does_not_count(mp):
    """存着的 redefined 只跟着 counts 现在的值:他现在没说着 no 的(整段写进来的账本),读的时候不作数。"""
    L.write_session(mp, {"format": 2, "by_session": {"tags": {"f-pc-1": "redefined", "f-pc-2": "hindsight"}},
                         "user": {"places": {"counts f-pc-1": {"value": "yes", "quote": "还是作数", "at": T1}}}})
    tags, _ = L.status_inputs(_session(mp))
    assert tags == {"f-pc-2": "hindsight"}
    assert L.tags(_session(mp)) == {"f-pc-2": "hindsight"}


def test_counts_needs_his_words(mp):
    for quote in ("", "  ", None):
        with pytest.raises(L.LedgerError, match="原话"):
            L.say(mp, ["counts f-pc-1"], "no", quote, at=T1)
    assert not mp.read_text(encoding="utf-8").count("session")
    with pytest.raises(L.LedgerError, match="不再作数"):
        L.set_tag(mp, "f-pc-1", "redefined")


# ───────────────────────── 升级题怎么答过 ─────────────────────────

def test_escalation_answer_is_one_current_value_per_feedback(mp):
    """他先答「接受」、后改口「换个译法」:每条反馈一处,只留后一句;旧的升级计数按组读时也取后一句(_answers)。"""
    from path2_web.annotation import round_checks as rc
    L.say(mp, ["escalation f-pc-1", "escalation f-pc-2"], "accept", "接受吧", at=T1)
    L.say(mp, ["escalation f-pc-1"], "retranslate", "还是换个译法", at=T2)
    values = L.now(_session(mp))
    assert {k: v.value for k, v in values.items()} == {"escalation f-pc-1": "retranslate", "escalation f-pc-2": "accept"}
    got = rc._answers(values, {"f-pc-1": ["w-pc-9"], "f-pc-2": ["w-pc-9", "i-pc-3"]})
    assert got["w-pc-9"][0].value == "retranslate" and got["i-pc-3"][0].value == "accept"   # 同一组取他最晚说的


def test_escalation_answer_is_recorded_per_feedback_not_per_group(mp):
    for group in ("i-pc-1", "w-pc-9", "f-pc-1/2"):
        with pytest.raises(L.LedgerError, match="每条反馈一个"):
            L.say(mp, [f"escalation {group}"], "accept", "接受", at=T1)
    assert "session" not in mp.read_text(encoding="utf-8")


def test_backlog_destination_follows_the_later_escalation_answer(mp):
    """交还前的检查认「这条反馈有去处」时读升级题现在的答法:先答「接受」算有去处,改口「去图上标」就不算了。"""
    from types import SimpleNamespace
    from path2_web.annotation import backlog
    L.say(mp, ["escalation f-pc-1"], "accept", "接受吧", at=T1)
    f = SimpleNamespace(feedback={"f-pc-1": {"id": "f-pc-1"}}, todos=[], bugs={}, pattern="p", stem="r",
                        values=L.now(_session(mp)))
    seen = backlog.MO.places_moved
    try:
        backlog.MO.places_moved = lambda *a, **k: []
        assert backlog._has_destination(f, "f-pc-1", {}, [])
        L.say(mp, ["escalation f-pc-1"], "mark", "去图上标吧", at=T2, extra={"charts": "AAA 2025-05-08"})
        f.values = L.now(_session(mp))
        assert not backlog._has_destination(f, "f-pc-1", {}, [])
    finally:
        backlog.MO.places_moved = seen


# ───────────────────────── 条件的译法:要重译 ─────────────────────────

DUMP = """一段涨幅被吃掉
出处：f-pc-9「吃掉」
有一种就算：
1. 几天之内跌回大半
出处：f-pc-9「跌回大半」
2. 持续阴跌
出处：f-pc-9「持续阴跌」"""


def _state(definition="横盘后放量突破\n冲高回落吃掉大半就不买", feature=DUMP, note="放量突破\n站稳三天"):
    return {"patterns": [{"name": "p", "definition": definition}],
            "features": [{"id": "w-pc-40", "name": "派发", "definition": feature}],
            "charts": [{"symbol": "AAA", "samples": [{"id": "s-pc-3", "pattern": "p", "date": "2024-01-02",
                                                       "judgment": "pos", "note": note, "members": []}],
                        "feedback": []}]}


def test_condition_reading_a_changed_pattern_sentence_needs_retranslation_once(mp):
    """条件照 pattern 定义的一句译的:那句他改了 → 要重译;照新句重记一次 → 不再报(不每轮重报同一句旧译法)。"""
    from path2_web.annotation import retranslate
    L.set_condition(mp, "bo.no_dump", reads=[{"pattern": "冲高回落吃掉大半就不买"}], why="照定义挡")
    assert retranslate.stale(_session(mp), _state(), "p") == []                       # A:定义里有这句
    new_def = "横盘后放量突破\n冲高回落吃掉一半就不买"
    (s,) = retranslate.stale(_session(mp), _state(definition=new_def), "p")          # B:他改了这句
    assert (s.kind, s.key) == ("condition", "bo.no_dump") and "不在 pattern 定义里" in s.why
    L.set_condition(mp, "bo.no_dump", reads=[{"pattern": "冲高回落吃掉一半就不买"}])
    assert retranslate.stale(_session(mp), _state(definition=new_def), "p") == []


def test_condition_reading_a_changed_feature_item_needs_retranslation(mp):
    """条件照特征定义的一条译的:记下时存了那一条字的指纹;他改了那一条的字 → 要重译;删了那一条 → 要重译;重记 → 不报。"""
    from path2_web.annotation import retranslate
    feats = _state()["features"]
    L.set_condition(mp, "bo.no_dump", reads=[{"feature": "派发", "item": "有一种就算 1", "use": "block"}], features=feats)
    assert retranslate.stale(_session(mp), _state(), "p") == []
    changed = DUMP.replace("几天之内跌回大半", "几天之内跌回一半")
    (s,) = retranslate.stale(_session(mp), _state(feature=changed), "p")
    assert s.key == "bo.no_dump" and "字改过了" in s.why
    L.set_condition(mp, "bo.slow", reads=[{"feature": "派发", "item": "有一种就算 2", "use": "block"}], features=feats)
    gone = DUMP.replace("\n2. 持续阴跌\n出处：f-pc-9「持续阴跌」", "")
    assert [(x.key, x.why) for x in retranslate.stale(_session(mp), _state(feature=gone), "p")] == [
        ("bo.slow", "这个特征现在的定义里没有这一条了")]
    L.remove_condition(mp, "bo.slow")
    L.set_condition(mp, "bo.no_dump", reads=[{"feature": "派发", "item": "有一种就算 1", "use": "block"}],
                    features=_state(feature=changed)["features"])
    assert retranslate.stale(_session(mp), _state(feature=changed), "p") == []


def test_reading_of_a_changed_line_needs_retranslation_once(mp):
    from path2_web.annotation import retranslate
    rec = _state()["charts"][0]["samples"][0]
    L.set_reading(mp, "s-pc-3", 2, "「站稳」按收盘读", records={"s-pc-3": rec})
    assert retranslate.stale(_session(mp), _state(), "p") == []
    (s,) = retranslate.stale(_session(mp), _state(note="放量突破\n站稳五天"), "p")
    assert (s.kind, s.key) == ("reading", "s-pc-3/2") and "字改过了" in s.why
    L.set_reading(mp, "s-pc-3", 2, "「站稳」按收盘读", records={"s-pc-3": {**rec, "note": "放量突破\n站稳五天"}})
    assert retranslate.stale(_session(mp), _state(note="放量突破\n站稳五天"), "p") == []


# ───────────────────────── node 改名 ─────────────────────────

def test_rename_twice_leaves_only_the_current_name(mp):
    """a → b → c:账本里引它的地方(条件的 where 与读的段、一处的值里的段与切法)都是 c,不留改名链,a、b 都不剩。"""
    L.set_condition(mp, "a.calm", segment=["a"], why="x")
    L.say(mp, ["segment f-pc-2"], "a", "我点的是这一段", at=T1)
    L.say(mp, ["cut AAA a 2025-05-08"], "2025-05-06~2025-05-09", "从 5 月 6 号到 9 号", at=T1)
    L.rename_node(mp, "a", "b")
    L.rename_node(mp, "b", "c")
    s = _session(mp)
    assert list(s["by_session"]["conditions"]) == ["c.calm"] and s["by_session"]["conditions"]["c.calm"]["segment"] == ["c"]
    assert s["user"]["places"]["segment f-pc-2"]["value"] == "c" and "cut AAA c 2025-05-08" in s["user"]["places"]
    text = yaml.safe_dump(s, allow_unicode=True)
    assert " a" not in text.replace("at:", "") and "b.calm" not in text and "cut AAA b" not in text


# ───────────────────────── 切法题:下一轮只改切法 ─────────────────────────

def test_cut_answer_is_a_structured_todo_and_the_opening_follows_it(mp, tmp_path):
    """他在切法题里选了改切法、记成下一轮做:存成待办上的 single_task(不靠读句子),开头判断照它给「只改切法」;他后来
    改主意、待办拿掉,就不再判成只改切法。旧账本开头词 pending 的 <node>.cut 行读出来就是这种待办。"""
    from path2_web.annotation import round_checks as rc
    assert rc.pending_cuts(_session(mp)) == []
    L.add_todo(mp, "下一轮单独改切法", "记成下一轮直接做", "next", at=T1, single_task="cut")
    assert rc.pending_cuts(_session(mp)) == ["t-1"]
    with pytest.raises(L.LedgerError, match="single_task"):
        L.add_todo(mp, "x", "y", "next", single_task="paint")
    L.remove_todo(mp, "t-1")
    assert rc.pending_cuts(_session(mp)) == []
    old = tmp_path / "old.yaml"
    old.write_text("pattern: p\nsession:\n  conditions:\n  - {where: bo.cut, from: [f-pc-1], state: \"pending 2026-12-11 "
                   "两轮之间用户定：「记成下一轮直接做」；待下一轮实施\"}\n", encoding="utf-8")
    assert rc.pending_cuts(L.load(old).session) == ["t-1"]


def test_digest_of_a_legacy_ledger_says_its_old_text_is_not_current(tmp_path):
    """旧格式账本在摘要里只列转出的现在的值(条件没有新写的理由就写「没写」),旧流水文字不当现在的值,另起一句说明
    待迁移那一组有几句、去哪看逐句去处;新格式账本没有这一句。"""
    from path2_web.annotation import revision
    old = {"conditions": [{"where": "bo.calm", "from": ["f-pc-1"],
                           "state": "by_session 2026-12-11 门槛 0.7 待验证；两轮之间用户定：「放量要明显」"}]}
    m = {"app": "a", "notes": {}, "problem": None, "session_problem": None, "session": old}
    text = "\n".join(revision._digest_mapping(m))
    assert "账本是旧格式" in text and "待迁移那一组（他的话）1 句" in text
    assert "- `bo.calm` ← f-pc-1：（没写）" in text and "门槛 0.7" not in text
    new = dict(m, session={"format": L.FORMAT})
    assert "账本是旧格式" not in "\n".join(revision._digest_mapping(new))


# ───────────────────────── 增删特征定义条目前找他以前的话 ─────────────────────────

def test_four_checks_list_only_his_current_words_in_the_ledger(mp):
    """四项核对 ② 里账本那一半只列他现在的话:他先说了一句提到派发的(A),后来同一处改口成不提派发的(B):② 不再列 A;
    待办里提到派发的照列,拿掉之后不列。"""
    from path2_web.annotation import feature_checks as FC
    state = {**_state(), "charts": []}
    feature = state["features"][0]

    def words():
        m = {"app": "a", "pattern": "p", "notes": {}, "features": {}, "session": _session(mp), "session_problem": None}
        return "\n".join(FC.four_checks(state, feature, [FC.Change("add", "辅证")], [m]).words)
    L.say(mp, ["segment f-pc-9"], "bo", "这条说的是派发那一段", at=T1)
    assert "这条说的是派发那一段" in words()
    L.say(mp, ["segment f-pc-9"], "bo", "这条说的是阶跃那一段", at=T2)
    assert "这条说的是派发那一段" not in words() and "阶跃那一段" not in words()
    L.add_todo(mp, "派发口径下一轮再问", "派发先放着", "next", at=T3)
    assert "派发先放着" in words()
    L.remove_todo(mp, "t-1")
    assert "派发先放着" not in words()


def test_ledger_source_date_is_the_local_day_he_said_it(mp, monkeypatch):
    """特征定义里「账本 <pattern> <日期>「原话」」的出处按他说这话那天的本机日期核(同对话出处的口径):UTC 晚上 8 点
    说的,在东八区是第二天;只看现在的值,他后来改口换掉的那句不再找得到。"""
    import time
    monkeypatch.setenv("TZ", "Asia/Shanghai")
    time.tzset()
    try:
        L.say(mp, ["counts f-pc-1"], "no", "这条不算了", at="2026-12-14T20:00:00Z")
        led = L.load(mp)
        assert L.user_quotes(led, "2026-12-15") == ["这条不算了"] and L.user_quotes(led, "2026-12-14") == []
        L.say(mp, ["counts f-pc-1"], "yes", "还是算吧", at="2026-12-15T02:00:00Z")
        assert L.user_quotes(L.load(mp), "2026-12-15") == ["还是算吧"]
    finally:
        monkeypatch.undo()
        time.tzset()
