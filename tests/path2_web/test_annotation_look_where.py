"""annotation-round 的 look.py:where 格子上的 ✗ 打在让整条条件没过的那一片上。

取反的条件内层成立才打 ✗;「任一」的几片全不成立才打 ✗;整条过了的一个 ✗ 都不打。
"""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

from path2.dag import where as W

_LOOK = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/look.py"
_spec = importlib.util.spec_from_file_location("annotation_round_look", _LOOK)
look = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(look)


def _cells(fn, **fields):
    """一条 where 在一个事件上的 (表头, 格子)。"""
    return look._where_cells([("n", "c", fn)], {"n": SimpleNamespace(**fields)})


def test_not_marks_when_inner_holds():
    fn = W.not_(W.attr("dump", ">=", 0.7))
    assert _cells(fn, dump=1.2)[1] == ["1.2 ✗"]          # 内层成立 → 取反不过
    assert _cells(fn, dump=0.5)[1] == ["0.5"]            # 内层不成立 → 取反过了
    assert _cells(fn, dump=None)[1] == ["None"]          # None 判内层不成立 → 过了


def test_or_marks_only_when_all_fail():
    fn = W.any(W.attr("rise", "<", 3), W.attr("days", ">=", 5))
    assert _cells(fn, rise=5.0, days=5)[1] == ["5", "5"]          # 一片成立就够,另一片不打 ✗
    assert _cells(fn, rise=5.0, days=1)[1] == ["5 ✗", "1 ✗"]      # 全不成立 → 都打


def test_nested_groups_are_numbered():
    fn = W.any(W.attr("a", ">", 0), W.all(W.attr("b", ">", 0), W.attr("c", ">", 0)))
    head, cells = _cells(fn, a=-1, b=1, c=-1)
    assert [h.split(": ", 1)[1].split(" ")[0] for h in head] == ["任一1:a", "任一2:b", "任一2:c"]
    assert cells == ["-1 ✗", "1", "-1 ✗"]                 # 第 2 片里只有 c 拖后腿


def test_not_over_and():
    fn = W.not_(W.all(W.attr("x", ">", 0), W.attr("y", ">", 0)))
    head, cells = _cells(fn, x=1, y=1)
    assert all(": 取反(全部):" in h for h in head)
    assert cells == ["1 ✗", "1 ✗"]                        # 两片都成立 → 取反不过,两片都打
    assert _cells(fn, x=1, y=-1)[1] == ["1", "-1"]        # 有一片不成立 → 取反过了
