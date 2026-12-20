"""写进定义:起草题、他点「好」才写、会话代写的批次带标记、出处逐字核(票 12;spec §2.5,agent 默认 D11、D16、D32)。
全部在临时标注目录、临时轮次目录上做。

钉住的要求:
- 规则二(draft.py):起草的新句里有他没说过的字却没标「会话加」→ 拒(「几天之内」「大半」);出处原话在标注和这次
  对话记录里都找不到 → 拒(含逐字找到了、却不是出处写的那天说的);他点了「好」、出处逐字找得到、会话加的字都标了
  → 写成;
- 起草题(questions.py「起草题」):摆题前先过规则二,不过不摆;题里有新句、旧句、出处、会话加的字;作答只认
  approve;
- 会话代写的批次(store「会话代写的批次」):写的那一批带标记与题号;别的形状拒收;配置 drafted_legacy 点名的旧批次
  同样算;
- 改了什么(changes.pattern_changes):会话代写的那一批单列成 drafted,不算他的改动;同一个定义他先改、会话再写、
  他又改,他的两段照报;
- 定义逐行出处(authorship.line_authors):会话代写的行带题号,他后来改过的那一行算他写的;
- 开着的轮里也能写:写定义脚本不看轮次;
- 一道题几处:写第一处之前其余几处也都得写得了,有一处写不了就一处都不写(免得只写进他同意的一半)。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path

import pytest

from path2_web.annotation import authorship, changes, draft, store
from path2_web.annotation import questions as Q
from tests.path2_web import draft_helpers as H

_SCRIPTS = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"annotation_round_{name}", _SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


write_definition = _load("write_definition")
write_feature_definition = _load("write_feature_definition")
questions_cli = _load("questions")

DEF = "类似于跃迁函数走势\n注意新平台要缩量"
SAID = "阶跃以后几天就跌回去了，吃掉了涨幅，这种别买"         # 他在对话里说的(12-14)


@pytest.fixture(autouse=True)
def _no_session(monkeypatch):
    """不读跑测试那个 Claude Code 会话的对话记录:对话记录只用测试自己造的。"""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)


def _op(kind, oid, value, base=None):
    return {"kind": kind, "id": oid, "base": base, "value": value}


@pytest.fixture
def env(tmp_path):
    """临时标注目录:pattern new_step(定义 DEF)、特征 w-pc-1 派发(四段写法)、他的一条反馈 f-pc-2、一个样本 s-pc-3、
    一条他附了话的回答记录 r-pc-4;一份对话记录(他 12-14 说了 SAID);临时轮次目录。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(tmp_path / "rounds")}
    feature = "机构拉升后离场\n  出处：f-pc-2「拉升完就会套现离场」\n都要有：\n1. 套现离场\n  出处：f-pc-2「拉升完就会套现离场」"
    store.append_batch(cfg, [
        _op("pattern", "new_step", {"name": "new_step", "definition": DEF}),
        _op("feature", "w-pc-1", {"id": "w-pc-1", "name": "派发", "definition": feature}),
        _op("feedback", "f-pc-2", {"id": "f-pc-2", "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step",
                                   "app_ver": "0123456789abcdef", "start": "2024-03-04", "end": "2024-03-04",
                                   "target": "point", "source": "picked", "note": "拉升完就会套现离场",
                                   "reference": {"node": "step", "spans": [["2024-03-04", "2024-03-04"]]}}),
        _op("sample", "s-pc-3", {"id": "s-pc-3", "symbol": "AAPL", "date": "2024-02-21", "pattern": "new_step",
                                 "judgment": "pos", "members": [], "note": "阶跃后站稳三天才买"}),
        _op("reply", "r-pc-4", {"id": "r-pc-4", "pattern": "new_step", "question": "q-pc-99", "value": "later",
                                "note": "回吐超过一半就算派发"}),
    ])
    talk = H.transcript(tmp_path / "talk.jsonl", [("2026-12-13", "随便聊聊"), ("2026-12-14", SAID)])
    return {"cfg": cfg, "rounds": tmp_path / "rounds", "talk": talk, "tmp": tmp_path}


