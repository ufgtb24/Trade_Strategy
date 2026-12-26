"""维修看板:每件毛病轮到谁动(path2_web/annotation/fix_window.py 的 place、by_turn),GET /repairs、POST /repairs/jump(fix_jump.py),维修窗口几时
开始改哪件(window.py 的 here --start 等)。

和 test_annotation_fix_window.py 用同一套假的 home 目录与临时仓库(绝不真弹窗、不碰真对话,见那边开头);这里另放一个假的 raise-window,只记下要去
哪个窗口,绝不真切。对话的进程是真起的 sleep:去处从进程的环境里取窗口号,环境由测试给。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import path2_web.api as api
from path2_web.annotation import fix_jump as J
from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb
from path2_web.app import create_app
from tests.path2_web.conftest import data_cfg
from tests.path2_web.test_annotation_fix_window import (  # noqa: F401  home、repo、cli 是 fixture
    GATE, REPO, _alive, _fix, _git, _now, _open_round, _ran, _said, _transcript, cli, home, repo)

ONE, TWO, DESK, BIG, TALK, ME = (f"{i}0000000-aaaa-bbbb-cccc-000000000000" for i in range(1, 7))
DIR = ".scratch/x-implementation"
PORT = 5999
PAGE = f"http://localhost:{PORT}"


@pytest.fixture
def client(repo, tmp_path, monkeypatch):
    """页面后端:轮次目录是临时主目录里的,机器名 pc,前端端口 PORT。"""
    monkeypatch.setattr(api, "_main_checkout", lambda: repo)
    (tmp_path / "annotations").mkdir()
    tb.rounds_dir_of(repo).mkdir(parents=True)
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(tmp_path / "annotations"), "machine": "pc", "frontend_port": PORT,
           "rounds_dir": str(tb.rounds_dir_of(repo))}
    return TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))


@pytest.fixture
def bug(repo, monkeypatch):
    """tool_bug.py 的 main。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc", "frontend_port": PORT})
    spec = importlib.util.spec_from_file_location("_tool_bug", REPO / ".claude/skills/annotation-round/scripts/tool_bug.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ago(**kw) -> str:
    return tb._iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(**kw))


def _put(repo, e, **fields):
    tb.put(tb.rounds_dir_of(repo), [e["id"]], **fields)


def _in(repo, e, session, machine="pc", **more):
    """归 session 那个窗口,登记不登记由调的人定。"""
    _put(repo, e, window={"session": session, "machine": machine, "at": _ago(hours=5), **more})


def _board(repo):
    return F.look(tb.rounds_dir_of(repo), lambda: repo, "pc", F.agents())


def _where(repo) -> dict[str, tuple[str, str, str]]:
    """每件 {哪件事: (组, 状态, 为什么)};同一件出现两次就不过。"""
    rows = [(F.title(e), (g, p.kind, p.why)) for g, xs in F.by_turn(_board(repo)).items() for e, p in xs]
    assert len(rows) == len({t for t, _ in rows})
    return dict(rows)


def _tickets(repo, *progress, asks=()):
    folder = repo / DIR
    (folder / "issues").mkdir(parents=True, exist_ok=True)
    (folder / "questions").mkdir(exist_ok=True)
    for i, x in enumerate(progress, 1):
        (folder / f"issues/{i:02}-x.md").write_text(f"# x\n\nStatus: ready-for-agent\nProgress: {x}\n", encoding="utf-8")
    for i, x in enumerate(asks, 1):
        (folder / f"questions/Q{i:02}-x.md").write_text(f"# x\n\nStatus: {x}\n", encoding="utf-8")


# ---------------------------------------------------------------- 轮到谁动

# 窗口的样子 → 那个对话的状态(agents 里的;None 是没开着)、登记没登记、在哪台;和 window.waits 交叉
SEATS = {"忙": ("busy", True, "pc"), "弹着框": ("waiting", True, "pc"), "停住": ("idle", True, "pc"), "关了": (None, True, "pc"),
         "别处": (None, True, "upc"), "对话里忙": ("busy", False, "pc"), "对话里停着": ("idle", False, "pc"), "对话里弹着框": ("waiting", False, "pc")}
