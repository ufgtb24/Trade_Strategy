"""重放脚本(.claude/skills/annotation-round/scripts/replay.py)里不建 checkout 的那几样:标注副本取哪些批次、
轮次目录放哪些文件、比之前的替换、「没走到实质内容」的认法、round 文件逐键比、护栏的清单比对、一步两边怎么判。

建临时 checkout、uv sync、真跑两份代码这一整条由实跑验收(票的证据),不在单元测试里跑:一次要几分钟、要
真标注与真轮次目录。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "annotation_replay", ROOT / ".claude/skills/annotation-round/scripts/replay.py")
replay = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = replay          # dataclass 要从 sys.modules 找到所在模块
_spec.loader.exec_module(replay)


def test_asof_batches_takes_only_seen_machines_up_to_their_seq():
    names = ["pc-20261104T020512.326Z-1.json", "pc-20261104T020513.939Z-2.json", "pc-20261104T020516.131Z-3.json",
             "upc-20261206T050941.695Z-1.json", "lab-20261206T050941.695Z-1.json", ".stignore", "pc-notes.txt"]
    assert replay.asof_batches(names, {"pc": 2, "upc": 1}) == [
        "pc-20261104T020512.326Z-1.json", "pc-20261104T020513.939Z-2.json", "upc-20261206T050941.695Z-1.json"]
    # 序号按数比,不按字符串比:第 10 批不因为「10」<「9」而混进 seen=9
    assert replay.asof_batches(["pc-20261104T020512.326Z-10.json", "pc-20261104T020512.326Z-9.json"],
                               {"pc": 9}) == ["pc-20261104T020512.326Z-9.json"]


def test_round_files_and_dated_until():
    names = ["2026-11-16-1.json", "2026-11-16-1.plan.md", "2026-11-16-10.json", "2026-11-16-2.report.md"]
    assert replay.round_files(names, "2026-11-16-1") == ["2026-11-16-1.json", "2026-11-16-1.plan.md"]
    assert replay.dated_until("2026-11-18-32dd64edf923d266.yaml", "2026-11-19")
    assert replay.dated_until("2026-11-19.json", "2026-11-19")
    assert not replay.dated_until("2026-12-01.json", "2026-11-19")
    assert not replay.dated_until("README.md", "2026-11-19")


def test_normalize_masks_todays_times():
    """两边各记跑的那一秒(round 文件的 backlog.at):今天的时刻写成 <today>T<time>,别的日子的时刻照留。"""
    import datetime as dt
    today = dt.date.today().isoformat()
    utc = dt.datetime.now(dt.timezone.utc).date().isoformat()
    text = f'"at": "{today}T11:30:18Z", "x": "{utc}T23:59:59.123Z", "old": "2026-11-16T08:00:00Z"'
    assert replay.normalize(text, [], today) == ('"at": "<today>T<time>", "x": "<today>T<time>", '
                                                 '"old": "2026-11-16T08:00:00Z"')


def test_round_key_orders_tenth_round_after_ninth():
    stems = ["2026-11-16-10", "2026-11-16-9", "2026-11-15-1"]
    assert sorted(stems, key=replay.round_key) == ["2026-11-15-1", "2026-11-16-9", "2026-11-16-10"]


def test_normalize_paths_today_and_durations():
    subs = [("/tmp/x/A-1", "<checkout>"), ("/tmp/x", "<tmp>")]
    text = "读 /tmp/x/A-1/outputs/r.json;临时 /tmp/x/w;2026-12-14-1.json;1 failed, 87 passed in 0.69s"
    assert replay.normalize(text, subs, "2026-12-14") == (
        "读 <checkout>/outputs/r.json;临时 <tmp>/w;<today>-1.json;1 failed, 87 passed in <t>s")


@pytest.mark.parametrize("rc,text,hollow", [
    (0, "处理清单漏项：通过\n", False),
    (1, "走完：没通过，3 项\n- …\n", False),
    (1, "\n读不出：还没有存下的报告\n", True),
    (1, "定格没做成：round 文件已存在\n", True),
    (1, "算不出：app new_step 的 mapping.yaml 没写基准 node\n", True),
    (2, "usage: check.py [-h]\n", True),
    (1, "Traceback (most recent call last):\n  ValueError: x\n", True),
    (None, "超时", True),
])
def test_is_hollow(rc, text, hollow):
    assert replay.is_hollow(rc, text) is hollow


def test_json_diff_lists_key_paths():
    a = {"buys": {"AAA": {"dates": [1, 2]}, "BBB": {}}, "x": 1}
    b = {"buys": {"AAA": {"dates": [1, 3]}}, "x": 1, "y": 2}
    assert replay.json_diff(a, b) == [("buys.AAA.dates[1]", 2, 3), ("buys.BBB", {}, "<没有>"), ("y", "<没有>", 2)]
    assert replay.json_diff({"l": [1]}, {"l": [1, 2]}) == [("l", [1], [1, 2])]


def test_listing_change_separates_changed_from_added(tmp_path):
    (tmp_path / "a.json").write_text("1")
    (tmp_path / "b.json").write_text("2")
    before = replay.listing(tmp_path)
    (tmp_path / "a.json").write_text("11")
    (tmp_path / "b.json").unlink()
    (tmp_path / "c.json").write_text("3")
    changed, added = replay.listing_change(before, replay.listing(tmp_path))
    assert changed == ["a.json", "b.json"] and added == ["c.json"]


def _step(key, rc=0, out="", **kw):
    r = replay.StepResult(key, rc, out, **kw)
    r.hollow = replay.is_hollow(rc, out)
    return r


def test_compare_step_verdicts():
    sa, sb = [("/w/A", "<checkout>")], [("/w/B", "<checkout>")]
    same = replay.compare_step("R", "plan", _step("plan", 1, "没通过 /w/A/x"), _step("plan", 1, "没通过 /w/B/x"),
                               sa, sb, "2026-12-14")
    assert same == ("一样", [])
    hollow = replay.compare_step("R", "amend", _step("amend", 1, "读不出：x"), _step("amend", 1, "读不出：x"),
                                 sa, sb, "2026-12-14")
    assert hollow == ("一样(两边都没走到实质内容)", [])
    verdict, found = replay.compare_step("R", "legacy", _step("legacy", 0, "共 4 条\n1. a"),
                                         _step("legacy", 0, "没有上一份改版报告"), sa, sb, "2026-12-14")
    assert verdict == "不一样" and [f.item for f in found] == ["输出"]
    skipped = replay.compare_step("R", "pool", replay.StepResult("pool", skipped="没带"),
                                  replay.StepResult("pool", skipped="没带"), sa, sb, "2026-12-14")
    assert skipped == ("跳过", [])


def test_compare_step_round_file_ignores_code_version_and_today():
    ja = {"snapshot": {"at": "2026-12-14", "seen": {"pc": 1}}, "code_version": {"skill": {"commit": "a"}},
          "buys": {"AAA": [1]}}
    jb = {"snapshot": {"at": "2026-12-14", "seen": {"pc": 1}}, "code_version": {"skill": {"commit": "b"}},
          "buys": {"AAA": [1]}}
    a, b = _step("freeze"), _step("freeze")
    a.round_json, b.round_json = ja, jb
    assert replay.compare_step("R", "freeze", a, b, [], [], "2026-12-14") == ("一样", [])
    b.round_json = {**jb, "buys": {}}
    verdict, found = replay.compare_step("R", "freeze", a, b, [], [], "2026-12-14")
    assert verdict == "不一样" and found[0].item == "round 文件" and found[0].lines[0].startswith("buys.AAA:")


def test_compare_step_round_file_ignores_backlog_wall_clock():
    """backlog.at 是定格时的墙钟时刻:两边在不同的秒跑完就不同,不算不一样;backlog 里别的键照比。"""
    ja = {"snapshot": {"at": "2026-12-14"}, "backlog": {"at": "2026-12-14T10:00:01Z", "todos": []}}
    jb = {"snapshot": {"at": "2026-12-14"}, "backlog": {"at": "2026-12-14T10:00:09Z", "todos": []}}
    a, b = _step("freeze"), _step("freeze")
    a.round_json, b.round_json = ja, jb
    assert replay.compare_step("R", "freeze", a, b, [], [], "2026-12-14") == ("一样", [])
    b.round_json = {**jb, "backlog": {**jb["backlog"], "todos": ["t-1"]}}
    verdict, found = replay.compare_step("R", "freeze", a, b, [], [], "2026-12-14")
    assert verdict == "不一样" and found[0].lines[0].startswith("backlog.todos")


def test_handback_runs_with_the_post_round_ledger():
    """交还前的检查在换上走完后的账本之后、更正后的核对之前跑(它比定格前的 mapping 原样与现在的账本认这一轮改了哪条)。"""
    src = (ROOT / ".claude/skills/annotation-round/scripts/replay.py").read_text(encoding="utf-8")
    body = src.split("def _run_round", 1)[1].split("\ndef ", 1)[0]
    i_ledger, i_hb, i_amend = (body.index(x) for x in ("shutil.copy2(ledger", 'step("handback"', 'step("amend"'))
    assert i_ledger < i_hb < i_amend
    assert [k for k, _t in replay.STEPS].index("handback") == [k for k, _t in replay.STEPS].index("finish") + 1


def test_steps_table_matches_run_round():
    """STEPS 里的每个键都是 _run_round 会写的步骤(防改了一边忘了另一边)。"""
    src = (ROOT / ".claude/skills/annotation-round/scripts/replay.py").read_text(encoding="utf-8")
    for key, _title in replay.STEPS:
        assert f'"{key}"' in src.split("def _run_round", 1)[1], key


# ───────── 代码版本的写法、每一轮怎么摆副本(临时 git 仓库与临时目录,不建 checkout、不跑代码) ─────────
def _git(cwd, *args):
    import subprocess
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                   capture_output=True)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q")
    (r / "a.txt").write_text("1")
    _git(r, "add", "a.txt")
    _git(r, "commit", "-q", "-m", "c1")
    return r


def _head(r):
    import subprocess
    return subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_resolve_spec_revision_directory_and_round(repo, tmp_path):
    head = _head(repo)
    cs = replay.resolve_spec("HEAD", repo, None)                  # 不给 here:在源仓库里解析
    assert cs.commit == head and cs.overlay_dir is None and cs.repo == repo
    other = tmp_path / "other"                                    # 当前目录在另一个仓库里:HEAD 是那个仓库的
    other.mkdir()
    _git(other, "init", "-q")
    (other / "b.txt").write_text("2")
    _git(other, "add", "b.txt")
    _git(other, "commit", "-q", "-m", "c2")
    cs = replay.resolve_spec("HEAD", repo, None, here=other)
    assert cs.commit == _head(other) != head and cs.repo == other
    cs = replay.resolve_spec("HEAD", repo, None, here=tmp_path)   # 当前目录不在 git 仓库里:退回源仓库
    assert cs.commit == head and cs.repo == repo
    cs = replay.resolve_spec(str(repo), tmp_path, None)          # 目录:取它的 HEAD,另带没提交的改动,从它的仓库 clone
    assert cs.commit == head and cs.overlay_dir == repo and cs.repo == repo
    with pytest.raises(replay.Refused, match="没有 code_version"):
        replay.resolve_spec("round", repo, {"snapshot": {}})
    cv = {"skill": {"commit": head, "dirty": [".claude/skills/annotation-round/SKILL.md", "path2_apps/x/mapping.yaml"]},
          "session": {"commit": head, "dirty": ["path2_web/a.py", "notes.txt"]}}
    cs = replay.resolve_spec("round", repo, {"code_version": cv})
    assert cs.commit == head
    assert cs.notes and ".claude/skills/annotation-round/SKILL.md" in cs.notes[0] and "path2_web/a.py" in cs.notes[0]
    assert "mapping.yaml" not in cs.notes[0] and "notes.txt" not in cs.notes[0]
    with pytest.raises(replay.Refused, match="不一致"):
        replay.resolve_spec("round", repo, {"code_version": {"skill": {"commit": head}, "session": {"commit": "f" * 40}}})
    with pytest.raises(replay.Refused, match="认不出"):
        replay.resolve_spec("no-such-rev", repo, None)


def test_prepare_round_lays_out_asof_copy(tmp_path):
    src, root = tmp_path / "src", tmp_path / "co"
    ann = src / "annotations"
    ann.mkdir(parents=True)
    for n in ("pc-20261104T020512.326Z-1.json", "pc-20261104T020513.939Z-2.json", "upc-20261206T050941.695Z-1.json"):
        (ann / n).write_text("{}")
    rd = src / "outputs/annotation_rounds/new_step"
    (rd / "pool").mkdir(parents=True)
    for n in ("2026-11-16-1.json", "2026-11-16-1.report.md", "2026-11-19-1.json", "2026-11-19-1.mapping-before.yaml",
              "2026-11-19-1.plan.md", "2026-12-11-1.json", "notes.md"):
        (rd / n).write_text(n)
    (rd / "pool/2026-11-18-aa.yaml").write_text("p")
    (rd / "pool/2026-12-02-bb.yaml").write_text("p")
    (root / "path2_apps/new_step").mkdir(parents=True)
    (root / "path2_apps/new_step/mapping.yaml").write_text("code's own")
    (root / "annotations").symlink_to(ann)                  # 像 worktree 准备那样的软链:必须换成真目录
    case = replay.RoundCase("new_step", "2026-11-19-1", {"app_id": "new_step", "snapshot": {"seen": {"pc": 1}}},
                            ["2026-11-16-1"], "2026-12-11-1", False)
    co = replay.Checkout(root, replay.CodeSpec("HEAD", "0" * 40), src)
    assert replay._prepare_round(co, case) == []
    assert not (root / "annotations").is_symlink()
    assert sorted(p.name for p in (root / "annotations").iterdir()) == ["pc-20261104T020512.326Z-1.json"]
    assert sorted(p.name for p in ann.iterdir()) == ["pc-20261104T020512.326Z-1.json", "pc-20261104T020513.939Z-2.json",
                                                     "upc-20261206T050941.695Z-1.json"]   # 真标注一个不少
    dst = root / "outputs/annotation_rounds/new_step"
    assert sorted(p.name for p in dst.iterdir() if p.is_file()) == ["2026-11-16-1.json", "2026-11-16-1.report.md"]
    assert [p.name for p in (dst / "pool").iterdir()] == ["2026-11-18-aa.yaml"]
    assert (root / "path2_apps/new_step/mapping.yaml").read_text() == "2026-11-19-1.mapping-before.yaml"
    # 走完那几步的账本:下一轮的 mapping-before;下一轮没有它时取源仓库里这个 app 现在的 mapping.yaml
    ledger, why = replay._post_ledger(co, case)
    assert ledger == src / "path2_apps/new_step/mapping.yaml" and "现在的 mapping.yaml" in why
    (rd / "2026-12-11-1.mapping-before.yaml").write_text("after")
    ledger, why = replay._post_ledger(co, case)
    assert ledger == rd / "2026-12-11-1.mapping-before.yaml"


def test_rounds_closed_by_a_handback_run_their_closing_steps(tmp_path):
    """新流程的一轮走完只留交还记录 .handback.md:也算走完,走完那几步(含交还前的检查)照跑;这一轮的交还记录与记号
    .steps.yaml 等交还前的检查跑完才放进副本(放早了,定格后的状态与检查都把这一轮当成已交还)。"""
    rd = tmp_path / "outputs/annotation_rounds/p"
    rd.mkdir(parents=True)
    for stem in ("2026-12-20-1", "2026-12-21-1", "2026-12-22-1"):
        (rd / f"{stem}.json").write_text(json.dumps({"pattern": "p", "snapshot": {"seen": {}}}))
    (rd / "2026-12-20-1.report.md").write_text("旧流程")
    (rd / "2026-12-21-1.handback.md").write_text("改了 1 处。")
    assert [(c.stem, c.closed) for c in replay.discover_rounds(tmp_path, "p")] == [
        ("2026-12-20-1", True), ("2026-12-21-1", True), ("2026-12-22-1", False)]
    body = (ROOT / ".claude/skills/annotation-round/scripts/replay.py").read_text(encoding="utf-8")
    body = body.split("def _run_round", 1)[1].split("\ndef ", 1)[0]
    later = body[body.index("later = {"):body.index("}\n", body.index("later = {"))]
    assert '{stem}.handback.md' in later and '{stem}.steps.yaml' in later
    assert body.index('step("handback"') < body.index('[f"{stem}.after.md", f"{stem}.handback.md", f"{stem}.steps.yaml",')


def test_changed_count_travels_with_its_round(tmp_path):
    """交还时存的改了几处(.changed.yaml,GET /progress 读)随那一轮拷:前几轮的进副本;这一轮的同交还记录一样等交还前的
    检查跑完才放进去。"""
    src, root = tmp_path / "src", tmp_path / "co"
    (src / "annotations").mkdir(parents=True)
    rd = src / "outputs/annotation_rounds/p"
    rd.mkdir(parents=True)
    for n in ("2026-12-20-1.json", "2026-12-20-1.handback.md", "2026-12-20-1.changed.yaml", "2026-12-21-1.json",
              "2026-12-21-1.handback.md", "2026-12-21-1.changed.yaml"):
        (rd / n).write_text(n)
    root.mkdir()
    case = replay.RoundCase("p", "2026-12-21-1", {"app_id": None, "snapshot": {"seen": {}}}, ["2026-12-20-1"], None,
                            True)
    replay._prepare_round(replay.Checkout(root, replay.CodeSpec("HEAD", "0" * 40), src), case)
    assert sorted(p.name for p in (root / "outputs/annotation_rounds/p").iterdir()) == [
        "2026-12-20-1.changed.yaml", "2026-12-20-1.handback.md", "2026-12-20-1.json"]
    body = (ROOT / ".claude/skills/annotation-round/scripts/replay.py").read_text(encoding="utf-8")
    body = body.split("def _run_round", 1)[1].split("\ndef ", 1)[0]
    later = body[body.index("later = {"):body.index("}\n", body.index("later = {"))]
    assert '{stem}.changed.yaml' in later
    after = body[body.index('step("handback"'):]
    assert '{stem}.changed.yaml' in after[:after.index('step("amend"')]


def test_checkout_guard_refuses_link_into_source(tmp_path):
    src, root = tmp_path / "src", tmp_path / "co"
    (src / "annotations").mkdir(parents=True)
    root.mkdir()
    (root / "annotations").symlink_to(src / "annotations")
    co = replay.Checkout(root, replay.CodeSpec("HEAD", "0" * 40), src)
    with pytest.raises(replay.Refused, match="软链"):
        co.guard()


def _args(**kw):
    import argparse
    base = dict(pattern="p", a="HEAD", b="HEAD", brief=False, max_lines=60, save=None, out=None, keep=False)
    return argparse.Namespace(**{**base, **kw})


def _outcome(tmp_path, guard1_status="", added=None, changed=False):
    g0 = {"annotations": {"pc-1.json": (1, 1)}, "rounds": {}, "status": ""}
    g1 = {"annotations": {"pc-1.json": (1, 2 if changed else 1), **(added or {})}, "rounds": {}, "status": guard1_status}
    return replay.Outcome(tmp_path / "src", [], {}, {}, g0, g1, "2026-12-14", tmp_path / "work", 1.0)


def test_report_guard_exit_codes(tmp_path, capsys):
    assert replay._report(_args(), _outcome(tmp_path)) == 0
    # 真标注里已有的文件变了:以 2 退出(标注只追加,不会是别人正常写的)
    assert replay._report(_args(), _outcome(tmp_path, changed=True)) == 2
    capsys.readouterr()
    # 主目录工作区前后不一样、多出来的批次:逐个列出,不改退出码(可能是同时开着的一轮、页面上新标的)
    assert replay._report(_args(), _outcome(tmp_path, guard1_status="?? new.txt\n")) == 0
    assert "?? new.txt" in capsys.readouterr().out
    assert replay._report(_args(), _outcome(tmp_path, added={"pc-2.json": (1, 2)})) == 0
    assert "期间多出来的批次 pc-2.json" in capsys.readouterr().out


def test_report_brief_masks_paths(tmp_path, capsys):
    d = tmp_path / "wt"
    d.mkdir()
    replay._report(_args(a=str(d), brief=True, save=str(tmp_path / "saved")), _outcome(tmp_path))
    out = capsys.readouterr().out
    assert str(tmp_path / "saved") not in out
    assert str(d) not in out and str(tmp_path / "src") not in out and "<目录 A>" in out and "<source>" in out
