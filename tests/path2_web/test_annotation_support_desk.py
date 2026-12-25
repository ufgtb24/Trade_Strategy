"""四种对话(客服、维修窗口、标注对话、普通对话)各记一条存成什么、打印什么;客服的登记、一次摆出还没问过的几件。

别的对话里打了命令、另弹一个客服也在这里。和 test_annotation_fix_window.py 用同一套假的 home 目录与临时仓库(绝不真弹窗、不碰真对话,见那边开头)。每次收到他的话时跑的钩子在
test_annotation_fix_hook.py。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time

import pytest

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb
from tests.path2_web.test_annotation_fix_window import (  # noqa: F401  home、repo、cli 是 fixture
    REPO, _alive, _board, _commit, _now, _open_round, _own, _owner_of, _said, _skill, _transcript, cli, home, repo)

MARK, DESK, FIX, TALK = (f"{n}0000000-aaaa-bbbb-cccc-000000000000" for n in "1234")
OTHER_PC = "50000000-aaaa-bbbb-cccc-000000000000"               # 另一台机器上的一段对话
PIDS = {MARK: 40, DESK: 41, FIX: 42, TALK: 43}                    # _alive 从 40 起按次序给
OPTIONS = ("1. **现在修（一般选这个）**：交给维修窗口去改，你接着标。改好了请你看图，你回「好」后，马上换上\n2. **先攒着**：同一处还有话没说完，或还没想清楚要改成什么样时选它；等你说「一起修」才修（不回就是攒着）\n3. **撤销**：不记了\n")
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


def _rest(mod, capsys, monkeypatch) -> str:
    """说明贴没贴出去不管,客服开场第二段打印的清单。"""
    monkeypatch.setattr(mod, "PASTE_WAIT", 0.0)
    assert _run(mod, capsys, "desk") == FIRST
    return _run(mod, capsys, "desk", "--rest")


def _say(bug, capsys, what="拨不到 1-31", *more) -> tuple[dict, str]:
    """记一条,返回(存下的那条, 打印的)。"""
    out = _run(bug, capsys, "said", "--round", "r", "--step", "s", "--quote", "原话", "--summary", what, *more)
    return tb.get(tb.rounds_dir_of(tb.main_checkout(None)), out.split("记下：")[1].split()[0]), out


def _skill_file(repo) -> None:
    """主目录里的 annotation-round 说明,和 four 里标注对话手上那份一样。"""
    f = repo / ".claude/skills/annotation-round/SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\nname: x\n---\n\n正文\n", encoding="utf-8")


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
    assert "**现在修（一般选这个），攒着的 1 件也一起**（「拨不到 1-31」）" in out and f"{F.OPEN} {e['id']} {second['id']}（" in out


def test_he_says_fix_at_the_desk(bug, repo, four, monkeypatch, capsys):
    """客服带 --fix:交给维修窗口,发给它的话打印出来;客服自己不认。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    e, out = _say(bug, capsys, "拨不到 1-31", "--fix")
    assert e["by"] == "desk" and e["window"]["session"] == FIX and not {"aside", "offered"} & e.keys()
    assert "📝 **记下了，已经交给「修着的」**：拨不到 1-31。你接着标，改好了弹桌面提醒，请你去那边看图，你回「好」后，马上换上。记错了说一声。" in out
    assert SOCK.findall(out) == [str(PIDS[FIX])] and "先攒着**" not in out


@pytest.mark.parametrize("me, by, told", [(FIX, "repair", "归这个窗口了\n"), (TALK, "other", "归这个对话了，在这里改。")])
def test_what_a_repair_window_and_an_ordinary_talk_record(bug, repo, four, monkeypatch, capsys, me, by, told):
    """维修窗口、普通对话:直接归它,不问、不发消息。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    e, out = _say(bug, capsys)
    assert e["by"] == by and e["window"]["session"] == me and not {"aside", "offered", "raised"} & e.keys()
    assert told in out and "📝" not in out and not SOCK.search(out)


def test_what_the_marking_talk_records(bug, repo, four, home, monkeypatch, capsys):
    """标注对话:先攒着、没问过他,给他看的一行、发给客服的那句、他随后说修跑什么;不摆三个选项。客服没开着的不发,那一行照实写。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, out = _say(bug, capsys)
    assert e["by"] == "marking" and e["aside"] and not {"offered", "raised", "window"} & e.keys()
    assert "\n📝 **记下了，还没修**：拨不到 1-31。「我的客服」窗口会查出原因，在那边问你修不修，有空再过去看。你接着标。\n" in out
    assert SOCK.findall(out) == [str(PIDS[DESK])] and "归你修" not in out
    assert f"：\n清单里多了一条标注工具的毛病：{e['id']} 拨不到 1-31。请先查原因、写进记录，再问他修不修。不用回这条消息。\n" in out
    assert f"\n他随后说修：{F.OPEN} {e['id']}\n" in out and "先攒着**" not in out and "他选 " not in out
    assert "\n他随后说先不管、不急：什么都不用跑，本来就攒着，客服会问他\n" in out and "--note \"<等什么>\" 只在他说了要等什么时加：" in out
    assert F.unoffered(_board(repo)) == [e]
    desk = {"pid": 41, "sessionId": DESK, "status": "idle", "name": "我的客服"}
    (home / "agents.json").write_text(json.dumps([desk, {**desk, "pid": 44}]), encoding="utf-8")       # 同一段对话开着两个窗口:不发
    assert not SOCK.search(_say(bug, capsys)[1])
    _alive(home, (MARK, "busy"), (FIX, "busy"))
    _, out = _say(bug, capsys, "没有 undo？")
    assert "\n📝 **记下了，还没修**：没有 undo？「客服」没开着，有空时在这里打 `/annotation-support` 就弹出来（弹不出来的，粘贴它给你的那行命令），它会查出原因、问你修不修。你接着标；想现在就修，在这里说「修」。\n" in out
    assert not SOCK.search(out) and "SendMessage" not in out
    (home / "agents.json").write_text("坏的", encoding="utf-8")                                      # 没查到开没开着:不说死
    _, out = _say(bug, capsys, "拨不到 1-31")
    assert "没查到它现在开没开着，没开着的话，有空时在这里打 `/annotation-support` 就弹出来（弹不出来的，粘贴它给你的那行命令）。你接着标；" in out and not SOCK.search(out)


def test_the_message_tells_a_desk_with_old_instructions_to_reread(bug, repo, four, home, monkeypatch, capsys):
    """客服手上的说明旧了:发给它的那句前面叫它先重读。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    f = repo / ".claude/skills/annotation-support/SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\nname: x\n---\n\n现在的正文\n", encoding="utf-8")
    for body, old in (("现在的正文", False), ("老的正文", True)):
        _transcript(home, DESK, _skill("a", None, body, name="annotation-support"))
        out = _say(bug, capsys)[1]
        assert ("：\n你手上的说明旧了：先重读 .claude/skills/annotation-support/SKILL.md，往后照它做。\n清单里多了一条" in out) == old
        assert "\n清单里多了一条标注工具的毛病：" in out


def _arranging(repo) -> list[str]:
    """看板上写着「客服在安排」的几件。"""
    return [F.title(e) for e, p in F.by_turn(_board(repo))[F.GOING] if p.kind == "arranging"]


@pytest.mark.parametrize("later", [False, True])
def test_he_says_fix_in_the_marking_talk(bug, cli, repo, four, monkeypatch, capsys, later):
    """标注对话里直接说修、或记完才说修,客服开着:转给它安排,告诉他不用再说一遍;维修窗口不顺手认走,也不跟着别的一起交。客服列得出来、不再问他,交出去时
    说归了哪个窗口、能不能马上换上。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    if later:
        e, _ = _say(bug, capsys)
        out = _run(cli, capsys, "open", e["id"])
        assert out.startswith("跟他说一句：转给「我的客服」了，它查出原因就安排去修，不用再说一遍「修」。你接着标\n用 SendMessage")
    else:
        e, out = _say(bug, capsys, "拨不到 1-31", "--fix")
        assert "\n📝 **记下了，已经转给「我的客服」**：拨不到 1-31。它查出原因就安排去修，不用再说一遍「修」。你接着标。记错了说一声。\n" in out
    assert SOCK.findall(out) == [str(PIDS[DESK])] and (
        f"：\n他在别的对话里说了要修：{e['id']} 拨不到 1-31。查原因、写进记录，分好归哪个窗口就直接交，不再问他修不修：{F.OPEN} {e['id']} --arranged。"
        "请照说明「别的对话发来消息」做。不用回这条消息。\n") in out and "它几分钟没动静，看板会叫他去说一声" in out
    e = _now(repo, e)
    assert e["by"] == "marking" and e["to_desk"]["machine"] == "pc" and e["offered"] and not {"window", "aside", "raised"} & e.keys()
    b = _board(repo)
    p = F.place(b, e)
    assert (F.GROUPS[F.PLACES[p.kind][0]], F.PLACES[p.kind][1], p.to) == ("不用你管", "客服在安排", tb.DESK)
    assert re.fullmatch(r"你说了修，\d\d:\d\d 转给了它，它查出原因就交给维修窗口", p.why)
    assert b.loose == b.free() == F.unoffered(b) == F.piled(b) == []
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
    _run(cli, capsys, "here")
    assert "window" not in _now(repo, e)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    other = _said(repo, "早说过要修的")
    _run(cli, capsys, "open", other["id"])
    assert "window" not in _now(repo, e) and _arranging(repo) == ["拨不到 1-31"]
    out = _rest(bug, capsys, monkeypatch)
    assert f"他在别的对话里说了修、等你安排的 1 条：照说明「别的对话发来消息」查完、分好就交，不问他：{F.OPEN} {e['id']} --arranged\n" in out
    assert "还没问过他修不修的" not in out and "没人在修的" not in out and _run(bug, capsys, "offer") == "没有还没问过他的\n"
    out = _run(cli, capsys, "open", e["id"], "--arranged")
    assert "是他刚应了的，跟他说一句：交给「修着的」了，改好了弹桌面提醒，请你去那边看图，你回「好」后，马上换上\n" in out
    assert _now(repo, e)["window"]["session"] == FIX and "to_desk" not in _now(repo, e) and _arranging(repo) == []