def _state(cfg):
    r = store.read_annotations(cfg)
    return r["state"], r["name_history"]["by_name"]


def _pattern_problems(env, text, sources, added=()):
    state, history = _state(env["cfg"])
    part = draft.build_part(state, draft.Target("pattern", "new_step"), text, sources=sources, added=added)
    return draft.problems(part, state, history=history, transcripts=[env["talk"]])


# ── 规则二 ──

def test_rule_two_unmarked_words_are_refused_marked_ones_pass(env):
    """拦:起草的定义句里有「几天之内」「大半」这类他没说过的字、却没标会话加;放:都标了。没改的旧字不看。"""
    text = DEF + "\n阶跃以后几天之内就跌回去了，吃掉了涨幅大半，这种别买"
    src = ["对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」"]
    assert _pattern_problems(env, text, src) == ["「之内」不在他的原话里，也没标会话加",
                                                 "「大半」不在他的原话里，也没标会话加"]
    assert _pattern_problems(env, text, src, added=["几天之内", "大半"]) == []
    assert _pattern_problems(env, text, src, added=["几天之内", "大半", "三成"]) == ["会话加的「三成」在新加、改了的字里找不到"]


def test_rule_two_a_single_shared_character_does_not_count_as_said(env):
    """新句里一个字碰巧也在原话里出现过不算他说过:至少 MIN_RUN 个字连着一起在原话里才算(「的」这种字到处都有)。"""
    text = DEF + "\n吃掉的涨幅"
    assert _pattern_problems(env, text, ["对话 2026-12-14「吃掉了涨幅」"]) == ["「的」不在他的原话里，也没标会话加"]


def test_rule_two_a_pure_deletion_still_needs_a_source(env):
    """只删字也要有出处:删掉一个「要」,新句里没有新字,意思却变了;没出处拦,有出处(逐字找得到)放。"""
    text = "类似于跃迁函数走势\n注意新平台缩量"
    assert _pattern_problems(env, text, []) == ["改了 pattern 定义，却没给出处：每处改动（删字也算）都要有他的原话撑着"]
    assert _pattern_problems(env, text, ["s-pc-3「阶跃后站稳三天才买」"]) == []


def test_rule_two_sources_must_be_found_verbatim_on_the_day_he_said_them(env):
    """拦:出处原话在标注和这次对话里都找不到;逐字找到了、却不是出处写的那天说的(出处日期写说这话的那天,不写记账
    那天)。放:页面上写的(反馈、样本、回答记录附的话)到标注里找得到。"""
    text = DEF + "\n回吐超过一半就算派发"
    assert _pattern_problems(env, text, ["r-pc-4「回吐超过一半就算派发」"]) == []
    got = _pattern_problems(env, text, ["对话 2026-12-14「回吐超过一半就算派发」"])
    assert len(got) == 1 and "逐字找不到" in got[0]
    got = _pattern_problems(env, DEF + "\n这种别买", ["对话 2026-12-13「这种别买」"])
    assert len(got) == 1 and "是 2026-12-14 说的，出处日期写成了 2026-12-13" in got[0]
    assert _pattern_problems(env, DEF + "\n阶跃后站稳三天才买", ["s-pc-3「阶跃后站稳三天才买」"]) == []
    assert _pattern_problems(env, DEF + "\n拉升完就会套现离场", ["f-pc-2「拉升完就会套现离场」"]) == []
    got = _pattern_problems(env, DEF + "\n拉升完就会套现离场", ["f-pc-9「拉升完就会套现离场」"])
    assert len(got) == 1 and "标注里没有反馈 f-pc-9" in got[0]
    assert _pattern_problems(env, DEF + "\n这种别买", []) == ["改了 pattern 定义，却没给出处：每处改动（删字也算）都要有他的原话撑着",
                                                              "「这种别买」不在他的原话里，也没标会话加"]


