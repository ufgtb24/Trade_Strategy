"""四种对话(客服、维修窗口、标注对话、普通对话)各记一条存成什么、打印什么;客服的登记、一次摆出还没问过的几件。

和 test_annotation_fix_window.py 用同一套假的 home 目录与临时仓库(绝不真弹窗、不碰真对话,见那边开头)。每次收到他的话时跑的钩子在
test_annotation_fix_hook.py。
"""
from __future__ import annotations

import importlib.util
import json
import re

import pytest

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb
from tests.path2_web.test_annotation_fix_window import (  # noqa: F401  home、repo、cli 是 fixture
    REPO, _alive, _board, _now, _own, _said, _skill, _transcript, cli, home, repo)

MARK, DESK, FIX, TALK = (f"{n}0000000-aaaa-bbbb-cccc-000000000000" for n in "1234")
PIDS = {MARK: 40, DESK: 41, FIX: 42, TALK: 43}                    # _alive 从 40 起按次序给
OPTIONS = ("1. **现在修**：交给维修窗口去改，你接着标\n2. **先攒着**：等你说「一起修」才修（不回就是攒着）\n3. **撤销**：不记了\n")
SOCK = re.compile(r"cc-socks/(\d+)\.sock")


@pytest.fixture
def bug(repo, monkeypatch):
    """tool_bug.py 的 main:轮次目录与主目录都是临时的,机器名 pc。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc"})
    spec = importlib.util.spec_from_file_location("_tool_bug", REPO / ".claude/skills/annotation-round/scripts/tool_bug.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def four(repo, home):
    """四种对话都开着,客服、维修窗口登记过;标注对话调过 annotation-round。"""
    _transcript(home, MARK, _skill("a", None, "正文", name="annotation-round"))
    for s in (DESK, FIX, TALK):
        _transcript(home, s)
    F.register(repo, DESK, "测试", kind=tb.DESK)
    F.register(repo, FIX, "测试")
    _alive(home, (MARK, "busy"), (DESK, "idle", "我的客服"), (FIX, "busy", "修着的"), (TALK, "busy"))


def _run(mod, capsys, *args, code=0) -> str:
    capsys.readouterr()
    got = mod.main(list(args))
    out = capsys.readouterr().out
    assert got == code, out
    return out


def _say(bug, capsys, what="拨不到 1-31", *more) -> tuple[dict, str]:
    """记一条,返回(存下的那条, 打印的)。"""
    out = _run(bug, capsys, "said", "--round", "r", "--step", "s", "--quote", "原话", "--summary", what, *more)
    return tb.get(tb.rounds_dir_of(tb.main_checkout(None)), out.split("记下：")[1].split()[0]), out


# ---------------------------------------------------------------- 是哪一种

def test_which_of_the_four_it_is(repo, home, four):
    """依次认,先中先算:登记过的客服里又调过 annotation-round,仍是客服;找不到对话记录的算标注对话。客服的登记不进维修窗口的名单。"""
    assert {s: F.kind_of(s, repo) for s in (DESK, FIX, MARK, TALK)} == {DESK: "desk", FIX: "repair", MARK: "marking", TALK: "other"}
    assert F.kind_of("没有记录的", repo) == F.kind_of(None, repo) == "marking"
    for s in (DESK, FIX):
        _transcript(home, s, _skill("a", None, "正文", name="annotation-round"))
    assert (F.kind_of(DESK, repo), F.kind_of(FIX, repo)) == ("desk", "repair")
    assert F.registered(repo) == {FIX} and DESK not in _board(repo).windows


def test_an_agreed_window_that_was_closed_is_no_longer_one(repo, home):
    """他同意当维修窗口的那个,关了再接着开,是普通对话。"""
    _transcript(home, TALK)
    F.register(repo, TALK, "他同意的", 40)
    _alive(home, (TALK, "idle"))
    assert F.kind_of(TALK, repo) == "repair"
    _alive(home, (FIX, "idle"), (TALK, "idle"))                    # 换了进程
    assert F.kind_of(TALK, repo) == "other"


# ---------------------------------------------------------------- 各记一条

def test_what_the_desk_records(bug, repo, four, monkeypatch, capsys):
    """客服:先攒着、写上问过了,打印三个选项;不写 raised(那是开轮前问过的意思)。早先攒着、问过的几件一起带上,没问过的不带。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    _said(repo, "标注那边记的", aside=True)
    e, out = _say(bug, capsys)
    assert e["by"] == "desk" and e["aside"] and e["offered"] and e["session"] == DESK and not {"window", "raised"} & e.keys()
    assert "原样贴在回话末尾（" in out and f"📝 **记下了，还没修**：拨不到 1-31\n{OPTIONS}他选 1、说修：{F.OPEN} {e['id']}\n" in out
    assert not SOCK.search(out)
    second, out = _say(bug, capsys, "没有 undo")
    assert "**现在修，攒着的 1 件也一起**（「拨不到 1-31」）" in out and f"{F.OPEN} {e['id']} {second['id']}（" in out


