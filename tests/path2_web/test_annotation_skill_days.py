"""skill 判的逐天:规则一(ledger.say 记 days 要给依据)、他在页面上对某一天说的「还算 / 不算」(store 回答记录
upheld / cleared → ledger.page_values)、判法把 skill 判的从还没评里拆出来(match.feedback_check)、逐天题
(questions.py「逐天题」)、要判的日子 / 材料 / 照判读结果办 / 分方向计数(path2_web/annotation/skill_days.py)和
它们的命令(ledger.py say、days.py)。

只用合成数据:标注、mapping、轮次目录、对话记录都在临时目录;假 app 同 test_annotation_revision 的 env。不读行情、
不碰真标注与主目录的轮次目录。

钉住的要求(spec §2.6、§3.4、§7.1 的拦 / 放):
- 规则一:11-17 那次从他对读法题的选择推出两天「还算」记成他说的 → 拒(点的是选项、消息里也没点这两天);他回一条
  点名这两天的消息说「不算」→ 记成他说的,同一天 skill 判的那条换掉;
- skill 判「不带」的日子单列、状态照旧是还没评:不朱红、也不算改好了;他说过的、正样本日盖过 skill 判的;
- 他在页面上改判(不是哪道题的作答)→ 成了他说的那一天,judge 不再判它;同一天只留一条;
- 读不出的出成逐天题、不带推荐;分方向计数的天数与账本里的逐天对得上。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import backlog as B
from path2_web.annotation import ledger as L
from path2_web.annotation import match
from path2_web.annotation import questions as Q
from path2_web.annotation import skill_days as SD
from path2_web.annotation import store, tool_bugs
from path2_web.app_run import AppBuys, HitBuys
from path2_web.app_version import app_ver
from tests.path2_web.draft_helpers import said_at, transcript
from tests.path2_web.factcheck_helpers import placed
from tests.path2_web.test_annotation_revision import D, _buys, _fb, _line, _save, env  # noqa: F401  env 是 fixture
from tests.path2_web.test_annotation_store import _feature

P = "p"
T1, T2 = "2026-11-17T06:57:00Z", "2026-11-17T10:00:00Z"
READING = "按当初点的阶跃来读，保持原版"
SAID = "但我认为这两天「不算」，你不该替我回答。"
MESSAGE = (SAID + "\n而且「阶跃放量不够」是一个 setback 毛病，不是 invalidate 毛病，05-08→05-09 位于后发生的 new_plat"
           " 阶段，应该能覆盖先发生的 step 阶段的「放量不够」问题")
HEAD = "pattern: p\nreference: bo\nfeatures: {}\n"
ROOT = Path(__file__).resolve().parents[2]


def _cli(name: str):
    path = ROOT / ".claude/skills/annotation-round/scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_{name}_11", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _chose(path: Path, question: str, label: str) -> Path:
    """一份对话记录:他在一道选择题里点了 label(选项标签是会话写的字,不算他打的)。"""
    row = {"type": "user", "uuid": "u-1", "sessionId": "s", "timestamp": said_at("2026-11-17"),
           "message": {"role": "user", "content": [{"type": "tool_result", "content": "答了"}]},
           "toolUseResult": {"questions": [{"question": question, "options": [{"label": label}, {"label": "改成别的读法"}]}],
                             "answers": {question: label}}}
    path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _places(mp: Path) -> dict:
    return (yaml.safe_load(mp.read_text(encoding="utf-8"))["session"].get("user") or {}).get("places") or {}


def _mine(mp: Path) -> dict:
    return (yaml.safe_load(mp.read_text(encoding="utf-8"))["session"].get("by_session") or {}).get("days") or {}


# ───────────────────────── 规则一 ─────────────────────────
def test_rule_one_refuses_a_reading_choice_and_takes_a_message_naming_the_days(tmp_path, capsys):
    """11-17 那次:他在读法题里点了「按当初点的阶跃来读」,会话推出 QBTS 05-08、05-09「还算」要记成他说的 → 拒(带着
    原话也拒);只能记成 skill 判的。他回一条点名这两天的消息说「不算」→ 记成他说的,同一天 skill 判的换掉。"""
    mp = tmp_path / "mapping.yaml"
    mp.write_text(HEAD, encoding="utf-8")
    cli = _cli("ledger")
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    base = ["p", "--mapping", str(mp), "--rounds-dir", str(tmp_path / "rounds")]
    days = ["days", "f-pc-92", "2025-05-08", "2025-05-09"]
    chose = _chose(tmp_path / "chose.jsonl", "f-pc-92 的「相对成交量不够大」按哪段读?", READING)
    before = mp.read_bytes()
    assert cli.main([*base, "say", *days, "--value", "upheld", "--quote", READING, "--at", T1,
                     "--transcript", str(chose)], cfg=cfg) == 1
    out = capsys.readouterr().out                                                  # 选项标签不是他打的字
    assert "要给依据" in out and "只能记成 skill 判的" in out and mp.read_bytes() == before
    typed = transcript(tmp_path / "typed.jsonl", [("2026-11-17", READING)])     # 就算是他打的字,也没点这两天
    assert cli.main([*base, "say", *days, "--value", "upheld", "--quote", READING, "--at", T1,
                     "--transcript", str(typed)], cfg=cfg) == 1
    out = capsys.readouterr().out
    assert "没点到 f-pc-92 2025-05-08、f-pc-92 2025-05-09" in out and "只能记成 skill 判的" in out
    assert mp.read_bytes() == before
    assert cli.main([*base, "judge", "f-pc-92", "2025-05-08", "2025-05-09", "--value", "upheld",
                     "--why", "从他对读法题的选择推出"], cfg=cfg) == 0
    capsys.readouterr()
    talk = transcript(tmp_path / "talk.jsonl", [("2026-11-17", MESSAGE)])
    assert cli.main([*base, "say", *days, "--value", "cleared", "--quote", SAID, "--at", T2,
                     "--transcript", str(talk)], cfg=cfg) == 0
    out = capsys.readouterr().out
    assert "同一天 skill 判的 upheld 拿掉了" in out
    assert {k: v["value"] for k, v in _places(mp).items()} == {"days f-pc-92 2025-05-08": "cleared",
                                                               "days f-pc-92 2025-05-09": "cleared"}
    assert _mine(mp) == {}


def test_rule_one_by_message_forms_and_not_while_the_page_asks(tmp_path):
    """他打的字总要给、原话要逐字落在里面,含原话的那条消息要点到每一天。页面上有逐天题问那天的不记,答没答过都一样:题只在
    页面上答、在页面上改,说明里写是哪道题;别的反馈、别的日子的题不拦。升级题正问那条反馈的,答法也不记。"""
    mp = tmp_path / "mapping.yaml"
    mp.write_text(HEAD, encoding="utf-8")
    q = {"id": "q-pc-1", "type": Q.DAY, "feedback": "f-pc-1", "date": "2025-05-08"}
    key = "days f-pc-1 2025-05-08"
    said = L.DayEvidence(messages=("05-08、05-09 这两天不算",))
    both = [key, "days f-pc-1 2025-05-09"]
    with pytest.raises(L.LedgerError, match=r"正问着 days f-pc-1 2025-05-08\(题 q-pc-1\):题只在页面上答.*别的几处另记"):
        L.say(mp, both, "cleared", "这两天不算", evidence=said, asked=[q], at=T1)
    with pytest.raises(L.LedgerError, match=r"题 q-pc-1\) 他在页面上答过.*请他在页面上改"):
        L.say(mp, both, "cleared", "这两天不算", evidence=said, answered=[q], at=T1)
    up = {"id": "q-pc-3", "type": "escalation", "items": [{"role": "asked", "ref": "f-pc-1"}, {"role": "compare", "ref": "f-pc-2"}]}
    with pytest.raises(L.LedgerError, match=r"escalation f-pc-1\(题 q-pc-3\):题只在页面上答"):
        L.say(mp, ["escalation f-pc-1"], "accept", "就这样吧", asked=[up], at=T1)
    assert mp.read_text(encoding="utf-8") == HEAD
    others = [{**q, "feedback": "f-pc-2"}, {**q, "date": "2025-05-12"},
              {"id": "q-pc-2", "type": "buy", "symbol": "AAA", "date": "2025-05-08"}]
    L.say(mp, [key], "cleared", "这两天不算", evidence=said, asked=others, at=T1)
    L.say(mp, ["escalation f-pc-2"], "accept", "就这样吧", asked=[up], at=T1)
    L.unsay(mp, ["escalation f-pc-2"])
    for ev, why in ((None, "要给依据"), (L.DayEvidence(), "要给依据"),
                    (L.DayEvidence(messages=("05-10 这天也不算",)), "没点到"),
                    (L.DayEvidence(messages=("2025-05-09 别的话",)), "逐字找不到")):
        with pytest.raises(L.LedgerError, match=why):
            L.say(mp, ["days f-pc-1 2025-05-09"], "cleared", "这天也不算", evidence=ev, at=T2)
    L.say(mp, ["days f-pc-1 2025-05-09"], "cleared", "这天也不算",
          evidence=L.DayEvidence(messages=("5月9日这天也不算",)), at=T2)
    assert set(_places(mp)) == {key, "days f-pc-1 2025-05-09"}


@pytest.mark.parametrize("text,day,named", [
    ("05-08→05-09 位于后发生的阶段", "2025-05-09", True),
    ("05-08～05-12 这几天", "2025-05-10", True),
    ("2025/5/8 那天", "2025-05-08", True),
    ("5月8号", "2025-05-08", True),
    ("2024-05-08 那天", "2025-05-08", False),       # 写了别的年
    ("量比 5.8 倍", "2025-05-08", False),           # 小数不读成日子
    ("05-08、05-09 这两天", "2025-05-10", False),
])
def test_names_day(text, day, named):
    assert L.names_day(text, day) is named


# ───────────────────────── 页面上对某一天说的 ─────────────────────────
def _day_reply(oid, fid, day, value, question=None, **extra):
    return {"kind": "reply", "id": oid, "base": None,
            "value": {"id": oid, "pattern": P, "question": question, "value": value, "feedback": fid, "date": day,
                      **extra}}


def test_page_day_replies_shape_and_take_the_later(tmp_path):
    """还算 / 不算的回答记录:自带反馈编号与日期,改判的 question 为 null;同一天只留一条;读成 days 那一处,同一天几条
    取晚的;不是题的作答(answers 跳过改判的),答逐天题的另对到 answer <题号>。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    import datetime as dt
    at = lambda m: dt.datetime(2026, 12, 15, 10, m, tzinfo=dt.timezone.utc)   # noqa: E731
    store.append_batch(cfg, [_day_reply("r-pc-1", "f-pc-1", D[21], "upheld")], now=at(0))
    for bad, code in ((_day_reply("r-pc-2", "f-pc-1", D[21], "cleared"), "day_said_twice"),
                      (_day_reply("r-pc-2", "f-pc-1", "2025-13-01", "cleared"), "bad_op"),
                      (_day_reply("r-pc-2", "s-pc-1", D[22], "cleared"), "bad_op"),
                      ({"kind": "reply", "id": "r-pc-2", "base": None,
                        "value": {"id": "r-pc-2", "pattern": P, "question": None, "value": "later"}}, "bad_op"),
                      ({"kind": "reply", "id": "r-pc-2", "base": None,
                        "value": {"id": "r-pc-2", "pattern": P, "question": "q-pc-1", "value": "later",
                                  "feedback": "f-pc-1", "date": D[22]}}, "bad_op")):
        with pytest.raises(store.BatchRejected) as e:
            store.append_batch(cfg, [bad], now=at(1))
        assert code in {r["code"] for r in e.value.reasons}
    store.append_batch(cfg, [_day_reply("r-pc-3", "f-pc-1", D[22], "cleared", question="q-pc-7", note="不带了")],
                       now=at(2))
    rev = store.read_annotations(cfg)["revs"]["reply"]["r-pc-1"]
    store.append_batch(cfg, [{"kind": "reply", "id": "r-pc-1", "base": rev, "value": None},
                             _day_reply("r-pc-4", "f-pc-1", D[21], "cleared")], now=at(3))     # 换说法:同一批删旧的
    read = store.read_annotations(cfg)
    page = L.page_values(read, P)
    assert {k: (v.value, v.at, v.record) for k, v in page.items()} == {
        f"days f-pc-1 {D[21]}": ("cleared", "2026-12-15T10:03:00Z", "r-pc-4"),
        f"days f-pc-1 {D[22]}": ("cleared", "2026-12-15T10:02:00Z", "r-pc-3"),
        "answer q-pc-7": ("cleared", "2026-12-15T10:02:00Z", "r-pc-3")}
    assert list(Q.answers(read)) == [(P, "q-pc-7")]
    assert L.user_verdicts(L.now({"format": 2}, page)) == {"f-pc-1": {"upheld": [], "cleared": [D[21], D[22]]}}
    mp = tmp_path / "mapping.yaml"
    mp.write_text(HEAD, encoding="utf-8")
    with pytest.raises(L.LedgerError, match="他亲口判过"):
        L.judge(mp, "f-pc-1", [D[21]], "upheld", page=page)
    L.judge(mp, "f-pc-1", [D[23]], "upheld", why="比他标的那天还弱", page=page)
    assert L.skill_days(yaml.safe_load(mp.read_text(encoding="utf-8"))["session"]) == {
        "f-pc-1": {"upheld": [D[23]], "cleared": []}}