@pytest.mark.parametrize("why", ["没开着", "没查到", "开着两处", "他点了窗口"])
def test_without_a_desk_to_ask_it_goes_straight_to_repair(bug, repo, four, home, monkeypatch, capsys, why):
    """客服没开着、没查到、同一段开着两处(发不了消息),或他点名归哪个窗口:照旧直接交,没查到的先记着他要修。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    rows = json.loads((home / "agents.json").read_text(encoding="utf-8"))
    rows = {"没开着": [r for r in rows if r["sessionId"] != DESK], "开着两处": [*rows, {**rows[1], "pid": 60}]}.get(why, rows)
    (home / "agents.json").write_text("坏的" if why == "没查到" else json.dumps(rows), encoding="utf-8")
    e, out = _say(bug, capsys, "拨不到 1-31", "--fix", *(["--to", "修着的"] if why == "他点了窗口" else []))
    assert "to_desk" not in e and "aside" not in e
    if why == "没查到":
        assert "没查到维修窗口开没开着" in out and "window" not in e
    else:
        assert e["window"]["session"] == FIX and SOCK.findall(out) == [str(PIDS[FIX])] and "📝 **记下了，已经交给「修着的」**" in out


@pytest.mark.parametrize("picked_up_by", ["维修窗口", "再开的客服"])
def test_a_desk_that_closed_before_arranging_drops_nothing(bug, cli, repo, four, home, monkeypatch, capsys, picked_up_by):
    """客服还没安排就关了:看板写没人在修,维修窗口认得走;再开一个客服也列得出来。没查到客服开没开着的,不说成没人在修,也不往外交。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--fix")
    (home / "agents.json").write_text("坏的", encoding="utf-8")
    b = _board(repo)
    assert F.place(b, e) == F.Place("unsure", "你说了修，转给了「客服」；没查到它开没开着", tb.DESK) and b.loose == b.free() == []
    _alive(home, (MARK, "busy"), (TALK, "busy"), (FIX, "busy", "修着的"))
    b = _board(repo)
    assert F.place(b, e) == F.Place("stalled", "还没交到维修窗口，去「客服」说一声接着修", tb.DESK) and [x["id"] for x in b.free()] == [e["id"]]
    if picked_up_by == "维修窗口":
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
        _run(cli, capsys, "here")
        assert _now(repo, e)["window"]["session"] == FIX and "to_desk" not in _now(repo, e)
    else:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
        assert f"等你安排的 1 条：照说明「别的对话发来消息」查完、分好就交，不问他：{F.OPEN} {e['id']} --arranged\n" in _rest(bug, capsys, monkeypatch)
        assert _arranging(repo) == ["拨不到 1-31"]


def test_he_says_fix_all_together_in_the_marking_talk(bug, cli, repo, four, home, monkeypatch, capsys):
    """标注对话里说「一起修」:攒着的都转给客服,已经有人在改的不转、照实说;--dry-run 只说会怎样。客服正弹着框的,告诉他点完才看得到,看板算等他。"""
    a, b, c = _said(repo, "一", aside=True), _said(repo, "二", aside=True, offered=True), _said(repo, "在改的")
    _own(repo, c, FIX)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    ids = [e["id"] for e in (a, b, c)]
    assert _run(cli, capsys, "open", *ids, "--dry-run") == "「我的客服」开着：转给它安排 2 件\n其余的不用交：已经修好，或者已经在改了\n"
    assert "to_desk" not in _now(repo, a)
    _alive(home, (MARK, "busy"), (DESK, "waiting", "我的客服"), (FIX, "busy", "修着的"))
    out = _run(cli, capsys, "open", *ids)
    assert out.startswith("跟他说一句：2 件一起，转给「我的客服」了，它查出原因就安排去修，不用再说一遍「修」（「我的客服」正弹着一个框等你，点完它才看得到这件）。你接着标\n"
                          "其余的不用交：已经修好，或者已经在改了\n用 SendMessage")
    assert f"说了要修：{a['id']} 一；{b['id']} 二。查原因" in out and f"{F.OPEN} {a['id']} {b['id']} --arranged。请照说明" in out
    assert "to_desk" not in _now(repo, c) and _now(repo, b)["offered"] == b["offered"]
    assert F.place(_board(repo), _now(repo, a)) == F.Place("dialog", "「我的客服」弹着一个框，你点完它才安排这件", tb.DESK)


def test_show_says_which_talk_it_came_from(bug, repo, four, home, monkeypatch, capsys):
    """看一条时打印它出自哪份对话记录,记录搬过项目目录的也找得到;这台没有的照实说;在自己这里说的、没记是哪段对话的,不叫人去翻。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys)
    assert (REPO / bug.READ).is_file() and "\n就是在这个对话里说的\n" in _run(bug, capsys, "show", e["id"])
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    f = home / ".claude/projects/-some-dir" / f"{MARK}.jsonl"
    assert f"\n出自别的对话，查原因之前先读（贴的图在原文件里）：uv run python {bug.READ} {f}\n" in _run(bug, capsys, "show", e["id"])
    moved = home / ".claude/projects/-other-dir" / f.name
    moved.parent.mkdir()
    f.rename(moved)
    assert f"{bug.READ} {moved}\n" in _run(bug, capsys, "show", e["id"])
    moved.unlink()
    assert "\n出自别的对话，这台找不到它的记录：" in _run(bug, capsys, "show", e["id"])
    counted = tb.record_counted(tb.rounds_dir_of(repo), rnd="r", step="s", place="k", text="数出来的", machine="pc")
    assert "对话" not in _run(bug, capsys, "show", counted["id"])


@pytest.mark.parametrize("held_by", [FIX, TALK])
def test_he_put_it_down_then_says_fix_in_the_marking_talk(bug, cli, repo, four, home, monkeypatch, capsys, held_by):
    """在一个开着的窗口、普通对话手上放下的那件,他又在标注对话里说修:等客服安排,不当成那边在改;客服交得出去,归维修窗口,发得到话。"""
    e = _said(repo, "放下过的")
    _own(repo, e, held_by, registered=held_by == FIX)
    tb.put_aside(tb.rounds_dir_of(repo), e["id"])
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    assert "转给「我的客服」了" in _run(cli, capsys, "open", e["id"]) and _arranging(repo) == ["放下过的"]
    assert _owner_of(repo, e) == (FIX if held_by == FIX else None)                   # 这台的维修窗口查过的还在那段对话里,交的时候回它那里
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", held_by)
    assert "放下过的" not in _run(cli, capsys, "here") and "to_desk" in _now(repo, e)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert SOCK.findall(_run(cli, capsys, "open", e["id"])) == [str(PIDS[FIX])]
    assert _owner_of(repo, e) == FIX and "to_desk" not in _now(repo, e)


@pytest.mark.parametrize("args", [("--aside",), ("--status", "unfounded", "--note", "说错了")])
def test_changing_his_mind_reaches_the_desk(bug, repo, four, monkeypatch, capsys, args):
    """转给客服以后他又说先不修、说记错了:告诉客服不用安排了,免得它照样交出去。客服自己跑的不用给自己发。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--fix")
    out = _run(bug, capsys, "update", e["id"], *args)
    assert SOCK.findall(out) == [str(PIDS[DESK])] and f"：\n这件不用安排了：{e['id']} 拨不到 1-31（" in out
    assert not _board(repo).arranging(_now(repo, e)) or args[0] == "--status"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert "等你安排的" not in _run(bug, capsys, "list", "--open")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys, "没有 undo", "--fix")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert not SOCK.search(_run(bug, capsys, "update", e["id"], *args))


