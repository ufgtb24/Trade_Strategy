"""题与回答的会话侧命令:摆题、列没答的题、读回回答。题和回答存在哪、长什么样,全在
path2_web/annotation/questions.py 的模块说明里;这里只是外壳。

    P=.claude/skills/annotation-round/scripts/questions.py
    uv run python $P place <pattern> --symbol S --date YYYY-MM-DD [--unannotated] [--recommendation yes|no]
                         [--about 题问的毛病] [--text 题干补一句] [--rank N] [--round R] --hold 稿.json
    uv run python $P place <pattern> --type <选择题的来源> --topic 关于哪件事 [--items 几条.yaml] [--app 现状] --text 问话
                         --option 选项 --option 选项 [--option 选项] --recommendation a|b|c [--rank N] [--round R] --hold 稿.json
    uv run python $P place <pattern> --from 稿.json --factcheck 核对结果.md [--factcheck 核对结果.md …]
    uv run python $P place <pattern> --type draft --draft 起草.yaml [--transcript 对话记录.jsonl …] [--text 补一句]
                         [--rank N] [--round R]
    uv run python $P open    <pattern> [--json]
    uv run python $P answers <pattern> [--json]

- place:摆一道题,打印题号。字段不合格打印「没摆：」加每条原因,以 1 退出,一个文件也不写。题面(--text、--about、
  --app、--topic、--option)里查到内部词(记录编号、脚本名、内部字段名、四步之外的步骤号;词表里的词、pattern 名与这个
  pattern 的 node 名不算,path2_web/annotation/internal_words.py)同样拒摆,改写后再摆;起草题查关于哪件事、--text
  与各处会话加的那几段(added),出处与他的原话不查。
  · 该不该买的题与选择题摆之前要过事实核对(path2_web/annotation/factcheck.py):先带 --hold
    把这道题写成稿(字段与内部词照样核,不上页面,打印指纹);派核对员照稿核(factcheck.py show 给它看稿),结果写进
    轮次目录 <pattern>/factcheck/;再 place <pattern> --from 稿 --factcheck 结果 摆。没给结果、结果里没有这一份
    (稿改过之后要重核)、核对报了问题,都拒摆(「没摆：」加原因)。不带 --hold、--from 直接摆这两种题也拒。
  · 不带 --type(或 --type buy):「该不该买」的题(问 S 这只股票这天该不该买,这天是 app 的一个买点日)。
    --unannotated:这是他没标过的买点(不许带 --recommendation、--text、--about:题面只给哪只、哪天、那一根);--about:题问的是哪个毛病,带了页面上多一个
    「不是这个毛病、是别的」;
  · --type 是一种选择题的来源(各是什么见 place --help 的 --type,TYPE_FROM)。题面分格,页面自上而下是:哪类题(照下面两边
    自动写)、--topic 一句关于哪件事(不写 app 现在买不买:app 一改就错了)、几条事实、--app 现状、--text 问话、--option 照先后两三个选项(键依次是 a、b、c;
    --recommendation 推荐的那个键)。--text 只写一句问话;他说过什么写成 --items 里的条,app 怎样写进 --app。
    --items 是一份 YAML(一两条的可直接写成 '[{ref: f-pc-110}]'),每条用 role 写在哪边,页面在两边中间隔一行 VS。三种样子:
      他标了不该买、又标了该买,app 分不开(拿来比的例子写 compare;不写 role 就是要他判的 asked):
        - ref: f-pc-110            # 引他的哪条标注(反馈或样本编号);股票、日期、原话、他写的日子由脚本照标注抄
          text: 第 3 轮改过前后都买这 1 天   # 只属于这一条的一句事实(可不写)
        - {ref: s-pc-7, role: compare}
      他两处说法对不上(另一处写 against):
        - {ref: f-pc-104, quote: 机构已经派发获利}      # quote 只引原话的一截(不写就引整条)
        - {source: 对话 2026-11-22「不算派发」, role: against}   # 他在对话里说的;账本记着的写「账本 <pattern> <日期>
                                   # 「原话」」。逐字核;特征定义里有这条出处的,照抄那一行
        - {text: 派发的定义把这天列成「不算」的例图, role: against}   # 不带股票的一句事实
      只问他一句话、一条规矩:只写 source,不引股票。
    他没标过的图写 chart: AAPL 2024-05-10(一段写「AAPL 2024-05-10～2024-05-20」)。一道题里 compare 与 against 只用一种。
    他后来改了哪条标注(字、日期、挂的 node、拨的起止、正负,或删了),那一条页面上划掉;要他判的全改过,或对不上的那边全改过,
    整道收走,下一轮定格时自动结束。答案只用在没过时的那几条上(answers 逐条写)。引了股票的,--text
    里必须写 {asked}(要他判的几只),有拿来比的还要 {compare}(against 那边的几只是 {against},可不写),--app 里提到也这么写,
    页面换成股票名、去掉他改过的,如:
        --app '{asked}、{compare} 都买：企稳只看当天没创新平台以来的收盘新低'  --text '{asked} 比 {compare} 差在哪，才不该买？'
    直接写股票和日期的不摆;
  · --type draft:起草题(写进定义之前摆给他看,他点「好」才写;模块说明「起草题」)。--draft 是一份 YAML:
        topic: 一句关于哪件事
        parts:                      # 同一次谈话里的几处合成一道题,每处改一个定义
          - pattern: <pattern 名>   # 改 pattern 定义;或 feature: <特征名或编号>;或 new_feature: <他说过的名字>
            file: <新定义全文所在的文本文件>
            sources: ['对话 2026-12-14「原话」', 'f-pc-107「原话」']   # 只给 pattern 定义:新句的出处
            added: ['几天之内']     # 只给 pattern 定义:原话里没有、会话加的字
    特征定义的出处、会话加写在定义里那一条下面(「出处：」「会话加：」两种行)。摆之前每一处先过规则二
    (path2_web/annotation/draft.py:出处逐字找得到、他没说过的字都标了会话加,特征定义另过格式、挂出处与定义的锁),
    不过就不摆。--transcript 是核「对话 <日期>「原话」」出处的对话记录(可给几次;这次对话的记录自动带上),
    摆下的题记着它们,写的时候再核一遍。
  · 逐天题(day)不在这里摆:用 days.py ask(材料照标注备齐,不带推荐)。
  · --rank:要紧程度,1 最要紧(缺省 1);--round:哪一轮摆的(round 文件名去掉 .json;
    缺省是开着的那一轮),两轮之间摆的不带。
    写成稿时另打印几句提醒(引了哪几条、他改掉一条之后题会不会读不通),不拦。
- open:列这个 pattern 还没答的题(页面上摆着的就是它们),按页面上的先后。他改过的那几条在下面写改前改后;末尾写收走了
  几道、没分条的旧题怎么换。
- answers:列这个 pattern 已答的题(连同撤下以后他才答的)与现在的作答:是 / 不是(这一天 / 这一族 / 拖成的一段、别的毛病)、选了哪个选项
  (连同选项原文)、起草题的好 / 不好、逐天题的还带 / 不带、不问了、先放着,附的话,时刻(到秒)与机器名。答「不是」的那条在页面侧栏里是一条反馈,他可能
  改过,这里读的是现在的样子。他在页面上改过答案的(答过的题随时能改),下面另起一行写先前答的是什么、什么时候答的;
  再下面写这个回答用在哪几条上、哪几条他已改过不用。
- --json:打印成 JSON(open 是题的数组;answers 是 [{question: 题, answer: 作答, items: 题引的几条
  (outdated 为真的,答的时候已经过时,答案不用在它上;只有 outdated_now 为真的是答之后才改的), ended?: 撤下以后才答的那道的结束记录, earlier?: 先前答的几次}])。
- 试跑用:--rounds-dir(轮次目录,缺省是本仓库的 outputs/annotation_rounds,与页面后端同一份)、--annotation-dir
  (标注目录,缺省是配置里的;读回回答读它)。

读题时读不出的文件(格式版本或题型这份代码不认识、写坏了)在末尾逐个报出,不妨碍其余题。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


# 选择题的来源 → 什么事出成这种题(页面上同一种画法,读的人靠它分来源)
TYPE_FROM = {
    "reading": "他原话有两种读法、结果不同,或原话没说到眼前这种情形",
    "supersession": "分不清他的新话是改口、补充还是例外(「盖掉 X / 两句都留」)",
    "granularity": "分不清他这句是只说一个特征在这里算,还是对整天下判断",
    "placement": "一句话挂哪个特征下拿不准,或一个现有特征都对不上(挂 pattern 还是新起一个)",
    "cap": "你定的数值上限要不要「过了这个数,这一次就不再买」这层意思(问意思,不问数)",
    "collision": "新条件或你定的上限挡掉了他的正样本",
    "orphan": "还在买的反馈没有去处(交还前的检查点名)",
    "escalation": "连着两轮改了还在买的反馈,问他差在哪(交还前的检查点名)",
    "deferral": "同一处第二次被挪出这一轮(挪出去的命令点名)",
    "chat": "会话里当场问过他、他没答的",
}


Q_SIDES = {"asked": "", "compare": "拿来比的 ", "against": "对不上的 "}     # questions.ITEM_ROLES(顶上不导入 path2_web:从别处调起时先要接上仓库根)


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
    common.add_argument("--annotation-dir", help="标注目录(试跑用;缺省是配置里的)")
    ap = argparse.ArgumentParser(description="题与回答")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("place", parents=[common], help="摆一道题", formatter_class=argparse.RawDescriptionHelpFormatter,
                       epilog=__doc__[__doc__.index("  · --type 是一种选择题的来源"):__doc__.index("  · --type draft:起草题")])
    p.add_argument("pattern")
    p.add_argument("--type", default="buy",
                   help="题型:buy(缺省,该不该买)、draft(起草题),或一种选择题的来源——"
                        + ";".join(f"{k}:{v}" for k, v in TYPE_FROM.items()))
    p.add_argument("--symbol", 
                   help="股票(该不该买必有;选择题缺省是 --items 里第一条要他判的起始日,答案要记成某一天的,连同 --date 给那天)")
    p.add_argument("--date", help="买点日 / 贴着的那天 YYYY-MM-DD")
    p.add_argument("--unannotated", action="store_true", help="该不该买:他没标过的买点(不带推荐、--text、--about)")
    p.add_argument("--recommendation", help="推荐:该不该买是 yes / no,选择题是选项键 a / b / c")
    p.add_argument("--about", help="该不该买:题问的是哪个毛病(一句白话)")
    p.add_argument("--topic", help="选择题:一句关于哪件事")
    p.add_argument("--option", action="append", help="选择题:一个选项(照先后给两三次,键依次是 a、b、c)")
    p.add_argument("--text", help="该不该买:题干补一句;选择题(必有):只写最后那一句问话,以「？」结尾,股票名写成 {asked}、"
                        "{compare},如「{asked} 比 {compare} 差在哪，才不该买？」")
    p.add_argument("--app", help="选择题:app 现在怎样——这几处买不买、为什么分不开(带 --items 的必有;股票名同样写成 {asked} 这些)")
    p.add_argument("--items", metavar="YAML", 
                   help="选择题:几条事实,一份 YAML 列表(文件,或直接写成 '[{ref: …}, …]');写法见末尾。--transcript 也用来核 source")
    p.add_argument("--draft", help="起草题:写着各处改动的 YAML(见上)")
    p.add_argument("--transcript", action="append", default=[], help="核对话出处的对话记录(可给几次;这次对话的自动带上)")
    p.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                   help="核「账本 …」出处时直接给某个 pattern 的 mapping 文件(试跑用)")
    p.add_argument("--rank", type=int, default=1, help="要紧程度,1 最要紧")
    p.add_argument("--round", help="哪一轮摆的(round 文件名去掉 .json;缺省是这个 pattern 开着的那一轮,两轮之间不记)")
    p.add_argument("--hold", metavar="稿", help="该不该买的题与选择题:不摆,写成稿交给事实核对")
    p.add_argument("--from", dest="from_hold", metavar="稿", help="照这份核过的稿摆(配 --factcheck)")
    p.add_argument("--factcheck", action="append", default=[], metavar="结果",
                   help="核过这道题的事实核对结果(在轮次目录 <pattern>/factcheck/ 里;可给几次)")
    for name, help_ in (("open", "列还没答的题"), ("answers", "读回已答的题")):
        p = sub.add_parser(name, parents=[common], help=help_)
        p.add_argument("pattern")
        p.add_argument("--json", action="store_true", help="打印成 JSON")
        p.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                       help="直接给这个 pattern 的 mapping 文件(试跑用;缺省按注册表找写了它的 app 的 mapping):"
                            "账本里会话在对话里替他记下的作答算答过")
    return ap


_TYPE_NAME = {"buy": "该不该买", "reading": "读法", "supersession": "盖掉还是两句都留", "granularity": "粒度",
              "placement": "挂哪个特征", "cap": "上限那层意思", "collision": "和正样本相撞", "orphan": "没去处的反馈",
              "escalation": "连着两轮还在买", "deferral": "第二次挪出去", "chat": "会话里问过没答的",
              "draft": "起草", "day": "逐天"}


def _head(q: dict) -> str:
    """题号与贴着的图(「股票 日期」);选择题另在题号后写题型,不带图的写「不带图」。"""
    where = f"{q['symbol']} {q['date']}" if "symbol" in q else "不带图"
    return f"{q['id']}  {where}" if q["type"] == "buy" else f"{q['id']}  {_TYPE_NAME[q['type']]}  {where}"


def _show(q: dict) -> str:
    bits = [_head(q), f"rank {q['rank']}"]
    if q["type"] == "buy":
        if q["unannotated"]:
            bits.append("没标过的买点")
        if "recommendation" in q:
            bits.append(f"推荐 {q['recommendation']}")
        if "about" in q:
            bits.append(f"问「{q['about']}」")
        if "text" in q:
            bits.append(f"「{q['text']}」")
    elif q["type"] == "day":
        a, b = q["marked"]
        bits.append(f"问 {q['feedback']}（他标的 {a if a == b else f'{a}～{b}'}）这天还带不带毛病，不带推荐")
        bits += [f"「{ln['body']}」" for ln in q["lines"]]
    elif q["type"] == "draft":
        bits.append(f"关于「{q['topic']}」")
        bits += [f"{'pattern' if p['target'] == 'pattern' else '特征'}「{p['name']}」{len(p['pieces'])} 处改动"
                 for p in q["parts"]]
    else:
        from path2_web.annotation.question_refs import filled
        from path2_web.annotation.store import OPTION_KEYS
        bits.append(f"关于「{q['topic']}」")
        bits += [Q_SIDES[x["role"]] + (_ref(x) if "symbol" in x else x.get("said", "")) + (f"「{x['quote']}」" if x.get("quote") else "")
                 + (f"（{x['text']}）" if x.get("text") else "") for x in (*(q.get("items") or ()), *(q.get("words") or ()))]
        bits += [f"app「{filled(q, key='app')}」"] if "app" in q else []
        bits.append(f"「{filled(q)}」")
        bits += [f"{k}「{o}」" + ("（推荐）" if k == q["recommendation"] else "")
                 for k, o in zip(OPTION_KEYS, q["options"])]
    return "  ".join(bits)


_VALUE = {"yes": "是（该买）", "no": "不是（不该买）", "drop": "不问了", "later": "先放着", "choice": "选了",
          "approve": "好（照这稿写）", "reject": "不好", "upheld": "还带着这个毛病（还算）", "cleared": "不带（不算）"}
_SCOPE = {"point": "这一天", "family": "这一族", "range": "一段"}


def _what(a) -> str:
    """答的是什么(不带范围与附话)。"""
    if a.value != "choice":
        return _VALUE[a.value]
    return f"{_VALUE[a.value]} {a.option}" + (f"「{a.option_text}」" if a.option_text is not None else "（题里没有这个选项）")


def _show_answer(q: dict, a, was=(), same_as: str | None = None) -> str:
    """一道题现在的作答;was 是改答案之前答的那几次(Q.earlier_answers);same_as:几天逐天题一起答、只附了一句,那句已经在哪道题下列过。"""
    out = f"{_head(q)}  → {_what(a)}"
    if a.scope is not None:
        out += f"（{_SCOPE[a.scope]} {a.start}～{a.end}" + ("，不是题里说的毛病、是别的" if a.other else "") + "）"
    if a.note:
        out += f"  附话同 {same_as}（几天一起答的，只有这一句）" if same_as else f"  附话「{a.note}」"
    out += (f"  {a.at}  对话里说的（账本）" if a.kind == "chat" else f"  {a.at} {a.machine}  记录 {a.record}")
    if a.also:
        out += f"  另有 {', '.join(a.also)}（两台机器各答了一次，取晚的）"
    if was:
        before = "、".join(f"{_what(x)}{f'（{_SCOPE[x.scope]}）' if x.scope else ''}（{x.at}）" for x in was)
        out += f"\n      改过答案，先前答的是 {before}；照它改过 app、记过待办，还没改回来的，这一轮改回来"
    return out


# check: verdict
def _draft_parts(spec: dict, state: dict) -> list[dict]:
    """--draft 那份 YAML 里的各处,照现在的标注起草(draft.build_part);写法不对 → draft.Refused。"""
    from path2_web.annotation import draft
    parts = spec.get("parts")
    if not isinstance(parts, list) or not parts:
        raise draft.Refused(["parts 应为非空列表,每处一个定义"])
    out = []
    for i, p in enumerate(parts, 1):
        keys = [k for k in ("pattern", "feature", "new_feature") if k in (p or {})]
        extra = sorted(set(p or {}) - {"pattern", "feature", "new_feature", "file", "sources", "added"})
        if len(keys) != 1 or "file" not in p or extra:
            raise draft.Refused([f"第 {i} 处要写 pattern / feature / new_feature 之一和 file(多出 {extra})"])
        kind = "pattern" if keys[0] == "pattern" else "feature"
        target = draft.resolve(state, kind, str(p[keys[0]]), new=keys[0] == "new_feature")
        text = Path(p["file"]).read_text(encoding="utf-8")
        out.append(draft.build_part(state, target, text, sources=p.get("sources") or (), added=p.get("added") or ()))
    return out


# check: verdict
def _place_draft(a, cfg: dict, rounds: Path, Q) -> int:
    """摆一道起草题:各处先过规则二,过了才摆(模块说明 place 的 --type draft)。"""
    import yaml
    from path2_web.annotation import draft
    from path2_web.annotation.store import read_annotations
    from path2_web.config import machine_name, with_annotation_dir
    if a.annotation_dir is not None:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    if not a.draft:
        print("没摆：起草题要给 --draft（写着各处改动的 YAML）")
        return 1
    try:
        spec = yaml.safe_load(Path(a.draft).read_text(encoding="utf-8")) or {}
        r = read_annotations(cfg)
        parts = _draft_parts(spec, r["state"])
        transcripts = draft.transcripts_for(None, [Path(t).resolve() for t in a.transcript])
        problems = [f"「{p['name']}」：{why}" for p in parts
                    for why in draft.problems(p, r["state"], history=r["name_history"]["by_name"],
                                              ledger=draft.ledger_of(a.mapping), transcripts=transcripts)]
        if problems:
            raise draft.Refused(problems)
    except (OSError, yaml.YAMLError) as e:
        print(f"没摆：{e}")
        return 1
    except draft.Refused as e:
        print("没摆：" + "；".join(e.reasons))
        return 1
    q = {"type": "draft", "rank": a.rank, "topic": spec.get("topic"), "parts": parts}
    if transcripts:
        q["transcripts"] = [str(t) for t in transcripts]
    for key in ("text", "round"):
        if getattr(a, key) is not None:
            q[key] = getattr(a, key)
    words = _internal_words(a.pattern, q)
    if words:
        print(f"没摆：题面里{words}")
        return 1
    try:
        made = Q.place(rounds, a.pattern, q, machine=machine_name(cfg))
    except Q.Refused as e:
        print("没摆：" + "；".join(e.reasons))
        return 1
    print(f"摆好了：{_show(made)}")
    return 0


def _late(reading, q: dict, e: dict, at: str, answered) -> str:
    """撤下(结束记录 e)以后他才答的一道 q,怎么用;at 是他答的时刻,answered 是现在有回答的题。"""
    from path2_web.annotation import questions as Q
    P, qid, by = q["pattern"], q["id"], Q.successor(reading, q["id"])
    out = "这道题撤下时他正写着，撤下以后才答的，照样算数"
    if e["kind"] == Q.SETTLED or (P, by) in answered:
        return out + f"。它和 {e.get('on') or by} 问的是同一件事，他两道都答了：对不上的取时刻晚的，跟他说一句"
    if by is None:
        return out
    if why := Q.not_settled(reading, qid, by, at):
        return out + f"。接替它的 {by} 照旧摆着（{why}）"
    return out + (f"。接替它的 {by} 问的是同一件事、还没答：这个回答把 {by} 问的也定下了，就跑 question_end.py settled {P} {by} --on {qid}"
                  f"（{by} 撤掉，这道连同他的回答回到页面上），跟他说一句；没定下的，{by} 照旧摆着，跟他说还要他定什么")


def _open_help(pattern: str, rows: list, gone: list, looks: dict) -> list[str]:
    """列完没答的题之后的几句:收走的几道改了什么、还问不问;没分条的旧题什么时候、怎么换成分条的。"""
    from path2_web.annotation import questions as Q
    from path2_web.annotation.question_refs import describe
    out = []
    if gone:
        out.append(f"另有 {Q.on_page(gone)} 道问的事他后来改没了（要他判的几条，或和它对不上的那边，全改过）：页面上收走了，下一轮定格时自动结束。照他改后的做；改的和题问的"
                   "不相干、还要他定的，开轮出题时照现在的标注重摆一道：")
        out += [f"  {_head(q)}：" + "；".join(describe(x) for x in looks[q["id"]] if x["outdated"]) for q in gone]
    old = [q["id"] for q in rows if q["type"] in TYPE_FROM and q["schema"] == 1]
    if old:
        out.append(f"题面没分格的旧题 {len(old)} 道（{'、'.join(old)}）：开轮出题时照新样子重摆（写法见 place --help，--topic 一字不差，"
                   "旧题贴着图、新题没引股票的带 --symbol、--date，"
                   "他改过意思、问不着了的那条不放），再 uv run python .claude/skills/annotation-round/scripts/question_end.py "
                   f"replaced {pattern} <旧题号> --by <新题号>；引的他全改过、不用再问的，用 outdated {pattern} <旧题号> 结束。两轮之间不用动")
    split = [q["id"] for q in rows if "items" in q and any(x["outdated"] for x in looks[q["id"]])]
    if split:
        out.append(f"{'、'.join(split)} 过时的那几条页面上已划掉，答案只用在其余几条上：选项、推荐是冲着划掉的那条写的，"
                   "开轮出题时重摆一道；不是的不用动")
    return out


def _answer_use(q: dict, a, history: dict) -> list[str]:
    """一个回答用在题引的哪几条上(按他答那一刻各条过没过时):分了条的题几条都写,别的题有过时的才写;「不问了」没有要用的。"""
    from path2_web.annotation import question_refs as R
    if a.value == "drop":
        return []
    then, now = R.look(q, history, until=a.at or None)["items"], R.look(q, history)["items"]
    asked = [(t, n) for t, n in zip(then, now) if t["role"] != "compare"]
    on = [t for t, _n in asked if not t["outdated"]]
    out = []
    if on and ("items" in q or len(on) < len(asked)):
        out.append("用在：" + "、".join(_ref(t) for t in on))
    out += [f"不用在：{R.describe(t)}（答之前他已改过，这条照他的新话办）" for t, _n in asked if t["outdated"] and on]
    if asked and not on:
        out += [f"答之前他已改过：{R.describe(t)}" for t, _n in asked]
        out.append("问到的几条都改过：回答照用，和他的新话对不上的以新话为准")
    out += [f"答之后他又改了：{R.describe(n)}（这条照新话办，已经照回答改好的不用先撤）"
            for t, n in asked if n["outdated"] and not t["outdated"]]
    return out + [f"拿来比的那条他改过：{R.describe(t)}（选项说的差别还成不成立，重看一遍）"
                  for t in then if t["role"] == "compare" and t["outdated"]]


_BOUGHT = re.compile(r"(?:还在|又|不再|已经不|现在不)买")      # --topic 里写着 app 买不买
_COUNTED = re.compile(r"[这那](?:[两几三四]|[一二三四五六七八九十]+)(?:[条处段张天次句只]|个(?:例子|样本|买点|反馈|地方))")
_CHART = re.compile(r"[A-Z]{1,5}\s*[（(]?\s*(?:\d{4}-)?\d{2}-\d{2}")


def _ref(it: dict) -> str:
    """一条写成「股票 日期」加标注编号。"""
    from path2_web.annotation.question_refs import where
    return where(it) + (f" {it['ref']}" if "ref" in it else "")


# check: verdict
def _split(a, q: dict, cfg: dict) -> str:
    """选择题分格:--items 的几条照标注备齐放进 q(引着股票、标注的进 items,别的进 words);没分条、或问话和 app 里还混着股票
    和日期的,返回不摆的原因(能摆为空串)。"""
    import yaml
    from path2_web.annotation import draft
    from path2_web.annotation import feature_write as FW
    from path2_web.annotation import question_refs as R
    from path2_web.annotation import questions as Q
    from path2_web.annotation.store import read_annotations, record_history
    from path2_web.config import with_annotation_dir
    if a.items:
        cfg = cfg if a.annotation_dir is None else with_annotation_dir(cfg, a.annotation_dir)
        try:
            body = a.items if a.items.lstrip().startswith("[") else Path(a.items).read_text(encoding="utf-8")
            ledger, transcripts = draft.ledger_of(a.mapping), draft.transcripts_for(None, [Path(t).resolve() for t in a.transcript])
            state = read_annotations(cfg)["state"]
            kept = {ln.strip() for f in state["features"] for ln in (f.get("definition") or "").splitlines()}    # 定义里的出处写下时核过
            items, words = R.build(yaml.safe_load(body), a.pattern, record_history(cfg), lambda raw: (
                [] if f"出处：{raw}" in kept else FW.source_problems("它", raw, state, old_text=None, ledger=ledger, history=None,
                                                                   transcripts=transcripts)))
        except (Q.Refused, draft.Refused) as e:
            return "；".join(e.reasons)
        except (OSError, ValueError, yaml.YAMLError) as e:
            return f"--items 读不出（{e}）"
        q.update({k: v for k, v in (("items", items), ("words", words)) if v})
        first = next((x for role in Q.JUDGED for x in items if x["role"] == role), None)
        if first and "symbol" not in q and "date" not in q:
            q.update(symbol=first["symbol"], date=first["start"])
    elif "symbol" in q or "date" in q:
        return "贴着图的选择题要分条：引的每只股票、每条标注各写一条，用 --items 给（写法见 --help）"
    m = _CHART.search("\n".join(q.get(k) or "" for k in ("app", "text")))
    return f"问话或 app 里写着「{m.group()}」：股票和日期写进 --items 的那一条，这里用 {{asked}}、{{compare}}、{{against}} 代股票名" if m else ""


def _reminders(a, q: dict, cfg: dict) -> list[str]:
    """写成稿时打印的几句:这道题引了哪几条标注,他改掉一条之后题会不会读不通。只提醒,不拦。"""
    from path2_web.annotation import question_refs as R
    from path2_web.annotation.store import record_history
    from path2_web.config import with_annotation_dir
    if q["type"] in TYPE_FROM and "items" not in q:
        return ["没引他的标注：冲着他哪条标注、哪只股票问的，用 --items 写成条（他改过哪条，页面才标得出来）"]
    if "items" not in q:
        try:
            found = R.items_of({**q, "pattern": a.pattern},
                               record_history(cfg if a.annotation_dir is None else with_annotation_dir(cfg, a.annotation_dir)))
        except (ValueError, OSError) as e:
            return [f"问到哪几条反馈认不出（标注读不出：{e}）"]
        if found:
            return ["问到的反馈（他改了哪条，题上会标给他看）：" + "、".join(map(_ref, found))]
        return [] if q.get("unannotated") else [
            "没认出问的是他哪条反馈。冲着某条反馈问的：--about 或 --text 里用「」照抄他的一截原话，他以后改了那条，题上才标得出来"]
    asked = [x for x in q["items"] if x["role"] == "asked"]
    out = ["要他判的：" + "、".join(map(_ref, asked))] if asked else []
    if len({x.get("quote") for x in asked if "was" in x}) > 1:
        out.append("这几条他写的话不一样：说的不是同一个毛病，就分开各摆一道。并在一起的，选项管不到每一条")
    if m := _BOUGHT.search(q["topic"]):
        out.append(f"--topic 里写着「{m.group()}」：app 一改这句就错了。买不买写进 --app，--topic 只说是他说的哪件事")
    words = "\n".join([q["topic"], q.get("app", ""), q["text"], *q["options"]])
    if m := _COUNTED.search(words):
        out.append(f"写着「{m.group()}」：他改掉一条，数就对不上了，也看不出是哪几只，问话和 app 里换成 {{asked}}")
    named = sorted(s for s in {x["symbol"] for x in q["items"]} if re.search(rf"(?<![A-Za-z]){re.escape(s)}(?![A-Za-z])", words))
    if named:
        out.append(f"几条以外的字里直接写了 {'、'.join(named)}：那条过时了这句还留着。问话和 app 里写 {{asked}}、{{compare}}、{{against}}，只说它的话挪进它"
                   "那一条的 text")
    return out


def _hold(a, q: dict, Q, cfg: dict) -> int:
    """不摆,把这道题写成稿交给事实核对(字段先核过,摆不下去的不写稿)。"""
    from path2_web.annotation import factcheck as FC
    reasons = Q.check(a.pattern, q)
    if reasons:
        print("没摆：" + "；".join(reasons))       # 摆不下去的不写稿
        return 1
    h = FC.write_hold(Path(a.hold), "question", a.pattern, Q.checked_content(q))
    print(f"稿写好了：{a.hold}（指纹 {h.stamp}，还没摆：派核对员照稿核，核过再 --from 摆）")
    for line in _reminders(a, q, cfg):
        print(f"- {line}")
    return 0


def _place_held(a, cfg: dict, rounds: Path, Q) -> int:
    """照核过的稿摆一道题:稿里的题、给的核对结果交给 questions.place(它核这一份有没有核过、核对报没报问题)。"""
    from path2_web.annotation import factcheck as FC
    from path2_web.config import machine_name
    try:
        h = FC.read_hold(Path(a.from_hold))
    except FC.Refused as e:
        print("没摆：" + "；".join(e.reasons))
        return 1
    if h.kind != "question" or h.pattern != a.pattern:
        print(f"没摆：{a.from_hold} 是 {h.pattern} 的一份{'题' if h.kind == 'question' else '说明'}，不是 {a.pattern} 的题")
        return 1
    words = _internal_words(a.pattern, h.content)
    if words:
        print(f"没摆：题面里{words}")
        return 1
    if "items" in h.content:                      # 写稿、核对的工夫里他可能又改了
        from path2_web.annotation import question_refs as R
        from path2_web.annotation.store import record_history
        from path2_web.config import with_annotation_dir
        history = record_history(cfg if a.annotation_dir is None else with_annotation_dir(cfg, a.annotation_dir))
        old = [x for x in R.look({**h.content, "pattern": a.pattern}, history)["items"] if x["outdated"]]
        if old:
            print(f"没摆：写稿以后他改过 {'；'.join(map(R.describe, old))}。照现在的标注重写这份稿，再核")
            return 1
    try:
        made = Q.place(rounds, a.pattern, h.content, machine=machine_name(cfg), factcheck=a.factcheck)
    except Q.Refused as e:
        print("没摆：" + "；".join(e.reasons))
        return 1
    print(f"摆好了：{_show(made)}")
    return 0


def _internal_words(pattern: str, q: dict) -> str:
    """题面里会话写的字(questions.written_words;起草题另加各处会话加的那几段 added)里的内部词,给会话看的一句;没有为
    空串。起草题的出处与他的原话不查:出处本来就指着记录,原话是他写的。"""
    from path2_web.annotation import internal_words as iw
    from path2_web.annotation.questions import written_words
    added = [x for p in q.get("parts") or () for x in [*(p.get("added") or ()),
                                                       *(y for c in p.get("pieces") or () for y in c.get("added") or ())]]
    text = "\n".join(written_words(q) + added)
    hits = iw.find(text, iw.allowed(pattern))
    return iw.describe(hits) if hits else ""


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
    if a.cmd == "place" and a.round is None:      # 题上没记轮次的不算这一轮摆的:开轮那条消息、页面上的数都会少算
        from path2_web.annotation.round_step import open_rounds
        a.round = next((f.stem for f in reversed(open_rounds(rounds, a.pattern))), None)
    if a.cmd == "place" and a.from_hold:
        return _place_held(a, cfg, rounds, Q)
    if a.cmd == "place" and a.type == "draft":
        return _place_draft(a, cfg, rounds, Q)
    if a.cmd == "place" and a.type == Q.DAY:
        print("没摆：逐天题用 days.py ask 摆（原话、阶段、现象时段、特征定义照标注备齐，不带推荐）")
        return 1
    if a.cmd == "place":
        from path2_web.config import machine_name
        q = {"type": a.type, "rank": a.rank}
        if a.type == "buy":
            q["unannotated"] = a.unannotated
        elif a.unannotated:
            print("没摆：--unannotated 只给该不该买的题")
            return 1
        if a.unannotated and (a.text or a.about):            # 他 2026-11-17 定。只在摆的时候拦:早先摆的旧题照样读得出
            print("没摆：没标过的买点只给哪只、哪天、图上那一根，不带 --text、--about："
                  "讲了 app 为什么买它、认成了哪几段，就是请他按你的理解去读")
            return 1
        if a.option is not None:
            q["options"] = a.option
        for key in ("symbol", "date", "recommendation", "about", "topic", "app", "text", "round"):
            if getattr(a, key) is not None:
                q[key] = getattr(a, key)
        if (a.items or a.app) and a.type not in Q.CHOICE_TYPES:
            print("没摆：--items、--app 只给选择题")
            return 1
        why = _split(a, q, cfg) if a.type in Q.CHOICE_TYPES else ""
        words = _internal_words(a.pattern, q)            # 分条之后查:几条里的 text 也在内
        if why or words:
            print(f"没摆：{why or f'题面里{words}'}")
            return 1
        if a.type in Q.FACTCHECKED and not a.hold:
            print("没摆：该不该买的题与选择题摆之前要过事实核对：加 --hold <稿> 写成稿、派核对员核，"
                  "核过再 place <pattern> --from <稿> --factcheck <结果>")
            return 1
        if a.hold:
            return _hold(a, q, Q, cfg)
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
    from path2_web.annotation import draft
    from path2_web.annotation.store import answer_writes, read_annotations
    try:
        session = draft.ledger_of(a.mapping)(a.pattern)
    except (draft.Refused, LookupError, ValueError, OSError) as e:
        print(f"读不出 {a.pattern} 的账本（{e}）：只按页面上的作答算", file=sys.stderr)
        session = None
    answered = Q.current_answers(read_annotations(cfg), session, a.pattern, reading.questions)
    from path2_web.annotation import question_refs as R
    from path2_web.annotation.store import record_history
    history = record_history(cfg)
    if a.cmd == "open":
        rows, gone = R.waiting(Q.unanswered(reading.questions, answered), history)
        if a.json:
            print(json.dumps(rows, ensure_ascii=False, indent=1))
        else:
            n = Q.on_page(rows)
            print(f"{a.pattern} 还没答的题 {n} 道" + ("（逐天题同一条反馈的几天页面上并成一道，题头上只写其中一天的题号：对他说几道照这个数，说哪道带上股票；下面一天一行）"
                                                 if n < len(rows) else "") + ("：" if rows else ""))
            looks = {q["id"]: R.look(q, history)["items"] for q in [*rows, *gone]}
            for q in rows:
                print("  " + _show(q))
                for x in looks[q["id"]]:
                    if x["outdated"]:
                        print(f"      过时，他改过：{R.describe(x)}")
            for line in _open_help(a.pattern, rows, gone, looks):
                print(line)
    else:
        # 撤下的时候他正写着的那道,页面留着让他存(stores/questions.ts 的 ended):撤下以后才答的照样是他的回答
        typed = Q.answers(read_annotations(cfg), [q for q, _e in reading.ended])
        late = {q["id"]: e for q, e in reading.ended
                if (q["pattern"], q["id"]) in typed and typed[(q["pattern"], q["id"])].at >= e["at"]}
        rows = [(q, answered[(q["pattern"], q["id"])]) for q in reading.questions
                if (q["pattern"], q["id"]) in answered]
        rows += [(q, typed[(q["pattern"], q["id"])]) for q, _e in reading.ended if q["id"] in late]
        was = Q.earlier_answers(answer_writes(cfg), session, a.pattern, reading.questions, answered)
        if a.json:
            print(json.dumps([{"question": q, "answer": x.to_dict(),
                               "items": [{**{k: y[k] for k in ("role", "symbol", "start", "end", "ref", "outdated") if k in y},
                                          "outdated_now": z["outdated"]}
                                         for y, z in zip(R.look(q, history, until=x.at or None)["items"], R.look(q, history)["items"])],
                               **({"ended": late[q["id"]]} if q["id"] in late else {}),
                               **({"earlier": [w.to_dict() for w in was[(q["pattern"], q["id"])]]}
                                  if (q["pattern"], q["id"]) in was else {})} for q, x in rows],
                             ensure_ascii=False, indent=1))
        else:
            print(f"{a.pattern} 已答的题 {len(rows)} 道" + ("：" if rows else ""))
            listed: dict = {}
            for q, x in rows:
                key = (Q.page_key(q), x.at, x.note)
                print("  " + _show_answer(q, x, was.get((q["pattern"], q["id"]), ()), listed.get(key)))
                listed.setdefault(key, q["id"])
                if q["id"] in late:
                    print("      " + _late(reading, q, late[q["id"]], x.at, answered))
                for line in _answer_use(q, x, history):
                    print(f"      {line}")
    for p in reading.problems:
        print(f"读不出：{p}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
