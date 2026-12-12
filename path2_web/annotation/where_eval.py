"""按谓词自带的规则描述逐层求一条 where 的值(走势无关)。

谓词由 path2/dag/where.py 的组合子造出时带着 meta(attr / child / children / and / or / not 几种,递归);本模块照
meta 把一条 where 在一个事件上展开成叶子,每片给出字段、规则、实测值,以及整条没过时是不是这一片拖的后腿。
不认任何具体 app、node、字段名;裸 lambda 写的条件没有 meta,只给得出过没过。

用处:annotation-round 的看图工具 look.py 列表格(leaves:带组合子前缀,给会话读);改版报告与摘要的「还没评的日子」
算条件两格(path2_web/annotation/day_cells.py,plain_leaves:不带前缀,写成用户读得懂的要求)。两处是同一套读法,
所以放在这里、skill 脚本引用它(报告模块不反过来引 skill 脚本)。
"""
from __future__ import annotations

import numpy as np


def fmt(v) -> str:
    """实测值、门槛、价格的显示:浮点取 4 位有效数字、不用科学计数法(小数按位写;整数部分超过 4 位的取整,不截掉
    整数位),布尔写 true / false,其余原样。"""
    if v is None:
        return "None"
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v)).lower()
    if isinstance(v, (float, np.floating)):
        if not np.isfinite(v):
            return str(float(v))
        if abs(v) >= 1e4:
            return f"{v:.0f}"
        return np.format_float_positional(float(v), precision=4, unique=False, fractional=False, trim="-")
    return str(v)


def truth(meta, ev):
    """一片规则(谓词的 meta)在事件 ev 上成不成立;有给不出的片(裸 lambda、自定义聚合)又定不下来时 None。"""
    from path2.dag import where as W

    kind = (meta or {}).get("kind")
    if kind == "attr":
        return bool(W.attr(meta["field"], meta["op"], meta["threshold"])(ev))
    if kind == "child":
        return None if meta.get("inner") is None else truth(meta["inner"], ev.child(meta["key"]))
    if kind in ("and", "or", "not"):
        ts = [truth(sub, ev) for sub in meta.get("children", ())]
        if kind == "not":
            return None if ts[0] is None else not ts[0]
        decisive = False if kind == "and" else True      # and 见假即假,or 见真即真
        if decisive in ts:
            return decisive
        return None if None in ts else (not decisive)
    return None


def group_word(kind: str, sub_kinds: list, k: int) -> str:
    """组合子给第 k 个(从 1 起)子片加的标签前缀。

    「任一」的几片里有组合子时按片编号(任一1: / 任一2:),同号的叶子是同一片、要一起成立,免得两档写法
    看着像三选一;「取反」包着组合子时写明包的是「全部」还是「任一」,免得读成逐片取反。"""
    if kind == "or":
        return f"任一{k}:" if any(c in ("and", "or", "not") for c in sub_kinds) else "任一:"
    if kind == "not":
        return {"and": "取反(全部):", "or": "取反(任一):"}.get(sub_kinds[0], "取反:")
    return ""


def leaves(meta, ev, prefix: str = "", want: bool = True, blame: bool = True) -> list:
    """一条 where 的规则描述(谓词的 meta)在事件 ev 上逐层展开成叶子。

    返回 [(标签, 规则文字, 实测值文字, 拖没拖后腿)]:拖后腿(False)= 整条因为这一片没过,格子打 ✗;
    None = 这一片没有规则描述(裸 lambda、成员序列上的自定义聚合),给不出实测值。
    want 是这一片要成立(True)还是要不成立(False)才不拖后腿:取反把它翻过来。组合子整体已经合了要求时,
    下面各片都不算拖后腿(blame=False):「任一」里有一片成立就够,其余不成立的不打 ✗;取反里内层不成立
    就是过了,内层那片不打 ✗。组合子没合要求时,拖后腿的是和要求相反的那几片。"""
    kind = (meta or {}).get("kind")
    if kind == "attr":
        field, op, thr = meta["field"], meta["op"], meta["threshold"]
        t = truth(meta, ev)
        return [(prefix + field, f"{op} {fmt(thr)}", fmt(getattr(ev, field, None)), (t == want) or not blame)]
    if kind == "child":
        key = meta["key"]
        if meta.get("inner") is None:
            return [(f"{prefix}{key}.(自定义)", "自定义判断", "—", None)]
        return leaves(meta["inner"], ev.child(key), f"{prefix}{key}.", want, blame)
    if kind == "children":
        return [(f"{prefix}{meta['key']}[](自定义聚合)", "自定义判断", "—", None)]
    if kind in ("and", "or", "not"):
        subs = meta.get("children", ())
        sub_kinds = [(m or {}).get("kind") for m in subs]
        t = truth(meta, ev)
        sub_blame = blame and t is not None and t != want
        sub_want = (not want) if kind == "not" else want
        out = []
        for k, sub in enumerate(subs, 1):
            word = group_word(kind, sub_kinds, k)
            out += [(word + lab, rule, val, ok)
                    for lab, rule, val, ok in leaves(sub, ev, prefix, sub_want, sub_blame)]
        return out
    return [(f"{prefix}(自定义)", "自定义判断", "—", None)]


