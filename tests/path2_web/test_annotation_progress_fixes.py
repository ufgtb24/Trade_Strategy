"""页头修工具的两个数(GET /progress 顶层的 fixes、fix_items、fixes_problems)与前端换过没有(page_changed)。

算法在 path2_web/annotation/fix_window.py 的 page_items;这里经页面后端读:轮次目录、认修好没有的仓库都是临时的。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess

import pytest
from fastapi.testclient import TestClient

import path2_web.api as api
from path2_web.annotation import fix_window
from path2_web.annotation import tool_bugs as tb
from path2_web.app import create_app
from tests.path2_web.conftest import data_cfg

UNJUDGED = "「还没评的日子」是啥意思？前面并没有说明"
T0 = dt.datetime(2026, 12, 14, 3, 4, 5, tzinfo=dt.timezone.utc)
NONE = {"fixing": 0, "waiting": 0}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """当主目录的临时仓库。"""
    r = tmp_path / "main"
    r.mkdir()
    _git(r, "init", "-q", "-b", "work")
    _git(r, "commit", "-q", "--allow-empty", "-m", "init")
    monkeypatch.setattr(api, "_main_checkout", lambda: r)
    return r


@pytest.fixture
def rounds(tmp_path):
    d = tmp_path / "rounds"
    d.mkdir()
    return d


@pytest.fixture
def client(repo, rounds, tmp_path):
    (tmp_path / "annotations").mkdir()
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(tmp_path / "annotations"), "machine": "pc", "rounds_dir": str(rounds)}
    return TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args], check=True,
                   capture_output=True)


def _said(rounds, quote="这里不对", waits=None, **kw) -> str:
    bug = tb.record_said(rounds, rnd="p/2026-12-11-1", step="两轮之间", quotes=[quote], machine="pc", **kw)["id"]
    if waits:
        tb.put(rounds, [bug], window={"session": "s-fix", "machine": "upc", "at": "2026-12-14T03:00:00.000Z", "waits": waits})
    return bug


def _fixes(client) -> dict:
    """两个数;顺带认清单与数同数。"""
    body = client.get("/progress").json()
    assert {k: len(v) for k, v in body["fix_items"].items()} == body["fixes"]
    return body["fixes"]


def test_each_one_is_counted_in_one_place(client, rounds, repo):
    """fixing:记下、还没修好的,先不修的也算;waiting:等他看图、等他定的,哪台的窗口都算,不再算进 fixing;他点过头的算回去。
    修好的(状态标了,或带编号的提交合进来了)、不是毛病的都不计。"""
    assert _fixes(client) == NONE
    _said(rounds)
    _said(rounds, aside=True)
    _said(rounds, waits=tb.OK)
    assert _fixes(client) == {"fixing": 3, "waiting": 0}
    _said(rounds, waits=tb.LOOK)
    merged = _said(rounds, waits=tb.ANSWER)
    assert _fixes(client) == {"fixing": 3, "waiting": 2}
    tb.update(rounds, _said(rounds, waits=tb.LOOK), machine="pc", status=tb.FIXED)
    tb.update(rounds, _said(rounds), machine="pc", status=tb.UNFOUNDED, note="说错了")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(merged))
    assert _fixes(client) == {"fixing": 3, "waiting": 1}


def test_which_ones_they_are(client, rounds):
    """还在修的写它说的事——他说的、从对话里找出来的(旧条目)是原话照字面(原话里的编号也不动),挪出来的是为什么挪,数出来的是脚本写的说明;他说的
    排在前面;cost 去掉记录编号(题号留着,页面上有)。在等他的写记的哪件事那一句、原话放 quote,没写那句时直接写它说的事,带上在等
    什么。先不修的带个标记:没有人在改,页面要写明他说要修才修。毛病编号、对话记录的位置不给页面。"""
    kw = {"rnd": "p/2026-12-11-1", "step": "出题中", "machine": "pc"}
    spotted = tb.record_said(rounds, quotes=[UNJUDGED], now=T0, cost=(
        "又出现一次（先前记在 pc-20261214T030405.678Z；这次更早）：多问一句反馈 f-pc-92 的事"), **kw)["id"]
    tb.put(rounds, [spotted], source=tb.SPOTTED,
           quotes=[{"kind": "words", "text": UNJUDGED, "locations": [{"transcript": "/x/a.jsonl", "line": 5}]}])
    counted = tb.record_counted(rounds, place="k", text="没答的题连着两轮涨", now=T0 + dt.timedelta(minutes=1), **kw)["id"]
    moved = tb.record_moved_out(rounds, place="q-pc-3", reason="题 q-pc-3 的检查判错", errors=["x"], now=T0 + dt.timedelta(minutes=2),
                                **kw)["id"]
    said = _said(rounds, "反馈 f-pc-92 那处不对\n怎么回事")
    look = _said(rounds, "拨不到 1-31", waits=tb.LOOK, summary="日期拨不到某一天")
    answer = _said(rounds, "两种都行？", waits=tb.ANSWER)
    aside = _said(rounds, "能不能拖着拨日期？", aside=True)
    r = client.get("/progress")
    assert r.json()["fix_items"] == {
        "fixing": [
            {"source": "said", "text": "反馈 f-pc-92 那处不对\n怎么回事", "quote": None, "cost": None},
            {"source": "said", "text": "能不能拖着拨日期？", "quote": None, "cost": None, "aside": True},
            {"source": "spotted", "text": UNJUDGED, "quote": None,
             "cost": "又出现一次（先前记在另一条；这次更早）：多问一句反馈的事"},
            {"source": "counted", "text": "没答的题连着两轮涨", "quote": None, "cost": None},
            {"source": "moved_out", "text": "题 q-pc-3 的检查判错", "quote": None, "cost": None}],
        "waiting": [
            {"source": "said", "text": "日期拨不到某一天", "quote": "拨不到 1-31", "cost": None, "waits": "look", "window": "维修窗口"},
            {"source": "said", "text": "两种都行？", "quote": None, "cost": None, "waits": "answer", "window": "维修窗口"}]}
    assert not any(b in r.text for b in (spotted, counted, moved, said, look, answer, aside)) and "jsonl" not in r.text


def test_a_big_one_that_stopped_is_marked(client, rounds, repo, monkeypatch):
    """拆成票的大件算在 fixing 里;停着的(没有调度窗口在做它)带个标记,在做的不带;票都做完了就不计。"""
    e, folder = _said(rounds, "答题页认不出改过的反馈"), ".scratch/x-implementation"
    tb.put(rounds, [e], tickets={"dir": folder, "machine": "pc"})
    ticket = repo / folder / "issues/01-x.md"
    ticket.parent.mkdir(parents=True)
    ticket.write_text("# 01: x\n\nStatus: ready-for-agent\nProgress: in-progress\n", encoding="utf-8")
    for doing, paused in ((None, {"paused": True}), (".scratch/别的-implementation", {"paused": True}), (folder, {}), ("", {})):
        monkeypatch.setattr(fix_window, "dispatching", lambda main, running, doing=doing: doing)
        assert _fixes(client) == {"fixing": 1, "waiting": 0}
        assert client.get("/progress").json()["fix_items"]["fixing"] == [
            {"source": "said", "text": "答题页认不出改过的反馈", "quote": None, "cost": None, **paused}]
    ticket.write_text("Status: ready-for-agent\nProgress: done\n", encoding="utf-8")
    assert _fixes(client) == NONE


def test_unreadable_records_are_reported_not_counted(client, rounds):
    """读不出的毛病记录(写坏的、冲突副本)不计数,原因进 fixes_problems 与悬停两版。"""
    good = tb.bug_dir(rounds) / f"{_said(rounds)}.bug"
    (good.parent / "pc-20261214T000000.000Z.bug").write_text("{半截", encoding="utf-8")
    (good.parent / f"{good.stem}.sync-conflict-20261214-1-ABC.bug").write_bytes(good.read_bytes())
    body = client.get("/progress").json()
    assert body["fixes"] == {"fixing": 1, "waiting": 0}
    assert len(body["fixes_problems"]) == 2 and any("冲突副本" in p for p in body["fixes_problems"])
    assert body["fixes_problems"] == [p["zh"] for p in body["fixes_problems_bi"]]
    assert all(p["en"].startswith(p["zh"].split("：", 1)[0] + ": ") for p in body["fixes_problems_bi"])


def test_the_steps_survive_when_the_main_checkout_cannot_be_found(client, rounds, monkeypatch):
    """认不出主目录(git 出错同理):两个数当作 0、原因进 fixes_problems(两版),各 pattern 的步照常。"""
    (rounds / "p").mkdir()
    (rounds / "p" / "2026-12-19-1.json").write_text(json.dumps({"pattern": "p"}), encoding="utf-8")
    _said(rounds)

    def no_repo():
        raise tb.NotInRepo("不在 git 仓库里")
    monkeypatch.setattr(api, "_main_checkout", no_repo)
    body = client.get("/progress").json()
    assert body["fixes"] == NONE and body["fix_items"] == {"fixing": [], "waiting": []} and body["patterns"]["p"]["step"] == 2
    assert body["fixes_problems_bi"] == [{"en": "fixes: cannot be counted, shown as 0: 不在 git 仓库里",
                                          "zh": "fixes：数不出，当作 0：不在 git 仓库里"}]


def test_it_only_reads(client, rounds, repo):
    """读一次之后,轮次目录与仓库一个文件也没变。"""
    _said(rounds, waits=tb.LOOK)

    def snapshot():
        return {p: p.read_bytes() for d in (rounds, repo) for p in sorted(d.rglob("*")) if p.is_file()}
    before = snapshot()
    assert _fixes(client) == {"fixing": 0, "waiting": 1} and snapshot() == before


def test_when_the_page_files_last_changed(client, tmp_path, monkeypatch):
    """page_changed:前端源文件最新的修改时刻,页面拿它认载入以后换过新的;只删了一个文件也认得出;没有前端目录为 null。"""
    monkeypatch.setattr(api, "__file__", str(tmp_path / "repo/path2_web/api.py"))

    def now():
        return client.get("/progress").json()["page_changed"]
    assert now() is None
    src = tmp_path / "repo/path2_web_ui/src"
    (src / "stores").mkdir(parents=True)
    for f, at in ((src / "stores/a.ts", 2000.5), (src / "stores/b.ts", 1000)):
        f.write_text("x", encoding="utf-8")
        os.utime(f, (at, at))
    for d in (src / "stores", src):
        os.utime(d, (1500, 1500))
    assert now() == 2000.5
    (src / "stores/b.ts").unlink()
    assert now() > 2000.5
