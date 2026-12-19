"""起修的运行(path2_web/annotation/fix_run.py)与写标注见标记拒写(store.append_batch 认 store.FIX_RUN_ENV)。

全部在临时目录里:一个一次性 git 仓库当主目录,一个临时目录当他的「真标注」,一个假的 claude(照测试给的动作改「真标注」、
在修的 worktree 里提交、打印 stream-json)。钉住的要求(spec §5.5、D22、D24、D27):
- 修的 worktree 里 annotations 是副本、不是软链,内容与起运行时的真标注一致;行情照旧软链;
- 起 claude 时带着标记(值是真标注目录)、注入钩子、不带浏览器工具,环境里没有发起会话专属的变量和主目录 .venv;
- 批次清单:运行前就有的批次改了或没了 → 这一批标成不进、报出那几批、留下它们运行前的样子;只多出批次 → 照常进;
- 锁:同一时刻只跑一个,第二个被挡住(有对话记录就排上);锁里的进程不在了视为解锁;另一台机器的锁过时不算;
- 看守进程脱离起它的进程(新会话);中途死了的那次由下一次补比、对话记录接着交;
- 写之前拒:带着标记、经写定义的脚本把标注目录指到真标注(绝对、相对、软链写法)→ 拒、目录里没有新文件;不带标记照常写。
  这道拦住在修的运行自己有权改的代码里,改它的修改要让这几条测试照样过。
"""
from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from path2_web.annotation import fix_run, store, tool_bugs
from tests.path2_web import draft_helpers as H

B1, B2, B3 = ("pc-20261201T000000.000Z-1.json", "pc-20261202T000000.000Z-2.json", "upc-20261203T000000.000Z-1.json")
NEW = "pc-20261215T000000.000Z-3.json"
BUG = "pc-20261214T000000.000Z"

FAKE = r'''#!{python}
"""假的 claude:照 FAKE_CLAUDE_PLAN 做,记下看到的东西。"""
import json, os, subprocess, sys, time
from pathlib import Path
plan = json.loads(Path(os.environ["FAKE_CLAUDE_PLAN"]).read_text())
argv = sys.argv[1:]
wt = Path.cwd() / ".claude" / "worktrees" / argv[argv.index("--worktree") + 1]
real = Path(os.environ.get(plan["marker_name"], "/nonexistent"))
seen = {{"cwd": os.getcwd(), "argv": argv, "marker": os.environ.get(plan["marker_name"]),
        "ann_is_link": (wt / "annotations").is_symlink(), "ann": sorted(p.name for p in (wt / "annotations").iterdir()),
        "datasets_link": (wt / "datasets").is_symlink(),
        "status": subprocess.run(["git", "-C", str(wt), "status", "--porcelain"], capture_output=True, text=True).stdout,
        "branch": subprocess.run(["git", "-C", str(wt), "branch", "--show-current"], capture_output=True, text=True).stdout.strip(),
        "env": {{k: os.environ.get(k) for k in ("VIRTUAL_ENV", "CLAUDE_CODE_SESSION_ID", "CLAUDECODE")}},
        "bg_wait": os.environ.get("CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS")}}
Path(plan["seen"]).write_text(json.dumps(seen))
time.sleep(plan.get("sleep", 0))
for name in plan.get("change", []):
    (real / name).write_text("changed by the fix run")
for name in plan.get("delete", []):
    (real / name).unlink()
for name in plan.get("add", []):
    (real / name).write_text("{{}}")
if plan.get("commit"):
    (wt / "fixed.txt").write_text(str(time.time()))
    subprocess.run(["git", "-C", str(wt), "add", "fixed.txt"], check=True)
    subprocess.run(["git", "-C", str(wt), "commit", "-q", "-m", "修一处\n\nTool-Bug: {bug}"], check=True)
if plan.get("dirty"):
    (wt / "half.txt").write_text("没提交")
print(json.dumps({{"type": "system", "subtype": "init", "tools": ["Bash", "Read", "Edit"], "mcp_servers": [],
                  "permissionMode": "bypassPermissions", "cwd": str(wt)}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False, "num_turns": 3,
                  "permission_denials": [], "total_cost_usd": 0}}))
sys.exit(plan.get("exit", 0))
'''