_FLIP = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}


def plain_leaves(meta, ev, prefix: str = "", want: bool = True, blame: bool = True, neg: bool = False,
                 in_or: bool = False) -> list:
    """给用户看的写法:一条 where 在事件 ev 上的各片,[(字段, 要求, 实测值文字, 拖没拖后腿, 和前一片怎么接)]。

    和 leaves 同一套求值(拖后腿的判法相同),只是不带组合子的前缀:要求写「要 <规则>」,在奇数层取反里的比较直接写
    反过来的比较(取反 `low_age < 1` 写「要 >= 1」;实测值缺失时两者不等价,仍写「要不满足 <规则>」);「任一」里的几片用「或」接,「全部」里的几片在「任一」里用「且」接、不在就用「，」接
    (取反把「任一」「全部」对调:不满足任一 = 每片都不满足)。第一片的接法为空。没有规则描述的片要求写「自定义判断」。"""
    kind = (meta or {}).get("kind")
    if kind == "attr":
        field, op, thr = meta["field"], meta["op"], meta["threshold"]
        t = truth(meta, ev)
        val = getattr(ev, field, None)
        if neg and op in _FLIP and val is not None:      # 取反一个比较:直接写反过来的比较(值缺失时两者不等价,不翻)
            neg, op = False, _FLIP[op]
        req = f"{'要不满足' if neg else '要'} {op} {fmt(thr)}"
        return [(prefix + field, req, fmt(val), (t == want) or not blame, "")]
    if kind == "child":
        key = meta["key"]
        if meta.get("inner") is None:
            return [(f"{prefix}{key}", "自定义判断", "—", None, "")]
        return plain_leaves(meta["inner"], ev.child(key), f"{prefix}{key}.", want, blame, neg, in_or)
    if kind == "children":
        return [(f"{prefix}{meta['key']}[]", "自定义判断", "—", None, "")]
    if kind in ("and", "or", "not"):
        subs = meta.get("children", ())
        t = truth(meta, ev)
        sub_blame = blame and t is not None and t != want
        if kind == "not":
            return plain_leaves(subs[0], ev, prefix, not want, sub_blame, not neg, in_or) if subs else []
        is_or = (kind == "or") != neg
        join = "或" if is_or else ("且" if in_or else "，")
        out = []
        for sub in subs:
            parts = plain_leaves(sub, ev, prefix, want, sub_blame, neg, in_or or is_or)
            if out and parts:
                parts = [parts[0][:4] + (join,)] + parts[1:]
            out += parts
        return out
    return [(f"{prefix}(自定义)", "自定义判断", "—", None, "")]


def plain_text(pieces) -> str:
    """plain_leaves 的各片连成一句:「字段 实测值（要 规则）」,拖后腿的那片后面带 ✗,按各片的接法连。"""
    out = ""
    for field, req, val, ok, join in pieces:
        one = f"{field}（{req}）" if req == "自定义判断" else f"{field} {val}（{req}）"
        one += "" if ok is None or ok else " ✗"
        out += ("" if not out else "，" if join == "，" else f"，{join} ") + one
    return out


def where_columns(spec, node_ids) -> list:
    """这些 node 上全部 where 的叶子列:[(node_id, clause_id, 谓词)]。"""
    by = {n.node_id: n for n in spec.nodes}
    return [(nid, cid, fn) for nid in node_ids for cid, fn in by[nid].where]


def where_cells(cols: list, events: dict) -> tuple[list, list]:
    """一行(一个 hit 或一个候选)在各 where 上的格子。events 是 {node_id: 事件}。

    返回 (表头, 格子):表头每列「node.条件名: 字段 规则」;格子是实测值,整条没过时让它没过的那几片后面带 ✗
    (取反的条件内层成立才带;「任一」的几片全不成立才带);整条没过而叶子里看不出是哪片时(自定义判断)写「✗」。"""
    head, cells = [], []
    for nid, cid, fn in cols:
        ev = events.get(nid)
        found = leaves(getattr(fn, "meta", None), ev) if ev is not None else []
        passed = bool(fn(ev)) if ev is not None else None
        for lab, rule, val, ok in found or [("(没有这个 node 的事件)", "", "—", None)]:
            head.append(f"{nid}.{cid}: {lab} {rule}".strip())
            if ok is None:
                cells.append("—" if passed is None else ("过" if passed else "✗"))
            else:
                cells.append(val if ok else f"{val} ✗")
    return head, cells