def test_rule_two_on_a_feature_definition_checks_each_new_item_against_its_own_sources(env):
    """特征定义:新加的条目只拿这一条自己的出处和会话加比;旧的条目不再核。"""
    state, history = _state(env["cfg"])
    cur = next(f for f in state["features"] if f["id"] == "w-pc-1")["definition"]
    added = cur + ("\n有一种就算：\n1. 阶跃以后几天之内就跌回去了\n"
                   "  出处：对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」")
    part = draft.build_part(state, draft.Target("feature", "派发", "w-pc-1"), added)
    assert draft.problems(part, state, history=history, transcripts=[env["talk"]]) == [
        "有一种就算 1：「之内」不在这一条的出处原话里，也没标会话加"]
    part = draft.build_part(state, draft.Target("feature", "派发", "w-pc-1"), added + "\n  会话加：几天之内")
    assert draft.problems(part, state, history=history, transcripts=[env["talk"]]) == []
    assert part["pieces"] == [{"at": "有一种就算 1", "new": "阶跃以后几天之内就跌回去了",
                               "sources": ["对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」"],
                               "added": ["几天之内"]}]


def test_pieces_show_new_and_replaced_lines(env):
    """摆给他看的几处:pattern 定义按行比,换掉的旧句与新句成一处,整行新加的只有新句。"""
    state, _ = _state(env["cfg"])
    part = draft.build_part(state, draft.Target("pattern", "new_step"), "类似于跃迁函数走势\n注意新平台要明显缩量\n再加一句")
    assert part["base"] == DEF and part["pieces"] == [{"old": "注意新平台要缩量", "new": "注意新平台要明显缩量\n再加一句"}]
    part = draft.build_part(state, draft.Target("pattern", "new_step"), "再加一句\n" + DEF)
    assert part["pieces"] == [{"new": "再加一句"}]


def test_pieces_of_a_new_feature_or_a_first_rewrite_go_entry_by_entry(env):
    """新建的特征、或旧写法第一次改成四段写法的,逐条比不了:旧全文一处 old,新版每一条一处 new,带这一条的出处与会话加。"""
    state, _ = _state(env["cfg"])
    text = ("机构拉升后离场\n  出处：f-pc-2「拉升完就会套现离场」\n都要有：\n1. 几天之内套现离场\n"
            "  出处：f-pc-2「拉升完就会套现离场」\n  会话加：几天之内")
    part = draft.build_part(state, draft.Target("feature", "离场"), text)
    assert part["pieces"] == [{"at": "释义", "new": "机构拉升后离场", "sources": ["f-pc-2「拉升完就会套现离场」"]},
                              {"at": "都要有 1", "new": "几天之内套现离场", "sources": ["f-pc-2「拉升完就会套现离场」"],
                               "added": ["几天之内"]}]
    _put(env["cfg"], "feature", "w-pc-9", {"id": "w-pc-9", "name": "离场", "definition": "拉升完就会套现离场"})
    state, _ = _state(env["cfg"])
    part = draft.build_part(state, draft.Target("feature", "离场", "w-pc-9"), text)
    assert part["pieces"][0] == {"old": "拉升完就会套现离场"} and [p["at"] for p in part["pieces"][1:]] == ["释义", "都要有 1"]


# ── 起草题 ──

def _place(env, *argv) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = questions_cli.main(["place", "new_step", "--type", "draft", "--rounds-dir", str(env["rounds"]),
                                   "--annotation-dir", env["cfg"]["annotation_dir"], *argv])
    return code, buf.getvalue()


def _spec(env, text: str, **extra) -> str:
    (env["tmp"] / "new.txt").write_text(text, encoding="utf-8")
    spec = {"topic": "你 12-14 说的「这种别买」写进定义",
            "parts": [{"pattern": "new_step", "file": str(env["tmp"] / "new.txt"), **extra}]}
    path = env["tmp"] / "draft.yaml"
    path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")       # JSON 也是合格的 YAML
    return str(path)


