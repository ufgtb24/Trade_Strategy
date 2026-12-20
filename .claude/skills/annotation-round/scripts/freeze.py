"""一条命令定格(annotation-round 第 2 步出题中里的开轮:round 文件在,这一轮就开着、进了第 2 步,见
path2_web/annotation/round_step.py):做的事全在 path2_web/annotation/ledger.py 的 freeze_round,这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R>            # 有 app
    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R> --no-app   # 开头判断说还没有 app 时
    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R> --annotation-dir <标注副本目录>
    uv run python .claude/skills/annotation-round/scripts/freeze.py <P> <R> --single-task cut     # 只改切法的一轮

做的事:用改之前的 app 把要看的股票全跑一遍、存进 round 文件 <R>(revision.start_round,它的各种拦截照旧);
把 mapping.yaml 原样存成 <R 去掉 .json>.mapping-before.yaml;把新快照写进会话段(只换 snapshot 那一块);
再核对除快照那一块外逐字没变,不过就用原样恢复。--no-app 时只定格、不写 mapping。
round 文件里另记定格时 skill 目录与会话侧代码各自的提交号,和它们所在工作目录里没提交的文件(code_version 键,
见 path2_web/annotation/code_version.py),以及开轮的积压数(backlog 键:还摆着的题、待办、到期的待办、上一轮挪出去
回来的、各数,见 path2_web/annotation/backlog.py);各数连着两轮涨、待办过期两轮的,记成毛病。打印里列出到期的待办、
回来的那几处与各数。--single-task 记下这一轮是只做一件事的一轮(references/other-rounds.md「只做一件事的一轮」;cut 只改切法、tuning
只调参):交还前的检查据此不要求按设计不碰的反馈有去处、不把它算进「连着两轮」。

--annotation-dir 给重放与修的运行用,平时一轮不带:这一次读的标注改成那个目录(标注副本),配置里的标注目录
碰都不碰;相对路径按当前目录解析,目录不存在就不定格,不回落到配置里那份。它只改指标注:mapping.yaml 照旧写
这份代码里 app 的那份,round 文件写在给的路径。

成功打印 round 文件、股票数、写快照的结果,以 0 退出;定格被拦(round 文件已存在、还有没走完的一轮、没有 app 等)、
--annotation-dir 给的目录不存在,或写快照没过,打印「定格没做成：<原因>」,以 1 退出。旧版 app 在某只股票上
跑崩这类别的异常原样抛出。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

SKILL_DIR = Path(__file__).resolve().parents[1]
REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="定格:存旧版买点、存 mapping 原样、写快照、核对")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("round", help="round 文件 outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json")
    ap.add_argument("--no-app", action="store_true",
                    help="这个 pattern 还没有 app:round_state.py 的结论是「新开一轮（还没有 app）」、命令里带着它时才给")
    ap.add_argument("--single-task", choices=("cut", "tuning"),
                    help="只做一件事的一轮做的那件事:cut 只改切法(开头判断说「新开一轮（只改切法）」时带)、tuning 只调参")
    ap.add_argument("--annotation-dir", metavar="DIR",
                    help="改读这个标注目录(标注副本),不碰配置里的那份;给重放与修的运行用,平时一轮不带")
    a = ap.parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from path2_web.annotation.code_version import round_code_version
    from path2_web.annotation.ledger import freeze_round
    from path2_web.config import load_config, with_annotation_dir
    try:
        cfg = None if a.annotation_dir is None else with_annotation_dir(load_config(), a.annotation_dir)
        _rnd, msg = freeze_round(a.pattern, a.round, no_app=a.no_app, cfg=cfg,
                                 code_version=round_code_version(SKILL_DIR), single_task=a.single_task)
        print(msg)
        code = 0
    except (ValueError, OSError, yaml.YAMLError) as e:     # LedgerError 是 ValueError;FileExistsError 是 OSError
        print(f"定格没做成：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