Y, G = F.YOURS, F.GOING
EXPECT = {
    ("忙", None): (G, "unnoted"), ("忙", tb.OK): (G, "agreed"),
    ("弹着框", None): (Y, "dialog"), ("弹着框", tb.OK): (G, "agreed"),
    ("停住", None): (Y, "stalled"), ("停住", tb.OK): (Y, "stalled"),
    ("别处", None): (G, "away"), ("别处", tb.OK): (G, "away"),
    ("对话里忙", None): (G, "unnoted"), ("对话里忙", tb.OK): (G, "agreed"),
    ("对话里停着", None): (Y, "reply"), ("对话里停着", tb.OK): (G, "agreed"),
    ("对话里弹着框", None): (Y, "dialog"), ("对话里弹着框", tb.OK): (G, "agreed"),
    **{("关了", w): (Y, "stalled") for w in (None, *tb.WAITS)},
    **{(s, w): (Y, k) for s in SEATS if s != "关了" for w, k in ((tb.LOOK, "review"), (tb.ANSWER, "decide"))}}
IMPOSSIBLE = {(F.STOPPED, tb.LOOK), (F.STOPPED, tb.ANSWER)}         # 在等他的不算停住


def test_every_mix_of_window_and_wait_has_its_place(repo, home):
    """窗口的样子 × 在等什么,每种都归对组;Board.state 与 waits 能取的值每种组合都试到了——多出一种没见过的,这里不过。"""
    rows, seen = [], set()
    for i, (seat, wait) in enumerate(itertools.product(SEATS, (None, *tb.WAITS))):
        status, registered, machine = SEATS[seat]
        session = f"{i:08}-aaaa-bbbb-cccc-000000000000"
        _in(repo, _said(repo, f"{seat} {wait}"), session, machine, **({"waits": wait} if wait else {}))
        rows += [(session, status, "那边")] if status else []
        if registered:
            F.register(repo, session, "测试")
    _alive(home, *rows)
    got = {tuple(t.split(" ")): v[:2] for t, v in _where(repo).items()}
    assert got == {(s, str(w)): v for (s, w), v in EXPECT.items()}
    b = _board(repo)
    seen = {(b.state(e), F.waits(e)) for e in b.left}
    assert seen | IMPOSSIBLE == set(itertools.product(set(F.STATES) - {F.SPLIT}, (None, *tb.WAITS)))
    assert {g for g, _ in F.PLACES.values()} == set(F.GROUPS)


