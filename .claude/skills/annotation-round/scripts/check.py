"""轮次检查的命令行(annotation-round skill):判法与口径在 path2_web/annotation/round_checks.py(自查)与
path2_web/annotation/backlog.py(交还前的检查)的模块说明,这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/check.py <子命令> <R> [选项]

<R> 是这一轮的 round 文件(outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json),pattern 从它里面读。子命令:

    selfcheck <R>     改完 app 的自查:app 的测试、app 注册上了且 mapping 与会话段没问题、在一只有正样本的股票上跑
                      look.py;还没对到 node 的特征、这一轮的快照没写进账本只照列、不拦
    handback <R> [--text 交还那几句.md]
                      交还前的检查(第 4 步末尾,判法与口径全在 path2_web/annotation/backlog.py 的模块说明):先过
                      selfcheck 那几项(看图脚本除外:它自己坏了会话修不了,不该挡着交还);用现在的 app 重跑一遍;先
                      结束这一版不再买那天的逐天题;再核每道提过的题都有着落、点了「先放着」的进了待办、每条还在买的反馈有去处、连着两轮改了还在买的有升级题、挡掉他正样本的有相撞题、没答的题
                      牵涉的那一处没改、上一轮挪出去回来的那一处有着落;打印要做的(题举的图变了、到期的待办、原因标签和状态对不上的)
                      和交还那几句里归它的数
                      (连同 skill 判的逐天分方向的天数,同 days.py count)。全过、给了
                      --text 时把交还那几句存成 <R 去掉 .json>.handback.md(已存过的不覆盖),之前先把这一轮的
                      改了几处(同 version_diff.py 的 ①)存成 <R 去掉 .json>.changed.yaml,页面后端 GET /progress 读

选项(写在子命令后面):--mapping(直接给 mapping 文件:同一个 app 换一份 mapping,试跑用)、--apps-pkg(app 所在的
包,试跑用)、--annotation-dir(标注目录,试跑用)。

输出:通过打印「<哪一项>：通过」和说明,以 0 退出;不通过打印「<哪一项>：没通过，N 项」并逐条列出,再一句怎么办
(STOP,指向 SKILL 红线 10:只有补上重跑与挪出去两条路,没有放行开关),以 1 退出;round 文件、mapping 读不出这类
可预期的错(CheckError、yaml 错、文件不存在)打印一句「读不出：…」,以 1 退出;别的异常照常抛出。末行固定一句
「规则:重读……」(出错时也印)。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"
STOP = ("照 SKILL 红线 10 办：这一轮漏做的就补上、重跑到通过再往下；认为是检查本身错了，用 move_out.py 把受影响的那一处"
        "挪出这一轮（记毛病、贴旁注），其余照常走——不自己放行，也不停下来等修")
STOP_HANDBACK = ("照 SKILL 红线 10 办：这一轮漏做的补上、重跑到通过再交还；认为是检查本身错了，用 move_out.py 把受影响的那一处"
                 "挪出这一轮（记毛病、贴旁注），其余照常走——不自己放行，也不停下来等修")
NAMES = {"selfcheck": "自查", "handback": "交还前的检查"}


def _root() -> Path:
    return Path(__file__).resolve().parents[4]


def _run_tests(root: Path):
    def run(app_dir: str):
        path = root / "tests" / "path2_apps" / app_dir
        if not path.is_dir():
            return False, f"没有这个 app 的测试目录 tests/path2_apps/{app_dir}"
        p = subprocess.run([sys.executable, "-m", "pytest", str(path), "-q"], cwd=root, capture_output=True, text=True)
        return p.returncode == 0, p.stdout + p.stderr
    return run


def _run_look(root: Path, apps_pkg: str):
    look = Path(__file__).resolve().parent / "look.py"

    def run(app: str, symbol: str, day: str):
        p = subprocess.run([sys.executable, str(look), app, symbol, day, day, "--no-bars", "--apps-pkg", apps_pkg],
                           cwd=root, capture_output=True, text=True)
        return p.returncode == 0, p.stdout + p.stderr
    return run


def _print_outcome(name: str, out) -> int:
    if out.ok:
        print(f"{name}：通过")
        for x in out.info:
            print(f"- {x}")
        return 0
    print(f"{name}：没通过，{len(out.problems)} 项")
    for x in out.problems:
        print(f"- {x}")
    if out.info:
        print("另外：")
        for x in out.info:
            print(f"- {x}")
    print(STOP)
    return 1


def _tool_line(R: Path, done: bool) -> str:
    """交还那几句里工具的事(毛病记录在 round 文件所在的轮次目录里);没有人在改的先接着交给维修窗口。done 为真是那几句已经
    存下、算交还了:只把这次提过的记成提过一次,不再打印。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    from path2_web.annotation import tool_bugs as tb
    from path2_web.config import load_config, machine_name
    rounds, main, machine = R.resolve().parent.parent, tb.main_checkout(_root()), machine_name(load_config())
    if not done:
        L.hand_over_loose(rounds, main, machine)
    b = F.look(rounds, lambda: main, machine)
    if done:
        tb.put(rounds, [e["id"] for e in F.unanswered(b)], raised=tb._iso(tb._now(None)))
    return "" if done else F.handback_line(b)


