"""积压与去处(path2_web/annotation/backlog.py)、题的结束记录(questions.py「题的结束」),连同交还前的检查的命令
(check.py handback)、题的另两种结束的命令(question_end.py)、定格时写进 round 文件的开轮积压数。

只用合成数据:标注、mapping、轮次目录都在临时目录,假 app 的买点同 test_annotation_revision 的 env(改 env.app.buys
就是「改 app」)。账本是新格式(format 2)。不读行情、不碰真标注与主目录的轮次目录。

钉住的要求(spec §4.2 的拦 / 放例子各一条,外加 §1.5 / D31、§4.5、§4.6):
- 拦:上一轮还摆着的几道题,这一轮不在页面上也没有结束方式(题文件丢了);读不出的题文件也拦;
- 拦:会话照自己的读法改了牵涉一道还没答的题的那条反馈(账本里引它的条件变了);
- 放:他点「先放着」→ 进了待办(带原话、记着题号)就过,题从页面上撤下;对话里替他记的「先放着」同样要待办;
- 放:逐天题那天这一版不再买 → 脚本写结束记录、题从页面上没了、计进「N 天不再买」;带图的读法题、该不该买的题
  同样的情形不结束,只列成「题举的图变了」;逐天题他对那一天说过(页面上或对话里)就算答过;
- 拦:一条还在买的反馈这一轮没改、没题、没待办、没挪出去;五种去处任一种在就过;只做一件事的一轮里不查;
- 连着两轮改了还在买要一道升级题;只做一件事的一轮里没改它的那一轮跳过(不算、不断开);
- 挡掉他正样本的要一道相撞题;
- 开轮:积压数写进 round 文件;只做一件事的一轮里没改的反馈不算进「连着两轮没改好」;一个数连着两轮涨、待办过期
  两轮各记成一条毛病,同一件事没修完不重记;
- 交还那几句里的数:没答几道、做了哪几条待办、会话定的上限;全过时存下交还那几句,已存过的不覆盖。
- 交还时存下改了几处:和 version_diff ① 对同一轮算出的数相等,页头的流程面板读到同一个数;比不出上一版的不存、
  不拦交还。
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import pytest

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import backlog as B
from path2_web.annotation import ledger as L
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA
from path2_web.annotation import round_step, store, tool_bugs
from path2_web.annotation import version_diff as VD
from tests.path2_web.draft_helpers import chat_answer
from tests.path2_web.factcheck_helpers import placed, written
from tests.path2_web.test_annotation_revision import D, _buys, _fb, _sample, _save, env  # noqa: F401  env 是 fixture

P = "p"
UTC = dt.timezone.utc
EARLY = dt.datetime(2026, 1, 5, 9, 0, 0, tzinfo=UTC)
DAY = D[20]                    # 反馈与题的那一天
OLD = {D[18]: [D[20], D[21]]}  # 改之前:一族,买 DAY 与后一天


def _setup(env, buys=None):
    env.write_mapping(session={"format": 2})
    env.app.buys["AAA"] = _buys(buys or OLD)


def _mfile() -> Path:
    return mapping_mod.mapping_path(bo_only)


def _rounds(env) -> Path:
    return env.round("x").parent


def _freeze(env, name: str, only=None) -> tuple[Path, str]:
    """定格一轮。only="freeze":只做一件事的一轮(定格时带 single_task)。"""
    R = env.round(f"p/{name}.json")
    R.parent.mkdir(parents=True, exist_ok=True)
    _rnd, msg = L.freeze_round(P, R, cfg=env.cfg, registry=env.registry,
                               single_task="cut" if only == "freeze" else None)
    return R, msg


def _done(R: Path) -> None:
    """旧流程认「这一轮走完」靠同名报告(定格时 start_round 的拦截):多轮的场景造出它。"""
    R.with_name(R.stem + ".report.md").write_text("报告\n", encoding="utf-8")


def _place(env, now=EARLY, **q) -> dict:
    return placed(_rounds(env), P, q, machine="pc", now=now)


def _reading_q(**extra) -> dict:
    return {"type": "reading", "topic": "你说的「支撑不稳」", "text": "按哪段看?", "options": ["按阶跃", "按平台"],
            "recommendation": "a", **extra}


def _check(env, R, **kw) -> B.Outcome:
    return B.check(P, R, cfg=env.cfg, registry=env.registry, **kw)


def _cond(fid="f-pc-1", where="bo.vol", why="照他的读法") -> str:
    return L.set_condition(_mfile(), where, from_ids=[fid], why=why)


def _has(items, *words) -> bool:
    return any(all(w in x for w in words) for x in items)


def _day_q(date: str, fid: str = "f-pc-1") -> dict:
    """一道逐天题(问 fid 那条反馈 date 这天还带不带毛病)的字段,交给 _place 或 Q.place。"""
    return {"type": Q.DAY, "rank": 5, "symbol": "AAA", "date": date, "feedback": fid, "marked": [DAY, DAY],
            "lines": [{"body": "放量不够", "nodes": ["bo"]}]}


# ───────────────────────── 题的结束记录 ─────────────────────────
def test_end_record_hides_the_question(tmp_path):
    """写了结束记录的题不再算还摆着(挪进 ended);同一题不能再结束;不是逐天题的(读法题、该不该买的题)不能写「这一版
    不再买」;接替题要先摆好;结束记录写坏了、对的题不在、文件名里的机器名与内容对不上,都报进读不出。"""
    buy = placed(tmp_path, P, {"symbol": "AAA", "date": DAY, "unannotated": False}, machine="pc")
    b = placed(tmp_path, P, _reading_q(symbol="AAA", date=DAY), machine="pc")
    a = placed(tmp_path, P, _day_q(DAY), machine="pc")
    gone = {"symbol": "AAA", "date": DAY, "round": "2026-12-14-1"}
    for q in (buy, b):
        with pytest.raises(Q.Refused, match="不是问某一天的题"):
            Q.end_question(tmp_path, P, q["id"], Q.UNBOUGHT, gone, machine="pc")
    with pytest.raises(Q.Refused, match="不在这个 pattern 还摆着的题里"):
        Q.end_question(tmp_path, P, b["id"], Q.REPLACED, {"by": "q-pc-9"}, machine="pc")
    Q.end_question(tmp_path, P, a["id"], Q.UNBOUGHT, {"symbol": "AAA", "date": DAY, "round": "2026-12-14-1"},
                   machine="pc")
    r = Q.read(tmp_path, P)
    assert [q["id"] for q in r.questions] == [buy["id"], b["id"]]
    assert [(q["id"], e["kind"]) for q, e in r.ended] == [(a["id"], "unbought")]
    with pytest.raises(Q.Refused, match="已经结束过"):
        Q.end_question(tmp_path, P, a["id"], Q.REPLACED, {"by": b["id"]}, machine="pc")
    folder = Q.question_dir(tmp_path, P)
    (folder / "2026-12-14-q-pc-7.pc.end.json").write_text(json.dumps(
        {"schema": 1, "question": "q-pc-7", "pattern": P, "kind": "replaced", "at": "2026-12-14T10:00:00Z",
         "machine": "pc", "by": b["id"]}), encoding="utf-8")
    (folder / "2026-12-14-q-pc-8.pc.end.json").write_text("{", encoding="utf-8")
    (folder / f"2026-12-14-{b['id']}.upc.end.json").write_text(json.dumps(
        {"schema": 1, "question": b["id"], "pattern": P, "kind": "replaced", "at": "2026-12-14T10:00:00Z",
         "machine": "pc", "by": a["id"]}), encoding="utf-8")
    probs = Q.read(tmp_path, P).problems
    assert _has(probs, f"{b['id']}.upc.end.json", "机器名")
    assert _has(probs, "q-pc-7.pc.end.json", "读不出或不在") and _has(probs, "q-pc-8.pc.end.json", "读不出")



def test_replaced_needs_a_newer_question_about_the_same_thing(tmp_path):
    """换图的接替题要问同一件事:题型一样、比它晚摆;没分条的读法题「关于哪件事」一字不差,该不该买的题同一只股票、同一个
    毛病。随手拿一道别的题接替(等于会话自己关题)不写。"""
    def at(k):
        return EARLY + dt.timedelta(minutes=k)
    earlier = placed(tmp_path, P, _reading_q(symbol="AAA", date=D[19]), machine="pc", now=at(0))
    old = placed(tmp_path, P, _reading_q(symbol="AAA", date=DAY), machine="pc", now=at(1))
    other = placed(tmp_path, P, _reading_q(topic="别的事", symbol="AAA", date=DAY), machine="pc", now=at(2))
    buy = placed(tmp_path, P, {"symbol": "AAA", "date": DAY, "unannotated": False}, machine="pc", now=at(3))
    for by, words in ((earlier, "比它摆得早"), (other, "同一件事"), (buy, "题型要一样")):
        with pytest.raises(Q.Refused, match=words):
            Q.end_question(tmp_path, P, old["id"], Q.REPLACED, {"by": by["id"]}, machine="pc")
    new = placed(tmp_path, P, _reading_q(symbol="AAA", date=D[21]), machine="pc", now=at(4))
    Q.end_question(tmp_path, P, old["id"], Q.REPLACED, {"by": new["id"]}, machine="pc")
    elsewhere = placed(tmp_path, P, {"symbol": "BBB", "date": DAY, "unannotated": False}, machine="pc", now=at(5))
    with pytest.raises(Q.Refused, match="同一只股票"):
        Q.end_question(tmp_path, P, buy["id"], Q.REPLACED, {"by": elsewhere["id"]}, machine="pc")
    moved = placed(tmp_path, P, {"symbol": "AAA", "date": D[21], "unannotated": False}, machine="pc", now=at(6))
    Q.end_question(tmp_path, P, buy["id"], Q.REPLACED, {"by": moved["id"]}, machine="pc")
    assert [q["id"] for q, _e in Q.read(tmp_path, P).ended] == [old["id"], buy["id"]]


def test_a_rewritten_question_replaces_the_old_one_when_it_quotes_the_same_words(env):
    """题面写着「还在买」、这一版已经不买:新题引同一条反馈的同一句原话,关于哪件事、拿来比的都改写了也接替得上;引别的
    反馈、同一条反馈里的别的话、漏了要他判的一条的,接替不上。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="先涨后跌，能量变弱。才经历大阴线"), _fb("f-pc-2", "AAA", D[21], note="放量不够"))
    said = {"ref": "f-pc-1", "quote": "先涨后跌"}

    def put(k, *rows, topic="你标的「先涨后跌」"):
        return _place(env, now=EARLY + dt.timedelta(minutes=k), **_items_q(env, *rows, topic=topic))

    def swap(old, by):
        return B.replace(_rounds(env), P, old["id"], by["id"], machine="pc")
    old = put(0, said, topic="你标的「先涨后跌」改过 app 还在买")
    two = put(1, said, {"ref": "f-pc-2"}, topic="你标的「先涨后跌」和另一处")
    for by in (put(2, {"ref": "f-pc-2"}), put(3, {"ref": "f-pc-1", "quote": "才经历大阴线"})):
        with pytest.raises(Q.Refused, match="问的要是同一件事"):
            swap(old, by)
    new = put(4, said, {"ref": "f-pc-2", "role": "compare"})
    with pytest.raises(Q.Refused, match="问的要是同一件事"):
        swap(two, new)
    assert swap(old, new)["by"] == new["id"]
    assert old["id"] not in [q["id"] for q in Q.read(_rounds(env), P).questions]
    # 引的是整条(没写 quote):一条里写着两个毛病,靠「关于哪件事」里引的字认;没引字的认不出,接替不上
    first = put(5, {"ref": "f-pc-1"}, topic="你标的「先涨后跌」改过 app 还在买")
    vague = put(6, {"ref": "f-pc-1"}, topic="这一处改过 app 还在买")
    second = put(7, {"ref": "f-pc-1"}, topic="你标的「才经历大阴线」")
    same = put(8, {"ref": "f-pc-1"}, topic="你标的「先涨后跌」")
    for q, by in ((first, second), (vague, same)):
        with pytest.raises(Q.Refused, match="问的要是同一件事"):
            swap(q, by)
    assert swap(first, same)["by"] == same["id"]