def test_cli_places_a_draft_only_after_rule_two(env):
    """摆题前先过规则二:不过不摆、一个文件都不写;过了摆下,题里有新句、旧句、出处、会话加的字和核对话出处的对话记录。"""
    text = "类似于跃迁函数走势\n注意新平台要缩量，阶跃以后几天之内就跌回去了的别买"
    src = ["对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」"]
    code, out = _place(env, "--draft", _spec(env, text, sources=src), "--transcript", str(env["talk"]))
    assert code == 1 and "没摆：" in out and "「之内」不在他的原话里" in out and "「的」不在他的原话里" in out
    assert not env["rounds"].exists()
    code, out = _place(env, "--draft", _spec(env, text, sources=src, added=["几天之内", "的"]),
                       "--transcript", str(env["talk"]))
    assert code == 0 and "摆好了" in out and "pattern「new_step」1 处改动" in out, out
    q = Q.read(env["rounds"]).questions[0]
    assert q["type"] == "draft" and q["transcripts"] == [str(env["talk"].resolve())]
    assert q["parts"][0]["pieces"] == [{"old": "注意新平台要缩量",
                                        "new": "注意新平台要缩量，阶跃以后几天之内就跌回去了的别买"}]
    assert q["parts"][0]["sources"] == src and q["parts"][0]["added"] == ["几天之内", "的"]


def test_cli_draft_refuses_internal_words_in_what_the_session_wrote(env):
    """起草题题面里会话写的字(关于哪件事、会话加的那几段)查到内部词拒摆、一个文件也不写(票 10);pattern 名不拦。"""
    text = "类似于跃迁函数走势\n注意新平台要缩量，阶跃以后几天之内就跌回去了的别买"
    src = ["对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」"]
    path = _spec(env, text, sources=src, added=["几天之内", "的"])
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    Path(path).write_text(json.dumps({**spec, "topic": "照 by_session 记的「这种别买」写进 new_step 的定义"},
                                     ensure_ascii=False), encoding="utf-8")
    code, out = _place(env, "--draft", path, "--transcript", str(env["talk"]))
    assert code == 1 and "没摆：题面里查到内部词：" in out and "by_session" in out and "new_step" not in out, out
    assert not env["rounds"].exists()
    Path(path).write_text(json.dumps({**spec, "topic": "你 12-14 说的「这种别买」写进 new_step 的定义"},
                                     ensure_ascii=False), encoding="utf-8")
    code, out = _place(env, "--draft", path, "--transcript", str(env["talk"]))
    assert code == 0 and "摆好了" in out, out


def test_draft_question_shape_and_answers(env):
    """起草题的形状:pattern 那一处不带 feature、特征那一处不带出处与会话加;作答 approve / reject 是回答记录。"""
    state, _ = _state(env["cfg"])
    good = draft.build_part(state, draft.Target("pattern", "new_step"), DEF + "\n这种别买", sources=["x「这种别买」"])
    q = H.place(env["rounds"], [good])
    assert Q.unapproved(store.read_annotations(env["cfg"]), q) == f"起草题 {q['id']} 他还没答"
    H.answer(env["cfg"], q, "later")
    assert "先放着" in Q.unapproved(store.read_annotations(env["cfg"]), q)
    bad = [{**good, "feature": "w-pc-1"}, {**good, "pieces": []}, {**good, "target": "box"},
           {**good, "pieces": [{"at": "x"}]}]
    feat = draft.build_part(state, draft.Target("feature", "派发", "w-pc-1"), "甲")
    bad.append({**feat, "sources": ["x「y」"]})
    for p in bad:
        with pytest.raises(Q.Refused):
            Q.place(env["rounds"], "new_step", {"type": "draft", "topic": "t", "parts": [p]}, machine="pc")
    q2 = H.place(env["rounds"], [good])
    H.answer(env["cfg"], q2, "approve")
    r = store.read_annotations(env["cfg"])
    assert Q.unapproved(r, q2) is None and Q.answers(r)[("new_step", q2["id"])].value == "approve"


# ── 写:带标记、开着的轮里也能写 ──

def _write(cfg, *argv) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = write_definition.main(list(argv), cfg=cfg)
    return code, buf.getvalue()


