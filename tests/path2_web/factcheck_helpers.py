"""测试里摆题、贴说明用的事实核对结果:真流程里核对员照稿写一份,这里替它写一份「核过、对的」(path2_web/annotation/
factcheck.py 的格式),只给不测事实核对本身的测试用。测闸本身的在 test_annotation_factcheck.py。"""
from __future__ import annotations

import itertools
from pathlib import Path
from typing import Callable, Mapping, Sequence

from path2_web.annotation import factcheck as FC
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA


def vouch(rounds_dir: Path, pattern: str, content: Mapping, *, kind: str = "question", findings=("核过、对的：都对",),
          name: str = "vouch") -> list[Path]:
    """在轮次目录 <pattern>/factcheck/ 里写一份核对结果(一节,节首是这一份的指纹),返回 [结果路径]。题经
    questions.checked_content 补上缺省的 type。findings 是各行结论(不带「- 」)。同名文件已有就往后接一节。"""
    body = Q.checked_content(content) if kind == "question" else dict(content)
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


_HOLDS = itertools.count(1)


def _hold_and_vouch(main: Callable, argv: Sequence[str], rounds_dir: Path, tmp: Path):
    """带 --hold 写稿;写成了就替核对员核过。返回 (退出码, 稿, 核对结果)。"""
    hold = Path(tmp) / f"hold-{next(_HOLDS)}.json"
    code = main([*argv, "--hold", str(hold)])
    if code != 0:
        return code, None, None
    h = FC.read_hold(hold)
    return 0, hold, vouch(rounds_dir, h.pattern, h.content, kind=h.kind)


def cli_place(main: Callable, argv: Sequence[str], rounds_dir: Path, tmp: Path) -> int:
    """命令行摆一道要核的题(questions.py place):带 --hold 写稿、替核对员核过、再 --from 摆。返回退出码(稿没写成就是
    写稿那一步的)。argv 是不带 --hold 时摆这道题的参数。"""
    code, hold, res = _hold_and_vouch(main, argv, rounds_dir, tmp)
    if code != 0:
        return code
    adir = [x for f, v in zip(argv, argv[1:]) if f == "--annotation-dir" for x in (f, v)]
    return main(["place", argv[1], "--from", str(hold), "--factcheck", str(res[0]), "--rounds-dir", str(rounds_dir), *adir])


def cli_post(main: Callable, argv: Sequence[str], rounds_dir: Path, tmp: Path, common: Sequence[str] = ()) -> int:
    """命令行贴一条说明(remarks.py write / remark):带 --hold 写稿、替核对员核过、再 post 贴。common 是 post 也要带的
    试跑参数(--annotation-dir、--mapping 等;--rounds-dir 由这里带)。返回退出码。"""
    code, hold, res = _hold_and_vouch(main, argv, rounds_dir, tmp)
    if code != 0:
        return code
    return main(["post", argv[1], "--from", str(hold), "--factcheck", str(res[0]), "--rounds-dir", str(rounds_dir),
                 *common])
