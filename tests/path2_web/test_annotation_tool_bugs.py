"""毛病记录(path2_web/annotation/tool_bugs.py)与它的命令行外壳(skill 脚本 tool_bug.py)。

全部在临时目录上跑:轮次目录是 tmp_path 下的临时目录,认生效、找主目录用临时 git 仓库(含一个链接 worktree),
绝不碰真主目录的 outputs/annotation_rounds/(autouse 守卫:进程内谁问到真主目录就当场失败)。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from types import SimpleNamespace

import pytest

import path2_apps.bo_only.dag_spec as bo_only
from path2_web.annotation import fix_launch, fix_window
from path2_web.annotation import round_checks as rc
from path2_web.annotation import tool_bugs as tb
from path2_web.config import load_config, machine_name
from tests.path2_web.test_annotation_revision import _save, env  # noqa: F401  env 是 fixture

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude" / "skills" / "annotation-round" / "scripts" / "tool_bug.py"
T0 = dt.datetime(2026, 12, 14, 3, 4, 5, 678000, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _never_the_real_main(monkeypatch):
    """进程内找主目录时,找到的若是本仓库的主目录(真轮次目录所在)就失败:测试只许用临时仓库。"""
    real = tb.main_checkout

    def guarded(start):
        main = real(start)
        assert main != real(REPO), f"测试找到了真主目录 {main}"
        return main
    monkeypatch.setattr(tb, "main_checkout", guarded)


def _said(rounds, **kw):
    args = dict(rnd="new_step/2026-12-11-1", step="两轮之间", quotes=["deny / add 是啥意思"], machine="pc", now=T0)
    return tb.record_said(rounds, **{**args, **kw})


def _moved(rounds, **kw):
    args = dict(rnd="new_step/2026-12-11-1", step="定格后检查", place="feedback:f-pc-92",
                reason="检查把暂时利空判成毛病还在", errors=["判成 still_buying"], machine="pc", now=T0)
    return tb.record_moved_out(rounds, **{**args, **kw})


def _files(rounds) -> list[str]:
    d = tb.bug_dir(rounds)
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


# ---------------------------------------------------------------- 各种来源

def test_each_source_is_recorded_with_all_fields(tmp_path):
    said, moved = _said(tmp_path, machine="upc"), _moved(tmp_path)
    r = tb.read(tmp_path)
    assert r.problems == [] and [e["id"] for e in r.entries] == sorted([said["id"], moved["id"]])
    for e in r.entries:
        assert set(e) == {*tb._KEYS, "no"}
        assert e["status"] == tb.RECORDED and e["history"][0]["status"] == tb.RECORDED
        assert e["summary"] is None and e["tier"] is None
    by = {e["source"]: e for e in r.entries}
    assert by["said"]["quotes"] == [{"kind": "words", "text": "deny / add 是啥意思"}] and not by["said"]["moved_out"]
    assert (by["moved_out"]["moved_out"], by["moved_out"]["place"], by["moved_out"]["reason"]) == (
        True, "feedback:f-pc-92", "检查把暂时利空判成毛病还在")
    assert by["moved_out"]["quotes"] == [{"kind": "error", "text": "判成 still_buying"}]
    assert by["said"]["machine"] == "upc" and said["id"] == "upc-20261214T030405.678Z"


def test_entries_of_the_old_kinds_still_read(tmp_path):
    """真清单里有的旧条目读得出、字段照原样在,也改得动:来源 spotted、counted、moved_out,引文带位置,档有值,history 里
    有不再用的状态。"""
    def old(n, source, **kw):
        at = f"2026-12-18T15:43:2{n}.431Z"
        history = [{"at": at, "machine": "upc", "status": s, "note": None} for s in ("recorded", "fixed", "unfixable", "asked", "fixed")]
        e = {"schema": 1, "id": f"upc-20261218T15432{n}.431Z", "source": source, "machine": "upc", "created": at,
             "round": "new_step/2026-12-18-1", "step": "答题", "quotes": [{"kind": "error", "text": "数错了"}], "moved_out": False,
             "place": None, "reason": None, "cost": "多问一句", "category": None, "status": "fixed", "summary": "改好了",
             "tier": "notice", "history": history, **kw}
        tb.bug_dir(tmp_path).mkdir(exist_ok=True)
        (tb.bug_dir(tmp_path) / f"{e['id']}{tb.SUFFIX}").write_text(json.dumps(e), encoding="utf-8")
        return e
    entries = [
        old(1, "spotted", quotes=[{"kind": "words", "text": "啥意思", "locations": [{"transcript": "/x/a.jsonl", "line": 5}]}]),
        old(2, "counted", place="new_step 计数 open_questions"),
        old(3, "moved_out", moved_out=True, place="feedback:f-pc-92", reason="检查判错"),
        old(4, "said", files=["path2_web_ui/src/a.ts"])]
    r = tb.read(tmp_path)
    assert r.problems == [] and r.entries == [{**e, "no": 2 * k + 1} for k, e in enumerate(entries)]
    for e in entries:
        assert tb.update(tmp_path, e["id"], machine="pc", status="recorded")["history"][:-1] == e["history"]


def test_said_is_taken_literally_without_a_transcript(tmp_path):
    """他说的照字面记:原话不在任何对话记录里也记(他就是出处)。"""
    e = _said(tmp_path, quotes=["这句话哪份对话记录里都没有"])
    assert tb.get(tmp_path, e["id"])["quotes"][0]["text"] == "这句话哪份对话记录里都没有"


@pytest.mark.parametrize("kw, reason", [
    (dict(rnd=" "), "缺哪一轮(round)"),
    (dict(quotes=[]), "缺原话或报错(至少一段)"),
])
def test_said_still_needs_where_and_words(tmp_path, kw, reason):
    with pytest.raises(tb.Refused) as e:
        _said(tmp_path, **kw)
    assert reason in e.value.reasons and _files(tmp_path) == []


def test_moved_out_needs_place_and_reason(tmp_path):
    with pytest.raises(tb.Refused) as e:
        _moved(tmp_path, place="", reason=" ")
    assert e.value.reasons == ["缺那一处(place)", "缺为什么挪(reason)"]


# ---------------------------------------------------------------- 状态

def test_status_only_takes_listed_values_and_keeps_history(tmp_path):
    bug = _said(tmp_path)["id"]
    for status, note, reason in [("done", None, "状态只能是"), ("unfixable", "修不了", "状态只能是"),
                                 ("unfounded", "  ", "改成 unfounded 要带说明"), (None, "只有说明", "说明跟着状态写")]:
        with pytest.raises(tb.Refused) as e:
            tb.update(tmp_path, bug, machine="pc", status=status, note=note)
        assert any(r.startswith(reason) for r in e.value.reasons)
    with pytest.raises(tb.Refused):
        tb.update(tmp_path, bug, machine="pc")
    assert tb.get(tmp_path, bug)["status"] == tb.RECORDED          # 拒了的一个也没写进去

    t1 = T0 + dt.timedelta(hours=1)
    tb.update(tmp_path, bug, machine="pc", status="unfounded", note="会话判错了", now=t1)
    tb.update(tmp_path, bug, machine="upc", status="recorded", note="他又报了一次", now=t1)
    e = tb.update(tmp_path, bug, machine="pc", status="fixed", summary="以后给你看的字里不会再有内部词",
                  category="内部词")
    assert (e["status"], e["summary"], e["category"]) == ("fixed", "以后给你看的字里不会再有内部词", "内部词")
    assert [(h["status"], h["machine"], h["note"]) for h in e["history"]] == [
        ("recorded", "pc", None), ("unfounded", "pc", "会话判错了"), ("recorded", "upc", "他又报了一次"),
        ("fixed", "pc", None)]
    assert e["history"][1]["at"] == "2026-12-14T04:04:05.678Z"
    assert tb.get(tmp_path, bug) == e


def test_update_unknown_or_malformed_id(tmp_path):
    with pytest.raises(tb.Refused, match="没有这一条"):
        tb.update(tmp_path, "pc-20261214T000000.000Z", machine="pc", status="fixed")
    with pytest.raises(tb.Refused, match="不是毛病编号"):
        tb.update(tmp_path, "../../x", machine="pc", status="fixed")


def test_open_entries_put_his_words_first(tmp_path):
    """没修完的 = 记下还没修的;他说的排前面。"""
    moved = _moved(tmp_path, now=T0)
    moved2 = _moved(tmp_path, now=T0 + dt.timedelta(seconds=1))
    said = _said(tmp_path, now=T0 + dt.timedelta(seconds=2))
    done = _said(tmp_path, now=T0 + dt.timedelta(seconds=3))
    tb.update(tmp_path, done["id"], machine="pc", status="unfounded", note="会话判错了")
    assert [e["id"] for e in tb.open_entries(tb.read(tmp_path).entries)] == [said["id"], moved["id"], moved2["id"]]


# ---------------------------------------------------------------- 短编号

def test_a_short_number_never_changes(tmp_path):
    """一件一个号:两台各自记、互相还看不到时也不撞,同步过来以后还是原来的号;后来又记、改状态、修好、写坏,都不变。号不存进文件。"""
    def note(folder, machine, minute):
        return _said(folder, machine=machine, now=dt.datetime(2026, 12, 14, 3, minute, tzinfo=dt.timezone.utc))
    upc, pc = tmp_path / "upc", tmp_path / "pc"
    first, second = note(upc, "upc", 0), note(upc, "pc", 1)
    shutil.copytree(upc, pc)
    here = [note(upc, "upc", m) for m in (2, 5)]                                          # 各记各的
    there = [note(pc, "pc", m) for m in (3, 4)]
    want = {e["id"]: e["no"] for e in (first, second, *here, *there)}
    assert list(want.values()) == [1, 2, 3, 5, 4, 6]
    for a, b in ((upc, pc), (pc, upc)):
        shutil.copytree(a, b, dirs_exist_ok=True)
    for folder in (upc, pc):
        assert {e["id"]: e["no"] for e in tb.read(folder).entries} == want
        assert {i: tb.get(folder, i)["no"] for i in want} == want
        assert {no: tb.full_id(folder, f"#{no}") for no in want.values()} == {no: i for i, no in want.items()}
    assert tb.update(upc, here[0]["id"], machine="pc", status=tb.FIXED)["no"] == 3
    (tb.bug_dir(upc) / f"{first['id']}.bug").write_text("{半截", encoding="utf-8")
    assert {e["id"]: e["no"] for e in tb.read(upc).entries} == {i: no for i, no in want.items() if no != 1}
    new = note(upc, "laptop", 6)                                                          # 又多一个机器名:前两台的都不动
    assert new["no"] == 30001 and note(upc, "upc", 7)["no"] == 7 and tb.get(upc, there[1]["id"])["no"] == 6
    assert not any('"no"' in f.read_text(encoding="utf-8") for f in tb.bug_dir(upc).iterdir())


def test_his_number_is_understood_by_the_commands(tmp_path, repo, capsys):
    """他说「修 3」「撤 3」,会话在命令里写 3 就认得出是哪件;没有这个号的照实说,什么也不改。"""
    cli, rounds = _cli(), tmp_path / "rounds"
    base = ["--rounds-dir", str(rounds), "--repo", str(repo)]
    a, b = _said(rounds), _said(rounds)
    for said in ("3", "#3"):
        assert cli.main(["show", *base, said]) == 0 and f'"id": "{b["id"]}"' in capsys.readouterr().out
    assert cli.main(["update", *base, "3", "--status", "unfounded", "--note", "记错了"]) == 0
    assert [tb.get(rounds, e["id"])["status"] for e in (a, b)] == [tb.RECORDED, tb.UNFOUNDED]
    capsys.readouterr()
    assert cli.main(["update", *base, "4", "--status", "fixed"]) == 1 and capsys.readouterr().out == "没改：没有 #4 这一件\n"


# ---------------------------------------------------------------- 写坏的文件、两台同时写

def test_broken_files_are_reported_without_hiding_the_rest(tmp_path):
    good = _said(tmp_path)
    d = tb.bug_dir(tmp_path)
    text = (d / f"{good['id']}.bug").read_text(encoding="utf-8")
    (d / "pc-20261214T000000.001Z.bug").write_text(text[: len(text) // 2], encoding="utf-8")     # 写了一半
    bad = json.loads(text) | {"id": "pc-20261214T000000.002Z", "status": "merged"}
    (d / "pc-20261214T000000.002Z.bug").write_text(json.dumps(bad), encoding="utf-8")          # 状态不在可取值里
    newer = json.loads(text) | {"id": "pc-20261214T000000.003Z", "schema": 2}
    (d / "pc-20261214T000000.003Z.bug").write_text(json.dumps(newer), encoding="utf-8")        # 格式比代码新
    (d / f"{good['id']}.sync-conflict-20261214-120000-ABCDEFG.bug").write_text(text, encoding="utf-8")
    (d / f".{good['id']}.bug.123.tmp").write_text("{", encoding="utf-8")                      # 别人写到一半的临时文件
    (d / "fix-run.lock").write_text("123", encoding="utf-8")                                  # 别的文件
    r = tb.read(tmp_path)
    assert [e["id"] for e in r.entries] == [good["id"]]
    assert r.problems == [
        "pc-20261214T000000.001Z.bug：读不出(JSONDecodeError),可能只写了一半",
        "pc-20261214T000000.002Z.bug：状态不在 ('recorded', 'fixed', 'declined', 'unfounded') "
        "里:'merged';status 和 history 最后一条对不上",
        "pc-20261214T000000.003Z.bug：格式版本 2 比这份代码认得的 1 新,先更新代码再读",
        f"{good['id']}.sync-conflict-20261214-120000-ABCDEFG.bug：Syncthing 冲突副本(两台机器同时改了同一条)",
    ]
    with pytest.raises(tb.Refused, match="可能只写了一半"):
        tb.update(tmp_path, "pc-20261214T000000.001Z", machine="pc", status="fixed")


def test_same_moment_never_overwrites(tmp_path):
    a, b = _said(tmp_path), _said(tmp_path)                       # 同一台机器、同一毫秒
    c = _said(tmp_path, machine="upc")                            # 另一台机器、同一毫秒
    assert (a["id"], b["id"], c["id"]) == (
        "pc-20261214T030405.678Z", "pc-20261214T030405.679Z", "upc-20261214T030405.678Z")
    assert len(tb.read(tmp_path).entries) == 3


def _write_many(args) -> list[str]:
    rounds, machine, n = args
    return [tb.record_said(Path(rounds), rnd="r", step="s", quotes=[f"{machine} 第 {i} 条"], machine=machine,
                           now=T0)["id"] for i in range(n)]


def test_two_machines_writing_at_once(tmp_path):
    """两台机器(两个进程)同一时刻各写一串:条条都在、个个读得出、编号不重。"""
    with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as ex:
        ids = [i for part in ex.map(_write_many, [(str(tmp_path), "pc", 25), (str(tmp_path), "upc", 25)])
               for i in part]
    r = tb.read(tmp_path)
    assert r.problems == [] and len(set(ids)) == 50 and sorted(ids) == [e["id"] for e in r.entries]
    assert not [n for n in _files(tmp_path) if n.startswith(".")]


# ---------------------------------------------------------------- 生效:按分支上的提交认

def _git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_EDITOR": "true"}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env=env).stdout.strip()


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "main"
    r.mkdir()
    _git(r, "init", "-q", "-b", "work")
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _git(r, "config", k, v)
    (r / "a.txt").write_text("0\n", encoding="utf-8")
    _git(r, "add", "a.txt")
    _git(r, "commit", "-q", "-m", "init")
    return r


def _fix(repo: Path, bug_id: str, name: str, subject: str | None = None) -> str:
    (repo / name).write_text(bug_id + "\n", encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", subject or f"修 {name}", "-m", tb.trailer_line(bug_id))
    return _git(repo, "rev-parse", "HEAD")


def test_effective_follows_commits_on_the_branch(repo):
    a, b = "pc-20261214T030405.678Z", "upc-20261214T030405.678Z"   # pc-… 是 upc-… 的子串
    _git(repo, "checkout", "-q", "-b", "fixes")
    fa = _fix(repo, a, "fa.txt")
    _fix(repo, b, "fb.txt")
    _git(repo, "checkout", "-q", "work")
    assert tb.effective_ids(repo) == set()                       # 修在别的分支上,工作分支上没生效
    assert tb.effective_ids(repo, "fixes") == {a, b}
    _git(repo, "cherry-pick", fa)                                 # 只挑一条合进来
    picked = _git(repo, "rev-parse", "HEAD")
    assert tb.effective_ids(repo) == {a}
    _git(repo, "revert", "--no-edit", picked)                     # 撤回
    assert tb.effective_ids(repo) == set()
    _git(repo, "revert", "--no-edit", "HEAD")                     # 撤回又撤回
    assert tb.effective_ids(repo) == {a}
    _git(repo, "merge", "-q", "--no-ff", "-m", "合进修的分支", "fixes")
    assert tb.effective_ids(repo) == {a, b}
    assert tb.checked_out_branch(repo) == "work"


def test_revert_message_quoting_the_id_does_not_count(repo):
    """编号写在标题里时,git revert 的默认说明会带上原标题;撤回的提交照样不算修。"""
    bug = "pc-20261214T030405.678Z"
    _fix(repo, bug, "f.txt", subject=tb.trailer_line(bug))
    _git(repo, "revert", "--no-edit", "HEAD")
    assert tb.trailer_line(bug) in _git(repo, "log", "-1", "--format=%B")
    assert tb.effective_ids(repo) == set()


def test_trailer_round_trip():
    bug = "pc-20261214T030405.678Z"
    assert tb.ids_in_message(f"修内部词\n\n说明\n{tb.trailer_line(bug)}\n") == [bug]
    assert tb.ids_in_message(f"x {tb.trailer_line(bug)}") == []          # 要整行
    with pytest.raises(ValueError):
        tb.trailer_line("pc-1")


# ---------------------------------------------------------------- 另开窗口修用的字段

def test_window_fields_are_optional_and_survive_a_read(tmp_path):
    """session、held、aside 记的时候带上,window、raised 后来写上、能去掉;没带的不写,旧条目(带 files、没有新字段)照旧读得出。"""
    plain = _said(tmp_path)
    assert not {"session", "held", "aside", "window", "raised"} & set(plain)
    tb.put(tmp_path, [plain["id"]], files=["path2_web_ui/src/a.ts"], raised="2026-12-14T05:00:00.000Z")
    e = _said(tmp_path, session="s-1", held="CBUS 那条要拨到 01-31", aside=True)
    assert e["aside"]
    owner = {"session": "s-2", "machine": "pc", "at": "2026-12-14T04:00:00.000Z", "waits": tb.LOOK}
    tb.put(tmp_path, [e["id"]], window=owner, aside=None)
    got = tb.get(tmp_path, e["id"])
    assert (got["session"], got["held"], got["window"]) == ("s-1", "CBUS 那条要拨到 01-31", owner) and "aside" not in got
    got = tb.put_aside(tmp_path, e["id"])                      # 他说先不修:还归那个窗口,不再算在等他看
    assert got["window"] == {k: v for k, v in owner.items() if k != "waits"} and got["aside"] and got["history"] == e["history"]
    tb.put(tmp_path, [e["id"]], window=None)
    assert "window" not in tb.get(tmp_path, e["id"]) and len(tb.read(tmp_path).entries) == 2


def test_held_is_closed_with_what_he_wanted_kept(tmp_path):
    """他放下的事弄好了:held 去掉、状态不变,要的是什么留在 history 里;没放下的事说弄好了要拒。"""
    e = _said(tmp_path, held="CBUS 那条要拨到 01-31")
    got = tb.update(tmp_path, e["id"], machine="pc", held_done="弄好了")
    assert "held" not in got and got["status"] == tb.RECORDED and got["history"][-1]["note"].endswith("CBUS 那条要拨到 01-31")
    with pytest.raises(tb.Refused, match="没记着他放下的事"):
        tb.update(tmp_path, e["id"], machine="pc", held_done="弄好了")


@pytest.mark.parametrize("field, value", [("session", ""), ("held", 3), ("aside", True), ("window", {"session": "s"}), (
    "window", {"session": "s", "machine": "pc", "at": "x", "waits": "别的"}), ("created", "昨天"), ("tickets", ".scratch/x-implementation"), ("to_desk", {"at": "x"})])
def test_malformed_fields_are_unreadable(tmp_path, field, value):
    e = _said(tmp_path)
    tb.put(tmp_path, [e["id"]], **{field: value})
    assert field in tb.read(tmp_path).problems[0]


# ---------------------------------------------------------------- 命令行与主目录

def _cli():
    spec = importlib.util.spec_from_file_location("_ars_tool_bug", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_round_trip(tmp_path, repo, capsys):
    cli = _cli()
    base = ["--rounds-dir", str(tmp_path / "rounds"), "--repo", str(repo)]
    assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", "deny / add 是啥意思", "--fix"]) == 0
    out = capsys.readouterr().out
    bug = out.split("记下：")[1].split()[0]
    assert "\n📝 **记下了，已经交给「维修窗口」**：「deny / add 是啥意思」。你接着标，" in out and "试跑：不交给维修窗口" in out
    assert cli.main(["update", *base, bug, "--status", "fixed"]) == 0
    assert capsys.readouterr().out == f"改好：{bug} 「deny / add 是啥意思」，状态 fixed\n"
    assert cli.main(["list", *base, "--open"]) == 0
    assert capsys.readouterr().out.startswith("没修的 0 条\n14 天内修好的 1 条")
    assert cli.main(["list", *base, "--open", "--status", "recorded"]) == 0      # 原来的筛法照旧
    assert capsys.readouterr().out == "0 条(没修完的)\n"
    assert cli.main(["list", *base, "--status", "fixed"]) == 0
    assert bug in capsys.readouterr().out
    _fix(repo, bug, "f.txt")
    assert cli.main(["show", *base, bug]) == 0
    assert capsys.readouterr().out.endswith(f"\n生效：{bug}(分支 work)\n")
    assert cli.main(["show", *base, bug, "--branch", "HEAD~1"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out[: out.rindex("}") + 1])["id"] == bug and out.endswith(f"没生效：{bug}(分支 HEAD~1)\n")
    assert cli.main(["show", *base, "pc-20261214T000000.000Z"]) == 1
    assert capsys.readouterr().out.startswith("读不出：没有这一条")


def test_cli_said_hands_it_over_and_prints_the_line_for_him(tmp_path, repo, capsys, monkeypatch):
    """他已经说了要修的(--fix):先存、再交、最后打印 📝 那一行(写记的哪件事,不带编号);没交成的照实写、带上要他做的。照打印的命令撤了、说了
    先不修,就不再算断了。"""
    cli, rounds = _cli(), tb.rounds_dir_of(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-1")
    base = ["--rounds-dir", str(rounds), "--repo", str(repo)]
    handed, sent = [], fix_launch.Sent(["用 SendMessage 发给 X"])

    def deliver(rounds, main, machine, ids=(), **kw):
        handed.append([(tb.get(rounds, i)["summary"], main) for i in ids])
        return sent
    monkeypatch.setattr(fix_launch, "deliver", deliver)
    monkeypatch.setattr(fix_launch.F, "agents", dict)                              # 客服没开着
    assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", "为题号增加点击复制", "--summary",
                     "题号想点一下就复制。", "--context", "他在看 questions 页；题号旁没写能点", "--held", "CBUS 拨到 01-31", "--fix"]) == 0
    out = capsys.readouterr().out
    assert handed == [[("题号想点一下就复制。", repo)]]                       # 交的时候已经存好了
    assert next(x for x in out.splitlines() if x.startswith("📝")) == (
        "📝 **记下了，已经交给「维修窗口」**：题号想点一下就复制。你接着标，改好了弹桌面提醒，请你去那边看图，你回「好」才换上。记错了说一声。")
    assert "\n用 SendMessage 发给 X\n" in out and "修」" not in out.replace("「维修窗口」", "") and "「不算」" not in out
    bug = out.split("记下：")[1].split()[0]
    e = tb.get(rounds, bug)
    assert e["context"] == "他在看 questions 页；题号旁没写能点" and "questions 页" not in out    # 给修的人,不给他看
    assert (e["session"], e["held"]) == ("s-1", "CBUS 拨到 01-31") and "files" not in e
    assert cli.main(["update", *base, bug, "--context", "查到：题号没绑点击"]) == 0
    assert tb.get(rounds, bug)["context"] == "他在看 questions 页；题号旁没写能点\n\n查到：题号没绑点击"
    capsys.readouterr()
    assert cli.main(["update", *base, bug, "--held-done"]) == 0
    assert "弄好了:CBUS 拨到 01-31" in capsys.readouterr().out and "held" not in tb.get(rounds, bug)
    assert f"update {bug} --aside。--note \"<等什么>\" 只在他说了要等什么时加：" in out and cli.main(["update", *base, bug, "--aside"]) == 0
    assert "aside" in tb.get(rounds, bug) and f"window.py open {bug}\n" in capsys.readouterr().out
    assert f"update {bug} --status unfounded --note" in out
    assert cli.main(["update", *base, bug, "--status", "unfounded", "--note", "记错了"]) == 0
    assert tb.open_entries([tb.get(rounds, bug)]) == []
    sent.manual = "请你另开一个终端，粘贴这一行：`…`"
    assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", "拨不到", "--session", "s-2", "--fix"]) == 0
    out = capsys.readouterr().out
    assert "📝 **记下了，但窗口没弹出来**：「拨不到」。请你另开一个终端，粘贴这一行：`…`\n" in out
    assert tb.get(rounds, out.split("记下：")[1].split()[0])["session"] == "s-2"
    capsys.readouterr()
    assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", " ", "--fix"]) == 1        # 没存成:没有那一行
    assert "📝" not in capsys.readouterr().out and len(handed) == 2


def test_cli_said_asks_him_first_and_keeps_it_until_he_says_fix(tmp_path, repo, capsys, monkeypatch):
    """客服里他没说要修的:存成攒着的、不交,打印三选一;攒着几件时,选「现在修」是连同它们一次交;不回就一直攒着。撤销的、他说不急的不算攒着。"""
    cli, rounds = _cli(), tb.rounds_dir_of(repo)
    fix_window.register(repo, "s-desk", "测试", kind=tb.DESK)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-desk")
    base = ["--rounds-dir", str(rounds), "--repo", str(repo)]
    monkeypatch.setattr(fix_launch, "deliver", lambda *a, **kw: pytest.fail("他没说修,不该交过去"))

    def say(what) -> tuple[str, str]:
        assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", what, "--summary", what]) == 0
        out = capsys.readouterr().out
        return out, out.split("记下：")[1].split()[0]
    out, a = say("拨不到 1-31")
    assert ("\n📝 **记下了，还没修**：拨不到 1-31\n1. **现在修（一般选这个）**：交给维修窗口去改，你接着标。改好了请你看图，你回「好」后，马上换上\n"
            "2. **先攒着**：同一处还有话没说完，或还没想清楚要改成什么样时选它；等你说「一起修」才修（不回就是攒着）\n"
            f"3. **撤销**：不记了\n他选 1、说修：{fix_window.OPEN} {a}\n") in out
    assert f"他选 3、说记错了（记了几件、没说哪件的，问一句）：uv run python {cli.SELF} update {a} --status unfounded --note" in out
    out, b = say("拨日期没有 undo")
    assert "\n1. **现在修（一般选这个），攒着的 1 件也一起**（「拨不到 1-31」）：交给维修窗口去改，你接着标；只修这件，回「只修这件」。改好了请你看图，你回「好」后，马上换上\n" in out and f"{fix_window.OPEN} {a} {b}（他只要其中几件的，只写那几件）\n" in out
    assert all(e["aside"] for e in tb.read(rounds).entries)

    def piled() -> list[str]:
        return [e["id"] for e in fix_window.piled(fix_window.look(rounds, lambda: repo, "pc", {}))]
    assert piled() == [a, b]
    assert cli.main(["update", *base, a, "--status", "recorded"]) == 0
    tb.put(rounds, [a], aside=None, window={"session": "w", "machine": "pc", "at": tb._iso(tb._now(None))})
    assert piled() == [b]
    monkeypatch.setattr(fix_window, "agents", lambda: {})
    assert cli.main(["update", *base, a, "--aside"]) == 0                                 # 说了修又改口先攒着:回到攒着的里
    assert piled() == [a, b]
    assert cli.main(["list", *base, "--open"]) == 0
    listed = capsys.readouterr().out
    assert f"\n攒着的，他说修、一起修：{fix_window.OPEN} {a} {b}（" in listed and "「拨不到 1-31」（攒着：" in listed
    assert cli.main(["update", *base, b, "--aside", "--note", "你说过不急"]) == 0
    assert cli.main(["update", *base, a, "--status", "unfounded", "--note", "说错了"]) == 0
    assert piled() == []
    capsys.readouterr()
    assert "也一起" not in say("另一处")[0]
    monkeypatch.setattr(fix_window, "look", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("查不成")))
    out, c = say("又一处")                                                                 # 已经存下了,查不出攒着几件也不报成没记
    assert "没记" not in out and "**记下了，还没修**：又一处\n1. **现在修（一般选这个）**：交给维修窗口去改，你接着标\n" in out and tb.get(rounds, c)


def test_cli_said_in_the_window_itself_and_stopping_it(tmp_path, repo, capsys, monkeypatch):
    """在维修窗口里记的直接归它、不开窗;撤掉、放下的那件在活着的窗口手上时,打印叫它停手的话(窗口自己撤的,提醒它退掉提交);
    拆成票、调度窗口正在做的,请他去那边停。"""
    cli, rounds = _cli(), tb.rounds_dir_of(repo)
    base = ["--rounds-dir", str(rounds), "--repo", str(repo)]
    machine = machine_name(load_config())
    monkeypatch.setattr(fix_launch, "deliver", lambda *a, **kw: pytest.fail("在窗口里说的不用再交"))
    monkeypatch.setattr(fix_window, "agents", lambda: {"s-fix": [{"pid": 7, "status": "busy"}]})
    first, second = _said(rounds, summary="手上的"), _said(rounds, summary="另一件")
    for x in (first, second):
        tb.put(rounds, [x["id"]], window={"session": "s-fix", "machine": machine, "at": "2026-12-19T00:00:00.000Z"})
    fix_window.register(repo, "s-fix", "测试")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-fix")
    assert cli.main(["said", *base, "--round", "r", "--step", "s", "--quote", "顺手也改了"]) == 0
    out = capsys.readouterr().out
    assert "归这个窗口了" in out and tb.get(rounds, out.split("记下：")[1].split()[0])["window"]["session"] == "s-fix"
    assert cli.main(["update", *base, first["id"], "--aside", "--note", "单独谈", "--context", "三种改法"]) == 0
    out = capsys.readouterr().out
    assert "它在你手上：停手。已经提交的，每个提交逐个 `git revert`" in out and "SendMessage" not in out
    e = tb.get(rounds, first["id"])
    assert e["context"].endswith("三种改法") and fix_window.aside_why(e) == "单独谈"          # 写在一条命令里,查到的也存下了
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-1")
    for more in (["--aside"], ["--status", "unfounded", "--note", "说错了"]):
        assert cli.main(["update", *base, second["id"], *more]) == 0
        out = capsys.readouterr().out
        assert "cc-socks/7.sock" in out and f"这件停手：{second['id']} 另一件" in out
    big = _said(rounds, summary="大件")
    tb.put(rounds, [big["id"]], tickets={"dir": ".scratch/x-implementation", "machine": machine})
    for doing, told in ((None, False), (".scratch/别的-implementation", False), (".scratch/x-implementation", True)):
        monkeypatch.setattr(fix_window, "dispatching", lambda main, running=None, doing=doing: doing)
        assert cli.main(["update", *base, big["id"], "--aside", "--note", "在走\n wayfinder"]) == 0
        assert fix_window.aside_why(tb.get(rounds, big["id"])) == "在走 wayfinder"
        assert ("请到那边说「暂停」" in capsys.readouterr().out) == told


def test_cli_writes_the_main_checkout_from_a_linked_worktree(repo, tmp_path):
    """从链接 worktree 里调用:写进主目录轮次目录的那一份,worktree 自己的 outputs/ 下什么也没有;
    认生效看的是主目录检出的分支。命令是临时仓库里入了库的那份副本,不是本仓库的。"""
    rel = SCRIPT.relative_to(REPO)
    (repo / rel).parent.mkdir(parents=True)
    shutil.copy(SCRIPT, repo / rel)
    _git(repo, "add", str(rel))
    _git(repo, "commit", "-q", "-m", "命令")
    wt = tmp_path / "main-ticket"
    _git(repo, "worktree", "add", "-q", str(wt), "-b", "impl/x")

    def run(*args):
        return subprocess.run([sys.executable, str(wt / rel), *args], cwd=wt, capture_output=True, text=True)
    p = run("said", "--round", "r", "--step", "s", "--quote", "这里不对", "--fix")
    assert p.returncode == 0, p.stdout + p.stderr
    bug = p.stdout.split("记下：")[1].split()[0]
    assert _files(tb.rounds_dir_of(repo)) == [f"{bug}.bug"]
    assert "记下了，但窗口没弹出来" in p.stdout                     # 主目录的那一份会真去开窗:测试里指到 /bin/false(conftest)
    assert not (wt / "outputs").exists()
    _fix(repo, bug, "f.txt")                                       # 主目录检出的 work 上有修它的提交
    p = run("show", bug)
    assert p.stdout.endswith(f"\n生效：{bug}(分支 work)\n"), p.stdout + p.stderr


def test_main_checkout_from_worktree_and_outside_a_repo(repo, tmp_path):
    wt = tmp_path / "wt"
    _git(repo, "worktree", "add", "-q", str(wt), "-b", "other")
    assert tb.main_checkout(wt) == repo.resolve() == tb.main_checkout(repo / ".")
    outside = tmp_path / "plain"
    outside.mkdir()
    with pytest.raises(tb.NotInRepo):
        tb.main_checkout(outside)


def test_read_commands_do_not_create_the_directory(tmp_path, capsys):
    cli = _cli()
    assert tb.read(tmp_path).entries == []
    assert cli.main(["list", "--rounds-dir", str(tmp_path)]) == 0
    assert not tb.bug_dir(tmp_path).exists()


# ---------------------------------------------------------------- 读各轮的代码跳过毛病记录目录

def _round_state():
    path = SCRIPT.with_name("round_state.py")
    spec = importlib.util.spec_from_file_location("_ars_round_state", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_round_scans_do_not_take_the_bug_record_for_a_renamed_pattern(env):
    """轮次目录里有了毛病记录:总览不把它当成「改过名的 pattern」列出来;开头判断找改名前的各轮时也不进去
    (哪怕里面混进一个像没走完的 round 文件)。"""
    _save(env, {"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "横盘后放量突破"}})
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": []}})
    rounds = env.round("x").parent
    reg = SimpleNamespace(ids=lambda: ["bo_only"], get={"bo_only": bo_only}.get, errors=lambda: {})

    def scans():
        op = rc.opening(None, cfg=env.cfg, registry=reg, rounds_dir=rounds, disk={}, today="2026-11-18")
        return op.conclusion, _round_state().overview(env.cfg, "path2_apps", rounds, reg)
    before = scans()
    assert before[0].startswith("问用户：上一次那一轮我有没有交还给你")
    _said(rounds)
    stray = {"format": "path2_web.revision_round/1", "pattern": "x", "app_id": "bo_only", "snapshot": {"seen": {}}}
    (tb.bug_dir(rounds) / "2026-11-16-1.json").write_text(json.dumps(stray), encoding="utf-8")
    assert scans() == before
    assert tb.DIR_NAME not in before[1]


def test_overview_skips_dot_directories(env):
    """轮次目录里同步软件的目录(.stfolder)不是哪个改过名的 pattern,总览不提它;真像旧名字的目录照旧提。"""
    _save(env, {"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "横盘后放量突破"}})
    rounds = env.round("x").parent
    (rounds / ".stfolder").mkdir(parents=True)
    (rounds / "旧名").mkdir()
    reg = SimpleNamespace(ids=lambda: ["bo_only"], get={"bo_only": bo_only}.get, errors=lambda: {})
    text = _round_state().overview(env.cfg, "path2_apps", rounds, reg)
    assert ".stfolder" not in text and "各轮目录里有 旧名" in text


def test_a_not_moved_record_may_carry_deferral(tmp_path):
    """挪出去的来源里没挪的那条可以带 deferral(改成问他一题,票 16);挪出去的那条不能带;读回时字段形状照核。"""
    e = _moved(tmp_path, moved=False, deferral=True)
    assert (e["moved_out"], e["deferral"]) == (False, True)
    assert "deferral" not in _moved(tmp_path, moved=False, place="f-pc-2")
    with pytest.raises(tb.Refused, match="deferral"):
        _moved(tmp_path, deferral=True, place="f-pc-3")
    assert tb.read(tmp_path).problems == []
    bad = tb.bug_dir(tmp_path) / f"{e['id']}{tb.SUFFIX}"
    bad.write_text(bad.read_text(encoding="utf-8").replace('"deferral": true', '"deferral": false'), encoding="utf-8")
    assert any("deferral" in x for x in tb.read(tmp_path).problems)
