"""这一版相对上一版变了什么(annotation-round skill):算法与口径全在 path2_web/annotation/version_diff.py 的模块说明,
这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/version_diff.py <R> [--only feedback|buys|samples|cuts …]

<R> 是一份 round 文件(outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json):拿它存的改之前那一版的买点,和现在的
app 重跑的比(一两分钟)。
- 挑图时(第 2 步):给上一轮的 round 文件——它存着上一版的买点,现在的 app 就是新一版;
- 交还时(第 4 步):给这一轮的 round 文件——它存着改之前的买点,现在的 app 是改完的。

各节(缺省全出,--only 可给几次,按给的先后出):
- feedback 改了几处:他的反馈这一版状态变了的几条,其余几条没变;各组现在;基准 node 对不上的
- buys     变了的买点:反馈范围里砍掉的天数;范围外砍掉的、新长出来的,按族列出(挑图的来源)
- samples  样本结论翻转:翻了的分「app 改的」「他改标注造成的」,新放的另计,删掉挪走的正样本点名旧版原来认不出的
- cuts     切法记录这一版对上了几处(只改切法的一轮交还时说)
定格时还没有 app 的那一轮,不分节:用现在的 app 逐张给这一轮定格时全部样本的结论(第一版)。

输出给会话读(里面有编号和链接,不原样贴给他)。以 0 退出;round 文件读不出、mapping 没写基准 node、现在没有 app
这类可预期的错打印「算不出：…」,以 1 退出;app 自己抛的异常原样抛出。

试跑用:--annotation-dir(标注目录)、--apps-pkg(app 所在的包)、--link-base(链接前缀,缺省按配置的前端端口)。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import version_diff as VD
    ap = argparse.ArgumentParser(description="这一版相对上一版变了什么")
    ap.add_argument("round", help="round 文件")
    ap.add_argument("--only", action="append", choices=VD.PARTS, help="只出这一节(可给几次)")
    ap.add_argument("--annotation-dir", help="标注目录(试跑用)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    ap.add_argument("--link-base", help="链接前缀(缺省 http://localhost:<配置的前端端口>/)")
    a = ap.parse_args(argv)
    from path2_web.annotation.round_checks import CheckError, load_round
    from path2_web.config import load_config, with_annotation_dir
    from path2_web.discovery import PatternRegistry
    cfg = load_config()
    if a.annotation_dir:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    try:
        rnd = load_round(a.round)
        reg = PatternRegistry(a.apps_pkg)
        if rnd.get("app_id") is None:
            print(VD.first_version(rnd["pattern"], a.round, a.link_base, cfg=cfg, registry=reg))
        else:
            d = VD.compare(rnd["pattern"], a.round, a.link_base, cfg=cfg, registry=reg)
            print(VD.render(d, tuple(a.only) if a.only else VD.PARTS))
    except (CheckError, ValueError, OSError) as e:
        print(f"算不出：{e}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
