"""两个维修窗口:哪件归哪个、开不开得了第二个、断了的各回各的、认领和弹窗不抢件(path2_web/annotation/fix_launch.py 的模块说明)。

和 test_annotation_fix_window.py 用同一套假的 home 目录与临时仓库(绝不真弹窗、不碰真对话,见那边开头)。
"""
from __future__ import annotations

import importlib.util
import json
import re
import time

import pytest

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb
from tests.path2_web.test_annotation_fix_window import (  # noqa: F401  home、repo、cli、spawn 是 fixture
    BIG_DIR, REPO, RULES_FILE, TICKETS, _alive, _board, _commit, _dispatcher, _fix, _git, _now, _own, _owner_of, _ran, _said, _skill, _tickets, _transcript,
    _until, cli, home, repo, spawn)

ONE, TWO, GONE, MARK, DESK = (f"{n}0000000-aaaa-bbbb-cccc-000000000000" for n in "12345")
SOCK = re.compile(r"cc-socks/(\d+)\.sock")
needs_tickets = pytest.mark.skipif(not TICKETS.is_dir(), reason="这台没装 parallel-tickets")


@pytest.fixture
def two(cli, repo, home, monkeypatch):
    """两个维修窗口都开着,先开的叫「先开的」、后开的叫「后开的」;命令在一个客服里跑。返回一个函数:换到哪段对话里跑。"""
    for s in (ONE, TWO):
        _seat(repo, s)
    F.register(repo, DESK, "测试", kind=tb.DESK)
    both(home)

    def at(session: str) -> None:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    at(DESK)
    return at


def _seat(repo, session) -> None:
    """登记成维修窗口,登记的先后就是调用的先后(时刻写死,免得撞在同一毫秒)。"""
    F.register(repo, session, "测试")
    f = repo / ".git" / F.WINDOWS
    known = json.loads(f.read_text(encoding="utf-8"))
    known[session]["at"] = f"2026-12-20T10:00:{len(known):02d}.000Z"
    f.write_text(json.dumps(known), encoding="utf-8")


def both(home, one="busy", two="busy", *more) -> None:
    """两个窗口现在忙不忙;进程号是 40、41。"""
    _alive(home, (ONE, one, "先开的"), (TWO, two, "后开的"), (DESK, "busy", "客服"), *more)


def _give(repo, e, session, **waits) -> dict:
    """这一件归 session,返回现在的样子。"""
    _own(repo, e, session, registered=False, **waits)
    return _now(repo, e)


def _run(mod, capsys, *args, code=0) -> str:
    capsys.readouterr()
    got = mod.main(list(args))
    out = capsys.readouterr().out
    assert got == code, out
    return out


def _popped(home) -> int:
    f = home / "popped"
    return len(f.read_text(encoding="utf-8").splitlines()) if f.exists() else 0


# ---------------------------------------------------------------- 归哪个

def test_it_goes_where_the_desk_says(cli, repo, home, two, capsys):
    """写明归谁的归它,按它现在的名字或对话编号的开头;都不写的归先开的。两边各发各的,说给他听的是各自的名字。"""
    a, b, c = (_said(repo, x) for x in ("甲", "乙", "丙"))
    out = _run(cli, capsys, "open", a["id"], "--to", "后开的")
    assert _owner_of(repo, a) == TWO and "交给「后开的」了，改好了弹桌面提醒" in out
    assert [_owner_of(repo, e) for e in (b, c)] == [ONE, ONE] and SOCK.findall(out) == ["41", "40"]      # 从没归过谁的,顺带接上:归先开的那个
    e = _said(repo, "戊")
    out = _run(cli, capsys, "open", e["id"])
    assert _owner_of(repo, e) == ONE and SOCK.findall(out) == ["40"] and "交给「先开的」了" in out
    d = _said(repo, "丁")
    _run(cli, capsys, "open", d["id"], "--to", TWO[:8])
    assert _owner_of(repo, d) == TWO and not _popped(home)


