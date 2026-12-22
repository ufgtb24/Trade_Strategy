"""一行一行的原话(lines)、行首与切法记录在会话这一侧的事实:哪些股票要多存各 node 的事件、行首挂的 node 对着
哪份切法记录、反馈怎么成组(`.scratch/feedback-atom-concept/spec.md` 第 3 节「有切法记录的股票算『标过』」、
第 4 节、第 5 节「round 文件」、第 12 节「摘要（每轮读齐输入）多出的」)。

纯函数:输入是 read_annotations(...)["state"] 的形状(和 round 文件里的 AppBuys),不读文件、不读行情。只比日期、
K 线根数和 node 名,不认事件类型、不认哪两头是同一条边界:「算不算冲突、算不算对上」由会话按拓扑判。

本模块管什么
------------
- 范围:有切法记录的股票(cut_symbols)、有行首或切法记录的股票(head_symbols)——定格与这一版变了什么(version_diff)重跑时,前者
  没有样本、反馈也要跑,后者另存各个 node 的全部事件与每个 hit 绑了哪些事件(app_buys(nodes=True));
- 记录:这个 pattern 带 lines 的记录(反馈不论来源、正样本与负样本),各行的原话(line_text;里面的引用由
  feature_checks.record_places 认);
- 行首挂的 node 对着哪份切法记录(block_cuts 给拨过 / 认可 / 否认的一份与补认一份;block_cut 只要一份时取前者,
  没有前者取补认):同一只股票上 node 相同,且记录的用户那段(store.cut_span)或它的见到的段的外包络,和行首挂的
  这个 node 见到的段的外包络共用至少一根 K 线(原子反馈 spec 第 3 节「行首里这个 node……和它相交时显示的就是它」)。只按日期认,不看 app 版本、不按 ref 认(同一次形状里几组点事件共用一段基准 event
  起止,按 ref 认会把几组认成一份)。补认(seen 为空,说的是「这里该有一个」、不绑事件组)不按日期认,node 相同
  且下面两条满足一条就算:按形状认——它的 ref 和块的 ref 都有、共用 K 线(同一次形状;没有事件的块 ref 取这一处
  存下的第一段基准 event 起止,这一处没存时退到这里基准 node 的事件起止);按样本日认——块所在的这一处是样本、
  样本日就是补认记下的 sample_date(说它的那一处;record_day)。只有一边有 ref、或两边都没有,又不是说它的那一处
  时不算:同一只股票上几个 app 什么都没认出的正样本各说各的,app 后来认出了形状、块重取后带上 ref,说它的那个
  样本照样认得回。不带日期的补认也对得回挂它的那一行;一块因此能同时对着一份拨过 / 认可 / 否认的和一份补认。
  界面行首认切法记录用的是同一条规矩(path2_web_ui/src/annotate/headCuts.ts 的 blockHasCut),两边要一起改;
- 反馈的组(group_places):一行一行写的按特征分组——一行里接上了特征的每处引用(主动引用、自动匹配)进那个特征的组;
  一行里一处都没有时按这一行成组(共享的一行以共享标识为名);旧反馈一个旧 issue 算一组。
"""
from __future__ import annotations

import bisect
import datetime as dt
import re
from typing import Mapping, Optional

from path2_web.annotation import store
from path2_web.annotation.feature_checks import record_places
from path2_web.annotation.store import cut_span