def test_replacing_an_unanswered_question_does_not_let_the_change_through(env, monkeypatch):
    """题摆着没答就拿掉它问的那一条,再照这一版另摆一道接替它 → 仍拦(他还没答);先拿掉、再出题、再换图 → 放,而且
    记完账才摆的题不再叫换图(换一道又列一道,没有尽头)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="涨幅过大"))
    _cond(where="bo.a")
    _cond(where="bo.b")
    now = dt.datetime.now(UTC)

    def remove(where, minutes):
        monkeypatch.setattr(L, "_now", lambda: (now + dt.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        L.remove_condition(_mfile(), where)

    def put(minutes):
        return _place(env, now=now + dt.timedelta(minutes=minutes), **_items_q(env, {"ref": "f-pc-1", "quote": "涨幅过大"}))
    R, _msg = _freeze(env, "2026-12-14-1")
    remove("bo.a", 1)
    env.app.buys["AAA"] = _buys({D[18]: [D[21]]})
    first, second = put(2), put(3)
    B.replace(_rounds(env), P, first["id"], second["id"], machine="pc")
    out = _check(env, R)
    assert not _has(out.problems, "这一轮不改") and not _has(out.todo, "举的图")
    remove("bo.b", 4)
    third = put(5)
    B.replace(_rounds(env), P, second["id"], third["id"], machine="pc")
    held = [x for x in _check(env, R).problems if "这一轮不改" in x]
    assert len(held) == 1 and third["id"] in held[0] and "bo.b" in held[0] and "bo.a" not in held[0]

# ───────────────────────── 交还前的检查 ─────────────────────────
def test_lost_questions_from_the_opening_are_stopped(env):
    """开轮时还摆着的题,交还时既不在页面上也没有结束方式 → 拦(第 2 轮报告末 4 道方向题那种丢法);读不出的题文件
    也拦。"""
    _setup(env)
    qs = [_place(env, **_reading_q(topic=f"方向题 {k}")) for k in range(4)]
    R, _msg = _freeze(env, "2026-12-14-1")
    assert [x[0] for x in json.loads(R.read_text(encoding="utf-8"))["backlog"]["open_questions"]] == \
        [q["id"] for q in qs]
    folder = Q.question_dir(_rounds(env), P)
    for q in qs[2:]:
        next(folder.glob(f"*-{q['id']}.json")).unlink()
    next(folder.glob(f"*-{qs[1]['id']}.json")).write_text("{", encoding="utf-8")
    out = _check(env, R)
    assert _has(out.problems, qs[2]["id"], "既不在页面上、也没有结束方式")
    assert _has(out.problems, qs[3]["id"], "既不在页面上、也没有结束方式")
    assert _has(out.problems, "读不出的文件", qs[1]["id"])
    assert not _has(out.problems, qs[0]["id"])


@pytest.mark.parametrize("qtype", ["reading", "orphan"])
def test_changing_the_place_of_an_unanswered_question_is_stopped(env, qtype):
    """会话照自己的读法改了「支撑不稳」(账本里引它的条件这一轮变了),那道题还挂着没答 → 拦;他答了就过。读法题与
    orphan 这类结果题一样拦(只有逐天题不拦)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="支撑不稳"))
    q = _place(env, **_reading_q(type=qtype, symbol="AAA", date=DAY))
    R, _msg = _freeze(env, "2026-12-14-1")
    _cond()
    out = _check(env, R)
    assert _has(out.problems, q["id"], "f-pc-1", "bo.vol", "这一轮不改")
    store.append_batch(env.cfg, [{"kind": "reply", "id": "r-pc-1", "base": None,
                                  "value": {"id": "r-pc-1", "pattern": P, "question": q["id"], "value": "choice",
                                            "option": "a"}}])
    assert not _has(_check(env, R).problems, "这一轮不改")