# ───────────────────────── 判法:skill 判的单列 ─────────────────────────
def _fbv(start, end=None, **extra):
    return {"id": "f-pc-1", "symbol": "AAA", "start": start, "end": end or start, "target": "point",
            "reference": {"node": "bo", "spans": [[D[18], D[18]]]}, **extra}


def test_skill_days_are_split_out_but_the_status_stays_unjudged():
    """同一次形状上范围外还没评的日子里,skill 判的拆成两组;状态照旧 unjudged(不朱红、不算改好了);他说的、正样本日
    盖过 skill 判的;不给 skill 时结果逐字不变。"""
    b = AppBuys(families={D[18]: (D[20], D[21], D[22], D[23])}, dates=tuple(D),
                hits=(HitBuys(spans=((D[18], D[18]),), buy_days=(D[20], D[21], D[22], D[23])),),
                ref_spans=((D[18], D[18]),), reference="bo")
    fb = _fbv(D[19])
    plain = match.feedback_check(fb, b, None)
    assert plain == ("unjudged", {"in_range": [], "upheld": [], "unjudged": [D[20], D[21], D[22], D[23]], "cleared": [],
                                  "pos_sample": []})
    assert match.feedback_check(fb, b, None, skill=None) == plain
    st, days = match.feedback_check(fb, b, {"upheld": [D[20]]}, pos_days=[D[21]],
                                    skill={"upheld": [D[20], D[22]], "cleared": [D[21], D[23]]})
    assert days[match.SKILL_UPHELD] == [D[22]] and days[match.SKILL_CLEARED] == [D[23]]
    assert days["upheld"] == [D[20]] and days["pos_sample"] == [D[21]] and days["unjudged"] == []
    assert st == "matched"                              # 他说的「还算」照旧朱红
    st, days = match.feedback_check(fb, b, None, skill={"upheld": [], "cleared": [D[20], D[21], D[22], D[23]]})
    assert st == "unjudged" and days["unjudged"] == [] and days[match.SKILL_CLEARED] == [D[20], D[21], D[22], D[23]]
    assert not match.is_red(st, None) and match.shown_status(st) == "unjudged"     # 不算改好了