def test_a_wrong_window_changes_nothing(cli, repo, home, two, capsys):
    """认不出的名字、不止一个的名字:拒绝,列出开着哪几个、手上各是什么;那一件还是攒着的。"""
    a, held = _said(repo, "甲"), _said(repo, "先开的手上的")
    tb.put_aside(tb.rounds_dir_of(repo), a["id"])
    _give(repo, held, ONE)
    out = _run(cli, capsys, "open", a["id"], "--to", "没有这个", code=1)
    assert "没做：没有叫「没有这个」、开着的维修窗口\n现在开着的：\n- 「先开的」：忙，手上 1 件\n" in out and "- 「后开的」：忙，手上没有\n" in out
    _alive(home, (ONE, "busy", "同名"), (TWO, "busy", "同名"))
    assert "叫「同名」的维修窗口不止一个，改写对话编号的开头：10000000、20000000" in _run(cli, capsys, "open", a["id"], "--to", "同名", code=1)
    assert "aside" in _now(repo, a) and _owner_of(repo, a) is None


def test_the_one_opened_first_is_the_one_open_longest(cli, repo, home, two):
    """先后看几时起开着:先登记的那个关掉以后他自己又接着开的,排到一直开着的后面。"""
    _alive(home, (ONE, "busy", "先开的"), (TWO, "busy", "后开的"))
    f = home / "agents.json"
    rows = json.loads(f.read_text(encoding="utf-8"))
    rows[0]["startedAt"] = 1893456000000                                # 2030 年;另一个查不到几时起的,看登记的时刻
    f.write_text(json.dumps(rows), encoding="utf-8")
    assert _board_now(repo).seats == [TWO, ONE]


def _board_now(repo) -> F.Board:
    return F.look(tb.rounds_dir_of(repo), lambda: repo, "pc", F.agents())


