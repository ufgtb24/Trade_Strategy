"""切法记录的每版核对(`.scratch/feedback-atom-concept/spec.md` 第 6 节「切法记录的每版核对」;词条见
path2_web/GLOSSARY.md 的切法记录)。

一个纯函数 check_cut:输入一份切法记录和当前 app 在这只股票上的事件(path2_web/app_run.py 的 AppBuys,取时要
nodes=True),只报事实,不判「算不算对上」——那由会话按端点类别判。只比日期、K 线根数和 node 名,不读事件类型、
不认哪两头是同一条边界。反馈状态接口(GET /feedback/status 的 cuts)、页面上的 `≠app` 悬停与侧栏、改版报告里
「切法记录现在怎样」的数字都取自这一个函数。

怎么核(都只比日期;两段日期有交集即共用 K 线,日期都是交易日):
1. 用户那段 = store.cut_span(动过的头取用户的,没动的头取见到的段;否认取见到的段;不带日期的补认没有段)。
2. 认同一次形状:先用记录存下的这次形状的基准 event 起止(ref)——当前 app 里基准 event 与它共用 K 线的
   hit(shape = "ref");认不出(没存 ref、mapping 没声明基准 node、或没有这样的 hit)时退到「这个 node 的事件与
   用户那段共用 K 线」的 hit(shape = "overlap")。
3. 取这个 node 的事件组:同一次形状的各个 hit 里,这个 node 绑的事件(各段起止,一个 hit 一组,相同的并成一组);
   这些 hit 都没绑这个 node 时,退到候选——这个 node 不在任何 hit 里、和用户那段共用 K 线的事件,一个事件一组
   (shape 仍按第 2 步记;第 2 步什么也没认出、只有候选时记 "overlap")。
4. 报事实:
   - ends:动过的每一头(记录里带的 start、end;认可的那一头也算),在同一次形状的各个 hit 里 app 这一头是哪天
     (这个 hit 里这个 node 的事件组的外包络那一头:起点取最早、终点取最晚,同 cut_span 对见到的段的取法)、差几根;
     候选那一组也各报一项(hit 为 None)。差几根 = app 那天在窗口交易日里的下标减用户那天的下标(负数 = app 早于
     用户,正数 = app 晚于用户;容差 0 根,一律报数,不吞小差);哪一天不在窗口交易日里时为 None。varies:这一头
     在这几项里是不是不止一个日子(跟着买点日走的那一头会在各 hit 里变);
   - covers:用户那段和几组共用 K 线;within:用户那段是否整个落在某一组的外包络里;
   - deny(只有否认记录有):这一版这个 node 和否认那段共用 K 线的全部事件(不论档位、在不在 hit 里),
     beyond:其中有没有越出那段的。
5. 归类名 kind(会话在报告里翻成白话;同时成立时按下面的先后取第一个):
   - node_gone:app 现在没有这个 node 了(不在 app 的 node 名里);
   - not_found:这一次没了——没有可比的事件组(否认:没有和否认那段共用 K 线的事件);
   - split:一段被切成几段——和用户那段共用 K 线的组里,有两组彼此不共用 K 线;
   - follows:跟上——动过的每一头,在每一项里都和用户的同一天(否认没有这一档);
   - merged:被并进更大的一段——和用户那段共用 K 线的每一组都把用户那段整个盖住、又比它大(用户那段在每一组里
     都只是一部分;有一组正好等于用户那段就不算);否认:有和否认那段共用 K 线、又越出那段的事件;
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
KINDS = (FOLLOWS, OFF, SPLIT, MERGED, NOT_FOUND, NODE_GONE)


def _overlaps(a, b) -> bool:
    """两段日期 (start, end) 有没有共用的 K 线(两端都含)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def _hull(spans) -> tuple:
    return min(s for s, _ in spans), max(e for _, e in spans)


def _shape_hits(cut: Mapping, buys: "AppBuys", user: Optional[tuple]) -> tuple[Optional[str], list[int]]:
    """认同一次形状:(怎么认的 'ref' / 'overlap' / None, 同一次形状的 hit 下标)。"""
    ref = cut.get("ref")
    if ref and buys.reference is not None:
        hits = [i for i, h in enumerate(buys.hits) if any(_overlaps(sp, ref) for sp in h.spans)]
        if hits:
            return "ref", hits
    if user is not None:
        node = cut["node"]
        hits = [i for i, h in enumerate(buys.hits) if any(_overlaps(sp, user) for sp in h.nodes.get(node, ()))]
        if hits:
            return "overlap", hits
    return None, []


