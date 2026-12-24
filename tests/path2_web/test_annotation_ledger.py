"""新格式的会话账本(path2_web/annotation/ledger.py):只存现在的值,skill 的东西与用户说的分开存,旧格式照读。

只用合成数据:mapping 写在临时目录;页面上的作答用临时标注目录(store.append_batch 写),不读真实标注、不读行情。

钉住的要求:
- 同一处写两次只剩后一次,说明里写出换掉的是哪个;
- 一处的值和页面上的作答按时刻取晚的:页面晚、对话晚两种先后各一例,时刻一样取页面的;说明里写明盖掉了页面上的
  哪个,或页面上的更晚、仍以页面为准;
- 他说的某天盖 skill 判的那天,skill 不判他说过的那天;反馈状态只拿他说的;
- 旧格式的账本读成新形状:快照、原因标签、逐天判断(带原话)、条件、待办、升级题、不再作数照搬,带他的话的句子进待迁移
  那一组;读前读后文件逐字不变;旧格式上不写新格式的值(拒写、文件不动),定格只换快照那一块;
- 写是事务式的:写后校验不过、换上去之前失败,原文件逐字不变、不留临时文件;会话段以外的字节一个不动;
- 形状检查:mapping 认得新格式;format 不认识、取值不对的报进 session_problem;
- 命令行外壳:写、拒写的退出码与打印,show 标出取的是哪边;
- 题答没答:会话在对话里替他记下的作答(answer <题号>,逐天题另认那一天的 days)算答过,和页面上的取晚的;账本读不了
  只看页面,旧格式照读。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
from pathlib import Path

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger as L
from path2_web.annotation import store
from tests.path2_web.test_annotation_ledger_legacy import BASE as LEGACY, FEATURES
from tests.path2_web.draft_helpers import transcript
from tests.path2_web.test_annotation_questions import _asked, _reply

HEAD = """# compare 用的 mapping(合成)
pattern: p
reference: bo    # 基准 node
features:
  w-pc-1: bo
notes:
  bo: 放量突破
