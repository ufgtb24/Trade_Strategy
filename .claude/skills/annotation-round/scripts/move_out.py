"""挪出去的会话侧命令:工具或 skill 出毛病时,把受影响的那一处挪出这一轮——记一条毛病、记一格旁注(页面上写「下一轮
处理」,反馈的不显示)、报这一轮挪出去几处;或这一轮提前结束。认法与口径全在 path2_web/annotation/move_out.py 的模块说明;
这里只是外壳。

    P=.claude/skills/annotation-round/scripts/move_out.py
    uv run python $P <R> --step S (--feedback 反馈编号 | --question 题号 | --sample 样本编号 | --chart 股票 日期)
                     --reason 为什么挪 (--quote 他的原话 | --error 报错)… [--cost C] [--category K]
    uv run python $P <R> --step S [<贴的地方>] --not-moved --reason 为什么 (--quote … | --error …)…
    uv run python $P <R> --step S --whole-round --say 告诉他的那一句 --reason 为什么 (--quote … | --error …)…

<R> 是这一轮的 round 文件(outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json);毛病记录与旁注都写进它所在的轮次目录
(<R> 的上上一层),试跑时把 <R> 放在临时轮次目录里即可。
- 挪一处:打印「挪出去：…」、记下的毛病编号、旁注编号与「这一轮挪出去 N 处」。这一轮已挪过同一处的,不重记,旁注不在
  就补上,打印「这一处这一轮已挪出去了」。
- 第二次(这一处上一轮挪出去、这一轮回来了又出毛病):不挪,记下这一次的毛病(没挪的那种),打印「没挪（第二次）：…」
  和一条摆 deferral 题的命令(引着那一处),以 1 退出;照它用业务话摆题,交还前的检查要这道题。
- --not-moved:工具在这一处出了毛病,你绕过去照常做了(如查内部词把正当的词拦了、换个说法发了出去):只记毛病,不贴
  旁注、不计数、不要题;没有贴的地方的(交还那几句被拦错)不给贴的地方,记成整轮。
- --whole-round:挪出去的正是这一轮要做的(定格失败、改过的 app 处处跑崩、剩下没有可问的),这一轮提前结束。记一条
  毛病;round 文件在时把 --say 那一句存成这一轮的交还那几句(查内部词),这一轮就此交还。round 文件在时先把这一轮的
  股票用现在的 app 跑一遍,哪只跑得起来就拒(剩下没有可问的也一样):照常走完交还前的检查。定格失败、round 文件不在的
  只记毛病。
- --annotation-dir(试跑用):标注目录,缺省是配置里的;核贴的地方在不在读它。
- 不挪的(这一轮没开着或已交还、贴的地方不在、形状不对、那一句里有内部词)打印「没挪：」加每条原因,以 1 退出,
  一个文件也不写。
"""
from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

QUESTIONS = ".claude/skills/annotation-round/scripts/questions.py"


def _parser() -> argparse.ArgumentParser:
    """参数:round 文件、哪一步、贴的地方(或整轮)、为什么与原话或报错。没有放行开关。"""
    ap = argparse.ArgumentParser(description="把一处挪出这一轮,或这一轮提前结束")
    ap.add_argument("round", help="这一轮的 round 文件")
    ap.add_argument("--step", required=True, help="哪一步(如「第 4 步」)")
    where = ap.add_mutually_exclusive_group()
    where.add_argument("--feedback", help="挪出去的是他的哪条反馈")
    where.add_argument("--question", help="挪出去的是哪道题")
    where.add_argument("--sample", help="挪出去的是哪张样本")
    where.add_argument("--chart", nargs=2, metavar=("SYMBOL", "DATE"), help="挪出去的是哪张图(股票、日期)")
    where.add_argument("--whole-round", action="store_true", help="这一轮提前结束")
    ap.add_argument("--say", help="提前结束时告诉他的那一句(只和 --whole-round 一起给)")
    ap.add_argument("--not-moved", action="store_true", help="这一处没挪、照常做了:只记毛病")
    ap.add_argument("--reason", required=True, help="为什么挪")
    ap.add_argument("--quote", action="append", default=[], help="他的原话(可给几次)")
    ap.add_argument("--error", action="append", default=[], help="报错(可给几次)")
    ap.add_argument("--cost", help="让他多花了什么")
    ap.add_argument("--category", help="像哪一类")
    ap.add_argument("--annotation-dir", help="标注目录(试跑用;缺省是配置里的)")
    return ap