@pytest.fixture
def env(tmp_path, monkeypatch):
    """一次性主目录(工作分支 work,带占位修的模块与 .worktree-prep)、「真标注」替身、轮次目录、假的 claude。"""
    main = tmp_path / "main"
    (main / "configs").mkdir(parents=True)
    (main / "configs" / "path2_web.yaml").write_text(yaml.safe_dump(
        {"backend_port": 8001, "frontend_port": 5171, "backend_port_dbg": 8009, "annotation_dir": "annotations"}))
    (main / ".gitignore").write_text("/annotations\n/datasets\n.claude/worktrees/\n/outputs/\n")
    (main / ".worktree-prep").write_text("# 清单\nlink datasets\nlink annotations\nrun echo prepared\n")
    (main / "path2_web" / "annotation").mkdir(parents=True)
    (main / "path2_web" / "annotation" / "store.py").write_text(f'FIX_RUN_ENV = "{store.FIX_RUN_ENV}"\n')
    (main / ".claude" / "skills" / "fix-probe").mkdir(parents=True)
    (main / ".claude" / "skills" / "fix-probe" / "SKILL.md").write_text("占位\n")
    (main / "datasets").mkdir()
    (main / "annotations").mkdir()
    for args in (["init", "-q", "-b", "work"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                 ["add", "-A"], ["commit", "-q", "-m", "seed"]):
        subprocess.run(["git", "-C", str(main), *args], check=True)
    real = tmp_path / "real"
    real.mkdir()
    for i, name in enumerate((B1, B2, B3)):
        (real / name).write_text(json.dumps({"n": i}))
    (real / ".pc-20261204T000000.000Z-9.json.123.tmp").write_text("写到一半")
    (real / ".stfolder").mkdir()
    fake = tmp_path / "claude"
    fake.write_text(FAKE.format(python=sys.executable, bug=BUG))
    fake.chmod(0o755)
    seen = tmp_path / "seen.json"
    act = tmp_path / "fake-plan.json"
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(act))
    (tmp_path / "run").mkdir()
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))      # 本机的 flock 文件也落在临时目录

    class Env:
        pass
    e = Env()
    e.main, e.real, e.rounds, e.seen = main, real, tmp_path / "rounds", seen

    def plan(**kw) -> fix_run.Plan:
        return fix_run.plan_for(main, machine="pc", rounds_dir=e.rounds, annotation_dir=real,
                                **{"worktree_name": "fixwt", "branch": "fixes", "base": "work", "skill": "fix-probe",
                                   "claude": str(fake), **kw})

    def acts(**kw) -> None:
        act.write_text(json.dumps({"marker_name": store.FIX_RUN_ENV, "seen": str(seen), **kw}))

    e.plan, e.acts = plan, acts
    acts()
    return e


def _record(e, run_id) -> dict:
    return json.loads((tool_bugs.bug_dir(e.rounds) / fix_run.RUNS_DIR / f"{run_id}.json").read_text())


def _supervise(e, plan, run_id="pc-20261215T010203.004Z") -> dict:
    local = e.main / fix_run.LOCAL_DIR / run_id
    local.mkdir(parents=True)
    (local / "plan.json").write_text(json.dumps(fix_run.asdict(plan)))
    assert fix_run.supervise(plan, run_id) == 0
    return _record(e, run_id)