def test_each_row_of_the_table(repo, home, monkeypatch):
    """规格第 12 节表里每一种各一例:归哪组、什么状态、为什么停在这一步。"""
    rounds = tb.rounds_dir_of(repo)
    for s in (ONE, TWO):
        F.register(repo, s, "测试")
    F.register(repo, DESK, "测试", kind=tb.DESK)
    _alive(home, (ONE, "busy", "维修窗口"), (TWO, "waiting", "维修窗口 2"), (DESK, "idle", "客服"), (TALK, "idle", "随便聊聊"))
    e = {n: _said(repo, n) for n in ("看图的", "选改法的", "弹着框的", "停在对话里的", "窗口关了的", "没交成的", "答题时的 note 换成原话框", "排着的", "改过没给看的",
                                     "等测试的", "昨天点头等交还的", "别的机器上的", "别的机器上看图的", "今天换上的", "昨天换上的")}
    _in(repo, e["看图的"], ONE, waits=tb.LOOK, since=_ago(minutes=12, seconds=5))
    _in(repo, e["选改法的"], ONE, waits=tb.ANSWER, since=_ago(hours=3, minutes=5))
    _in(repo, e["弹着框的"], TWO)
    _in(repo, e["停在对话里的"], TALK)
    _in(repo, e["窗口关了的"], ME)
    F.register(repo, ME, "测试")
    _in(repo, e["答题时的 note 换成原话框"], ONE, since=_ago(minutes=8, seconds=5))
    _in(repo, e["排着的"], ONE)
    _in(repo, e["改过没给看的"], ONE)
    _git(repo, "checkout", "-q", "-b", "fix-1")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(e["改过没给看的"]["id"]))
    _git(repo, "checkout", "-q", "work")
    just = _ago(seconds=1)
    _in(repo, e["等测试的"], ONE, waits=tb.OK, since=just)
    _in(repo, e["昨天点头等交还的"], ONE, waits=tb.OK, since=_ago(days=1), beyond=True)
    _in(repo, e["别的机器上的"], "far", "upc")
    _in(repo, e["别的机器上看图的"], "far", "upc", waits=tb.LOOK, since=_ago(minutes=5, seconds=5))
    for n in ("今天换上的", "昨天换上的"):
        tb.update(rounds, e[n]["id"], machine="pc", status=tb.FIXED, now=dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=n[0] == "昨"))
    _put(repo, e["昨天换上的"], held="这几天不算")
    tb.update(rounds, e["昨天换上的"]["id"], machine="pc", held_done="弄好了")                       # 今天又记了一笔,仍是昨天换上的
    old = dt.datetime(2026, 12, 3, 12, tzinfo=dt.timezone.utc)
    kw = dict(rnd="r", step="s", machine="pc")
    tb.record_said(rounds, quotes=["攒着的"], aside=True, offered=True, now=old, **kw)
    tb.record_said(rounds, quotes=["没问过的"], aside=True, by=tb.MARKING, now=old, **kw)
    tb.record_counted(rounds, place="k", text="数出来的", **kw)
    moved = tb.record_moved_out(rounds, place="q-pc-3", reason="检查判错", errors=["x"], **kw)
    tb.put_aside(rounds, moved["id"], "先问他修不修")                                # 会话自己先放下的,他还不知道
    tb.put_aside(rounds, _said(repo, "先放着的")["id"], "在走 wayfinder")
    _open_round(repo)
    where = _where(repo)
    at = dt.datetime.fromisoformat(just).astimezone()
    assert where == {
        "看图的": (F.YOURS, "review", "等了 12 分钟"), "选改法的": (F.YOURS, "decide", "等了 3 小时"),
        "别的机器上看图的": (F.YOURS, "review", "等了 5 分钟，在 upc 上"),
        "弹着框的": (F.YOURS, "dialog", "那边弹着一个框，你点完它才接着做"), "停在对话里的": (F.YOURS, "reply", "停在那个对话里，你回一句才接着做"),
        "窗口关了的": (F.YOURS, "stalled", "原来修它的窗口关了，去「客服」说一声接着修"), "没交成的": (F.YOURS, "stalled", "还没交到维修窗口，去「客服」说一声接着修"),
        "答题时的 note 换成原话框": (F.GOING, "fixing", "修了 8 分钟"), "改过没给看的": (F.GOING, "fixing", "改过了，还没给你看"),
        "排着的": (F.GOING, "queued", "排在「答题时的 note …」后面"),
        "等测试的": (F.GOING, "agreed", f"{at:%H:%M} 你点过头，在等测试"),
        "昨天点头等交还的": (F.GOING, "agreed", "昨天你点过头，等这一轮的新版 app 交给你以后换上"),
        "别的机器上的": (F.GOING, "away", "在 upc 上"),
        "攒着的": (F.HELD, "piled", "12-03 起先攒着"), "没问过的": (F.HELD, "unasked", "12-03 你说到的，没说要不要修"),
        "数出来的": (F.HELD, "unasked", "开轮时数出来的"), "检查判错": (F.HELD, "unasked", "标注时自动记下的"),
        "先放着的": (F.HELD, "later", "因为在走 wayfinder"),
        "今天换上的": (F.LANDED, "landed", where["今天换上的"][2])}
    assert re.fullmatch(r"\d\d:\d\d 换上，刷新标注页面就是新的", where["今天换上的"][2])
    assert [p.kind for _, p in F.by_turn(_board(repo))[F.YOURS]] == ["review", "review", "decide", "dialog", "reply", "stalled", "stalled"]


def test_a_big_one(repo, home, monkeypatch):
    """拆成票的大件:没有窗口在做的停着;在做的写做完几张;有开着的问题、窗口弹着框的算等他;认不出窗口在做哪一套的照实写;在另一台做的写哪台;他说先
    放着的照缘由;都做完了就换上了。"""
    e = _said(repo, "大件")
    _put(repo, e, tickets={"dir": DIR, "machine": "pc"})
    _tickets(repo, "done", "done", "in-progress", "not-started", "not-started")
    n = "5 张票做完 2 张"
    _alive(home, ("别的", "busy", "别的"))
    assert _where(repo)["大件"] == (F.HELD, "paused", n)
    _alive(home, (BIG, "busy", F.BIG))                                 # 刚弹出来:有名字,记录里还没有做的是哪一套
    assert _where(repo)["大件"] == (F.GOING, "big", f"{n}；认不出开着的那个窗口做的是不是它")
    said = f"<command-name>/parallel-tickets</command-name>\n<command-args>{DIR}</command-args>"
    _transcript(home, BIG, {"type": "user", "message": {"content": said}})
    assert _where(repo)["大件"] == (F.GOING, "big", n)
    _tickets(repo, asks=("resolved", "open"))
    assert _where(repo)["大件"] == (F.YOURS, "big_asks", f"有 1 处等你定，{n}")
    _tickets(repo, asks=("resolved", "resolved"))
    _alive(home, (BIG, "waiting", F.BIG))
    assert _where(repo)["大件"] == (F.YOURS, "big_asks", f"那边弹着一个框等你，{n}")
    _put(repo, e, tickets={"dir": DIR, "machine": "upc"})
    assert _where(repo)["大件"] == (F.GOING, "away", f"在 upc 上做，{n}")
    _put(repo, e, tickets={"dir": DIR, "machine": "pc"}, aside=_ago(days=1))
    assert _where(repo)["大件"] == (F.HELD, "later", "你说过先不修")
    _put(repo, e, tickets={"dir": ".scratch/没有这个", "machine": "pc"}, aside=None)
    _alive(home, ("别的", "busy", "别的"))
    assert _where(repo)["大件"] == (F.HELD, "paused", "没有要做的票（都标了不做，或目录不在这台）")
    _put(repo, e, tickets={"dir": DIR, "machine": "pc"})
    _tickets(repo, *["done"] * 5)
    assert _where(repo)["大件"][:2] == (F.LANDED, "landed")


