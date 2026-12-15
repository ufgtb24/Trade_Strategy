"""起修的运行(无人值守地修标注工具的毛病)。怎样起、四道护栏、锁、批次清单、运行记录放哪,全在
path2_web/annotation/fix_run.py 的模块说明里;这里只是外壳。从任何 worktree 调用都落在主目录:修的 worktree 是主目录的
.claude/worktrees/annotation-fix,锁与运行记录在主目录轮次目录的毛病记录目录下。

    P=.claude/skills/annotation-round/scripts/fix_run.py
    uv run python $P start [--transcript 对话记录.jsonl …]    # 交还之后、两轮之间记下一条毛病之后:起一次
    uv run python $P resume                                  # 开头判断那一行写着「先补起」时:要补起就补起
    uv run python $P status                                  # 一行事实:在不在跑、要不要补起、上一次怎样了

- start 带上这次对话的记录(Claude Code 会话编号对上的那份,自动找;这一轮还用过别的会话的,另用 --transcript 给),
  交给修的运行第一步的找毛病代理。它只起一个脱离的看守进程就返回,打印一句:起了 / 已在跑(对话记录排上、下次带上)/
  没起来(原因)。不用等它,也不用管它跑完没有。
- resume 不带对话记录:排着的、上一次没交出去的,修的运行自己接着交。
- 试跑参数(平时不带):--rounds-dir(轮次目录)、--annotation-dir(当成真标注的目录)、--worktree-name、--branch、
  --base(工作分支)、--skill(修的模块的名字,试跑用占位 skill)、--config(读页面端口的配置)、--claude-arg(额外给
  claude 的参数,可给几次,如 --claude-arg=--model --claude-arg=haiku)、--wait(最多等看守进程拿锁几秒)。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    common.add_argument("--annotation-dir", help="当成他的真标注的目录(试跑用;缺省照主目录配置)")
    common.add_argument("--worktree-name", help="修的 worktree 的名字(试跑用)")
    common.add_argument("--branch", help="修的分支(试跑用)")
    common.add_argument("--base", help="工作分支(试跑用;缺省主目录当前检出的)")
    common.add_argument("--skill", help="修的模块的名字(试跑用占位 skill)")
    common.add_argument("--config", help="读页面端口的配置(试跑用;缺省主目录的)")
    common.add_argument("--claude-arg", action="append", default=[], help="额外给 claude 的参数(试跑用)")
    common.add_argument("--wait", type=float, help="最多等看守进程拿锁几秒")
    ap = argparse.ArgumentParser(description="起修的运行")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start", parents=[common], help="起一次(交还之后、两轮之间记下毛病之后)")
    p.add_argument("--transcript", action="append", default=[], help="另给的对话记录(这次会话的自动带上)")
    p.add_argument("--reason", default="", help="为什么起(交还 / 报毛病),记进运行记录")
    sub.add_parser("resume", parents=[common], help="要补起就补起")
    sub.add_parser("status", parents=[common], help="一行事实")
    return ap


def main(argv=None) -> int:
    """命令行入口。主目录按本脚本所在的仓库问 git 找,不随当前目录变。"""
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import draft, fix_run, tool_bugs
    from path2_web.config import load_config, machine_name
    a = _parser().parse_args(argv)
    try:
        main_dir = tool_bugs.main_checkout(here.parent)
        machine = machine_name(load_config())
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else tool_bugs.rounds_dir_of(main_dir)
        if a.cmd == "status":
            print(fix_run.status_line(rounds, machine))
            return 0
        if a.cmd == "resume":
            why = fix_run.resume_reason(rounds, machine)
            if why is None:
                print("不用补起:" + fix_run.status_line(rounds, machine))
                return 0
            transcripts, reason = [], f"补起:{why}"
        else:
            transcripts = [str(Path(t).resolve()) for t in a.transcript] + [str(t) for t in draft.session_transcripts()]
            reason = a.reason
        extra = {k: v for k, v in (("worktree_name", a.worktree_name), ("branch", a.branch), ("base", a.base),
                                   ("skill", a.skill), ("config", a.config and str(Path(a.config).resolve())))
                 if v}
        plan = fix_run.plan_for(main_dir, machine=machine, transcripts=dict.fromkeys(transcripts), reason=reason,
                                rounds_dir=rounds, annotation_dir=a.annotation_dir and Path(a.annotation_dir).resolve(),
                                claude_args=a.claude_arg, **extra)
        got = fix_run.start(plan, **({"wait": a.wait} if a.wait else {}))
        print(got.line)
        return 0 if got.state != "failed" else 1
    except (tool_bugs.NotInRepo, RuntimeError, OSError, ValueError) as e:
        print(f"没起：{e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