def test_day_question_shape():
    """逐天题:不带推荐;字段形状照模块说明。"""
    q = {"type": Q.DAY, "rank": 5, "symbol": "AAA", "date": D[21], "feedback": "f-pc-1", "marked": [D[20], D[20]],
         "lines": [{"body": "阶跃放量不够", "nodes": ["step"], "stretch": {"start": D[19], "end": D[20]}}],
         "features": [{"id": "w-pc-1", "name": "放量", "definition": "量比前一段大"}]}
    entry = {"schema": Q.SCHEMA, "id": "q-pc-1", "pattern": P, "created": "2026-12-15T10:00:00Z", "machine": "pc", **q}
    assert Q.problems(entry) == []
    assert Q.problems({**entry, "recommendation": "upheld"}) == ["逐天题不带推荐:读不出的日子问的是他自己看图的判断,推荐等于替他挑"]
    for bad in ({"lines": []}, {"lines": [{"body": "x", "stretch": {"start": D[19]}}]}, {"marked": [D[21], D[20]]},
                {"feedback": "s-pc-1"}, {"features": []}):
        assert Q.problems({**entry, **bad})


# ───────────────────────── 要判的、材料、照结果办、计数 ─────────────────────────
OLD = {D[18]: [D[20], D[21]]}
NEW = {D[18]: [D[20], D[21], D[22], D[23]]}