@pytest.mark.parametrize("what", ["condition", "reading"])
def test_a_question_about_what_a_removal_did_is_not_held(env, monkeypatch, what):
    """照他的话先拿掉一条条件(或读法),再就后果出题问他 → 放;题摆着没答又拿掉一条 → 拦;账本没记下什么时候拿掉的
    (手改的、旧账本)当作在那之后 → 拦。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="涨幅过大"))
    names = ("bo.wait", "bo.other") if what == "condition" else ("f-pc-1/1",)
    for k in names:
        _cond(where=k) if what == "condition" else L.set_reading(_mfile(), "f-pc-1", 1, "先站几天",
                                                                 records={"f-pc-1": {"note": "涨幅过大"}})
    R, _msg = _freeze(env, "2026-12-14-1")
    remove = L.remove_condition if what == "condition" else L.remove_reading
    now = dt.datetime.now(UTC)
    monkeypatch.setattr(L, "_now", lambda: (now - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    remove(_mfile(), names[0])
    q = _place(env, now=now, **_reading_q(type="escalation", symbol="AAA", date=DAY))
    assert not _has(_check(env, R).problems, "这一轮不改")
    kept = _mfile().read_text(encoding="utf-8")
    if what == "condition":
        monkeypatch.setattr(L, "_now", lambda: (now + dt.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        remove(_mfile(), names[1])
        held = [x for x in _check(env, R).problems if "这一轮不改" in x]
        assert len(held) == 1 and q["id"] in held[0] and "bo.other" in held[0] and "bo.wait" not in held[0]
    text = "\n".join(x for x in kept.split("\n") if "removed" not in x)
    assert text != kept
    _mfile().write_text(text, encoding="utf-8")
    assert _has(_check(env, R).problems, q["id"], names[0], "这一轮不改")


def _items_q(env, *rows, **extra) -> dict:
    """一道分了条的题(照现在的标注备齐)的字段。"""
    from path2_web.annotation import question_refs as QR
    items, words = QR.build(list(rows), P, store.record_history(env.cfg))
    text = "{asked} 和 {compare} 差在哪?" if any(x["role"] == "compare" for x in items) else "{asked} 差在哪?"
    return _reading_q(items=items, symbol=items[0]["symbol"], date=items[0]["start"], text=text, app="{asked} 在买",
                      **({"words": words} if words else {}), **extra)


def _edit(env, oid: str, *, now=None, **changes) -> None:
    """他在页面上改一条反馈(delete=True 是删掉);now 是什么时候改的,缺省此刻。"""
    fb = next({**f, "symbol": c["symbol"]} for c in store.read_annotations(env.cfg)["state"]["charts"] for f in c["feedback"] if f["id"] == oid)
    store.append_batch(env.cfg, [{"kind": "feedback", "id": oid, "base": store.read_annotations(env.cfg)["revs"]["feedback"][oid],
                                  "value": None if changes.get("delete") else {**fb, **changes}}], now=now)


def test_a_split_question_is_about_what_it_refers_to_not_its_chart(env):
    """分了条的题牵涉的是它引的那几条,不只看贴着的那张图:两条都拦着不改;拿来比的那条、同一张图上没引的那条不算牵涉。"""
    _setup(env)
    other = {"note": "别的毛病"}
    _save(env, _fb("f-pc-1", "AAA", DAY, **other), _fb("f-pc-2", "AAA", D[21], **other), _fb("f-pc-3", "AAA", DAY, note="另一句"),
          _fb("f-pc-4", "AAA", D[21], note="拿来比的"))
    q = _place(env, **_items_q(env, {"ref": "f-pc-1"}, {"ref": "f-pc-2"}, {"ref": "f-pc-4", "role": "compare"}))
    R, _msg = _freeze(env, "2026-12-14-1")
    for n in (2, 3, 4):
        _cond(f"f-pc-{n}", where=f"bo.w{n}")
    out = _check(env, R)
    held = [x for x in out.problems if "这一轮不改" in x]
    assert len(held) == 1 and q["id"] in held[0] and "f-pc-2" in held[0]
    assert out.numbers["waiting_feedback"] == ["f-pc-1", "f-pc-2"]


def test_outdated_item_lets_the_new_words_through(env):
    """题引的两条里他改了一条(开轮之前):那条的新话这一轮改得动,不被这道题拦着,也不能拿这道题当去处;没改的那条照拦。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY), _fb("f-pc-2", "AAA", D[21]))
    q = _place(env, now=dt.datetime.now(UTC), **_items_q(env, {"ref": "f-pc-1"}, {"ref": "f-pc-2"}))
    _edit(env, "f-pc-1", note="平台超涨")
    R, _msg = _freeze(env, "2026-12-14-1")
    out = _check(env, R)
    assert _has(out.problems, "f-pc-1", "orphan") and not _has(out.problems, "f-pc-2", "orphan")
    _cond("f-pc-1")
    _cond("f-pc-2", where="bo.w2")
    out = _check(env, R)
    assert not _has(out.problems, "f-pc-1") and _has(out.problems, q["id"], "f-pc-2", "这一轮不改")


def test_a_question_whose_items_all_changed_is_closed_at_freeze(env):
    """要他判的几条他全改了:定格时写 outdated 结束记录、报给会话、不算进没答的;新话这一轮改得动。定格之后才改的归下一轮:
    这一轮照旧拦着,下一次定格才结束;交还那几句数没答的题时不算它(页面上已收走)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY), _fb("f-pc-2", "AAA", D[21]))
    a = _place(env, now=dt.datetime.now(UTC), **_items_q(env, {"ref": "f-pc-1"}))
    b = _place(env, now=dt.datetime.now(UTC), **_items_q(env, {"ref": "f-pc-2"}, topic="另一件"))
    _edit(env, "f-pc-1", note="平台超涨")
    R, msg = _freeze(env, "2026-12-14-1")
    r = Q.read(_rounds(env), P)
    assert [q["id"] for q in r.questions] == [b["id"]]
    assert [(q["id"], e["kind"], e["refs"], e["round"]) for q, e in r.ended] == [(a["id"], "outdated", ["f-pc-1"], R.stem)]
    bl = json.loads(R.read_text(encoding="utf-8"))["backlog"]
    assert [x[0] for x in bl["open_questions"]] == [b["id"]] and [x[0] for x in bl["outdated"]] == [a["id"]]
    assert bl["counts"]["open_questions"] == 1 and f"  - {a['id']}" in msg and "→" in msg and "平台超涨" in msg
    _cond("f-pc-1")
    assert not _has(_check(env, R).problems, a["id"])
    _edit(env, "f-pc-2", now=dt.datetime(2099, 1, 1, tzinfo=UTC), note="平台超涨")
    _cond("f-pc-2", where="bo.w2")
    out = _check(env, R)
    assert _has(out.problems, b["id"], "f-pc-2", "这一轮不改") and out.numbers["unanswered"] == 0


def test_both_sides_of_a_contradiction_are_what_the_question_is_about(env):
    """他两处说法对不上的题:两边的反馈都算有去处、都不许这一轮改;一边他全改掉了,定格时结束,记的是题问到的两边。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="已经派发"), _fb("f-pc-2", "AAA", D[21], note="还不算派发"))
    q = _place(env, now=dt.datetime.now(UTC), **_items_q(env, {"ref": "f-pc-1"}, {"ref": "f-pc-2", "role": "against"}))
    R, _msg = _freeze(env, "2026-12-14-1")
    assert not _has(_check(env, R).problems, "orphan")
    _cond("f-pc-2")
    assert _has(_check(env, R).problems, q["id"], "f-pc-2", "这一轮不改")
    _done(R)
    _edit(env, "f-pc-2", note="平台超涨")
    R2, _msg = _freeze(env, "2026-12-14-2")
    assert [(x["id"], e["kind"], e["refs"]) for x, e in Q.read(_rounds(env), P).ended] == [(q["id"], "outdated", ["f-pc-1", "f-pc-2"])]


