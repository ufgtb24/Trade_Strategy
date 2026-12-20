"""贴在页面上的说明(「读成 X」说明与其余说明)的会话侧命令:「读成 X」写前判(省 / 写 / 改成题)、写;写其余说明;
列贴着的;列他点了「不对」要撤回的;记撤回。存法、判法全在 path2_web/annotation/remarks.py 的模块说明里;这里只是外壳。

    P=.claude/skills/annotation-round/scripts/remarks.py
    uv run python $P check <pattern> --round R <贴在哪> --read X --change Y
                         [--reading 记录编号/行号 …] [--condition where …] [--stock S …] [--other-feedback 反馈编号 …]
                         [--definition 名字 …] [--general] [--day 股票 日期 upheld|cleared [反馈编号] …]
    uv run python $P write <pattern> (参数同 check) --hold 稿.json
    uv run python $P remark <pattern> --round R <贴在哪> --text 那一句 --hold 稿.json
    uv run python $P post <pattern> --from 稿.json --factcheck 核对结果.md [--factcheck 核对结果.md …]
    uv run python $P list <pattern> [--json]
    uv run python $P revoke-list <pattern> [--json]
    uv run python $P revoke <pattern> <说明编号> (--reply 回答记录编号 | --quote 他的原话) [--round R]

<贴在哪> 恰好给一样:--question 题号 / --feedback 他的反馈编号 / --sample 样本编号 / --chart 股票 日期。
- check:「读成 X」改之前先跑。打印判定与理由:「写」照改、改完 write;「省」照改、不写说明;「改成题」不改这一处,
  照理由摆一道题;每种判定后面打印接着做什么。改成题以 1 退出。不写任何文件。
- write:改完、账本记好之后跑(指着的读法、条件要已在账本里)。再判一遍,是「写」才写成稿;「省」打印省掉的
  理由、以 0 退出;「改成题」、形状不对、read / change 里查到内部词打印「没写：」加原因,以 1 退出,一个文件也不写。
- 会话写的说明(write、remark)贴之前要过事实核对(path2_web/annotation/factcheck.py):--hold 把这条说明写成稿(上面
  那几道照样核,不上页面,打印指纹);派核对员照稿核(factcheck.py show 给它看稿),结果写进轮次目录
  <pattern>/factcheck/;再 post <pattern> --from 稿 --factcheck 结果 贴上页面,打印编号。没给结果、结果里没有这一份
  (稿改过之后要重核)、核对报了问题,都拒贴(「没写：」加原因,以 1 退出);不带 --hold 的 write、remark 也拒。
- --read / --change:写给他看的白话,「你这句我读成 X，所以改成 Y」的 X 与 Y;--reading / --condition 指账本里的键,
  其余几样是会话另报的这句还碰到什么(各是什么见模块说明「一条说明的字段」);--day 可以给几次,每次三四个值。
- remark:写一条其余说明的稿(不判写不写),--text 里查到内部词同样拒写。
- list:这个 pattern 还贴着的说明(挪出去的旁注也在,由 move_out.py 写;页面只显示其中别处看不出没处理的)。
- revoke-list:他点了「不对」、还没撤回的说明,带要改回去的几处(账本里的读法、条件、判下的日子)与他点的时刻、机器。
  下一轮开头照它把那几处改回去,每条改完跑 revoke。
- revoke:记一条撤回;--reply 是他点的那个「不对」的记录编号(revoke-list 里有),他在对话里说的就给 --quote 原话。
- 试跑用:--rounds-dir(轮次目录,缺省是本仓库的 outputs/annotation_rounds)、--annotation-dir(标注目录,缺省是配置
  里的)、--mapping(账本所在的 mapping 文件,缺省按 pattern 查注册表)、--apps-pkg(app 所在的包)。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DRAFTING = ("check", "write", "remark", "post")


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("pattern", help="标注里的 pattern 名")
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
    common.add_argument("--annotation-dir", help="标注目录(试跑用;缺省是配置里的)")
    common.add_argument("--mapping", help="账本所在的 mapping 文件(试跑用;缺省按 pattern 查注册表)")
    common.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    ap = argparse.ArgumentParser(description="贴在页面上的说明")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (("check", "「读成 X」改之前判:省 / 写 / 改成题"), ("write", "改完写「读成 X」"),
                       ("remark", "写一条其余说明")):
        p = sub.add_parser(name, parents=[common], help=text)
        p.add_argument("--round", required=True, help="哪一轮(round 文件名去掉 .json)")
        where = p.add_mutually_exclusive_group(required=True)
        where.add_argument("--question", help="贴在哪道题旁(题号)")
        where.add_argument("--feedback", help="贴在哪条反馈旁(他的反馈编号)")
        where.add_argument("--sample", help="贴在哪张样本旁(样本编号)")
        where.add_argument("--chart", nargs=2, metavar=("SYMBOL", "DATE"), help="贴在哪张图旁(股票、日期)")
        if name != "check":
            p.add_argument("--hold", metavar="稿", help="不贴,写成稿交给事实核对")
        if name == "remark":
            p.add_argument("--text", required=True, help="那一句(写给他看的白话)")
            continue
        p.add_argument("--read", required=True, help="读成 X 的 X(写给他看的白话)")
        p.add_argument("--change", required=True, help="所以改成 Y 的 Y(写给他看的白话)")
        p.add_argument("--reading", action="append", default=[], help="账本里记的读法 <记录编号>/<行号>(可几次)")
        p.add_argument("--condition", action="append", default=[], help="账本里改了的条件 where(可几次)")
        p.add_argument("--stock", action="append", default=[], help="还碰到的别的股票(可几次)")
        p.add_argument("--other-feedback", action="append", default=[], help="还碰到的别的反馈(可几次)")
        p.add_argument("--definition", action="append", default=[], help="读了或改了的定义(可几次)")
        p.add_argument("--general", action="store_true", help="推出了一条通用的读法")
        p.add_argument("--day", action="append", nargs="+", default=[], metavar="V",
                       help="这句读法判下的一天带不带那条反馈的毛病:股票 日期 upheld|cleared [反馈编号](可几次)。"
                            "不给反馈编号,说的是这天整体该不该买;你判的逐天已记进账本的,这里照样报一遍,拿它和他标过的"
                            "日子比")
    p = sub.add_parser("post", parents=[common], help="照核过的稿贴一条说明")
    p.add_argument("--from", dest="from_hold", required=True, metavar="稿", help="write / remark --hold 写的稿")
    p.add_argument("--factcheck", action="append", default=[], metavar="结果",
                   help="核过这条说明的事实核对结果(在轮次目录 <pattern>/factcheck/ 里;可给几次)")
    p = sub.add_parser("list", parents=[common], help="还贴着的说明")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("revoke-list", parents=[common], help="他点了不对、还没撤回的")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("revoke", parents=[common], help="记一条撤回")
    p.add_argument("remark", help="说明编号")
    how = p.add_mutually_exclusive_group(required=True)
    how.add_argument("--reply", help="他点的那个「不对」的记录编号")
    how.add_argument("--quote", help="他在对话里说这句不对的原话")
    p.add_argument("--round", help="哪一轮撤回的")
    return ap


def _rounds(a, cfg) -> Path:
    from path2_web.config import rounds_dir
    return Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)


def _cfg(a, cfg):
    from path2_web.config import load_config, with_annotation_dir
    cfg = cfg if cfg is not None else load_config()
    return with_annotation_dir(cfg, a.annotation_dir) if a.annotation_dir else cfg


def _ledger_and_nodes(a):
    """(账本, app 的 node 名)。给了 --mapping 只读它、没有 node 名;否则按 pattern 查注册表(还没有 app 为空账本)。"""
    from path2_web.annotation import ledger as L
    from path2_web.annotation.revision import _find_mapping
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import mapping_path, node_ids
    if a.mapping:
        return L.load(a.mapping), ()
    found = _find_mapping(a.pattern, PatternRegistry(a.apps_pkg))
    if found is None:
        return L.read_session(None), ()
    return L.load(mapping_path(found[1])), node_ids(found[1])


def _draft(a) -> dict:
    """命令行参数 → 会话给的那部分(remarks 模块说明「一条说明的字段」)。"""
    d = {"round": a.round}
    if a.question:
        d["question"] = a.question
    elif a.feedback:
        d["feedback"] = a.feedback
    elif a.sample:
        d["sample"] = a.sample
    else:
        d["symbol"], d["date"] = a.chart
    if a.cmd == "remark":
        return {**d, "kind": "remark", "text": a.text}
    d.update(kind="read_as", read=a.read, change=a.change)
    for key, attr in (("readings", "reading"), ("conditions", "condition"), ("stocks", "stock"),
                      ("other_feedback", "other_feedback"), ("definitions", "definition")):
        if getattr(a, attr):
            d[key] = list(getattr(a, attr))
    if a.general:
        d["general"] = True
    days = []
    for v in a.day:
        if len(v) not in (3, 4):
            raise ValueError(f"--day 要三四个值(股票 日期 upheld|cleared [反馈编号]),实为 {v}")
        days.append({"symbol": v[0], "date": v[1], "value": v[2], **({"feedback": v[3]} if len(v) == 4 else {})})
    if days:
        d["days"] = days
    return d


NAMES = {"skip": "省", "write": "写", "ask": "改成题"}
NEXT = {     # check 的每种判定接着怎么做
    "skip": "照改，不写说明",
    "write": "照改；账本先记好（读法、条件，ledger.py），再 write … --hold 写成稿，派事实核对，核过再 post。"
             "读法的值只记在账本里，说明只写给他看的这句、指着账本的键",
    "ask": "这一处这一轮不改。照上面对不上的地方摆一道 reading 题，贴着对不上的那张图，选项写两种读法各会怎样；他答了下一轮再改",
}


def run(a, cfg: dict | None = None) -> tuple[str, int]:
    """照子命令判、写或读,返回 (要打印的, 退出码)。"""
    from path2_web.annotation import internal_words as iw
    from path2_web.annotation import remarks as RA
    from path2_web.annotation.store import read_annotations
    from path2_web.config import machine_name
    cfg = _cfg(a, cfg)
    rounds = _rounds(a, cfg)
    if a.cmd in DRAFTING:
        led, nodes = _ledger_and_nodes(a)
        f = RA.facts(read_annotations(cfg), led, rounds, a.pattern, nodes)
        if a.cmd == "post":
            return _post(a, f, rounds, cfg)
        draft = _draft(a)
        if a.cmd == "check":
            dec = RA.decide(draft, f)
            lines = [f"判定：{NAMES[dec.outcome]}"] + [f"- {r}" for r in dec.reasons]
            words = iw.find(f"{draft['read']}\n{draft['change']}", (a.pattern, *nodes)) if dec.outcome == RA.WRITE else []
            if words:
                lines.append("另：" + iw.describe(words))
            lines.append("接着：" + NEXT[dec.outcome])
            return "\n".join(lines), 1 if dec.outcome == RA.ASK else 0
        if not a.hold:
            return ("没写：会话写的说明贴之前要过事实核对：加 --hold <稿> 写成稿、派核对员核，"
                    "核过再 post <pattern> --from <稿> --factcheck <结果>"), 1
        why = RA.unwritable(draft, f)
        if why:
            skipped = len(why) == 1 and why[0].startswith("省掉")
            return (why[0] if skipped else "没写：" + "；".join(why)), 0 if skipped else 1
        from path2_web.annotation import factcheck as FC
        h = FC.write_hold(Path(a.hold), "remark", a.pattern, draft)
        return f"稿写好了：{a.hold}（指纹 {h.stamp}，还没贴：派核对员照稿核，核过再 post --from 贴）", 0
    reading = RA.read(rounds, a.pattern)
    tail = [f"读不出的文件：{p}" for p in reading.problems]
    if a.cmd == "list":
        if a.json:
            return json.dumps(reading.remarks, ensure_ascii=False, indent=1), 0
        return "\n".join(([_line(n) for n in reading.remarks] or ["没有贴着的说明"]) + tail), 0
    if a.cmd == "revoke-list":
        todo = RA.to_revoke(reading, RA.wrong_marks(read_annotations(cfg)), a.pattern)
        if a.json:
            return json.dumps([{"remark": n, "wrong": m.__dict__} for n, m in todo], ensure_ascii=False, indent=1), 0
        out = []
        for n, m in todo:
            out.append(_line(n) + f"\n  他点了不对:{m.at}（{m.machine}，记录 {m.record}）")
            out += [f"  要改回去:{x}" for x in _undo(n)]
        return "\n".join((out or ["没有要撤回的"]) + tail), 0
    if a.cmd == "revoke":
        e = RA.revoke(rounds, a.pattern, a.remark, machine=machine_name(cfg), reply=a.reply, quote=a.quote,
                      round=a.round)
        return f"撤回记好了：{e['remark']}", 0
    raise ValueError(f"认不出的子命令 {a.cmd}")


def _post(a, f, rounds: Path, cfg: dict) -> tuple[str, int]:
    """照核过的稿贴一条说明:稿要是这个 pattern 的说明;写之前那几道与事实核对的闸由 remarks.write 再过一遍。"""
    from path2_web.annotation import factcheck as FC
    from path2_web.annotation import remarks as RA
    from path2_web.config import machine_name
    try:
        h = FC.read_hold(Path(a.from_hold))
    except FC.Refused as e:
        return "没写：" + "；".join(e.reasons), 1
    if h.kind != "remark" or h.pattern != a.pattern:
        what = "说明" if h.kind == "remark" else "题"
        return f"没写：{a.from_hold} 是 {h.pattern} 的一份{what}，不是 {a.pattern} 的说明", 1
    try:
        n = RA.write(rounds, a.pattern, h.content, f, machine=machine_name(cfg), factcheck=a.factcheck)
    except RA.Refused as e:
        skipped = len(e.reasons) == 1 and e.reasons[0].startswith("省掉")
        return (e.reasons[0] if skipped else "没写：" + "；".join(e.reasons)), 0 if skipped else 1
    return f"写好了：{n['id']}", 0


def _line(n: dict) -> str:
    where = (f"题 {n['question']}" if "question" in n else f"反馈 {n['feedback']}" if "feedback" in n
             else f"样本 {n['sample']}" if "sample" in n else f"图 {n['symbol']} {n['date']}")
    said = (f"读成「{n['read']}」，所以「{n['change']}」" if n["kind"] == "read_as"
            else "挪出去的旁注（这一轮没做、下一轮处理）" if n["kind"] == "deferred" else f"说明「{n['text']}」")
    return f"{n['id']}（{n['round']}，贴在{where} 旁）{said}"


def _undo(n: dict) -> list[str]:
    """撤回这条要改回去的几处。"""
    out = [f"账本读法 {k}" for k in n.get("readings") or ()]
    out += [f"账本条件 {k}(及 app 里它对应的那条)" for k in n.get("conditions") or ()]
    out += [f"判下的 {d['symbol']} {d['date']} {d['value']}" + (f"(对 {d['feedback']})" if "feedback" in d else "")
            for d in n.get("days") or ()]
    if n.get("general"):
        out.append("这句推出的通用读法(用到它的别处一并改回)")
    for key, name in (("stocks", "股票"), ("other_feedback", "反馈"), ("definitions", "定义")):
        if n.get(key):
            out.append(f"连带碰到的{name}:{'、'.join(n[key])}")
    if n["kind"] != "read_as":
        return ["照这句说明改正(其余说明不指着账本,读他附的话或在会话里问他哪里不对)"]
    return out or ["这句说的改动(说明里没有指着账本的键,照「所以」那句改回)"]


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 缺省读网页那份配置(测试传临时目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation.remarks import Refused
    a = _parser().parse_args(argv)
    try:
        text, code = run(a, cfg)
    except Refused as e:                    # 形状不对、指着的东西不在、已撤回过
        text, code = ("没写：" if a.cmd in ("write", "remark", "post", "revoke") else "没判：") + "；".join(e.reasons), 1
    except (ValueError, OSError) as e:      # LedgerError 是 ValueError
        text, code = f"读不了：{e}", 1
    print(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
