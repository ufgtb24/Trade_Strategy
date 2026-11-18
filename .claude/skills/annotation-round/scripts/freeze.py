"""一条命令定格(annotation-round 第 1 步):做的事全在 path2_web/annotation/ledger.py 的 freeze_round,这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R>            # 有 app
    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R> --no-app   # 开头判断说还没有 app 时

做的事:用改之前的 app 把要看的股票全跑一遍、存进 round 文件 <R>(revision.start_round,它的各种拦截照旧);
把 mapping.yaml 原样存成 <R 去掉 .json>.mapping-before.yaml;把新快照写进会话段(只换 snapshot 那一块);
再核对除快照那一块外逐字没变,不过就用原样恢复。--no-app 时只定格、不写 mapping。

成功打印 round 文件、股票数、写快照的结果,以 0 退出;定格被拦(round 文件已存在、还有没走完的一轮、没有 app 等)
或写快照没过,打印「定格没做成：<原因>」,以 1 退出。旧版 app 在某只股票上跑崩这类别的异常原样抛出。
末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="定格:存旧版买点、存 mapping 原样、写快照、核对")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("round", help="round 文件 outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json")
    ap.add_argument("--no-app", action="store_true",
                    help="这个 pattern 还没有 app:round_state.py 的结论是「新开一轮（还没有 app）」、命令里带着它时才给")
    a = ap.parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from path2_web.annotation.ledger import freeze_round
    try:
        _rnd, msg = freeze_round(a.pattern, a.round, no_app=a.no_app)
        print(msg)
        code = 0
    except (ValueError, OSError, yaml.YAMLError) as e:     # LedgerError 是 ValueError;FileExistsError 是 OSError
        print(f"定格没做成：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
