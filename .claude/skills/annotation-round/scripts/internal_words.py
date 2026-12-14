"""发给他的字查内部词的命令:交还那几句、下一轮开头的说明、会话里要发的任何一段,发之前过一遍。算什么、放过什么
全在 path2_web/annotation/internal_words.py 的模块说明里;这里只是外壳。题面与「读成 X」说明由摆题、写说明的命令
自己查,不用另跑。

    uv run python .claude/skills/annotation-round/scripts/internal_words.py <pattern> [文件]
    printf '%s' "要发的字" | uv run python .claude/skills/annotation-round/scripts/internal_words.py <pattern>

- 不给文件就读标准输入;<pattern> 用来找这个 pattern 的 app、放过它的 node 名(还没有 app 时只放过词表里的词)。
- 没查到打印「没有内部词」,以 0 退出;查到打印「查到内部词：」加每个词与种类,以 1 退出,改写后再查。
- --apps-pkg:app 所在的包(试跑用)。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import internal_words as iw
    ap = argparse.ArgumentParser(description="发给他的字查内部词")
    ap.add_argument("pattern", help="标注里的 pattern 名(放过它的 app 的 node 名)")
    ap.add_argument("file", nargs="?", help="要查的文本文件(不给就读标准输入)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    a = ap.parse_args(argv)
    text = Path(a.file).read_text(encoding="utf-8") if a.file else sys.stdin.read()
    hits = iw.find(text, iw.node_names(a.pattern, a.apps_pkg))
    print(iw.describe(hits) if hits else "没有内部词")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