def _groups(cut: Mapping, buys: "AppBuys", hits: list[int], user: Optional[tuple]) -> list[dict]:
    """这个 node 在这次形状里的事件组 [{spans, hits}]:各 hit 绑的(相同的并成一组,按第一次出现的先后);都没绑时
    退到和用户那段共用 K 线的候选(不在任何 hit 里的事件,一个一组,hits 为空)。"""
    node = cut["node"]
    out: dict = {}
    for i in hits:
        g = buys.hits[i].nodes.get(node, ())
        if g:
            out.setdefault(tuple(g), []).append(i)
    if out:
        return [{"spans": [list(sp) for sp in g], "hits": ids} for g, ids in out.items()]
    if user is None:
        return []
    bound = {sp for h in buys.hits for sp in h.nodes.get(node, ())}
    return [{"spans": [list(sp)], "hits": []} for sp in buys.node_spans.get(node, ())
            if sp not in bound and _overlaps(sp, user)]


def _ends(cut: Mapping, groups: list[dict], index: Mapping[str, int]) -> dict:
    """动过的每一头在各项(各 hit;候选各一项)里 app 是哪天、差几根、变不变。"""
    out = {}
    for key, pick in (("start", 0), ("end", 1)):
        if key not in cut:
            continue
        mine = cut[key]
        rows = []
        for g in groups:
            day = _hull(g["spans"])[pick]
            diff = index[day] - index[mine] if day in index and mine in index else None
            rows += [{"hit": i, "day": day, "diff": diff} for i in (g["hits"] or [None])]
        out[key] = {"user": mine, "app": rows, "varies": len({r["day"] for r in rows}) > 1}
    return out


def check_cut(cut: Mapping, buys: "AppBuys") -> dict:
    """一份切法记录在这一版的事实(算法与归类见模块说明)。

    参数:cut 是重放出的切法记录(已过存储的形状校验);buys 是同一只股票上当前 app 的 AppBuys,取时 nodes=True
    (没带各 node 的事件 → ValueError,免得把「没取」当成「node 没了」)。
    返回 {id, node, span, shape, hits, groups, ends, covers, within, deny, kind}:
    - span:用户那段 [start, end](不带日期的补认为 None);
    - shape:'ref' / 'overlap' / None;hits:同一次形状的 hit 下标(buys.hits 里的,即 res.hits 的先后);
    - groups:[{spans: [[start, end], …], hits: [下标, …]}],这个 node 在这次形状里的事件组(候选的 hits 为空);
    - ends:{start?: {user, app: [{hit, day, diff}], varies}, end?: …},只列动过的头;
    - covers、within:用户那段和几组共用 K 线、是否整个落在一组里;
    - deny:否认记录为 {events: [[start, end], …], beyond},其余为 None;
    - kind:KINDS 之一,不带日期又认不出形状的补认为 None。
    """
    if not buys.node_names:
        raise ValueError("核对切法记录要各 node 的事件:取 AppBuys 时用 app_buys(..., nodes=True)")
    node = cut["node"]
    user = cut_span(cut)
    user = tuple(user) if user is not None else None
    index = {d: i for i, d in enumerate(buys.dates)}
    out = {"id": cut["id"], "node": node, "span": list(user) if user is not None else None, "shape": None,
           "hits": [], "groups": [], "ends": {}, "covers": 0, "within": False, "deny": None, "kind": None}
    if cut.get("deny"):
        events = [list(sp) for sp in buys.node_spans.get(node, ()) if _overlaps(sp, user)]
        beyond = any(s < user[0] or e > user[1] for s, e in events)
        out.update(deny={"events": events, "beyond": beyond}, covers=len(events),
                   within=any(s <= user[0] and user[1] <= e for s, e in events))
        out["kind"] = (NODE_GONE if node not in buys.node_names else NOT_FOUND if not events
                       else MERGED if beyond else OFF)
        return out
    shape, hits = _shape_hits(cut, buys, user)
    groups = _groups(cut, buys, hits, user)
    if shape is None and groups:
        shape = "overlap"
    hulls = [_hull(g["spans"]) for g in groups]
    touching = [h for h in hulls if user is not None and _overlaps(h, user)]
    ends = _ends(cut, groups, index)
    out.update(shape=shape, hits=hits, groups=groups, ends=ends, covers=len(touching),
               within=any(h[0] <= user[0] and user[1] <= h[1] for h in hulls) if user is not None else False)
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
    elif touching and all(h[0] <= user[0] and user[1] <= h[1] and h != user for h in touching):
        out["kind"] = MERGED
    else:
        out["kind"] = OFF
    return out