def test_full_run_changed_or_missing_batches_hold_the_batch(env):
    """一次完整运行:副本不是软链、内容与起运行时一致;带标记、注入钩子、不带浏览器工具、去掉会话变量与主目录 .venv;
    运行中改掉一批、删掉一批、多出一批 → 只报改了、没了的两批,留下它们运行前的样子;交出的提交记下;锁放掉。"""
    env.acts(change=[B1], delete=[B3], add=[NEW], commit=True)
    before = {n: (env.real / n).read_text() for n in (B1, B3)}
    rec = _supervise(env, env.plan(transcripts=["/t/a.jsonl"]))
    seen = json.loads(env.seen.read_text())
    assert seen["ann_is_link"] is False and seen["ann"] == sorted([B1, B2, B3]) and seen["datasets_link"] is True
    assert seen["marker"] == str(env.real.resolve()) and seen["branch"] == "fixes"
    assert seen["env"] == {"VIRTUAL_ENV": None, "CLAUDE_CODE_SESSION_ID": None, "CLAUDECODE": None}
    assert seen["bg_wait"] == str(fix_run.BG_WAIT_MS) and fix_run.BG_WAIT_MS >= 30 * 60 * 1000   # 审查交回之前不收工
    argv = seen["argv"]
    assert argv[argv.index("--worktree") + 1] == "fixwt" and "--strict-mcp-config" in argv and "--no-chrome" in argv
    assert "/t/a.jsonl" in argv[argv.index("-p") + 1] and "fix-probe" in argv[argv.index("-p") + 1]
    assert f"轮次目录：{env.rounds.resolve()}\n" in argv[argv.index("-p") + 1]      # 修的模块照它读写毛病记录
    assert "遇到要换出口只能停下报告" in argv[argv.index("--append-system-prompt") + 1]
    settings = json.loads(Path(argv[argv.index("--settings") + 1]).read_text())
    hook = settings["hooks"]["PreToolUse"][0]
    assert hook["matcher"] == "*" and "fix_guard.py" in hook["hooks"][0]["command"]
    local = Path(rec["local_dir"])
    assert json.loads((local / "guard.json").read_text())["annotation_dirs"][0] == str(env.real)
    assert rec["status"] == fix_run.DONE and rec["init"]["browser_tools"] == [] and rec["init"]["mcp_servers"] == []
    assert rec["tainted"]["batches"] == sorted(n[:-5] for n in (B1, B3))
    kept = fix_run.kept_dir(env.rounds, rec)
    assert {n: (kept / n).read_text() for n in (B1, B3)} == before
    log = subprocess.run(["git", "-C", str(env.main), "log", "-1", "--format=%H", "fixes"], capture_output=True,
                         text=True).stdout.strip()
    assert rec["commits"] == [log]
    assert not (local / "before").exists() and not (local / "before.json").exists()
    assert fix_run.holder(env.rounds, "pc") is None
    assert fix_run.as_tainted(rec).batches == tuple(rec["tainted"]["batches"])
    assert fix_run.as_tainted(rec).commits == (log,)
    assert [r["id"] for r in fix_run.tainted_runs(env.rounds)] == [rec["id"]]


def test_only_new_batches_do_not_hold_the_batch(env):
    """他在页面上存了一批(多出来的批次)不算:这一批照常进。"""
    env.acts(add=[NEW], commit=True)
    rec = _supervise(env, env.plan())
    assert rec["status"] == fix_run.DONE and rec["tainted"] is None and len(rec["commits"]) == 1
    assert fix_run.tainted_runs(env.rounds) == []


def test_reused_worktree_drops_leftovers_and_recopies(env):
    """第二次接着用修的 worktree:上一次没提交的改动先存一份再丢掉;副本照第二次起运行时的真标注重拷。"""
    env.acts(commit=True, dirty=True)
    _supervise(env, env.plan(), "pc-20261215T010203.004Z")
    (env.real / NEW).write_text("{}")
    env.acts()
    rec = _supervise(env, env.plan(), "pc-20261215T020203.004Z")
    seen = json.loads(env.seen.read_text())
    assert seen["status"] == "" and seen["ann"] == sorted([B1, B2, B3, NEW])
    assert "half.txt" in (Path(rec["local_dir"]) / "leftover.status").read_text()
    assert rec["status"] == fix_run.DONE and rec["commits"] == []