def _mfile() -> Path:
    return mapping_mod.mapping_path(bo_only)


def _round(env) -> Path:
    env.write_mapping(session={"format": 2})
    env.app.buys["AAA"] = _buys(OLD)
    _save(env, _feature("w-pc-1", "放量", definition="阶跃那几天的量比之前一段大得多"),
          _fb("f-pc-1", "AAA", D[20], target="point", reference={"node": "bo", "spans": [[D[18], D[18]]]},
              note=store.lines_note([_line("阶跃放量不够", nodes=[("bo", [[D[18], D[18]]])],
                                           stretch={"start": D[19], "end": D[20]})]),
              lines=[_line("阶跃放量不够", nodes=[("bo", [[D[18], D[18]]])], stretch={"start": D[19], "end": D[20]})],
              nodes=["bo"]))
    R = env.round(f"{P}/2026-12-15-1.json")
    R.parent.mkdir(parents=True, exist_ok=True)
    L.freeze_round(P, R, cfg=env.cfg, registry=env.registry)
    env.app.buys["AAA"] = _buys(NEW)                     # 改 app:同一次形状上又挪出 D[22]、D[23]
    return R


def _facts(env, R) -> B.Facts:
    return B.gather(P, R, cfg=env.cfg, registry=env.registry)


def test_to_judge_material_and_question(env):
    """要判的日子是同一次形状上范围外新挪出来、谁都没判过的;材料带原话、阶段、现象时段、特征定义,不带条件与门槛;
    逐天题照标注备齐、不带推荐。"""
    R = _round(env)
    f = _facts(env, R)
    assert SD.to_judge(f) == {"f-pc-1": [D[21], D[22], D[23]]}
    state = store.read_annotations(env.cfg)["state"]
    pieces = SD.material(f, state, {})
    text = SD.render(pieces, app="bo_only", app_ver="v", look="look.py")
    for want in ("## f-pc-1（AAA）", "「阶跃放量不够」（阶段 bo；现象时段", "「放量」（w-pc-1）", "阶跃那几天的量比之前一段大得多",
                 f"要判的日子（3 天）", f"look.py bo_only AAA {D[20]} {D[23]}", "<!-- @done v -->"):
        assert want in text, want
    assert "门槛" not in text and "要 <=" not in text
    assert "他标的现象时段" in text and "你标的" not in text          # 材料给代理读:说「他」
    q = SD.day_question(f.feedback["f-pc-1"], D[22], state, rnd=R.stem)
    made = Q.place(R.parent.parent, P, q, machine="pc")
    assert "recommendation" not in made and made["features"][0]["definition"].startswith("阶跃那几天")
    assert made["lines"] == [{"body": "阶跃放量不够", "nodes": ["bo"], "stretch": {"start": D[19], "end": D[20]}}]