def _overlaps(a, b) -> bool:
    """两段日期 (start, end) 有没有共用的 K 线(两端都含;日期都是交易日)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def hull(spans) -> Optional[tuple]:
    """几段日期的外包络 (最早的起点, 最晚的终点);没有段为 None。"""
    spans = list(spans)
    if not spans:
        return None
    return min(s for s, _ in spans), max(e for _, e in spans)


# ───────────────────────── 范围:要跑、要多存的股票 ─────────────────────────
def cut_symbols(state: Mapping, pattern: str) -> set:
    """有这个 pattern 的切法记录的股票。"""
    return {c["symbol"] for c in state["charts"] if any(x["pattern"] == pattern for x in c.get("annotated_cuts", ()))}


def _has_head(record: Mapping) -> bool:
    """记录里有没有哪一行挂了 node 或现象时段。"""
    return any(line.get("nodes") or line.get("stretch") for line in record.get("lines") or ())


def head_symbols(state: Mapping, pattern: str) -> set:
    """有行首(这个 pattern 的反馈、样本里有一行挂了 node 或现象时段)或有这个 pattern 的切法记录的股票。"""
    out = cut_symbols(state, pattern)
    for c in state["charts"]:
        recs = [*c["samples"], *c.get("feedback", ())]
        if any(r["pattern"] == pattern and _has_head(r) for r in recs):
            out.add(c["symbol"])
    return out


# ───────────────────────── 一行的原话 ─────────────────────────
def line_text(line: Mapping) -> str:
    """一行原话去掉标记后的字(主动引用、行里的退出的字照原样连进去;同 store.lines_note 的一行)。"""
    return store.body_marks(line.get("body") or [])["text"]


def record_lines(record: Mapping) -> list[dict]:
    """一条记录的行:带 lines 的取 lines;旧写法的 note 按换行拆成没有行首的行(只在已有的换行处拆,和面板把旧反馈
    转成新写法、旧反馈标准化同一种拆法;空 note 没有行)。"""
    if record.get("lines"):
        return list(record["lines"])
    note = record.get("note") or ""
    return [{"body": [t] if t else []} for t in note.split("\n")] if note else []


# ───────────────────────── 行首挂的 node 对着哪份切法记录 ─────────────────────────
def _dates_meet(block: Mapping, cut: Mapping) -> bool:
    """按日期认:node 相同,记录的用户那段或它见到的段的外包络,和块见到的段的外包络共用 K 线;块没有见到的段时不算。"""
    h = hull(tuple(sp) for sp in block.get("seen") or ())
    if cut["node"] != block["node"] or h is None:
        return False
    user, was = cut_span(cut), hull(tuple(sp) for sp in cut["seen"])
    return (user is not None and _overlaps(user, h)) or (was is not None and _overlaps(was, h))


def record_day(record: Mapping) -> Optional[str]:
    """一条记录这一处是哪一天(补认按样本日认时比的那一天):样本是样本日;反馈(一段范围)没有,为 None。"""
    return None if "start" in record else record["date"]


def block_hits_cut(block: Mapping, cut: Mapping, day: Optional[str]) -> bool:
    """行首挂的一个 node(block:lines 里 nodes 的一项 {node, seen, ref?, …})和一份切法记录对不对得上(模块说明「行首
    挂的 node 对着哪份」;调用方先按股票、pattern 筛好)。day 是这一行所在记录的 record_day。补认按形状(两边的 ref
    都有、相交)或样本日(day 就是它记下的 sample_date)认;其余按日期认,块没有见到的段(这一处没有这个 node 的事件)
    时对不上。"""
    if cut.get("add"):
        if cut["node"] != block["node"]:
            return False
        mine, theirs = cut.get("ref"), block.get("ref")
        return bool(mine and theirs and _overlaps(mine, theirs)) or (day is not None and cut.get("sample_date") == day)
    return _dates_meet(block, cut)


def cut_form(cut: Mapping) -> str:
    """一份切法记录是哪一种:deny(否认)/ add(补认)/ cut(拨过或认可的)。"""
    return "deny" if cut.get("deny") else "add" if cut.get("add") else "cut"


def seen_ends(cut: Mapping, key: str) -> list:
    """切法记录见到的段各段这一头(key 为 start 或 end)的日子,去重升序;各段这一头不同(开口)时不止一个。"""
    return sorted({sp[0 if key == "start" else 1] for sp in cut["seen"]})


def agrees(cut: Mapping, key: str) -> bool:
    """切法记录的这一头(key 为 start 或 end)是不是认可:见到的各段在这一头是同一天,存的正是那天。各段不同(开口)时没有
    认可,等于其中一天也是拨到了那天(同 path2_web_ui/src/annotate/headCuts.ts 的 endView)。"""
    return cut.get(key) is not None and seen_ends(cut, key) == [cut[key]]


def block_cuts(block: Mapping, cuts, day: Optional[str]) -> tuple[Optional[Mapping], Optional[Mapping]]:
    """cuts(同一只股票、同一个 pattern 的切法记录)里和行首挂的这个 node 对得上的两份:(拨过 / 认可 / 否认的那份,
    补认的那份),没有的为 None;day 是这一行所在记录的 record_day。同一种对得上两份时取先出现的:拨过的同一 node
    上用户那段相交的存储只收一份,两份都对得上(两台机器各建、同步后才相交,读的时候列在 violations 里)时才会这样;
    补认在一处一个 node 只说一份,不带日期的存储拦不住第二份(同一次形状上两个样本各补一份不带日期的),同样取先
    出现的。"""
    hits = [c for c in cuts if block_hits_cut(block, c, day)]
    return (next((c for c in hits if not c.get("add")), None), next((c for c in hits if c.get("add")), None))


def block_cut(block: Mapping, cuts, day: Optional[str]) -> Optional[Mapping]:
    """只要一份时(行首里这个 node 用户给的段、否认):block_cuts 的两份里拨过 / 认可 / 否认的那份,没有时补认那份;
    都没有为 None。"""
    cut, add = block_cuts(block, cuts, day)
    return cut if cut is not None else add


# ───────────────────────── 交易日运算 ─────────────────────────
class Bars:
    """一只股票的交易日(round 文件里 AppBuys.dates,升序),按 K 线根数算距离与长短。日期不必是交易日:不是的按它
    之后最近的那根算位置。"""

    def __init__(self, dates):
        self.dates = tuple(dates)

    def __bool__(self) -> bool:
        return bool(self.dates)

    def count(self, a: str, b: str) -> int:
        """[a, b] 里有几根 K 线(a 晚于 b 为 0)。"""
        if a > b:
            return 0
        return bisect.bisect_right(self.dates, b) - bisect.bisect_left(self.dates, a)

    def delta(self, a: str, b: str) -> int:
        """从 a 到 b 差几根:b 晚为正、早为负(两天都是交易日时就是下标差,同 cut_check 的差几根)。"""
        return bisect.bisect_left(self.dates, b) - bisect.bisect_left(self.dates, a)

    def days(self, a: str, b: str) -> list:
        """[a, b] 里的交易日。"""
        return list(self.dates[bisect.bisect_left(self.dates, a):bisect.bisect_right(self.dates, b)])


def overlap(a, b) -> Optional[tuple]:
    """两段日期的交集 (起, 止);不相交为 None。"""
    s, e = max(a[0], b[0]), min(a[1], b[1])
    return (s, e) if s <= e else None


def relation(a, b, bars: Bars) -> dict:
    """两段用户给的段(a 起点不晚于 b)之间只靠日期算得出的关系:{kind: overlap / adjoin / gap, count: 重叠或空档几根,
    start_diff: 起点差几根(b 减 a), end_diff: 终点差几根(b 减 a)}。adjoin 是 b 的起点正好是 a 终点的下一根。
    哪两段该相接、哪两头是同一条边界不在这里判(由会话按拓扑判)。"""
    both = overlap(a, b)
    if both is not None:
        kind, n = "overlap", bars.count(*both)
    else:
        n = bars.delta(a[1], b[0]) - 1
        kind = "adjoin" if n == 0 else "gap"
    return {"kind": kind, "count": n, "start_diff": bars.delta(a[0], b[0]), "end_diff": bars.delta(a[1], b[1])}


# ───────────────────────── 每次形状的切法汇总 ─────────────────────────
def shape_groups(cuts: list, checks: Mapping) -> list[list]:
    """一只股票上的切法记录按「同一次形状」分组(从第一份出现的先后排):两份的每版核对认出的同一次形状共用 hit
    (checks 是 {切法记录编号: cut_check.check_cut 的结果},改之前那一版;没有的当认不出),或两份存下的这次形状的
    基准 event 起止(ref)共用 K 线,就算同一次;都对不上的自成一组。只按日期与 hit 认,不认事件类型。"""
    parent = list(range(len(cuts)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    hits = [set((checks.get(c["id"]) or {}).get("hits") or ()) for c in cuts]
    for i in range(len(cuts)):
        for j in range(i + 1, len(cuts)):
            ri, rj = cuts[i].get("ref"), cuts[j].get("ref")
            if hits[i] & hits[j] or (ri and rj and _overlaps(ri, rj)):
                parent[root(j)] = root(i)
    groups: dict = {}
    for i, c in enumerate(cuts):
        groups.setdefault(root(i), []).append(c)
    return list(groups.values())


def shape_pairs(group: list, bars: Bars) -> list[dict]:
    """同一次形状上几份切法记录两两之间的关系(relation):只比用户那段有日期、不是否认的,不同 node 的两份;
    [{a, b, rel}],a 是起点较早的那份(起点相同时按出现先后)。"""
    spans = [(c, cut_span(c)) for c in group if not c.get("deny") and cut_span(c) is not None]
    out = []
    for i in range(len(spans)):
        for j in range(i + 1, len(spans)):
            (c1, s1), (c2, s2) = spans[i], spans[j]
            if c1["node"] == c2["node"]:
                continue
            if s2[0] < s1[0]:
                (c1, s1), (c2, s2) = (c2, s2), (c1, s1)
            out.append({"a": c1, "b": c2, "rel": relation(s1, s2, bars)})
    return out


# ───────────────────────── 现象时段逐买点日的落点 ─────────────────────────
def stretch_span(stretch: Mapping, day: str) -> tuple:
    """现象时段到 day 为止时的起止:终点「到当天」的取 day(一个买点日,或这一处的范围末日),其余照存下的终点。"""
    return stretch["start"], (day if stretch.get("to_day") else stretch["end"])


def _covered(spans, part, bars: Bars) -> set:
    """part 里落在 spans 任一段里的交易日。"""
    out: set = set()
    for sp in spans:
        both = overlap(sp, part)
        if both is not None:
            out.update(bars.days(*both))
    return out


def landing(span: tuple, day: str, hit, node_spans: Mapping, node_names, bars: Bars,
            user: Optional[Mapping] = None) -> dict:
    """一段现象时段在一个买点日 day、这一次形状(hit,AppBuys.hits 里的一个)上的落点(只做日期与根数运算):
    - visible:截到当天的那部分 (起, 止),整段在这天之后为 None;after:这天之后的根数(当天看不到);
    - nodes:[{node, count, span}],截到当天的那部分落在这一次各 node 的段(这个 hit 绑的事件)里几根、落在哪几天
      (按 node_names 的先后;一根也不落的不列);user 给了时({node: 用户那段}),那几个 node 换成用户的段算;
    - outside:截到当天的那部分落在这一次各段之外几根;others:那几天这只股票上 app 认出的别的事件
      [{node, span}](不在这个 hit 里的,node_spans 取)。"""
    visible = overlap(span, (span[0], day))
    after = bars.count(max(span[0], _next(bars, day)), span[1]) if span[1] > day else 0
    out = {"visible": visible, "after": after, "nodes": [], "outside": 0, "others": []}
    if visible is None:
        return out
    order = {n: k for k, n in enumerate(node_names)}
    mine = {n: ([tuple(user[n])] if user and n in user else [tuple(sp) for sp in v]) for n, v in hit.nodes.items()}
    covered: set = set()
    for n in sorted(mine, key=lambda x: (order.get(x, len(order)), x)):
        got = sorted(_covered(mine[n], visible, bars))
        if got:
            out["nodes"].append({"node": n, "count": len(got), "span": (got[0], got[-1])})
            covered |= set(got)
    rest = [d for d in bars.days(*visible) if d not in covered]
    out["outside"] = len(rest)
    if rest:
        bound = {(n, tuple(sp)) for n, v in hit.nodes.items() for sp in v}
        out["others"] = [{"node": n, "span": tuple(sp)} for n in sorted(node_spans, key=lambda x: (order.get(x, len(order)), x))
                         for sp in node_spans[n] if (n, tuple(sp)) not in bound
                         and any(sp[0] <= d <= sp[1] for d in rest)]
    return out


def _next(bars: Bars, day: str) -> str:
    """day 之后的第一根 K 线;没有了返回比任何日期都晚的串。"""
    k = bisect.bisect_right(bars.dates, day)
    return bars.dates[k] if k < len(bars.dates) else "9999-12-31"


def hit_user_spans(hit, cuts) -> dict:
    """这个 hit 上用户给过切法的 node 的段:{node: 用户那段}。一份拨过 / 认可的切法记录(不是否认、不是补认、有段)的
    node 在这个 hit 里、用户那段或它见到的段的外包络和这个 node 在这个 hit 里的事件的外包络共用 K 线,就算这一次的
    (同 block_hits_cut 里拨过的那种认法)。补认说的是这里该有一个(没买到的地方),不是这个 hit 里这个 node 该怎么切,不算。"""
    out = {}
    for c in cuts:
        span = cut_span(c)
        if c.get("deny") or c.get("add") or span is None or c["node"] not in hit.nodes:
            continue
        if _dates_meet({"node": c["node"], "seen": [list(sp) for sp in hit.nodes[c["node"]]]}, c):
            out.setdefault(c["node"], span)
    return out


# ───────────────────────── 原话里的日期 ─────────────────────────
_DATE_TOKEN = re.compile(r"(?<![\d-])(?:(\d{4})-(\d{2})-(\d{2})|(\d{2})-(\d{2}))(?![\d-])")
_JOIN = re.compile(r"\s*(?:→|->|—>|到|至|~|～|—|–)\s*")


def _mk(y: int, m: int, d: int) -> Optional[str]:
    """年月日 → YYYY-MM-DD;不是真实日期为 None。"""
    try:
        return dt.date(y, m, d).isoformat()
    except ValueError:
        return None


def _nearest_year(m: int, d: int, near: tuple, last: Optional[str] = None) -> Optional[str]:
    """只写了月-日的日期取哪一年:前后三年里离 near(这一处的范围)最近的那个(落在范围里为 0);给了 last(图上最晚
    的一天,训练段末日)时,晚于它的年份不取(都晚于它时照最近的取)。"""
    y0 = int(near[0][:4])

    def dist(s: str) -> int:
        a = dt.date.fromisoformat(s)
        lo, hi = dt.date.fromisoformat(near[0]), dt.date.fromisoformat(near[1])
        return 0 if lo <= a <= hi else min(abs((a - lo).days), abs((a - hi).days))
    cands = [s for s in (_mk(y, m, d) for y in (y0 - 1, y0, y0 + 1)) if s is not None]
    shown = [s for s in cands if last is None or s <= last]
    return min(shown or cands, key=dist) if cands else None


def text_dates(text: str, near: tuple, last: Optional[str] = None) -> list[dict]:
    """原话里写的日期:[{raw, start, end, guessed}],一个日子 start == end,两个日子之间用 →、到、至、~ 一类连着的是
    一段。写法认两种:YYYY-MM-DD,和只写月-日的 MM-DD(两位数;年份取离这一处的范围 near 最近的那一年,不取晚于
    last 的年份,一段的终点早于起点时取下一年,guessed 为 True)。别的写法(如「7月25日」「3-5 天」)不认,像日期的
    那几种由 odd_dates 列出。"""
    toks = []
    for mt in _DATE_TOKEN.finditer(text or ""):
        if mt.group(1):
            day, guessed = _mk(int(mt.group(1)), int(mt.group(2)), int(mt.group(3))), False
        else:
            day, guessed = _nearest_year(int(mt.group(4)), int(mt.group(5)), near, last), True
        if day is not None:
            toks.append((mt.start(), mt.end(), day, guessed, mt))
    out, k = [], 0
    while k < len(toks):
        s, e, day, guessed, mt = toks[k]
        if k + 1 < len(toks) and _JOIN.fullmatch(text[e:toks[k + 1][0]]):
            s2, e2, day2, g2, mt2 = toks[k + 1]
            if g2 and not mt2.group(1):
                day2 = _mk(int(day[:4]), int(mt2.group(4)), int(mt2.group(5))) or day2
                if day2 < day:
                    day2 = _mk(int(day[:4]) + 1, int(mt2.group(4)), int(mt2.group(5))) or day2
            out.append({"raw": text[s:e2], "start": day, "end": day2, "guessed": guessed or g2})
            k += 2
        else:
            out.append({"raw": text[s:e], "start": day, "end": day, "guessed": guessed})
            k += 1
    return out


_ODD_DATE = re.compile(r"\d{1,2}\s*月\s*\d{1,2}\s*[日号]?|\d{4}/\d{1,2}/\d{1,2}|(?<![\d/])\d{2}/\d{2}(?![\d/])")


def odd_dates(text: str) -> list[str]:
    """原话里像日期、却不是 text_dates 认的那两种写法的片段(如「7月25日」「2025/07/25」「07/25」),原样列出:
    这些不按日期对照,由读的人自己看。"""
    return [mt.group(0) for mt in _ODD_DATE.finditer(text or "")]


def against(said: Mapping, span: tuple, bars: Bars) -> dict:
    """原话里的一个日子或一段(said:text_dates 的一项)对行首里的一段(span)只靠日期算的对照:
    一个日子:{inside: 在不在段里, before / after: 在段前、段后几根};一段:{start_diff, end_diff(原话减行首,
    原话晚为正), covers: 盖住行首这一段几根, total: 行首这一段几根}。"""
    if said["start"] == said["end"]:
        d = said["start"]
        return {"inside": span[0] <= d <= span[1], "before": max(0, bars.delta(d, span[0])),
                "after": max(0, bars.delta(span[1], d))}
    both = overlap((said["start"], said["end"]), span)
    return {"start_diff": bars.delta(span[0], said["start"]), "end_diff": bars.delta(span[1], said["end"]),
            "covers": bars.count(*both) if both else 0, "total": bars.count(*span)}


# ───────────────────────── 反馈的组 ─────────────────────────
def group_places(picked: Mapping, features, history: Optional[Mapping]) -> list[tuple[str, list]]:
    """用户自己挑的反馈(picked:{编号: 反馈})按组列出:[(组名, [(反馈编号, 行号或 None, 第几处引用或 None)])]。认引用
    照 feature_checks.record_places(features 是特征清单,history 是名字历史 by_name;写着旧名的主动引用照它认)。
    - 带 lines 的(新写法):一行里每处接上了特征的引用(主动引用、自动匹配;退出的不算)各进以特征编号为名的那一组
      (一行引用了几个特征就同时在几组;重名的几条特征并成一组,名字取第一条的编号,同摘要「按特征分组」);
      一处接上了特征的引用都没有的一行(没有引用,或只有没接上的主动引用),带共享标识的进以共享标识为名的一组
      (共享的一行),不带的自成一组,名字是 `<反馈编号>/<行号>`;
    - 旧写法:带同一个 issue 值的是一组(名字是 issue 值),不带的各自一组(名字是反馈编号);行号、第几处都为 None。
    组按第一次出现的先后(反馈按编号);组内按反馈编号、行号、第几处的先后。"""
    groups: dict = {}
    for fid in sorted(picked):
        fb = picked[fid]
        if not fb.get("lines"):
            groups.setdefault(fb.get("issue") or fid, []).append((fid, None, None))
            continue
        places = [p for p in record_places("feedback", fid, fb, features, history) if p.fids]
        for k, line in enumerate(fb["lines"], 1):
            here = [p for p in places if p.line == k]
            for p in here:
                groups.setdefault(p.fids[0], []).append((fid, k, p.n))
            if not here:
                groups.setdefault(line.get("issue") or f"{fid}/{k}", []).append((fid, k, None))
    return list(groups.items())


# ───────────────────────── 正样本冲突候选 ─────────────────────────
def pos_conflicts(pos_samples: list, cuts: list, stretches: list) -> list[dict]:
    """一只股票上用户自己的正样本日落进了他给的段的(只靠日期):[{sample, what, source, span}],source 是那份切法记录,
    或现象时段所在的 (反馈编号, 行号)。
    - 切法记录(cuts,这只股票这个 pattern 的):用户那段(store.cut_span;否认的取见到的段),what 是 cut / deny / add;
    - 现象时段(stretches:[(反馈编号, 行号, 现象时段, 这一处的范围末日)];终点「到当天」的按这一处的范围末日算),
      what 是 stretch。
    pos_samples 是这只股票上这个 pattern 的正样本。算不算冲突(这几天能不能买)由会话按拓扑判,这里只列候选。"""
    out = []
    for s in sorted(pos_samples, key=lambda x: (x["date"], x["id"])):
        for c in cuts:
            span = cut_span(c)
            if span is not None and span[0] <= s["date"] <= span[1]:
                out.append({"sample": s, "what": cut_form(c), "source": c, "span": span})
        for fid, k, st, end in stretches:
            span = stretch_span(st, end)
            if span[0] <= s["date"] <= span[1]:
                out.append({"sample": s, "what": "stretch", "source": (fid, k), "span": span})
    return out