def test_collision_question_may_quote_the_sample_as_an_example(env):
    """挡掉他的正样本时要的相撞题:样本写成拿来比的(反馈才是要他判的)也算引着它。"""
    _setup(env, {D[18]: [D[20], D[21]], D[60]: [D[60]]})
    _save(env, _fb("f-pc-1", "AAA", DAY), _sample("s-pc-1", "AAA", D[60]))
    R, _msg = _freeze(env, "2026-12-14-1")
    env.app.buys["AAA"] = _buys(OLD)
    assert _has(_check(env, R).problems, "collision", D[60])
    _place(env, now=dt.datetime.now(UTC), **{**_items_q(env, {"ref": "f-pc-1"}, {"ref": "s-pc-1", "role": "compare"}), "type": "collision"})
    assert not _has(_check(env, R).problems, "collision")


def test_every_item_is_watched_for_a_chart_that_changed(env):
    """题举的图变了:分了条的逐条看,不只看第一条。"""
    _setup(env)
    env.app.buys["BBB"] = _buys(OLD)
    _save(env, _fb("f-pc-1", "AAA", DAY), _fb("f-pc-2", "BBB", D[21]))
    q = _place(env, **_items_q(env, {"ref": "f-pc-1"}, {"ref": "f-pc-2"}))
    R, _msg = _freeze(env, "2026-12-14-1")
    env.app.buys["BBB"] = _buys({D[18]: [D[20]]})
    assert _has(_check(env, R).todo, q["id"], f"BBB {D[21]} 改之前买、现在不买", "照这一版改写")


def test_the_day_a_question_opens_on_is_watched_too(env):
    """引的那一段里别的日子还在买,题贴着的那天这一版不买了:也列(LUMN 2024-08-13 那种)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, end=D[21], target="range"))
    q = _place(env, **_items_q(env, {"ref": "f-pc-1"}))
    R, _msg = _freeze(env, "2026-12-14-1")
    assert not _has(_check(env, R).todo, q["id"], "举的图")
    env.app.buys["AAA"] = _buys({D[18]: [D[21]]})
    assert _has(_check(env, R).todo, q["id"], f"AAA {DAY} 改之前买、现在不买")


@pytest.mark.parametrize("says", [{"topic": "你标的「放量」改过 app 还在买"}, {"app": "{asked} 这一版又买了"}])
def test_a_question_still_saying_it_buys_is_named_when_the_next_round_opens(env, says):
    """上一轮改了 app、题面没跟着换:下一轮定格时点名;题面没写还在买的、真的还在买的不点;只做一件事的一轮不催。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY), _fb("f-pc-2", "AAA", D[21]))
    q = _place(env, **{**_items_q(env, {"ref": "f-pc-1"}), "app": "没有哪条看这个", **says})
    for app in ("{asked} 不买，别的都买", "{asked} 上一版还在买，这一版已经不买了"):
        _place(env, **{**_items_q(env, {"ref": "f-pc-1"}), "topic": "你标的「放量」", "app": app})
    _place(env, **{**_items_q(env, {"ref": "f-pc-2"}), "app": "没有哪条看这个", **says})
    env.app.buys["AAA"] = _buys({D[18]: [D[21]]})
    R, msg = _freeze(env, "2026-12-14-1")
    bl = json.loads(R.read_text(encoding="utf-8"))["backlog"]
    assert [(x[0], x[2]) for x in bl["stale"]] == [(q["id"], f"AAA {DAY}")]
    assert f"{q['id']}（" in msg and "这一版其实已经不买的题" in msg
    assert not _has(B.opening_lines({**bl, "single_task": "cut"}, []), "其实已经不买")


def test_a_day_question_is_closed_and_the_day_is_judged_again(env):
    """逐天题问的那条反馈他改了:定格时结束,那天重新算没判过的。"""
    from path2_web.annotation import skill_days
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="放量不够", reference={"node": "bo", "spans": [[D[18], D[18]]]}))
    q = _place(env, now=dt.datetime.now(UTC), **{**_day_q(D[21]), "lines": [{"body": "放量不够"}]})
    R, _msg = _freeze(env, "2026-12-14-1")
    assert skill_days.to_judge(B.gather(P, R, cfg=env.cfg, registry=env.registry)) == {}
    _done(R)
    _edit(env, "f-pc-1", note="平台超涨")
    R2, _msg = _freeze(env, "2026-12-14-2")
    assert [(x["id"], e["kind"]) for x, e in Q.read(_rounds(env), P).ended] == [(q["id"], "outdated")]
    assert skill_days.to_judge(B.gather(P, R2, cfg=env.cfg, registry=env.registry)) == {"f-pc-1": [D[21]]}


def test_later_goes_into_a_todo_and_leaves_the_page(env):
    """他在页面上点「先放着」:没有记着这道题的待办 → 拦;记了(带原话)就过;题从页面上撤下。对话里替他记的「先放着」
    同样要待办;「不问了」不要。"""
    _setup(env)
    q1 = _place(env, **_reading_q())
    q2 = _place(env, **_reading_q(topic="另一道"))
    q3 = _place(env, **_reading_q(topic="第三道"))
    R, _msg = _freeze(env, "2026-12-14-1")
    store.append_batch(env.cfg, [{"kind": "reply", "id": "r-pc-1", "base": None,
                                  "value": {"id": "r-pc-1", "pattern": P, "question": q1["id"], "value": "later",
                                            "note": "等改完切法再说"}}])
    chat_answer(_mfile(), q2["id"], "later", "这个先放着")
    chat_answer(_mfile(), q3["id"], "drop", "这个不用问了")
    out = _check(env, R)
    assert _has(out.problems, q1["id"], "先放着", "没进待办") and _has(out.problems, q2["id"], "没进待办")
    assert not _has(out.problems, q3["id"])
    L.add_todo(_mfile(), "改完切法再问", "等改完切法再说", "after 改完切法", question=q1["id"])
    L.add_todo(_mfile(), "下一轮再问", "这个先放着", "next", question=q2["id"])
    assert not _has(_check(env, R).problems, "没进待办")
    read = store.read_annotations(env.cfg)
    left = Q.unanswered(Q.read(_rounds(env), P).questions, Q.answers(read))
    assert q1["id"] not in [q["id"] for q in left]


def test_days_put_aside_together_need_one_todo(env):
    """同一条反馈的几天逐天题在页面上一起点「先放着」(同一批、同一句):记一条待办就够;另一次放下的那天另要一条。"""
    _setup(env)
    a, b, c = (_place(env, **_day_q(D[i])) for i in (21, 22, 23))
    R, _msg = _freeze(env, "2026-12-14-1")
    later = lambda n, q, note: {"kind": "reply", "id": f"r-pc-{n}", "base": None,
                                "value": {"id": f"r-pc-{n}", "pattern": P, "question": q["id"], "value": "later", "note": note}}
    store.append_batch(env.cfg, [later(1, a, "等改完切法再说"), later(2, b, "等改完切法再说")])
    store.append_batch(env.cfg, [later(3, c, "这天另说")])
    out = _check(env, R)
    [both] = [p for p in out.problems if a["id"] in p]                 # 一起放下的几天合成一行,叫它把几天都写进待办
    assert "另 1 天" in both and f"写全这 2 天:{D[21]}、{D[22]}" in both and not _has(out.problems, b["id"])
    L.add_todo(_mfile(), "改完切法再问", "等改完切法再说", "next", question=a["id"])
    out = _check(env, R)
    assert not _has(out.problems, a["id"], "没进待办") and not _has(out.problems, b["id"], "没进待办")
    assert _has(out.problems, c["id"], "没进待办")