def test_write_while_a_round_is_open_marks_the_batch(env):
    """开着的轮(定格了、还没交还)里,他在答题那一步点了「好」的起草题同一轮就写:写定义脚本不看轮次;写的那一批带
    会话代写的标记与题号,状态里列在 drafted。他点了「好」、出处逐字找得到、会话加的字都标了 → 写成。"""
    cfg, rounds = env["cfg"], env["rounds"]
    (rounds / "new_step").mkdir(parents=True)
    (rounds / "new_step" / "2026-12-14-1.json").write_text("{}", encoding="utf-8")     # 定格了、还没交还的一轮
    text = DEF + "\n阶跃以后几天之内就跌回去了，这种别买"
    qid = H.approved(cfg, rounds, "pattern", "new_step", text, added=["之内"], transcripts=[env["talk"]],
                     sources=["对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」"])
    code, out = _write(cfg, "new_step", "--question", qid, "--rounds-dir", str(rounds), "--write")
    assert code == 0 and "会话代写、起草题" in out, out
    drafted = store.read_annotations(cfg)["state"]["drafted"]
    assert [(d["question"], d["kind"], d["id"], d["before"]["definition"], d["after"]["definition"])
            for d in drafted] == [(qid, "pattern", "new_step", DEF, text)]


def test_write_rechecks_rule_two_at_write_time(env):
    """写入当时再核一遍:摆题之后对话记录没了(cc 定期清理),出处找不到,照拦。"""
    cfg, rounds = env["cfg"], env["rounds"]
    text = DEF + "\n这种别买"
    qid = H.approved(cfg, rounds, "pattern", "new_step", text, sources=["对话 2026-12-14「这种别买」"],
                     transcripts=[env["talk"]])
    env["talk"].unlink()
    before = sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir())
    code, out = _write(cfg, "new_step", "--question", qid, "--rounds-dir", str(rounds), "--write")
    assert code == 1 and "规则二没过" in out and "没给对话记录" in out
    assert sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir()) == before


def _write_feature(cfg, *argv) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = write_feature_definition.main(list(argv), cfg=cfg)
    return code, buf.getvalue()


def test_a_draft_with_several_parts_is_written_whole_or_not_at_all(env):
    """一道题两处(pattern 定义、特征定义),他一起点的「好」:点了之后他在页面上又改了特征那一处,写 pattern 那一处也拦、
    一个字不写;没改过的,先写 pattern 那一处,再写特征那一处时不再核已经照这道题写进去的那一处,两处都写成。"""
    cfg, rounds = env["cfg"], env["rounds"]
    feature = (H.part(cfg, "feature", "派发", "x")["base"] + "\n有一种就算：\n1. 阶跃以后几天之内就跌回去了\n"
               "  出处：对话 2026-12-14「阶跃以后几天就跌回去了，吃掉了涨幅，这种别买」\n  会话加：几天之内")
    parts = [H.part(cfg, "pattern", "new_step", DEF + "\n这种别买", sources=["对话 2026-12-14「这种别买」"]),
             H.part(cfg, "feature", "派发", feature)]
    q = H.place(rounds, parts, transcripts=[env["talk"]])
    H.answer(cfg, q)
    args = ("--question", q["id"], "--rounds-dir", str(rounds), "--write")
    state = store.read_annotations(cfg)["state"]
    pai = next(f for f in state["features"] if f["id"] == "w-pc-1")
    _put(cfg, "feature", "w-pc-1", {**pai, "definition": pai["definition"] + "\n例图（算）：\nAAPL 2024-03-04～2024-03-08"})
    before = sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir())
    code, out = _write(cfg, "new_step", *args)
    assert code == 1 and "同一道题里另有写不了的" in out and "照现在的定义把几处重新起草" in out and "同一道题里的另一处（feature 派发）：起草之后这个定义又改过" in out
    assert sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir()) == before

    q = H.place(rounds, [H.part(cfg, "pattern", "new_step", DEF + "\n这种别买", sources=["对话 2026-12-14「这种别买」"]),
                         H.part(cfg, "feature", "派发", feature + "\n例图（算）：\nAAPL 2024-03-04～2024-03-08")],
                transcripts=[env["talk"]])
    H.answer(cfg, q)
    args = ("--question", q["id"], "--rounds-dir", str(rounds), "--write")
    code, out = _write(cfg, "new_step", *args)
    assert code == 0 and "会话代写、起草题" in out, out
    code, out = _write_feature(cfg, "派发", *args)
    assert code == 0 and "会话代写、起草题" in out, out
    assert [(d["question"], d["kind"], d["id"]) for d in store.read_annotations(cfg)["state"]["drafted"]] == [
        (q["id"], "pattern", "new_step"), (q["id"], "feature", "w-pc-1")]