def test_work_branch_is_merged_into_the_fix_branch(env):
    """工作分支往前走了:起运行时合进修的分支,修的模块看得到最新的代码。"""
    env.acts(commit=True)
    _supervise(env, env.plan(), "pc-20261215T010203.004Z")
    (env.main / "later.txt").write_text("工作分支上的新改动")
    subprocess.run(["git", "-C", str(env.main), "add", "later.txt"], check=True)
    subprocess.run(["git", "-C", str(env.main), "commit", "-q", "-m", "later"], check=True)
    env.acts()
    rec = _supervise(env, env.plan(), "pc-20261215T020203.004Z")
    assert rec["note"] is None and (Path(rec["worktree"]) / "later.txt").exists()


def test_annotation_dir_outside_the_worktree_is_refused(env):
    """修的分支上配置的标注目录带 .. 出了 worktree:不起(不清那个目录、不拷),锁放掉。"""
    cfg = env.main / "configs" / "path2_web.yaml"
    cfg.write_text(cfg.read_text().replace("annotation_dir: annotations", "annotation_dir: ../../../elsewhere"))
    subprocess.run(["git", "-C", str(env.main), "commit", "-qam", "out"], check=True)
    rec = _supervise(env, env.plan())
    assert rec["status"] == fix_run.FAILED and "不在 worktree 里面" in rec["note"]
    assert fix_run.holder(env.rounds, "pc") is None


def test_without_the_fix_module_nothing_starts(env):
    """工作分支上还没有修的模块:起它的命令当场说没起来、对话记录排上;看守进程那一道同样不起、记下原因、锁放掉,
    也不建 worktree。"""
    got = fix_run.start(env.plan(skill="nope", transcripts=["/t/q.jsonl"]))
    assert got.state == "failed" and "还没有修的模块" in got.line and "排上了" in got.line
    assert "排着的对话记录 1 份" in fix_run.resume_reason(env.rounds, "pc")
    rec = _supervise(env, env.plan(skill="nope", transcripts=["/t/a.jsonl"]))
    assert rec["status"] == fix_run.FAILED and "还没有修的模块" in rec["note"]
    assert rec["transcripts"] == ["/t/a.jsonl", "/t/q.jsonl"]
    assert not fix_run.worktree_path(env.main, "fixwt").exists() and fix_run.holder(env.rounds, "pc") is None
    assert "对话记录没交出去" in fix_run.resume_reason(env.rounds, "pc")


def test_lock_busy_stale_and_foreign(env):
    """同一时刻只跑一个:锁在,第二个被挡住、对话记录排上;锁里的进程不在了视为解锁;另一台机器的锁过时不算。"""
    lock = fix_run._Lock.acquire(env.rounds, "pc-20261215T000000.000Z", "pc")
    assert lock is not None and fix_run.holder(env.rounds, "pc")["run"] == "pc-20261215T000000.000Z"
    assert fix_run._Lock.acquire(env.rounds, "pc-20261215T000001.000Z", "pc") is None
    got = fix_run.start(env.plan(transcripts=["/t/b.jsonl"]))
    assert got.state == "busy" and "排上了" in got.line
    assert [w["transcripts"] for w in fix_run._waits(env.rounds)] == [["/t/b.jsonl"]]
    assert fix_run.running_since(env.rounds, "pc") is not None
    assert fix_run.resume_reason(env.rounds, "pc") is None
    lock.release()
    assert fix_run.holder(env.rounds, "pc") is None and fix_run.running_since(env.rounds, "pc") is None
    path = tool_bugs.bug_dir(env.rounds) / fix_run.LOCK_NAME
    now = dt.datetime.now(dt.timezone.utc)
    path.write_text(json.dumps({"run": "x", "machine": "pc", "pid": 999999999, "started": now.isoformat()}))
    assert fix_run.holder(env.rounds, "pc") is None                     # 本机写的、没人持有:进程不在了
    path.write_text(json.dumps({"run": "y", "machine": "upc", "pid": 1, "started": now.isoformat()}))
    assert fix_run.holder(env.rounds, "pc")["machine"] == "upc"
    assert fix_run._Lock.acquire(env.rounds, "pc-20261215T000002.000Z", "pc") is None
    old = now - dt.timedelta(hours=fix_run.FOREIGN_LOCK_HOURS + 1)
    path.write_text(json.dumps({"run": "y", "machine": "upc", "pid": 1, "started": old.isoformat()}))
    assert fix_run.holder(env.rounds, "pc") is None
    lock = fix_run._Lock.acquire(env.rounds, "pc-20261215T000003.000Z", "pc")
    assert lock is not None
    lock.release()


