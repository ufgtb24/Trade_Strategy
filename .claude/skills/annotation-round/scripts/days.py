"""skill 判的逐天的命令行(annotation-round skill,第 4 步「判同一次形状上新挪出来的买点日」与交还):要判哪几天、
给逐天判读代理的材料、照它交回的结果记账与摆题、交还时分方向的天数。判法与口径全在
path2_web/annotation/skill_days.py 的模块说明,这里只是外壳。

    P=.claude/skills/annotation-round/scripts/days.py
    uv run python $P material <R> --out <材料文件> [--feedback 反馈编号…]
    uv run python $P apply    <R> <判读结果文件>…
    uv run python $P ask      <R> <反馈编号> <日期> [--rank N] [--text 补一句]
    uv run python $P count    <R>

<R> 是这一轮的 round 文件,pattern 从它里面读;题摆进它所在的轮次目录。每个子命令都用现在的 app 把有反馈的股票重跑
一遍(一两分钟)。
- material:要判的日子(同一次形状上、他标的范围外、这一版在买、他没逐天说过、不是他的正样本日、skill 也还没判过的),
  一条反馈一块材料写进 --out(他标的那几天、原话连同挂的阶段与现象时段、引到的特征定义、两边各附 K 线上量得出的事实、
  看图命令;不放 app 的条件与门槛),打印每条反馈几天。没有要判的打印一句、不写文件。--feedback 只备这几条的。
- apply:照逐天判读代理交回的结果办(按反馈分份派的几份一起给,先并成一份)——带着 / 不带着记成 skill 判的(账本 by_session.days,理由照写),读不出的摆成
  逐天题(不带推荐),同一天已经摆着逐天题的不记不摆,问读法的列出来由你出读法题;打印判了几天(分方向)、摆了几道、要出读法题的、
  要判却没交回的、交回了却不在要判的日子里的。末行的版本指纹对不上现在的 app、有认不出的行,一处都不写,以 1 退出。
- ask:手摆一道逐天题(这一天要在要判的日子里;原话、阶段、现象时段、特征定义照标注备齐,不带推荐)。
- count:交还那几句用——每条有 skill 判的日子的反馈,这一版还在买、他没亲口改过的,判还带毛病几天、不带几天、各是
  哪几天,这一轮判的与他改过判的另标。交还前的检查(check.py handback)打印同一组数。

选项(写在子命令后面):--mapping(直接给 mapping 文件,试跑用)、--apps-pkg(app 所在的包,试跑用)、
--annotation-dir(标注目录,试跑用)。账本只经 path2_web/annotation/ledger.py 写(judge 拒他亲口判过的那天),题只经
path2_web/annotation/questions.py 摆。读不出、拒写打印「没做：…」以 1 退出。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = ("规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/agents.md"
          "「逐天判读」一段")
LOOK = ".claude/skills/annotation-round/scripts/look.py"


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="skill 判的逐天")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("material", "apply", "ask", "count"):
        p = sub.add_parser(name)
        p.add_argument("round", help="这一轮的 round 文件")
        if name == "material":
            p.add_argument("--out", required=True, help="材料写到哪(给逐天判读代理读)")
            p.add_argument("--feedback", nargs="+", default=[], help="只备这几条反馈的")
        if name == "apply":
            p.add_argument("result", nargs="+", help="逐天判读代理交回的结果文件(分份派的几份一起给)")
        if name == "ask":
            p.add_argument("fid", help="反馈编号")
            p.add_argument("date", help="问的那一天 YYYY-MM-DD")
            p.add_argument("--rank", type=int, default=None, help="要紧程度(缺省排在逐天题该在的后面)")
            p.add_argument("--text", help="题干补一句(可选)")
        p.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
        p.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
        p.add_argument("--annotation-dir", help="标注目录(试跑用)")
    return ap


def _label(f, fid: str) -> str:
    """一条反馈的一句标签:编号(股票 他标的那几天)。"""
    fb = f.feedback[fid]
    span = fb["start"] if fb["start"] == fb["end"] else f"{fb['start']}～{fb['end']}"
    return f"{fid}（{fb['symbol']} {span}）"


def run(a, cfg: dict | None = None) -> int:
    """照解析好的参数跑一个子命令(material / apply / ask / count,说法见模块说明);返回退出码。cfg 给测试传临时标注
    目录的配置。"""
    from path2_web.annotation import backlog, revision
    from path2_web.annotation import ledger as L
    from path2_web.annotation import questions as Q
    from path2_web.annotation import round_checks as rc
    from path2_web.annotation import skill_days as SD
    from path2_web.annotation.store import read_annotations
    from path2_web.app_version import app_ver
    from path2_web.config import load_config, machine_name, with_annotation_dir
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import mapping_path
    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    pattern = rc.load_round(a.round)["pattern"]
    reg = PatternRegistry(a.apps_pkg)
    f = backlog.gather(pattern, a.round, cfg=cfg, registry=reg, mapping_file=a.mapping)
    found = revision._find_mapping(pattern, reg)
    m, mod = found
    mapping_file = Path(a.mapping) if a.mapping else mapping_path(mod)
    ver = app_ver(mod)
    if a.cmd == "count":
        rows = SD.count(f, since=f.rounds[-1].backlog.get("at"))
        print(f"skill 判的逐天（这一版还在买、他没亲口改过的）：{'没有' if not rows else ''}")
        for line in SD.count_lines(rows, lambda fid: _label(f, fid)):
            print(line)
        return 0
    read = read_annotations(cfg)
    history = read["name_history"]["by_name"]
    if a.cmd == "material":
        want = SD.to_judge(f, a.feedback)
        if not want:
            print("没有要判的日子" + (f"（只看了 {'、'.join(a.feedback)}）" if a.feedback else ""))
            return 0
        runs = revision._day_runs(mod, cfg, {f.feedback[fid]["symbol"] for fid in want}, m["reference"])
        pieces = SD.material(f, read["state"], runs, history=history, only=a.feedback)
        Path(a.out).write_text(SD.render(pieces, app=m["app"], app_ver=ver, look=LOOK) + "\n", encoding="utf-8")
        print(f"材料写到了 {a.out}：{len(pieces)} 条反馈、{sum(len(p.days) for p in pieces)} 天")
        for p in pieces:
            print(f"- {_label(f, p.fid)}：{len(p.days)} 天")
        return 0
    page = L.page_values(read, pattern)
    if a.cmd == "ask":
        if a.fid not in f.feedback:
            print(f"没做：{a.fid} 不是这个 pattern 现在作数的反馈")
            return 1
        if a.date not in SD.to_judge(f, [a.fid]).get(a.fid, ()):
            print(f"没做：{a.fid} 的 {a.date} 不在要判的日子里（这一版不买、他判过、是他的正样本日，或 skill 已判过）")
            return 1
        if SD.open_day_question(f.reading, a.fid, a.date) is not None:
            print(f"没做：{a.fid} 的 {a.date} 已经摆着一道逐天题")
            return 1
        q = SD.day_question(f.feedback[a.fid], a.date, read["state"], history=history,
                            rank=a.rank if a.rank is not None else SD.DAY_RANK, rnd=Path(a.round).stem, text=a.text)
        made = Q.place(f.rounds_dir, pattern, q, machine=machine_name(cfg))
        print(f"摆好了：{made['id']}  {made['symbol']} {made['date']}  问 {a.fid}（不带推荐）")
        return 0
    result = SD.merge([SD.parse_result(Path(x).read_text(encoding="utf-8")) for x in a.result])
    done = SD.apply(f, result, app_ver=ver, mapping_file=mapping_file, state=read["state"], history=history,
                    page=page, machine=machine_name(cfg), rnd=Path(a.round).stem, mod=None if a.mapping else mod)
    up = sum(len(d[L.UPHELD]) for d in done.judged.values())
    cl = sum(len(d[L.CLEARED]) for d in done.judged.values())
    print(f"判了 {up + cl} 天：还带毛病 {up} 天、不带 {cl} 天")
    for fid, d in sorted(done.judged.items()):
        print(f"- {_label(f, fid)}：带着 {'、'.join(d[L.UPHELD]) or '无'}；不带着 {'、'.join(d[L.CLEARED]) or '无'}")
    print(f"读不出、摆成逐天题 {len(done.asked)} 天（页面上同一条反馈的几天是一道，这些归到 {len({fid for _, fid, _ in done.asked})} 条反馈）" + ("：" + "、".join(f"{q}（{fid} {d}）" for q, fid, d in done.asked)
                                                if done.asked else ""))
    if done.already:
        print("同一天已经摆着逐天题、这几行没记没摆：" + "、".join(f"{fid} {d}" for fid, d in done.already))
    if done.reading:
        print("要你出读法题的（一条反馈说了两样、其中一样是形状本身就有的，问他毛病指哪样）：")
        for fid, d, why in done.reading:
            print(f"- {_label(f, fid)} {d}：{why}")
        print("  照 questions.md 各摆一道 reading 题，问他毛病指哪样；他答了，这几天再判一遍")
    if done.missing:
        print("要判却没交回的：" + "、".join(f"{fid} {d}" for fid, d in done.missing)
              + "。只为这几条反馈重备材料（material 带 --feedback）再派一次")
    if done.extra:
        print("交回了、却不在要判的日子里的（没记）：" + "、".join(f"{fid} {d}" for fid, d in done.extra))
    return 0


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 给测试传临时标注目录的配置。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    from path2_web.annotation import backlog, skill_days
    from path2_web.annotation import questions as Q
    from path2_web.annotation.ledger_legacy import LedgerError
    try:
        code = run(a, cfg)
    except (skill_days.Refused, backlog.BacklogError, Q.Refused, LedgerError, OSError, ValueError) as e:
        print(f"没做：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
