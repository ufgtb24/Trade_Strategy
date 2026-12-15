"""轮次检查的命令行(annotation-round skill):判法与口径全在 path2_web/annotation/round_checks.py 的模块说明,
这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/check.py <子命令> <R> [选项]

<R> 是这一轮的 round 文件(outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json),pattern 从它里面读。子命令:

    legacy <R>        遗留题:上一份改版报告「下一轮要问你的」逐条编号(同摘要「遗留题」一节,清单里写 legacy:<号>)
    escalation <R>    升级:最近两份改版报告都没走到改好了的组(同摘要「升级」一节;一行一行写的按特征分组,组名是
                      特征编号;清单里写 escalate:<组名>)
    outbound <R>      出局清单核对:.plan.md 出局清单每一条有没有用户的话撑着;撑不住的进没进第二段
    plan <R>          处理清单漏项(题答完、第 4 步末尾):该有去处的编号都有去处、该在第二段的在第二段、
                      第二段每条都答了或写明延到下一轮;含出局清单核对(pattern 定义带引用时照纯文字比),以及
                      K1(每句、每处引用——主动引用与自动匹配,退出的不算——、每份切法记录、每段现象时段有去处;
                      清单里写了认出的引用里没有的 mention:、这一轮没被引用的 feature-group: 都拦)、K2(两头对不上
                      同一条边界的进第二段,正样本冲突候选有去处)、K3(这一轮写的条件读的段在推出它的那一行挂的
                      node 里)
    plan <R> --before-answers
                      出题前的处理清单漏项(写完 .plan.md、发清单出题之前):不查第二段每条有没有回答,其余照查
    selfcheck <R>     第 6 步自查:app 的测试、app 注册上了且 mapping 与会话段没问题、在一只有正样本的股票上跑
                      look.py、特征都对到了 node 或清单里写明这一轮不对
    finish <R>        走完(第 8 步末尾):用现在的 app 重跑有反馈或切法记录的股票(一两分钟),核对账本与报告草稿
                      <R 去掉 .json>.report.draft.md(含 K4、K5:切法记录、现象时段、会话读出三节都在,切法记录的
                      这一版归类和重算的一致,这一轮当考题的写了现在对上没有;草稿里写的 mention: / feature-group: 编号
                      对得上定格时认出的引用;会话补写的各节正文里没有内部编号和条件名);全部通过才把草稿存成
                      .report.md、删掉草稿
    amend <R>         报告封存之后、下一轮定格之前更正:核已存下的 .report.md 有「更正：」那一处、写了「更正：」的
                      行没有内部编号、mention: 编号对得上;不重跑清单检查和 app;下一轮已定格的拦下;不存档、不改文件
    handback <R> [--text 交还那几句.md]
                      交还前的检查(第 4 步末尾,判法与口径全在 path2_web/annotation/backlog.py 的模块说明):用现在的
                      app 重跑一遍;先结束这一版不再买那天的逐天题;再核每道提过的题都有着落、点了「先放着」的进了
                      待办、每条还在买的反馈有去处、连着两轮改了还在买的有升级题、挡掉他正样本的有相撞题、没答的题
                      牵涉的那一处没改、上一轮挪出去回来的那一处有着落;打印要做的(题举的图变了、到期的待办)和交还那几句里归它的数
                      (连同 skill 判的逐天分方向的天数,同 days.py count)。全过、给了
                      --text 时把交还那几句存成 <R 去掉 .json>.handback.md(已存过的不覆盖)
    factcheck-stamp <R> N...
                      打印清单第 N 条的事实核对节首标记 <!-- @factcheck N <摘要值> -->(只读;核对员每核一条先跑它;
                      清单里没有的条号,先印有的,再报读不出、以 1 退出)

选项(写在子命令后面):--mapping(直接给 mapping 文件:同一个 app 换一份 mapping,试跑用)、--apps-pkg(app 所在的
包,试跑用)、--annotation-dir(标注目录,试跑用)。

输出:通过打印「<哪一项>：通过」和说明,以 0 退出;不通过打印「<哪一项>：没通过，N 项」并逐条列出,再一句怎么办
(STOP,指向 SKILL 红线 10:只有补上重跑与挪出去两条路,没有放行开关),以 1 退出;走完时报告已经存在,打印「这一轮已经走完（报告已存在 <路径>）」,什么都不改,
以 0 退出;round 文件、清单、草稿读不出这类可预期的错(CheckError、清单标记错、yaml 错、文件不存在)打印一句
「读不出：…」,以 1 退出;走完时用现在的 app 重跑、app 自己抛了异常,打印「app 跑崩了：…」和原样的报错,以 1 退出;别的异常照常
抛出。legacy、escalation 只列清单,数不了时才以 1 退出。末行固定一句「规则:重读……」(出错时也印)。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import traceback
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"
STOP = ("照 SKILL 红线 10 办：这一轮漏做的就补上、重跑到通过再往下；认为是检查本身错了，用 move_out.py 把受影响的那一处"
        "挪出这一轮（记毛病、贴旁注），其余照常走——不自己放行，也不停下来等修")
STOP_HANDBACK = ("照 SKILL 红线 10 办：这一轮漏做的补上、重跑到通过再交还；认为是检查本身错了，用 move_out.py 把受影响的那一处"
                 "挪出这一轮（记毛病、贴旁注），其余照常走——不自己放行，也不停下来等修")
NAMES = {"outbound": "出局清单核对", "plan": "处理清单漏项", "selfcheck": "自查", "finish": "走完",
         "amend": "更正后的核对", "handback": "交还前的检查"}
BEFORE = "处理清单漏项（出题前）"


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
    if out.already is not None:
        print(f"这一轮已经走完（报告已存在 {out.already}）")
        return 0
    if out.ok:
        print(f"{name}：通过")
        for x in out.info:
            print(f"- {x}")
        if out.saved is not None:
            print(f"报告存到了 {out.saved}(草稿已删)")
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


def _print_handback(out) -> int:
    """交还前的检查的打印:拦下的、要做的、交还那几句里的数、存没存下。"""
    n = out.numbers
    if out.closed:
        print(f"这一版不再买、题自然没了的逐天题 {len(out.closed)} 道：" + "、".join(f"{s} {d}（{q}）" for q, s, d in out.closed))
    print(f"{NAMES['handback']}：" + ("通过" if out.ok else f"没通过，{len(out.problems)} 项"))
    for x in out.problems:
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
        from path2_web.annotation import skill_days
        rows = n.get("skill_days") or []
        print("- skill 判的逐天（这一版还在买、他没亲口改过的）：" + ("没有" if not rows else ""))
        for line in skill_days.count_lines(rows, lambda fid: fid):
            print(f"  {line}")
    if out.saved is not None:
        print(f"交还那几句存到了 {out.saved}")
    if not out.ok:
        print(STOP_HANDBACK)
    return 0 if out.ok else 1


def run(a) -> int:
    from path2_web.annotation import round_checks as rc
    from path2_web.config import load_config
    from path2_web.discovery import PatternRegistry
    cfg = load_config()
    if a.annotation_dir:
        cfg = {**cfg, "annotation_dir": a.annotation_dir}
    pattern = rc.load_round(a.round)["pattern"]
    if a.cmd == "factcheck-stamp":
        from path2_web.annotation import plan_marks
        path = plan_marks.plan_path(a.round)
        text = path.read_text(encoding="utf-8")
        marks = plan_marks.parse_plan(text)
        for n in a.items:              # 有的先印:少印一条不该让别的几条也拿不到
            if n in marks.items:
                print(plan_marks.stamp_mark(n, plan_marks.item_stamp(plan_marks.item_text(text, marks, n))))
        bad = [n for n in a.items if n not in marks.items]
        if bad:
            print(f"读不出：清单里没有第 {'、'.join(map(str, bad))} 条({path.name})")
            return 1
        return 0
    if a.cmd == "legacy":
        prev = rc.previous_report(a.round, pattern)
        qs = rc.legacy_questions(prev.read_text(encoding="utf-8")) if prev is not None else None
        if prev is None:
            print("遗留题：没有上一份改版报告")
        elif qs is None:
            print(f"遗留题：上一份报告({prev.name})里没有「下一轮要问你的」")
        else:
            print(f"遗留题：上一份报告({prev.name})「下一轮要问你的」共 {len(qs)} 条")
            for k, q in enumerate(qs, 1):
                print(f"{k}. {q}")
        return 0
    reg = PatternRegistry(a.apps_pkg)
    kw = {"cfg": cfg, "registry": reg, "mapping_file": a.mapping}
    if a.cmd == "handback":
        from path2_web.annotation import backlog
        text = Path(a.text).read_text(encoding="utf-8") if a.text else None
        return _print_handback(backlog.check(pattern, a.round, handback=text, **kw))
    if a.cmd == "escalation":
        m, _ = rc._current(pattern, reg, a.mapping)
        session = (m or {}).get("session") or {}
        c = rc.escalations(pattern, a.round, cfg=cfg, session=session)
        print("升级：")
        for x in rc.escalation_lines(c):
            print(x)
        return 1 if c.problems else 0
    if a.cmd == "outbound":
        out = rc.outbound(pattern, a.round, **kw)
    elif a.cmd == "plan":
        out = rc.check_plan(pattern, a.round, before_answers=a.before_answers, **kw)
        if a.before_answers:
            return _print_outcome(BEFORE, out)
    elif a.cmd == "selfcheck":
        root = _root()
        out = rc.self_check(pattern, a.round, run_tests=_run_tests(root), run_look=_run_look(root, a.apps_pkg), **kw)
    elif a.cmd == "amend":
        out = rc.finish(pattern, a.round, amend=True, **kw)
    else:
        out = rc.finish(pattern, a.round, **kw)
    return _print_outcome(NAMES[a.cmd], out)


def _parser() -> argparse.ArgumentParser:
    """各子命令的参数。没有放行开关:检查不过只有补上重跑与挪出去两条路(STOP)。"""
    ap = argparse.ArgumentParser(description="annotation-round 的轮次检查")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("legacy", "escalation", "outbound", "plan", "selfcheck", "finish", "amend", "handback",
                 "factcheck-stamp"):
        p = sub.add_parser(name)
        p.add_argument("round", help="这一轮的 round 文件")
        if name == "factcheck-stamp":
            p.add_argument("items", type=int, nargs="+", help="清单里的序号")
        p.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
        p.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
        p.add_argument("--annotation-dir", help="标注目录(试跑用)")
        if name == "handback":
            p.add_argument("--text", help="交还那几句(一个文件);检查全过时存成 <R 去掉 .json>.handback.md")
        if name == "plan":
            p.add_argument("--before-answers", action="store_true",
                           help="出题前用:不要求第二段每条都有回答或 @defer,其余照查")
    return ap


def main(argv=None) -> int:
    root = _root()
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation.plan_marks import PlanMarkError
    from path2_web.annotation.backlog import BacklogError
    from path2_web.annotation.round_checks import AppCrashed, CheckError
    try:
        a = _parser().parse_args(argv)
        return run(a)
    except (CheckError, PlanMarkError, BacklogError, yaml.YAMLError, FileNotFoundError) as e:
        print(f"读不出：{e}")
        return 1
    except AppCrashed as e:
        cause = e.__cause__ or e
        print(f"app 跑崩了：{e}")
        print("".join(traceback.format_exception(type(cause), cause, cause.__traceback__)), end="")
        return 1
    finally:
        print(REREAD)        # 什么情况下都印:压缩后最近的工具输出里仍有这句指针


if __name__ == "__main__":
    raise SystemExit(main())
