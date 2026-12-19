"""已停用:后台修好的工具修改攒着等合的那一套。平时跑只打印一句现在怎么办就退出(拿着旧规矩的会话还会来跑,防它照旧说
「还在修」);试跑参数 --rounds-dir 与 --repo 都给了才照下面的做,给测试用。

修好的工具修改:开头说明、他回话后合进来、他说不要 / 不对、撤回。怎样认待合、生效、等撤,什么时候拒,全在
path2_web/annotation/tool_fixes.py 的模块说明里;这里只是外壳。合、撤落在主目录当前检出的分支上(从任何 worktree
调用都一样),毛病记录与说明记录在主目录的轮次目录里。

    P=.claude/skills/annotation-round/scripts/tool_fixes.py
    uv run python $P brief <pattern>                     # 开轮第 1 件事,或他说「把修好的合进来」时:打印给他看的一段与给你看的对照
    uv run python $P decline <毛病编号> --said 他的原话    # 「这条不要」(还没合)/「这条不对」(已生效)
    uv run python $P answer <毛病编号> do|skip --said 他的原话   # 他在对话里答了要他定的那条:做 / 先不做
    uv run python $P apply <说明编号>                     # 他回话后:合、摆没答的题、记成说过了
    uv run python $P revert [<毛病编号> …]                # 撤他说不对的(不给编号就撤全部等撤的)
    uv run python $P status                              # 记不清做到哪:等撤几条、哪份说明在等他回话、还在修几条

- brief:先照他在答题那一块对已摆的工具题的作答记下,再从远端取修的分支(取不到只看本机的,报一句);批次清单变了的
  那几次修的运行、正在跑的那次起的时刻,照 path2_web/annotation/fix_run.py 的运行记录与锁交给说明;「——给他——」
  下面的整段原样发给他,「——给你——」下面的不发,照它做(序号对应哪条、该跑哪个说明编号;「没进说明」的那条它已拿掉、
  记成毛病,你不用再记)。没东西要他回话时不存说明记录,也就不用 apply。
- 有开着的轮时 brief、apply、revert 只管只改页面的,动到规则、检查的留到交还之后(它自己分,打印「先不合」「先不撤」)。
- apply、revert:检出的分支变了、暂存区不空、要碰的文件有没提交的改动、有开着的轮而一条只改页面的也没有,一个也不动、以 1 退出,
  打印「没合：」「没撤：」加原因;某一条合不进来、撤不掉,只那一条退回,其余照做,结果里报出。打印的「给他：」几行
  照着告诉他。
- --rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds。--repo(试跑用):合、撤、认生效的
  仓库,缺省是主目录。--annotation-dir(brief 试跑用):读他在页面上作答的标注目录,缺省读网页配置。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

STOPPED = ("已停用：标注工具的毛病不再在后台自动修，没有修好等合的，也没有正在修的；别跟用户说「还在修」。记下的照常记着，"
           "用户想改时，请他另开一个对话打 /annotation-fix。你手上的规矩是旧的：重新调一次 annotation-round 再往下走。")


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    common.add_argument("--repo", help="合、撤、认生效的仓库(试跑用;缺省是主目录)")
    ap = argparse.ArgumentParser(description="修好的工具修改:说明、合、撤")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("brief", parents=[common], help="开轮时给他看的说明")
    p.add_argument("pattern")
    p.add_argument("--no-fetch", action="store_true", help="不从远端取修的分支(试跑用)")
    p.add_argument("--annotation-dir", help="读他作答的标注目录(试跑用;缺省读网页配置)")
    p = sub.add_parser("decline", parents=[common], help="他说这条不要 / 不对")
    p.add_argument("id")
    p.add_argument("--said", required=True, help="他的原话")
    p = sub.add_parser("answer", parents=[common], help="他在对话里答了要他定的那条")
    p.add_argument("id")
    p.add_argument("choice", choices=("do", "skip"))
    p.add_argument("--said", required=True, help="他的原话")
    p = sub.add_parser("apply", parents=[common], help="他回话后:合、摆题、记成说过了")
    p.add_argument("brief_id")
    p = sub.add_parser("revert", parents=[common], help="撤他说不对的")
    p.add_argument("ids", nargs="*")
    sub.add_parser("status", parents=[common], help="续跑用的一行事实")
    return ap


def run(a, tf, rounds: Path, repo: Path, machine: str, cfg: dict) -> int:
    """执行一条子命令。拒绝 → tf.Refused 交给 main 打印。"""
    if a.cmd == "brief":
        from path2_web.annotation.store import read_annotations
        ann = read_annotations({**cfg, "annotation_dir": a.annotation_dir} if a.annotation_dir else cfg)
        from path2_web.annotation import fix_run
        settled = tf.settle_answers(rounds, ann, machine=machine)
        problem = None if a.no_fetch else tf.fetch(repo)
        notes = fix_run.settle(rounds, machine)              # 上一次没跑完的修的运行先补比批次清单
        runs = fix_run.tainted_runs(rounds)
        b = tf.brief(repo, rounds, a.pattern, machine=machine, **fix_run.brief_inputs(rounds, machine))
        print("——给他——")
        print(b.text.rstrip("\n") or "(两轮之间没有要说的工具修改)")
        print("——给你——")
        for line in ([problem] if problem else []) + notes + [f"照他在答题那一块的作答记下:{x} → {st}"
                                                               for x, st in settled]:
            print(f"- {line}")
        for line in b.lines + fix_run.restore_notes(rounds, runs, b.record):
            print(f"- {line}")
        if b.record is None:
            print("- 没有要他回话的,不用 apply")
        else:
            from path2_web.annotation.round_step import HIS_TURN
            print(f"- {HIS_TURN}")
        return 0
    if a.cmd == "status":
        print(tf.status_line(repo, rounds))
        return 0
    if a.cmd == "decline":
        print(tf.decline(repo, rounds, a.id, a.said, machine=machine))
        return 0
    if a.cmd == "answer":
        print(tf.answer(rounds, a.id, a.choice == "do", a.said, machine=machine))
        return 0
    if a.cmd == "apply":
        out = tf.apply(repo, rounds, a.brief_id, machine=machine)
        print(f"合进来 {len(out.done)} 条:{'、'.join(out.done) or '无'}")
        for bug, why in out.failed:
            print(f"没合进来:{bug}——{why}")
        for bug, why in out.held:
            print(f"先不合:{bug}——{why},等交还")
        for bug, qid in out.placed.items():
            print(f"摆成题:{bug} → {qid}")
    else:
        out = tf.revert(repo, rounds, a.ids or None, machine=machine)
        print(f"撤掉 {len(out.done)} 条:{'、'.join(out.done) or '无'}")
        for bug, why in out.failed:
            print(f"没撤掉:{bug}——{why}")
        for bug, why in out.held:
            print(f"先不撤:{bug}——{why},等交还")
    for line in out.to_him:
        print(f"给他:{line}")
    return 0


def main(argv=None) -> int:
    """命令行入口。主目录按本脚本所在的仓库问 git 找,不随当前目录变。"""
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import tool_bugs as tb
    from path2_web.annotation import tool_fixes as tf
    from path2_web.annotation import questions as Q
    from path2_web.config import load_config, machine_name
    a = _parser().parse_args(argv)
    if not (a.rounds_dir and a.repo):
        print(STOPPED)
        return 0
    verb = {"apply": "没合", "revert": "没撤", "decline": "没记", "answer": "没记"}.get(a.cmd, "没出说明")
    try:
        main_dir = None if (a.rounds_dir and a.repo) else tb.main_checkout(here.parent)
        rounds = Path(a.rounds_dir) if a.rounds_dir else tb.rounds_dir_of(main_dir)
        repo = Path(a.repo) if a.repo else main_dir
        cfg = load_config()
        return run(a, tf, rounds, repo, machine_name(cfg), cfg)
    except (tf.Refused, tb.Refused, Q.Refused) as e:
        print(f"{verb}：" + ("\n- " + "\n- ".join(e.reasons) if len(e.reasons) > 1 else e.reasons[0]))
        return 1
    except (tb.NotInRepo, RuntimeError, OSError, ValueError) as e:
        print(f"{verb}：{e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
