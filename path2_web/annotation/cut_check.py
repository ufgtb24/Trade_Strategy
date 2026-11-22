"""切法记录的每版核对(`.scratch/feedback-atom-concept/spec.md` 第 6 节「切法记录的每版核对」;词条见
path2_web/GLOSSARY.md 的切法记录)。

一个纯函数 check_cut:输入一份切法记录和当前 app 在这只股票上的事件(path2_web/app_run.py 的 AppBuys,取时要
nodes=True),只报事实,不判「算不算对上」——那由会话按端点类别判。只比日期、K 线根数和 node 名,不读事件类型、
不认哪两头是同一条边界。反馈状态接口(GET /feedback/status 的 cuts)给出的就是它的结果。

怎么核(都只比日期;两段日期有交集即共用 K 线,日期都是交易日):
1. 用户那段 = store.cut_span(动过的头取用户的,没动的头取见到的段;否认取见到的段;不带日期的补认没有段)。
2. 认同一次形状:先用记录存下的这次形状的基准 event 起止(ref)——当前 app 里基准 event 与它共用 K 线的 hit
   (shape = "ref");认不出(没存 ref、mapping 没声明基准 node、或没有这样的 hit)时退到「这个 node 绑的事件与用户
   那段共用 K 线」的 hit(shape = "overlap")。切的就是基准 node 时,两路一直都算(同判法认同一次形状时并上用户对
   基准 node 的切法,path2_web/annotation/match.py):app 把用户的一段阶跃切成几段时,后几段的 hit 不一定和 ref
   共用 K 线,只认 ref 会漏掉它们。别的 node 不这样并:跨度长的 node(如复合事件)相邻两次形状本来就重叠,并上会把
   另一次形状的 hit 算进来。
3. 取这个 node 的事件组 groups:同一次形状的各个 hit 里这个 node 绑的事件(各段起止,一个 hit 一组,相同的并成一组,
   hits 是绑它的 hit),另加候选——这个 node 不在任何 hit 里、和用户那段共用 K 线的事件,一个事件一组(hits 为空)。
   只有第 2 步什么也没认出、却有候选时,shape 记 "overlap"。
4. 报事实:
   - ends:动过的每一头(记录里带的 start、end;认可的那一头也算),在同一次形状的各个 hit 里 app 这一头是哪天
     (这个 hit 里这个 node 的事件组的外包络那一头:起点取最早、终点取最晚,同 cut_span 对见到的段的取法)、差几根。
     有 hit 绑着这个 node 时只列各 hit 的(候选不是 app 用来买的那一段);一个都没有时列各个候选(hit 为 None)。
     差几根 = app 那天在窗口交易日里的下标减用户那天的下标(负数 = app 早于用户,正数 = app 晚于用户;容差 0 根,
     一律报数,不吞小差);哪一天不在窗口交易日里时为 None。varied:这一头在这几项里是不是不止一个日子(跟着买点日
     走的那一头会在各 hit 里变);
   - overlaps:groups 里和用户那段共用 K 线的有几组(候选也算);inside:用户那段是否整个落在某一组的外包络里;
   - deny(只有否认记录有):这一版这个 node 和否认那段共用 K 线的全部事件(不论档位、在不在 hit 里),
     exceeded:其中有没有越出那段的。
5. 归类名 kind(会话在报告里翻成白话;同时成立时按下面的先后取第一个)。「可比的组」= ends 取自的那几组(有 hit
   绑着时是 hit 的组,否则是候选):
   - node_gone:app 现在没有这个 node 了(不在 app 的 node 名里);
   - not_found:这一次没了——没有可比的事件组(否认:没有和否认那段共用 K 线的事件);
   - split:一段被切成几段——和用户那段共用 K 线的组里(候选也算),有两组彼此不共用 K 线;
   - follows:跟上——动过的每一头,在 ends 的每一项里都和用户的同一天(否认没有这一档);
   - merged:被并进更大的一段——可比的组里和用户那段共用 K 线的,每一组都把用户那段整个盖住、又比它大(用户
     那段在每一组里都只是一部分;有一组正好等于用户那段就不算);否认:有和否认那段共用 K 线、又越出那段的事件;
   - off:偏了——其余(有可比的组,动过的头有对不上的;否认:这一版还认出、没越出那段)。
   不带日期的补认没有用户那段:认得出同一次形状(按 ref)且其中有这个 node 的事件组记 follows(这里有了),
   没有记 not_found,认不出形状记 None(核不了)。
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Mapping, Optional

from path2_web.annotation.store import cut_span

if TYPE_CHECKING:
    from path2_web.app_run import AppBuys

FOLLOWS, OFF, SPLIT, MERGED, NOT_FOUND, NODE_GONE = "follows", "off", "split", "merged", "not_found", "node_gone"
CUT_KINDS = (FOLLOWS, OFF, SPLIT, MERGED, NOT_FOUND, NODE_GONE)


def _overlaps(a, b) -> bool:
    """两段日期 (start, end) 有没有共用的 K 线(两端都含)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def _hull(spans) -> tuple:
    """几段日期的外包络 (最早的起点, 最晚的终点)。"""
    return min(s for s, _ in spans), max(e for _, e in spans)