def test_a_day_no_longer_bought_ends_its_question_but_a_charted_reading_question_stays(env):
    """逐天题(CAPR 2025-12-15 那种)那天这一版不再买 → 写 unbought 结束记录、页面上没了、计进「N 天不再买」;同一天
    贴着的读法题不结束(派发口径那道,LUMN),列成「题举的图变了」。"""
    _setup(env)
    day_q = _place(env, **_day_q(D[21]))
    read_q = _place(env, **_reading_q(symbol="AAA", date=D[21]))
    R, _msg = _freeze(env, "2026-12-14-1")
    env.app.buys["AAA"] = _buys({D[18]: [D[20]]})          # 改 app:D[21] 不再买
    out = _check(env, R)
    assert out.closed == [(day_q["id"], "AAA", D[21])]
    r = Q.read(_rounds(env), P)
    assert [q["id"] for q in r.questions] == [read_q["id"]]
    assert [(q["id"], e["kind"], e["round"]) for q, e in r.ended] == [(day_q["id"], "unbought", R.stem)]
    assert out.numbers["unbought_days"] == [{"question": day_q["id"], "symbol": "AAA", "date": D[21]}]
    assert _has(out.todo, read_q["id"], "举的图这一版变了", "改之前买、现在不买")
    assert not _has(out.problems, read_q["id"])


def test_a_buy_question_whose_day_is_gone_stays_and_asks_for_a_new_chart(env):
    """该不该买的题那天这一版不再买:题照留(不是逐天题),列成「题举的图变了」,不结束。"""
    _setup(env)
    q = _place(env, symbol="AAA", date=D[21], unannotated=True)
    R, _msg = _freeze(env, "2026-12-14-1")
    env.app.buys["AAA"] = _buys({D[18]: [D[20]]})
    out = _check(env, R)
    assert out.closed == [] and [x["id"] for x in Q.read(_rounds(env), P).questions] == [q["id"]]
    assert _has(out.todo, q["id"], "举的图这一版变了", "没挪到别的那天的,题照留")     # 没标过的买点带不了题干
    assert not _has(out.todo, q["id"], "题干注明")



def test_a_draft_question_counts_as_unanswered_until_approved(env):
    """起草题(没贴图)没答时算没答、照摆,不对到任何反馈、不拦改动,也不能写换图;他点了「好」就算答了。"""
    from tests.path2_web import draft_helpers as DH
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY), {"kind": "pattern", "id": P, "base": None,
                                           "value": {"name": P, "definition": "阶跃之后买"}})
    q = DH.place(_rounds(env), [DH.part(env.cfg, "pattern", P, "阶跃之后站稳几天再买")], pattern=P)
    q2 = DH.place(_rounds(env), [DH.part(env.cfg, "pattern", P, "阶跃之后站稳三天再买")], pattern=P)
    R, _msg = _freeze(env, "2026-12-14-1")
    _cond()
    out = _check(env, R)
    assert out.ok, out.problems
    assert out.numbers["unanswered"] == 2 and out.numbers["waiting_feedback"] == []
    with pytest.raises(Q.Refused, match="没贴图"):
        Q.end_question(_rounds(env), P, q["id"], Q.REPLACED, {"by": q2["id"]}, machine="pc")
    DH.answer(env.cfg, q)
    DH.answer(env.cfg, q2, "reject", note="站稳不是看天数")
    assert _check(env, R).numbers["unanswered"] == 0

@pytest.mark.parametrize("where", ["none", "changed", "question", "todo", "moved", "accepted", "only"])
def test_feedback_still_bought_needs_somewhere_to_go(env, where):
    """一条还在买的反馈:这一轮没改、没题、没待办、没挪出去 → 拦(摆 orphan 题);五种去处任一种在就过;只做一件事的
    一轮里不查(按设计不碰)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R, _msg = _freeze(env, "2026-12-14-1", only="freeze" if where == "only" else None)
    if where == "changed":
        _cond()
    elif where == "question":
        _place(env, now=dt.datetime.now(UTC), **_reading_q(type="orphan", symbol="AAA", date=DAY))
    elif where == "todo":
        L.add_todo(_mfile(), "下一轮改它", "这条下一轮再说", "next", feedback=["f-pc-1"])
    elif where == "moved":
        tool_bugs.record_moved_out(_rounds(env), rnd=f"{P}/{R.stem}", step="第 4 步", place="f-pc-1",
                                   reason="检查把它判错了", errors=["报错"], machine="pc")
    elif where == "accepted":
        L.say(_mfile(), ["escalation f-pc-1"], "accept", "这样也行")
    out = _check(env, R)
    assert _has(out.problems, "f-pc-1", "还在买", "orphan") == (where == "none")


def test_moved_out_place_must_name_the_round_the_way_the_next_round_reads_it(env):
    """挪出去的那一处记的轮次只写 round 名(或带 .json):下一轮开轮认不出、不会列回来 → 拦;照「<pattern>/<round 名>」
    记的过;别的 pattern 同名的一轮、名字只是开头一样的一轮(-10)不管。"""
    _setup(env)
    R, _msg = _freeze(env, "2026-12-14-1")
    for rnd in (R.stem, f"{P}/{R.name}", f"other/{R.stem}", f"{P}/{R.stem}0"):
        tool_bugs.record_moved_out(_rounds(env), rnd=rnd, step="第 4 步", place=f"切法 {rnd}", reason="检查判错了",
                                   errors=["报错"], machine="pc")
    out = _check(env, R)
    assert _has(out.problems, f"切法 {R.stem}", "下一轮开轮认不出") and _has(out.problems, f"切法 {P}/{R.name}", "认不出")
    assert not _has(out.problems, "切法 other/") and not _has(out.problems, "切法 p/2026-12-14-10")


def test_feedback_not_his_does_not_need_a_destination(env):
    """答「是」的作答、他说过不再作数的反馈不要求去处;答「不是」的作答是他的反馈,要。"""
    _setup(env)
    pos = {"kind": "feedback", "id": "f-pc-2", "base": None,
           "value": {**_fb("f-pc-2", "AAA", DAY)["value"], "source": "asked", "answer": "pos", "question": "q-pc-9"}}
    neg = {"kind": "feedback", "id": "f-pc-3", "base": None,
           "value": {**_fb("f-pc-3", "AAA", D[21])["value"], "source": "asked", "answer": "neg", "question": "q-pc-8"}}
    _save(env, _fb("f-pc-1", "AAA", DAY), pos, neg)
    L.say(_mfile(), ["counts f-pc-1"], "no", "这条不算了")
    R, _msg = _freeze(env, "2026-12-14-1")
    out = _check(env, R)
    assert not _has(out.problems, "f-pc-1") and not _has(out.problems, "f-pc-2")
    assert _has(out.problems, "f-pc-3", "orphan")


@pytest.mark.parametrize("only", [None, "freeze"])
def test_escalation_after_two_changed_rounds_and_only_rounds_are_skipped(env, only):
    """第 1 轮改了还在买、第 2 轮没改、第 3 轮改了还在买:第 2 轮是只做一件事的一轮时跳过,连着 2 轮 → 要升级题;
    不是时第 2 轮断开,只连着 1 轮 → 不要。摆了升级题就过。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    _cond(why="第一次")
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2", only=only)
    _done(R2)
    R3, _ = _freeze(env, "2026-12-14-3")
    _cond(where="bo.width")
    out = _check(env, R3)
    assert _has(out.problems, "f-pc-1", "连着 2 轮", "escalation") == bool(only)
    if only:
        _place(env, now=dt.datetime.now(UTC) + dt.timedelta(seconds=1),
               **_reading_q(type="escalation", symbol="AAA", date=DAY))
        assert _check(env, R3).ok        # 摆了题就过:改动在摆题之前,不算「没答的那一处这一轮改了」


