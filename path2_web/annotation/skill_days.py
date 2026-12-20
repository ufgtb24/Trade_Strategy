"""skill 判的逐天:同一次形状上新挪出来的买点日,由 skill 拿他标的那天比着判还带不带他说的毛病(spec §3.4、§2.6、
§6.3)。annotation-round 的会话侧命令 days.py(备材料、照判读结果记账与摆题、交还时分方向计数)与交还前的检查
(path2_web/annotation/backlog.py 交还那几句里的数)调这里。

要判的日子(to_judge)
--------------------
一条他的反馈(backlog.Facts.feedback:定格时的,不含不再作数的),按现在的 app 重跑,判法 match.feedback_check
(带上账本里 skill 判的,ledger.skill_days)拆出的 unjudged 那一组:同一次形状上、他标的范围外、app 这一版在买、
他没逐天说过(对话里或页面上)、不是他的正样本日、skill 也还没判过的日子;已经摆着逐天题的那天除外(题等他答)。每轮都判这一版新挪出的日子,不延到下一轮;
skill 以前判过的照旧(那天的形状没变,判的就还是那一回事),他不同意随时改。

材料(material / render):给逐天判读代理看的
-------------------------------------------
判法是拿他标的那天比这天——这天有没有他说的现象、比他标的那天轻还是重(spec §3.4)。材料只放他自己的东西和 K 线上
量得出的事实,一条反馈一块:
- 他标的那几天(这条反馈的起止)、他的原话:一行一个,带这一行挂的阶段(行首的 node)与现象时段;旧写法的反馈是一行
  note 与点出的 node;
- 原话引到的特征与定义原文(主动引用与自动匹配都算;退出的不算);
- 他标的那几天里这一版还买的、和每个要判的日子,各附一包事实(path2_web/annotation/day_cells.py 的 facts:落在这个
  hit 的哪几段、离基准 node 那一段的终点几根、截到当天这段涨幅被吃掉几成、和他标的现象时段的先后)——同一把尺子量
  两边;他标的那几天这一版都不买了的,写明,他标的头尾两天照同一次形状上要判的日子那一次的切法量,看图比;
- 看图的命令(look.py,盖住他标的那几天与要判的日子)。
不放 app 的条件与门槛:这些日子都过了 app 的条件,拿它量永远是「已改好」。

判读结果(parse_result / apply)
-------------------------------
代理交回的文件,一条反馈一块,要判的每天一行,四种之一:
    ## <反馈编号>
    - <日期>：带着 | <比着他标的那天怎么对上>
    - <日期>：不带着 | <比着他标的那天怎么对上>
    - <日期>：读不出 | <事实>
    - <日期>：问读法 | <这条反馈说了哪两样、哪样是阶跃本身就有的>
    <!-- @done <app 版本指纹> -->
要判的日子多时按反馈分几份、各派一个代理,交回的几份先并成一份(merge:同一天交回两次、几份的版本指纹不一致都算认不出)。
apply 照它办:带着 / 不带着记成 skill 判的(ledger.judge,理由照写);读不出的摆成逐天题(不带推荐);同一天已经摆着
逐天题的(它不在要判的日子里)不记不摆,列出来;问读法的不记、不摆,列给会话出一道读法题(spec §3.4「一条反馈说了两样、其中一样是阶跃本身就有的,
问他毛病指哪样」);版本指纹对不上现在的 app(判完又改了 app)、结果里有不认识的行,一处都不写。

分方向计数(count):交还那几句用
-------------------------------
每条反馈:skill 判的、这一版还在买、他没亲口改过的日子,分 upheld(还带毛病)/ cleared(不带)两组列出日期,连同同一次
形状上读不出摆成题的、还没判的天数;这一轮判的(判的时刻在这一轮定格之后)标出来;他改过判的(skill 判了、他后来在
页面上或对话里说了的:页面上改的 skill 那条还在 by_session.days,对话里改的挪进了 by_session.overruled)另列一组,带
skill 判的与他说的。交还时照它说「这条反馈同一次阶跃上又买了 N 天,我照你标的那天比,判 a 天还带毛病、b 天不带」
(N 是同一次形状上他没评过的全部),点得到是哪几天。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

from path2_web.annotation import ledger as L
from path2_web.annotation import match
from path2_web.annotation import questions as Q
from path2_web.annotation import store

VERDICT_WORDS = {"带着": L.UPHELD, "不带着": L.CLEARED}
UNREAD, READING = "读不出", "问读法"
_ROW = re.compile(r"-\s*(\d{4}-\d{2}-\d{2})\s*[:：]\s*(带着|不带着|读不出|问读法)\s*(?:\|\s*(.*))?")
_HEAD = re.compile(r"##\s*(f-\S+)\s*")
_DONE = re.compile(r"<!--\s*@done\s+(\S+)\s*-->")
DAY_RANK = 5            # 逐天题的要紧程度(1 最要紧;逐天题排后,spec D3,待验证 · 检查)


# ───────────────────────── 要判的日子 ─────────────────────────
def groups(f, fb: Mapping) -> Optional[dict]:
    """一条反馈在现在的 app 下按天拆开的买点日(match.feedback_check,带上 skill 判的);f 是 backlog.Facts(交还时
    读齐的,new_buys 是现在的 app);这只股票没跑出买点为 None。"""
    b = (f.new_buys or {}).get(fb["symbol"])
    if b is None:
        return None
    skill = L.skill_days(f.ledger.session)
    return match.feedback_check(fb, b, f.verdicts.get(fb["id"]), pos_days=f.pos.get(fb["symbol"]),
                                cuts=f.cuts.get(fb["symbol"]), skill=skill.get(fb["id"], {}))[1]


def to_judge(f, only: Sequence[str] = ()) -> dict:
    """要判的日子 {反馈编号: [日期]}(模块说明「要判的日子」),按编号排;已经摆着逐天题的那天不算(题等他答,不再
    另判);only 给了只看这几条反馈。"""
    out = {}
    for fid, fb in sorted(f.feedback.items()):
        if only and fid not in only:
            continue
        g = groups(f, fb)
        days = [d for d in (g or {}).get("unjudged", ()) if open_day_question(f.reading, fid, d) is None]
        if days:
            out[fid] = days
    return out


# ───────────────────────── 材料 ─────────────────────────
@dataclass
class Piece:
    """一条反馈的材料:marked 是他标的那几天 (起, 止);lines 是他的原话 [{body, nodes?, stretch?}](逐天题的 lines 同形);
    features 是原话引到的特征 [{id, name, definition}];days 是要判的日子;facts 是 {日期: 一包事实}(要判的日子与他
    标的那几天);bought_marked 是他标的那几天里这一版还买的日子;他标的那几天这一版都不买时,unbought_marked 是他标的
    头尾两天,读数照同一次形状上要判的日子那一次的切法量。"""
    fid: str
    symbol: str
    target: str
    marked: tuple
    lines: list
    features: list
    days: list
    facts: dict = field(default_factory=dict)
    bought_marked: list = field(default_factory=list)
    unbought_marked: list = field(default_factory=list)


def lines_of(fb: Mapping) -> list:
    """他的原话,一行一个 {body, nodes?, stretch?}:一行一行写的照行(nodes 是行首挂的 node 名,stretch 是现象时段
    原样);旧写法是一行 note,nodes 是点出的 node。"""
    if fb.get("lines"):
        out = []
        for ln in fb["lines"]:
            row = {"body": store.body_marks(ln.get("body") or [])["text"]}
            nodes = [b["node"] for b in ln.get("nodes") or ()]
            if nodes:
                row["nodes"] = nodes
            if ln.get("stretch"):
                row["stretch"] = dict(ln["stretch"])
            out.append(row)
        return out
    row = {"body": fb.get("note") or ""}
    if fb.get("nodes"):
        row["nodes"] = list(fb["nodes"])
    return [row]


def features_of(fb: Mapping, state: Mapping, history: Optional[Mapping] = None) -> list:
    """原话引到的特征 [{id, name, definition}](主动引用与自动匹配,退出的不算;按出现先后,不重复);定义取 state 里
    现在的原文。"""
    from path2_web.annotation import mentions as M
    tm = store.text_marks("feedback", fb)
    by_id = {w["id"]: w for w in state.get("features", [])}
    out, seen = [], set()
    for m in M.mentions(tm["body"], "feedback", state.get("features", []), history=history, exits=tm["exits"]):
        if not m.counted:
            continue
        for fid in m.fids:
            if fid in by_id and fid not in seen:
                seen.add(fid)
                w = by_id[fid]
                out.append({"id": fid, "name": w["name"], "definition": w.get("definition") or ""})
    return out


def material(f, state: Mapping, runs: Mapping, *, history: Optional[Mapping] = None,
             only: Sequence[str] = ()) -> list[Piece]:
    """要判的每条反馈一块材料(模块说明「材料」)。f 是 backlog.Facts;state 是现在的标注状态(特征定义取它);runs 是
    {股票: day_cells.DayRun}(现在的 app 跑出的读数;没有那只股票的只给现象时段那一样事实)。"""
    from path2_web.annotation import day_cells
    out = []
    for fid, days in to_judge(f, only).items():
        fb = f.feedback[fid]
        run = runs.get(fb["symbol"])
        lines = lines_of(fb)
        stretches = [ln["stretch"] for ln in lines if ln.get("stretch")]
        dates = (f.new_buys or {})[fb["symbol"]].dates
        p = Piece(fid, fb["symbol"], fb["target"], (fb["start"], fb["end"]), lines, features_of(fb, state, history),
                  days)
        b = (f.new_buys or {})[fb["symbol"]]
        p.bought_marked = [d for d in b.buy_days if fb["start"] <= d <= fb["end"]]
        cuts = f.cuts.get(fb["symbol"])
        for d in [*p.bought_marked, *days]:
            hit = day_cells.shape_hit(run, fb, d, cuts) if run is not None else None
            if hit is None and run is not None and d in p.bought_marked:
                hit = next((i for i, h in enumerate(run.buys.hits) if d in h.buy_days), None)
            p.facts[d] = day_cells.facts(run, hit, d, stretches, dates)
        if not p.bought_marked and run is not None:      # 他标的那几天不买了:拿要判的那一次的切法量他标的头尾两天
            hit = next((h for h in (day_cells.shape_hit(run, fb, d, cuts) for d in days) if h is not None), None)
            p.unbought_marked = [d for d in dict.fromkeys((fb["start"], fb["end"])) if d in run.day]
            for d in p.unbought_marked:
                p.facts[d] = day_cells.facts(run, hit, d, stretches, dates)
        out.append(p)
    return out


def _stretch_text(st: Mapping) -> str:
    """一段现象时段写成材料里的说法:标到买点当天的写「<起> 起标到买点当天」,其余写起止(同一天只写一个)。"""
    return f"{st['start']} 起标到买点当天" if st.get("to_day") else (
        st["start"] if st["start"] == st["end"] else f"{st['start']}～{st['end']}")


def _fact(text: Optional[str]) -> str:
    """一天的事实写进材料:day_cells 的说法是对用户说的(「你标的现象时段」),材料给代理读,换成「他标的」。"""
    return (text or "（没有可附的事实）").replace("你标的", "他标的")


def render(pieces: Sequence[Piece], *, app: str, app_ver: str, look: str) -> str:
    """材料写成给代理读的一份 markdown(模块说明「材料」);look 是 look.py 的路径(写进看图命令)。"""
    out = [f"# 逐天材料：{app}（版本指纹 {app_ver}）", "",
           f"要判 {sum(len(p.days) for p in pieces)} 天、{len(pieces)} 条反馈。交回的文件末行写 "
           f"`<!-- @done {app_ver} -->`。", ""]
    for p in pieces:
        a, b = p.marked
        out += [f"## {p.fid}（{p.symbol}）", "",
                f"- 他标的那几天：{a if a == b else f'{a}～{b}'}（{p.target}）",
                "- 他的原话（一行一个；「阶段」是这一行挂的 node，只在那一段里找；「现象时段」只是他举的例子，不限定哪些"
                "日子可能带毛病）："]
        for i, ln in enumerate(p.lines, 1):
            tail = []
            if ln.get("nodes"):
                tail.append("阶段 " + "、".join(ln["nodes"]))
            if ln.get("stretch"):
                tail.append("现象时段 " + _stretch_text(ln["stretch"]))
            out.append(f"  {i}. 「{ln['body']}」" + (f"（{'；'.join(tail)}）" if tail else ""))
        if p.features:
            out.append("- 原话引到的特征（定义原文）：")
            for w in p.features:
                body = "\n".join("    " + x for x in (w["definition"] or "（没写定义）").split("\n"))
                out += [f"  - 「{w['name']}」（{w['id']}）：", body]
        else:
            out.append("- 原话没引到特征")
        if p.bought_marked:
            out.append("- 他标的那几天里这一版还买的：")
            out += [f"  - {d}：{_fact(p.facts.get(d))}" for d in p.bought_marked]
        elif p.unbought_marked:
            out.append("- 他标的那几天这一版都不买了（读数照同一次形状上要判的日子那一次的切法量；看图比）：")
            out += [f"  - {d}：{_fact(p.facts.get(d))}" for d in p.unbought_marked]
        else:
            out.append("- 他标的那几天这一版都不买了：拿 K 线看他标的那几天，和要判的日子比")
        out.append(f"- 要判的日子（{len(p.days)} 天）：")
        out += [f"  - {d}：{_fact(p.facts.get(d))}" for d in p.days]
        lo, hi = min(a, *p.days), max(b, *p.days)
        out += [f"- 看图：`uv run python {look} {app} {p.symbol} {lo} {hi}`", ""]
    return "\n".join(out)


# ───────────────────────── 逐天题 ─────────────────────────
def day_question(fb: Mapping, day: str, state: Mapping, *, history: Optional[Mapping] = None,
                 rank: int = DAY_RANK, rnd: Optional[str] = None, text: Optional[str] = None) -> dict:
    """问他 day 这天还带不带反馈 fb 说的毛病的那道逐天题(questions.py「逐天题」的字段,摆题交给 Q.place):原话、挂的
    阶段、现象时段、引到的特征定义都照标注备齐,不带推荐。"""
    q = {"type": Q.DAY, "rank": rank, "symbol": fb["symbol"], "date": day, "feedback": fb["id"],
         "marked": [fb["start"], fb["end"]], "lines": lines_of(fb)}
    feats = features_of(fb, state, history)
    if feats:
        q["features"] = feats
    if rnd is not None:
        q["round"] = rnd
    if text is not None:
        q["text"] = text
    return q


def open_day_question(reading: Q.Reading, fid: str, day: str) -> Optional[dict]:
    """还摆着的、问这条反馈这一天的逐天题(没有为 None)。"""
    return next((q for q in reading.questions if q["type"] == Q.DAY and q["feedback"] == fid and q["date"] == day), None)


# ───────────────────────── 判读结果 ─────────────────────────
@dataclass
class Result:
    """代理交回的判读结果:rows 是 {反馈编号: [(日期, 带着 / 不带着 / 读不出 / 问读法, 一句)]};done 是末行写的版本
    指纹(没写为 None);problems 是认不出的行。"""
    rows: dict = field(default_factory=dict)
    done: Optional[str] = None
    problems: list = field(default_factory=list)


# check: verdict
def parse_result(text: str) -> Result:
    """读代理交回的判读结果(格式见模块说明「判读结果」)。空行、块头之外的说明行(不以「- 」开头)不算;以「- 」开头
    却认不出的行、块头之前的行记进 problems。"""
    out, cur = Result(), None
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = _DONE.fullmatch(s)
        if m:
            out.done = m.group(1)
            continue
        m = _HEAD.fullmatch(s)
        if m:
            cur = out.rows.setdefault(m.group(1), [])
            continue
        if not s.startswith("-"):
            continue
        m = _ROW.fullmatch(s)
        if m is None or cur is None:
            out.problems.append(s)
            continue
        cur.append((m.group(1), m.group(2), (m.group(3) or "").strip()))
    return out



# check: verdict
def merge(results: Sequence[Result]) -> Result:
    """几份判读结果并成一份(按反馈分份派的几个代理各交一份;只有一份也过一遍):同一条反馈的同一天只能交回一次,
    多出来的那行记进 problems;各份末行的版本指纹要一致,不一致记进 problems。"""
    out, seen = Result(), set()
    for r in results:
        out.problems += r.problems
        for fid, rows in r.rows.items():
            dst = out.rows.setdefault(fid, [])
            for row in rows:
                if (fid, row[0]) in seen:
                    out.problems.append(f"{fid} {row[0]} 交回了两次")
                    continue
                seen.add((fid, row[0]))
                dst.append(row)
    dones = {r.done for r in results}
    if len(dones) == 1:
        out.done = dones.pop()
    else:
        out.problems.append("几份结果末行的版本指纹不一致:" + "、".join(sorted(str(d) for d in dones)))
    return out

@dataclass
class Applied:
    """apply 做了什么:judged {反馈编号: {upheld: [日期], cleared: [日期]}};asked [(题号, 反馈编号, 日期)];already
    [(反馈编号, 日期)] 同一天已经摆着逐天题、这一行没记没摆;reading [(反馈编号, 日期, 一句)] 要会话出读法题的;missing
    [(反馈编号, 日期)] 要判却没交回的;extra [(反馈编号, 日期)] 交回了、却不在要判的日子里的(没记)。"""
    judged: dict = field(default_factory=dict)
    asked: list = field(default_factory=list)
    already: list = field(default_factory=list)
    reading: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    extra: list = field(default_factory=list)


REDO = "一处都没写:重新备材料(days.py material)、重派,不手改结果文件"


class Refused(ValueError):
    """判读结果用不了(版本指纹对不上、有认不出的行),一处都没写。"""


# check: verdict
def apply(f, result: Result, *, app_ver: str, mapping_file, state: Mapping, history: Optional[Mapping] = None,
          page: Optional[Mapping] = None, machine: str, rnd: Optional[str] = None, mod=None) -> Applied:
    """照判读结果办(模块说明「判读结果」):f 是 backlog.Facts(要判的日子照它算);page 是页面上各处的值(judge 拒他
    在页面上判过的那天);state、history 给逐天题备原话与特征定义;machine 是摆题的机器;rnd 是这一轮(round 名)。"""
    if result.problems:
        raise Refused("判读结果用不了:" + ";".join(result.problems[:5]) + f"。{REDO}")
    if result.done is None:
        raise Refused(f"判读结果没有末行的版本指纹:多半没判完就停了。{REDO}")
    if result.done != app_ver:
        raise Refused(f"判读结果末行的版本指纹是 {result.done!r},现在的 app 是 {app_ver}:判完又改了 app。{REDO}")
    want = to_judge(f)
    out = Applied()
    for fid, rows in sorted(result.rows.items()):
        days = set(want.get(fid, ()))
        for day, verdict, why in rows:
            if day not in days:
                (out.already if open_day_question(f.reading, fid, day) is not None else out.extra).append((fid, day))
                continue
            days.discard(day)
            if verdict in VERDICT_WORDS:
                L.judge(mapping_file, fid, [day], VERDICT_WORDS[verdict], why=why or None, page=page, mod=mod)
                out.judged.setdefault(fid, {L.UPHELD: [], L.CLEARED: []})[VERDICT_WORDS[verdict]].append(day)
            elif verdict == UNREAD:
                q = Q.place(f.rounds_dir, f.pattern, day_question(f.feedback[fid], day, state, history=history, rnd=rnd),
                            machine=machine)
                out.asked.append((q["id"], fid, day))
            else:
                out.reading.append((fid, day, why))
        out.missing += [(fid, d) for d in sorted(days)]
    out.missing += [(fid, d) for fid, ds in sorted(want.items()) if fid not in result.rows for d in ds]
    return out


# ───────────────────────── 分方向计数 ─────────────────────────
def count(f, *, since: Optional[str] = None) -> list[dict]:
    """交还那几句用的分方向计数(模块说明「分方向计数」):[{feedback, symbol, upheld: [日期], cleared: [日期],
    asked: [日期], pending: [日期], new: [日期], changed: [{date, skill, user, source}]}],只列 skill 判过日子的反馈
    (现在判着的,或判过、被他改掉的),按编号排。upheld / cleared 是这一版还在买、他没亲口改过的 skill 判的;asked 是
    同一次形状上 skill 没判、摆着逐天题问他的,pending 是连题也还没有的(两样合起来就是还没评的)。since 是这一轮定格的
    时刻(UTC 到秒),判的时刻不早于它的进 new;不给时 new 为空。changed 是他改过判的:页面上改的(skill 那条还在
    by_session.days)与对话里改的(skill 那条挪进了 by_session.overruled)。"""
    skill = L.skill_days(f.ledger.session)
    mine = (f.ledger.by_session.get("days") or {})
    overruled = (f.ledger.by_session.get("overruled") or {})
    out = []
    for fid, fb in sorted(f.feedback.items()):
        if fid not in skill and fid not in overruled:
            continue
        g = groups(f, fb) or {}
        up = list(g.get(match.SKILL_UPHELD) or ())
        cl = list(g.get(match.SKILL_CLEARED) or ())
        rest = list(g.get("unjudged") or ())
        asked = [d for d in rest if open_day_question(f.reading, fid, d) is not None]
        new = sorted(d for d in [*up, *cl]
                     if since is not None and L._instant(mine[fid][d].get("at")) >= L._instant(since))
        was = {**{d: v["value"] for d, v in (overruled.get(fid) or {}).items()},
               **{d: value for value, ds in (skill.get(fid) or {}).items() for d in ds}}
        changed = []
        for d, value in was.items():
            v = f.values.get(f"days {fid} {d}")
            if v is not None:
                changed.append({"date": d, "skill": value, "user": v.value, "source": v.source})
        if up or cl or changed:
            out.append({"feedback": fid, "symbol": fb["symbol"], "upheld": up, "cleared": cl, "asked": asked,
                        "pending": [d for d in rest if d not in asked], "new": new,
                        "changed": sorted(changed, key=lambda c: c["date"])})
    return out


def count_lines(rows: Sequence[Mapping], label) -> list[str]:
    """count 的结果写成给会话看的几行(label(反馈编号) 是这条反馈的一句标签);没有为空。「又买了 N 天」数的是同一次
    形状上他没评过的全部(skill 判的两组,连同摆着题的、还没判的)。"""
    out = []
    for r in rows:
        n = len(r["upheld"]) + len(r["cleared"]) + len(r["asked"]) + len(r["pending"])
        line = (f"- {label(r['feedback'])}：同一次形状上又买了 {n} 天，skill 照他标的那天比，判 {len(r['upheld'])} 天还带"
                f"毛病" + (f"（{'、'.join(r['upheld'])}）" if r["upheld"] else "")
                + f"、{len(r['cleared'])} 天不带" + (f"（{'、'.join(r['cleared'])}）" if r["cleared"] else ""))
        if r["asked"]:
            line += f"、{len(r['asked'])} 天读不出摆成了题"
        if r["pending"]:
            line += f"、{len(r['pending'])} 天还没判（{'、'.join(r['pending'])}）"
        if r["new"]:
            line += f"；其中这一轮判的 {len(r['new'])} 天"
        if r["changed"]:
            line += "；他改过判的 " + "、".join(
                f"{c['date']}（skill {c['skill']} → 他 {c['user']}，{'页面上' if c['source'] == 'page' else '对话里'}）"
                for c in r["changed"])
        out.append(line)
    return out
