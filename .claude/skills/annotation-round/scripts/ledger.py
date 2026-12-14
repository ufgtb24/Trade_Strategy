"""写会话账本(mapping.yaml 的会话段)的命令行:annotation-round 的会话写账本只经它。判法与格式全在
path2_web/annotation/ledger.py(模块说明写了前提、校验、固定句),这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/ledger.py <P> <子命令> ...

<P> 是标注里的 pattern 名,mapping 文件由它找(写了这个 pattern 的那个 app 的 mapping.yaml)。子命令:

    snapshot <R> [--save-before]                       把 round 文件里的快照写进去(续跑补写、还没有 app 那一轮建好 app 后)
    add --where W --from ID... --head H --text T       新加一条条件行
    append (--where W | --row N) [--head H] --text T   在已有那一行后面接着写(可换开头词)
    tag <反馈编号> <标签> [--round R] [--where W | --row N]
                                                       挂或换原因标签(redefined 要找得到用户同意的记录:账本里有就直接挂;
                                                       --round 让它也查本轮 .plan.md 的 @redefined 回答,查到就把那句回答
                                                       在同一次写入里记进账本——接在 from 含那几条反馈的行后面,几行时用
                                                       --where 或 --row 指明,一行都没有就新起 noted 行)
    untag <反馈编号>                                    去掉原因标签
    verdict <反馈编号> 还算|不算 <日期>... [--move]       记逐天判断(某天已在另一边时要 --move 才挪)
    outbound (--where W | --row N) --choice setback|invalidation [--quote Q] [--how H] [--new [--from ID...]] [--head H]
                                                       出局核对、上限题的作答(接在已有行后面时,原行开头词是
                                                       from_definition / by_session 的自动换成 from_choice)
    between (--where W | --row N) --quote Q [--charts C] [--extra X] [--setback | --invalidation] [--new [--from ID...]]
            [--head H]                                 两轮之间的决定(--setback:他只说了「以后别买」、没明说这一次
                                                       从此不买,句中带固定标志「按 setback 理解」;--invalidation:他
                                                       明说这样就算这次失败,句中带固定标志「用户明说这样就算这次失败」,
                                                       出局清单核对只认带它的两轮之间的话)
    said <反馈编号> --symbol S --verdict 还算|不算 --days D... --quote Q [--where W | --row N] [--new] [--proposal P]
         [--move] [--setback]                          两轮之间对逐天说的话(逐天判断和原话一次记)
    escalation --issue I --ids ID... --answer accept|hindsight|retranslate|mark [--charts C] [--where W | --row N]
               [--new] [--head H]                      升级题的作答
    cut (--where W | --row N) --choice CH --charts C [--end start|end] [--cuts CID... [--round R]]
        [--new [--from ID...]] [--head H]              切法题的作答(开头词同 outbound,要改切法的作答 change /
                                                       intended / to:<node> / separate 落在 <node>.cut 行上自动是
                                                       pending、落在别的行上要给 --head;新起的行 where 写成
                                                       <node>.cut,一个 node 一行)。CH:change / keep / intended /
                                                       casual / to:<node> / separate / prevail:<编号> / absent / merge /
                                                       text_dates(含义见 --help);--end:作答说的是哪一头;--cuts:这道题问的
                                                       是哪几份切法记录,同一次写入里接一句「对着切法记录」
    consent --ids ID... --quote Q [--where W | --row N] [--new]
                                                       用户同意这几条反馈「不再作数」
    cite (--where W | --row N) --feature F --item I... --use block|require [--user] [--new [--from ID...] --head H]
                                                       写明这条条件对的是特征 F 的哪几条(I 写成「有一种就算 1」
                                                       「有一种就算 1 / 口径 1」;block:这一条成立就挡,require:成立
                                                       才过;句中写「会话读出」,--user 是用户在题里答了的,写「用户
                                                       定」)。F、I 要在标注里现在的定义里找得到(读标注只经
                                                       read_annotations)
    reading (--where W | --row N) --fid F --line K --text T [--round R] [--new [--from ID...] [--head H]]
                                                       记会话对反馈或样本 F 的 note 第 K 行取的读法 T(只有一行的写 1;
                                                       句中写「读法（会话读出）」、那一行的指纹,不抄原话)。接在
                                                       from 含 F 的那一行后面;--new 新起一行时 from 缺省是 F、开头词
                                                       缺省 noted。F 要是这个 pattern 的反馈或样本、第 K 行要有字(读
                                                       标注只经 read_annotations;给 --round 按这一轮定格时的标注,
                                                       指纹取你读到的那一版字,不给按现在的)
    source (--where W | --row N) --feature F... [--item I [--user]] [--round R] [--new [--from ID...] --head H]
                                                       写明这条条件出自哪几个特征(F 写编号或名字;句中记编号和写下时
                                                       的名字;每个特征要在这一行 from 的某条记录的原话里被引用,主动
                                                       引用、自动匹配都算,退出的不算);--item:对着这个特征定义里的
                                                       哪一条(只配一个 --feature;句中写「会话读出」,--user 写「用户
                                                       定」)
    cutref (--where W | --row N) --cuts CID... [--round R] [--new [--from ID...] --head H]
                                                       写明这条条件对着哪几份切法记录(要是这个 pattern 的)
    reads (--where W | --row N) --node NODE... [--line RID/K...] [--round R] [--new [--from ID...] --head H]
                                                       声明这条条件读哪个 node 的段、从哪几行推出(行号从 1 起;那几条
                                                       记录要在这一行的 from 里;--new 时 from 缺省就是它们)
    rename <旧名> <新名> [--where W | --row N] [--new]  记 node 改名(缺省接在 where 为新名的那一行;没有就 --new 新起
                                                       noted 行)
    standardize --batch B --table T [--answers A]     记旧反馈标准化那一批:新起 noted 行(where none,from 是这一批换了的
                                                       这个 pattern 的记录,读标注只经 store),句中写批次、表文件、用户
                                                       每道题的回答
    source、cutref、reads、rename 读标注只经 read_annotations;不是 --mapping 试跑时,node 名要是这个 app 现在的 node
    (rename 的旧名不能还在)。

接着写已有的行时,where 重名(老账本里可能有)就用 --row 指明(条件的行号,从 1 起;可以和 --where 一起给)。--new
新起的行 where 不能和已有的行重名(没点 node 的 none 除外)。

全局参数(写在子命令前):--date(记账的日期,缺省今天)、--mapping(直接给 mapping 文件,试跑用:不查注册表,也不做
mapping 整体那一项校验)、--apps-pkg(app 所在的包,试跑用)。
写成功打印写了什么、落在哪;拒写打印「没写：<原因>」并以 1 退出,原文件一个字没动。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/ledger.md"
ROW_HELP = "条件的行号(从 1 起):where 重名时指明是哪一行"


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="写会话账本(mapping.yaml 的会话段)")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("--date", help="记账的日期 YYYY-MM-DD(缺省今天)")
    ap.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("snapshot", help="把 round 文件里的快照写进会话段")
    p.add_argument("round")
    p.add_argument("--save-before", action="store_true", help="写之前先把 mapping 原样存成 <R>.mapping-before.yaml")

    p = sub.add_parser("add", help="新加一条条件行")
    p.add_argument("--where", required=True)
    p.add_argument("--from", dest="from_ids", nargs="*", default=[])
    p.add_argument("--head", required=True)
    p.add_argument("--text", required=True)

    p = sub.add_parser("append", help="在已有那一行后面接着写")
    p.add_argument("--where")
    p.add_argument("--row", type=int, help=ROW_HELP)
    p.add_argument("--head")
    p.add_argument("--text", required=True)

    p = sub.add_parser("tag", help="挂或换原因标签")
    p.add_argument("fid")
    p.add_argument("tag")
    p.add_argument("--round", help="本轮 round 文件(挂 redefined 时也查同名 .plan.md 里的回答,查到就记进账本)")
    p.add_argument("--where", help="redefined 的同意记录接在哪一行(from 含那几条反馈的行不止一行时)")
    p.add_argument("--row", type=int, help=ROW_HELP)

    p = sub.add_parser("untag", help="去掉原因标签")
    p.add_argument("fid")

    p = sub.add_parser("verdict", help="记逐天判断")
    p.add_argument("fid")
    p.add_argument("verdict", help="还算 / 不算")
    p.add_argument("days", nargs="+")
    p.add_argument("--move", action="store_true", help="这几天已记在另一边时挪过来(用户改了主意)")

    def row_args(p):
        p.add_argument("--where", help="接着写哪一行;--new 时是新行的 where(不能和已有的行重名)")
        p.add_argument("--row", type=int, help=ROW_HELP)
        p.add_argument("--new", action="store_true", help="新起一行(没有这一行时)")
        p.add_argument("--from", dest="from_ids", nargs="*", default=[])
        p.add_argument("--head", help="开头词(新起一行时有缺省;接着写时给了才换——outbound、cut 接在来源词的行后面"
                                      "时自动换成 from_choice)")

    p = sub.add_parser("outbound", help="出局核对、上限题的作答")
    row_args(p)
    p.add_argument("--choice", required=True, help="setback / invalidation")
    p.add_argument("--quote")
    p.add_argument("--how", help="改法")

    p = sub.add_parser("between", help="两轮之间的决定")
    row_args(p)
    p.add_argument("--quote", required=True)
    p.add_argument("--charts", help="对上的图:股票 日期、股票 日期(图里别用全角括号,补充说明用逗号接)")
    p.add_argument("--extra", help="补充(写不下的细节指向哪个文件之类)")
    p.add_argument("--setback", action="store_true",
                   help="他只说了「以后别买」、没明说这一次从此不买:句中带固定标志「按 setback 理解」")
    p.add_argument("--invalidation", action="store_true",
                   help="他明说这样就算这次失败:句中带固定标志「用户明说这样就算这次失败」(出局清单核对只认带它的)")

    p = sub.add_parser("said", help="两轮之间对逐天说的话")
    p.add_argument("fid")
    p.add_argument("--symbol", required=True)
    p.add_argument("--verdict", required=True, help="还算 / 不算")
    p.add_argument("--days", nargs="+", required=True)
    p.add_argument("--quote", required=True)
    p.add_argument("--where")
    p.add_argument("--row", type=int, help=ROW_HELP)
    p.add_argument("--new", action="store_true")
    p.add_argument("--proposal", help="为「还算」新起的行:会话拟的改法")
    p.add_argument("--move", action="store_true")
    p.add_argument("--setback", action="store_true", help="句中带固定标志「按 setback 理解」")

    p = sub.add_parser("escalation", help="升级题的作答")
    p.add_argument("--issue", required=True, help="组名(同摘要「升级」:旧反馈是 i-pc-1 这种 issue 值,不带的写那一处的"
                                                  "反馈编号;一行一行写的是特征编号 w-…、共享标识或 <反馈编号>/<行号>)")
    p.add_argument("--ids", nargs="+", required=True, help="这一组各处的反馈编号")
    p.add_argument("--answer", required=True, choices=["accept", "hindsight", "retranslate", "mark"])
    p.add_argument("--charts", help="去图上标时:哪几张图(图里别用全角括号,补充说明用逗号接)")
    p.add_argument("--where")
    p.add_argument("--row", type=int, help=ROW_HELP)
    p.add_argument("--new", action="store_true")
    p.add_argument("--head")

    p = sub.add_parser("cut", help="切法题的作答(新起的行 where 写成 <node>.cut,一个 node 一行)")
    row_args(p)
    p.add_argument("--choice", required=True,
                   help="change(改切法)/ keep(现在的切法对)/ intended(有意改,照他拨的)/ casual(随手拨的,照原来的认法)/ "
                        "to:<node>(这几根归 <node>)/ separate(是单独的一段)/ prevail:<编号>(以那一处为准)/ "
                        "absent(否认的那段根本不该有)/ merge(否认的那段并进前一次就对了)/ text_dates(原话里的日期就是这一块的起止)")
    p.add_argument("--charts", required=True,
                   help="涉及的几次形状:股票 日期、股票 日期(图里别用全角括号,补充说明用逗号接)")
    p.add_argument("--end", choices=["start", "end"], help="作答说的是哪一头(如「差一根无所谓」记 keep 并写明是哪一头)")
    p.add_argument("--cuts", nargs="+", default=[], help="这道题问的是哪几份切法记录(c-…),同一次写入里接一句")
    p.add_argument("--round", help="这一轮的 round 文件:按它定格时的标注核切法记录(两轮之间不给)")

    p = sub.add_parser("consent", help="用户同意这几条反馈「不再作数」")
    p.add_argument("--ids", nargs="+", required=True)
    p.add_argument("--quote", required=True)
    p.add_argument("--where")
    p.add_argument("--row", type=int, help=ROW_HELP)
    p.add_argument("--new", action="store_true")

    p = sub.add_parser("cite", help="写明这条条件对的是哪个特征的哪几条")
    row_args(p)
    p.add_argument("--feature", required=True, help="特征的名字或编号(w-…)")
    p.add_argument("--item", nargs="+", required=True, help="「有一种就算 1」「有一种就算 1 / 口径 1」这种写法,可给几条")
    p.add_argument("--use", required=True, choices=["block", "require"],
                   help="block:这一条成立就不买;require:这一条成立才买")
    p.add_argument("--user", action="store_true", help="对哪一条是用户在题里答的(缺省记成会话读出)")

    p = sub.add_parser("reading", help="记会话对某条反馈 note 某一行取的读法")
    row_args(p)
    p.add_argument("--fid", required=True, help="反馈或样本编号(f-… / s-…)")
    p.add_argument("--round", help="这一轮的 round 文件:按它定格时的标注取那一行(轮次里记账时给;两轮之间不给)")
    p.add_argument("--line", type=int, required=True, help="note 的第几行(按换行数,从 1 起;只有一行的写 1)")
    p.add_argument("--text", required=True, help="会话取的读法(会话自己的话)")

    p = sub.add_parser("source", help="写明这条条件出自哪几个特征")
    row_args(p)
    p.add_argument("--feature", nargs="+", required=True, help="特征的编号(w-…)或名字,照摘要「按特征分组」")
    p.add_argument("--item", help="对着这个特征定义里的哪一条:「有一种就算 2」这种写法(只配一个 --feature)")
    p.add_argument("--user", action="store_true", help="对着哪一条是用户在题里答的(缺省记成会话读出)")
    p.add_argument("--round", help="这一轮的 round 文件:按它定格时的标注核引用(两轮之间不给)")

    p = sub.add_parser("cutref", help="写明这条条件对着哪几份切法记录")
    row_args(p)
    p.add_argument("--cuts", nargs="+", required=True, help="切法记录编号(c-…)")
    p.add_argument("--round", help="这一轮的 round 文件:按它定格时的标注核切法记录(两轮之间不给)")

    p = sub.add_parser("reads", help="声明这条条件读哪一段(哪个 node),从哪几行推出")
    row_args(p)
    p.add_argument("--node", nargs="+", required=True, help="条件读的是哪个 node 的段")
    p.add_argument("--line", nargs="+", default=[], help="从哪几行推出:<记录编号>/<行号>(行号从 1 起)")
    p.add_argument("--round", help="这一轮的 round 文件:按它定格时的标注核行(两轮之间不给)")

    p = sub.add_parser("rename", help="记 node 改名:旧名 → 新名")
    p.add_argument("old", help="旧名")
    p.add_argument("new_name", metavar="new", help="新名")
    p.add_argument("--where", help="接着写哪一行(缺省是新名那一行)")
    p.add_argument("--row", type=int, help=ROW_HELP)
    p.add_argument("--new", action="store_true", help="新起一行(where 缺省新名,开头词 noted)")

    p = sub.add_parser("standardize", help="记旧反馈标准化那一批(新起 noted 行,from 是这一批换了的这个 pattern 的记录)")
    p.add_argument("--batch", required=True, help="写进标注的那一批:批次文件名去掉 .json(写入时打印的那个)")
    p.add_argument("--table", required=True, help="用户认过的那张表的文件(轮次目录里的路径)")
    p.add_argument("--answers", help="用户每道题的回答(他的原话,「」成对)")
    return ap


def _mapping(a):
    """(mapping 文件, app 模块或 None)。"""
    if a.mapping:
        return Path(a.mapping), None
    from path2_web.annotation.revision import _find_mapping
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import mapping_path
    found = _find_mapping(a.pattern, PatternRegistry(a.apps_pkg))
    if found is None:
        raise ValueError(f"没有哪个已注册 app 的 mapping.yaml 写了 pattern {a.pattern!r}(还没有 app,或没注册上):"
                         "跑 round_state.py 看总览")
    return mapping_path(found[1]), found[1]


def _features(cfg) -> list:
    """标注里现在的特征(只经 read_annotations 读;cfg 缺省读网页那份配置)。"""
    from path2_web.annotation.store import read_annotations
    from path2_web.config import load_config
    return read_annotations(cfg if cfg is not None else load_config())["state"]["features"]


def _state_and_history(cfg, pattern: str, round_file: str | None) -> tuple[dict, dict]:
    """标注的状态和名字历史 by_name(只经 read_annotations 读;cfg 缺省读网页那份配置)。给了 round 文件就按它定格时的
    标注(快照里的 seen),否则按现在的。"""
    from path2_web.annotation.store import read_annotations
    from path2_web.config import load_config
    seen = None
    if round_file:
        rnd = json.loads(Path(round_file).read_text(encoding="utf-8"))
        if rnd.get("pattern") != pattern:
            raise ValueError(f"round 文件 {round_file} 是 pattern {rnd.get('pattern')!r} 的,不是 {pattern!r}")
        seen = rnd["snapshot"]["seen"]
    r = read_annotations(cfg if cfg is not None else load_config(), as_of=seen)
    return r["state"], r["name_history"]["by_name"]


def _state(cfg, pattern: str, round_file: str | None) -> dict:
    """标注的状态(时点同 _state_and_history)。"""
    return _state_and_history(cfg, pattern, round_file)[0]


def _records(cfg, pattern: str, round_file: str | None) -> dict:
    """标注里这个 pattern 的样本与反馈 {编号: 记录}(时点同 _state)。"""
    from path2_web.annotation.revision import _pattern_objects
    samples, feedback = _pattern_objects(_state(cfg, pattern, round_file), pattern)
    return {**samples, **feedback}


def _cut_records(cfg, pattern: str, round_file: str | None) -> dict:
    """标注里这个 pattern 的切法记录 {编号: 记录}(时点同 _state)。"""
    return {x["id"]: {**x, "symbol": c["symbol"]} for c in _state(cfg, pattern, round_file)["charts"]
            for x in c.get("annotated_cuts", ()) if x["pattern"] == pattern}


def _batch_records(cfg, pattern: str, batch: str) -> list:
    """这一批换了的这个 pattern 的反馈与样本编号(读标注只经 store:batch_changes);批次不在 → ValueError。"""
    from path2_web.annotation.store import batch_changes
    from path2_web.config import load_config
    try:
        ops = batch_changes(cfg if cfg is not None else load_config(), batch)["ops"]
    except KeyError as e:
        raise ValueError(e.args[0]) from None
    return [op["id"] for op in ops if op["kind"] in ("feedback", "sample")
            and (op["after"] or op["before"] or {}).get("pattern") == pattern]


def run(a, cfg: dict | None = None) -> str:
    from path2_web.annotation import ledger as L
    path, mod = _mapping(a)
    kw = {"mod": mod}
    d = {"date": a.date}
    if a.cmd == "snapshot":
        rnd = json.loads(Path(a.round).read_text(encoding="utf-8"))
        if rnd.get("pattern") != a.pattern:
            raise ValueError(f"round 文件 {a.round} 是 pattern {rnd.get('pattern')!r} 的,不是 {a.pattern!r}")
        return L.write_round_snapshot(a.round, path, save_before=a.save_before, **kw)
    if a.cmd == "add":
        return L.add_condition(path, a.where, a.from_ids, a.head, a.text, **d, **kw)
    if a.cmd == "append":
        return L.append_condition(path, a.text, where=a.where, row=a.row, head=a.head, **d, **kw)
    if a.cmd == "tag":
        plan = None
        if a.round:
            from path2_web.annotation.plan_marks import plan_path
            plan = plan_path(a.round)
        return L.set_tag(path, a.fid, a.tag, plan=plan, where=a.where, row=a.row, **d, **kw)
    if a.cmd == "untag":
        return L.remove_tag(path, a.fid, **kw)
    if a.cmd == "verdict":
        return L.record_verdict(path, a.fid, a.verdict, a.days, move=a.move, **kw)
    if a.cmd == "outbound":
        return L.record_outbound(path, a.choice, where=a.where, row=a.row, quote=a.quote, how=a.how, new=a.new,
                                 from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "between":
        return L.record_between(path, a.quote, where=a.where, row=a.row, charts=a.charts, extra=a.extra, new=a.new,
                                from_ids=a.from_ids, head=a.head, setback=a.setback, invalidation=a.invalidation,
                                **d, **kw)
    if a.cmd == "said":
        return L.record_said(path, a.fid, a.symbol, a.days, a.verdict, a.quote, where=a.where, row=a.row,
                             new=a.new, proposal=a.proposal, move=a.move, setback=a.setback, **d, **kw)
    if a.cmd == "escalation":
        return L.record_escalation(path, a.issue, a.ids, a.answer, charts=a.charts, where=a.where, row=a.row,
                                   new=a.new, head=a.head, **d, **kw)
    if a.cmd == "cut":
        cuts = _cut_records(cfg, a.pattern, a.round) if a.cuts else None
        return L.record_cut(path, a.choice, a.charts, end=a.end, cuts=a.cuts, cut_records=cuts, where=a.where,
                            row=a.row, new=a.new, from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "consent":
        return L.record_consent(path, a.ids, a.quote, where=a.where, row=a.row, new=a.new, **d, **kw)
    if a.cmd == "cite":
        return L.record_cite(path, a.feature, a.item, a.use, features=_features(cfg),
                             by="user" if a.user else "session", where=a.where, row=a.row, new=a.new,
                             from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "reading":
        return L.record_reading(path, a.fid, a.line, a.text, records=_records(cfg, a.pattern, a.round), where=a.where,
                                row=a.row, new=a.new, from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "source":
        state, history = _state_and_history(cfg, a.pattern, a.round)
        return L.record_feature_source(path, a.feature, refs=L.feature_lines(state, a.pattern, history),
                                       features=state["features"], item=a.item, by="user" if a.user else "session",
                                       where=a.where, row=a.row, new=a.new, from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "cutref":
        return L.record_cut_ref(path, a.cuts, cut_records=_cut_records(cfg, a.pattern, a.round), where=a.where,
                                row=a.row, new=a.new, from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "reads":
        recs = _records(cfg, a.pattern, a.round) if a.line else None
        return L.record_reads(path, a.node, lines=a.line, records=recs, where=a.where, row=a.row, new=a.new,
                              from_ids=a.from_ids, head=a.head, **d, **kw)
    if a.cmd == "rename":
        return L.record_rename(path, a.old, a.new_name, where=a.where, row=a.row, new_row=a.new, **d, **kw)
    if a.cmd == "standardize":
        return L.record_standardize(path, a.batch, a.table, _batch_records(cfg, a.pattern, a.batch), answers=a.answers,
                                    **d, **kw)
    raise ValueError(f"认不出的子命令 {a.cmd}")


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 只给要读标注的子命令(cite、reading、standardize 等)用,缺省读网页那份配置(测试传临时标注目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    try:
        print(run(a, cfg))
        code = 0
    except (ValueError, OSError, yaml.YAMLError) as e:   # LedgerError、PlanMarkError 都是 ValueError
        print(f"没写：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
