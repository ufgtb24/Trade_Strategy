"""票 24:拿新代码的「发给他的字先查内部词」(path2_web/annotation/internal_words.py)在旧 4 轮的改版报告上真跑一遍,
看旧代码走完时拦的「「引用读成了什么」正文里有内部编号」那一类,新代码的查法拦不拦得到。

    cd <新代码的 checkout> && uv run python <本文件> <放旧报告的目录>

<放旧报告的目录> 里是 `<轮>.report.md`(从主目录的轮次目录拷出来的副本,只读)。每一轮一行:
    <轮> <「引用读成了什么」一节的正文里查到的记录编号个数> <编号,逗号分隔>
正文按旧检查的口径取:去掉 <!-- … --> 注释(旧规矩让给检查核的编号写进注释)。只打印编号,不打印原话。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from path2_web.annotation import internal_words as iw

SECTION = re.compile(r"^## 引用读成了什么\s*$", re.M)
RECORD = re.compile(r"^[fswcbrqx]-")


def section_body(text: str) -> str | None:
    m = SECTION.search(text)
    if m is None:
        return None
    rest = text[m.end():]
    n = re.search(r"^## ", rest, re.M)
    return re.sub(r"<!--.*?-->", "", rest[:n.start()] if n else rest, flags=re.S)


def main(argv=None) -> int:
    d = Path((argv or sys.argv[1:])[0])
    allowed = iw.allowed("new_step")
    for p in sorted(d.glob("*.report.md")):
        body = section_body(p.read_text(encoding="utf-8"))
        ids = [] if body is None else sorted({h.word.split("/")[0] for h in iw.find(body, allowed)
                                              if RECORD.match(h.word)})
        print(p.name.removesuffix(".report.md"), len(ids) if body is not None else "-", ",".join(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