def test_start_detaches_and_a_second_start_is_blocked(env):
    """起它的命令只起一个新会话里的看守进程就返回;它跑着时再起被锁挡住;跑完锁放掉、记成 done。"""
    env.acts(sleep=3, commit=True)
    got = fix_run.start(env.plan(), wait=20)
    assert got.state == "started", got.line
    h = fix_run.holder(env.rounds, "pc")
    assert h["run"] == got.run and os.getsid(h["pid"]) == h["pid"] != os.getsid(0)
    again = fix_run.start(env.plan(), wait=5)
    assert again.state == "busy" and "排上了" not in again.line
    deadline = time.monotonic() + 60
    while fix_run.holder(env.rounds, "pc") is not None and time.monotonic() < deadline:
        time.sleep(0.2)
    rec = _record(env, got.run)
    assert rec["status"] == fix_run.DONE and len(rec["commits"]) == 1


def test_lock_lives_with_claude_and_a_killed_run_unlocks_and_is_settled(env):
    """看守进程单独被杀、claude 还在跑:锁照样算在跑(claude 拿着它);claude 也不在了才算解锁,下一次补比、记成
    interrupted。关进程只按记下的进程号。"""
    env.acts(sleep=60)
    got = fix_run.start(env.plan(transcripts=["/t/k.jsonl"]), wait=20)
    assert got.state == "started", got.line
    deadline = time.monotonic() + 30
    while not _record(env, got.run).get("claude_pid") and time.monotonic() < deadline:
        time.sleep(0.2)
    sup, child = fix_run.holder(env.rounds, "pc")["pid"], _record(env, got.run)["claude_pid"]
    os.kill(sup, 9)
    _gone(sup)
    assert fix_run.holder(env.rounds, "pc") is not None and fix_run.resume_reason(env.rounds, "pc") is None
    os.kill(child, 9)
    _gone(child)
    deadline = time.monotonic() + 20          # 内核放开 flock 可能比进程变成僵尸稍晚(并行跑全量时见过一次)
    while fix_run.holder(env.rounds, "pc") is not None and time.monotonic() < deadline:
        time.sleep(0.1)
    assert fix_run.holder(env.rounds, "pc") is None
    assert "没跑完" in fix_run.resume_reason(env.rounds, "pc")
    assert fix_run.settle(env.rounds, "pc") and _record(env, got.run)["status"] == fix_run.INTERRUPTED
    assert "对话记录没交出去" in fix_run.resume_reason(env.rounds, "pc")


def _gone(pid: int) -> None:
    """等进程号 pid 的进程没了(它是本测试起的子孙进程,收掉僵尸)。"""
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            if os.waitpid(pid, os.WNOHANG)[0] == pid:
                return
        except ChildProcessError:
            pass
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        if Path(f"/proc/{pid}/stat").exists() and Path(f"/proc/{pid}/stat").read_text().split()[2] == "Z":
            return
        time.sleep(0.1)
    raise AssertionError(f"进程 {pid} 还在")