def test_ledger_shows_draft_answers_as_page_values_and_ignores_them_for_status(env):
    """账本(票 08)读到起草题的 approve / reject:按题号当页面上的作答列出(show 看得到),不进反馈状态;旧格式、
    新格式会话段都一样,不报错。"""
    from path2_web.annotation import ledger
    cfg, rounds = env["cfg"], env["rounds"]
    part = H.part(cfg, "pattern", "new_step", DEF + "\n这种别买", sources=["对话 2026-12-14「这种别买」"])
    q1, q2 = H.place(rounds, [part]), H.place(rounds, [part])
    H.answer(cfg, q1, "approve")
    H.answer(cfg, q2, "reject", note="别加")
    r = store.read_annotations(cfg)
    got = {k: (v.value, v.quote) for k, v in ledger.page_values(r, "new_step").items() if k != "answer q-pc-99"}
    assert got == {f"answer {q1['id']}": ("approve", None), f"answer {q2['id']}": ("reject", "别加")}
    snapshot = {"seen": {"pc": 1}, "samples": []}
    for session in ({"snapshot": snapshot}, {"format": 2, "snapshot": snapshot}):
        assert ledger.status_inputs(session, r, "new_step") == ({}, {})


# ── 存储:会话代写的批次 ──

def test_store_marker_shape(env):
    """只有一种形状:一条操作、改 pattern 或特征、不删、题号写法对;别的拒收(bad_drafted)。文件里写坏的整个目录报错。"""
    cfg = env["cfg"]
    r = store.read_annotations(cfg)
    assert "drafted" not in r["state"]                                    # 没用到时不出这个键
    ok = _op("pattern", "new_step", {"name": "new_step", "definition": "改"}, r["revs"]["pattern"]["new_step"])
    for ops, qid in (([ok, _op("feature", "w-pc-9", {"id": "w-pc-9", "name": "甲"})], "q-pc-1"),
                     ([_op("sample", "s-pc-3", None, r["revs"]["sample"]["s-pc-3"])], "q-pc-1"),
                     ([{**ok, "value": None}], "q-pc-1"), ([ok], "q1")):
        with pytest.raises(store.BatchRejected) as e:
            store.append_batch(cfg, ops, drafted=qid)
        assert [x["code"] for x in e.value.reasons] == ["bad_drafted"]
    name = store.append_batch(cfg, [ok], drafted="q-pc-1")
    assert store.batch_changes(cfg, name[:-5])["drafted"] == "q-pc-1"
    path = Path(cfg["annotation_dir"]) / name
    doc = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**doc, "drafted": {"question": "q-pc-1", "by": "x"}}), encoding="utf-8")
    with pytest.raises(store.AnnotationFileError, match="drafted 应为"):
        store.read_annotations(cfg)