def test_apply_judges_asks_and_counts_match_the_ledger(env):
    """照判读结果办:带着 / 不带着记成 skill 判的(理由照写),读不出摆成不带推荐的逐天题,问读法的列出来;版本指纹对不上
    一处都不写。分方向计数的天数与账本里的逐天对得上;他在页面上改判之后那天不再计,另列成他改过判的。"""
    R = _round(env)
    f = _facts(env, R)
    state = store.read_annotations(env.cfg)["state"]
    text = (f"## f-pc-1\n- {D[21]}：带着 | 量和他标的那天一样小\n- {D[22]}：不带着 | 量够了\n"
            f"- {D[23]}：读不出 | 量在两者之间\n<!-- @done v1 -->\n")
    res = SD.parse_result(text)
    before = _mfile().read_bytes()
    with pytest.raises(SD.Refused, match="版本指纹"):
        SD.apply(f, res, app_ver="v2", mapping_file=_mfile(), state=state, machine="pc")
    with pytest.raises(SD.Refused, match="用不了.*随便写的一行.*一处都没写:重新备材料.*不手改结果文件"):
        SD.apply(f, SD.parse_result(text + "- 随便写的一行\n"), app_ver="v1", mapping_file=_mfile(), state=state,
                 machine="pc")
    with pytest.raises(SD.Refused, match="没有末行的版本指纹:多半没判完就停了.*重派"):      # 不说成判完又改了 app
        SD.apply(f, SD.parse_result(text.replace("<!-- @done v1 -->\n", "")), app_ver="v1", mapping_file=_mfile(),
                 state=state, machine="pc")
    assert _mfile().read_bytes() == before
    done = SD.apply(f, res, app_ver="v1", mapping_file=_mfile(), state=state, machine="pc", rnd=R.stem)
    assert done.judged == {"f-pc-1": {"upheld": [D[21]], "cleared": [D[22]]}}
    assert [(fid, d) for _q, fid, d in done.asked] == [("f-pc-1", D[23])] and not done.missing
    mine = _mine(_mfile())["f-pc-1"]
    assert {d: (v["value"], v.get("why")) for d, v in mine.items()} == {D[21]: ("upheld", "量和他标的那天一样小"),
                                                                       D[22]: ("cleared", "量够了")}
    asked = [q for q in Q.read(R.parent.parent, P).questions if q["type"] == Q.DAY]
    assert [(q["date"], "recommendation" in q) for q in asked] == [(D[23], False)]
    f = _facts(env, R)
    assert SD.to_judge(f) == {}                          # 判过的、摆着题的都不再要判:题等他答
    rows = SD.count(f, since=f.rounds[-1].backlog.get("at"))
    assert rows == [{"feedback": "f-pc-1", "symbol": "AAA", "upheld": [D[21]], "cleared": [D[22]], "asked": [D[23]],
                     "pending": [], "new": [D[21], D[22]], "changed": []}]
    assert sorted(rows[0]["upheld"] + rows[0]["cleared"]) == sorted(mine)          # 与账本对得上
    assert B.check(P, R, cfg=env.cfg, registry=env.registry).numbers["skill_days"] == rows
    _save(env, _day_reply("r-pc-1", "f-pc-1", D[22], "upheld"))                    # 他在页面上把 skill 判的不带改成还算
    f = _facts(env, R)
    assert SD.count(f) == [{"feedback": "f-pc-1", "symbol": "AAA", "upheld": [D[21]], "cleared": [], "asked": [D[23]],
                            "pending": [], "new": [],
                            "changed": [{"date": D[22], "skill": "cleared", "user": "upheld", "source": "page"}]}]
    lines = SD.count_lines(SD.count(f), lambda fid: fid)
    assert lines == [f"- f-pc-1：同一次形状上又买了 2 天，skill 照他标的那天比，判 1 天还带毛病（{D[21]}）、0 天不带、"
                     f"1 天读不出摆成了题；他改过判的 {D[22]}（skill cleared → 他 upheld，页面上）"]
    L.say(_mfile(), [f"days f-pc-1 {D[21]}"], "cleared", "这天其实不算", at="2026-12-15T07:00:00Z",  # 他在对话里改判
          evidence=L.DayEvidence(messages=(f"{D[21]} 这天其实不算",)))
    f = _facts(env, R)
    row = SD.count(f)[0]
    assert (row["upheld"], row["cleared"], row["changed"]) == ([], [], [
        {"date": D[21], "skill": "upheld", "user": "cleared", "source": "ledger"},
        {"date": D[22], "skill": "cleared", "user": "upheld", "source": "page"}])
    assert "他改过判的 " + f"{D[21]}（skill upheld → 他 cleared，对话里）" in SD.count_lines([row], str)[0]
    _save(env, _day_reply("r-pc-2", "f-pc-1", D[23], "cleared", question=asked[0]["id"]))   # 答了那道逐天题
    f = _facts(env, R)
    assert f.answer(asked[0]["id"]).value == "cleared"