def test_a_blocked_positive_sample_needs_a_collision_question(env):
    """这一轮的改动挡掉了他的正样本(改之前买得到、现在买不到)→ 拦;贴着那天摆一道 collision 题就过。"""
    _setup(env)
    _save(env, _sample("s-pc-1", "AAA", D[21]))
    R, _ = _freeze(env, "2026-12-14-1")
    env.app.buys["AAA"] = _buys({D[40]: [D[40]]})
    out = _check(env, R)
    assert _has(out.problems, "正样本 AAA " + D[21], "collision")
    _place(env, now=dt.datetime.now(UTC) + dt.timedelta(seconds=1),
           **_reading_q(type="collision", symbol="AAA", date=D[21]))
    assert not _has(_check(env, R).problems, "collision")


SAID = "改了 1 处。\n\n**现在要你做的：刷新页面看新一版。** 别的不急。\n"      # 交得出去的交还那几句


def test_handback_must_end_with_what_he_does_next(env):
    """交还那几句的最后一段要写他现在该做什么:没写、只写在前面(结尾又说别的)都拦下、不存;写在最后一段、或写明不用他
    做什么,放过。SKILL.md 里教的就是检查认的这两句。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    buried = "（第 3 步：该你回一句话，回「好」我就改。）现在要你做的：回「好」。\n\n改了 1 处。\n\n页面上的题不用现在答。\n"
    for text in ("改了 1 处。\n", buried):
        out = _check(env, R, handback=text)
        assert _has(out.problems, "最后一段没写要他做什么", "现在要你做的：", "现在不用你做什么") and out.saved is None
    assert _check(env, R, handback="没有要处理的，现在不用你做什么。\n").saved is not None
    skill = (Path(__file__).parents[2] / ".claude/skills/annotation-round/SKILL.md").read_text(encoding="utf-8")
    assert all(f"「{w}」" in skill for w in B.NEXT_ACTION)


def test_handback_ending_in_next_round_questions_is_refused(env):
    """两轮之间他隔几天、换个会话回来时,手上最后一条就是交还那几句。旧流程的报告以「下一轮要问你的」一长串收尾,没说
    他现在该做什么,他回来只好先问:这样收尾的拦下、不存;同一份后面补上一段他该做什么(题不用先答完、回什么开轮)的,
    原样存下,他回来看最后一段就知道。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    listed = "改了 1 处。\n\n下一轮要问你的：\n- 阶跃收在哪天。\n- 「稳定」差在哪，请到图上写清。\n"
    out = _check(env, R, handback=listed)
    assert _has(out.problems, "最后一段没写要他做什么") and out.saved is None
    # 补上的这一段照 SKILL.md「交还」教的写:结尾写这三样(看新一版、题不用先答完、说什么开轮),同一段末尾照抄那句他自己
    # 还能标什么
    skill = (Path(__file__).parents[2] / ".claude/skills/annotation-round/SKILL.md").read_text(encoding="utf-8")
    taught = skill[skill.index("\n## 交还\n"):]
    ending = re.search(r"^- 结尾那一段：(.+)$", taught, re.M).group(1)
    assert all(w in ending for w in ("刷新页面看新一版", "没答的题不用先答完", "「新一轮」", "同一段末尾"))
    also = re.search(r"^  > (.+)$", taught, re.M).group(1)
    assert "任何时候都能" in also and "下次开轮时会读进去" in also
    full = listed + f"\n现在要你做的：刷新页面看新一版，没答的题不用先答完，想开下一轮就说「新一轮」。{also}\n"
    out = _check(env, R, handback=full)
    assert out.ok and out.saved.read_text(encoding="utf-8") == full
    assert round_step.status(_rounds(env), P).step == 1


def test_handback_numbers_and_saving(env):
    """交还那几句里的数:没答几道、牵涉哪几条反馈、做了哪几条待办、会话定的上限新加的;全过时存下交还那几句,已存过的
    不覆盖。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    L.add_todo(_mfile(), "下一轮看看", "下一轮看看", "next", at="2026-01-01T00:00:00Z")
    q = _place(env, **_reading_q(symbol="AAA", date=DAY))
    R, _ = _freeze(env, "2026-12-14-1")
    L.remove_todo(_mfile(), "t-1")
    L.set_condition(_mfile(), "bo.days", threshold={"value": "40"}, why="阶跃之后最多看 40 天")
    out = _check(env, R)
    assert out.ok, out.problems
    n = out.numbers
    assert (n["unanswered"], n["waiting_feedback"]) == (1, ["f-pc-1"])
    assert n["todos_done"] == [{"id": "t-1", "what": "下一轮看看"}]
    assert n["caps"] == [{"where": "bo.days", "value": "40", "was": None}]
    assert n["moved_out"] == 0 and q["id"]
    bad = _check(env, R, handback="照 f-pc-1 改了 1 处，p 里 by_session 记了。\n")      # 票 10:交还那几句查内部词
    assert _has(bad.problems, "交还那几句里查到内部词：「f-pc-1」（反馈编号）、「by_session」（内部字段名）")
    assert bad.saved is None and not R.with_name(R.stem + B.HANDBACK_SUFFIX).exists()
    out = _check(env, R, handback=SAID)
    assert out.saved == R.with_name(R.stem + B.HANDBACK_SUFFIX) and out.saved.read_text(encoding="utf-8") == SAID
    assert _has(_check(env, R, handback=SAID).problems, "已经存过")



def test_handback_saves_how_many_changed_as_version_diff_counts_it(env):
    """全过、存交还那几句时一并存下改了几处:就是 version_diff ① 对这一轮算出的条数(两边各算一次比对,不是 0),
    GET /progress 的读法(round_step.numbers)读到同一个数;没存交还那几句(拦下了、没给)时不存;已经交还过的再跑不动它。"""
    _setup(env, {D[18]: [DAY, D[21]], D[30]: [D[31]]})
    _save(env, _fb("f-pc-1", "AAA", DAY), _fb("f-pc-2", "AAA", D[31]), _fb("f-pc-3", "AAA", D[50]))
    R, _ = _freeze(env, "2026-12-14-1")
    env.app.buys["AAA"] = _buys({D[40]: [D[40]]})          # 改 app:f-pc-1、f-pc-2 不买了,f-pc-3 一直不买
    out = _check(env, R)
    assert out.ok and out.saved is None and out.changed is None, out.problems
    assert not round_step.changed_path(R).exists()
    out = _check(env, R, handback=SAID)
    expected = len(VD.feedback_changes(VD.compare(P, R, cfg=env.cfg, registry=env.registry)))
    assert expected == 2 and out.changed == expected and round_step.changed_of(R) == expected
    assert round_step.numbers(_rounds(env), P) == round_step.Numbers(ordinal=2, round="2026-12-14-1", round_ordinal=1,
                                                                     changed=2)
    assert _has(_check(env, R, handback=SAID).problems, "已经存过") and round_step.changed_of(R) == 2


def test_handback_of_a_round_without_a_previous_version_saves_no_count(env):
    """定格时还没有 app 的一轮比不出上一版(version_diff 改出第一版、没有 ①):交还那几句照存,改了几处不存,读成
    None。(这样的一轮定格时带 --no-app,建好 app 后用 `ledger.py <P> snapshot <R> --save-before` 补存定格前的
    mapping 原样;下面直接写一份原样代替那一步。有了这份原样,交还前的检查不拦,只是比不出上一版,所以不存「改了几处」。)"""
    _save(env, _sample("s-pc-1", "AAA", DAY))
    R = env.round("p/2026-12-14-1.json")
    R.parent.mkdir(parents=True, exist_ok=True)
    L.freeze_round(P, R, no_app=True, cfg=env.cfg, registry=env.registry)
    assert json.loads(R.read_text(encoding="utf-8"))["app_id"] is None
    _setup(env)
    L.before_path(R).write_text(_mfile().read_text(encoding="utf-8"), encoding="utf-8")
    out = _check(env, R, handback=SAID)
    assert out.ok and out.saved is not None and out.changed is None, out.problems
    assert not round_step.changed_path(R).exists() and round_step.numbers(_rounds(env), P).changed is None


def test_tag_mismatch_is_listed_not_blocking(env):
    """原因标签和现在的状态对不上的照列进「要做的」、不拦:还在买却没挂的列出,挂上就不列;app 改到不买了、标签还挂着的
    列出,拿掉就不列。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R, _ = _freeze(env, "2026-12-14-1")
    out = _check(env, R)
    assert _has(out.todo, "f-pc-1", "还在买", "没挂原因标签") and not _has(out.problems, "原因标签")
    assert _has(out.todo, "原因标签各用在哪", "`for_tuning` 条件已有,只差门槛")
    L.set_tag(_mfile(), "f-pc-1", "unhandled")
    assert not _has(_check(env, R).todo, "原因标签")
    env.app.buys["AAA"] = _buys({D[40]: [D[40]]})
    assert _has(_check(env, R).todo, "f-pc-1", "已经不买了", "`unhandled`")
    L.remove_tag(_mfile(), "f-pc-1")
    assert not _has(_check(env, R).todo, "原因标签") and not _has(_check(env, R).todo, "unhandled")

