"""重放脚本(.claude/skills/annotation-round/scripts/replay.py)里不建 checkout 的那几样:标注副本取哪些批次、
轮次目录放哪些文件、比之前的替换、「没走到实质内容」的认法、round 文件逐键比、护栏的清单比对、一步两边怎么判。

建临时 checkout、uv sync、真跑两份代码这一整条由实跑验收(票的证据),不在单元测试里跑:一次要几分钟、要
真标注与真轮次目录。
"""
from __future__ import annotations

import importlib.util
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


def test_steps_table_matches_run_round():
    """STEPS 里的每个键都是 _run_round 会写的步骤(防改了一边忘了另一边)。"""
    src = (ROOT / ".claude/skills/annotation-round/scripts/replay.py").read_text(encoding="utf-8")
    for key, _title in replay.STEPS:
        assert f'"{key}"' in src.split("def _run_round", 1)[1], key