def test_not_knowing_is_not_the_same_as_closed(repo, home):
    """没查到开着哪些对话:不说窗口关了、不叫他去客服说,清单命令也不叫客服现在就交过去;在等他看的照旧。"""
    a, b = _said(repo, "在改的"), _said(repo, "看图的")
    _in(repo, a, ONE, since=_ago(minutes=1))
    _in(repo, b, ONE, waits=tb.LOOK)
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    _transcript(home, ONE, {"type": "agent-name", "agentName": "改过名的"})
    assert _where(repo) == {"在改的": (F.GOING, "unsure", "没查到「改过名的」开没开着"), "看图的": (F.YOURS, "review", "改好了，等你看图")}
    assert "没人在修的" not in "\n".join(F.list_lines(_board(repo), kind=tb.DESK))
    c = _said(repo, "从没交过的")
    assert re.findall(r"没人在修的.* open (.*)", "\n".join(F.list_lines(_board(repo), kind=tb.DESK))) == [c["id"]]


def test_the_three_counts_agree(client, bug, repo, home, monkeypatch, capsys):
    """「等你」几件:看板、页头(同一个接口)、客服的清单命令,在同一份数据上一样;清单命令末尾带看板的地址。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", DESK)
    F.register(repo, DESK, "测试", kind=tb.DESK)
    F.register(repo, ONE, "测试")
    _alive(home, (ONE, "busy", "维修窗口"), (DESK, "busy", "客服"))
    for i, more in enumerate(({"waits": tb.LOOK}, {"waits": tb.ANSWER}, {"since": _ago(minutes=1)}, {})):
        _in(repo, _said(repo, f"第 {i} 件"), ONE, **more)
    _said(repo, "没交成的")
    _said(repo, "攒着的", aside=True)
    groups = {g["group"]: g["rows"] for g in client.get("/repairs").json()["groups"]}
    assert bug.main(["list", "--open"]) == 0
    out = capsys.readouterr().out
    assert {g: len(rows) for g, rows in groups.items()} == {"yours": 3, "going": 2, "held": 1, "landed": 0}
    assert re.findall(r"^(\S+) (\d) 件：$", out, re.M) == [("等你", "3"), ("不用你管", "2"), ("你说了才修", "1")]
    assert f"末尾带一句：一眼看全的在维修看板 {PAGE}/board.html" in out
    assert "**：记的是「第 0 件」（看改好的图，在「维修窗口」：改好了，等你看图）" in out and "sock" not in out


def test_the_day_each_was_noted(client, repo, home, monkeypatch):
    """四组的每一行都写哪天记下的:按这台的钟算哪一天,不照记录里的 UTC;不是今年的带年份;后来又动过的仍是记下那天。"""
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    try:
        rounds, year = tb.rounds_dir_of(repo), dt.datetime.now().year

        def noted(text, *at, **kw):
            return tb.record_said(rounds, quotes=[text], rnd="r", step="s", machine="pc", now=dt.datetime(*at, tzinfo=dt.timezone.utc), **kw)
        F.register(repo, ONE, "测试")
        _alive(home, (ONE, "busy", "维修窗口"))
        _in(repo, noted("晚上说的", year, 1, 24, 2, 18), ONE, waits=tb.LOOK)
        _in(repo, noted("白天说的", year, 1, 24, 15), ONE)
        noted("去年最后一晚说的", year, 1, 1, 3, aside=True, offered=True)
        tb.update(rounds, noted("今天换上的", year - 1, 12, 3, 12)["id"], machine="pc", status=tb.FIXED)
        assert {g["group"]: {r["text"]: r["noted"] for r in g["rows"]} for g in client.get("/repairs").json()["groups"]} == {
            "yours": {"晚上说的": "01-23"}, "going": {"白天说的": "01-24"}, "held": {"去年最后一晚说的": f"{year - 1}-12-31"},
            "landed": {"今天换上的": f"{year - 1}-12-03"}}
    finally:
        monkeypatch.undo()
        time.tzset()


# ---------------------------------------------------------------- 几时开始改哪件

def test_when_each_step_began(cli, repo, home, monkeypatch, capsys):
    """开始改一件记上时刻(合成一件的一起记);开始下一件、给他看、问他、点头、放下、转走、换上,各把它换掉。又看一遍同一批的,照第一次给他看的算。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ONE)
    F.register(repo, ONE, "测试")
    _alive(home, (ONE, "busy", "维修窗口"))
    a, b, c = (_said(repo, x) for x in ("甲", "乙", "丙"))
    rules = repo / ".claude/skills/annotation-fix/scripts/rules.py"
    rules.parent.mkdir(parents=True)
    rules.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "规则总量的脚本")

    def step(e) -> tuple:
        w = _now(repo, e).get("window", {})
        return w.get("waits"), "since" in w

    def run(*args, code=0) -> str:
        capsys.readouterr()
        assert cli.main(list(args)) == code
        return capsys.readouterr().out
    assert "开始改哪件，就跑" in run("here") and [step(x) for x in (a, b, c)] == [(None, False)] * 3
    assert _where(repo)["甲"][1:] == ("unnoted", "那个窗口在忙，没记是哪件在修")
    assert "要带编号" in run("here", "--start", code=1)
    out = run("here", a["id"], b["id"], "--start")
    assert "开始改哪件" not in out and f"- {a['id']} 甲 | 正在改\n" in out and "sock" not in out
    assert [step(x) for x in (a, b, c)] == [(None, True), (None, True), (None, False)]
    assert _where(repo)["丙"] == (F.GOING, "queued", "排在「甲」等 2 件后面")
    first = _now(repo, a)["window"]["since"]
    run("here", a["id"], "--start")                                       # 还是在改它:照第一次的算
    assert _now(repo, a)["window"]["since"] == first and step(b) == (None, False)
    copy = repo / ".claude/worktrees" / f"fix-{ONE[:8]}"
    _fix(repo, copy, "fix-1", a, path="path2_web_ui/src/a.ts")
    run("here", c["id"], "--start")
    assert _where(repo)["甲"][1:] == ("fixing", "改过了，还没给你看") and _where(repo)["丙"][1] == "fixing"
    run("show", "fix-1")
    assert step(a) == (tb.LOOK, True)
    shown = _now(repo, a)["window"]["since"]
    run("show", "fix-1")
    assert _now(repo, a)["window"]["since"] == shown
    run("ask", c["id"])
    assert step(c) == (tb.ANSWER, True) and _where(repo)["丙"][2] == "等了不到 1 分钟"
    run("ok", "fix-1")
    assert step(a) == (tb.OK, True) and _now(repo, a)["window"]["since"] >= shown and "tip" in _now(repo, a)["window"]
    tb.put_aside(tb.rounds_dir_of(repo), c["id"])
    assert step(c) == (None, False)
    (home / ".claude/skills/test-suite/scripts").mkdir(parents=True)
    _ran(home, copy)
    run("merge", "fix-1", "--reviewed", "没有要改的")
    assert step(a) == (None, False) and _where(repo)["甲"][:2] == (F.LANDED, "landed")
    run("here", b["id"], "--start")
    F.register(repo, TWO, "测试")
    _alive(home, (ONE, "busy", "维修窗口"), (TWO, "busy", "维修窗口 2"))
    run("open", b["id"], "--to", "维修窗口 2")
    assert step(b) == (None, False)