def test_he_changed_his_mind_and_the_desk_never_heard(bug, cli, repo, four, monkeypatch, capsys):
    """他改口先攒着、说记错了,而「不用安排了」没送到客服:客服照先前那条消息跑,不会又交出去;同一批里没改口的照交。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    kept, wrong, still = (_say(bug, capsys, what, "--fix")[0]["id"] for what in ("先攒着的", "说错了的", "还要修的"))
    _run(bug, capsys, "update", kept, "--aside")
    _run(bug, capsys, "update", wrong, "--status", "unfounded", "--note", "说错了")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    out = _run(cli, capsys, "open", kept, wrong, "--arranged")
    assert out == f"没交，已经不等你安排了（他改了主意，或已经有窗口在做、修好了）：{kept} 先攒着的；{wrong} 说错了的。不用跟他提\n"
    out = _run(cli, capsys, "open", kept, still, "--arranged")
    assert f"：{kept} 先攒着的。不用跟他提\n" in out and "交给「修着的」了" in out
    assert _owner_of(repo, {"id": still}) == FIX and "window" not in _now(repo, {"id": kept}) and "aside" in _now(repo, {"id": kept})


@pytest.mark.parametrize("status, minutes, kind", [("idle", 10, "stalled"), ("idle", 1, "arranging"), ("busy", 600, "arranging"), ("waiting", 10, "dialog")])
def test_a_desk_that_does_nothing_becomes_his_turn(bug, repo, four, home, monkeypatch, capsys, status, minutes, kind):
    """转给客服的那句没送到、它查到一半被打断:客服闲着、过了一会儿还没安排的,看板归到「等你」、请他去说一声;它在忙的、刚转过去的不算。这时别的窗口
    仍不认。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--fix")
    at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)
    tb.put(tb.rounds_dir_of(repo), [e["id"]], to_desk={"machine": "pc", "at": tb._iso(at)})
    _alive(home, (MARK, "busy"), (DESK, status, "我的客服"), (FIX, "idle", "修着的"))
    b = _board(repo)
    p = F.place(b, _now(repo, e))
    assert p.kind == kind and p.to == tb.DESK and b.loose == b.free() == []
    if kind == "stalled":
        assert F.PLACES[p.kind][0] == F.YOURS and p.why == "转给「我的客服」后没动静，去那边随便说一句，它就接着安排"


@pytest.mark.parametrize("held_by, machine", [(TALK, "pc"), (OTHER_PC, "upc")])
def test_what_others_once_held_is_no_longer_theirs(bug, cli, repo, four, home, monkeypatch, capsys, held_by, machine):
    """在普通对话、另一台的维修窗口手上放下过的,转给客服以后不再算在那边手上:客服没安排就关了,这台的维修窗口认得走,看板写没人在修,哪怕那个普通对话
    还开着;另一台的窗口也不当成自己的,不会两边同修。"""
    e, rounds = _said(repo, "放下过的"), tb.rounds_dir_of(repo)
    _own(repo, e, held_by, registered=False, machine=machine)
    tb.put_aside(rounds, e["id"])
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    _run(cli, capsys, "open", e["id"])
    assert "to_desk" in _now(repo, e) and "window" not in _now(repo, e)
    assert F.look(rounds, lambda: repo, "upc", {OTHER_PC: [{"status": "busy"}]}).hands(OTHER_PC) == []
    _alive(home, (MARK, "busy"), (TALK, "idle"), (FIX, "busy", "修着的"))
    assert F.place(_board(repo), _now(repo, e)).kind == "stalled"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
    _run(cli, capsys, "here")
    assert _owner_of(repo, e) == FIX


def test_only_the_marking_talk_asks_the_desk_to_arrange(bug, cli, repo, four, home, monkeypatch, capsys):
    """普通对话里说要修的、标注对话里他点名归哪个窗口的,直接交,不经客服。"""
    named, plain = _said(repo, "点了窗口的", aside=True), _said(repo, "普通对话里的", aside=True)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    _run(cli, capsys, "open", named["id"], "--to", "修着的")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    _run(cli, capsys, "open", plain["id"])
    assert all(_owner_of(repo, e) == FIX and "to_desk" not in _now(repo, e) for e in (named, plain))


def test_handing_to_the_desk_waits_for_whoever_is_claiming(repo, four, monkeypatch):
    """转给客服和维修窗口的认领拿同一把锁:认领到一半的,等它写完再看归没归谁。"""
    e = _said(repo, "正被认走的")
    with L.one_at_a_time():
        t = threading.Thread(target=lambda: got.append(L.ask_desk(tb.rounds_dir_of(repo), repo, "pc", [e["id"]])))
        got = []
        t.start()
        t.join(0.5)
        assert t.is_alive() and "to_desk" not in _now(repo, e)
        _own(repo, e, FIX)
    t.join(20)
    assert got == [None] and "to_desk" not in _now(repo, e)


def test_given_to_the_desk_on_the_other_machine(repo, four):
    """转给另一台上的客服的:这台不当成没人在修,也不列给这台的客服安排。"""
    e = _said(repo, "拨不到 1-31")
    tb.put_to_desk(tb.rounds_dir_of(repo), [e["id"]], "upc")
    b = _board(repo)
    assert F.place(b, b.left[0]) == F.Place("away", "转给了 upc 上的客服，等它安排") and b.loose == [] and not b.arranging(b.left[0])
    assert "说了修、等你安排的" not in "\n".join(out := F.list_lines(b, kind=tb.DESK)) and "（另一台在修：转给了 upc 上的客服，等它安排）" in "\n".join(out)


def test_the_marking_talk_is_not_told_to_pick_up_the_rest(bug, repo, four, monkeypatch, capsys):
    """清单命令在标注对话里只说他说了修的怎么交:没问过他的、没有人在改的、都不叫它接。"""
    _skill_file(repo)
    kept, loose, wait = _said(repo, "攒着的", aside=True), _said(repo, "没有人在改的"), _said(repo, "在走 wayfinder 的")
    tb.put(tb.rounds_dir_of(repo), [wait["id"]], aside=f"{wait['created']} 在走 wayfinder")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    out = _run(bug, capsys, "list", "--open")
    assert f"他说了修的才交：{F.OPEN} <编号>；说「一起修」的是攒着的：{kept['id']}。没说的不问，由客服问他\n" in out
    assert out.count(F.OPEN) == 1 and f"\n都不是、没记过的，现在就记（原因由客服去代码里查）：{F.SAY}\n" in out and "现在就交过去" not in out and "offer" not in out
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    out = _run(bug, capsys, "list", "--open")
    assert "现在就记" not in out and f"没人在修的，现在就交过去（各回原来的窗口）：{F.OPEN} {loose['id']}\n" in out and "offer 一次摆给他" in out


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

# 他 2026-12-24 看过的原文,逐字对:改一个字都要先给他看
INTRO = """**工具的事在这里说**：怎么用、为什么这样、哪里不对，都行。说不出具体哪里不顺，就说「从头看一遍」，会有维修窗口去翻你标注时的对话来找。

**在别处也能报：**
- **标注对话里顺口说**：它记下，转到这里。
- **维修窗口里看图时想起的**：直接说，它记下就改。
- **别的对话里聊着发现的**：在那里打 `/annotation-support`，就带过来，不用重说。

**修不修**：想修就说「修」；只修其中几件，照维修看板上每件前面的号说，如「修 61、63」。同一处还有话没说完、或还没想清楚要改成什么样，才先攒着。改好了弹提醒，去「维修窗口」看图，你回「好」才换上。

**不在这里说的：**
- 股票走势（这天该不该买、平台到哪天结束），和这一轮怎么标（反馈挂哪个 node、题还要不要答）：回标注对话，app 是它改的。
- 客服或维修窗口坏了用不了，或想讨论报修这套办法该怎么设计：另开一个普通对话谈。"""
OPENED = ("登记了：这个对话是客服。\n写给他的这一条，开头贴两条横线之间的，一个字不改，前面不加话；现在就有的（停着的大件、攒着几件）接在它后面，没有就到这段为止：\n"
          f"----\n{INTRO}\n----\n")