@pytest.mark.parametrize("now", ["unjudged", "lost"])
def test_tag_mismatch_for_unjudged_and_lost(env, now):
    """原因标签对不上的另两种:同一次形状上只剩他没评过的日子、标签还挂着的列出(unjudged 等的是他的判断,不挂);
    基准 node 对不上(lost)、没挂标签的列出,挂上就不列。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, reference={"node": "bo", "spans": [[D[18], D[18]]]}))
    R, _ = _freeze(env, "2026-12-14-1")
    if now == "unjudged":
        L.set_tag(_mfile(), "f-pc-1", "unhandled")
        env.app.buys["AAA"] = _buys({D[18]: [D[21]]})
        assert _has(_check(env, R).todo, "f-pc-1", "同一次形状上还有没评的日子", "`unhandled`")
        L.remove_tag(_mfile(), "f-pc-1")
        assert not _has(_check(env, R).todo, "原因标签") and not _has(_check(env, R).todo, "unhandled")
    else:
        env.app.buys["AAA"] = _buys({D[40]: [D[40]]})
        out = _check(env, R)
        assert _has(out.todo, "f-pc-1", "基准 node 对不上", "没挂原因标签") and not _has(out.problems, "原因标签")
        L.set_tag(_mfile(), "f-pc-1", "unhandled")
        assert not _has(_check(env, R).todo, "原因标签")


# ───────────────────────── 开轮的积压数 ─────────────────────────
@pytest.mark.parametrize("only", [None, "freeze"])
def test_stuck_feedback_skips_untouched_feedback_in_an_only_round(env, only):
    """反馈在第 1、2 轮定格时都还在买:第 2 轮开轮算第 3 轮的数时,连着两轮没改好 → 1 条;第 2 轮是只做一件事的一轮、
    没改它时不算(D31)→ 0 条。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2", only=only)
    _done(R2)
    R3, msg = _freeze(env, "2026-12-14-3")
    counts = json.loads(R3.read_text(encoding="utf-8"))["backlog"]["counts"]
    assert counts["stuck_feedback"] == (0 if only else 1)
    assert "积压:" in msg



def test_stuck_feedback_counts_only_rounds_after_he_wrote_it(env):
    """反馈在第 1 轮定格之后才写,但那天从第 1 轮起就在买:第 3 轮开轮时只算第 2 轮那一次(第 1 轮时他还没说),
    不到连着两轮 → 0 条;写在第 1 轮之前的同样一条 → 1 条。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    _done(R1)
    _save(env, _fb("f-pc-2", "AAA", DAY, note="后来才说"))
    R2, _ = _freeze(env, "2026-12-14-2")
    _done(R2)
    R3, _msg = _freeze(env, "2026-12-14-3")
    assert json.loads(R3.read_text(encoding="utf-8"))["backlog"]["counts"]["stuck_feedback"] == 1

def test_first_round_counts_what_it_cannot_count_as_null(env):
    """第一轮:没有上一轮的几样(含上一轮贴的说明条数)记成数不了(null),不记 0。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    bl = json.loads(R.read_text(encoding="utf-8"))["backlog"]
    assert {k for k, v in bl["counts"].items() if v is None} == {"handback_chars", "notes", "moved_out",
                                                                  "stuck_feedback"}
    assert bl["at"].endswith("Z") and bl["open_questions"] == [] and bl["due"] == []


def test_notes_counts_what_the_previous_round_pinned(env):
    """说明条数(票 10):上一轮贴在页面上的那几条,后来撤回的也算;别的轮写的不算。"""
    _setup(env)
    R1, _ = _freeze(env, "2026-12-14-1")
    _done(R1)
    rounds = _rounds(env)

    def note(rnd):
        return written(rounds, P, {"kind": "remark", "round": rnd, "symbol": "AAA", "date": DAY, "text": "这一句"},
                        RA.Facts(pattern=P), machine="pc")
    a = note("2026-12-14-1")
    note("2026-12-14-1")
    note("2026-12-13-1")
    RA.revoke(rounds, P, a["id"], machine="pc", quote="这句不对")
    R2, _ = _freeze(env, "2026-12-14-2")
    assert json.loads(R2.read_text(encoding="utf-8"))["backlog"]["counts"]["notes"] == 2


def test_rising_counts_and_overdue_todos_become_one_bug_each(env):
    """没答的题数连着两轮涨(1 → 2 → 3)、待办到期之后又定格了两轮还在,各记成一条毛病(counted);下一轮还涨、还在,
    同一件事已有没修完的一条,不重记。"""
    _setup(env)
    L.add_todo(_mfile(), "下一轮直接改切法", "下一轮改切法", "next", at="2026-01-01T00:00:00Z")
    names = ["2026-12-14-1", "2026-12-14-2", "2026-12-14-3", "2026-12-14-4"]
    msgs = []
    for k, name in enumerate(names):
        _place(env, **_reading_q(topic=f"题 {k}"))
        R, msg = _freeze(env, name)
        msgs.append(msg)
        _done(R)
    bugs = tool_bugs.read(_rounds(env)).entries
    places = sorted(e["place"] for e in bugs)
    assert "p 计数 open_questions" in places and "p 待办 t-1" in places
    assert len(places) == len(set(places))           # 第 4 轮没重记
    assert all(e["source"] == tool_bugs.COUNTED and e["round"].startswith("p/") for e in bugs)
    assert "记成一条毛病" in msgs[2] and "已有没修完的一条" in msgs[3]
    third = json.loads(env.round("p/2026-12-14-3.json").read_text(encoding="utf-8"))["backlog"]
    assert third["counts"]["open_questions"] == 3 and third["overdue"] == [["t-1", 2]] and "t-1" in third["due"]


def test_due_index_by_kind():
    """待办到期:next 是记下之后定格的第一轮;round <R> 是那一轮(不在各轮里时按名字排进去);after 没有到期。"""
    rs = [B.Round(Path(f"/x/2026-12-0{k}-1.json"), {"snapshot": {"at": f"2026-12-0{k}"}}) for k in (1, 3, 5)]
    assert B.due_index(rs, {"when": "next", "at": "2026-12-02T10:00:00Z"}) == 1
    assert B.due_index(rs, {"when": "next", "at": "2026-12-03T10:00:00Z"}) == 1      # 同一天当作在那之后(多报)
    assert B.due_index(rs, {"when": "round 2026-12-04-1"}) == 2
    assert B.due_index(rs, {"when": "round 2026-12-09-1"}) == 3                      # 还没到
    assert B.due_index(rs, {"when": "after 改完切法"}) is None


