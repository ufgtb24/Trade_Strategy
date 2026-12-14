"""题与回答的会话侧命令:摆题、列没答的题、读回回答。题和回答存在哪、长什么样,全在
path2_web/annotation/questions.py 的模块说明里;这里只是外壳。

    P=.claude/skills/annotation-round/scripts/questions.py
    uv run python $P place <pattern> --symbol S --date YYYY-MM-DD [--unannotated] [--recommendation yes|no]
                         [--about 题问的毛病] [--text 题干补一句] [--rank N] [--round R]
    uv run python $P open    <pattern> [--json]
    uv run python $P answers <pattern> [--json]

- place:摆一道「该不该买」的题(问 S 这只股票这天该不该买,这天是 app 的一个买点日),打印题号。--unannotated:这是
  他没标过的买点(不许带 --recommendation);--about:题问的是哪个毛病,带了页面上多一个「不是这个毛病、是别的」;
  --rank:要紧程度,1 最要紧(缺省 1);--round:哪一轮摆的(round 文件名去掉 .json),两轮之间摆的不带。
  字段不合格打印「没摆：」加每条原因,以 1 退出,一个文件也不写。
- open:列这个 pattern 还没答的题(页面上摆着的就是它们),按页面上的先后。
- answers:列这个 pattern 已答的题与现在的作答:是 / 不是(这一天 / 这一族 / 拖成的一段、别的毛病)、不问了、
  先放着,附的话,时刻(到秒)与机器名。答「不是」的那条在页面侧栏里是一条反馈,他可能改过,这里读的是现在的样子。
- --json:打印成 JSON(open 是题的数组;answers 是 [{question: 题, answer: 作答}])。
- 试跑用:--rounds-dir(轮次目录,缺省是本仓库的 outputs/annotation_rounds,与页面后端同一份)、--annotation-dir
  (标注目录,缺省是配置里的;读回回答读它)。

读题时读不出的文件(格式版本或题型这份代码不认识、写坏了)在末尾逐个报出,不妨碍其余题。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
    common.add_argument("--annotation-dir", help="标注目录(试跑用;缺省是配置里的)")
    ap = argparse.ArgumentParser(description="题与回答")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("place", parents=[common], help="摆一道「该不该买」的题")
    p.add_argument("pattern")
    p.add_argument("--symbol", required=True)
    p.add_argument("--date", required=True, help="买点日 YYYY-MM-DD")
    p.add_argument("--unannotated", action="store_true", help="他没标过的买点(不带推荐)")
    p.add_argument("--recommendation", choices=("yes", "no"), help="推荐的答法")
    p.add_argument("--about", help="题问的是哪个毛病(一句白话)")
    p.add_argument("--text", help="题干补一句")
    p.add_argument("--rank", type=int, default=1, help="要紧程度,1 最要紧")
    p.add_argument("--round", help="哪一轮摆的(round 文件名去掉 .json)")
    for name, help_ in (("open", "列还没答的题"), ("answers", "读回已答的题")):
        p = sub.add_parser(name, parents=[common], help=help_)
        p.add_argument("pattern")
        p.add_argument("--json", action="store_true", help="打印成 JSON")
    return ap


def _show(q: dict) -> str:
    bits = [q["id"], f"{q['symbol']} {q['date']}", f"rank {q['rank']}"]
    if q["unannotated"]:
        bits.append("没标过的买点")
    if "recommendation" in q:
        bits.append(f"推荐 {q['recommendation']}")
    if "about" in q:
        bits.append(f"问「{q['about']}」")
    if "text" in q:
        bits.append(f"「{q['text']}」")
    return "  ".join(bits)


_VALUE = {"yes": "是（该买）", "no": "不是（不该买）", "drop": "不问了", "later": "先放着"}
_SCOPE = {"point": "这一天", "family": "这一族", "range": "一段"}


def _show_answer(q: dict, a) -> str:
    out = f"{q['id']}  {q['symbol']} {q['date']}  → {_VALUE[a.value]}"
    if a.scope is not None:
        out += f"（{_SCOPE[a.scope]} {a.start}～{a.end}" + ("，不是题里说的毛病、是别的" if a.other else "") + "）"
    if a.note:
        out += f"  附话「{a.note}」"
    out += f"  {a.at} {a.machine}  记录 {a.record}"
    if a.also:
        out += f"  另有 {', '.join(a.also)}（两台机器各答了一次，取晚的）"
    return out


def main(argv=None) -> int:
    """命令行入口。轮次目录缺省按本脚本所在的仓库取,不随当前目录变。"""
    a = _parser().parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import questions as Q
    from path2_web.config import load_config, rounds_dir, with_annotation_dir
    cfg = load_config()
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
    if a.cmd == "place":
        from path2_web.config import machine_name
        q = {"symbol": a.symbol, "date": a.date, "unannotated": a.unannotated, "rank": a.rank}
        for key in ("recommendation", "about", "text", "round"):
            if getattr(a, key) is not None:
                q[key] = getattr(a, key)
        try:
            made = Q.place(rounds, a.pattern, q, machine=machine_name(cfg))
        except Q.Refused as e:
            print("没摆：" + "；".join(e.reasons))
            return 1
        print(f"摆好了：{_show(made)}")
        return 0
    reading = Q.read(rounds, a.pattern)
    if a.annotation_dir is not None:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    from path2_web.annotation.store import read_annotations
    answered = Q.answers(read_annotations(cfg))
    if a.cmd == "open":
        rows = Q.unanswered(reading.questions, answered)
        if a.json:
            print(json.dumps(rows, ensure_ascii=False, indent=1))
        else:
            print(f"{a.pattern} 还没答的题 {len(rows)} 道" + ("：" if rows else ""))
            for q in rows:
                print("  " + _show(q))
    else:
        rows = [(q, answered[(q["pattern"], q["id"])]) for q in reading.questions
                if (q["pattern"], q["id"]) in answered]
        if a.json:
            print(json.dumps([{"question": q, "answer": x.to_dict()} for q, x in rows], ensure_ascii=False, indent=1))
        else:
            print(f"{a.pattern} 已答的题 {len(rows)} 道" + ("：" if rows else ""))
            for q, x in rows:
                print("  " + _show_answer(q, x))
    for p in reading.problems:
        print(f"读不出：{p}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