FIRST = ("登记了：这个对话是客服。\n这一回合只做两件事，别的都等下一回合：\n"
         "1. 用 Bash 工具的 run_in_background 跑 `uv run python .claude/skills/annotation-round/scripts/tool_bug.py desk --rest`：说明贴出去以后它会叫醒你，照它打印的接着做。\n"
         f"2. 然后把两条横线之间的贴给他，一个字不改，前后都不加话，贴完就结束这一回合。\n----\n{INTRO}\n----\n")
AGAIN = "登记了：这个对话是客服。\n开场那段说明这次打开时贴过了，不再贴。\n"


def _started(home, session, minutes: float) -> None:
    """这段对话开着,是 minutes 分钟以前开起来的。"""
    at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)
    (home / "agents.json").write_text(json.dumps([{"pid": 41, "sessionId": session, "status": "busy", "startedAt": int(at.timestamp() * 1000)}]), encoding="utf-8")


def _posted(minutes: float, text=INTRO, who="assistant") -> dict:
    """对话记录里 minutes 分钟以前的一条。"""
    return {"type": who, "timestamp": tb._iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)), "message": {"content": [{"type": "text", "text": text}]}}


def test_he_is_told_once_each_time_the_desk_opens(bug, repo, home, monkeypatch, capsys):
    """每次打开客服,叫它当场贴一段说明,不等查完原因:脚本弹出来的(先登记过)、普通对话自己变成的都一样。压缩过、重读了说明再跑,贴过的不再贴;关了又接着开的
    再贴一次。只在工具结果里、还没说给他的不算贴过;查不到几时开的,宁可多贴。"""
    desk = lambda: _run(bug, capsys, "desk")                                       # noqa: E731
    F.register(repo, DESK, "脚本弹出来的", kind=tb.DESK)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    _started(home, DESK, 30)
    _transcript(home, DESK, _posted(29, OPENED, "user"))
    assert desk().startswith(OPENED)
    _transcript(home, DESK, _posted(29, OPENED, "user"), _posted(28, INTRO + "\n\n现在没有攒着的"), _posted(5, "压缩以后说的"))
    assert desk().startswith(AGAIN)
    _started(home, DESK, 1)
    assert desk().startswith(OPENED)
    _alive(home, (DESK, "busy"))
    assert desk().startswith(OPENED)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    _started(home, TALK, 30)
    _transcript(home, TALK, _posted(20, "en、zh 切的是悬停说明"))
    assert desk().startswith(OPENED) and F.kind_of(TALK, repo) == "desk"


def _nothing(repo): pass
def _unasked(repo): _said(repo, "没问过的", aside=True)                               # noqa: E302
def _loose(repo): _said(repo, "没人在修的")                                           # noqa: E302
def _piled(repo): _said(repo, "攒着的", aside=True, offered=True)                      # noqa: E302
def _to_arrange(repo): tb.put_to_desk(tb.rounds_dir_of(repo), [_said(repo, "等安排的")["id"]], "pc")      # noqa: E302