@pytest.mark.parametrize("value", ["drop", "later"])
def test_a_day_question_he_dropped_is_not_judged_or_asked_again(env, value):
    """他对逐天题点了「不问了」或「先放着」:那天不再进要判的日子,下一次判读交回同一天也不再摆题(列成已经摆着)。"""
    R = _round(env)
    f = _facts(env, R)
    state = store.read_annotations(env.cfg)["state"]
    unread = SD.parse_result(f"## f-pc-1\n- {D[23]}：读不出 | 量在两者之间\n<!-- @done v -->\n")
    asked = SD.apply(f, unread, app_ver="v", mapping_file=_mfile(), state=state, machine="pc", rnd=R.stem).asked
    _save(env, {"kind": "reply", "id": "r-pc-1", "base": None,
                "value": {"id": "r-pc-1", "pattern": P, "question": asked[0][0], "value": value}})
    f = _facts(env, R)
    assert SD.to_judge(f) == {"f-pc-1": [D[21], D[22]]}
    again = SD.apply(f, unread, app_ver="v", mapping_file=_mfile(), state=state, machine="pc", rnd=R.stem)
    assert again.already == [("f-pc-1", D[23])] and not again.asked
    assert len([q for q in Q.read(R.parent.parent, P).questions if q["type"] == Q.DAY]) == 1

