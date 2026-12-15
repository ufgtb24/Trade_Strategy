"""事实核对员看稿的命令:把会话写好的稿(要摆的题、要贴的说明)打印成核对员照着核的样子。稿、指纹、核对结果的格式与
闸怎么判,全在 path2_web/annotation/factcheck.py 的模块说明里;这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/factcheck.py show <稿.json> [<稿.json> …]

- show:每份稿打印一节:节标题(稿的文件名)、节首那一行 `<!-- @factcheck <指纹> -->`、要写的那一份(YAML)。核对员
  把前两行原样抄进核对结果,底下逐处写结论。读不出的稿打印「读不了：」加原因,以 1 退出(其余照样打印)。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import factcheck as FC
    ap = argparse.ArgumentParser(description="事实核对员看稿")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("show", help="打印稿")
    p.add_argument("holds", nargs="+", metavar="稿", help="会话写的稿(questions.py / remarks.py 带 --hold 写的)")
    a = ap.parse_args(argv)
    code = 0
    for raw in a.holds:
        try:
            print(FC.show(FC.read_hold(Path(raw)), Path(raw).stem))
        except FC.Refused as e:
            print("读不了：" + "；".join(e.reasons))
            code = 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