@pytest.mark.parametrize("put, first", [(_nothing, False), (_piled, False), (_unasked, True), (_loose, True), (_to_arrange, True)])
def test_what_takes_minutes_waits_until_he_has_read_it(bug, repo, home, monkeypatch, capsys, put, first):
    """有要查原因、要交出去的,先只贴说明、结束那一回合,后台命令再叫醒它接着做;没有的一条写完。"""
    _transcript(home, DESK)
    _alive(home, (DESK, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    put(repo)
    out = _run(bug, capsys, "desk")
    assert out == FIRST if first else out.startswith(f"{OPENED}没修的 ")


def test_an_ordinary_talk_that_becomes_the_desk_first_posts_then_looks_back(bug, repo, home, monkeypatch, capsys):
    """打命令以前已经聊过的:可能有聊出来、还没记的毛病,也先贴说明。打命令以后它自己说的不算聊过。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    _alive(home, (TALK, "busy"))
    typed = _posted(1, "<command-message>annotation-support</command-message>\n<command-name>/annotation-support</command-name>", "user")
    _transcript(home, TALK, typed, _posted(0.5, "先登记"))
    assert _run(bug, capsys, "desk").startswith(OPENED)
    _transcript(home, TALK, _posted(3, "en、zh 切什么", "user"), _posted(2, "切的是悬停说明"), typed, _posted(0.5, "先登记"))
    assert _run(bug, capsys, "desk") == FIRST


def test_the_rest_waits_for_the_post(bug, repo, home, monkeypatch, capsys):
    """后台那条等说明贴出去才打印;一直没贴出去的,到时间也打印,叫它补上。查不到几时开的,从登记那刻算起;不是客服的不跑。"""
    monkeypatch.setattr(bug, "PASTE_WAIT", 1.5)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    _transcript(home, DESK)
    _alive(home, (DESK, "busy"))
    assert _run(bug, capsys, "desk", "--rest", code=1) == "没登记：这个对话不是客服：先跑 desk\n"
    e = _said(repo, "没问过的", aside=True)
    assert _run(bug, capsys, "desk") == FIRST
    out = _run(bug, capsys, "desk", "--rest")
    assert out.startswith(f"没看到你贴过那段说明。写给他的那一条，开头补上两条横线之间的，一个字不改：\n----\n{INTRO}\n----\n没修的 1 条") and e["id"] in out
    monkeypatch.setattr(bug, "PASTE_WAIT", 20.0)
    threading.Timer(1.2, lambda: _transcript(home, DESK, _posted(0))).start()
    t = time.monotonic()
    out = _run(bug, capsys, "desk", "--rest")
    assert out.startswith("说明贴出去了，不再贴。") and "工具的事在这里说" not in out and e["id"] in out and 1 < time.monotonic() - t < 10


def test_those_who_are_not_the_desk_do_not_post_it(bug, repo, four, home, monkeypatch, capsys):
    """没登记上的不给:客服开着的(转过去的、请他去那边的),另弹一个的。"""
    monkeypatch.setattr(L, "STILL", 0.0)
    outs = []
    for alive in ([(DESK, "idle", "我的客服")], []):
        for me in (MARK, FIX, *([TALK] if alive else [])):
            _alive(home, *((s, "busy") for s in (MARK, FIX, TALK)), *alive)
            monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
            capsys.readouterr()
            bug.main(["desk"])
            outs.append(capsys.readouterr().out)
    assert len(outs) == 5 and all(o.startswith("没登记：") and "工具的事在这里说" not in o and "----" not in o for o in outs)


def test_what_was_noted_while_the_desk_was_closed_is_all_put_to_him(bug, cli, repo, home, monkeypatch, capsys, short_numbers):
    """客服关着时标注对话记了两件:再开客服,登记、列出来,一次摆出两件,各能照短编号单点。他只要一件(「修 3」),另一件攒着。"""
    a, b = _said(repo, "拨不到 1-31", aside=True), _said(repo, "存过了 save 还能点", aside=True)
    _transcript(home, DESK)
    F.register(repo, FIX, "测试")
    _alive(home, (DESK, "busy"), (FIX, "idle"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert _run(bug, capsys, "desk") == FIRST                                       # 有要查的:先把说明贴给他
    _transcript(home, DESK, _posted(-0.1))
    out = _run(bug, capsys, "desk", "--rest")
    assert out.startswith("说明贴出去了，不再贴。照客服说明「开场」接着做：\n没修的 2 条，按轮到谁动分：\n你说了才修 2 件：\n")
    assert f"还没问过他修不修的 2 条（{a['id']} {b['id']}）：先查原因、写进记录，再跑 {F.BUG} offer 一次摆给他" in out
    assert "攒着的，他说修" not in out
    out = _run(bug, capsys, "offer")
    assert ("📝 **记下了 2 件，还没修**：\n- #1 拨不到 1-31\n- #3 存过了 save 还能点\n\n"
            "1. **现在修（一般选这个）**：都交给维修窗口去改，你接着标；只修其中几件，回「修 1」这样。改好了请你看图，你回「好」后，马上换上\n2. **先攒着**：同一处还有话没说完，或还没想清楚要改成什么样时选它；等你说「一起修」才修（不回就是攒着）\n"
            "3. **撤销**：不记了；只撤其中几件，回「撤 1」这样\n") in out
    assert f"他选 1、说修：{F.OPEN} {a['id']} {b['id']}（他只要其中几件的，只写那几件）\n" in out
    assert _run(bug, capsys, "offer") == "没有还没问过他的\n" and "还没问过他修不修的" not in _run(bug, capsys, "list", "--open")
    assert cli.main(["open", "3"]) == 0 and _now(repo, b)["window"]["session"] == FIX and [e["id"] for e in F.piled(_board(repo))] == [a["id"]]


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
    assert "**现在修（一般选这个），攒着的 1 件也一起**（「早先攒着、问过的」）：都交给维修窗口去改" in out and out.count("\n- ") == 3
    assert set(re.search(r" open (.*)（", out)[1].split()) == new | {old["id"]}
    assert {e["id"] for e in F.piled(_board(repo))} == new | {old["id"]}
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
    _run(cli, capsys, "here")
    assert not any("window" in _now(repo, e) for e in (counted, moved, mine))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert cli.main(["open", counted["id"]]) == 0 and _now(repo, counted)["window"]["session"] == FIX
    b = F.look(rounds, lambda: repo, "pc", {})
    assert counted["id"] in {e["id"] for e in b.loose}


def test_he_is_told_whether_the_fix_can_go_in_right_away(bug, repo, four, monkeypatch, capsys):
    """「现在修」那一项写明改好了能不能马上换上:没有开着的轮都能;开着轮时只动页面的能,动到页面以外的等交还,没写动哪些文件、认不出是哪边的照实说。都写明要他先看图点头。
    只写文件名的,照主目录里有的认;写成绝对路径、带 ./ 的一样认;数据文件、仓库外面的不当成要改的规矩。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    for f in ("path2_web_ui/src/annotate/progress.ts", "path2_web_ui/index.html", "docs/index.html", "path2_web/annotation/revision.py"):
        _commit(repo, f, "x")
    now, later, unsure = ("改好了请你看图，你回「好」后，马上换上", "改好了请你看图，你回「好」后，要等这一轮的新版 app 交给你以后才换上", "还说不准能不能马上换上")
    cases = [("path2_web_ui/src/a.vue 和 .test-suite-e2e", now), ("annotate/progress.ts:114 那句悬停", now),
             ("progress.ts 和 path2_web/api.py", later), ("revision.py", later), ("path2_web/annotation/new_one.py(新建)", later),
             (f"{repo}/path2_web_ui/src/a.vue", now), (f"{repo}/.claude/worktrees/fix-1/path2_web_ui/src/new.vue", now), ("./path2_web_ui/src/a.vue", now),
             (f"{repo}/path2_web/annotation/new_one.py", later), ("revision.py、不知在哪的 gone.ts", later),
             ("原因还没查清", unsure), ("index.html", unsure), ("progress.ts、不知在哪的 gone.ts", unsure),
             ("progress.ts;数据在 outputs/annotation_rounds/p/x.json", unsure), ("progress.ts;照着 /somewhere/else.py", unsure)]

    def told(context) -> str:
        e, out = _say(bug, capsys, "拨不到 1-31", "--context", context)
        tb.update(tb.rounds_dir_of(repo), e["id"], machine="pc", status=tb.UNFOUNDED, note="只看打印")
        return re.search(r"1\. \*\*现在修（一般选这个）\*\*：交给维修窗口去改，你接着标。(.*)\n", out)[1]
    assert {told(c) for c, _ in cases} == {now}
    _open_round(repo)
    assert [told(c) for c, _ in cases] == [want for _, want in cases]


def test_the_options_say_when_to_pick_which(repo):
    """「现在修」一般选、「先攒着」什么时候选,写在选项里:一件、带着攒着的、几件一起问都有。开轮前翻对话找漏记的,不把这几行当成漏记。"""
    a, b, old = (_said(repo, what) for what in ("拨不到 1-31", "没有 undo", "题面太长"))
    for es, pile, first in (([a], [], "1. **现在修（一般选这个）**：交给维修窗口去改，你接着标\n"),
                            ([a], [old], "1. **现在修（一般选这个），攒着的 1 件也一起**（「题面太长」）：交给维修窗口去改，你接着标；只修这件，回「只修这件」\n"),
                            ([a, b], [], "1. **现在修（一般选这个）**：都交给维修窗口去改，你接着标；只修其中几件，回「修 1」这样\n")):
        text = F.choice_lines(es, pile)
        assert f"\n{first}2. **先攒着**：同一处还有话没说完，或还没想清楚要改成什么样时选它；等你说「一起修」才修（不回就是攒着）\n3. **撤销**：不记了" in text
        assert not [ln for ln in text.splitlines() if F._ABOUT_TOOL.search(ln) and not F._RECORDED.search(ln)]


def test_each_says_its_own_when_they_differ(bug, cli, repo, four, monkeypatch, capsys, short_numbers):
    """开着轮、几件一起问:都一样的只写一句,不一样的各写各的,早先攒着、一起带上的也算;他应了、交出去以后说的也一样。"""
    page, rule = "path2_web_ui/src/a.vue", ".claude/skills/annotation-round/SKILL.md"
    _commit(repo, rule, "x")
    _said(repo, "早先攒着的", aside=True, offered=True, context=rule)
    for what, context in (("一", page), ("二", rule), ("三", page)):
        _said(repo, what, aside=True, context=context)
    _open_round(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert "回「修 3」这样。改好了请你看图，你回「好」后，#3、#7 马上换上；#5 和攒着的#1「早先攒着的」要等这一轮的新版 app 交给你以后才换上\n2. " in _run(bug, capsys, "offer")
    assert "回「只修这件」。" in (out := _say(bug, capsys, "四", "--context", "没写")[1])
    assert ("。改好了请你看图，你回「好」后，攒着的#3「一」、#7「三」马上换上；攒着的#1「早先攒着的」、#5「二」要等这一轮的新版 app 交给你以后才换上；"
            "这件还说不准能不能马上换上\n2. ") in out
    ids = [e["id"] for e in F.piled(_board(repo)) if e["summary"] in "一二四"]
    assert ("请你去那边看图，你回「好」后，#3「一」马上换上；#5「二」要等这一轮的新版 app 交给你以后才换上；#9「四」还说不准能不能马上换上\n") in _run(cli, capsys, "open", *ids)
    e, _ = _say(bug, capsys, "五", "--context", "没写")
    assert "改好了弹桌面提醒，请你去那边看图；还说不准能不能马上换上\n" in _run(cli, capsys, "open", e["id"])


def test_only_one_desk_at_a_time(bug, repo, home, monkeypatch, capsys):
    """开着一个客服,第二个登记不上,告诉他去哪个;关了的不占名额,再接着开那段对话仍认得出是客服。自己再跑一次不碍事。"""
    second = TALK
    for s in (DESK, second):
        _transcript(home, s)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    _alive(home, (DESK, "busy", "我的客服"))
    assert [_run(bug, capsys, "desk") for _ in range(2)] == [
        f"{OPENED}没修的 0 条\n维修窗口一个也没开：要修就跑 {F.OPEN} <编号>…，它自己弹一个。「做大件」窗口没开\n"] * 2
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", second)
    _alive(home, (DESK, "idle", "我的客服"), (second, "busy"))
    assert _run(bug, capsys, "desk").startswith("没登记：客服已经开着一个（「我的客服」窗口），这个对话不当客服。")
    assert F.kind_of(second, repo) == "other"
    _alive(home, (second, "busy"))
    _run(bug, capsys, "desk")
    assert F.kind_of(second, repo) == F.kind_of(DESK, repo) == "desk"
    _alive(home, (DESK, "busy"), (second, "idle"))                       # 旧的又接着开了:认后登记的那个
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert "客服已经开着一个（「客服」窗口）" in _run(bug, capsys, "desk")
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    assert "查不到现在开着哪些对话" in _run(bug, capsys, "desk", code=1)


AS_BEFORE = "这个对话接着做原来的事：annotation-support 的说明是给那个窗口的，这里别的都不照做\n"


def _popped(repo, home) -> str:
    """刚弹出来的客服是哪段对话:叫「客服」、开场就是它的命令。"""
    script = (home / "ghostty.script").read_text(encoding="utf-8")
    return re.search(r"claude --session-id (\S+) --name '客服' /annotation-support\n", script)[1]


@pytest.mark.parametrize("me, why", [(MARK, "在走标注流程"), (FIX, "是维修窗口"), (TALK, "手上还有在改的毛病"), (TALK, "在调度实施票")])
def test_the_other_kinds_pop_a_desk_and_stay_what_they_are(bug, repo, four, home, monkeypatch, capsys, me, why):
    """标注对话、维修窗口、「做大件」窗口、手上还有在改的普通对话里打了命令:另弹一个登记成客服的,自己不变(当了客服,手上那件就没有人改、也交不出去)。
    弹出来的开着时再打一次,不开第二个,告诉他去哪个。"""
    monkeypatch.setattr(L, "STILL", 0.0)
    _alive(home, (MARK, "busy"), (FIX, "busy"), (TALK, "busy", *[F.BIG] * (why == "在调度实施票")))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    if why == "手上还有在改的毛病":
        _say(bug, capsys)
    was = F.kind_of(me, repo)
    assert _run(bug, capsys, "desk") == (f"没登记：这个对话{why}，当不了客服，另弹了一个。\n"
                                         f"告诉他：「客服」窗口弹出来了，工具的事到那边说；在这里说过、记下的，不用再说一遍。\n{AS_BEFORE}")
    desk = _popped(repo, home)
    assert F.registered_as(repo, desk) == "desk" and F.kind_of(me, repo) == was != "desk" and F.registered(repo) == {FIX}
    (home / "ghostty.args").unlink()
    assert _run(bug, capsys, "desk", code=1) == f"没登记：客服已经开着一个（「客服」窗口）。告诉他：请到那边说\n{AS_BEFORE}"
    assert not (home / "ghostty.args").exists()


# 另起的进程里跑 tool_bug.py desk:主目录、机器名、等他停手的秒数同这里的假桌面
IN_ANOTHER_PROCESS = """
import importlib.util, sys
from pathlib import Path
root, main = sys.argv[1:]
sys.path.insert(0, root)
import path2_web.config as config
from path2_web.annotation import fix_launch as L, tool_bugs as tb
tb.main_checkout, L.STILL = lambda start: Path(main), 0.0
config.load_config = lambda: {**config.DEFAULT_CONFIG, "machine": "pc"}
spec = importlib.util.spec_from_file_location("_tool_bug", Path(root) / ".claude/skills/annotation-round/scripts/tool_bug.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sys.exit(mod.main(["desk"]))
"""


# ---------------------------------------------------------------- 普通对话里聊出来的,转给开着的客服

def test_what_an_ordinary_talk_found_goes_to_the_open_desk(bug, cli, repo, four, monkeypatch, capsys):
    """客服已经开着,他在一个没有别的活的普通对话里打命令:不当客服,叫会话把聊出来的转过去,清单里早有的列出来、不另记。没说修的由客服去问,说了修的由客服
    安排,都不归这个对话;几件的攒成一段、一条消息。客服先读得到这段对话。"""
    old = _said(repo, "早记过的", aside=True, offered=True)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    out = _run(bug, capsys, "desk")
    assert out.startswith("没登记：客服已经开着一个（「我的客服」窗口），这个对话不当客服。annotation-support 的说明别的都不照做，只把这段对话里聊出来的工具毛病转给它，他不用过去重说：\n")
    assert f"\n- 记一条：{F.CARRY}（" in out and f"\n- 清单里早有的不另记，" in out and f"\n  - {old['id']} | said |" in out and "登记了" not in out
    assert "\n没有要转的，什么都不记，告诉他：客服在「我的客服」窗口，工具的事到那边说，这个对话可以关掉\n" in out
    assert F.kind_of(TALK, repo) == "other"
    a, out = _say(bug, capsys, "拨不到 1-31", "--to-desk", "--context", "他在看行首")
    assert a["by"] == "other" and a["session"] == TALK and a["aside"] and not {"window", "offered", "to_desk"} & a.keys()
    assert ("\n📝 **转给「我的客服」了**：\n- 「拨不到 1-31」：它查出原因，在那边问你修不修\n"
            "它会先读这段对话（关掉了也读得到），不用重说。接下来在「我的客服」窗口说，这个对话可以关掉。\n用 SendMessage") in out
    assert "（没送到也不要紧，清单里已经有了）" in out and SOCK.findall(out) == [str(PIDS[DESK])] and f"\n他随后说修：{F.OPEN} {a['id']} --to-desk\n" in out and "归这个对话" not in out and "你接着标" not in out
    assert F.place(_board(repo), a).kind == "unasked" and a in F.unoffered(_board(repo))
    b, out = _say(bug, capsys, "没有 undo", "--to-desk", "--fix")
    b = _now(repo, b)
    assert b["by"] == "other" and b["to_desk"] and not {"window", "aside"} & b.keys() and _arranging(repo) == ["没有 undo"]
    assert "\n还有别的要转的，先接着记，这一段先不贴、不发；" in out
    assert "**：\n- 「没有 undo」：你说了修，它查出原因就安排去修，不再问你\n- 「拨不到 1-31」：它查出原因，在那边问你修不修\n它会先读" in out
    assert (f"：\n他在别的对话里说了要修：{b['id']} 没有 undo。查原因、写进记录，分好归哪个窗口就直接交，不再问他修不修：{F.OPEN} {b['id']} --arranged。"
            f"他在别的对话里聊到、没说要不要修的：{a['id']} 拨不到 1-31。查原因、写进记录，再问他修不修。请照说明「别的对话发来消息」做。不用回这条消息。\n") in out and "（没送到也不要紧，清单里已经有了；他说了修的，它几分钟没动静，看板会叫他去说一声）" in out
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", FIX)
    _run(cli, capsys, "here")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert f"{TALK}.jsonl" in _run(bug, capsys, "show", a["id"])
    assert f"他在别的对话里说了修、等你安排的 1 条：照说明「别的对话发来消息」查完、分好就交，不问他：{F.OPEN} {b['id']} --arranged\n" in _run(bug, capsys, "list", "--open")
    out = _run(bug, capsys, "offer")
    assert "拨不到 1-31\n1. **现在修" in out and "没有 undo" not in out
    _run(cli, capsys, "open", a["id"], b["id"], "--arranged")                       # 没说修的那件混了进去,不会跟着交
    assert _owner_of(repo, b) == FIX and "window" not in _now(repo, a)


def test_only_what_this_talk_found_is_in_what_it_sends(bug, repo, four, home, monkeypatch, capsys):
    """标注对话转给客服的两种(没说修、说了修)不混进普通对话要贴、要发的那一段。客服正弹着框的,告诉他点完才看得到。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    _say(bug, capsys, "标注那边没说修的"), _say(bug, capsys, "标注那边说了修的", "--fix")
    _alive(home, (MARK, "busy"), (DESK, "waiting", "我的客服"), (FIX, "busy", "修着的"), (TALK, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    for more in ([], ["--fix"]):
        _, out = _say(bug, capsys, "这里聊到的", "--to-desk", *more)
        assert "这里聊到的" in out and "标注那边" not in out
        assert "，这个对话可以关掉。那边正弹着一个框等你，点完它才看得到。\n" in out


def test_the_names_he_is_shown_are_quoted_once(bug, repo, four, monkeypatch, capsys):
    """贴给他的那段里,每件的名字用「」括起来,和后面的说明分得开;名字、原话里自己带「」的换成『』,不叠成两层。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    _say(bug, capsys, "点「存」没反应。", "--to-desk")
    out = _run(bug, capsys, "said", "--to-desk", "--round", "r", "--step", "s", "--quote", "那个「撤销」呢")          # 没写哪件事的写原话
    assert "\n- 「点『存』没反应」：它查出原因" in out and "\n- 「那个『撤销』呢」：它查出原因" in out


def test_an_old_desk_hands_over_to_the_open_one(bug, repo, four, home, monkeypatch, capsys):
    """他接着开了一个以前的客服,新的那个还开着:旧的不再当客服,聊出来的转给新的,不在自己这里摆三个选项。"""
    old = "60000000-aaaa-bbbb-cccc-000000000000"
    _transcript(home, old)
    F.register(repo, old, "测试", kind=tb.DESK)
    F.register(repo, DESK, "测试", kind=tb.DESK)                                    # 后登记的才算开着的那个
    _alive(home, (old, "busy"), (DESK, "idle", "我的客服"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", old)
    assert _run(bug, capsys, "desk").startswith("没登记：客服已经开着一个（「我的客服」窗口），这个对话不当客服。")
    e, out = _say(bug, capsys, "拨不到 1-31", "--to-desk")
    assert "**转给「我的客服」了**" in out and "1. **现在修" not in out and "offered" not in e and e in F.unoffered(_board(repo))


def test_what_the_desk_leaves_lying_after_a_talk_handed_it_over(bug, repo, four, home, monkeypatch, capsys):
    """转过去好一会儿、客服闲着没动静:他说了修的归「等你」、请他去说一声,没说修的仍是还没问过他;客服关了,说了修的写没人在修,没说修的不变。"""
    rounds, at = tb.rounds_dir_of(repo), tb._iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=10))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    ask, fix = _say(bug, capsys, "没说修的", "--to-desk")[0], _say(bug, capsys, "说了修的", "--to-desk", "--fix")[0]
    tb.put(rounds, [ask["id"]], aside=at)
    tb.put(rounds, [fix["id"]], to_desk={"machine": "pc", "at": at})

    def kinds() -> list:
        return [F.place(_board(repo), _now(repo, e)).kind for e in (ask, fix)]
    _alive(home, (TALK, "idle"), (DESK, "idle", "我的客服"), (FIX, "idle", "修着的"))
    assert kinds() == ["unasked", "stalled"] and F.place(_board(repo), _now(repo, fix)).why.startswith("转给「我的客服」后没动静")
    _alive(home, (TALK, "idle"), (FIX, "idle", "修着的"))
    assert kinds() == ["unasked", "stalled"] and [e["id"] for e in _board(repo).free()] == [fix["id"]]


def test_he_says_fix_later_in_that_talk(bug, cli, repo, four, monkeypatch, capsys):
    """转过去以后他在这个对话里又说修、说不要了:照样经客服;不带 --to-desk 记的照旧归这个对话当场改。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--to-desk")
    out = _run(cli, capsys, "open", e["id"], "--to-desk")
    assert out.startswith("跟他说一句：转给「我的客服」了，它查出原因就安排去修，不用再说一遍「修」\n用 SendMessage") and _arranging(repo) == ["拨不到 1-31"]
    assert SOCK.findall(_run(bug, capsys, "update", e["id"], "--status", "unfounded", "--note", "看错了")) == [str(PIDS[DESK])]
    mine, out = _say(bug, capsys, "没有 undo")
    assert mine["window"]["session"] == TALK and "归这个对话了，在这里改。" in out
    assert _run(bug, capsys, "desk", code=1) == f"没登记：客服已经开着一个（「我的客服」窗口）。告诉他：请到那边说\n{AS_BEFORE}"
    _run(bug, capsys, "update", mine["id"], "--aside")                              # 归过这个对话的放下了,又转给客服:不再算在这个对话手上
    _run(cli, capsys, "open", mine["id"], "--to-desk")
    assert "to_desk" in _now(repo, mine) and "window" not in _now(repo, mine) and _arranging(repo) == ["没有 undo"]


@pytest.mark.parametrize("why, told", [
    ("关了", "📝 **记下了**：\n- 「第一件」：还没修，等「客服」查出原因、问你修不修\n- 「拨不到 1-31」：还没修，等「客服」查出原因、问你修不修\n"
             "「客服」这会儿没开着，有空时打 `/annotation-support`，接着跟它说，不用重说。\n"),
    ("没查到", "问你修不修\n没查到「客服」开没开着，有空时打 `/annotation-support`，接着跟它说，不用重说。\n"),
    ("开着两处", "，这个对话可以关掉。它开着两处，发不了消息，你去那边说句话它才看得到。\n")])
def test_what_could_not_be_sent_is_not_lost(bug, repo, four, home, monkeypatch, capsys, why, told):
    """要转的时候客服关了、没查到、发不了消息:记下的还在,几件都写进最后那段、照实说;客服下次一开就列出来问他。"""
    rows = json.loads((home / "agents.json").read_text(encoding="utf-8"))
    rows = [r for r in rows if r["sessionId"] != DESK] if why == "关了" else [*rows, {**rows[1], "pid": 60}]
    (home / "agents.json").write_text("坏的" if why == "没查到" else json.dumps(rows), encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    first, _ = _say(bug, capsys, "第一件", "--to-desk")
    e, out = _say(bug, capsys, "拨不到 1-31", "--to-desk")
    assert told in out and "- 「第一件」：" in out and not SOCK.search(out) and "window" not in e
    _alive(home, (DESK, "busy", "我的客服"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert f"还没问过他修不修的 2 条（{first['id']} {e['id']}）" in _rest(bug, capsys, monkeypatch)


def test_carried_with_fix_but_no_desk_goes_straight_to_repair(bug, repo, four, home, monkeypatch, capsys):
    """要转的时候客服关了、他又说了修:直接交给维修窗口,不等客服;发给维修窗口的那句当场就发。给他看的写在一段里:交出去的、前面没说修的都在,不提标注。
    都交出去了,这个对话就可以关掉。"""
    _alive(home, (TALK, "busy"), (FIX, "busy", "修着的"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, out = _say(bug, capsys, "没有 undo", "--to-desk", "--fix")
    gone = "- 「没有 undo」：你说了修，已经交给「修着的」，改好了弹桌面提醒，请你去那边看图，你回「好」才换上\n"
    assert f"📝 **记下了**：\n{gone}这个对话可以关掉。\n下面的现在就照做，不等都记完：\n用 SendMessage" in out and "你接着标" not in out
    assert e["window"]["session"] == FIX and not {"to_desk", "aside"} & e.keys()
    _say(bug, capsys, "没说修的", "--to-desk")
    out = _say(bug, capsys, "也说了修", "--to-desk", "--fix")[1]
    assert gone in out and "- 「也说了修」：你说了修，已经交给" in out and "- 「没说修的」：还没修，等「客服」" in out and "「客服」这会儿没开着，" in out
    (home / "agents.json").write_text("坏的", encoding="utf-8")                                      # 没查到:没交成的照实说
    out = _say(bug, capsys, "交不出去的", "--to-desk", "--fix")[1]
    assert "- 「交不出去的」：你说了修，还没交成\n" in out and "\n没查到维修窗口开没开着，怕多弹出一个。我过会儿再交一次。没查到「客服」开没开着，" in out


def test_a_window_that_did_not_come_up_can_be_tried_again(bug, cli, repo, four, home, monkeypatch, capsys):
    """客服安排的那件,弹维修窗口时没弹成:仍是等它安排的,再跑同一条就交得出去,不说成他改了主意。"""
    monkeypatch.setattr(L, "STILL", 0.0)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--fix")
    _alive(home, (MARK, "busy"), (DESK, "busy", "我的客服"))
    was = (home / ".bashrc").read_text(encoding="utf-8")
    (home / ".bashrc").write_text("export https_proxy=http://127.0.0.1:1\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert "代理没开" in _run(cli, capsys, "open", e["id"], "--arranged", code=1) and _arranging(repo) == ["拨不到 1-31"]
    (home / ".bashrc").write_text(was, encoding="utf-8")
    assert "弹出了「维修窗口」" in _run(cli, capsys, "open", e["id"], "--arranged")
    assert _owner_of(repo, e) and "to_desk" not in _now(repo, e)


def test_what_is_already_on_the_list_is_not_noted_again(bug, cli, repo, four, monkeypatch, capsys):
    """清单里早有的、刚修好的都列给会话,不另记;他在这个对话里放下过的也在里面,不因为它就叫他去那边重说。说了修的给命令,跑了就转给客服。"""
    fixed = _said(repo, "昨天修好的")
    tb.update(tb.rounds_dir_of(repo), fixed["id"], machine="pc", status=tb.FIXED)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    assert f"\n- 刚修好的也不另记。{F.RECENT_DAYS} 天内修好的 1 条（他还看到旧样子，就请他刷新页面；" in _run(bug, capsys, "desk")
    put_down, _ = _say(bug, capsys, "放下过的")
    assert _run(bug, capsys, "desk", code=1).endswith(AS_BEFORE)                      # 手上在改:照旧请他去那边说
    _run(bug, capsys, "update", put_down["id"], "--aside")
    out = _run(bug, capsys, "desk")
    assert f"他在这里说了「修」「改掉」的，跑 {F.OPEN} <编号> --to-desk：\n  - {put_down['id']} | " in out and f"\n  - {fixed['id']} | 昨天修好的\n" in out
    _run(cli, capsys, "open", put_down["id"], "--to-desk")
    assert _arranging(repo) == ["放下过的"] and "window" not in _now(repo, put_down)


def test_an_ordinary_talk_is_not_told_to_keep_marking(bug, cli, repo, four, home, monkeypatch, capsys):
    """普通对话里没交成的那句不说「你接着标」,标注对话、客服里照旧。"""
    e = _said(repo, "拨不到 1-31", aside=True)
    (home / "agents.json").write_text("坏的", encoding="utf-8")
    for me, on in ((TALK, ""), (MARK, "你接着标，"), (DESK, "你接着标，")):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
        assert _run(cli, capsys, "open", e["id"], code=1) == f"没交过去。把这句告诉他：没查到维修窗口开没开着，怕多弹出一个。{on}我过会儿再交一次。\n"


def test_the_desk_itself_carries_nothing(bug, cli, repo, four, monkeypatch, capsys):
    """普通对话后来自己当了客服,还照旧话带 --to-desk:当成没带,不给自己发消息。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    e, out = _say(bug, capsys, "拨不到 1-31", "--to-desk")
    assert e["offered"] and "1. **现在修（一般选这个）**" in out and not SOCK.search(out)
    for out in (_run(cli, capsys, "open", e["id"], "--to-desk"), _say(bug, capsys, "没有 undo", "--to-desk", "--fix")[1]):
        assert SOCK.findall(out) == [str(PIDS[FIX])]
    assert _arranging(repo) == []


def test_what_he_never_said_to_fix_is_not_called_a_change_of_mind(bug, cli, repo, four, monkeypatch, capsys):
    """没说修的混进 --arranged:叫客服照说明问他,不说成他改了主意、不用跟他提。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, _ = _say(bug, capsys, "拨不到 1-31", "--to-desk")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    assert _run(cli, capsys, "open", e["id"], "--arranged") == f"没交，他还没说要修：{e['id']} 拨不到 1-31。照说明查原因、问他\n"
    assert F.unoffered(_board(repo)) == [_now(repo, e)]


def test_a_trial_sends_nothing(bug, cli, repo, four, tmp_path, monkeypatch, capsys):
    """带别的轮次目录(试跑)的:客服开着也不发消息、不记成转给它。"""
    trial = str(tmp_path / "试跑")
    for me, more in ((MARK, []), (MARK, ["--fix"]), (TALK, ["--to-desk"]), (TALK, ["--to-desk", "--fix"])):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
        out = _run(bug, capsys, "said", "--rounds-dir", trial, "--round", "r", "--step", "s", "--quote", "x", *more)
        assert "📝" in out and not SOCK.search(out) and "SendMessage" not in out
    assert L.ask_desk(tmp_path / "试跑", repo, "pc", [e["id"] for e in tb.read(tmp_path / "试跑").entries]) is None
    assert not any("to_desk" in e for e in tb.read(tmp_path / "试跑").entries)


def test_two_talks_at_once_pop_one_desk(repo, home):
    """两个对话几乎同时打命令,窗口又弹得慢:后一个等前一个弹完再查,只弹一个,自己说已经开着了。"""
    for s in (MARK, TALK):
        _transcript(home, s, _skill("a", None, "正文", name="annotation-round"))
    _alive(home, (MARK, "busy"), (TALK, "busy"))
    (home / "hold").touch()
    both = [subprocess.Popen([sys.executable, "-c", IN_ANOTHER_PROCESS, str(REPO), str(repo)], env={**os.environ, "CLAUDE_CODE_SESSION_ID": me},
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for me in (MARK, TALK)]
    end = time.monotonic() + 20
    while not (home / "popped").exists() and time.monotonic() < end:
        time.sleep(0.05)
    time.sleep(1.5)                                    # 没有锁的话,后一个这时已经查过、也去弹了
    (home / "hold").unlink()
    outs = sorted(p.communicate(timeout=60)[0] for p in both)
    assert (home / "popped").read_text(encoding="utf-8").count("x") == 1, outs
    assert "客服已经开着一个（「客服」窗口）" in outs[0] and "当不了客服，另弹了一个。" in outs[1], outs


def test_a_talk_without_a_record_becomes_the_desk(bug, repo, four, home, monkeypatch, capsys):
    """手上的修完了、只是找不到对话记录的,登记得上,不另弹。"""
    _alive(home, (TALK, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", TALK)
    e, _ = _say(bug, capsys)
    tb.update(tb.rounds_dir_of(repo), e["id"], machine="pc", status=tb.FIXED)
    (home / ".claude/projects/-some-dir" / f"{TALK}.jsonl").unlink()
    assert _run(bug, capsys, "desk").startswith(OPENED)
    assert F.registered_as(repo, TALK) == "desk" and not (home / "ghostty.args").exists()


def test_the_desk_that_does_not_come_up_leaves_a_command(bug, repo, home, monkeypatch, capsys):
    """没弹出来、代理没开、弹的时候出错:给他一行能粘贴的命令,换了编号的仍登记成客服。查不到开着哪些对话的不弹,叫会话再跑一次。"""
    monkeypatch.setattr(L, "STILL", 0.0)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    _transcript(home, MARK, _skill("a", None, "正文", name="annotation-round"))
    _alive(home, (MARK, "busy"))
    head, by_hand = "没登记：这个对话在走标注流程，当不了客服，另弹一个没弹成。\n告诉他：", f"`cd {repo} && claude --name 客服 \"/annotation-support\"`"
    (home / "up").unlink()
    out = _run(bug, capsys, "desk", code=1)
    assert out.startswith(head) and out.endswith(f"`\n{AS_BEFORE}")
    new = re.search(rf"另开一个终端，粘贴这一行：`cd {repo} && claude --session-id (\S+) --name '客服' /annotation-support`\n", out)[1]
    assert F.registered_as(repo, new) == "desk" and new != _popped(repo, home)
    (home / ".bashrc").write_text("export https_proxy=http://127.0.0.1:1\n", encoding="utf-8")
    assert _run(bug, capsys, "desk", code=1) == (
        f"{head}代理没开（http://127.0.0.1:1）。请先把代理打开，再另开一个终端，粘贴这一行：{by_hand}\n{AS_BEFORE}")
    with monkeypatch.context() as m:
        m.setattr(F, "register", lambda *a, **kw: (_ for _ in ()).throw(OSError("盘满了")))
        assert _run(bug, capsys, "desk", code=1) == f"{head}弹的时候出错了（盘满了）。另开一个终端，粘贴这一行：{by_hand}\n{AS_BEFORE}"
    (home / "ghostty.args").unlink()
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    assert "查不到现在开着哪些对话" in _run(bug, capsys, "desk", code=1) and not (home / "ghostty.args").exists()


def test_a_trial_pops_nothing(bug, repo, home, tmp_path, monkeypatch, capsys):
    """带别的轮次目录(试跑)的不弹。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", MARK)
    _transcript(home, MARK, _skill("a", None, "正文", name="annotation-round"))
    _alive(home, (MARK, "busy"))
    assert "（试跑：不弹客服窗口）" in _run(bug, capsys, "desk", "--rounds-dir", str(tmp_path / "试跑"), code=1)
    assert not (home / "ghostty.args").exists()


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


# ---------------------------------------------------------------- 开轮不弹

def test_a_round_does_not_pop_the_desk(bug, repo, home, monkeypatch, capsys):
    """开轮不弹客服、不提它:要不要开由他定,和走到哪一步无关。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc", "rounds_dir": str(tb.rounds_dir_of(repo))})
    spec = importlib.util.spec_from_file_location("_round_step", REPO / ".claude/skills/annotation-round/scripts/round_step.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = _run(mod, capsys, "opened", "p")
    assert out.startswith("记下：p 开轮") and "客服" not in out and not (home / "ghostty.args").exists()


# ---------------------------------------------------------------- 单向

@pytest.mark.parametrize("me", [MARK, DESK])
def test_nothing_is_ever_sent_to_the_marking_talk(bug, cli, repo, four, monkeypatch, capsys, me):
    """各条命令打印的收信地址:标注对话里只有客服的,客服里只有维修窗口的。"""
    _skill_file(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", me)
    out = [_say(bug, capsys, "一")[1], _say(bug, capsys, "二", "--fix")[1]]
    one, two = tb.read(tb.rounds_dir_of(repo)).entries
    _said(repo, "没问过的", aside=True)
    out += [_run(cli, capsys, "open", one["id"]), _run(bug, capsys, "update", one["id"], "--aside"),
            _run(bug, capsys, "update", two["id"], "--status", "unfounded", "--note", "说错了"),
            _run(bug, capsys, "offer"), _run(bug, capsys, "list", "--open"), _run(bug, capsys, "desk", code=0 if me == DESK else 1)]
    sent = [x for o in out for x in SOCK.findall(o)]
    assert sent == [str(PIDS[DESK if me == MARK else FIX])] * (4 + (me == MARK))                       # 标注对话里说的,都由客服安排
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