def test_legacy_batches_named_in_the_config_count_as_drafted(env):
    """标记出现之前会话代写的批次:配置 drafted_legacy 点名的、形状合格的算会话代写(题号为 None);点名的不是写定义
    那种批次、或本机没有的,不算。"""
    cfg = env["cfg"]
    r = store.read_annotations(cfg)
    name = store.append_batch(cfg, [_op("pattern", "new_step", {"name": "new_step", "definition": DEF + "\n甲"},
                                        r["revs"]["pattern"]["new_step"])])[:-5]
    first = sorted(p.name for p in Path(cfg["annotation_dir"]).iterdir())[0][:-5]    # 一批好几条操作的
    st = store.read_annotations({**cfg, "drafted_legacy": [name, first, "pc-20990101T000000.000Z-99"]})["state"]
    assert [(d["batch"], d["question"]) for d in st["drafted"]] == [(name, None)]
    assert authorship.line_authors(st) == {("pattern", "new_step"): [None, None, {"question": None}]}
    with pytest.raises(ValueError, match="drafted_legacy"):
        store.read_annotations({**cfg, "drafted_legacy": name})


# ── 改了什么单列、定义逐行出处 ──

def _put(cfg, kind, oid, value, drafted=None):
    r = store.read_annotations(cfg)
    store.append_batch(cfg, [_op(kind, oid, value, r["revs"].get(kind, {}).get(oid))], drafted=drafted)


def _seen(cfg) -> dict:
    return {m: v["through"] for m, v in store.read_annotations(cfg)["machines"].items()}


def test_changes_list_drafted_batches_apart_from_his_edits(env):
    """「上一轮以来他改了什么」:会话代写的每一批单列一项 drafted(题号、批次、改了哪个定义、那一批的改动),不算他的
    改动;他先改、会话再写、他又改的同一个定义,他的两段照报。会话新建的特征只在 drafted 里。"""
    cfg = env["cfg"]
    seen = _seen(cfg)
    _put(cfg, "pattern", "new_step", {"name": "new_step", "definition": "类似于跃迁函数走势\n注意新平台要明显缩量"})
    _put(cfg, "pattern", "new_step", {"name": "new_step", "definition": "类似于跃迁函数走势\n注意新平台要明显缩量\n别买"},
         "q-pc-7")
    _put(cfg, "feature", "w-pc-9", {"id": "w-pc-9", "name": "回吐", "definition": "吐回一半"}, "q-pc-7")
    _put(cfg, "pattern", "new_step", {"name": "new_step", "definition": "像跃迁函数\n注意新平台要明显缩量\n别买"})
    old, new = store.read_annotations(cfg, as_of=seen)["state"], store.read_annotations(cfg)["state"]
    got = changes.pattern_changes(old, new, "new_step")
    assert [(c["kind"], c["id"], c["change"]) for c in got if c["kind"] != "drafted"] == [
        ("pattern", "new_step", "definition"), ("pattern", "new_step", "definition")]
    drafted = [c for c in got if c["kind"] == "drafted"]
    assert [(c["id"], c["target"], c["of"]) for c in drafted] == [("q-pc-7", "pattern", "new_step"),
                                                                    ("q-pc-7", "feature", "w-pc-9")]
    assert [x["change"] for x in drafted[1]["items"]] == ["added", "definition"]
    assert changes.pattern_changes(new, new, "new_step") == []             # 下一次定格之后不再报
    from path2_web.annotation.revision import _digest_changes
    sec = _digest_changes(old, new, "new_step")                           # 摘要那一节:代写的那批写明是哪个定义
    assert "- 会话代写（起草题 `q-pc-7`）：pattern `new_step`、特征 `w-pc-9` 回吐 的定义" in sec


def test_line_authors_follow_later_edits(env):
    """页面上的定义看得出每一行是谁写的:会话代写的行带题号;他后来改了字的那一行算他写的;没被会话代写过的定义不出现。"""
    cfg = env["cfg"]
    _put(cfg, "pattern", "new_step", {"name": "new_step", "definition": DEF + "\n别买\n再等等"}, "q-pc-7")
    st = store.read_annotations(cfg)["state"]
    q7 = {"question": "q-pc-7"}
    assert authorship.line_authors(st) == {("pattern", "new_step"): [None, None, q7, q7]}
    _put(cfg, "pattern", "new_step", {"name": "new_step", "definition": "他补一句\n" + DEF + "\n别买\n再等两天"})
    st = store.read_annotations(cfg)["state"]
    assert authorship.line_authors(st) == {("pattern", "new_step"): [None, None, None, q7, None]}