UNJUDGED_STOP = "skill 也没判"


@pytest.mark.parametrize("where", ["none", "judged", "question", "moved", "only"])
def test_handback_stops_days_nobody_judged(env, where):
    """交还前的检查第 12 项:同一次形状上这一版新挪出来、他没评过、skill 没判也没摆逐天题的日子 → 拦(这种反馈的状态是
    还没评、不算还在买,第 3、4 项管不到);判完(带着 / 不带着记账,读不出摆成逐天题)就过;有一道牵涉这条反馈的
    没答的题(如问读法后出的读法题)、这一轮挪出去了、只做一件事的一轮不拦。"""
    if where == "only":
        env.write_mapping(session={"format": 2})
        env.app.buys["AAA"] = _buys(OLD)
        _save(env, _fb("f-pc-1", "AAA", D[20], target="point", reference={"node": "bo", "spans": [[D[18], D[18]]]}))
        R = env.round(f"{P}/2026-12-15-1.json")
        R.parent.mkdir(parents=True, exist_ok=True)
        L.freeze_round(P, R, cfg=env.cfg, registry=env.registry, single_task="cut")
        env.app.buys["AAA"] = _buys(NEW)
    else:
        R = _round(env)
    f = _facts(env, R)
    assert SD.to_judge(f) == {"f-pc-1": [D[21], D[22], D[23]]}
    if where == "judged":
        text = (f"## f-pc-1\n- {D[21]}：带着 | 量一样小\n- {D[22]}：不带着 | 量够了\n- {D[23]}：读不出 | 两者之间\n"
                "<!-- @done v -->\n")
        SD.apply(f, SD.parse_result(text), app_ver="v", mapping_file=_mfile(),
                 state=store.read_annotations(env.cfg)["state"], machine="pc", rnd=R.stem)
    elif where == "question":
        placed(R.parent.parent, P, {"type": "reading", "topic": "你说的「阶跃放量不够」", "text": "说的是哪样?",
                                    "options": ["放量", "冲高"], "recommendation": "a", "symbol": "AAA", "date": D[20]},
               machine="pc")
    elif where == "moved":
        tool_bugs.record_moved_out(R.parent.parent, rnd=f"{P}/{R.stem}", step="第 3 步", place="f-pc-1",
                                   reason="判读交回的格式认不出", errors=["报错"], machine="pc")
    out = B.check(P, R, cfg=env.cfg, registry=env.registry)
    stop = [x for x in out.problems if UNJUDGED_STOP in x]
    if where == "none":
        assert stop == [f"反馈 f-pc-1（AAA {D[20]}「阶跃放量不够」）同一次形状上还有 3 天这一版在买、他没评过、skill 也没判"
                        f"（{D[21]}、{D[22]}、{D[23]}）:照 references/agents.md「逐天判读」用 days.py 判,读不出的摆成逐天题"]
    else:
        assert stop == []