def test_he_says_fix_at_the_desk(bug, repo, four, monkeypatch, capsys):
    """客服带 --fix:交给维修窗口,发给它的话打印出来;客服自己不认。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    e, out = _say(bug, capsys, "拨不到 1-31", "--fix")
    assert e["by"] == "desk" and e["window"]["session"] == FIX and not {"aside", "offered"} & e.keys()
    assert "📝 **记下了，已经交给「修着的」**：拨不到 1-31。" in out and SOCK.findall(out) == [str(PIDS[FIX])] and "先攒着**" not in out


@pytest.mark.parametrize("me, by, told", [(FIX, "repair", "归这个窗口了\n"), (TALK, "other", "归这个对话了，在这里改。")])
def test_what_a_repair_window_and_an_ordinary_talk_record(bug, repo, four, monkeypatch, capsys, me, by, told):
    """维修窗口、普通对话:直接归它,不问、不发消息。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    e, out = _say(bug, capsys)
    assert e["by"] == by and e["window"]["session"] == me and not {"aside", "offered", "raised"} & e.keys()
    assert told in out and "📝" not in out and not SOCK.search(out)


def test_the_marking_talk_asks_for_now(bug, repo, four, monkeypatch, capsys):
    """标注对话还自己摆三个选项,所以也写上问过了:客服不再问一遍。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, out = _say(bug, capsys)
    assert e["by"] == "marking" and e["aside"] and e["offered"] and e["raised"] and OPTIONS in out
    assert F.unoffered(_board(repo)) == []


def test_what_he_put_down_is_still_asked_about_before_a_round(bug, repo, four, monkeypatch, capsys):
    """问过他修不修以后,他因此放下的事开轮前照样问:两样分开记。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--held", "CBUS 拨到 01-31")
    held = _said(repo, "标注那边记的", aside=True, held="VERU 那条反馈挂 new_plat")
    _run(bug, capsys, "offer")
    assert _now(repo, held)["offered"] and "raised" not in _now(repo, held)
    text = "\n".join(F.before_opening(_board(repo), "p", repo=lambda: repo, transcript=None, last_round=None))
    assert "有 2 件要先弄好" in text and "CBUS 拨到 01-31" in text and "VERU 那条反馈挂 new_plat" in text