"""
T1, T2, T3 = "2026-12-14T10:00:00Z", "2026-12-14T10:05:09Z", "2026-12-14T10:10:00Z"


def _ev(quote, *places):
    """规则一的依据(测试造的):他打的一条消息,含原话、点名这几处的日子。"""
    return L.DayEvidence(messages=(" ".join(p.split(" ")[2] for p in places) + " " + quote,))


@pytest.fixture
def mp(tmp_path):
    """还没有会话段的 mapping:第一次写出的就是新格式。"""
    p = tmp_path / "mapping.yaml"
    p.write_text(HEAD, encoding="utf-8")
    return p


@pytest.fixture
def old(tmp_path):
    """旧格式账本的 mapping(样子照旧账本)。"""
    p = tmp_path / "old.yaml"
    p.write_text(LEGACY, encoding="utf-8")
    return p


def _sess(p) -> dict:
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))["session"]


def _sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _page(tmp_path, ops_at: list) -> dict:
    """临时标注目录里写几批页面上的作答,读回页面上各处的值。ops_at:[(操作们, 时刻)]。"""
    adir = tmp_path / "annotations"
    adir.mkdir(exist_ok=True)
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    for ops, at in ops_at:
        store.append_batch(cfg, ops, now=dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc))
    return L.page_values(store.read_annotations(cfg), "new_step")


def _no_tmp_left(p: Path):
    assert sorted(x.name for x in p.parent.iterdir() if x.name.endswith(".tmp")) == []


# ───────────────────────── 一处只留一个现在的值 ─────────────────────────

def test_say_twice_keeps_only_the_later_and_names_what_it_replaced(mp):
    msg = L.say(mp, ["days f-pc-2 2025-05-08"], "upheld", "这天还算", evidence=_ev("这天还算", "days f-pc-2 2025-05-08"), at=T1)
    assert "记下 days f-pc-2 2025-05-08 = upheld" in msg
    assert _sess(mp) == {"format": 2, "user": {"places": {
        "days f-pc-2 2025-05-08": {"value": "upheld", "quote": "这天还算", "at": T1}}}}
    msg = L.say(mp, ["days f-pc-2 2025-05-08", "days f-pc-2 2025-05-09"], "cleared", "这两天不算", evidence=_ev("这两天不算", "days f-pc-2 2025-05-08", "days f-pc-2 2025-05-09"), at=T2)
    assert f"换掉了账本里 {T1} 记的 upheld「这天还算」" in msg
    places = _sess(mp)["user"]["places"]
    assert places == {"days f-pc-2 2025-05-08": {"value": "cleared", "quote": "这两天不算", "at": T2},
                      "days f-pc-2 2025-05-09": {"value": "cleared", "quote": "这两天不算", "at": T2}}
    assert L.user_verdicts(L.now(_sess(mp))) == {"f-pc-2": {"upheld": [], "cleared": ["2025-05-08", "2025-05-09"]}}
    text = mp.read_text(encoding="utf-8")
    assert "没改" in L.say(mp, ["days f-pc-2 2025-05-08"], "cleared", "这两天不算", evidence=_ev("这两天不算", "days f-pc-2 2025-05-08"), at=T2)   # 同一句再记:不写
    assert mp.read_text(encoding="utf-8") == text
    assert "拿掉了 days f-pc-2 2025-05-09" in L.unsay(mp, ["days f-pc-2 2025-05-09"])
    assert list(_sess(mp)["user"]["places"]) == ["days f-pc-2 2025-05-08"]


@pytest.mark.parametrize("place, value, extra, pattern", [
    ("days f-pc-2 2025-13-01", "upheld", {}, "日期"),
    ("days s-pc-2 2025-05-08", "upheld", {}, "反馈编号"),
    ("days f-pc-2 2025-05-08", "还算", {}, "upheld"),
    ("counts f-pc-2", "maybe", {}, "no"),
    ("escalation f-pc-2", "mark", {}, "charts"),
    ("escalation i-pc-2", "accept", {}, "每条反馈一个"),       # 升级题的答法按反馈记,不按组名
    ("cut AAA bo 2025-05-08", "2025-05-09~2025-05-01", {}, "起比止晚"),
    ("segment f-pc-2/0", "bo", {}, "行号"),
    ("answer q-pc-1", "yes", {"scope": "family"}, "只跟答"),
    ("nope f-pc-2", "x", {}, "认不出的种类"),
])
def test_bad_places_and_values_refused_and_file_untouched(mp, place, value, extra, pattern):
    L.say(mp, ["counts f-pc-9"], "no", "这条不作数了", at=T1)
    text = mp.read_bytes()
    with pytest.raises(L.LedgerError, match=pattern):
        L.say(mp, [place], value, "原话", at=T2, extra=extra)
    assert mp.read_bytes() == text


def test_a_statement_said_earlier_does_not_replace_a_later_one(mp):
    """开轮补记:先记了他 10:10 说的,再补记他 10:00 说的,账本里留 10:10 那句(他最新的一句)。"""
    L.say(mp, ["days f-pc-2 2025-05-08"], "upheld", "这天还算", evidence=_ev("这天还算", "days f-pc-2 2025-05-08"), at=T3)
    msg = L.say(mp, ["days f-pc-2 2025-05-08"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-2 2025-05-08"), at=T1)
    assert f"账本里 {T3} 记的 upheld「这天还算」是他更晚说的,仍以它为准,这句没记" in msg
    assert _sess(mp)["user"]["places"]["days f-pc-2 2025-05-08"]["value"] == "upheld"


def test_new_values_need_his_words_and_time(mp):
    """新记的值原话、时刻都必有;只有从旧账本转来的(时刻只到天或为空)原话可以为空。"""
    with pytest.raises(L.LedgerError, match="原话"):
        L.say(mp, ["counts f-pc-1"], "no", "  ")
    ok = {"format": 2, "user": {"places": {"counts f-pc-1": {"value": "no", "quote": None, "at": "2026-11-17"}}}}
    assert L.shape_problems(ok) == []
    bad = {"format": 2, "user": {"places": {"counts f-pc-1": {"value": "no", "quote": None, "at": T1}}}}
    assert "原话" in L.shape_problems(bad)[0][1]


def test_at_must_be_to_the_second_with_a_time_zone(mp):
    for bad in ("2026-12-14", "2026-12-14T10:00:00", "昨天"):
        with pytest.raises(L.LedgerError, match="时刻"):
            L.say(mp, ["counts f-pc-1"], "no", "不作数", at=bad)
    L.say(mp, ["counts f-pc-1"], "no", "不作数", at="2026-12-14T18:00:00+08:00")
    assert _sess(mp)["user"]["places"]["counts f-pc-1"]["at"] == T1


# ───────────────────────── 取晚的 ─────────────────────────

def test_page_and_ledger_take_the_later_in_both_orders(mp, tmp_path):
    """页面上 10:05:09 答了 q-pc-1「不是」;对话里 10:00 说的(开轮时补记)比它早,页面的仍是现在的值;对话里 10:10
    又说了一次,它比页面晚,换成对话里的。时刻一样取页面的。"""
    page = _page(tmp_path, [([_asked("f-pc-1", "q-pc-1", note="不该买")], T2)])
    assert page["answer q-pc-1"].value == "no" and page["answer q-pc-1"].at == T2
    msg = L.say(mp, ["answer q-pc-1"], "yes", "那道其实该买", at=T1, page=page, question_types={"q-pc-1": "buy"})
    assert f"但页面上 {T2} 的 no「不该买」比这句晚,现在仍以页面为准" in msg
    cur = L.now(_sess(mp), page)["answer q-pc-1"]
    assert (cur.value, cur.source, cur.record) == ("no", "page", "f-pc-1")
    msg = L.say(mp, ["answer q-pc-1"], "yes", "那道选该买", at=T3, page=page, question_types={"q-pc-1": "buy"})
    assert f"换掉了账本里 {T1} 记的 yes「那道其实该买」" in msg and f"也盖掉了页面上 {T2} 的 no「不该买」" in msg
    cur = L.now(_sess(mp), page)["answer q-pc-1"]
    assert (cur.value, cur.source, cur.quote, cur.at) == ("yes", "ledger", "那道选该买", T3)
    L.say(mp, ["answer q-pc-1"], "yes", "那道选该买", at=T2, page=page)        # 原话一样、时刻更早:不写
    assert L.now(_sess(mp), page)["answer q-pc-1"].at == T3
    tie = {"answer q-pc-1": L.Value("answer q-pc-1", "no", T3, "page", None, "f-pc-1")}
    assert L.now(_sess(mp), tie)["answer q-pc-1"].source == "page"


def test_answer_values_follow_the_question_type(mp, tmp_path):
    page = _page(tmp_path, [([_reply("r-pc-2", "q-pc-2", "later", note="等改切法")], T2)])
    assert page["answer q-pc-2"].value == "later" and page["answer q-pc-2"].quote == "等改切法"
    with pytest.raises(L.LedgerError, match="这个 pattern 的题里没有 q-pc-7"):
        L.say(mp, ["answer q-pc-7"], "yes", "x", question_types={"q-pc-2": "buy"})
    with pytest.raises(L.LedgerError, match="该不该买的题只能答"):
        L.say(mp, ["answer q-pc-2"], "maybe", "x", question_types={"q-pc-2": "buy"})
    L.say(mp, ["answer q-pc-2"], "no", "这一族都不该买", at=T3, extra={"scope": "family"},
          question_types={"q-pc-2": "buy"})
    assert _sess(mp)["user"]["places"]["answer q-pc-2"] == {"value": "no", "quote": "这一族都不该买", "at": T3,
                                                             "scope": "family"}


def test_choice_question_answers_are_option_keys(mp, tmp_path):
    """选择题在页面上点了选项,页面上的值是选项键;对话里答同一道题记选项键,按时刻取晚的。"""
    page = _page(tmp_path, [([_reply("r-pc-3", "q-pc-3", "choice", option="b", note="按阶跃本身读")], T2)])
    assert (page["answer q-pc-3"].value, page["answer q-pc-3"].quote) == ("b", "按阶跃本身读")
    with pytest.raises(L.LedgerError, match="选择题只能答 a / b / c / drop / later"):
        L.say(mp, ["answer q-pc-3"], "yes", "x", question_types={"q-pc-3": "reading"})
    L.say(mp, ["answer q-pc-3"], "a", "还是选第一个", at=T3, page=page, question_types={"q-pc-3": "reading"})
    cur = L.now(_sess(mp), page)["answer q-pc-3"]
    assert (cur.value, cur.source) == ("a", "ledger")


def test_answers_said_in_chat_count_as_answered(mp, tmp_path, old):
    """对话里答过的题算答过(answer_of 一个判法):answer <题号>;逐天题另认他在对话里对那一天说的 days。
    question_answers 不给页面时只看账本,给了和页面上的取晚的;会话段读不了 → 只看页面;旧格式账本照读。"""
    qs = [{"pattern": "new_step", "id": "q-pc-1", "type": "buy"},
          {"pattern": "new_step", "id": "q-pc-2", "type": "reading"},
          {"pattern": "new_step", "id": "q-pc-3", "type": "day", "feedback": "f-pc-2", "date": "2025-05-08"},
          {"pattern": "new_step", "id": "q-pc-4", "type": "day", "feedback": "f-pc-2", "date": "2025-05-09"}]
    L.say(mp, ["answer q-pc-2"], "b", "按横盘读", at=T1, question_types={"q-pc-2": "reading"})
    L.say(mp, ["days f-pc-2 2025-05-08"], "cleared", "这天不算", at=T1, evidence=_ev("这天不算", "days f-pc-2 2025-05-08"))
    chat = L.question_answers(_sess(mp), None, "new_step", qs)
    assert {k[1]: (v.value, v.source, v.quote) for k, v in chat.items()} == {
        "q-pc-2": ("b", "ledger", "按横盘读"), "q-pc-3": ("cleared", "ledger", "这天不算")}
    assert L.answer_of(L.now(_sess(mp)), {"id": "q-pc-2"}).value == "b"          # 不知题型:只认 answer
    page = _page(tmp_path, [([_reply("r-pc-9", "q-pc-2", "choice", option="a", note="改主意")], T2)])
    read = store.read_annotations({"annotation_dir": str(tmp_path / "annotations"), "machine": "pc"})
    both = L.question_answers(_sess(mp), read, "new_step", qs)
    assert set(k[1] for k in both) == {"q-pc-2", "q-pc-3"}
    assert (both[("new_step", "q-pc-2")].value, both[("new_step", "q-pc-2")].source) == ("a", "page")   # 页面的更晚
    assert page["answer q-pc-2"].value == "a"
    bad = {"format": 99}
    assert L.question_answers(bad, None, "new_step", qs) == {}
    assert set(k[1] for k in L.question_answers(bad, read, "new_step", qs)) == {"q-pc-2"}
    assert set(k[1] for k in L.question_answers(None, read, "new_step", qs)) == {"q-pc-2"}
    legacy = L.question_answers(_sess(old), None, "new_step", qs)   # 旧格式:逐天判断转成 days,问那两天的逐天题算答过
    assert {k[1]: v.value for k, v in legacy.items()} == {"q-pc-3": "cleared", "q-pc-4": "cleared"}


# ───────────────────────── skill 判的与他说的 ─────────────────────────

def test_user_day_replaces_the_skill_day_and_skill_does_not_judge_a_said_day(mp):
    L.judge(mp, "f-pc-2", ["2025-05-08", "2025-05-09"], "upheld")
    assert set(_sess(mp)["by_session"]["days"]["f-pc-2"]) == {"2025-05-08", "2025-05-09"}
    assert L.user_verdicts(L.now(_sess(mp))) == {}                     # skill 判的不进反馈状态
    msg = L.say(mp, ["days f-pc-2 2025-05-08"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-2 2025-05-08"), at=T1)
    assert "同一天 skill 判的 upheld 拿掉了" in msg
    assert list(_sess(mp)["by_session"]["days"]["f-pc-2"]) == ["2025-05-09"]
    with pytest.raises(L.LedgerError, match="他亲口判过"):
        L.judge(mp, "f-pc-2", ["2025-05-08"], "upheld")
    assert "没写" in L.judge(mp, "f-pc-2", ["2025-05-09"], "upheld")
    L.unjudge(mp, "f-pc-2", ["2025-05-09"])
    mine = _sess(mp)["by_session"]                                       # 换掉的那条留进 overruled
    assert set(mine) == {"overruled"} and mine["overruled"]["f-pc-2"]["2025-05-08"]["value"] == "upheld"
    assert mine["overruled"]["f-pc-2"]["2025-05-08"]["by"] == T1


def test_redefined_tag_needs_his_current_counts_no(mp, tmp_path):
    with pytest.raises(L.LedgerError, match="不再作数"):
        L.set_tag(mp, "f-pc-1", "redefined")
    L.say(mp, ["counts f-pc-1"], "no", "这条不作数了", at=T1)
    L.set_tag(mp, "f-pc-1", "redefined")
    assert _sess(mp)["by_session"]["tags"] == {"f-pc-1": "redefined"}
    msg = L.say(mp, ["counts f-pc-1"], "yes", "还是作数吧", at=T2)        # 撤回:redefined 一并拿掉,再挂就拒
    assert "redefined 一并拿掉了" in msg and "by_session" not in _sess(mp)
    with pytest.raises(L.LedgerError, match="已撤回"):
        L.set_tag(mp, "f-pc-1", "redefined")
    with pytest.raises(L.LedgerError, match="六个之内"):
        L.set_tag(mp, "f-pc-1", "bogus")
    L.set_tag(mp, "f-pc-1", "unhandled")
    assert "去掉了" in L.remove_tag(mp, "f-pc-1")


def test_todos_carry_his_words_and_when(mp):
    assert "t-1" in L.add_todo(mp, "下一轮单独改切法", "记成下一轮直接做", "next", at=T1)
    assert "t-2" in L.add_todo(mp, "派发口径那题等改切法后再问", "先放着", "after 改切法那一轮做完", at=T2)
    assert "已经有这一条待办(t-1)" in L.add_todo(mp, "下一轮单独改切法", "记成下一轮直接做", "next")
    for bad in ("tomorrow", "round 12-11", "after "):
        with pytest.raises(L.LedgerError, match="什么时候做"):
            L.add_todo(mp, "x", "y", bad)
    L.remove_todo(mp, "t-1")
    assert [t["id"] for t in _sess(mp)["user"]["todos"]] == ["t-2"]
    with pytest.raises(L.LedgerError, match="没有待办 t-9"):
        L.remove_todo(mp, "t-9")


def test_condition_is_one_current_value_merged_by_field(mp):
    L.set_condition(mp, "bo.no_dump", from_ids=["f-pc-9"], why="照派发第 1 种挡",
                    reads=[{"feature": "派发", "item": "有一种就算 1", "use": "block"}], features=FEATURES)
    L.set_condition(mp, "bo.no_dump", threshold={"value": "0.7", "by": ["s-pc-4"]})
    c = _sess(mp)["by_session"]["conditions"]["bo.no_dump"]
    assert {k: v for k, v in c.items() if k != "at"} == {
        "from": ["f-pc-9"], "reads": [{"feature": "w-pc-40", "item": "有一种就算 1", "use": "block",
                                       "mark": c["reads"][0]["mark"]}],
        "threshold": {"value": "0.7", "by": ["s-pc-4"]}, "why": "照派发第 1 种挡"}
    assert "已经是这样" in L.set_condition(mp, "bo.no_dump", why="照派发第 1 种挡")
    with pytest.raises(L.LedgerError, match="没有「有一种就算 9」"):
        L.set_condition(mp, "bo.x", reads=[{"feature": "派发", "item": "有一种就算 9", "use": "block"}],
                        features=FEATURES)
    with pytest.raises(L.LedgerError, match="不能是 none"):
        L.set_condition(mp, "none", why="x")
    L.set_condition(mp, "bo.no_dump", why="只留理由", replace=True)
    assert set(_sess(mp)["by_session"]["conditions"]["bo.no_dump"]) == {"why", "at"}
    L.remove_condition(mp, "bo.no_dump")
    assert set(_sess(mp)["by_session"]) == {"removed"}


def test_removal_leaves_only_the_moment_until_the_next_round(mp):
    """拿掉条件、读法只留下什么时候拿掉的;同一处又记上时去掉;定格新一轮时清掉,别的不动。"""
    rec = {"f-pc-9": {"note": "放量不够"}}
    L.set_condition(mp, "bo.kept", why="x")
    L.set_condition(mp, "bo.a", why="x")
    L.set_reading(mp, "f-pc-9", 1, "看前五天", records=rec)
    L.remove_condition(mp, "bo.a")
    L.remove_reading(mp, "f-pc-9/1")
    gone = L.load(mp).by_session["removed"]
    assert set(gone) == {"bo.a", "f-pc-9/1"} and all(L._AT.fullmatch(at) for at in gone.values())
    L.set_condition(mp, "bo.a", why="又加回来")
    L.set_reading(mp, "f-pc-9", 1, "看前三天", records=rec)
    assert not L.load(mp).by_session.get("removed")
    L.remove_condition(mp, "bo.a")
    before = mp.read_bytes()
    L.write_snapshot(mp, {"seen": {"pc": 8}, "samples": []})                  # 补写这一轮的快照:留着
    assert set(L.load(mp).by_session["removed"]) == {"bo.a"}
    L.write_snapshot(mp, {"seen": {"pc": 9}, "samples": []}, new_round=True)
    mine = L.load(mp).by_session
    assert "removed" not in mine and set(mine["conditions"]) == {"bo.kept"} and set(mine["readings"]) == {"f-pc-9/1"}
    assert L._outside_snapshot(before) == L._outside_snapshot(mp.read_bytes())
    assert L.shape_problems({"format": 2, "by_session": {"removed": {"bo.a": "昨天"}}})
    assert L.shape_problems({"format": 2, "by_session": {"removed": ["bo.a"]}})


def test_rename_replaces_old_names_in_place(mp):
    L.set_condition(mp, "old.calm", segment=["old"], why="x")
    L.say(mp, ["segment f-pc-2"], "old", "我点的是这一段", at=T1)
    L.say(mp, ["cut AAA old 2025-05-08"], "2025-05-06~2025-05-09", "从 5 月 6 号到 9 号", at=T1)
    msg = L.rename_node(mp, "old", "new")
    s = _sess(mp)
    assert list(s["by_session"]["conditions"]) == ["new.calm"] and s["by_session"]["conditions"]["new.calm"]["segment"] == ["new"]
    assert s["user"]["places"]["segment f-pc-2"]["value"] == "new"
    assert "cut AAA new 2025-05-08" in s["user"]["places"] and "old" not in str(s)
    assert "node 改名 old → new" in msg
    assert "没有引 zzz" in L.rename_node(mp, "zzz", "yyy")


def test_node_names_are_checked_against_the_app(mp):
    """给了 app 模块:条件读的段只能是它现在有的 node(含子结构 node);改名要新名在、旧名不在。拒写时文件不动。"""
    assert set(mapping_mod._dag_index(mapping_mod._spec(bo_only))) == {"bo", "pk"}
    L.set_condition(mp, "bo.kept", segment=["bo", "pk"], why="x", mod=bo_only)
    L.set_condition(mp, "old.calm", segment=["old"], why="x")
    data = mp.read_bytes()
    with pytest.raises(L.LedgerError, match="没有这几个 node: gone, zzz$"):
        L.set_condition(mp, "bo.kept", segment=["bo", "zzz", "gone"], why="x", mod=bo_only)
    with pytest.raises(L.LedgerError, match="没有新名 zzz"):
        L.rename_node(mp, "old", "zzz", mod=bo_only)
    with pytest.raises(L.LedgerError, match="还有旧名 bo"):
        L.rename_node(mp, "bo", "pk", mod=bo_only)
    assert mp.read_bytes() == data
    L.rename_node(mp, "old", "bo", mod=bo_only)
    assert "old" not in str(_sess(mp))


# ───────────────────────── 旧格式照读 ─────────────────────────

def test_legacy_ledger_is_read_as_current_values_without_touching_the_file(old):
    sha = _sha(old)
    led = L.load(old)
    assert _sha(old) == sha and led.legacy
    s = led.session
    assert s["format"] == 2 and s["snapshot"]["seen"] == {"pc": 12}
    assert s["by_session"]["tags"] == {"f-pc-1": "unhandled", "f-pc-3": "unhandled"}
    assert s["user"]["places"]["days f-pc-2 2025-05-08"] == {"value": "cleared", "quote": "这两天「不算」放量不够」「后面能盖过前面",
                                                            "at": "2026-11-17"}
    assert L.user_verdicts(L.now(s)) == {"f-pc-2": {"upheld": [], "cleared": ["2025-05-08", "2025-05-09"]}}
    assert list(s["by_session"]["conditions"]) == ["bo.calm"]                 # from_definition 那一行;declined、pending 不是
    todo, = s["user"]["todos"]
    assert todo["quote"].startswith("「上方有前高」针对的是阶跃") and todo["when"] == "next"
    conv = led.conversion
    texts = [x["text"] for x in conv.to_migrate]
    assert any("两轮之间用户定" in t for t in texts) and any("出局核对：用户定为 setback" in t for t in texts)
    assert all(x.to for x in conv.sentences)
    # 状态的两样只看他说的
    assert L.status_inputs(_sess(old)) == ({"f-pc-1": "unhandled", "f-pc-3": "unhandled"},
                                           {"f-pc-2": {"upheld": [], "cleared": ["2025-05-08", "2025-05-09"]}})


def test_legacy_ledger_is_never_written_in_the_new_format(old):
    data = old.read_bytes()
    for call in (lambda: L.say(old, ["counts f-pc-1"], "no", "x"), lambda: L.add_todo(old, "x", "y", "next"),
                 lambda: L.judge(old, "f-pc-1", ["2025-01-02"], "upheld"), lambda: L.set_tag(old, "f-pc-1", "hindsight"),
                 lambda: L.set_condition(old, "bo.x", why="y")):
        with pytest.raises(L.LedgerError, match="旧格式"):
            call()
        assert old.read_bytes() == data
    # 定格只换快照那一块,不转格式
    L.write_snapshot(old, {"seen": {"pc": 20}, "samples": ["s-pc-1"], "at": "2026-12-14"})
    after = old.read_text(encoding="utf-8")
    assert "format" not in _sess(old) and _sess(old)["conditions"] == yaml.safe_load(LEGACY)["session"]["conditions"]
    assert after.split("  snapshot:")[0] == LEGACY.split("  snapshot:")[0]
    # 迁移在副本上整段换成新格式要明说
    with pytest.raises(L.LedgerError, match="旧格式"):
        L.write_session(old, L.load(old).session)
    conv = L.load(old).session                      # 转出的新形状原样写得进(当时没存原话的值原话为空)
    L.write_session(old, conv, replace_legacy=True)
    assert _sess(old)["format"] == 2 and not L.load(old).legacy and L.load(old).session == conv


def test_legacy_snapshot_writer_refuses_a_new_format_file(mp):
    from path2_web.annotation import ledger_legacy as G
    L.say(mp, ["counts f-pc-1"], "no", "不作数", at=T1)
    data = mp.read_bytes()
    with pytest.raises(G.LedgerError, match="新格式"):
        G.write_snapshot(mp, {"seen": {"pc": 3}, "samples": [], "at": "2026-12-14"})
    assert mp.read_bytes() == data


# ───────────────────────── 事务 ─────────────────────────

def test_bytes_outside_the_session_never_change(tmp_path):
    p = tmp_path / "m.yaml"
    head = HEAD + "# 末尾的注释\nextra:   {a: 1}   # 行尾注释\n"
    p.write_text(head.rstrip("\n"), encoding="utf-8")                   # 末尾缺换行:补一个
    L.say(p, ["counts f-pc-1"], "no", "不作数", at=T1)
    L.add_todo(p, "x", "y", "next", at=T1)
    L.write_snapshot(p, {"seen": {"pc": 3}, "samples": [], "at": "2026-12-14"})
    text = p.read_text(encoding="utf-8")
    assert text.startswith(head) and list(yaml.safe_load(text))[-1] == "session"
    assert _sess(p)["snapshot"] == {"seen": {"pc": 3}, "samples": [], "at": "2026-12-14"}


def test_failed_check_after_writing_leaves_the_file_untouched(mp, monkeypatch):
    L.say(mp, ["counts f-pc-1"], "no", "不作数", at=T1)
    data = mp.read_bytes()
    real = L._render
    monkeypatch.setattr(L, "_render", lambda s: real(s).replace("不作数", "改坏了"))
    with pytest.raises(L.LedgerError, match="写后校验没过.*读出来和要写的不一样"):
        L.say(mp, ["counts f-pc-2"], "no", "不作数", at=T2)
    assert mp.read_bytes() == data
    _no_tmp_left(mp)


def test_failure_before_the_replace_leaves_the_file_untouched(mp, monkeypatch):
    L.say(mp, ["counts f-pc-1"], "no", "不作数", at=T1)
    data = mp.read_bytes()

    def boom(*_a, **_k):
        raise OSError("磁盘满了")
    monkeypatch.setattr("path2_web.annotation.ledger_legacy.os.replace", boom)
    with pytest.raises(OSError, match="磁盘满了"):
        L.say(mp, ["counts f-pc-2"], "no", "不作数", at=T2)
    assert mp.read_bytes() == data
    _no_tmp_left(mp)


def test_session_with_a_comment_or_not_last_is_refused(mp):
    L.say(mp, ["counts f-pc-1"], "no", "不作数", at=T1)
    text = mp.read_text(encoding="utf-8")
    mp.write_text(text.replace("  user:", "  # 手加的注释\n  user:"), encoding="utf-8")
    with pytest.raises(L.LedgerError, match="注释"):
        L.say(mp, ["counts f-pc-2"], "no", "x")
    mp.write_text(text.replace("  user:", "  user:   # 行尾注释"), encoding="utf-8")
    with pytest.raises(L.LedgerError, match="注释"):
        L.say(mp, ["counts f-pc-2"], "no", "x")
    mp.write_text(text, encoding="utf-8")
    L.say(mp, ["counts f-pc-2"], "no", "第 3 句 #2 不作数")           # 原话里的 # 不是注释
    L.say(mp, ["counts f-pc-3"], "no", "x")
    mp.write_text(text + "late: 1\n", encoding="utf-8")
    with pytest.raises(L.LedgerError, match="最后一个顶层键"):
        L.say(mp, ["counts f-pc-2"], "no", "x")
    assert L.snapshot_problem(mp) is not None


# ───────────────────────── 形状 ─────────────────────────

def test_mapping_reads_the_new_format_and_reports_bad_shapes(tmp_path):
    d = tmp_path / "app"
    d.mkdir()
    p = d / "mapping.yaml"
    p.write_text("pattern: p\nreference: bo\nfeatures: {}\n", encoding="utf-8")
    mod = type("M", (), {"__file__": str(d / "dag_spec.py"), "__name__": "x.app.dag_spec",
                         "PATTERN_DAG": bo_only.PATTERN_DAG})
    L.say(p, ["days f-pc-1 2025-01-02"], "upheld", "这天还算", evidence=_ev("这天还算", "days f-pc-1 2025-01-02"), at=T1,
          mod=mod)
    L.set_tag(p, "f-pc-1", "unhandled", mod=mod)
    m = mapping_mod._read_one("app", mod)
    assert m["session_problem"] is None and m["session"]["format"] == 2
    assert L.status_inputs(m["session"]) == ({"f-pc-1": "unhandled"}, {"f-pc-1": {"upheld": ["2025-01-02"],
                                                                                    "cleared": []}})
    for bad, word in (({"format": 3}, "只认 2"), ({"format": 2, "by_session": {"tags": {"f-pc-1": "bogus"}}}, "tags"),
                      ({"format": 2, "user": {"places": {"days f-pc-1 2025-01-02": {"value": "upheld"}}}}, "quote"),
                      ({"format": 2, "by_session": {"days": {"f-pc-1": {"2025-01-02": {"value": "upheld", "at": T1}}}},
                        "user": {"places": {"days f-pc-1 2025-01-02": {"value": "cleared", "quote": "x", "at": T1}}}},
                       "既有 skill 判的")):
        b = mapping_mod._session_problem_bi(bad)
        assert b is not None and word in b["zh"], (bad, b)
        assert L.status_inputs(bad) == ({}, {})
        with pytest.raises(L.LedgerError):
            L.read_session(bad)


# ───────────────────────── 命令行外壳 ─────────────────────────

def _cli():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "ledger.py"
    spec = importlib.util.spec_from_file_location("_ars_ledger", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_writes_refuses_and_shows(mp, old, tmp_path, capsys):
    cli = _cli()
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_asked("f-pc-1", "q-pc-1", note="不该买")],
                       now=dt.datetime(2026, 12, 14, 10, 5, 9, tzinfo=dt.timezone.utc))
    rounds = tmp_path / "rounds"
    (rounds / "p" / "questions").mkdir(parents=True)
    (rounds / "p" / "questions" / "2026-12-14-q-pc-1.json").write_text(
        '{"schema": 1, "id": "q-pc-1", "pattern": "p", "type": "buy", "created": "2026-12-14T10:00:00Z", '
        '"machine": "pc", "rank": 1, "symbol": "AAPL", "date": "2024-03-08", "unannotated": false}', encoding="utf-8")
    base = ["p", "--mapping", str(mp), "--rounds-dir", str(rounds)]
    talk = transcript(tmp_path / "talk.jsonl", [("2026-12-14", "QBTS 05-08、05-09 这两天不算")])
    assert cli.main([*base, "say", "days", "f-pc-2", "2025-05-08", "2025-05-09", "--value", "cleared",
                     "--quote", "这两天不算", "--at", T1], cfg=cfg) == 1      # 规则一:没给依据
    assert "要给依据" in capsys.readouterr().out
    assert cli.main([*base, "say", "days", "f-pc-2", "2025-05-08", "2025-05-09", "--value", "cleared",
                     "--quote", "这两天不算", "--at", T1, "--transcript", str(talk)], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "记下 days f-pc-2 2025-05-08 = cleared" in out and "当场一句话告诉他" in out and "unsay" in out and out.rstrip().endswith(cli.REREAD)
    assert cli.main([*base, "say", "answer", "q-pc-1", "--value", "maybe", "--quote", "x"], cfg=cfg) == 1
    assert capsys.readouterr().out.startswith("没写：该不该买的题只能答")
    assert cli.main([*base, "todo", "add", "--what", "下一轮改切法", "--quote", "记成下一轮直接做", "--when", "next"],
                    cfg=cfg) == 0
    capsys.readouterr()
    assert cli.main([*base, "show"], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "他说的 days f-pc-2 2025-05-08 = cleared(对话里" in out and "待办 t-1(next)" in out
    data = old.read_bytes()
    assert cli.main(["p", "--mapping", str(old), "say", "counts", "f-pc-1", "--value", "no", "--quote", "x"],
                    cfg=cfg) == 1
    assert "旧格式" in capsys.readouterr().out and old.read_bytes() == data


def test_unsay_the_last_place_keeps_the_session_writable(mp):
    """拿掉最后一处、会话段只剩 format 时仍写成块状,下一次照样写得进(票 13 改回时会走到这一步)。"""
    L.say(mp, ["days f-pc-2 2025-05-09"], "cleared", "这天不算", evidence=_ev("这天不算", "days f-pc-2 2025-05-09"), at=T1)
    L.unsay(mp, ["days f-pc-2 2025-05-09"])
    assert "session:\n  format: 2\n" in mp.read_text(encoding="utf-8")
    L.say(mp, ["days f-pc-2 2025-05-09"], "upheld", "这天还算", evidence=_ev("这天还算", "days f-pc-2 2025-05-09"), at=T1)
    assert _sess(mp)["user"]["places"]["days f-pc-2 2025-05-09"]["value"] == "upheld"
