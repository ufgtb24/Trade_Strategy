"""note 的行(path2_web/annotation/note_lines.py):按换行数行号、旧写法的多行 note 逐行列、一行的指纹、行号指着的那一行
在不在。账本里记的读法(<记录编号>/<行号> #<指纹>)靠它们核对得上、点出过时。"""
from __future__ import annotations

from path2_web.annotation.note_lines import line_mark, line_problem, note_lines, old_note_lines


def test_note_lines_and_marks():
    """note 按换行数行号,空白行占号、不列出,不认用户自己写的「1.」;只有旧写法的多行 note 逐行列;指纹去掉首尾空白、
    6 位;行号指着没字的行或超出时说清有字的是哪几行。"""
    assert note_lines("阶跃后回撤太多\n  \n才经历漫长阴跌") == [(1, "阶跃后回撤太多"), (3, "才经历漫长阴跌")]
    assert note_lines("2. 先写的第二句\n1. 后写的第一句")[0] == (1, "2. 先写的第二句")
    assert note_lines(None) == [] and note_lines("") == []
    assert line_mark(" 持续阴跌 ") == line_mark("持续阴跌") != line_mark("持续阴跌。") and len(line_mark("x")) == 6
    assert old_note_lines({"note": "a\nb"}) == [(1, "a"), (2, "b")]
    assert old_note_lines({"note": "a"}) == [] and old_note_lines({"note": "a\nb", "lines": [{"body": ["a"]}]}) == []
    assert line_problem("f-pc-1", "a\n\nb", 3) is None
    assert line_problem("f-pc-1", "a\n\nb", 2) == "f-pc-1 的 note 没有第 2 行(有字的行是第 1、3 行;按换行数,只有一行的是 1)"
