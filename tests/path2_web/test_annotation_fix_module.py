"""修的模块的机械活(.claude/skills/annotation-fix/scripts/fix.py):开工时取远端的修的分支、找交给找毛病代理的那一轮;
修完把最新的工作分支合进来,合不进的那条撤掉、记成修不了;推到远端。都在临时 git 仓库与临时轮次目录上跑。"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from path2_web.annotation import fix_run, tool_bugs

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("annotation_fix_module", ROOT / ".claude/skills/annotation-fix/scripts/fix.py")
fix = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = fix
_spec.loader.exec_module(fix)

RUN = "pc-20261215T010203.004Z"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def env(tmp_path):
    """主目录(工作分支 work)+ 修的 worktree(修的分支 fixes)+ 远端 origin(裸仓库)+ 临时轮次目录与运行记录。"""
    origin, main, wt, rounds = tmp_path / "origin.git", tmp_path / "main", tmp_path / "wt", tmp_path / "rounds"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "work", str(main)], check=True)
    (main / "a.txt").write_text("一\n二\n三\n", encoding="utf-8")
    _git(main, "add", "-A")
    _git(main, "commit", "-qm", "base")
    _git(main, "remote", "add", "origin", str(origin))
    _git(main, "worktree", "add", "-q", "-b", "fixes", str(wt), "work")
    (rounds / "p").mkdir(parents=True)
    for stem, done in (("2026-12-01-1", True), ("2026-12-09-1", True), ("2026-12-10-1", False)):
        (rounds / "p" / f"{stem}.json").write_text("{}", encoding="utf-8")
        if done:
            (rounds / "p" / f"{stem}.handback.md").write_text("交还\n", encoding="utf-8")
    runs = tool_bugs.bug_dir(rounds) / fix_run.RUNS_DIR
    runs.mkdir(parents=True)
    (runs / f"{RUN}.json").write_text(json.dumps({"id": RUN, "branch": "fixes", "base": "work 0123456789"}),
                                      encoding="utf-8")       # 运行记录的 base 写的是「分支 提交号」

    class E:
        pass
    e = E()
    e.origin, e.main, e.wt, e.rounds = origin, main, wt, rounds
    return e


def _fix_commit(e, bug_id: str, text: str) -> str:
    (e.wt / "a.txt").write_text(text, encoding="utf-8")
    _git(e.wt, "commit", "-qam", f"修 {bug_id}\n\n{tool_bugs.trailer_line(bug_id)}")
    return _git(e.wt, "rev-parse", "HEAD")


def _bug(e) -> str:
    return tool_bugs.record_said(e.rounds, rnd="p/2026-12-09-1", step="第 2 步", quotes=["这里不对"], machine="pc")["id"]


def test_start_names_the_latest_handed_back_round_and_takes_the_remote_branch(env):
    other = env.origin.parent / "other"
    subprocess.run(["git", "clone", "-q", str(env.main), str(other)], check=True)
    _git(other, "checkout", "-qb", "fixes")
    (other / "b.txt").write_text("另一台机器修的\n", encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-qm", "另一台")
    _git(other, "push", "-q", str(env.origin), "fixes:fixes")
    _bug(env)
    lines = fix.start(env.wt, env.rounds, RUN)
    assert "远端的修的分支比本机新,已合进来" in lines
    assert (env.wt / "b.txt").exists()
    assert f"交给找毛病代理的 round 文件:{(env.rounds / 'p' / '2026-12-09-1.json').resolve()}" in lines
    assert any(ln.startswith("修之前的提交:") for ln in lines) and "没修完的条目:1 条" in "\n".join(lines)


def test_start_refuses_outside_the_fix_branch(env):
    with pytest.raises(SystemExit):
        fix.start(env.main, env.rounds, RUN)


def test_sync_reverts_the_fix_that_conflicts_with_the_work_branch(env):
    """工作分支后来改了同一行:那条修改在修的分支上撤掉、记成修不了,别的修改照留,工作分支合进来。"""
    b1, b2 = _bug(env), _bug(env)
    c1 = _fix_commit(env, b1, "一(修过)\n二\n三\n")
    (env.wt / "c.txt").write_text("另一处\n", encoding="utf-8")
    _git(env.wt, "add", "-A")
    _git(env.wt, "commit", "-qm", f"修 {b2}\n\n{tool_bugs.trailer_line(b2)}")
    (env.main / "a.txt").write_text("一(他改的)\n二\n三\n", encoding="utf-8")
    _git(env.main, "commit", "-qam", "工作分支后来的改动")
    assert fix.conflicting(env.wt, "fixes", "work") == [(c1, [b1])]
    code, lines = fix.sync(env.wt, env.rounds, RUN, "pc")
    assert code == 0 and any(b1 in ln and "撤掉" in ln for ln in lines) and any("要重验" in ln for ln in lines)
    assert tool_bugs.get(env.rounds, b1)["status"] == tool_bugs.UNFIXABLE
    assert tool_bugs.get(env.rounds, b2)["status"] == tool_bugs.RECORDED
    assert (env.wt / "a.txt").read_text(encoding="utf-8") == "一(他改的)\n二\n三\n"
    assert list(tool_bugs.live_fix_commits(env.wt, ["fixes"]).values()) == [[b2]]


def test_sync_without_new_work_and_push(env):
    b = _bug(env)
    _fix_commit(env, b, "一(修过)\n二\n三\n")
    code, lines = fix.sync(env.wt, env.rounds, RUN, "pc")
    assert code == 0 and lines == ["工作分支 work 没有新的,不用重验"]
    code, line = fix.push(env.wt, env.rounds, RUN)
    assert code == 0 and _git(env.origin, "rev-parse", "fixes") == _git(env.wt, "rev-parse", "HEAD")


def test_start_command_refuses_without_the_run_marker(env, monkeypatch, capsys):
    monkeypatch.delenv(fix.FIX_RUN_ENV, raising=False)
    monkeypatch.chdir(env.wt)
    assert fix.main(["start", "--rounds-dir", str(env.rounds), "--run", RUN]) == 1
    assert "不在修的运行里" in capsys.readouterr().out


def test_start_reverts_the_old_commit_of_an_entry_left_to_fix_again(env):
    """合并脚本合不进他工作分支、记成修不了的那条,旧提交还挂在修的分支上:开工时撤掉(重修从干净的地方起);
    修好了等着合的那条不动。"""
    b1, b2 = _bug(env), _bug(env)
    c1 = _fix_commit(env, b1, "一(修过)\n二\n三\n")
    (env.wt / "c.txt").write_text("另一处\n", encoding="utf-8")
    _git(env.wt, "add", "-A")
    _git(env.wt, "commit", "-qm", f"修 {b2}\n\n{tool_bugs.trailer_line(b2)}")
    tool_bugs.update(env.rounds, b1, machine="pc", status=tool_bugs.UNFIXABLE, note="合进 work 时合不进来")
    tool_bugs.update(env.rounds, b2, machine="pc", status=tool_bugs.FIXED, summary="改好了", tier="direct")
    lines = fix.start(env.wt, env.rounds, RUN)
    assert any(ln.startswith(f"撤掉旧提交 {c1[:12]}") and b1 in ln for ln in lines)
    assert (env.wt / "a.txt").read_text(encoding="utf-8") == "一\n二\n三\n" and (env.wt / "c.txt").exists()
    assert list(tool_bugs.live_fix_commits(env.wt, ["fixes"]).values()) == [[b2]]