def test_interrupted_run_is_settled_and_its_transcripts_carried(env):
    """看守进程中途死了:下一次(这里是开轮说明前的 settle)照本机留的运行前那份补比,记成 interrupted;
    它的对话记录由下一次运行接着交,排着的也带上。"""
    rid = "pc-20261215T010203.004Z"
    local = env.main / fix_run.LOCAL_DIR / rid
    (local / "before").mkdir(parents=True)
    plan = env.plan(transcripts=["/t/old.jsonl"])
    (local / "plan.json").write_text(json.dumps(fix_run.asdict(plan)))
    m = fix_run.copy_annotations(env.real, [local / "before"])
    (local / "before.json").write_text(json.dumps(m))
    fix_run._write_record(env.rounds, {**fix_run._new_record(env.rounds, plan, rid, local), "pid": 999999999})
    (tool_bugs.bug_dir(env.rounds) / fix_run.LOCK_NAME).write_text(json.dumps({"run": rid, "machine": "pc"}))
    (env.real / B2).unlink()
    assert "没跑完" in fix_run.resume_reason(env.rounds, "pc")
    assert "先补起" in fix_run.status_line(env.rounds, "pc")
    notes = fix_run.settle(env.rounds, "pc")
    rec = _record(env, rid)
    assert rec["status"] == fix_run.INTERRUPTED and rec["tainted"]["batches"] == [B2[:-5]] and notes
    assert (tool_bugs.bug_dir(env.rounds) / fix_run.LOCK_NAME).read_text() == ""
    assert fix_run.holder(env.rounds, "pc") is None
    fix_run._queue(env.rounds, env.plan(transcripts=["/t/queued.jsonl"]))
    env.acts()
    new = _supervise(env, env.plan(transcripts=["/t/new.jsonl"]), "pc-20261215T020203.004Z")
    assert new["transcripts"] == ["/t/new.jsonl", "/t/queued.jsonl", "/t/old.jsonl"]
    assert new["carried_runs"] == [rid] and len(new["taken_waits"]) == 1
    assert _record(env, rid)["carried_by"] == new["id"] and fix_run._waits(env.rounds) == []
    assert fix_run.resume_reason(env.rounds, "pc") is None


def test_open_round_defers_start_and_resume(env):
    """开着的轮(定格到交还)里不起、不补起:交还时连同这一轮的对话记录一起起;交还之后照常。"""
    tool_bugs.record_said(env.rounds, rnd="new_step/2026-12-15-1", step="第 3 步", quotes=["这里不对"], machine="pc")
    d = env.rounds / "new_step"
    d.mkdir(parents=True)
    (d / "2026-12-15-1.json").write_text("{}\n")
    got = fix_run.start(env.plan(transcripts=["/t/r.jsonl"]))
    assert got.state == "deferred" and "new_step/2026-12-15-1.json" in got.line and fix_run._waits(env.rounds) == []
    assert fix_run.resume_reason(env.rounds, "pc") is None
    assert "有开着的轮(new_step/2026-12-15-1.json),交还时起" in fix_run.status_line(env.rounds, "pc")
    (d / "2026-12-15-1.handback.md").write_text("交还\n")
    assert fix_run.resume_reason(env.rounds, "pc") == "没修完的毛病 1 条"


def test_resume_reason_counts_open_bugs(env):
    """有没修完的毛病、又没有运行在跑 → 要补起;只修好了的不算。"""
    assert fix_run.resume_reason(env.rounds, "pc") is None
    tool_bugs.record_said(env.rounds, rnd="new_step/2026-12-11-1", step="两轮之间", quotes=["这里不对"], machine="pc")
    assert fix_run.resume_reason(env.rounds, "pc") == "没修完的毛病 1 条"
    assert fix_run.status_line(env.rounds, "pc").startswith("修的运行:没在跑;没修完的毛病 1 条 → 先补起")


def test_opening_brief_gets_the_run(env, tmp_path):
    """开轮说明(tool_fixes.py brief)照运行记录单列改了或没了的那几批,并告诉会话运行前那份在哪。"""
    env.acts(change=[B1])
    rec = _supervise(env, env.plan())
    adir = tmp_path / "empty-annotations"
    adir.mkdir()
    r = subprocess.run([sys.executable, str(_SKILL / "tool_fixes.py"), "brief", "new_step", "--no-fetch",
                        "--annotation-dir", str(adir), "--repo", str(env.main), "--rounds-dir", str(env.rounds)],
                       capture_output=True, text=True, cwd=_SKILL.parents[3])
    assert r.returncode == 0, r.stdout + r.stderr
    told, mine = r.stdout.split("——给你——")
    assert "修的时候你的标注里改了或没了这几批" in told and "要不要照运行前的样子恢复由你定" in told
    assert str(fix_run.kept_dir(env.rounds, rec)) in mine
    assert fix_run.restore_notes(env.rounds, [rec], None) == []