def _shape_hits(cut: Mapping, buys: "AppBuys", user: Optional[tuple]) -> tuple[Optional[str], list[int]]:
    """认同一次形状:(怎么认的 'ref' / 'overlap' / None, 同一次形状的 hit 下标,升序)。按 ref 认;认不出、或切的
    就是基准 node 时,再加上这个 node 绑的事件与用户那段共用 K 线的 hit(模块说明第 2 条)。"""
    node, ref = cut["node"], cut.get("ref")
    by_ref = ({i for i, h in enumerate(buys.hits) if any(_overlaps(sp, ref) for sp in h.spans)}
              if ref and buys.reference is not None else set())
    by_user = set()
    if user is not None and (not by_ref or node == buys.reference):
        by_user = {i for i, h in enumerate(buys.hits) if any(_overlaps(sp, user) for sp in h.nodes.get(node, ()))}
    hits = sorted(by_ref | by_user)
    return ("ref" if by_ref else "overlap" if hits else None), hits


def _groups(cut: Mapping, buys: "AppBuys", hits: list[int], user: Optional[tuple]) -> list[dict]:
    """这个 node 在这次形状里的事件组 [{spans, hits}]:各 hit 绑的(相同的并成一组,按第一次出现的先后),再加和用户
    那段共用 K 线的候选(不在任何 hit 里的事件,一个一组,hits 为空)。"""
    node = cut["node"]
    bound: dict = {}
    for i in hits:
        g = buys.hits[i].nodes.get(node, ())
        if g:
            bound.setdefault(tuple(g), []).append(i)
    out = [{"spans": [list(sp) for sp in g], "hits": ids} for g, ids in bound.items()]
    if user is not None:
        used = {sp for h in buys.hits for sp in h.nodes.get(node, ())}
        out += [{"spans": [list(sp)], "hits": []} for sp in buys.node_spans.get(node, ())
                if sp not in used and _overlaps(sp, user)]
    return out


def _ends(cut: Mapping, comparable: list[dict], index: Mapping[str, int]) -> dict:
    """动过的每一头在各项(可比的组里的各 hit;候选各一项)里 app 是哪天、差几根、变不变。"""
    out = {}
    for key, pick in (("start", 0), ("end", 1)):
        if key not in cut:
            continue
        mine = cut[key]
        rows = []
        for g in comparable:
            day = _hull(g["spans"])[pick]
            diff = index[day] - index[mine] if day in index and mine in index else None
            rows += [{"hit": i, "day": day, "diff": diff} for i in (g["hits"] or [None])]
        out[key] = {"user": mine, "app": rows, "varied": len({r["day"] for r in rows}) > 1}
    return out