def test_a_reopened_window_starts_counting_again(cli, repo, home, monkeypatch, capsys):
    """窗口关掉又开过(弹窗脚本开的、他自己接着开的都算):中间停了多久不知道,不把停着的也算进修了多久;再说一次开始改,从那时起重新算。
    在等他的照旧从给他看那时起算。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ONE)
    F.register(repo, ONE, "测试")
    fixing, looking = _said(repo, "在改的"), _said(repo, "给他看过的")
    _in(repo, fixing, ONE, since=_ago(hours=20))
    _in(repo, looking, ONE, since=_ago(hours=20, minutes=1), waits=tb.LOOK)
    _alive(home, (ONE, "busy", "维修窗口"))
    assert _where(repo)["在改的"][1:] == ("fixing", "修了 20 小时")
    rows = json.loads((home / "agents.json").read_text())
    rows[0]["startedAt"] = int((dt.datetime.now() - dt.timedelta(minutes=5)).timestamp() * 1000)
    (home / "agents.json").write_text(json.dumps(rows))
    assert _where(repo)["在改的"][1:] == ("fixing", "那个窗口关掉又开过，没记这次修了多久")
    assert _where(repo)["给他看过的"][1:] == ("review", "等了 20 小时")
    assert cli.main(["here", fixing["id"], "--start"]) == 0
    assert _where(repo)["在改的"][1:] == ("fixing", "修了不到 1 分钟")


def test_old_records_without_the_time(repo, home):
    """旧记录没有这个时刻:不写多久,也不出错。写坏的时刻读的时候报出来。"""
    F.register(repo, ONE, "测试")
    _alive(home, (ONE, "busy", "维修窗口"))
    e = {w: _said(repo, w) for w in tb.WAITS}
    for w, x in e.items():
        _in(repo, x, ONE, waits=w)
    assert {t: why for t, (_, _, why) in _where(repo).items()} == {
        "look": "改好了，等你看图", "answer": "有几种改法，等你选", "ok": "你点过头，在等测试"}
    _in(repo, e["look"], ONE, since=5)
    assert len(tb.read(tb.rounds_dir_of(repo)).unreadable) == 1


# ---------------------------------------------------------------- 去那个窗口

@pytest.fixture
def desktop(home, monkeypatch):
    """假的桌面:open(编号, 名字, 窗口号, 状态) 起一段对话(真的 sleep 进程,窗口号在它的环境里;窗口号为 None 是查不到,如 Wayland)。went() 是真去了
    哪几个窗口;wont 这个文件在,就是调了也没到最前。"""
    f = home / ".local/bin/raise-window"
    f.write_text('#!/bin/bash\necho "$1 $DISPLAY $XAUTHORITY" >> "$HOME/went"\n[ ! -e "$HOME/wont" ]\n', encoding="utf-8")
    f.chmod(0o755)
    monkeypatch.setenv("DISPLAY", ":后端自己的")
    started, rows = [], []

    class Desktop:
        def open(self, session, name, window, status="busy"):
            env = {"PATH": "/usr/bin:/bin", "DISPLAY": ":7", "XAUTHORITY": "/x/auth", **({"WINDOWID": str(window)} if window else {})}
            p = subprocess.Popen(["sleep", "60"], env=env)
            started.append(p)
            rows.append({"pid": p.pid, "sessionId": session, "name": name, "status": status, "startedAt": len(rows)})
            self.write()
            return p

        def close(self, session):
            rows[:] = [r for r in rows if r["sessionId"] != session]
            self.write()

        def write(self):
            (home / "agents.json").write_text(json.dumps(rows), encoding="utf-8")

        def went(self) -> list[str]:
            f = home / "went"
            return f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    yield Desktop()
    for p in started:
        p.kill()
        p.wait()


def _seats(client) -> dict:
    """{哪件事: 去处}"""
    return {r["text"]: r["to"] for g in client.get("/repairs").json()["groups"] for r in g["rows"]}


def _jump(client, session, origin=PAGE):
    return client.post("/repairs/jump", json={"session": session}, headers={"origin": origin} if origin else {})


def test_going_to_a_window(client, repo, home, desktop):
    """去得成的、和别的对话同一个终端窗口的、查不到窗口的、关了的、在另一台机器上的,各一例:看板上写的话、真去的结果都对得上。"""
    far, talk = "70000000-aaaa-bbbb-cccc-000000000000", "80000000-aaaa-bbbb-cccc-000000000000"
    for s in (ONE, TWO):
        F.register(repo, s, "测试")
    for name, s, machine in (("能去的", ONE, "pc"), ("同一个窗口的", TWO, "pc"), ("查不到的", TALK, "pc"), ("别处的", far, "upc")):
        _in(repo, _said(repo, name), s, machine, waits=tb.LOOK)
    _said(repo, "没交成的")
    desktop.open(ONE, "维修窗口", 111)
    desktop.open(TWO, "维修窗口 2", 222)
    desktop.open(talk, "别的对话", 222)
    desktop.open(TALK, "随便聊聊", None)
    seats = _seats(client)
    assert {t: (s["session"], s["name"], s["how"]) for t, s in seats.items()} == {
        "能去的": (ONE, "维修窗口", "jump"), "同一个窗口的": (TWO, "维修窗口 2", "tab"), "查不到的": (TALK, "随便聊聊", "unknown"),
        "别处的": (None, "维修窗口", "elsewhere"), "没交成的": (None, "客服", "closed")}
    assert seats["能去的"]["say"] is seats["能去的"]["paste"] is None
    assert {t: s["say"]["zh"] for t, s in seats.items() if s["say"]} == {
        "同一个窗口的": "那个终端窗口里开着几个对话，到了以后自己点「维修窗口 2」那个标签", "查不到的": "查不到「随便聊聊」在哪个窗口，请自己切过去",
        "别处的": "在另一台机器 upc 上，到那边的「维修窗口」去", "没交成的": "「客服」没开着；要开它，另开一个终端，粘贴这一行："}
    assert seats["没交成的"]["paste"] == f"cd {repo} && {L.DESK_CMD}"
    assert desktop.went() == []                                            # 只看,没动
    assert _jump(client, ONE).json() == {"to": seats["能去的"]}
    to = _jump(client, TWO, f"http://127.0.0.1:{PORT}").json()["to"]
    assert to["how"] == "tab" and to["say"]["zh"] == "切到那个终端窗口了，里面开着几个对话，自己点「维修窗口 2」那个标签"
    assert desktop.went() == ["111 :7 /x/auth", "222 :7 /x/auth"]
    assert _jump(client, TALK).json()["to"]["how"] == "unknown" and len(desktop.went()) == 2
    (home / "wont").touch()                                                 # 调了,没到最前(窗口已经没了、窗口管理器没照做)
    to = _jump(client, ONE).json()["to"]
    assert to["how"] == "unknown" and to["say"]["zh"] == "查不到「维修窗口」在哪个窗口，请自己切过去"


def test_a_window_that_closed_gets_a_line_to_paste(client, repo, home, desktop):
    """客服关了给开它的那行;看板上还写着去、点的时候窗口刚关了的,不去,也不报错成别的。"""
    F.register(repo, ONE, "测试")
    F.register(repo, DESK, "测试", kind=tb.DESK)
    _in(repo, _said(repo, "看图的"), ONE, waits=tb.LOOK)
    _said(repo, "攒着的", aside=True, offered=True)
    desktop.open(ONE, "维修窗口", 111)
    desktop.open(DESK, "我的客服", 333)
    assert {t: (s["name"], s["how"]) for t, s in _seats(client).items()} == {"看图的": ("维修窗口", "jump"), "攒着的": ("我的客服", "jump")}
    desktop.close(ONE)
    assert _jump(client, ONE).status_code == 404 and desktop.went() == []
    assert _seats(client)["看图的"]["name"] == "我的客服"                    # 归到没人在修的,去客服说一声
    b = _board(repo)
    e = next(x for x in b.left if F.title(x) == "看图的")
    seat = J.seat_of(b, e, F.Place("review", "", ONE))
    assert seat.how == "closed" and seat.paste == f"cd {repo} && claude -r {ONE}"


def test_who_may_ask_and_where_to(client, repo, home, desktop):
    """清单里没有牵涉到的对话、别的来源发来的都不理,也不把窗口号、命令当对话编号用。"""
    F.register(repo, ONE, "测试")
    _in(repo, _said(repo, "看图的"), ONE, waits=tb.LOOK)
    desktop.open(ONE, "维修窗口", 111)
    desktop.open(TWO, "不相干的对话", 222)
    for origin in (None, "null", "https://evil.example", f"http://evil.example:{PORT}", f"http://localhost:{PORT + 1}", f"https://localhost:{PORT}"):
        assert _jump(client, ONE, origin).status_code == 403, origin
    for session in (TWO, "111", "", "x; rm"):
        assert _jump(client, session).status_code == 404, session
    assert desktop.went() == []


def test_the_gate_keeps_it_off_his_desktop(client, repo, home, desktop, monkeypatch):
    """总闸开着(指到没有假命令的目录):去不了,真的那个脚本一次也没跑。"""
    F.register(repo, ONE, "测试")
    _in(repo, _said(repo, "看图的"), ONE, waits=tb.LOOK)
    desktop.open(ONE, "维修窗口", 111)
    monkeypatch.setenv(L.BIN_ENV, GATE)
    ran, run = [], subprocess.run
    monkeypatch.setattr(J.subprocess, "run", lambda cmd, **kw: (ran.append(cmd), run(cmd, **kw))[1])
    assert _jump(client, ONE).json()["to"]["how"] == "unknown" and desktop.went() == []
    assert not any("raise_window.py" in str(x) for cmd in ran for x in cmd) and [str(Path(GATE) / "raise-window"), "111"] in ran


def test_the_real_one_gives_up_quietly_without_a_screen():
    """真的那个脚本连不上屏幕时以 1 退出,不报错、不打印。"""
    r = subprocess.run([sys.executable, str(Path(J.__file__).with_name("raise_window.py")), "1"], capture_output=True, text=True,
                       env={k: v for k, v in os.environ.items() if k not in J.SCREEN})
    assert (r.returncode, r.stdout, r.stderr) == (1, "", "")


# ---------------------------------------------------------------- 接口

def test_what_the_page_gets(client, repo, home):
    """每行带哪件事、它原来说的事;挪出来的写为什么挪,里面的记录编号不给页面;毛病编号、对话记录的位置都不给。读不出的记录另列,不在哪一组里。"""
    rounds = tb.rounds_dir_of(repo)
    assert client.get("/repairs").json() == {
        "groups": [{"group": g, "name": n, "rows": []} for g, n in F.GROUPS.items()], "problems": []}
    said = tb.record_said(rounds, rnd="r", step="s", quotes=["反馈 f-pc-92 那处不对\n怎么回事"], machine="pc")
    named = _said(repo, "日期拨不到某一天", aside=True, offered=True)
    moved = tb.record_moved_out(rounds, rnd="r", step="s", place="q-pc-3", reason="先前记在 pc-20261214T030405.678Z", errors=["x"], machine="pc")
    r = client.get("/repairs")
    rows = {x["text"]: x for g in r.json()["groups"] for x in g["rows"]}
    assert {t: x["quote"] for t, x in rows.items()} == {
        "反馈 f-pc-92 那处不对 怎么回事": None, "日期拨不到某一天": "原话", "先前记在另一条": None}
    assert set(rows["日期拨不到某一天"]) == {"kind", "no", "word", "text", "quote", "noted", "why", "to", "shown"} and rows["日期拨不到某一天"]["word"] == "攒着"
    assert not any(e["id"] in r.text for e in (said, named, moved)) and [rows[t]["no"] for t in (
        "反馈 f-pc-92 那处不对 怎么回事", "日期拨不到某一天", "先前记在另一条")] == [1, 3, 5]
    (tb.bug_dir(rounds) / "pc-20261214T000000.000Z.bug").write_text("{半截", encoding="utf-8")
    body = client.get("/repairs").json()
    assert len(body["problems"]) == 1 and body["problems"][0].startswith("pc-20261214T000000.000Z.bug：")
    assert sum(len(g["rows"]) for g in body["groups"]) == 3


def test_he_can_read_what_was_shown_from_the_board(client, repo, home):
    """给他看这件时的正文:等他看的、他点过头的、今天换上的带着;他说不对、又在改的不带,存着的是改之前的样子;没给他看过的为空。"""
    rounds = tb.rounds_dir_of(repo)
    F.register(repo, ONE, "测试")
    _alive(home, (ONE, "busy", "维修窗口"))
    for name, wait in (("等他看的", tb.LOOK), ("点过头的", tb.OK), ("又在改的", None), ("要他选的", tb.ANSWER), ("换上了的", None)):
        e = _said(repo, name)
        _in(repo, e, ONE, since=_ago(minutes=3), **({"waits": wait} if wait else {}))
        _put(repo, e, shown=f"{name}，换上后\nhttp://127.0.0.1:5190/x/1.png")
    tb.update(rounds, e["id"], machine="pc", status=tb.FIXED)
    _in(repo, _said(repo, "没写正文的"), ONE, waits=tb.LOOK)
    got = {x["text"]: x["shown"] for g in client.get("/repairs").json()["groups"] for x in g["rows"]}
    assert got == {**{n: f"{n}，换上后\nhttp://127.0.0.1:5190/x/1.png" for n in ("等他看的", "点过头的", "换上了的")},
                   "又在改的": None, "要他选的": None, "没写正文的": None}


def test_the_steps_survive_when_the_repairs_cannot_be_read(client, repo, monkeypatch):
    """认不出主目录(git 出错同理):看板报读不出,各 pattern 的步照常。"""
    d = tb.rounds_dir_of(repo) / "p"
    d.mkdir()
    (d / "2026-12-19-1.json").write_text(json.dumps({"pattern": "p"}), encoding="utf-8")
    _said(repo, "一处")

    def no_repo():
        raise tb.NotInRepo("不在 git 仓库里")
    monkeypatch.setattr(api, "_main_checkout", no_repo)
    r = client.get("/repairs")
    assert r.status_code == 503 and "不在 git 仓库里" in r.text
    assert client.get("/progress").json()["patterns"]["p"]["step"] == 2


def test_it_only_reads(client, repo, home):
    """读一次之后,轮次目录与仓库一个文件也没变。"""
    _in(repo, _said(repo, "一处"), ONE, waits=tb.LOOK)

    def snapshot():
        return {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
    before = snapshot()
    assert client.get("/repairs").status_code == 200 and snapshot() == before
