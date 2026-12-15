"""测试里摆题、贴说明用的事实核对结果:真流程里核对员照稿写一份,这里替它写一份「核过、对的」(path2_web/annotation/
factcheck.py 的格式),只给不测事实核对本身的测试用。测闸本身的在 test_annotation_factcheck.py。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from path2_web.annotation import factcheck as FC
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA


def vouch(rounds_dir: Path, pattern: str, content: Mapping, *, kind: str = "question", findings=("核过、对的：都对",),
          name: str = "vouch") -> list[Path]:
    """在轮次目录 <pattern>/factcheck/ 里写一份核对结果(一节,节首是这一份的指纹),返回 [结果路径]。题照摆题时的口径
    补上缺省的 type。findings 是各行结论(不带「- 」)。同名文件已有就往后接一节。"""
    body = {"type": "buy", **content} if kind == "question" else dict(content)
    folder = FC.folder(rounds_dir, pattern)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.md"
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    lines = [FC.mark(FC.stamp(kind, pattern, body)), *[f"- {x}" for x in findings], ""]
    path.write_text(old + "\n".join(lines) + "\n", encoding="utf-8")
    return [path]


def placed(rounds_dir: Path, pattern: str, question: Mapping, **kw) -> dict:
    """先替它核过再摆(questions.place)。"""
    return Q.place(rounds_dir, pattern, question, factcheck=vouch(rounds_dir, pattern, question), **kw)


def written(rounds_dir: Path, pattern: str, draft: Mapping, f, **kw) -> dict:
    """先替它核过再写说明(remarks.write)。"""
    return RA.write(rounds_dir, pattern, draft, f, factcheck=vouch(rounds_dir, pattern, draft, kind="remark"), **kw)