def test_changing_his_mind_counts_as_asked(bug, repo, four, monkeypatch, capsys):
    """他说了修又改口攒着的,不再当成没问过。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--fix")
    out = _run(bug, capsys, "update", e["id"], "--aside")
    assert _now(repo, e)["offered"] and F.unoffered(_board(repo)) == [] and [x["id"] for x in F.piled(_board(repo))] == [e["id"]]
    assert SOCK.findall(out) == [str(PIDS[FIX])]                       # 正在改的,叫维修窗口停手


# ---------------------------------------------------------------- 客服开场

def test_what_was_noted_while_the_desk_was_closed_is_all_put_to_him(bug, cli, repo, home, monkeypatch, capsys):
    """客服关着时标注对话记了两件:再开客服,登记、列出来,一次摆出两件,各能单点。他只要一件,另一件攒着。"""
    a, b = _said(repo, "拨不到 1-31", aside=True), _said(repo, "存过了 save 还能点", aside=True)
    _transcript(home, DESK)
    F.register(repo, FIX, "测试")
    _alive(home, (DESK, "busy"), (FIX, "idle"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    out = _run(bug, capsys, "desk")
    assert out.startswith("登记了：这个对话是客服。\n没修的 2 条\n")
    assert f"还没问过他修不修的 2 条（{a['id']} {b['id']}）：先查原因、写进记录，再跑 {F.BUG} offer 一次摆给他" in out
    assert "攒着的，他说修" not in out
    out = _run(bug, capsys, "offer")
    assert ("📝 **记下了 2 件，还没修**：\n- **A** 拨不到 1-31\n- **B** 存过了 save 还能点\n\n"
            "1. **现在修**：都交给维修窗口去改，你接着标；只修其中几件，回「修 A」这样\n2. **先攒着**：等你说「一起修」才修（不回就是攒着）\n"
            "3. **撤销**：不记了；只撤其中几件，回「撤 A」这样\n") in out
    assert f"他选 1、说修：{F.OPEN} {a['id']} {b['id']}（他只要其中几件的，只写那几件）\n" in out and f"；B 是 {b['id']}\n" in out
    assert _run(bug, capsys, "offer") == "没有还没问过他的\n" and "还没问过他修不修的" not in _run(bug, capsys, "list", "--open")
    assert cli.main(["open", b["id"]]) == 0 and _now(repo, b)["window"]["session"] == FIX and [e["id"] for e in F.piled(_board(repo))] == [a["id"]]


def test_which_ones_have_not_been_put_to_him(bug, cli, repo, four, monkeypatch, capsys):
    """脚本数出来的、挪出这一轮的,没归过谁就算没问过(会话自己先放下、写了缘由的也算);写了缘由的攒着的、归过窗口的、拆成票的、修好了的不算。问过以后和
    他说的一样:早先攒着、问过的一起带上;不回就是攒着,维修窗口不顺手认走;他说「一起修」都带上;说了修、窗口又关了,算断了的。"""
    rounds, where = tb.rounds_dir_of(repo), dict(rnd="p/2026-12-18-1", step="第 4 步", machine="pc")
    counted = tb.record_counted(rounds, place="p 计数 open_questions", text="连着两轮涨", **where)
    moved, taken = (tb.record_moved_out(rounds, place=f"question:q-{i}", reason="检查判错了", errors=["报错"], **where) for i in (1, 2))
    _run(bug, capsys, "update", moved["id"], "--aside", "--note", "先问他修不修")
    _own(repo, taken, FIX)
    old = _said(repo, "早先攒着、问过的", aside=True, offered=True)
    tb.put(rounds, [_said(repo, "在走 wayfinder 的")["id"]], aside=f"{old['created']} 在走 wayfinder")
    tb.put(rounds, [_said(repo, "拆成票的")["id"]], tickets={"dir": ".scratch/x-implementation", "machine": "pc"})
    tb.update(rounds, _said(repo, "修好了的", aside=True)["id"], machine="pc", status=tb.FIXED)
    mine = _said(repo, "标注那边记的", aside=True)
    new = {e["id"] for e in (counted, moved, mine)}
    assert {e["id"] for e in F.unoffered(_board(repo))} == new
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    out = _run(bug, capsys, "offer")
    assert "**现在修，攒着的 1 件也一起**（「早先攒着、问过的」）：都交给维修窗口去改" in out and out.count("\n- **") == 3
    assert set(re.search(r" open (.*)（", out)[1].split()) == new | {old["id"]}
    assert {e["id"] for e in F.piled(_board(repo))} == new | {old["id"]}
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
    _run(cli, capsys, "here")
    assert not any("window" in _now(repo, e) for e in (counted, moved, mine))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert cli.main(["open", counted["id"]]) == 0 and _now(repo, counted)["window"]["session"] == FIX
    b = F.look(rounds, lambda: repo, "pc", {})
    assert counted["id"] in {e["id"] for e in b.loose}


def test_only_one_desk_at_a_time(bug, repo, home, monkeypatch, capsys):
    """开着一个客服,第二个登记不上,告诉他去哪个;关了的不占名额,再接着开那段对话仍认得出是客服。自己再跑一次不碍事。"""
    second = TALK
    for s in (DESK, second):
        _transcript(home, s)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    _alive(home, (DESK, "busy", "我的客服"))
    assert [_run(bug, capsys, "desk") for _ in range(2)] == [
        f"登记了：这个对话是客服。\n没修的 0 条\n维修窗口一个也没开：要修就跑 {F.OPEN} <编号>…，它自己弹一个。「做大件」窗口没开\n"] * 2
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", second)
    _alive(home, (DESK, "idle", "我的客服"), (second, "busy"))
    assert _run(bug, capsys, "desk", code=1).startswith("没登记：客服已经开着一个（「我的客服」窗口）。告诉他：请到那边说")
    assert F.kind_of(second, repo) == "other"
    _alive(home, (second, "busy"))
    _run(bug, capsys, "desk")
    assert F.kind_of(second, repo) == F.kind_of(DESK, repo) == "desk"
    _alive(home, (DESK, "busy"), (second, "idle"))                       # 旧的又接着开了:认后登记的那个
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert "客服已经开着一个（「客服」窗口）" in _run(bug, capsys, "desk", code=1)
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    assert "查不到现在开着哪些对话" in _run(bug, capsys, "desk", code=1)


def test_the_other_kinds_do_not_become_the_desk(bug, repo, four, home, monkeypatch, capsys):
    """标注对话、维修窗口、手上还有在改的普通对话里打了命令:不登记,请他另开一个(当了客服,手上那件就没有人改、也交不出去)。只是找不到
    对话记录的,登记得上。"""
    _alive(home, (MARK, "busy"), (FIX, "busy"), (TALK, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, _ = _say(bug, capsys)
    for me, why in ((MARK, "在走标注流程"), (FIX, "是维修窗口"), (TALK, "手上还有在改的毛病")):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
        assert f"没登记：这个对话{why}，当不了客服。告诉他：请另开一个对话打 `/annotation-support`" in _run(bug, capsys, "desk", code=1)
    assert [F.registered_as(repo, s) for s in (MARK, FIX, TALK)] == [None, "repair", None]
    tb.update(tb.rounds_dir_of(repo), e["id"], machine="pc", status=tb.FIXED)
    (home / ".claude/projects/-some-dir" / f"{TALK}.jsonl").unlink()
    _run(bug, capsys, "desk")
    assert F.registered_as(repo, TALK) == "desk"


@pytest.mark.parametrize("kind, name", [(tb.DESK, F.DESK_NAME), (tb.REPAIR, F.NAME), (tb.REPAIR, "另起的名字"), (None, F.BIG)])
def test_a_window_that_did_not_come_up_keeps_its_kind(repo, home, kind, name):
    """没弹成的,给他粘贴的那一行换一个编号,登记成同一种;看登记、不看名字。没登记过的不带编号。"""
    was = "50000000-aaaa-bbbb-cccc-000000000000"
    if kind:
        F.register(repo, was, "脚本弹出来的", kind=kind)
    (home / "up").unlink()
    line = L._pop(repo, ["--session-id", was, "--name", name, "/x"], was)
    new = re.search(rf"claude (?:--session-id (\S+) )?--name '{name}' /x`", line)[1]
    assert new != was and F.registered_as(repo, new) == kind and bool(new) == bool(kind)


def test_the_desk_is_told_when_its_rules_are_old(bug, repo, home, monkeypatch, capsys):
    """跑清单时手上的说明旧了,叫它重读(只有他打命令才调得起,会话自己调不了);annotation-round 旧没旧不管它的事。"""
    f = repo / ".claude/skills/annotation-support/SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\nname: x\n---\n\n新的\n", encoding="utf-8")
    F.register(repo, DESK, "测试", kind=tb.DESK)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    for body, old in (("新的", False), ("旧的", True)):
        _transcript(home, DESK, _skill("a", None, body, name="annotation-support"))
        assert ("你手上的说明旧了：先重读 .claude/skills/annotation-support/SKILL.md" in _run(bug, capsys, "list", "--open")) == old


# ---------------------------------------------------------------- 单向

@pytest.mark.parametrize("me", [MARK, DESK])
def test_nothing_is_ever_sent_to_the_marking_talk(bug, cli, repo, four, monkeypatch, capsys, me):
    """各条命令打印的收信地址只有维修窗口的。"""
    rules = repo / ".claude/skills/annotation-round/SKILL.md"
    rules.parent.mkdir(parents=True)
    rules.write_text("---\nname: x\n---\n\n正文\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    out = [_say(bug, capsys, "一")[1], _say(bug, capsys, "二", "--fix")[1]]
    one, two = tb.read(tb.rounds_dir_of(repo)).entries
    _said(repo, "没问过的", aside=True)
    out += [_run(cli, capsys, "open", one["id"]), _run(bug, capsys, "update", one["id"], "--aside"),
            _run(bug, capsys, "update", two["id"], "--status", "unfounded", "--note", "说错了"),
            _run(bug, capsys, "offer"), _run(bug, capsys, "list", "--open"), _run(bug, capsys, "desk", code=0 if me == DESK else 1)]
    sent = [x for o in out for x in SOCK.findall(o)]
    assert len(sent) == 4 and set(sent) == {str(PIDS[FIX])}
    assert json.loads((repo / ".git" / F.WINDOWS).read_text(encoding="utf-8")).keys() == {FIX}


def test_a_talk_that_went_on_to_mark_is_not_told_to_stop(bug, repo, home, four, monkeypatch, capsys):
    """普通对话手上有一件,后来走起了标注流程:撤销、放下那件时,不给它发叫停的话。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, _ = _say(bug, capsys)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert SOCK.findall(_run(bug, capsys, "update", e["id"], "--aside")) == [str(PIDS[TALK])]
    _transcript(home, TALK, _skill("a", None, "正文", name="annotation-round"))
    assert not SOCK.search(_run(bug, capsys, "update", e["id"], "--aside"))


@pytest.mark.parametrize("me, why", [(MARK, "在走标注流程，只记毛病、不改工具"), (DESK, "是客服，只查只问、不改工具")])
def test_those_who_do_not_repair_cannot_become_the_window(cli, repo, home, four, monkeypatch, capsys, me, why):
    """没有开着的维修窗口时,他在标注对话、客服里说「以后都收在这里」:登记不上,请他另开一个。"""
    _alive(home, (me, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    assert f"这个对话{why}，当不了维修窗口" in _run(cli, capsys, "here", "--agreed", "就在这里收吧", code=1)
    assert F.registered(repo) == {FIX}