# ───────────────────────── 命令行 ─────────────────────────
def test_first_round_without_an_app_can_be_handed_back(env):
    """还没有 app 的新 pattern 第一轮,从定格走到交还:定格时没有账本、也就没有「定格前的原样」;建好第一版、照自查打印的
    命令写上快照(写之前已经记过一条条件也一样),记好账,交还那几句存得下。下一轮照常定格、比得出这一轮改了什么。"""
    from path2_web.annotation import round_checks as RC
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R = env.round("p/2026-12-14-1.json")
    R.parent.mkdir(parents=True, exist_ok=True)
    none = type(env.registry)(ids=lambda: [], get=lambda a: None)
    _rnd, msg = L.freeze_round(P, R, no_app=True, cfg=env.cfg, registry=none)
    assert "还没有 app" in msg and not L.before_path(R).exists()
    _setup(env)                                                      # 建好第一版 app 和 mapping
    _cond("f-pc-1")
    own = lambda: RC.self_check(P, R, run_tests=lambda d: (True, "ok"), run_look=None, cfg=env.cfg,  # noqa: E731
                                registry=env.registry)
    said = next(x for x in own().info if "快照还没写进账本" in x)
    assert "--save-before" not in said and f"ledger.py p snapshot {R}" in said
    L.write_round_snapshot(R, _mfile())
    assert not any("快照" in x for x in own().info)
    f = B.gather(P, R, cfg=env.cfg, registry=env.registry)
    assert set(f.touched_in(0)) == {"f-pc-1"}     # 记下的都算这一轮新加的
    out = _check(env, R, handback=SAID)
    assert out.ok and out.saved is not None, out.problems
    R2, _ = _freeze(env, "2026-12-14-2")
    assert L.before_path(R2).is_file()
    assert set(B.gather(P, R2, cfg=env.cfg, registry=env.registry).touched_in(0)) == {"f-pc-1"}


def test_missing_copy_of_the_mapping_says_what_to_do(env):
    """有 app 的一轮,定格前存下的 mapping 原样丢了:拦,说清从哪找回、不拿现在的顶替、找不回怎么办。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    L.before_path(R).unlink()
    out = _check(env, R)
    assert _has(out.problems, "2026-12-14-1.mapping-before.yaml", "找回", "不拿现在的顶替", "告诉用户")


def test_only_round_leaves_other_todos_and_moved_out_places_for_later(env):
    """只做一件事的一轮:定格打印里,上一轮挪出来的、不是这件事的到期待办都说留到下一轮(平常的一轮说照常做);交还前的
    检查只提这件事的待办。"""
    bl = {"single_task": "cut", "due": ["t-1", "t-2"], "carried": [f"AAA {DAY}"]}
    todos = [{"id": "t-1", "when": "next", "what": "改切法", "single_task": "cut"},
             {"id": "t-2", "when": "next", "what": "再问派发"}]
    lines = B.opening_lines(bl, todos)
    assert _has(lines, "t-1", "就是这一轮做的那件事") and _has(lines, "t-2", "不是这一轮的事,留到下一轮")
    assert _has(lines, f"回来了:AAA {DAY}", "这一轮不碰,下一轮接着列回来") and not _has(lines, "照常做")
    plain = B.opening_lines({**bl, "single_task": None}, todos)
    assert _has(plain, "t-2", "这一轮开头做掉") and _has(plain, f"回来了:AAA {DAY}", "照常做")
    _setup(env)
    L.add_todo(_mfile(), "改切法", "按最高价切", "next", at="2026-01-01T00:00:00Z", single_task="cut")
    L.add_todo(_mfile(), "再问派发", "下轮再说", "next", at="2026-01-01T00:00:00Z")
    R, _ = _freeze(env, "2026-12-14-1", only="freeze")
    todo = _check(env, R).todo
    assert _has(todo, "待办 t-1", "这一轮到期") and not _has(todo, "待办 t-2")


def test_question_end_command_checks_the_quote(env, tmp_path, capsys):
    """question_end.py superseded:原话在标注那条记录里逐字找得到才写;找不到打印「没写」、以 1 退出。replaced 照写。"""
    from importlib import import_module
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts"))
    try:
        cmd = import_module("question_end")
    finally:
        sys.path.pop(0)
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY, note="阶跃之后放量不够也可以买"))
    q = _place(env, **_reading_q())
    q2 = _place(env, **_reading_q(topic="接替的"))
    base = [P, q["id"], "--rounds-dir", str(_rounds(env)), "--annotation-dir", env.cfg["annotation_dir"]]
    assert cmd.main(["superseded", *base, "--quote", "放量够了就买", "--said", "2026-12-14",
                     "--record", "f-pc-1"]) == 1
    assert "没写" in capsys.readouterr().out
    assert cmd.main(["superseded", *base, "--quote", "放量不够也可以买", "--said", "2026-12-14",
                     "--record", "f-pc-1"]) == 0
    assert [e["kind"] for _q, e in Q.read(_rounds(env), P).ended] == ["superseded"]
    assert cmd.main(["replaced", P, q2["id"], "--by", q["id"], "--rounds-dir", str(_rounds(env))]) == 1


def test_handback_without_a_reference_node_is_a_readable_error(env):
    """mapping 没写基准 node:交还前的检查判不了整族反馈,报成可预期的错(check.py 印「读不出」、以 1 退出),不抛到
    调用方的追溯里。"""
    _setup(env)
    R, _ = _freeze(env, "2026-01-05-1")
    env.write_mapping(session={"format": 2}, reference=None)
    with pytest.raises(B.BacklogError, match="基准 node"):
        _check(env, R)


def test_handback_printout(capsys):
    """check.py handback 的打印:拦下的逐条、要做的、交还那几句里的数;拦下时以 1 退出并印红线 10 的办法(挪出去、
    不自己放行),全过以 0 退出。"""
    from importlib import import_module
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts"))
    try:
        cmd = import_module("check")
    finally:
        sys.path.pop(0)
    nums = {"unanswered": 2, "waiting_feedback": ["f-pc-1"], "unbought_days": [{"question": "q-pc-1", "symbol": "AAA",
            "date": DAY}], "todos_done": None, "caps": [{"where": "bo.days", "value": "40", "was": "30"}], "moved_out": 1}
    bad = B.Outcome(problems=["反馈 f-pc-2 还在买"], todo=["题 q-pc-3 举的图这一版变了"], numbers=nums,
                    closed=[("q-pc-1", "AAA", DAY)])
    assert cmd._print_handback(bad) == 1
    out = capsys.readouterr().out
    for words in ("没通过，1 项", "- 反馈 f-pc-2 还在买", "要做的", "还剩 2 道题没答，其中牵涉 1 条反馈", f"AAA {DAY}",
                  "数不了", "bo.days（30 → 40）", "挪出去 1 处", "挪出这一轮"):
        assert words in out, words
    assert "first-reader" not in out                               # 没通过的先补,还轮不到写那几句
    assert cmd._print_handback(B.Outcome(numbers={**nums, "todos_done": []})) == 0
    out = capsys.readouterr().out
    assert "交还前的检查：通过" in out and "first-reader" in out and "带 --text" in out     # 存下就是交还:先读再存
    assert cmd._print_handback(B.Outcome(numbers=nums, saved=Path("x.handback.md"))) == 0
    out = capsys.readouterr().out
    assert "first-reader" not in out and "工具的事" not in out                                    # 归客服,交还不提