def _pin(a) -> dict:
    """命令行给的贴的地方 → {feedback | question | sample: 编号} 或 {symbol, date}。"""
    if a.feedback:
        return {"feedback": a.feedback}
    if a.question:
        return {"question": a.question}
    if a.sample:
        return {"sample": a.sample}
    return {"symbol": a.chart[0], "date": a.chart[1]}


def _deferral_command(R: Path, chart, ref=None) -> str:
    """第二次时给会话的摆题命令:引着那一处(ref 是反馈、样本的编号,别的写那张图);题面由会话用业务话写。先写成稿(--hold),照 references/agents.md 核过
    事实再 --from 摆(会话写的选择题都要过事实核对)。"""
    names = "" if chart is None else "{asked} "
    words = ["uv", "run", "python", QUESTIONS, "place", R.parent.name, "--type", "deferral", "--topic", "<关于哪件事>",
             "--app", f"{names}<app 现在怎样、工具在这里做不了什么>", "--text", f"{names}<请他定怎么办的一句问话>？", "--option", "<推荐的做法>",
             "--option", "<另一种做法>", "--recommendation", "a"]
    if chart is not None:
        words += ["--items", f"[{{ref: {ref}}}]" if ref else f"[{{chart: {chart[0]} {chart[1]}}}]"]
    words += ["--round", R.stem, "--hold", "<稿>"]
    return shlex.join(words)


def run(a, cfg: dict | None = None) -> tuple[str, int]:
    """照参数挪或提前结束,返回 (要打印的, 退出码)。"""
    from path2_web.annotation import internal_words
    from path2_web.annotation import move_out as MO
    from path2_web.annotation.store import read_annotations
    from path2_web.config import load_config, machine_name, with_annotation_dir
    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    R = Path(a.round)
    machine = machine_name(cfg)
    problem = MO.Problem(step=a.step, reason=a.reason, quotes=tuple(a.quote), errors=tuple(a.error), cost=a.cost,
                         category=a.category)
    if a.whole_round:
        if not a.say or a.not_moved:
            return "没挪：提前结束要带 --say(告诉他的那一句:为什么提前结束),不带 --not-moved", 1
        e = MO.end_early(R, problem, say=a.say, machine=machine, allowed=internal_words.node_names(R.parent.name),
                         cfg=cfg)
        tail = (f"告诉他的那一句存成了这一轮的交还那几句：{e.saved}" if e.saved is not None
                else "round 文件不在(定格没做成):这一轮没开起来,只记了毛病")
        return f"这一轮提前结束：记下毛病 {e.bug['id']}\n{tail}", 0
    if a.say:
        return "没挪：--say 只和 --whole-round 一起给", 1
    pinned = a.feedback or a.question or a.sample or a.chart
    if a.not_moved:
        bug = MO.not_moved(R, _pin(a) if pinned else None, problem, machine=machine, read_result=read_annotations(cfg))
        return (f"记下毛病 {bug['id']}(这一处没挪)" if bug else "这一处这一轮已记过没挪的毛病,没重记"), 0
    if not pinned:
        return "没挪：给贴的地方(--feedback / --question / --sample / --chart),或 --whole-round", 1
    try:
        m = MO.move(R, _pin(a), problem, machine=machine, read_result=read_annotations(cfg))
    except MO.SecondTime as e:
        head = "没挪（第二次）：" + "；".join(e.reasons)
        if e.bug is not None:
            head += f"\n- 记下这一次的毛病 {e.bug['id']}(没挪)"
        return head + "\n" + _deferral_command(R, e.chart, a.feedback or a.sample), 1
    lines = [f"这一处这一轮已挪出去了：{m.place}" if m.already else f"挪出去：{m.place}"]
    if m.bug is not None:
        lines.append(f"- 记下毛病 {m.bug['id']}")
    if m.note is not None:
        seen = ("页面上不显示：反馈行上的颜色和标签已经看得出没改好" if "feedback" in m.note
                else "页面上那一处标着 next_round：下一轮处理")
        lines.append(f"- 记下旁注 {m.note['id']}（{seen}）")
    lines.append(f"- 这一轮挪出去 {m.count} 处")
    return "\n".join(lines), 0


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 缺省读网页那份配置(测试传临时目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import move_out as MO
    from path2_web.annotation import remarks as RA
    from path2_web.annotation import tool_bugs as TB
    a = _parser().parse_args(argv)
    try:
        text, code = run(a, cfg)
    except (MO.Refused, RA.Refused, TB.Refused) as e:
        text, code = "没挪：" + "；".join(e.reasons), 1
    except (TB.NotInRepo, ValueError, OSError) as e:
        text, code = f"没挪：{e}", 1
    print(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