def _print_handback(out, tool: str = "", own=None) -> int:
    """交还前的检查的打印:拦下的(own 是自查那几项,没过的排在前面)、要做的、交还那几句里的数、存没存下;tool 是工具的事
    那一句(_tool_line)。"""
    n = out.numbers
    problems = [*(own.problems if own is not None else ()), *out.problems]
    if out.closed:
        print(f"这一版不再买、题自然没了的逐天题 {len(out.closed)} 天：" + "、".join(f"{s} {d}（{q}）" for q, s, d in out.closed))
    print(f"{NAMES['handback']}：" + ("通过" if not problems else f"没通过，{len(problems)} 项"))
    for x in problems:
        print(f"- {x}")
    if out.todo:
        print("要做的（不拦）：")
        for x in out.todo:
            print(f"- {x}")
    if n:
        print("交还那几句里的数：")
        wait = n["waiting_feedback"]
        print(f"- 还剩 {n['unanswered']} 道题没答" + (f"，其中牵涉 {len(wait)} 条反馈、等答了再改：{'、'.join(wait)}"
                                                    if wait else ""))
        days = n["unbought_days"]
        print(f"- 这一版不再买、题自然没了 {len(days)} 天" + (
            "：" + "、".join(f"{d['symbol']} {d['date']}" for d in days) if days else ""))
        done = n["todos_done"]
        print("- 这一轮做了的待办：" + ("数不了（开轮时没记待办）" if done is None else
                                     "、".join(f"{t['id']}（{t['what']}）" for t in done) or "没有"))
        caps = n["caps"]
        print("- 你定的数值上限新加或改了的：" + ("、".join(
            f"{c['where']}（{'新加 ' + str(c['value']) if c['was'] is None else str(c['was']) + ' → ' + str(c['value'])}）"
            for c in caps) or "没有"))
        print(f"- 这一轮挪出去 {n['moved_out']} 处")
        if tool:
            from path2_web.annotation.fix_window import BUG, DISPATCH, OPEN
            print(f"- 工具的事，「现在要你做的」前面加：{tool}（他要你从头看一遍：{OPEN}，不带编号；他要修攒着的：照 {BUG} list --open 打印的那行跑；"
                  f"他要接着做停着的大件：{DISPATCH} <编号>）")
        from path2_web.annotation import skill_days
        rows = n.get("skill_days") or []
        print("- skill 判的逐天（这一版还在买、他没亲口改过的）：" + ("没有" if not rows else ""))
        for line in skill_days.count_lines(rows, lambda fid: fid):
            print(f"  {line}")
    if out.saved is not None:
        print(f"交还那几句存到了 {out.saved}")
        print(f"改了几处存下了：{out.changed}" if out.changed is not None
              else "改了几处没存：这一轮比不出上一版（如定格时还没有 app），GET /progress 给这一轮 null")
    if problems:
        print(STOP_HANDBACK)
    elif out.saved is None:            # 存下就是交还、存过的不覆盖:要读在存之前读
        from path2_web.annotation.round_step import FIRST_READ
        print(f"交还那几句：{FIRST_READ}。读完再带 --text <存着那几句的文件> 跑这条")
    return 1 if problems else 0


def run(a) -> int:
    from path2_web.annotation import round_checks as rc
    from path2_web.config import load_config
    from path2_web.discovery import PatternRegistry
    cfg = load_config()
    if a.annotation_dir:
        cfg = {**cfg, "annotation_dir": a.annotation_dir}
    pattern = rc.load_round(a.round)["pattern"]
    reg = PatternRegistry(a.apps_pkg)
    kw = {"cfg": cfg, "registry": reg, "mapping_file": a.mapping}
    root = _root()
    if a.cmd == "handback":
        from path2_web.annotation import backlog
        own = rc.self_check(pattern, a.round, run_tests=_run_tests(root), run_look=None, **kw)
        text = Path(a.text).read_text(encoding="utf-8") if a.text and own.ok else None      # 自查没过不存:存下就是交还
        out = backlog.check(pattern, a.round, handback=text, **kw)
        tool = _tool_line(Path(a.round), out.saved is not None) if own.ok and out.ok else ""
        return _print_handback(out, tool, own)
    out = rc.self_check(pattern, a.round, run_tests=_run_tests(root), run_look=_run_look(root, a.apps_pkg), **kw)
    return _print_outcome(NAMES[a.cmd], out)


def _parser() -> argparse.ArgumentParser:
    """各子命令的参数。没有放行开关:检查不过只有补上重跑与挪出去两条路(STOP)。"""
    ap = argparse.ArgumentParser(description="annotation-round 的轮次检查")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("selfcheck", "handback"):
        p = sub.add_parser(name)
        p.add_argument("round", help="这一轮的 round 文件")
        p.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
        p.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
        p.add_argument("--annotation-dir", help="标注目录(试跑用)")
        if name == "handback":
            p.add_argument("--text", help="交还那几句(一个文件);检查全过时存成 <R 去掉 .json>.handback.md")
    return ap


def main(argv=None) -> int:
    root = _root()
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation.backlog import BacklogError
    from path2_web.annotation.round_checks import CheckError
    try:
        a = _parser().parse_args(argv)
        return run(a)
    except (CheckError, BacklogError, yaml.YAMLError, FileNotFoundError) as e:
        print(f"读不出：{e}")
        return 1
    finally:
        print(REREAD)        # 什么情况下都印:压缩后最近的工具输出里仍有这句指针


if __name__ == "__main__":
    raise SystemExit(main())
