"""修好的工具修改的合并与撤回(path2_web/annotation/tool_fixes.py)与它的命令行外壳(skill 脚本 tool_fixes.py)。

全部在临时目录上跑:临时 git 仓库当主目录(工作分支 work、修的分支 annotation-tool-fixes),轮次目录、标注目录是
tmp_path 下的临时目录;绝不在真主目录或调度分支上合、撤任何东西(autouse 守卫:进程内谁问到真主目录就当场失败)。
找毛病代理记的条目用 test_annotation_verbatim.py 的同一份对话记录节选夹具。
页头的两个数(GET /progress 顶层 fixes)也在这里测:页面后端找主目录的那一步换成临时仓库,与开轮说明在同一份记录上比。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from path2_web.annotation import internal_words
from path2_web.annotation import questions as Q
from path2_web.annotation import round_step as rs
from path2_web.annotation import store
from path2_web.annotation import tool_bugs as tb
from path2_web.annotation import tool_fixes as tf

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude" / "skills" / "annotation-round" / "scripts" / "tool_fixes.py"
TRANSCRIPT = Path(__file__).parent / "fixtures" / "transcript_excerpt.jsonl"
UNJUDGED = "「还没评的日子」是啥意思？前面并没有说明"
T0 = dt.datetime(2026, 12, 14, 3, 4, 5, 678000, tzinfo=dt.timezone.utc)
P = "new_step"
OK_WORDS = (P,)
_ID_RE = re.compile(r"(?:pc|upc)-\d{8}T\d{6}\.\d{3}Z")


@pytest.fixture(autouse=True)
def _never_the_real_main(monkeypatch):
    """进程内找主目录时,找到的若是本仓库的主目录就失败:合、撤只许落在临时仓库上。"""
    real = tb.main_checkout

    def guarded(start):
        main = real(start)
        assert main != real(REPO), f"测试找到了真主目录 {main}"
        return main
    monkeypatch.setattr(tb, "main_checkout", guarded)


@pytest.fixture(autouse=True)
def _runtime_dir_in_tmp(tmp_path, monkeypatch):
    """运行时目录换成临时目录:命令行 brief 先跑修的运行的补比(fix_run.settle),它在本机运行时目录里开锁文件,
    不换就每跑一次在真的 /run/user/<uid> 下留几个空文件。子进程照环境变量继承。"""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(run_dir))


# ---------------------------------------------------------------- 夹具

def _git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_EDITOR": "true"}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env=env).stdout.strip()


def _commit(repo: Path, files: dict, subject: str, bug: str | None = None) -> str:
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
        _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", subject, *(["-m", tb.trailer_line(bug)] if bug else []))
    return _git(repo, "rev-parse", "HEAD")


def _t(minutes: int) -> dt.datetime:
    return T0 + dt.timedelta(minutes=minutes)


class World:
    """一个临时主目录:工作分支 work 上有 skill.md(skill 文字)与 app.py(一轮的产物);修的分支上每条毛病一个提交,
    中间把工作分支合进来过一次(修的模块交出去之前合最新改动重验)。"""

    def __init__(self, tmp_path: Path):
        self.repo = tmp_path / "main"
        self.repo.mkdir()
        self.rounds = tmp_path / "rounds"
        self.rounds.mkdir()
        _git(self.repo, "init", "-q", "-b", "work")
        for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
            _git(self.repo, "config", k, v)
        _commit(self.repo, {"skill.md": "第一行\n第二行\n第三行\n", "app.py": "x = 1\n"}, "init")
        self.bugs: dict[str, dict] = {}
        self.n = 0

    def bug(self, source: str = tb.SAID, **kw) -> str:
        """记一条毛病(编号随次序递增,好排先后)。"""
        self.n += 1
        now = _t(self.n)
        if source == tb.SAID:
            e = tb.record_said(self.rounds, rnd="new_step/2026-12-11-1", step="两轮之间",
                               quotes=[kw.get("quote", f"这里不对 {self.n}")], machine="pc", now=now)
        elif source == tb.MOVED_OUT:
            e = tb.record_moved_out(self.rounds, rnd="new_step/2026-12-11-1", step="出题中", place=f"q-pc-{self.n}",
                                    reason="检查判错", errors=["判成毛病还在"], machine="pc", now=now,
                                    moved=kw.get("moved", True), deferral=kw.get("deferral", False))
        elif source == tb.COUNTED:
            e = tb.record_counted(self.rounds, rnd="new_step/2026-12-11-1", step="开轮", place=f"计数 {self.n}",
                                  text="没答的题连着两轮涨", machine="pc", now=now)
        else:
            e = tb.record_spotted(self.rounds, rnd="new_step/2026-12-11-1", step="答题", transcripts=[TRANSCRIPT],
                                  quotes=[UNJUDGED], cost="多懂一个词", machine="pc", now=now)
        self.bugs[e["id"]] = e
        return e["id"]

    def mark(self, bug: str, status: str, summary: str | None = None, tier: str | None = None,
             note: str | None = None) -> None:
        tb.update(self.rounds, bug, machine="pc", status=status, summary=summary, tier=tier, note=note,
                  now=_t(100 + self.n))

    def fix(self, bug: str, files: dict, subject: str = "修一处") -> str:
        """在修的分支上为 bug 提交一次(没有这个分支就从 work 切出)。"""
        cur = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD")
        if _git(self.repo, "branch", "--list", tf.FIX_BRANCH):
            _git(self.repo, "checkout", "-q", tf.FIX_BRANCH)
        else:
            _git(self.repo, "checkout", "-q", "-b", tf.FIX_BRANCH)
        sha = _commit(self.repo, files, subject, bug)
        _git(self.repo, "checkout", "-q", cur)
        return sha

    def fixed(self, source: str = tb.SAID, files: dict | None = None, summary: str | None = "修好了一处",
              tier: str = "direct") -> str:
        b = self.bug(source)
        self.fix(b, files or {f"f{self.n}.txt": f"{b}\n"})
        self.mark(b, tb.FIXED, summary=summary and f"{summary}（{self.n}）", tier=tier)
        return b

    def merge_work_into_fixes(self) -> None:
        _git(self.repo, "checkout", "-q", tf.FIX_BRANCH)
        _git(self.repo, "merge", "-q", "--no-ff", "--no-edit", "work")
        _git(self.repo, "checkout", "-q", "work")

    def brief(self, **kw) -> tf.Brief:
        return tf.brief(self.repo, self.rounds, P, machine="pc", allowed=OK_WORDS, now=_t(200 + self.n), **kw)

    def apply(self, b: tf.Brief) -> tf.Outcome:
        return tf.apply(self.repo, self.rounds, b.record["id"], machine="pc", now=_t(300 + self.n))

    def effective(self) -> set:
        return tb.effective_ids(self.repo, "HEAD")

    def head(self) -> str:
        return _git(self.repo, "rev-parse", "HEAD")


@pytest.fixture
def w(tmp_path) -> World:
    return World(tmp_path)


def _round(rounds: Path, pattern: str = P, stem: str = "2026-12-14-1", *closers: str) -> Path:
    d = rounds / pattern
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{stem}.json").write_text("{}\n", encoding="utf-8")
    for suffix in closers:
        (d / f"{stem}{suffix}").write_text("交还\n", encoding="utf-8")
    return d / f"{stem}.json"


# ---------------------------------------------------------------- 合:三条修、他说一条不要

def test_three_fixes_one_declined_merges_the_other_two(w):
    """三条修好(他说的、挪出去的、数出来的各一条,修的分支中途合过一次工作分支);他说第 2 条不要 → 合进两条,
    各一个提交、说明带编号与出处;生效的恰是这两条;说明记录记成说过了、写明合了哪几条。"""
    a = w.fixed(tb.SAID, {"a.txt": "a\n"})
    b = w.fixed(tb.MOVED_OUT, {"b.txt": "b\n"})
    _commit(w.repo, {"other.txt": "工作分支上别的改动\n"}, "work 上别的提交")
    w.merge_work_into_fixes()
    c = w.fixed(tb.COUNTED, {"c.txt": "c\n"})
    br = w.brief()
    assert re.search(r"^1\. 你上次指出的：修好了一处", br.text, re.M)
    assert re.search(r"^2\. 上一轮挪到下一轮的那一处：", br.text, re.M)
    assert re.search(r"^3\. 开轮时数出来的：", br.text, re.M)
    assert [it["n"] for it in br.record["items"]] == [1, 2, 3]
    print(tf.decline(w.repo, w.rounds, b, "第 2 条不要", machine="pc"))
    before = w.head()
    out = w.apply(br)
    assert out.done == [a, c] and out.failed == []
    assert w.effective() == {a, c}
    assert (w.repo / "a.txt").exists() and (w.repo / "c.txt").exists() and not (w.repo / "b.txt").exists()
    log = _git(w.repo, "log", "--format=%B%x1e", f"{before}..HEAD").split("\x1e")
    assert len([m for m in log if m.strip()]) == 2
    assert all("cherry picked from commit" in m for m in log if m.strip())
    rec = json.loads((tb.bug_dir(w.rounds) / f"{br.record['id']}{tf.BRIEF_SUFFIX}").read_text(encoding="utf-8"))
    assert rec["replied"]["merged"] == [a, c]
    assert tb.get(w.rounds, b)["status"] == tb.DECLINED
    assert "第 2 条不要" in tb.get(w.rounds, b)["history"][-1]["note"]
    with pytest.raises(tf.Refused, match="已经处理过"):
        w.apply(br)
    assert w.brief().record is None                   # 合了的不再说,不要的不再说


def test_only_what_he_was_shown_is_merged(w):
    """说明发出后修的运行又交出一条:他回「好」只合给他看过的,新的那条留到下一次说明。"""
    a = w.fixed()
    br = w.brief()
    late = w.fixed()
    out = w.apply(br)
    assert out.done == [a] and w.effective() == {a}
    nxt = w.brief()
    assert [it["bug"] for it in nxt.record["items"]] == [late]


def test_commit_carrying_two_bug_ids_is_not_merged(w):
    """一个提交带两个毛病编号:撤一条会连带别的,不合,报给会话。"""
    a, b = w.bug(), w.bug()
    _git(w.repo, "checkout", "-q", "-b", tf.FIX_BRANCH)
    _git(w.repo, "commit", "-q", "--allow-empty", "-m", "一次修两条", "-m",
         f"{tb.trailer_line(a)}\n{tb.trailer_line(b)}")
    _git(w.repo, "checkout", "-q", "work")
    for x in (a, b):
        w.mark(x, tb.FIXED, summary="修好了", tier="direct")
    br = w.brief()
    assert any("几个毛病编号" in line for line in br.lines)
    assert br.record is None and "修好了" not in br.text


# ---------------------------------------------------------------- 合之前查:不干净就不合

def test_dirty_files_block_the_merge_and_are_named(w):
    """要碰的文件在工作区里有没提交的改动(改了已跟踪的、要新建的路径上有未跟踪的)→ 一条也不合、报出是哪些文件;
    清干净后照合。"""
    a = w.fixed(files={"skill.md": "第一行\n第二行改了\n第三行\n"})
    b = w.fixed(files={"new_tool.py": "print(1)\n"})
    br = w.brief()
    (w.repo / "skill.md").write_text("他手改的\n", encoding="utf-8")
    (w.repo / "new_tool.py").write_text("没跟踪的\n", encoding="utf-8")
    head = w.head()
    with pytest.raises(tf.Refused) as e:
        w.apply(br)
    assert "skill.md" in e.value.reasons[0] and "new_tool.py" in e.value.reasons[0]
    assert w.head() == head and w.effective() == set()
    assert (w.repo / "skill.md").read_text(encoding="utf-8") == "他手改的\n"
    _git(w.repo, "checkout", "--", "skill.md")
    (w.repo / "new_tool.py").unlink()
    assert w.apply(br).done == [a, b]


def test_unrelated_round_products_survive_merge_and_revert(w):
    """一轮的产物(别的文件上没提交的改动、未跟踪的文件)不挡合与撤,合完、撤完逐字节原样还在。"""
    a = w.fixed(files={"skill.md": "第一行\n第二行改了\n第三行\n"})
    (w.repo / "app.py").write_text("x = 2  # 这一轮改的\n", encoding="utf-8")
    (w.repo / "notes.txt").write_text("没跟踪的笔记\n", encoding="utf-8")
    keep = {n: (w.repo / n).read_bytes() for n in ("app.py", "notes.txt")}
    w.apply(w.brief())
    assert {n: (w.repo / n).read_bytes() for n in keep} == keep
    tf.decline(w.repo, w.rounds, a, "这条不对", machine="pc")
    assert tf.revert(w.repo, w.rounds, machine="pc").done == [a]
    assert {n: (w.repo / n).read_bytes() for n in keep} == keep
    assert (w.repo / "skill.md").read_text(encoding="utf-8") == "第一行\n第二行\n第三行\n"


def test_staged_change_blocks_the_merge(w):
    """暂存区里有别的改动:不合(git 会拒,也不能把它卷进合进来的提交),报出文件。"""
    w.fixed()
    br = w.brief()
    (w.repo / "app.py").write_text("x = 3\n", encoding="utf-8")
    _git(w.repo, "add", "app.py")
    with pytest.raises(tf.Refused, match="暂存区里有改动:app.py"):
        w.apply(br)


def test_detached_head_and_switched_branch_refuse(w):
    w.fixed()
    br = w.brief()
    _git(w.repo, "checkout", "-q", "-b", "other")
    with pytest.raises(tf.Refused, match="换成了 other"):
        w.apply(br)
    _git(w.repo, "checkout", "-q", "--detach")
    with pytest.raises(tf.Refused, match="分离头指针"):
        w.apply(br)


def test_conflicting_fix_backs_out_alone_others_still_merge(w):
    """一条和工作分支后来的改动碰在同一处:只退回这一条(不留冲突、不留半截),其余照合;给他的话说第几条没合进来。"""
    a = w.fixed(files={"skill.md": "第一行\n修的模块改的\n第三行\n"})
    b = w.fixed(files={"b.txt": "b\n"})
    _commit(w.repo, {"skill.md": "第一行\n工作分支改的\n第三行\n"}, "work 上改了同一行")
    (w.repo / "app.py").write_text("x = 9\n", encoding="utf-8")
    out = w.apply(w.brief())
    assert out.done == [b] and [x for x, _ in out.failed] == [a]
    assert out.to_him == ["第 1 条没合进来：和后来别的改动碰在同一处，合不进来"]
    assert w.effective() == {b}
    assert (w.repo / "skill.md").read_text(encoding="utf-8") == "第一行\n工作分支改的\n第三行\n"
    assert _git(w.repo, "status", "--porcelain") == "M app.py"
    e = tb.get(w.rounds, a)                         # 交回修的模块重修,下一次说明不再请他批准它
    assert e["status"] == tb.UNFIXABLE and "合进 work 时和后来别的改动碰在同一处" in e["history"][-1]["note"]
    nxt = w.brief()
    assert [(it["bug"], it["kind"]) for it in nxt.record["items"]] == [(a, tb.UNFIXABLE)] and "（下次再试）" in nxt.text


# ---------------------------------------------------------------- 撤:只那一条的改动消失

def test_revert_one_removes_only_that_change(w):
    """生效后他说一条不对 → 记下、撤掉:只那一条的改动消失,别的照旧生效;撤的是合进来的那个提交。"""
    a = w.fixed(files={"a.txt": "a\n"})
    b = w.fixed(files={"b.txt": "b\n"})
    w.apply(w.brief())
    picked_b = [s for s in _git(w.repo, "rev-list", "HEAD").split()
                if tb.ids_in_message(_git(w.repo, "log", "-1", "--format=%B", s)) == [b]]
    msg = tf.decline(w.repo, w.rounds, b, "这条不对，改坏了", machine="pc")
    assert "生效着" in msg
    with pytest.raises(tf.Refused, match="没生效"):
        tf.revert(w.repo, w.rounds, ["pc-20261214T000000.000Z"], machine="pc")
    with pytest.raises(tf.Refused, match="还没记成他说不对"):
        tf.revert(w.repo, w.rounds, [a], machine="pc")
    out = tf.revert(w.repo, w.rounds, [b], machine="pc")
    assert out.done == [b] and w.effective() == {a}
    assert (w.repo / "a.txt").exists() and not (w.repo / "b.txt").exists()
    assert f"This reverts commit {picked_b[0]}" in _git(w.repo, "log", "-1", "--format=%B")
    assert out.to_him == [f"你说不对的那条已撤掉：修好了一处（{w.n}）"]
    assert tf.revert(w.repo, w.rounds, machine="pc").done == []      # 没有等撤的了
    assert b not in {it["bug"] for it in (w.brief().record or {"items": []})["items"]}


def test_revert_takes_every_live_commit_of_that_bug(w):
    """同一条毛病有两个提交(修了两次):都合进来、撤的时候一起撤掉。"""
    a = w.bug()
    w.fix(a, {"a.txt": "a1\n"})
    w.fix(a, {"a2.txt": "a2\n"})
    w.mark(a, tb.FIXED, summary="修好了", tier="direct")
    w.apply(w.brief())
    assert (w.repo / "a.txt").exists() and (w.repo / "a2.txt").exists()
    tf.decline(w.repo, w.rounds, a, "不对", machine="pc")
    tf.revert(w.repo, w.rounds, machine="pc")
    assert not (w.repo / "a.txt").exists() and not (w.repo / "a2.txt").exists() and w.effective() == set()


# ---------------------------------------------------------------- 开着的轮:不合、不撤

def test_open_round_refuses_merge_and_revert(w):
    """任一 pattern 有定格了、还没交还的一轮:不合、不撤;交还(.handback.md)或旧流程的报告(.report.md)之后照做。
    毛病记录目录不算 pattern。"""
    a = w.fixed()
    br = w.brief()
    _round(w.rounds, "new_step", "2026-12-11-1", ".report.md")
    _round(w.rounds, "other_p", "2026-12-14-1")
    assert tf.open_rounds(w.rounds) == ["other_p/2026-12-14-1.json"]
    with pytest.raises(tf.Refused, match="开着的轮"):
        w.apply(br)
    assert w.effective() == set()
    (w.rounds / "other_p" / "2026-12-14-1.handback.md").write_text("交还\n", encoding="utf-8")
    assert tf.open_rounds(w.rounds) == []
    w.apply(br)
    tf.decline(w.repo, w.rounds, a, "不对", machine="pc")
    _round(w.rounds, "new_step", "2026-12-15-1")
    with pytest.raises(tf.Refused, match="开着的轮"):
        tf.revert(w.repo, w.rounds, machine="pc")
    assert w.effective() == {a}


def test_open_round_still_takes_fixes_that_only_touch_the_page(w):
    """一轮进行中:说明只列只改页面的,其余一句带过;只合、只撤只改页面的。接在一条要等的后面、单独合不上的只改页面的那条
    也留下,不记成修不了;要他定的不在这时摆成题。交还之后其余照先后全合进来。"""
    page = w.fixed(files={"path2_web_ui/a.vue": "a\n", ".test-suite-e2e": "x\n"})
    both = w.fixed(files={"path2_web_ui/b.vue": "b\n", "skill.md": "第一行\n第二行改了\n第三行\n"})
    after = w.fixed(files={"path2_web_ui/b.vue": "b2\n"})
    asked = w.bug()
    w.mark(asked, tb.ASKED, summary="要不要每轮多问你一题", tier="question")
    R = _round(w.rounds, "other_p")
    br = w.brief()
    assert br.text.startswith("这几处只改页面，这一轮里就能合。") and "没保存的会丢" in br.text
    assert br.text.endswith("另有 1 条修好了，动到会话的规则或检查，等这一轮交还后再合。\n") and "要你定的" not in br.text
    assert [it["bug"] for it in br.record["items"]] == [page, after]
    out = w.apply(br)
    assert out.done == [page] and out.held == [(after, "单独合不上")] and out.failed == [] and w.effective() == {page}
    assert out.to_him == ["第 2 条单独合不上，等这一轮交还后再合"]
    assert tb.get(w.rounds, after)["status"] == tb.FIXED
    tf.decline(w.repo, w.rounds, page, "不对", machine="pc")
    assert tf.revert(w.repo, w.rounds, machine="pc").done == [page] and w.effective() == set()

    br = w.brief()                                                  # 剩下那条只改页面的照样先列
    with pytest.raises(tf.Refused, match="只合得了只改页面的"):
        tf.apply(w.repo, w.rounds, _rules_only(w, br, both), machine="pc")
    R.with_name(f"{R.stem}.handback.md").write_text("交还\n", encoding="utf-8")
    br = w.brief()
    assert br.text.startswith("工具修好了这些，你回「好」我就合进来；") and "要你定的" in br.text
    out = w.apply(br)
    assert out.done == [both, after] and out.held == [] and w.effective() == {both, after}

    tf.decline(w.repo, w.rounds, both, "不对", machine="pc")        # 动到规则的:一轮进行中不撤
    _round(w.rounds, "other_p", "2026-12-15-1")
    with pytest.raises(tf.Refused, match="只撤得了只改页面的"):
        tf.revert(w.repo, w.rounds, machine="pc")


def _rules_only(w, br: tf.Brief, bug: str) -> str:
    """把说明记录改成只列 bug 这一条(两轮之间给过他、他拖到一轮进行中才回话的样子);返回说明编号。"""
    path = tb.bug_dir(w.rounds) / f"{br.record['id']}{tf.BRIEF_SUFFIX}"
    rec = json.loads(path.read_text(encoding="utf-8"))
    sha = next(s for s, ids in tf.pending_fixes(w.repo, tf.source_refs(w.repo)) if ids == [bug])
    rec["items"] = [{**rec["items"][0], "bug": bug, "commits": [sha]}]
    path.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return br.record["id"]


def test_brief_says_reopening_only_when_a_round_is_being_opened(w):
    """记了开轮:合进来再开轮;没记(他说「把修好的合进来」):只说合进来,不提开轮。"""
    w.fixed()
    assert w.brief().text.startswith("工具修好了这些，你回「好」我就合进来；")
    rs.mark_opened(w.rounds, P, machine="pc")
    assert w.brief().text.startswith("两轮之间工具修好了这些，你回「好」我就合进来再开轮；")


# ---------------------------------------------------------------- 开头说明

def test_brief_gives_every_record_a_place_without_internal_words(w):
    """给定各种记录,生成的白话里每条都有着落:修好的分他指出的 / 挪出去的 / 数出来的 / 会动他东西的 / 内部问题;
    要他定的成题;修不了、不是毛病各一句;还在修的数一句;批次清单变了的那一批单列(说成哪台机器、几点存的)。
    内部词查不到,毛病编号、批次名、说明编号都不在正文里。"""
    said = w.fixed(tb.SAID, summary="以后给你看的东西里不会再出现内部词")
    moved = w.fixed(tb.MOVED_OUT, summary="上次挪出去的那道题这次能摆了")
    counted = w.fixed(tb.COUNTED, summary="没答的题不会再越攒越多")
    spotted = w.fixed(tb.SPOTTED, summary="对话里的一处说法")
    notice = w.fixed(tb.SAID, summary="页面上答题那一块挪到右边：以前在左栏底下，以后在右栏顶上", tier="notice")
    asked = w.bug(tb.SAID)
    w.mark(asked, tb.ASKED, summary="这类毛病要修，就得让工具每轮多问你一题", tier="question")
    once = w.bug(tb.SAID)
    w.mark(once, tb.UNFIXABLE, summary="按特征名挂话那处还没修好", note="重放对不上")
    twice = w.bug(tb.MOVED_OUT)
    w.mark(twice, tb.UNFIXABLE, note="第一次")
    w.mark(twice, tb.UNFIXABLE, summary="切法那处修不了，要另开一件事", note="第二次")
    unfounded = w.bug(tb.SAID)
    w.mark(unfounded, tb.UNFOUNDED, summary="你说的那处查下来是我判错了，这一轮照常做", note="会话判错")
    inner_bad = w.bug(tb.SPOTTED)
    w.mark(inner_bad, tb.UNFIXABLE, note="没找到原因")
    inner_unfounded = w.bug(tb.SPOTTED)
    w.mark(inner_unfounded, tb.UNFOUNDED, note="不是毛病")
    w.bug(tb.SAID)                                               # 还没修
    no = w.fixed(tb.SAID, summary="不要的这条")
    tf.decline(w.repo, w.rounds, no, "不要", machine="pc")
    gone = w.bug()
    w.mark(gone, tb.FIXED, summary="被挡的这条", tier="direct")
    held = w.fix(gone, {"held.txt": "x\n"})
    tainted = tf.Tainted(batches=("pc-20261214T070809.123Z-5", "pc-20261214T070830.000Z-6"), commits=(held,))
    br = w.brief(tainted=[tainted])
    text = br.text
    print(text)
    for s in ("以后给你看的东西里不会再出现内部词", "上次挪出去的那道题这次能摆了", "没答的题不会再越攒越多",
              "以前在左栏底下，以后在右栏顶上", "这类毛病要修，就得让工具每轮多问你一题——做（推荐）还是先不做？",
              "按特征名挂话那处还没修好（下次再试）", "切法那处修不了，要另开一件事（不再自动修）",
              "查下来是我判错了", "另修了 1 处内部问题。", "另有 1 处内部问题这次没修好。",
              "上次记的另外 1 条还在修。", "修的时候你的标注里改了或没了这几批", "那一次修的改动不合；要不要照运行前的样子恢复由你定"):
        assert s in text, s
    assert "对话里的一处说法" not in text and "不要的这条" not in text and "被挡的这条" not in text
    assert re.search(r"pc 上 \d\d-\d\d \d\d:\d\d 存的 2 批", text)
    assert internal_words.find(text, OK_WORDS) == []
    assert not _ID_RE.search(text) and "T070809" not in text
    kinds = {it["bug"]: (it["kind"], it["n"]) for it in br.record["items"]}
    assert kinds == {said: ("fixed", 1), moved: ("fixed", 2), counted: ("fixed", 3), spotted: ("fixed", None),
                     notice: ("fixed", 4), asked: ("asked", 5), once: ("unfixable", None),
                     twice: ("unfixable", None), unfounded: ("unfounded", None), inner_bad: ("unfixable", None)}
    assert inner_unfounded not in kinds and gone not in kinds and no not in kinds
    assert br.record["tainted"] == [{"batches": list(tainted.batches), "commits": [held]}]
    assert any(line.startswith(f"第 5 条 → {asked}") for line in br.lines)


def test_told_once_items_are_not_repeated_after_he_replied(w):
    """修不了、不是毛病、批次清单变了的那一批:他回过话(apply)之后不再说;没回话的下次照说。被挡的那次运行的提交
    以后也不合,起修的运行不再报它也一样。"""
    bad = w.bug()
    w.mark(bad, tb.UNFIXABLE, summary="还没修好的一处", note="重放对不上")
    gone = w.bug()
    held = w.fix(gone, {"held.txt": "x\n"})
    w.mark(gone, tb.FIXED, summary="被挡的", tier="direct")
    tainted = tf.Tainted(batches=("pc-20261214T070809.123Z-5",), commits=(held,))
    first = w.brief(tainted=[tainted])
    assert "还没修好的一处" in first.text and "要不要照运行前的样子恢复由你定" in first.text
    again = w.brief(tainted=[tainted])                # 没回话:照说
    assert "还没修好的一处" in again.text
    w.apply(again)
    after = w.brief(tainted=[tainted])
    assert after.record is None and "还没修好的一处" not in after.text and "恢复由你定" not in after.text
    assert w.effective() == set()
    w.mark(bad, tb.UNFIXABLE, summary="还没修好的一处", note="又一次")   # 新的状态:再说一次
    assert "不再自动修" in w.brief().text
    assert w.brief().record["items"][0]["bug"] == bad and not (w.repo / "held.txt").exists()


def test_summary_with_internal_words_is_moved_out_and_the_rest_still_goes(w):
    """修的模块写的那句里有内部词:那条不进这一次说明(不合),记一条开轮查出来的毛病(说明再出一次不重记);其余照常
    列、照常存。修的模块改好那句之后,下一次说明照常列它。"""
    a = w.fixed(summary="反馈 f-pc-92 那处修好了")
    b = w.fixed(summary="QBTS 05-08 那条反馈的事修好了")
    br = w.brief()
    assert [x for x, _ in br.unclean] == [a] and [it["bug"] for it in br.record["items"]] == [b]
    assert "f-pc-92" not in br.text and any("记成一条毛病" in line for line in br.lines)
    w.brief()
    found = [e for e in tb.read(w.rounds).entries if e["source"] == tb.COUNTED]
    assert [(e["place"], e["status"]) for e in found] == [(f"开头说明里的一句 {a}", tb.RECORDED)]
    assert w.apply(br).done == [b]
    tb.update(w.rounds, a, machine="pc", summary="QBTS 05-09 那处修好了")
    assert [it["bug"] for it in w.brief().record["items"]] == [a]


def test_notice_without_summary_and_said_fallback(w):
    """会动他东西的没写会变什么:不合、报给会话;他说的没写一句话:用他的原话兜底;挪出去的没写:算进内部问题。"""
    n = w.fixed(summary=None, tier="notice")
    s = w.bug(tb.SAID)
    w.fix(s, {"s.txt": "s\n"})
    w.mark(s, tb.FIXED, tier="direct")
    m = w.fixed(tb.MOVED_OUT, summary=None)
    br = w.brief()
    assert f"注意:{n} 会动他已有的东西" in "\n".join(br.lines)
    assert f"你说的「这里不对 {w.bugs[s]['quotes'][0]['text'][-1]}」" in br.text
    assert "另修了 1 处内部问题" in br.text and {it["bug"] for it in br.record["items"]} == {s, m}


def test_only_still_fixing_says_one_line_and_keeps_no_record(w):
    w.bug()
    br = w.brief()
    assert br.text == "上次记的 1 条还在修。\n" and br.record is None


# ---------------------------------------------------------------- 第三档:成题、他答了怎么记

def test_unanswered_question_goes_to_the_answer_block_and_page_answer_settles(w, tmp_path):
    """要他定的两条:一条他在对话里答了「做」→ 记回 recorded(修的模块下一次照做);另一条没答 → apply 摆成答题那一块
    里的 fix 题(选项做 / 先不做、推荐做);他在页面上选了「先不做」→ 下一次 brief 记成 declined,不再问。"""
    x, y = w.bug(), w.bug()
    for b in (x, y):
        w.mark(b, tb.ASKED, summary=f"这类毛病要修，就得让工具多做一件事（{b[-6:-1]}）", tier="question")
    br = w.brief()
    print(tf.answer(w.rounds, x, True, "第 1 条做吧", machine="pc"))
    out = w.apply(br)
    assert list(out.placed) == [y]
    q = Q.find(w.rounds, out.placed[y])
    assert (q["type"], q["options"], q["recommendation"], q["rank"]) == ("fix", list(tf.OPTIONS), "a",
                                                                        tf.QUESTION_RANK)
    assert q["text"].startswith("这类毛病要修") and internal_words.find(q["topic"] + q["text"], OK_WORDS) == []
    assert tb.get(w.rounds, x)["status"] == tb.RECORDED and "第 1 条做吧" in tb.get(w.rounds, x)["history"][-1]["note"]
    assert w.brief().record is None                   # 摆上去了,不再在说明里问
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "reply", "id": "r-pc-1", "base": None,
                              "value": {"id": "r-pc-1", "pattern": P, "question": q["id"], "value": "choice",
                                        "option": "b", "note": "这个不急"}}], now=_t(500))
    assert tf.settle_answers(w.rounds, store.read_annotations(cfg), machine="pc") == [(y, tb.DECLINED)]
    assert w.brief().record is None
    assert tb.get(w.rounds, y)["status"] == tb.DECLINED and "这个不急" in tb.get(w.rounds, y)["history"][-1]["note"]
    with pytest.raises(tf.Refused, match="不是在问他的那种"):
        tf.answer(w.rounds, y, True, "做", machine="pc")


# ---------------------------------------------------------------- 修的分支只在远端(换台机器开轮)

def test_recommend_later_is_said_first_with_its_why_and_placed_recommending_b(w):
    """修的模块认为现在的工具对、不该改(spec §5.4,Q05 选 A):毛病记录带 recommend_later,开头说明那一行推荐先不做、
    排在前面,为什么跟在问号后;他没在对话里答 → 摆成 fix 题,推荐 b(先不做),题干带上为什么。为什么里有内部词的
    那条不进说明,和题干一样。"""
    later, do = w.bug(), w.bug()
    tb.update(w.rounds, later, machine="pc", status=tb.ASKED, tier="question", note="会话的看法,不是他的原话",
              summary="这类毛病要修，就得让工具把挪出来的买点一律算改好",
              recommend_later="我看现在的判法是对的：挪出来的那天照你标的那天比着判", now=_t(101))
    w.mark(do, tb.ASKED, summary="这类毛病要修，就得让工具每轮多问你一题", tier="question")
    br = w.brief()
    assert "这类毛病要修，就得让工具把挪出来的买点一律算改好——先不做（推荐）还是做？我看现在的判法是对的：" in br.text
    assert "这类毛病要修，就得让工具每轮多问你一题——做（推荐）还是先不做？" in br.text
    out = w.apply(br)
    q_later, q_do = (Q.find(w.rounds, out.placed[b]) for b in (later, do))
    assert (q_later["recommendation"], q_do["recommendation"]) == ("b", "a")
    assert q_later["text"].endswith("（我看现在的判法是对的：挪出来的那天照你标的那天比着判）") and "（" not in q_do["text"]
    inner = w.bug()
    tb.update(w.rounds, inner, machine="pc", status=tb.ASKED, tier="question", note="会话的看法",
              summary="这类毛病要修，就得让工具多做一件事", recommend_later="反馈 f-pc-92 现在判得对", now=_t(102))
    br = w.brief()
    assert [b for b, _ in br.unclean] == [inner] and "f-pc-92" not in br.text


def test_fix_branch_only_on_the_remote_is_fetched_and_merged(w, tmp_path):
    """这台机器上没有修的分支、只有远端有(修是在另一台上跑的):brief 前取一次远端,照样列出、合进来。"""
    a = w.fixed(files={"a.txt": "a\n"})
    origin = tmp_path / "origin.git"
    _git(tmp_path, "clone", "-q", "--bare", str(w.repo), str(origin))
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", "-b", "work", str(origin), str(other))
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _git(other, "config", k, v)
    _git(other, "branch", "-q", "-D", tf.FIX_BRANCH) if _git(other, "branch", "--list", tf.FIX_BRANCH) else None
    _git(other, "update-ref", "-d", f"refs/remotes/origin/{tf.FIX_BRANCH}")
    assert tf.source_refs(other) == []
    assert tf.fetch(other) is None
    assert tf.source_refs(other) == [f"refs/remotes/origin/{tf.FIX_BRANCH}"]
    br = tf.brief(other, w.rounds, P, machine="upc", allowed=OK_WORDS)
    assert tf.apply(other, w.rounds, br.record["id"], machine="upc").done == [a]
    assert a in tb.effective_ids(other) and a not in w.effective()       # 各台认各自的分支


def test_fetch_without_a_remote_or_branch_does_nothing(w, tmp_path):
    assert tf.fetch(w.repo) is None
    origin = tmp_path / "empty.git"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    _git(w.repo, "remote", "add", "origin", str(origin))
    assert tf.fetch(w.repo) is None and tf.source_refs(w.repo) == []


# ---------------------------------------------------------------- 命令行

def _cli(*args, cwd=REPO) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, cwd=cwd)


def test_cli_brief_decline_apply_revert(w, tmp_path):
    """命令行走一遍:brief 打印给他的一段与给会话的对照;decline 记下;apply 合进来;他说不对 → revert 撤掉。
    合、撤只落在 --repo 给的临时仓库上。"""
    a = w.fixed(files={"a.txt": "a\n"})
    b = w.fixed(files={"b.txt": "b\n"})
    adir = tmp_path / "annotations"
    adir.mkdir()
    common = ["--repo", str(w.repo), "--rounds-dir", str(w.rounds)]
    r = _cli("brief", P, "--no-fetch", "--annotation-dir", str(adir), *common)
    assert r.returncode == 0, r.stdout + r.stderr
    told, mine = r.stdout.split("——给你——")
    assert "1. 你上次指出的" in told and not _ID_RE.search(told)
    assert rs.HIS_TURN in mine and rs.HIS_TURN not in told        # 等他回话:提醒会话在结尾写他该做什么
    rid = re.search(r"apply ((?:pc|upc)-\S+Z)", mine).group(1)
    assert _cli("decline", b, "--said", "第 2 条不要", *common).returncode == 0
    r = _cli("apply", rid, *common)
    assert r.returncode == 0 and f"合进来 1 条:{a}" in r.stdout, r.stdout
    r = _cli("apply", rid, *common)
    assert r.returncode == 1 and r.stdout.startswith("没合：") and "已经处理过" in r.stdout
    assert _cli("decline", a, "--said", "这条不对", *common).returncode == 0
    _round(w.rounds)
    r = _cli("revert", *common)
    assert r.returncode == 1 and "开着的轮" in r.stdout
    (w.rounds / P / "2026-12-14-1.handback.md").write_text("交还\n", encoding="utf-8")
    r = _cli("revert", *common)
    assert r.returncode == 0 and f"撤掉 1 条:{a}" in r.stdout and "给他:你说不对的那条已撤掉" in r.stdout
    assert w.effective() == set()


def test_cli_brief_reports_internal_words_to_the_session_only(w, tmp_path):
    w.fixed(summary="记录 f-pc-3 修好了")
    adir = tmp_path / "annotations"
    adir.mkdir()
    r = _cli("brief", P, "--no-fetch", "--annotation-dir", str(adir), "--repo", str(w.repo),
             "--rounds-dir", str(w.rounds))
    told, mine = r.stdout.split("——给你——")
    assert r.returncode == 0 and "没进说明" in mine and "f-pc-3" not in told and "不用 apply" in mine
    assert rs.HIS_TURN not in mine                                # 没有要他回话的:不提醒
    r = _cli("status", "--repo", str(w.repo), "--rounds-dir", str(w.rounds))
    assert r.returncode == 0 and r.stdout.startswith("工具修改:没有等撤的")


def test_status_line_for_resume(w):
    """续跑时的一行事实:等撤几条、还没回话的那份说明、还在修几条。"""
    assert tf.status_line(w.repo, w.rounds) == "工具修改:没有等撤的;没有等他回话的说明;还在修 0 条"
    a = w.fixed()
    w.bug()
    br = w.brief()
    assert br.record["id"] in tf.status_line(w.repo, w.rounds) and "还在修 1 条" in tf.status_line(w.repo, w.rounds)
    w.apply(br)
    tf.decline(w.repo, w.rounds, a, "不对", machine="pc")
    assert tf.status_line(w.repo, w.rounds).startswith("工具修改:等撤 1 条(先 revert);没有等他回话的说明")


# ---------------------------------------------------------------- 开轮后等他回话:页头第 2 步该他

def _opened(w) -> None:
    """记开轮(会话在 brief 之前记;时刻早于各次 brief)。"""
    rs.mark_opened(w.rounds, P, machine="pc", now=T0)


def test_brief_marks_waiting_and_apply_clears_it(w):
    """开轮后 brief 存下说明记录:记下在等他回话,页头第 2 步该他(status.waiting 是那份说明);他回「好」、apply 合进来
    之后回到该 skill。"""
    _opened(w)
    a = w.fixed()
    assert rs.status(w.rounds, P).waiting is None
    br = w.brief()
    assert rs.status(w.rounds, P) == rs.Status(step=2, opened_at="2026-12-14T03:04:05Z", waiting=br.record["id"])
    assert rs.words_of(rs.status(w.rounds, P))[1] == rs.WAITING_WHO
    out = w.apply(br)
    assert out.done == [a]
    assert rs.status(w.rounds, P) == rs.Status(step=2, opened_at="2026-12-14T03:04:05Z")


def test_declining_everything_then_apply_clears_waiting(w):
    """他说都不要:不要的逐条 decline,再 apply(一条也不合)——同样不再等他。"""
    _opened(w)
    a, b = w.fixed(), w.fixed()
    br = w.brief()
    assert rs.status(w.rounds, P).waiting == br.record["id"]
    for bug in (a, b):
        tf.decline(w.repo, w.rounds, bug, "这两条都不要", machine="pc")
    out = w.apply(br)
    assert out.done == [] and w.effective() == set()
    assert rs.status(w.rounds, P).waiting is None


def test_no_merge_but_something_to_reply_still_waits(w):
    """说明里没有要合的、却有要他回话的(没修好的一处):照样存说明记录、等他回话;回了话(apply)不再等。"""
    _opened(w)
    bad = w.bug()
    w.mark(bad, tb.UNFIXABLE, summary="还没修好的一处", note="重放对不上")
    br = w.brief()
    assert "还没修好的一处" in br.text and "你回「好」" not in br.text
    assert rs.status(w.rounds, P).waiting == br.record["id"]
    w.apply(br)
    assert rs.status(w.rounds, P).waiting is None


def test_nothing_to_reply_records_no_waiting(w):
    """没有待合的修改(只有还在修的):brief 不存说明记录,也不记在等他;没记开轮时 brief 存了记录也不记。"""
    _opened(w)
    w.bug()
    assert w.brief().record is None
    assert not (w.rounds / P / rs.WAITING_FILE).exists() and rs.status(w.rounds, P).waiting is None
    rs.clear_opened(w.rounds / P)
    w.fixed()
    assert w.brief().record is not None
    assert not (w.rounds / P / rs.WAITING_FILE).exists() and rs.status(w.rounds, P) == rs.Status(step=1)


def test_refused_apply_keeps_waiting(w):
    """apply 被拒(要碰的文件里有没提交的改动):什么也没合、说明没记成说过,仍在等他定怎么处理。"""
    _opened(w)
    w.fixed(files={"skill.md": "第一行\n改过\n第三行\n"})
    br = w.brief()
    (w.repo / "skill.md").write_text("他没提交的改动\n", encoding="utf-8")
    with pytest.raises(tf.Refused):
        w.apply(br)
    assert rs.status(w.rounds, P).waiting == br.record["id"]


def test_fixes_from_a_running_fix_run_wait(w):
    """修的运行正在跑:它跑起之后才改成 fixed 的还没比过批次清单,这次不列、不合,算进还在修;跑起之前修好的照合。"""
    early = w.fixed()
    late = w.fixed()
    started = dt.datetime.fromisoformat(tb.get(w.rounds, late)["history"][-1]["at"].replace("Z", "+00:00"))
    br = w.brief(running_since=started)
    assert [it["bug"] for it in br.record["items"]] == [early]
    assert "上次记的另外 1 条还在修" in br.text
    assert w.apply(br).done == [early] and w.effective() == {early}


def test_conflict_copies_and_broken_brief_records_are_reported(w):
    """说明记录的冲突副本、写坏的文件:逐个报出、当它不在,不妨碍读其余的。"""
    w.fixed()
    br = w.brief()
    folder = tb.bug_dir(w.rounds)
    good = folder / f"{br.record['id']}{tf.BRIEF_SUFFIX}"
    (folder / f"{br.record['id']}.sync-conflict-20261214-1-ABC{tf.BRIEF_SUFFIX}").write_bytes(good.read_bytes())
    (folder / f"pc-20261214T000000.000Z{tf.BRIEF_SUFFIX}").write_text("{半截", encoding="utf-8")
    recs, problems = tf.read_briefs(w.rounds)
    assert [r["id"] for r in recs] == [br.record["id"]]
    assert len(problems) == 2 and any("冲突副本" in p for p in problems)
    assert sum("说明记录读不出" in line for line in w.brief().lines) == 2


def test_fixes_touching_neighbouring_lines_merge_and_revert_in_commit_order(w):
    """两条修改改同一份 skill 文字相邻的两行,后修的那条在说明里排在前(他说的排在代理找的前面):合照修的先后合,
    两条都进来;两条都说不对,撤照合进来的先后倒着撤,两条都撤干净。"""
    first = w.bug(tb.SPOTTED)
    second = w.bug(tb.SAID)
    w.fix(first, {"skill.md": "第一行\n第二行改了\n第三行\n"})
    w.fix(second, {"skill.md": "第一行\n第二行改了\n第三行也改了\n"})
    for b in (first, second):
        w.mark(b, tb.FIXED, summary="修好了一处", tier="direct")
    br = w.brief()
    assert [it["bug"] for it in br.record["items"]] == [second, first]       # 说明里他说的在前
    out = w.apply(br)
    assert sorted(out.done) == sorted([first, second]) and out.failed == []
    assert (w.repo / "skill.md").read_text(encoding="utf-8") == "第一行\n第二行改了\n第三行也改了\n"
    for b in (first, second):
        tf.decline(w.repo, w.rounds, b, "不对", machine="pc")
    out = tf.revert(w.repo, w.rounds, machine="pc")
    assert sorted(out.done) == sorted([first, second]) and out.failed == []
    assert (w.repo / "skill.md").read_text(encoding="utf-8") == "第一行\n第二行\n第三行\n"
    assert w.effective() == set()


def test_moved_out_records_are_said_by_what_he_saw(w):
    """来源 moved_out 的三种:挪出去了的单列「上一轮挪到下一轮的那一处」;没挪、带 deferral 的单列「又出了毛病、
    改成问你的那一处」(修不了时也单列);没挪、不带的(会话绕过去照常做了,他没见过)和代理找的一样不单列——修好了算进
    「另修了 N 处内部问题」,修不了算进「另有 N 处内部问题这次没修好」,不是毛病不说。"""
    moved = w.bug(tb.MOVED_OUT)
    asked = w.bug(tb.MOVED_OUT, moved=False, deferral=True)
    around = w.bug(tb.MOVED_OUT, moved=False)
    for i, b in enumerate((moved, asked, around), 1):
        w.fix(b, {f"{b}.txt": "x\n"})
        w.mark(b, tb.FIXED, summary=f"修好了第 {i} 处", tier="direct")
    br = w.brief()
    assert re.search(r"^1\. 上一轮挪到下一轮的那一处：修好了第 1 处$", br.text, re.M)
    assert re.search(r"^2\. 又出了毛病、改成问你的那一处：修好了第 2 处$", br.text, re.M)
    assert "修好了第 3 处" not in br.text and "绕过去" not in br.text and "另修了 1 处内部问题。" in br.text
    assert {it["bug"]: it["n"] for it in br.record["items"]} == {moved: 1, asked: 2, around: None}
    assert not any(around in line and "内部问题" in line and line.startswith("注意") for line in br.lines)

    stuck, wrong = w.bug(tb.MOVED_OUT, moved=False), w.bug(tb.MOVED_OUT, moved=False)
    asked_stuck = w.bug(tb.MOVED_OUT, moved=False, deferral=True)
    w.mark(stuck, tb.UNFIXABLE, note="这处修不了")
    w.mark(wrong, tb.UNFOUNDED, note="查下来不是毛病")
    w.mark(asked_stuck, tb.UNFIXABLE, summary="问过你的那处还没修好", note="修不了")
    text = w.brief().text
    assert "另有 1 处内部问题这次没修好。" in text
    assert "这处修不了" not in text and "查下来不是毛病" not in text
    assert re.search(r"^- 又出了毛病、改成问你的那一处：问过你的那处还没修好（", text, re.M)


# ---------------------------------------------------------------- 页头的两个数:GET /progress 顶层 fixes

@pytest.fixture
def client(w, tmp_path, monkeypatch):
    """页面后端:轮次目录是 w.rounds,认生效、找修的分支的仓库换成 w.repo(api 找主目录的那一步)。"""
    from fastapi.testclient import TestClient

    from path2_web.app import create_app
    from tests.path2_web.conftest import data_cfg
    monkeypatch.setattr("path2_web.api._main_checkout", lambda: w.repo)
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(w.rounds)}
    return TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))


def _fixes(client) -> dict:
    """两个数;顺带认清单与数同数(page_items)。"""
    body = client.get("/progress").json()
    assert {k: len(v) for k, v in body["fix_items"].items()} == body["fixes"]
    return body["fixes"]


def _said_still(text: str) -> int:
    """说明里「上次记的 N 条还在修」的 N;没有这一句为 0。"""
    m = re.search(r"上次记的(?:另外)? (\d+) 条还在修", text)
    return int(m.group(1)) if m else 0


def _to_merge(br: tf.Brief) -> int:
    """说明里列成待合的条数(说明记录里 kind 为 fixed 的)。"""
    return sum(1 for it in (br.record or {"items": []})["items"] if it["kind"] == tb.FIXED)


def _fixed_after(w, started: dt.datetime) -> str:
    """修的运行起跑之后才改成 fixed 的一条。"""
    b = w.bug()
    w.fix(b, {f"late{w.n}.txt": "x\n"})
    tb.update(w.rounds, b, machine="pc", status=tb.FIXED, summary="刚修好的一处", tier="direct",
              now=started + dt.timedelta(seconds=1))
    return b


def test_progress_fixes_follow_each_state(w, client):
    """fixing:recorded、只修不了一次的 unfixable(这次说明单说「没修好」时不算,他回过话之后算)、修的运行起跑之后
    才 fixed 的;to_merge:fixed、没生效的。连着两次修不了的、asked、declined、unfounded、已生效的都不计。"""
    from path2_web.annotation import fix_run
    assert _fixes(client) == {"fixing": 0, "to_merge": 0}
    w.bug()
    assert _fixes(client) == {"fixing": 1, "to_merge": 0}
    asked = w.bug()
    w.mark(asked, tb.ASKED, summary="这类毛病要修，就得让工具每轮多问你一题", tier="question")
    twice = w.bug()
    w.mark(twice, tb.UNFIXABLE, note="第一次")
    w.mark(twice, tb.UNFIXABLE, note="第二次")
    unfounded = w.bug()
    w.mark(unfounded, tb.UNFOUNDED, note="不是毛病")
    assert _fixes(client) == {"fixing": 1, "to_merge": 0}
    once = w.bug()
    w.mark(once, tb.UNFIXABLE, summary="还没修好的一处", note="重放对不上")
    assert _fixes(client) == {"fixing": 1, "to_merge": 0}         # 这次说明里单说「没修好（下次再试）」
    w.apply(w.brief())                                             # 他回过话:说过了,之后算进还在修
    assert _fixes(client) == {"fixing": 2, "to_merge": 0}
    no = w.fixed()
    tf.decline(w.repo, w.rounds, no, "不要", machine="pc")
    on = w.bug()
    sha = w.fix(on, {"on.txt": "x\n"})
    w.mark(on, tb.FIXED, summary="已经合进来的一处", tier="direct")
    _git(w.repo, "cherry-pick", "-x", sha)
    assert on in w.effective()
    assert _fixes(client) == {"fixing": 2, "to_merge": 0}
    forgot = w.bug()                                               # 合进来了、状态没人改:照提交认,不算还在修
    _git(w.repo, "cherry-pick", "-x", w.fix(forgot, {"forgot.txt": "x\n"}))
    assert _fixes(client) == {"fixing": 2, "to_merge": 0}
    w.fixed()
    w.fixed(tb.SPOTTED)                                            # 他没见过的:合进「另修了 N 处内部问题」,也算
    assert _fixes(client) == {"fixing": 2, "to_merge": 2}
    lock = fix_run._Lock.acquire(w.rounds, "pc-20261216T000000.000Z", "pc")
    try:
        started = fix_run.running_since(w.rounds, "pc")
        _fixed_after(w, started)
        assert _fixes(client) == {"fixing": 3, "to_merge": 2}
    finally:
        lock.release()
    assert _fixes(client) == {"fixing": 2, "to_merge": 3}


def test_progress_fixes_equal_what_the_brief_says(w, client):
    """同一份毛病记录:/progress 的 to_merge、fixing 分别等于开轮说明列成待合的条数与「上次记的 N 条还在修」的 N——
    他回话前后各比一次;各种状态、批次清单变了的那次运行、正在跑的运行、句子带内部词的都在里面。"""
    from path2_web.annotation import fix_run
    w.fixed(tb.SAID, summary="以后给你看的东西里不会再出现内部词")
    w.fixed(tb.MOVED_OUT, summary="上次挪出去的那道题这次能摆了")
    w.fixed(tb.SPOTTED, summary="对话里的一处说法")
    w.fixed(tb.SAID, summary="页面上答题那一块挪到右边：以前在左栏底下，以后在右栏顶上", tier="notice")
    w.fixed(tb.SAID, summary="反馈 f-pc-92 那处修好了")                      # 带内部词:这次不列
    w.fixed(tb.SAID, summary=None, tier="notice")                             # 会动他东西却没写会变什么:不列
    asked = w.bug(tb.SAID)
    w.mark(asked, tb.ASKED, summary="这类毛病要修，就得让工具每轮多问你一题", tier="question")
    once = w.bug(tb.SAID)
    w.mark(once, tb.UNFIXABLE, summary="按特征名挂话那处还没修好", note="重放对不上")
    inner = w.bug(tb.SPOTTED)
    w.mark(inner, tb.UNFIXABLE, note="没找到原因")
    w.bug(tb.SAID)
    w.bug(tb.COUNTED)
    gone = w.bug()
    held = w.fix(gone, {"held.txt": "x\n"})
    w.mark(gone, tb.FIXED, summary="被挡的", tier="direct")
    fix_run._write_record(w.rounds, {"schema": fix_run.SCHEMA, "id": "pc-20261214T070000.000Z", "commits": [held],
                                     "tainted": {"batches": ["pc-20261214T070809.123Z-5"], "before_dir": "x"}})
    lock = fix_run._Lock.acquire(w.rounds, "pc-20261216T000000.000Z", "pc")
    try:
        started = fix_run.running_since(w.rounds, "pc")
        _fixed_after(w, started)
        tainted = [fix_run.as_tainted(r) for r in fix_run.tainted_runs(w.rounds)]
        got = _fixes(client)
        br = w.brief(tainted=tainted, running_since=started)
        assert got == {"fixing": _said_still(br.text), "to_merge": _to_merge(br)}, br.text
        assert got["to_merge"] >= 1 and "没修好" in br.text
        w.apply(br)                                                # 他回过话:说过了的不再单说
        got = _fixes(client)
        br = w.brief(tainted=tainted, running_since=started)
        assert got == {"fixing": _said_still(br.text), "to_merge": _to_merge(br)}, br.text
        assert "没修好" not in br.text
    finally:
        lock.release()
    got = _fixes(client)
    br = w.brief()
    assert got == {"fixing": _said_still(br.text), "to_merge": _to_merge(br)} and got["to_merge"] >= 1


def test_progress_lists_what_is_being_fixed_and_what_waits(w, client):
    """/progress 的 fix_items:还在修的写它说的事——他说的、代理找的是原话照字面(原话里的编号也不动),挪出来的是为什么
    挪,数出来的是脚本写的说明;他说的排在前面;cost 去掉记录编号(题号留着,页面上有)。待合的写修好后给他看的那句、原话放 quote,没写那句
    时直接写它说的事。毛病编号、对话记录的位置不给页面。"""
    spotted, counted, moved = w.bug(tb.SPOTTED), w.bug(tb.COUNTED), w.bug(tb.MOVED_OUT)
    said = w.bug(quote="反馈 f-pc-92 那处不对\n怎么回事")
    for b, change in ((spotted, {"cost": f"又出现一次（先前记在 {said}；这次更早）：多问一句反馈 f-pc-92 的事"}),
                      (moved, {"reason": "题 q-pc-3 的检查判错"})):
        f = tb.bug_dir(w.rounds) / f"{b}.bug"
        f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), **change}, ensure_ascii=False), encoding="utf-8")
    done, no_words = w.fixed(), w.fixed(tb.SPOTTED, summary=None)
    r = client.get("/progress")
    assert r.json()["fix_items"] == {
        "fixing": [
            {"source": "said", "text": "反馈 f-pc-92 那处不对\n怎么回事", "quote": None, "cost": None},
            {"source": "moved_out", "text": "题 q-pc-3 的检查判错", "quote": None, "cost": None},
            {"source": "spotted", "text": UNJUDGED, "quote": None,
             "cost": "又出现一次（先前记在另一条；这次更早）：多问一句反馈的事"},
            {"source": "counted", "text": "没答的题连着两轮涨", "quote": None, "cost": None}],
        "to_merge": [
            {"source": "said", "text": "修好了一处（5）", "quote": "这里不对 5", "cost": None},
            {"source": "spotted", "text": UNJUDGED, "quote": None, "cost": "多懂一个词"}]}
    assert not any(b in r.text for b in (spotted, counted, moved, said, done, no_words)) and "jsonl" not in r.text


def test_progress_says_an_unsent_sentence_in_plain_words(w, client):
    """说明里查到内部词、开轮时记成的那条:记下的原文写给会话看,页面上换成一句他读得懂的,不露出查到的内部词。"""
    w.fixed(summary="见 round_state.py 那处修好了")
    w.brief()
    assert client.get("/progress").json()["fix_items"]["fixing"] == [
        {"source": "counted", "text": "有一句给你的说明夹了内部用语，没发出来", "quote": None, "cost": None}]


def test_progress_fixes_skip_unreadable_records_and_report_them(w, client):
    """读不出的毛病记录(写坏的、冲突副本)不计数,原因进 fixes_problems 与悬停两版 fixes_problems_bi(位置照写,原因
    原样);/progress 其余字段照常。"""
    _round(w.rounds)
    w.bug()
    w.fixed()
    folder = tb.bug_dir(w.rounds)
    (folder / "pc-20261214T000000.000Z.bug").write_text("{半截", encoding="utf-8")
    good = next(folder.glob("*.bug"))
    (folder / f"{good.stem}.sync-conflict-20261214-1-ABC.bug").write_bytes(good.read_bytes())
    body = client.get("/progress").json()
    assert body["fixes"] == {"fixing": 1, "to_merge": 1}
    assert len(body["fixes_problems"]) == 2 and any("冲突副本" in p for p in body["fixes_problems"])
    assert body["fixes_problems"] == [p["zh"] for p in body["fixes_problems_bi"]]
    assert all(p["en"].startswith(p["zh"].split("：", 1)[0] + ": ") for p in body["fixes_problems_bi"])
    assert body["patterns"][P]["step"] in (2, 3, 4)


def test_progress_fixes_degrade_when_git_cannot_be_read(w, client, monkeypatch):
    """认不出主目录(git 出错同理):两个数当作 0、原因进 fixes_problems(两版),各 pattern 的步照常。"""
    _round(w.rounds)
    w.fixed()

    def no_repo():
        raise tb.NotInRepo("不在 git 仓库里")
    monkeypatch.setattr("path2_web.api._main_checkout", no_repo)
    body = client.get("/progress").json()
    assert body["fixes"] == {"fixing": 0, "to_merge": 0} and P in body["patterns"]
    assert body["fix_items"] == {"fixing": [], "to_merge": []}
    assert body["fixes_problems_bi"] == [{"en": "fixes: cannot be counted, shown as 0: 不在 git 仓库里",
                                          "zh": "fixes：数不出，当作 0：不在 git 仓库里"}]


def test_progress_fixes_pass_node_names_of_listed_patterns(w, client):
    """页头不分 pattern:句子里点了轮次目录里某个 pattern 的 node 名照算待合(开轮说明按那个 pattern 放过);轮次目录里
    没有那个 pattern 时,这句算带内部词、不算待合。"""
    w.fixed(summary="只看 new_plat 这一段的那处修好了")
    assert _fixes(client)["to_merge"] == 0
    _round(w.rounds, "new_step")
    assert _fixes(client)["to_merge"] == 1


def test_progress_reads_only(w, client, monkeypatch):
    """/progress 跑前跑后:本地 git 引用、HEAD、暂存区与工作区、毛病记录目录(含说明记录、运行记录)、各 pattern 目录
    一个文件也没变;不取远端(取修的分支的函数与带 fetch 的 git 子进程都换成会报错的桩)。"""
    from path2_web.annotation import fix_run
    remote = tmp_remote = w.repo.parent / "remote.git"
    _git(w.repo.parent, "init", "-q", "--bare", str(tmp_remote))
    _git(w.repo, "remote", "add", tf.REMOTE, str(remote))
    _opened(w)
    _round(w.rounds, "q")
    w.bug()
    w.fixed()
    asked = w.bug()
    w.mark(asked, tb.ASKED, summary="要不要每轮多问你一题", tier="question")
    once = w.bug()
    w.mark(once, tb.UNFIXABLE, summary="还没修好的一处", note="重放对不上")
    w.brief()                                                        # 一份还没回话的说明记录、等回话记号
    w.fixed(summary="反馈 f-pc-92 那处修好了")                        # 查到内部词:brief 会记毛病,/progress 不记
    fix_run._write_record(w.rounds, {"schema": fix_run.SCHEMA, "id": "pc-20261214T070000.000Z", "commits": [],
                                     "tainted": {"batches": ["pc-20261214T070809.123Z-5"], "before_dir": "x"}})

    def snapshot():
        refs = _git(w.repo, "for-each-ref", "--format=%(refname) %(objectname)")
        state = (_git(w.repo, "rev-parse", "HEAD"), _git(w.repo, "status", "--porcelain=v1", "--untracked-files=all"))
        files = {p.relative_to(w.rounds).as_posix(): p.read_bytes() for p in sorted(w.rounds.rglob("*")) if p.is_file()}
        return refs, state, files

    real_run = subprocess.run

    def no_remote(cmd, *a, **kw):
        assert not ({"fetch", "push", "pull", "ls-remote"} & set(map(str, cmd))), f"/progress 动了远端:{cmd}"
        return real_run(cmd, *a, **kw)

    def no_fetch(repo):
        raise AssertionError("/progress 取了远端")
    monkeypatch.setattr(tf, "fetch", no_fetch)
    monkeypatch.setattr(subprocess, "run", no_remote)
    before = snapshot()
    body = client.get("/progress").json()
    assert body["fixes"] == {"fixing": 1, "to_merge": 1}
    assert snapshot() == before