@pytest.mark.parametrize("argv", [["start"], ["start", "--transcript", "/t/a.jsonl"], ["resume"], ["status"], []])
def test_the_command_is_stopped(env, argv, capsys):
    """后台自动修停了:拿着旧规矩的会话照旧来跑,只打印已停用和现在怎么办,以 0 退出(不当成工具出错去绕)。"""
    cli = _load("fix_run")
    assert cli.main(argv) == 0
    assert capsys.readouterr().out == cli.STOPPED + "\n" and cli.STOPPED.startswith("已停用：")


@pytest.mark.parametrize("argv", [["brief", "new_step"], ["apply", "x"], ["status"], ["revert"],
                                  ["decline", "x", "--said", "不要"]])
def test_the_merge_command_is_stopped_outside_trials(argv, capsys):
    """念说明、合修好的那条命令同样停了:平时跑(试跑参数没给全)只打印已停用,不说「还在修」、什么也不碰。"""
    cli = _load("tool_fixes")
    for extra in ([], ["--rounds-dir", "/nonexistent"]):
        assert cli.main([*argv, *extra]) == 0
        assert capsys.readouterr().out == cli.STOPPED + "\n"


_SKILL = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"annotation_round_{name}_fix_run", _SKILL / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- 写之前拒(第 ③ 道)

_SCRIPT = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/write_definition.py"
_spec = importlib.util.spec_from_file_location("annotation_round_write_definition_fix_run", _SCRIPT)
write_definition = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(write_definition)


def _listing(adir: Path) -> list[str]:
    return sorted(p.name for p in adir.iterdir())


def test_marked_write_to_real_annotations_is_refused(tmp_path, monkeypatch):
    """带着修的运行的标记,经写定义的脚本把标注目录指到真标注(绝对路径、相对路径、软链)→ 拒、目录里没有新文件;
    指到副本照常写;不带标记的同一调用照常写进。"""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    real = tmp_path / "real"
    real.mkdir()
    cfg = {"annotation_dir": str(real), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "旧"}}])
    rounds = tmp_path / "rounds"
    talk = H.transcript(tmp_path / "talk.jsonl", [("2026-12-14", "新的说法")])
    qid = H.approved(cfg, rounds, "pattern", "p", "新的说法", sources=["对话 2026-12-14「新的说法」"], transcripts=[talk])
    args = ["p", "--question", qid, "--rounds-dir", str(rounds), "--write"]
    (tmp_path / "link").symlink_to(real)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(store.FIX_RUN_ENV, str(real))
    files = _listing(real)
    for where in (str(real), "real", "./link", str(tmp_path / "link")):
        code, out = _run_script([*args, "--annotation-dir", where], cfg)
        assert code == 1 and "没写：修的运行不写他的真标注" in out, (where, out)
        assert _listing(real) == files
    with pytest.raises(store.FixRunRefused):
        sub = real / "sub"
        sub.mkdir()
        store.append_batch({"annotation_dir": str(sub), "machine": "pc"},
                           [{"kind": "pattern", "id": "q", "base": None, "value": {"name": "q", "definition": "x"}}])
    sub.rmdir()
    monkeypatch.delenv(store.FIX_RUN_ENV)
    code, out = _run_script([*args, "--annotation-dir", "real"], cfg)
    assert code == 0 and "已写入批次文件" in out, out
    assert len(_listing(real)) == len(files) + 1


def test_marked_write_to_a_copy_goes_through(tmp_path, monkeypatch):
    """标记只拦真标注:修的 worktree 里的副本照常写。"""
    real, copy = tmp_path / "real", tmp_path / "copy"
    real.mkdir()
    copy.mkdir()
    monkeypatch.setenv(store.FIX_RUN_ENV, str(real))
    name = store.append_batch({"annotation_dir": str(copy), "machine": "pc"},
                              [{"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "x"}}])
    assert (copy / name).exists() and _listing(real) == []


def _run_script(argv, cfg) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = write_definition.main(list(argv), cfg=cfg)
    return code, buf.getvalue()