@pytest.fixture
def bug(repo, cli):
    """tool_bug.py 的 main(机器名 pc,由 cli 换好)。"""
    spec = importlib.util.spec_from_file_location("_tool_bug", REPO / ".claude/skills/annotation-round/scripts/tool_bug.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SAY = ("said", "--round", "r", "--step", "s", "--quote", "x", "--summary", "一处", "--fix")


def test_said_with_fix_can_name_the_window(bug, repo, home, two, capsys):
    """客服里他当场说修的,记的时候就能写明归哪个;那个归不了的,记下了、没交,照打印的再交。"""
    out = _run(bug, capsys, *SAY, "--to", "后开的")
    assert "📝 **记下了，已经交给「后开的」**：一处。" in out and SOCK.findall(out) == ["41"]
    out = _run(bug, capsys, *SAY, "--new", code=1)
    assert "记下了，还没交出去：开不了新的维修窗口：维修窗口已经开着 2 个" in out and "📝" not in out
    assert [e["summary"] for e in _board_now(repo).free()] == ["一处"]


def test_the_note_names_whoever_has_it(bug, repo, home, two, capsys, monkeypatch):
    """记下以后、轮到交之前,先被另一个窗口认走了的:给他看的那一行写的是那个窗口。"""
    deliver = L.deliver

    def late(rounds, main, machine, ids, **kw):
        L.own(rounds, [tb.get(rounds, i) for i in ids], TWO, machine)
        return deliver(rounds, main, machine, ids, **kw)
    monkeypatch.setattr(L, "deliver", late)
    out = _run(bug, capsys, *SAY)
    assert "已经交给「后开的」" in out and not SOCK.findall(out)


# ---------------------------------------------------------------- 开不开得了第二个

def test_a_second_one_opens_beside_the_first(cli, repo, home, two, capsys):
    """叫它开新的:第一个开着也弹,名字不和开着的重;满两个就拒绝,写明为什么、现有哪几个,什么也不动。"""
    a, b, c = (_said(repo, x) for x in ("甲", "乙", "丙"))
    _alive(home, (ONE, "busy", F.NAME))
    _give(repo, b, ONE)
    out = _run(cli, capsys, "open", a["id"], "--new")
    assert "弹出了「维修窗口 2」（在 pc 上）" in out and "新开了「维修窗口 2」，交给它了" in out and _popped(home) == 1
    assert f"--name '维修窗口 2' '/annotation-fix {a['id']} {c['id']}'" not in (home / "ghostty.script").read_text(encoding="utf-8")
    assert _owner_of(repo, a) not in (ONE, None) and _owner_of(repo, c) == ONE             # 没归过谁的丙归先开的
    d = _said(repo, "丁")
    tb.put_aside(tb.rounds_dir_of(repo), d["id"])
    out = _run(cli, capsys, "open", d["id"], "--new", code=1)
    assert "没做：开不了新的维修窗口：维修窗口已经开着 2 个，最多 2 个\n现在开着的：\n- 「维修窗口」：" in out and "- 「维修窗口 2」：" in out
    assert "aside" in _now(repo, d) and _popped(home) == 1


@needs_tickets
def test_only_one_while_the_big_one_is_being_done(cli, repo, home, two, capsys):
    """「做大件」窗口活着:只留一个。已经开着一个的开不了第二个;一个都没开的,照样弹一个。登记也登记不上。"""
    a, b = _said(repo, "甲"), _said(repo, "乙")
    _dispatcher(home, repo, BIG_DIR)
    _alive(home, (ONE, "busy", "先开的"))
    out = _run(cli, capsys, "open", a["id"], "--new", code=1)
    assert f"开不了新的维修窗口：「做大件」窗口开着（在做 {BIG_DIR}），这时维修窗口只留一个\n" in out and _owner_of(repo, a) is None and not _popped(home)
    _run(cli, capsys, "open", a["id"])
    assert _owner_of(repo, a) == ONE
    talk = "60000000-aaaa-bbbb-cccc-000000000000"
    _transcript(home, talk)
    two(talk)
    for rows, where in (([(ONE, "busy", "先开的")], "（开着的：「先开的」）。请他去开着的那边说"), ([], "。请他去客服说")):
        _alive(home, (talk, "busy"), *rows)
        out = _run(cli, capsys, "here", "--agreed", "都收在这里", code=1)
        assert f"没做：没登记，「做大件」窗口开着（在做 {BIG_DIR}），这时不另加维修窗口{where}" in out and talk not in F.registered(repo)
    _alive(home)
    _run(cli, capsys, "open", b["id"], "--new")
    assert _popped(home) >= 1 and _owner_of(repo, b) not in (ONE, TWO, None)


@needs_tickets
def test_the_later_one_takes_nothing_new_once_the_big_one_starts(cli, repo, home, two, capsys):
    """「做大件」弹出来时已经开着两个:后开的手上的照修,不再收新的——指明归它也不行,它自己跑 here 也不顺手认。"""
    big, mine, new = (_said(repo, x) for x in ("大件", "后开的手上的", "没归过谁的"))
    _give(repo, mine, TWO)
    _tickets(repo, "not-started")
    out = _run(cli, capsys, "dispatch", big["id"], BIG_DIR)
    assert "\n「后开的」从现在起不再收新的，修完手上的就闲着；不用关它" in out
    _dispatcher(home, repo, BIG_DIR)
    both(home)
    only = f"「做大件」窗口开着（在做 {BIG_DIR}），这时维修窗口只留一个"
    assert f"「后开的」不收新的了：{only}，归先开的那个" in _run(cli, capsys, "open", new["id"], "--to", "后开的", code=1)
    two(TWO)
    out = _run(cli, capsys, "here")
    assert f"{only}：这个窗口不再收新的，把手上的修完就行，不用关\n" in out
    assert "归这个窗口的 1 条" in out and _owner_of(repo, new) is None and _owner_of(repo, mine) == TWO
    both(home, two="idle")                                               # 停住了:手上的仍叫它自己接着做,新的归先开的
    two(DESK)
    out = _run(cli, capsys, "open", new["id"])
    assert (_owner_of(repo, new), _owner_of(repo, mine)) == (ONE, TWO) and sorted(SOCK.findall(out)) == ["40", "41"]


def test_two_talks_at_once_do_not_open_a_third(repo, home, two, capsys, spawn):
    """已经开着一个,两段对话同时要开新的:只弹出一个,另一段被告知满了。一个都没开、同时交两件:也只弹一个,两件都归它。"""
    a, b, c, d = (_said(repo, x) for x in ("甲", "乙", "丙", "丁"))
    for x in (b, c, d):
        tb.put_aside(tb.rounds_dir_of(repo), x["id"])
    _alive(home, (ONE, "busy", "先开的"))
    (home / "hold").touch()
    first = spawn("open", a["id"], "--new")
    _until(lambda: _popped(home) == 1, "第一个开始弹")
    second = spawn("open", b["id"], "--new")
    (home / "hold").unlink()
    assert (first.wait(20), second.wait(20)) == (0, 1), first.said() + second.said()
    assert "维修窗口已经开着 2 个，最多 2 个" in second.said() and _popped(home) == 1 and _owner_of(repo, b) is None
    _alive(home)
    both_at_once = [spawn("open", x["id"]) for x in (c, d)]
    assert [p.wait(20) for p in both_at_once] == [0, 0]
    assert _popped(home) == 2 and _owner_of(repo, c) == _owner_of(repo, d) != ONE


# ---------------------------------------------------------------- 先写归谁,再弹

def test_nobody_takes_it_while_the_window_is_coming_up(repo, home, two, capsys, spawn):
    """弹窗的几十秒里:那一件已经写着归新的窗口;另一个窗口跑 here,等弹完才认领,认不走它。"""
    a = _said(repo, "甲")
    _alive(home, (ONE, "idle", "先开的"))
    (home / "hold").touch()
    opening = spawn("open", a["id"], "--new")
    _until(lambda: _popped(home) == 1, "开始弹")
    assert _owner_of(repo, a) not in (None, ONE)
    two(ONE)
    here = spawn("here")
    time.sleep(0.8)
    assert here.poll() is None                                          # 在等那把锁
    (home / "hold").unlink()
    assert (opening.wait(20), here.wait(20)) == (0, 0)
    assert _owner_of(repo, a) not in (None, ONE) and "归这个窗口的 0 条" in here.said()


def test_one_that_did_not_come_up_leaves_things_as_they_were(cli, repo, home, two, capsys):
    """第二个窗口没弹成:没归过谁的仍没归过谁,转走的仍在原来的窗口手上,在等什么也照旧;给他的那一行登记的仍是维修窗口、叫第二个的名字。"""
    a, b = _said(repo, "甲"), _said(repo, "乙")
    _give(repo, b, ONE, waits=tb.ANSWER)
    was = _now(repo, b)["window"]
    _alive(home, (ONE, "busy", F.NAME))
    (home / "up").unlink()
    out = _run(cli, capsys, "open", a["id"], b["id"], "--new", code=1)
    assert _owner_of(repo, a) is None and _now(repo, b)["window"] == was and "停手" not in out
    again = re.search(rf"claude --session-id (\S+) --name '维修窗口 2' '/annotation-fix {a['id']} {b['id']}'", out)[1]
    assert F.registered_as(repo, again) == tb.REPAIR
    _transcript(home, again)
    assert F.kind_of(again, repo) == tb.REPAIR


# ---------------------------------------------------------------- 断了的各回各的

def test_each_goes_back_to_its_own(cli, repo, home, two, capsys):
    """断了的不塞给同一个窗口:原主开着、停住了的,叫醒它;原主关了、还能再开一个的,用原来的对话重开;在等他看的标记都还在。"""
    stopped, left, seen, new = (_said(repo, x) for x in ("停在半路的", "关了那个的", "关了那个给他看过的", "刚说的"))
    _seat(repo, GONE)
    _transcript(home, GONE, {"type": "agent-name", "agentName": "关了的"})
    _give(repo, stopped, ONE)
    _give(repo, left, GONE)
    _give(repo, seen, GONE, waits=tb.LOOK)
    _alive(home, (ONE, "idle", "先开的"))
    out = _run(cli, capsys, "open", new["id"])
    assert [_owner_of(repo, e) for e in (stopped, new, left, seen)] == [ONE, ONE, GONE, GONE] and F.waits(_now(repo, seen)) == tb.LOOK
    assert f"claude -r {GONE} '/annotation-fix {left['id']} {seen['id']}'" in (home / "ghostty.script").read_text(encoding="utf-8")
    assert "重开了「关了的」（在 pc 上）" in out and "交给「先开的」了" in out and "刚说的" in out and SOCK.findall(out) == ["40"]


def test_a_new_one_does_not_take_the_name_of_one_that_may_come_back(cli, repo, home, two, capsys):
    """关了的窗口手上还留着攒着的:以后说修,会用原来的对话重开。新弹的不和它重名。"""
    kept = _said(repo, "攒着的", aside=True)
    _seat(repo, GONE)
    _transcript(home, GONE, {"type": "agent-name", "agentName": F.NAME})
    _give(repo, kept, GONE)
    _alive(home)
    assert "弹出了「维修窗口 2」" in _run(cli, capsys, "open", _said(repo, "新的")["id"])
    assert "重开了「维修窗口」" in _run(cli, capsys, "open", kept["id"])


def test_one_put_off_on_the_other_machine(cli, repo, home, two, capsys):
    """在另一台的窗口手上时攒下的,在这台说修:归这台的,写明原来的分支不在这台。"""
    a = _said(repo, "甲", aside=True)
    _own(repo, a, "s-far", machine="upc")
    out = _run(cli, capsys, "open", a["id"])
    assert _owner_of(repo, a) == ONE and f"- {a['id']} 甲（原来在 upc 上，那边的分支这台没有）\n" in out


def test_naming_a_broken_one_sends_it_home_too(cli, repo, home, two, capsys):
    """断了的点了名、没说归谁的,也回原来的窗口;停在后开的那个手上的,不会转给先开的。"""
    a, b = _said(repo, "甲"), _said(repo, "乙")
    _give(repo, a, TWO)
    _give(repo, b, ONE)
    both(home, one="busy", two="idle")
    out = _run(cli, capsys, "open", a["id"])
    assert _owner_of(repo, a) == TWO and SOCK.findall(out) == ["41"] and "交给「后开的」了" in out


def test_with_no_room_another_one_picks_up_the_branch(cli, repo, home, two, capsys):
    """原主关了、又开不了第三个:归先开的,写明原来在哪改;它跑 here 看得到原来的分支和副本,从那里接着做。"""
    a = _said(repo, "甲")
    _seat(repo, GONE)
    _transcript(home, GONE, {"type": "agent-name", "agentName": "关了的"})
    _give(repo, a, GONE)
    _commit(repo, "x", "x")
    copy = repo / ".claude/worktrees" / f"fix-{GONE[:8]}"
    _fix(repo, copy, "fix-old", a)
    out = _run(cli, capsys, "open", a["id"])
    assert _owner_of(repo, a) == ONE and not _popped(home) and SOCK.findall(out) == ["40"]
    assert f"- {a['id']} 甲（原来在「关了的」改，那边关了：`here` 列着它原来分支的，从那里接着做）\n" in out
    two(ONE)
    out = _run(cli, capsys, "here")
    assert f"甲 | 改过了，还没给他看 | 分支 fix-old（关了的那个窗口留下的，接着用它的副本 {copy}）\n" in out


def test_what_a_closed_window_left_is_not_picked_up_in_passing(cli, repo, home, two, capsys):
    """here 顺手只认他说了修、从没归过谁的:没问过他的(攒着的、脚本数出来的、挪出这一轮的)、别的窗口关掉后留下的都不认;点了名的照认。"""
    rounds = tb.rounds_dir_of(repo)
    said, left = _said(repo, "说了修的"), _said(repo, "关了那个留下的")
    pile = _said(repo, "攒着的", aside=True)
    moved = tb.record_moved_out(rounds, rnd="r", step="s", place="q-pc-1", reason="检查判错", errors=["x"], machine="pc")
    _give(repo, left, GONE)
    two(ONE)
    _run(cli, capsys, "here")
    assert [_owner_of(repo, e) for e in (said, left, pile, moved)] == [ONE, GONE, None, None]
    _run(cli, capsys, "here", left["id"])
    assert _owner_of(repo, left) == ONE


# ---------------------------------------------------------------- 正在改的转走

def test_a_window_passes_on_what_it_is_working_on(cli, repo, home, two, capsys):
    """维修窗口发现手上一件和另一个窗口撞了:分支上还有它的提交就先不转;退掉以后转得走,话只发给收的那个。没指明归谁的,照旧说已经在改。"""
    a, b = _said(repo, "甲"), _said(repo, "对面那件", context="原因在 path2_web_ui/src/a.ts:210，要改a.ts和 path2_web/api.py。")
    _give(repo, a, ONE)
    _give(repo, b, TWO)
    _commit(repo, RULES_FILE, "")
    copy = repo / ".claude/worktrees" / f"fix-{ONE[:8]}"
    _fix(repo, copy, "fix-1", a)
    two(ONE)
    out = _run(cli, capsys, "here")
    assert (f"别的维修窗口手上的：\n- 「后开的」：忙，手上 1 件\n  - {b['id']} 对面那件（在修或排队，在「后开的」：那个窗口在忙，没记是哪件在修） | 动 path2_web_ui/src/a.ts、path2_web/api.py\n"
            in out) and f"{F.OPEN} <编号> --to" in out
    assert _run(cli, capsys, "open", a["id"]) == "不用交：这几条已经修好，或者已经在改了\n"
    assert "要转走的，提交还在你的分支上：甲（fix-1）。它的每个提交先逐个 `git revert`" in _run(cli, capsys, "open", a["id"], "--to", "后开的", code=1)
    assert _owner_of(repo, a) == ONE
    _git(copy, "revert", "--no-edit", "HEAD")
    out = _run(cli, capsys, "open", a["id"], "--to", "后开的")
    assert _owner_of(repo, a) == TWO and SOCK.findall(out) == ["41"] and "停手" not in out
    assert f"- {a['id']} 甲（从「先开的」转来，那边不改它了）\n" in out


def test_a_window_can_take_one_over(cli, repo, home, two, capsys):
    """维修窗口把对面手上的一件指明归自己:归它,另给出叫对面停手的话。"""
    a = _said(repo, "甲")
    _give(repo, a, ONE)
    two(TWO)
    out = _run(cli, capsys, "open", a["id"], "--to", "后开的")
    assert _owner_of(repo, a) == TWO and out.startswith(L.MINE) and SOCK.findall(out) == ["40"] and "停手，转给「后开的」了" in out


def test_the_desk_moves_one_between_windows(cli, repo, home, two, capsys):
    """他说分错了,客服指明归另一个:叫原来那边停手、退掉提交,再交给对面;那边还没退完时,对面跑 here 不当成自己改过的。"""
    a, b = _said(repo, "甲"), _said(repo, "留在原处的")
    for e in (a, b):
        _give(repo, e, ONE)
    _commit(repo, RULES_FILE, "")
    _fix(repo, repo / ".claude/worktrees" / f"fix-{ONE[:8]}", "fix-1", a)
    out = _run(cli, capsys, "open", a["id"], "--to", "后开的")
    assert (_owner_of(repo, a), _owner_of(repo, b)) == (TWO, ONE) and SOCK.findall(out) == ["40", "41"]
    assert f"停手，转给「后开的」了：{a['id']} 甲。已经提交的，每个提交逐个 `git revert`；别的照常改。" in out
    two(TWO)
    out = _run(cli, capsys, "here")
    assert f"- {a['id']} 甲 | 还没动\n" in out
    _fix(repo, repo / ".claude/worktrees" / f"fix-{TWO[:8]}", "fix-2", a, path="path2_web_ui/src/b.ts")            # 那边一直没退,这边改好了
    _run(cli, capsys, "show", "fix-2")
    assert "记下他点过头的 1 处：甲\n" in _run(cli, capsys, "ok", "fix-2") and F.waits(_now(repo, a)) == tb.OK


def test_an_ordinary_talk_is_not_robbed(cli, repo, home, two, capsys):
    """普通对话手上正在改的,别人指明归谁也转不走;它自己转得走。"""
    talk = "60000000-aaaa-bbbb-cccc-000000000000"
    a = _said(repo, "甲")
    _give(repo, a, talk)
    _transcript(home, talk)
    both(home, "busy", "busy", (talk, "busy", "随便聊聊"))
    assert "已经在改了" in _run(cli, capsys, "open", a["id"], "--to", "后开的") and _owner_of(repo, a) == talk
    two(talk)
    _run(cli, capsys, "open", a["id"], "--to", "后开的")
    assert _owner_of(repo, a) == TWO


# ---------------------------------------------------------------- 给客服看的、给他看的

@needs_tickets
def test_the_desk_sees_both_windows(cli, repo, home, two, capsys):
    """清单在客服里另写:每个窗口叫什么、忙不忙、手上几件各动哪些文件(查原因时写的,和已经提交的)、还能不能再开、「做大件」窗口开没开。"""
    a, b, c = _said(repo, "甲", context="在 FlowPanel.vue"), _said(repo, "乙"), _said(repo, "丙")
    _give(repo, a, ONE)
    _give(repo, b, TWO, waits=tb.LOOK)
    tb.put_aside(tb.rounds_dir_of(repo), c["id"])
    _commit(repo, RULES_FILE, "")
    _fix(repo, repo / ".claude/worktrees" / f"fix-{TWO[:8]}", "fix-2", b)

    def says() -> str:
        return "\n".join(F.window_lines(F.look(tb.rounds_dir_of(repo), lambda: repo, "pc", F.agents())))
    assert says() == (
        "维修窗口开着 2 个（先开的在前）：\n"
        f"- 「先开的」：忙，手上 1 件\n  - {a['id']} 甲（在修或排队，在「先开的」：那个窗口在忙，没记是哪件在修） | 动 FlowPanel.vue\n"
        f"- 「后开的」：闲着，手上 1 件\n  - {b['id']} 乙（看改好的图，在「后开的」：改好了，等你看图） | 动 path2_web_ui/src/a.ts\n"
        f"归其中一个：{F.OPEN} <编号>… --to \"<窗口名>\"；不能再开：维修窗口已经开着 2 个，最多 2 个\n「做大件」窗口没开")
    text = "\n".join(F.list_lines(_board(repo), kind=tb.MARKING))
    assert "维修窗口开着" not in text                                    # 只给客服
    _alive(home, (TWO, "waiting", "后开的"))
    assert "- 「后开的」：正弹着一个框等他，他点完才接着做，手上 1 件\n" in says() and f"；另开一个：{F.OPEN} <编号>… --new\n" in says()
    _dispatcher(home, repo, BIG_DIR)
    both(home, "idle", "idle")
    assert "不能再开：「做大件」窗口开着" in says() and "\n不再收新的、只修完手上的：「后开的」\n" in says()
    assert says().endswith(f"「做大件」窗口开着，在做 {BIG_DIR}")
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    assert says().startswith("没查到开着哪些维修窗口")


@pytest.mark.parametrize("status, waits, busy", [("busy", None, True), ("idle", None, True), ("idle", tb.LOOK, False), ("busy", tb.OK, False),
                                                 ("waiting", tb.LOOK, True), ("busy", "空手", True), ("idle", "空手", False)])
def test_busy_means_a_new_one_would_wait(repo, home, two, status, waits, busy):
    """忙不忙:再给它一件要不要排队。手上的都在等他看、等合的不算忙;弹着选择框的、手上没有却在忙别的,都算。"""
    if waits != "空手":
        _give(repo, _said(repo, "甲"), ONE, **({"waits": waits} if waits else {}))
    both(home, one=status)
    assert F.look(tb.rounds_dir_of(repo), lambda: repo, "pc", F.agents()).busy(ONE) == busy


def test_each_window_signs_with_its_own_name(cli, repo, home, two, capsys):
    """桌面提醒、换上时的话、清单里,两个窗口各写各的名字,他改过的也照现在的;没有「维修窗口「…」」「「…」窗口」这种叠着的。"""
    a, b = _said(repo, "甲"), _said(repo, "乙")
    _commit(repo, RULES_FILE, "import sys\nsys.exit(0)\n")
    for e, s, br, path in ((a, ONE, "fix-1", "path2_web_ui/src/a.ts"), (b, TWO, "fix-2", "path2_web_ui/src/b.ts")):
        _give(repo, e, s)
        _fix(repo, repo / ".claude/worktrees" / f"fix-{s[:8]}", br, e, path=path)
        two(s)
        _run(cli, capsys, "show", br)
    _run(cli, capsys, "ask", b["id"])
    (home / ".claude/skills/test-suite/scripts").mkdir(parents=True)
    said = (home / "notified").read_text(encoding="utf-8")
    assert "请到「先开的」看图，看板上点开那一行也有（网页还没换）：「甲」" in said and "请到「后开的」看图，看板上点开那一行也有（网页还没换）：「乙」" in said and "请到「后开的」回一句：「乙」" in said
    text = "\n".join(F.list_lines(_board(repo), kind=tb.MARKING))
    assert "「甲」（看改好的图，在「先开的」：等了不到 1 分钟）" in text and "「乙」（选改法，在「后开的」：等了不到 1 分钟）" in text
    out = _run(cli, capsys, "open", _said(repo, "丙")["id"], "--to", "后开的")
    for s, br, name in ((ONE, "fix-1", "先开的"), (TWO, "fix-2", "后开的")):
        two(s)
        copy = repo / ".claude/worktrees" / f"fix-{s[:8]}"
        if s == TWO:
            _run(cli, capsys, "here", b["id"], "--start")
            _run(cli, capsys, "show", br)
            _git(copy, "merge", "-q", "--no-edit", "work")
        _ran(home, copy)
        _run(cli, capsys, "ok", br)
        merged = _run(cli, capsys, "merge", br, "--reviewed", "没有要改的")
        assert f"要是还不对，在「{name}」或" in merged
        out += merged
    assert not re.search(r"维修窗口「|」窗口", said + text + out)


def test_nothing_goes_to_the_talk_he_annotates_in(cli, repo, home, two, capsys):
    """交、转、叫停、认领:打印里的收信地址从不是标注对话。"""
    _transcript(home, MARK, _skill("a", None, "正文", name="annotation-round"))
    both(home, "idle", "busy", (MARK, "busy", "标注"))                     # 标注对话的进程号是 43
    a, b, c = (_said(repo, x) for x in ("甲", "乙", "丙"))
    _give(repo, b, ONE)
    _give(repo, c, TWO)
    out = _run(cli, capsys, "open", a["id"], "--to", "后开的") + _run(cli, capsys, "open", c["id"], "--to", "先开的") + _run(cli, capsys, "open", "--read-through")
    two(MARK)
    d = _said(repo, "丁")
    out += _run(cli, capsys, "open", d["id"]) + _run(cli, capsys, "open", a["id"], "--to", "先开的")
    two(ONE)
    out += _run(cli, capsys, "here")
    assert SOCK.findall(out) and "43" not in SOCK.findall(out) and MARK not in out