def _deny_check(cut: Mapping, buys: "AppBuys", user: tuple, out: dict) -> dict:
    """否认记录的事实与归类(模块说明第 4、5 条里否认的那几句)。"""
    node = cut["node"]
    events = [list(sp) for sp in buys.node_spans.get(node, ()) if _overlaps(sp, user)]
    exceeded = any(s < user[0] or e > user[1] for s, e in events)
    out.update(deny={"events": events, "exceeded": exceeded}, overlaps=len(events),
               inside=any(s <= user[0] and user[1] <= e for s, e in events))
    out["kind"] = (NODE_GONE if node not in buys.node_names else NOT_FOUND if not events
                   else MERGED if exceeded else OFF)
    return out


def check_cut(cut: Mapping, buys: "AppBuys") -> dict:
    """一份切法记录在这一版的事实(算法与归类见模块说明)。

    参数:cut 是重放出的切法记录(已过存储的形状校验);buys 是同一只股票上当前 app 的 AppBuys,取时 nodes=True
    (没带各 node 的事件 → ValueError,免得把「没取」当成「node 没了」)。
    返回 {id, node, span, shape, hits, groups, ends, overlaps, inside, deny, kind}:
    - span:用户那段 [start, end](不带日期的补认为 None);
    - shape:'ref' / 'overlap' / None;hits:同一次形状的 hit 下标(buys.hits 里的,即 res.hits 的先后);
    - groups:[{spans: [[start, end], …], hits: [下标, …]}],这个 node 在这次形状里的事件组(候选的 hits 为空);
    - ends:{start?: {user, app: [{hit, day, diff}], varied}, end?: …},只列动过的头;
    - overlaps、inside:用户那段和几组共用 K 线、是否整个落在一组里;
    - deny:否认记录为 {events: [[start, end], …], exceeded},其余为 None;
    - kind:CUT_KINDS 之一,不带日期又认不出形状的补认为 None。
    """
    if not buys.node_names:
        raise ValueError("核对切法记录要各 node 的事件:取 AppBuys 时用 app_buys(..., nodes=True)")
    node = cut["node"]
    span = cut_span(cut)
    user = tuple(span) if span is not None else None
    out = {"id": cut["id"], "node": node, "span": list(user) if user is not None else None, "shape": None,
           "hits": [], "groups": [], "ends": {}, "overlaps": 0, "inside": False, "deny": None, "kind": None}
    if cut.get("deny"):
        return _deny_check(cut, buys, user, out)
    shape, hits = _shape_hits(cut, buys, user)
    groups = _groups(cut, buys, hits, user)
    if shape is None and groups:
        shape = "overlap"
    comparable = [g for g in groups if g["hits"]] or groups
    ends = _ends(cut, comparable, {d: i for i, d in enumerate(buys.dates)})
    hulls = [_hull(g["spans"]) for g in groups]
    touching = [h for h in hulls if user is not None and _overlaps(h, user)]
    touching_comparable = [_hull(g["spans"]) for g in comparable
                           if user is not None and _overlaps(_hull(g["spans"]), user)]
    out.update(shape=shape, hits=hits, groups=groups, ends=ends, overlaps=len(touching),
               inside=user is not None and any(h[0] <= user[0] and user[1] <= h[1] for h in hulls))
    if node not in buys.node_names:
        out["kind"] = NODE_GONE
    elif user is None:                    # 不带日期的补认:只看这次形状里有没有这个 node
        out["kind"] = None if shape is None else FOLLOWS if groups else NOT_FOUND
    elif not groups:
        out["kind"] = NOT_FOUND
    elif any(not _overlaps(a, b) for k, a in enumerate(touching) for b in touching[k + 1:]):
        out["kind"] = SPLIT
    elif ends and all(r["day"] == e["user"] for e in ends.values() for r in e["app"]):
        out["kind"] = FOLLOWS
    elif touching_comparable and all(h[0] <= user[0] and user[1] <= h[1] and h != user
                                     for h in touching_comparable):
        out["kind"] = MERGED
    else:
        out["kind"] = OFF
    return out
