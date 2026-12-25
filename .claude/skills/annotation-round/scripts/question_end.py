"""题的另几种结束(他答了、点「不问了 / 先放着」之外)的会话侧命令:他后来的话盖掉了这道题问的那句;引的标注他全改过;换图;他在它接替的旧题上答了。结束记录
存在哪、长什么样见 path2_web/annotation/questions.py 的模块说明「题的结束」,依据怎么核见 path2_web/annotation/
backlog.py 的 supersede、outdate、replace、settle;这里只是外壳。问某一天的题那天这一版不再买的由交还前的检查(check.py
handback)自己写,分了条的题、逐天题引的标注他全改过的由定格自己写,都不经这条命令。

    P=.claude/skills/annotation-round/scripts/question_end.py
    uv run python $P superseded <pattern> <题号> --quote 他的原话 --said YYYY-MM-DD
                         (--transcript 对话记录.jsonl [--transcript …] | --record 标注里的记录编号) [--round R]
    uv run python $P outdated   <pattern> <题号> [--round R]
    uv run python $P replaced   <pattern> <题号> --by 接替它的题号 [--round R]
    uv run python $P settled    <pattern> <题号> --on 他答的那道旧题 [--round R]

- superseded:他后来的话盖掉了这道题问的那句(盖不盖由你照 references/questions.md 判)。--quote 是盖掉它的那句他的
  原话,--said 是他说这话的日子;原话在这次对话里说的给 --transcript(在他打的字里逐字找),在页面上写的给 --record
  (那条反馈、样本、框、特征或 pattern 现在的文字里逐字找)。找不到就不写。
- outdated:没分条的旧题、该不该买的题,引的标注他全改过或删了,不用再问;脚本核过真的全改过才写。
- replaced:题举的图这一版变了,另摆好接替它的题(questions.py place)之后,写这道题由它接替;接替的题要还摆着,引着
  同样几条标注的同样几句原话(或关于哪件事一字不差)。
- settled:它接替的旧题撤下时他正写着,后来在旧题上答了(questions.py answers 照样列那个回答),这道问的也就定下了:这道撤掉,旧题
  连同他的回答回到页面上。他答过以后才摆的、问的有旧题没问的,不写。
- --round:哪一轮写的(round 文件名去掉 .json);两轮之间写的不带。
- 试跑用:--rounds-dir(轮次目录,缺省是本仓库的 outputs/annotation_rounds)、--annotation-dir(标注目录,--record
  在它里面找)。

写成打印「写了：…」,以 0 退出;不写打印「没写：」加每条原因,以 1 退出,一个文件也不写。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("pattern", help="标注里的 pattern 名")
    common.add_argument("question", help="题号 q-<机器名>-<序号>")
    common.add_argument("--round", help="哪一轮写的(round 文件名去掉 .json);两轮之间写的不带")
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
    common.add_argument("--annotation-dir", help="标注目录(试跑用;--record 在它里面找)")
    ap = argparse.ArgumentParser(description="题的另几种结束")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("superseded", parents=[common], help="他后来的话盖掉了这道题问的那句")
    p.add_argument("--quote", required=True, help="盖掉它的那句他的原话")
    p.add_argument("--said", required=True, help="他说这话的日子 YYYY-MM-DD")
    p.add_argument("--transcript", action="append", default=[], help="对话记录(原话在这次对话里说的)")
    p.add_argument("--record", help="标注里那条记录的编号(原话在页面上写的)")
    sub.add_parser("outdated", parents=[common], help="没分条的题引的标注他全改过、不用再问")
    p = sub.add_parser("replaced", parents=[common], help="换图:另摆好的题接替它")
    p.add_argument("--by", required=True, help="接替它的题号")
    p = sub.add_parser("settled", parents=[common], help="他在它接替的旧题上答了,这道问的也定下了")
    p.add_argument("--on", required=True, help="他答的那道旧题的题号")
    return ap


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    from path2_web.annotation import backlog
    from path2_web.annotation import questions as Q
    from path2_web.config import load_config, machine_name, rounds_dir, with_annotation_dir
    try:
        cfg = load_config()
        if a.annotation_dir is not None:
            cfg = with_annotation_dir(cfg, a.annotation_dir)
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
        if a.cmd == "superseded":
            e = backlog.supersede(rounds, a.pattern, a.question, a.quote, a.said, machine=machine_name(cfg),
                                  transcripts=[Path(t) for t in a.transcript], record=a.record, cfg=cfg, rnd=a.round)
            print(f"写了：{a.question} 由他 {e['said']} 的话盖掉「{e['quote']}」")
        elif a.cmd == "outdated":
            e = backlog.outdate(rounds, a.pattern, a.question, machine=machine_name(cfg), cfg=cfg, rnd=a.round)
            print(f"写了：{a.question} 引的 {'、'.join(e['refs'])} 他都改过，不再问")
        elif a.cmd == "settled":
            e = backlog.settle(rounds, a.pattern, a.question, a.on, machine=machine_name(cfg), cfg=cfg, rnd=a.round)
            print(f"写了：{a.question} 问的他在 {e['on']} 上答了，不再问；{e['on']} 回到页面上，答案在那里改")
        else:
            e = backlog.replace(rounds, a.pattern, a.question, a.by, machine=machine_name(cfg), rnd=a.round)
            print(f"写了：{a.question} 由 {e['by']} 接替")
        return 0
    except Q.Refused as e:
        print("没写：")
        for r in e.reasons:
            print(f"- {r}")
        return 1
    finally:
        print(REREAD)


if __name__ == "__main__":
    raise SystemExit(main())