def test_reading_rows_and_missing_days_are_listed(env):
    """问读法的不记不摆,列给会话;要判却没交回的、不在要判日子里的列出来。"""
    R = _round(env)
    f = _facts(env, R)
    state = store.read_annotations(env.cfg)["state"]
    res = SD.parse_result(f"## f-pc-1\n- {D[21]}：问读法 | 说了放量和冲高两样\n- {D[30]}：带着 | x\n<!-- @done v -->\n")
    done = SD.apply(f, res, app_ver="v", mapping_file=_mfile(), state=state, machine="pc")
    assert done.reading == [("f-pc-1", D[21], "说了放量和冲高两样")] and done.extra == [("f-pc-1", D[30])]
    assert done.missing == [("f-pc-1", D[22]), ("f-pc-1", D[23])] and not done.judged and not done.asked



def test_merge_several_results():
    """分份派的几份结果并成一份;同一天交回两次、几份版本指纹不一致都记成认不出(apply 因此一处都不写)。"""
    a = SD.parse_result(f"## f-pc-1\n- {D[21]}：带着 | x\n<!-- @done v -->\n")
    b = SD.parse_result(f"## f-pc-2\n- {D[22]}：不带着 | y\n<!-- @done v -->\n")
    m = SD.merge([a, b])
    assert m.rows == {"f-pc-1": [(D[21], "带着", "x")], "f-pc-2": [(D[22], "不带着", "y")]}
    assert m.done == "v" and not m.problems
    dup = SD.merge([a, SD.parse_result(f"## f-pc-1\n- {D[21]}：不带着 | z\n<!-- @done v -->\n")])
    assert dup.problems == [f"f-pc-1 {D[21]} 交回了两次"] and dup.rows["f-pc-1"] == [(D[21], "带着", "x")]
    mixed = SD.merge([a, SD.parse_result(f"## f-pc-2\n- {D[22]}：带着 | y\n<!-- @done w -->\n")])
    assert mixed.done is None and "版本指纹不一致" in mixed.problems[0]
    assert SD.merge([SD.parse_result(f"## f-pc-1\n- {D[21]}：带着 | x\n- {D[21]}：带着 | x\n")]).problems == [
        f"f-pc-1 {D[21]} 交回了两次"]

def test_days_cli(env, tmp_path, capsys, monkeypatch):
    """days.py:material 写材料、apply 照结果办、ask 手摆一道、count 打印分方向的天数。"""
    R = _round(env)
    cli = _cli("days")
    monkeypatch.setattr("path2_web.discovery.PatternRegistry", lambda pkg: env.registry)
    out_file = tmp_path / "material.md"
    assert cli.main(["material", str(R), "--out", str(out_file)], cfg=env.cfg) == 0
    assert "1 条反馈、3 天" in capsys.readouterr().out and "## f-pc-1" in out_file.read_text(encoding="utf-8")
    ver = app_ver(bo_only)
    result, part = tmp_path / "result.md", tmp_path / "result.2.md"             # 分两份派、一起给
    result.write_text(f"## f-pc-1\n- {D[21]}：带着 | 一样小\n<!-- @done {ver} -->\n", encoding="utf-8")
    part.write_text(f"## f-pc-1\n- {D[22]}：不带着 | 够了\n<!-- @done {ver} -->\n", encoding="utf-8")
    assert cli.main(["apply", str(R), str(result), str(part)], cfg=env.cfg) == 0
    out = capsys.readouterr().out
    assert "判了 2 天：还带毛病 1 天、不带 1 天" in out and f"要判却没交回的：f-pc-1 {D[23]}。只为这几条反馈重备材料" in out
    assert cli.main(["ask", str(R), "f-pc-1", D[21]], cfg=env.cfg) == 1           # 已判过的不摆
    assert "不在要判的日子里" in capsys.readouterr().out
    assert cli.main(["ask", str(R), "f-pc-1", D[23]], cfg=env.cfg) == 0
    assert "不带推荐" in capsys.readouterr().out
    assert cli.main(["count", str(R)], cfg=env.cfg) == 0
    assert (f"又买了 3 天，skill 照他标的那天比，判 1 天还带毛病（{D[21]}）、1 天不带（{D[22]}）、1 天读不出摆成了题；"
            f"其中这一轮判的 2 天" in capsys.readouterr().out)
