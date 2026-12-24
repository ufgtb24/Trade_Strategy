"""每次收到他的话时跑的钩子(.claude/hooks/fix_waiting.py):有在等他的、断了的、还没问过他的工具毛病,递一行给客服;普通对话只听到自己记的。

钩子只能用标准库,判法照抄 path2_web/annotation/fix_window.py 的一小份:这里拿两边对。全在临时仓库里跑,claude 是假的。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb

REPO = Path(__file__).resolve().parents[2]
HOOK = Path(".claude/hooks/fix_waiting.py")
ME, FIX = "s-me", "s-fix"              # 普通对话,维修窗口
OPENED = "{schema: 1, pattern: p, at: '2026-12-19T00:00:00Z', machine: pc}\n"


@pytest.fixture
def main(tmp_path, monkeypatch):
    """当主目录的临时仓库,钩子在里面;main.live(...) 换活着的对话。"""
    m = tmp_path / "main"
    (m / HOOK).parent.mkdir(parents=True)
    shutil.copy(REPO / HOOK, m / HOOK)
    (m / "configs").mkdir()
    (m / "configs/path2_web.yaml").write_text("backend_port: 1\nmachine: pc\n", encoding="utf-8")
    for args in (["init", "-q", "-b", "work"], ["commit", "-q", "--allow-empty", "-m", "init"]):
        _git(m, *args)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "claude").write_text(f'#!/bin/bash\ncat "{tmp_path}/agents.json"\n', encoding="utf-8")
    (bin_ / "claude").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}:/usr/bin:/bin")
    _live(tmp_path)
    return m


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args], check=True,
                   capture_output=True)


def _live(tmp_path, **status):
    (tmp_path / "agents.json").write_text(json.dumps([{"pid": 1, "sessionId": s.replace("_", "-"), "status": st, **({"name": "改过名的"} if s == "s_named" else {})}
                                                      for s, st in status.items()]), encoding="utf-8")


def _said(main, summary, session=ME, by=tb.OTHER, **window):
    """在普通对话里记一条;window 给了就归 s-fix(machine 缺省 pc)。"""
    rounds = tb.rounds_dir_of(main)
    e = tb.record_said(rounds, rnd="r", step="s", quotes=["x"], machine="pc", summary=summary, session=session, by=by)
    if window:
        F.register(main, FIX, "测试")
        tb.put(rounds, [e["id"]], window={"session": FIX, "machine": "pc", "at": "2026-12-20T10:00:00.000Z", **window})
    return e["id"]


def _run(main, session=ME, script=None, prompt="好") -> str:
    r = subprocess.run(["python3", str(script or main / HOOK)], input=json.dumps({"session_id": session, "prompt": prompt}),
                       capture_output=True, text=True, cwd=main)
    assert (r.returncode, r.stderr) == (0, "")
    return r.stdout


def test_it_says_what_is_waiting_for_him(main, tmp_path):
    """改好了等他看的、等他定的:叫会话结尾带半句,在另一台机器窗口里的写明是哪台。别的对话记的不算;维修窗口自己不递;worktree 里跑的读主目录那一份。"""
    _said(main, "一", at="2026-12-20T10:00:00.000Z", waits="look")
    _said(main, "二", waits="look")
    _said(main, "三", waits="answer")
    _said(main, "别的对话记的", session="s-other", waits="look")
    _live(tmp_path, s_fix="busy")
    out = _run(main)
    assert "结尾带半句：（不急：「维修窗口」有 2 处改好了，等你看图，有 1 处要你定。）" in out and "没有人在改" not in out
    assert _run(main, FIX) == "" and "有 1 处改好了，等你看图。）" in _run(main, "s-other") and _run(main, "s-new") == ""
    _git(main, "add", str(HOOK))
    _git(main, "commit", "-q", "-m", "钩子")
    _git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "x")
    assert _run(main, script=tmp_path / "wt" / HOOK) == out
    _said(main, "四", waits="look", machine="upc")
    assert "（不急：「维修窗口」有 2 处改好了，等你看图，有 1 处要你定；upc 上的「维修窗口」有 1 处改好了，等你看图。）" in _run(main)


@pytest.mark.parametrize("live", [{}, {"s_fix": "idle"}, {"s_fix": "busy"}, {"s_fix": "waiting"}])
@pytest.mark.parametrize("beside, files", [(None, []), ("look", []), ("ok", []), ("ok", ["2026-12-19-1.json"]), (
    "ok, 动到页面以外", ["2026-12-19-1.json"]), ("ok, 动到页面以外", ["opened.yaml"]), (
    "ok, 动到页面以外", ["2026-12-19-1.json", "2026-12-19-1.handback.md"])])
def test_what_counts_as_dropped_is_the_same_as_on_the_board(main, tmp_path, live, beside, files):
    """断了的:和 fix_window.py 的 Board.loose 逐条对上(没归过、归了的窗口关了、停住了;先不修的、拆成票的、在另一台的、修好了的、他点过头在等交还的
    不算);窗口停住时只看这一件自己,同一个窗口里另一件在等他看也一样断了。"""
    rounds = tb.rounds_dir_of(main)
    (rounds / "p").mkdir(parents=True)
    for name in files:
        (rounds / "p" / name).write_text(OPENED if name == "opened.yaml" else "{}", encoding="utf-8")
    _said(main, "没归过")
    _said(main, "归了", machine="pc")
    _said(main, "在另一台", machine="upc")
    waits, _, beyond = (beside or "").partition(", ")
    _said(main, "同一个窗口里的另一件", machine="pc", **({"waits": waits} if waits else {}), **({"beyond": True} if beyond else {}))
    tb.put_aside(rounds, _said(main, "不急的"))
    tb.put(rounds, [_said(main, "拆成票在做的")], tickets={"dir": ".scratch/x-implementation", "machine": "pc"})
    tb.update(rounds, _said(main, "标成修好的"), machine="pc", status=tb.FIXED)
    _git(main, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(_said(main, "合进来的")))
    _live(tmp_path, **live)
    board = F.look(rounds, lambda: main, "pc", {s.replace("_", "-"): [{"status": st}] for s, st in live.items()})
    out, ids = _run(main), [e["id"] for e in board.loose]
    assert ids and f"有 {len(ids)} 处没有人在改了。答完他就跑 `{F.OPEN} {' '.join(ids)}`" in out
    assert ("等你看图" in out) == (beside == "look" and bool(live))


def test_nothing_to_say_or_nothing_it_can_read(main, tmp_path):
    """都在改着、清单坏了、查不成活着的对话、送来的不是 JSON:什么也不打印,以 0 退出。"""
    _said(main, "在改", machine="pc")
    _live(tmp_path, s_fix="busy")
    assert _run(main) == ""
    folder = tb.bug_dir(tb.rounds_dir_of(main))
    (folder / "pc-20261214T000000.000Z.bug").write_text("{半截", encoding="utf-8")
    assert _run(main) == ""                                       # 写了一半的跳过,别的照读
    (tmp_path / "agents.json").write_text("出错了", encoding="utf-8")
    assert _run(main) == ""
    r = subprocess.run(["python3", str(main / HOOK)], input="", capture_output=True, text=True)
    assert (r.returncode, r.stdout, r.stderr) == (0, "", "")


def test_one_bad_file_does_not_silence_or_repeat_the_rest(main, tmp_path):
    """两台同时改留下的冲突副本不当成另一条;他说记错了以后,副本还写着没修也不再提。内容不成样子的那条跳过,别的照说。"""
    e = _said(main, "一")
    folder = tb.bug_dir(tb.rounds_dir_of(main))
    (folder / f"{e}.sync-conflict-20261222-010000-ABCDEFG.bug").write_bytes((folder / f"{e}.bug").read_bytes())
    for i, text in enumerate(("[]", "3", '{"id": "pc-20261214T000000.002Z", "status": "recorded", "window": []}',
                              '{"id": "pc-20261214T000000.003Z", "status": "recorded"}')):
        (folder / f"pc-20261214T000000.00{i}Z.bug").write_text(text, encoding="utf-8")
    assert f"有 1 处没有人在改了。答完他就跑 `{F.OPEN} {e}`" in _run(main)
    tb.update(tb.rounds_dir_of(main), e, machine="pc", status=tb.UNFOUNDED, note="记错了")
    assert _run(main) == ""


def test_it_is_quick_and_wired_up(main, tmp_path):
    """他每说一句都要等它:0.2 秒以内(取三次里最快的,机器忙时不误报)。项目设置里挂的就是这一份。"""
    for i in range(60):
        _said(main, f"第 {i} 件", waits="look")
    _live(tmp_path, s_fix="busy")

    def once() -> float:
        t = time.perf_counter()
        assert "60 处" in _run(main)
        return time.perf_counter() - t
    assert min(once() for _ in range(3)) < 0.2
    hooks = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    assert str(HOOK) in hooks[0]["hooks"][0]["command"]


@pytest.mark.parametrize("live, dropped", [({}, 1), ({"s_talk": "idle"}, 0), ({"s_talk": "waiting"}, 0), ({"s_talk": "busy"}, 0)])
def test_an_ordinary_talk_keeps_its_one(main, tmp_path, live, dropped):
    """归没登记的对话的,开着就在它手上,关了才算断;和 Board.loose 对上。"""
    _said(main, "别的窗口的", waits="look")
    e = _said(main, "普通对话在改的", session=ME, machine="pc")
    tb.put(tb.rounds_dir_of(main), [e], window={"session": "s-talk", "machine": "pc", "at": "2026-12-20T10:00:00.000Z"})
    _live(tmp_path, s_fix="busy", **live)
    board = F.look(tb.rounds_dir_of(main), lambda: main, "pc", {s.replace("_", "-"): [{"status": st}] for s, st in {"s_fix": "busy", **live}.items()})
    assert len(board.loose) == dropped and (e in _run(main)) == bool(dropped)


def test_it_says_the_name_the_window_has_now(main, tmp_path):
    e = _said(main, "改好的", waits="look")
    F.register(main, "s-named", "测试")
    tb.put(tb.rounds_dir_of(main), [e], window={"session": "s-named", "machine": "pc", "at": "2026-12-20T10:00:00.000Z", "waits": "look"})
    _live(tmp_path, s_named="idle")
    assert "（不急：「改过名的」有 1 处改好了，等你看图。）" in _run(main)


DESK = "s-desk"
HEAD = "（自动看到的，不是用户说的）"


def _all_kinds(main) -> dict:
    """清单里各种情形各一条,都不是在客服里记的 {名: 编号}。"""
    rounds = tb.rounds_dir_of(main)
    ids = {"没问过": _said(main, "没问过", session="s-other"), "问过": _said(main, "问过"), "等看": _said(main, "等看", session="s-other", waits="look"),
           "等定": _said(main, "等定", waits="answer"), "断了": _said(main, "断了", session="s-other"), "拆成票": _said(main, "拆成票"),
           "先放着": _said(main, "先放着"), "修好了": _said(main, "修好了")}
    at = "2026-12-20T10:00:00.000Z"
    tb.put(rounds, [ids["没问过"]], aside=at)
    tb.put(rounds, [ids["问过"]], aside=at, offered=at)
    tb.put(rounds, [ids["拆成票"]], aside=at, tickets={"dir": ".scratch/x-implementation", "machine": "pc"})
    tb.put(rounds, [ids["先放着"]], aside=f"{at} 在走 wayfinder")
    tb.put(rounds, [ids["修好了"]], aside=at)
    _git(main, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(ids["修好了"]))
    where = dict(rnd="p/2026-12-18-1", step="第 4 步", machine="pc")
    ids["数出来的"] = tb.record_counted(rounds, place="p 计数", text="连着两轮涨", **where)["id"]
    ids["挪出去的"], ids["挪出去、归了窗口的"] = (
        tb.record_moved_out(rounds, place=f"question:q-{i}", reason="检查判错了", errors=["报错"], **where)["id"] for i in (1, 2))
    tb.put(rounds, [ids["挪出去、归了窗口的"]], window={"session": FIX, "machine": "pc", "at": at, "waits": "look"})
    return ids


@pytest.mark.parametrize("live", [{"s_fix": "busy"}, {"s_fix": "idle"}, {}])
def test_the_desk_hears_about_all_of_them(main, tmp_path, live):
    """客服里递三种,不管在哪记的:还没问过他的、改好了等他看(要他定)的、没有人在改的;和 fix_window.py 的认法逐条对上。"""
    _all_kinds(main)
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_desk="busy", **live)
    board = F.look(tb.rounds_dir_of(main), lambda: main, "pc", {s.replace("_", "-"): [{"status": st}] for s, st in live.items()})
    out, new, loose = _run(main, DESK), [e["id"] for e in F.unoffered(board)], [e["id"] for e in board.loose]
    assert len(new) == 3 and f"{HEAD}还没问过他修不修的有 3 处：" in out and "末尾加一行「又转来 3 件工具毛病，聊完这件我再拿给你看」" in out
    assert set(out.split("3 处：")[1].split("。")[0].split()) == set(new)
    assert loose and f"有 {len(loose)} 处没有人在改了。答完他就跑 `{F.OPEN} {' '.join(loose)}`" in out
    assert ("「维修窗口」有 2 处改好了，等你看图，有 1 处要你定。" in out) == bool(live)


def test_it_stays_out_of_the_way_when_he_types_the_desk_command(main, tmp_path):
    """他打 /annotation-support 那一句什么也不递(弹出来的客服打之前就登记了,递了会叫它先去查,说明就出得晚);下一句照旧。只是提到它的照递。"""
    _all_kinds(main)
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_desk="busy")
    for prompt in ("/annotation-support", "/annotation-support 页面上的框点不动"):
        assert _run(main, DESK, prompt=prompt) == "" == _run(main, prompt=prompt)
    assert _run(main, DESK) == _run(main, DESK, prompt="刚才打 /annotation-support 没反应") != "" != _run(main)


@pytest.mark.parametrize("live", [{"s_desk": "idle", "s_fix": "busy"}, {"s_desk": "busy", "s_fix": "idle"}, {"s_fix": "idle"}, {}])
def test_what_the_desk_still_has_to_arrange_is_the_same_as_on_the_board(main, tmp_path, live):
    """他在标注对话里说了修、转给客服的:客服开着,只递给客服、叫它安排,别处不叫人接;客服关了,照断了的递。和 fix_window.py 的 Board.arranging、loose 逐条
    对上(没归过的、归着一个窗口的、转给另一台的、他又说先不修的)。"""
    rounds = tb.rounds_dir_of(main)
    F.register(main, DESK, "测试", kind=tb.DESK)
    F.register(main, FIX, "测试")
    for what, window, machine in (("没归过", {}, "pc"), ("归了窗口", {"machine": "pc"}, "pc"), ("转给另一台", {}, "upc"), ("改口先不修", {}, "pc")):
        e = _said(main, what, **window)
        tb.put_to_desk(rounds, [e], machine)
    tb.put_aside(rounds, e)
    plain = _said(main, "没转过的")
    _live(tmp_path, **live)
    board = F.look(rounds, lambda: main, "pc", {s.replace("_", "-"): [{"status": st}] for s, st in live.items()})
    arranging, loose = ([e["id"] for e in es] for es in (filter(board.arranging, board.left), board.loose))
    assert len(arranging) == 2 * ("s_desk" in live) and plain in loose
    assert f"有 {len(loose)} 处没有人在改了。答完他就跑 `{F.OPEN} {' '.join(loose)}`" in _run(main) and "等你安排的" not in _run(main)
    if "s_desk" in live:
        out = _run(main, DESK)
        assert f"他在别的对话里说了修、等你安排的有 {len(arranging)} 处：{' '.join(arranging)}。答完他就照说明「别的对话发来消息」" in out
        assert f"分好窗口直接交（`{F.OPEN} <编号> --arranged`）" in out
        assert f"没有人在改了。答完他就跑 `{F.OPEN} {' '.join(loose)}`" in out


def test_an_ordinary_talk_is_not_told_to_hand_over_what_the_desk_is_arranging(main, tmp_path):
    """普通对话记的、手上只有等客服安排的那一件:客服开着,一个字也不递;关了才叫它交。"""
    e = _said(main, "转给客服的")
    tb.put_to_desk(tb.rounds_dir_of(main), [e], "pc")
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_desk="idle")
    assert _run(main) == ""
    _live(tmp_path)
    assert f"答完他就跑 `{F.OPEN} {e}`" in _run(main)


def test_an_ordinary_talk_hears_only_its_own(main, tmp_path):
    """普通对话只听到自己记的那几件,一个字不多;维修窗口什么也不听。登记过客服也一样。"""
    ids = _all_kinds(main)
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_fix="busy", s_desk="busy")
    assert _run(main) == f"{HEAD}这条回话的结尾带半句：（不急：「维修窗口」有 1 处要你定。）"
    assert _run(main, "s-other") == (
        f"{HEAD}这条回话的结尾带半句：（不急：「维修窗口」有 1 处改好了，等你看图。）\n"
        f"{HEAD}他说过的标注工具毛病有 1 处没有人在改了。答完他就跑 `{F.OPEN} {ids['断了']}`，照打印的做，不用跟他提")
    assert _run(main, FIX) == _run(main, "s-new") == ""


def test_what_an_ordinary_talk_handed_over_is_the_desks(main, tmp_path):
    """普通对话转给客服的(没说修的、说了修的):由客服递,那个对话里不再提;和 Board 的认法对上。"""
    rounds = tb.rounds_dir_of(main)
    ask, fix = _said(main, "没说修的"), _said(main, "说了修的")
    tb.put(rounds, [ask], aside="2026-12-20T10:00:00.000Z")
    tb.put_to_desk(rounds, [fix], "pc")
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_desk="idle", s_me="busy")
    board = F.look(rounds, lambda: main, "pc", {"s-desk": [{"status": "idle"}], ME: [{"status": "busy"}]})
    assert [e["id"] for e in F.unoffered(board)] == [ask] and [e["id"] for e in board.left if board.arranging(e)] == [fix] and board.loose == []
    out = _run(main, DESK)
    assert _run(main) == "" and f"等你安排的有 1 处：{fix}。" in out and f"还没问过他修不修的有 1 处：{ask}。" in out and "没有人在改" not in out


@pytest.mark.parametrize("by", [tb.MARKING, None])
def test_the_marking_talk_hears_nothing(main, tmp_path, by):
    """标注对话里一个字也不递,哪怕那几件就是它记的(没写在哪种对话里记的旧条目也算):工具的事归客服。客服里照旧。"""
    for what, more in (("断了", {}), ("等看", {"waits": "look"}), ("等定", {"waits": "answer"})):
        _said(main, what, session="s-mark", by=by, **more)
    tb.put(tb.rounds_dir_of(main), [_said(main, "没问过", session="s-mark", by=by)], aside="2026-12-20T10:00:00.000Z")
    F.register(main, DESK, "测试", kind=tb.DESK)
    _live(tmp_path, s_fix="busy", s_desk="busy")
    assert _run(main, "s-mark") == ""
    out = _run(main, DESK)
    assert "有 1 处改好了，等你看图，有 1 处要你定" in out and "有 1 处没有人在改了" in out and "还没问过他修不修的有 1 处" in out


@pytest.mark.parametrize("text", ["{半截", "3", "[]"])
def test_a_desk_list_it_cannot_read_stays_quiet(main, tmp_path, text):
    _all_kinds(main)
    f = main / ".git" / F.LISTS[tb.DESK]
    f.parent.mkdir(exist_ok=True)
    f.write_text(text, encoding="utf-8")
    _live(tmp_path, s_fix="busy", s_desk="busy")
    assert _run(main, DESK) == ""
