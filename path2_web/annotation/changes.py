"""一个 pattern 的标注自上次以来改了什么(spec 6.14「会话每轮的固定动作」第 2 条)。

会话每轮开头定格(mapping 会话段的 snapshot.seen,见 path2_web/mapping.py),下一轮用
`read_annotations(cfg, as_of=seen)` 读出当时的状态,和现在的状态一起交给 pattern_changes 求差。
会话求差、后端的 GET /annotations/changes(以后页面的 `edited n`)都用这一个函数。纯计算,不读文件、不读行情。

比哪些东西
----------
- pattern 本身:定义等字段(名字是它的编号,不比);
- 全部特征的定义:特征跨 pattern 共用,没画过框的(如只在原话里点名的市场行为)也比,所以不按这个 pattern 收窄;
  逐条怎么比见 feature_definition.py 的 diff_definitions(含单条原地改字;这是发现它的唯一办法)。特征的名字、
  新增删除本身不比,一边没有这个特征就当它那一边没有定义;
- 这个 pattern 的样本:旧状态或新状态里 pattern 是它的样本——新增、删除、挪进、挪出,两边都在它下面时比各字段;
- 这些样本的成员框:旧状态里这些样本的成员 ∪ 新状态里这些样本的成员——新增、删除、各字段改动。
  只是成员关系变了(框本身没改)记在样本的 members 上,不记在框上。

- 一行一行的原话(lines;原子反馈 spec 第 5 节「上一轮以来的变化」):这个 pattern 的反馈(不论来源)与样本,新旧
  任一边带 lines 的,逐行比行首与原话(见下「行」);只有一边有、那一边带 lines 的反馈记 added / removed;
- 共享的一行「各处一起改」:行上带同一个共享标识(行一级的 issue)的几处,原话一起改了,报一项、列出改了哪几处;
- 这个 pattern 的切法记录:新增、删除、各字段改动。
没有 lines、没有切法记录的标注上不出这几种(旧写法的反馈不比)。

行
--
新旧两边各自的行(heads.record_lines:旧写法的 note 按换行拆成没有行首的行)按原话对齐:原话相同的一行对上;
一段连着改的几行里,保持先后、挑去掉标记后的字相似度不低于 LINE_SIMILAR 的配成对(总相似度最大),配不上的是增删。
对上的两行再比:
- 原话:去掉标记后的字变了报 text(只把一段已有的字标成原子、字没变时不报);原子按字比,少了的 atom_removed、多了的
  atom_added(原子改了字就是另一个原子:一删一加);
- 行首挂的 node:按 node 名对(同一行挂了两个同名 node 的按第几个对),少了 node_removed、多了 node_added;两边都在时
  见到的段 seen、对应的基准 event 起止 ref、见到的段从哪来 seen_from 各比一样(ver 每次拨都刷新、show 只管显示,
  都不比);拨过的头、认可、否认、补认存在切法记录里,由切法记录那几项报;
- 现象时段:stretch_added / stretch_removed / stretch(改了);新的现象时段正好等于旧状态里这一行挂的某个 node 对着的
  那份切法记录(同一只股票、同一个 app,heads.block_hits_cut)的用户那段、而那份记录到新状态已删掉或改了段的,报
  to_stretch(转成现象时段,带 node 与 cut 编号),不再报
  stretch_added——那份记录的删改照旧在切法记录那几项里报,删掉的那一项带 to_stretch 指回这一行;
- 共享标识 issue、挑来的出处 from 改了各报一项。
新增、删掉的行报 line_added / line_removed。

每条变化 {kind, id, change, …}:
- kind:pattern / feature / sample / box / feedback / issue / annotated_cut;id:pattern 名或特征、样本、框、反馈、
  切法记录编号,issue 那一种是共享标识;
- change:added(旧状态没有)/ removed(新状态没有)/ moved_in、moved_out(样本挪进、挪出这个 pattern,
  不再另报字段)/ 其余是改了的字段名,一个字段一条(样本如 judgment、members、note;框如 start、end、feature、
  attrs;pattern 如 definition、flags;切法记录如 start、end、deny、add、seen、ref、note、sample_date,不比 app_ver)。样本的
  members_edited 随 members 一起变,不单列;样本的 lines 不当一个字段报,改报逐行的几项。
- 特征的几条另带 part、old、new,change 取 diff_definitions 的那几种(definition 一条总在最前,带改前改后全文)。
- 行的几项(kind 是 feedback 或 sample)带 line(新状态里的行号,从 1 起;删掉的行是旧状态里的行号),行号新旧不同
  时另带 was(旧行号);change 取 line_added、line_removed、text、atom_added、atom_removed、node_added、node_removed、
  seen、ref、seen_from、stretch_added、stretch_removed、stretch、to_stretch、issue、from;按需带 node、old、new、cut。
- 反馈只有一边、那一边带 lines 的:change 为 added / removed。
- 共享的一行:kind issue、change all,places 是原话改过的那几处反馈编号。
- 切法记录:added / removed 带 node 与 form(cut 拨过或认可的 / deny 否认 / add 补认),删掉的可带 to_stretch
  (["<反馈编号>/<行号>"]);字段改动带 old、new,start、end 两项另带 agree(新值等于见到的段这一头:True;不等:
  False;见到的段各段这一头不同、新值又是其中之一,分不开是认可还是拨过:None)。
按 pattern、特征、样本、框、反馈、共享的一行、切法记录的次序排;特征按编号、同一特征照 diff_definitions 的次序;
其余同类按编号,同一个对象里先是字段改动(按 change 排),再是逐行的几项(按行的先后)。
"""
from __future__ import annotations

import difflib
from collections import Counter
from typing import Mapping, Optional

from path2_web.annotation import heads
from path2_web.annotation.feature_definition import diff_definitions
from path2_web.annotation.store import cut_span

_KIND_ORDER = {"pattern": 0, "sample": 1, "box": 2, "feedback": 3, "issue": 4, "annotated_cut": 5}
_SKIP = {
    "pattern": {"name"},
    "sample": {"id", "pattern", "members_edited", "lines"},
    "box": {"id"},
    "annotated_cut": {"id", "pattern", "symbol", "app_ver"},
}
_BLOCK_FIELDS = ("seen", "ref", "seen_from")   # 行首挂的 node 比哪几样(模块说明「行」)
LINE_SIMILAR = 0.5   # 一段连着改的行里,原话相似度不低于它的才算同一行改了字(会话默认,待验证;不到的算一删一加)


def _by_id(state: Mapping, key: str) -> dict:
    """状态里全部样本或框,按编号:{id: 对象(带上所在股票 symbol)}。"""
    return {o["id"]: {**o, "symbol": c["symbol"]} for c in state.get("charts", []) for o in c.get(key, [])}


def _field_changes(kind: str, oid: str, old: Mapping, new: Mapping) -> list[dict]:
    """同一对象新旧两份值里改了的字段,一个字段一条(缺的键当 None)。"""
    keys = sorted((set(old) | set(new)) - _SKIP[kind])
    return [{"kind": kind, "id": oid, "change": k} for k in keys if old.get(k) != new.get(k)]


def _added_removed(kind: str, oid: str, old: Optional[Mapping], new: Optional[Mapping]) -> list[dict]:
    """旧有新无 → removed;旧无新有 → added;两边都在 → 各字段改动;两边都没有 → 无。"""
    if old is None and new is None:
        return []
    if old is None:
        return [{"kind": kind, "id": oid, "change": "added"}]
    if new is None:
        return [{"kind": kind, "id": oid, "change": "removed"}]
    return _field_changes(kind, oid, old, new)


def _line_key(line: Mapping) -> tuple:
    """对齐用的一行原话(字串与标记分开:原子标成 ('atom', 字),行里的退出标成 ('exit', 字, was))。"""
    return tuple(e if isinstance(e, str) else ("atom", e["atom"]) if "atom" in e else ("exit", e["exit"], e.get("was"))
                 for e in line.get("body") or ())


def _similar(a: Mapping, b: Mapping) -> float:
    """两行原话(去掉标记后的字)有多像:difflib 的相似度,0～1。"""
    return difflib.SequenceMatcher(a=heads.line_text(a), b=heads.line_text(b), autojunk=False).ratio()


def _pair_block(old: list, new: list, i1: int, i2: int, j1: int, j2: int) -> list[tuple[Optional[int], Optional[int]]]:
    """一段连着改的行里怎么一对一:保持先后,挑相似度不低于 LINE_SIMILAR 的配成对、总相似度最大(动态规划);
    配不上的是增删。"""
    n, m = i2 - i1, j2 - j1
    sim = [[_similar(old[i1 + a], new[j1 + b]) for b in range(m)] for a in range(n)]
    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    for a in range(n - 1, -1, -1):
        for b in range(m - 1, -1, -1):
            pair = sim[a][b] + best[a + 1][b + 1] if sim[a][b] >= LINE_SIMILAR else -1.0
            best[a][b] = max(pair, best[a + 1][b], best[a][b + 1])
    out, a, b = [], 0, 0
    while a < n and b < m:
        if sim[a][b] >= LINE_SIMILAR and best[a][b] == sim[a][b] + best[a + 1][b + 1]:
            out.append((i1 + a, j1 + b))
            a, b = a + 1, b + 1
        elif best[a][b] == best[a + 1][b]:
            out.append((i1 + a, None))
            a += 1
        else:
            out.append((None, j1 + b))
            b += 1
    return out + [(i1 + k, None) for k in range(a, n)] + [(None, j1 + k) for k in range(b, m)]


def _align(old: list, new: list) -> list[tuple[Optional[int], Optional[int]]]:
    """新旧两边的行按原话对齐:[(旧下标或 None, 新下标或 None)](模块说明「行」)。"""
    sm = difflib.SequenceMatcher(a=[_line_key(x) for x in old], b=[_line_key(x) for x in new], autojunk=False)
    pairs: list = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            pairs += list(zip(range(i1, i2), range(j1, j2)))
        else:
            pairs += _pair_block(old, new, i1, i2, j1, j2)
    return pairs


def _blocks(line: Mapping) -> dict:
    """一行行首挂的 node,按 (node 名, 同名的第几个) 为键。"""
    out, seen = {}, Counter()
    for b in line.get("nodes") or ():
        out[(b["node"], seen[b["node"]])] = b
        seen[b["node"]] += 1
    return out


def _to_stretch(rec: Mapping, line_old: Mapping, line_new: Mapping, cuts_old: Mapping,
                cuts_new: Mapping) -> Optional[Mapping]:
    """这一行新的现象时段是不是由切法转来的(模块说明「行」):正好等于旧状态里这一行挂的某个 node 对着的那份切法记录
    (rec 所在的股票、rec 的 app)的用户那段、而那份记录到新状态已删掉或改了段。是的话返回那份旧记录,否则 None。"""
    st = line_new.get("stretch") or {}
    if "end" not in st:
        return None
    for cid, c in cuts_old.items():
        if c["symbol"] != rec["symbol"] or ("app_id" in rec and c["app_id"] != rec["app_id"]):
            continue
        hung = any(heads.block_hits_cut(b, c, heads.record_day(rec)) for b in line_old.get("nodes") or ())
        if hung and cut_span(c) == (st["start"], st["end"]):
            now = cuts_new.get(cid)
            if now is None or cut_span(now) != cut_span(c):
                return c
    return None


def _pair_items(kind: str, rec: Mapping, i: int, j: int, old: Mapping, new: Mapping,
                cuts_old: Mapping, cuts_new: Mapping) -> list[dict]:
    """记录 rec 里对上的两行(旧第 i+1 行、新第 j+1 行)之间的变化(模块说明「行」)。"""
    at = {"kind": kind, "id": rec["id"], "line": j + 1, **({"was": i + 1} if i != j else {})}
    out = []
    if heads.line_text(old) != heads.line_text(new):
        out.append({**at, "change": "text", "old": heads.line_text(old), "new": heads.line_text(new)})
    a_old, a_new = Counter(heads.line_atoms(old)), Counter(heads.line_atoms(new))
    out += [{**at, "change": "atom_removed", "old": a} for a in (a_old - a_new).elements()]
    out += [{**at, "change": "atom_added", "new": a} for a in (a_new - a_old).elements()]
    b_old, b_new = _blocks(old), _blocks(new)
    out += [{**at, "change": "node_removed", "node": k[0]} for k in b_old if k not in b_new]
    out += [{**at, "change": "node_added", "node": k[0]} for k in b_new if k not in b_old]
    for k in (k for k in b_new if k in b_old):
        out += [{**at, "change": f, "node": k[0], "old": b_old[k].get(f), "new": b_new[k].get(f)}
                for f in _BLOCK_FIELDS if b_old[k].get(f) != b_new[k].get(f)]
    st_old, st_new = old.get("stretch"), new.get("stretch")
    if st_old != st_new:
        moved = _to_stretch(rec, old, new, cuts_old, cuts_new) if st_new else None
        if moved is not None:
            out.append({**at, "change": "to_stretch", "node": moved["node"], "cut": moved["id"], "new": st_new})
        else:
            change = "stretch_added" if st_old is None else "stretch_removed" if st_new is None else "stretch"
            out.append({**at, "change": change, "old": st_old, "new": st_new})
    for f in ("issue", "from"):
        if old.get(f) != new.get(f):
            out.append({**at, "change": f, "old": old.get(f), "new": new.get(f)})
    return out


def _line_items(kind: str, rid: str, old: Mapping, new: Mapping, cuts_old: Mapping, cuts_new: Mapping) -> list[dict]:
    """同一条记录新旧两份值之间逐行的变化(两边都在,至少一边带 lines)。"""
    lo, ln = heads.record_lines(old), heads.record_lines(new)
    out = []
    for i, j in _align(lo, ln):
        if j is None:
            out.append({"kind": kind, "id": rid, "line": i + 1, "change": "line_removed", "old": heads.line_text(lo[i])})
        elif i is None:
            out.append({"kind": kind, "id": rid, "line": j + 1, "change": "line_added", "new": heads.line_text(ln[j])})
        else:
            out += _pair_items(kind, {**new, "id": rid}, i, j, lo[i], ln[j], cuts_old, cuts_new)
    return out


def _end_agree(cut: Mapping, key: str) -> Optional[bool]:
    """切法记录 start / end 的值是不是等于见到的段这一头(见模块说明末尾 agree)。"""
    ends = heads.seen_ends(cut, key)
    if cut.get(key) is None or not ends:
        return False
    if len(ends) == 1:
        return cut[key] in ends
    return None if cut[key] in ends else False


def _cut_items(cuts_old: Mapping, cuts_new: Mapping, moved: Mapping) -> list[dict]:
    """切法记录的增删改(模块说明「每条变化」末两条);moved 是 {切法记录编号: ["<反馈编号>/<行号>"]}(转成现象时段的)。"""
    out = []
    for cid in sorted(cuts_old.keys() | cuts_new.keys()):
        old, new = cuts_old.get(cid), cuts_new.get(cid)
        if old is None or new is None:
            c = new if old is None else old
            item = {"kind": "annotated_cut", "id": cid, "change": "added" if old is None else "removed",
                    "node": c["node"], "form": heads.cut_form(c)}
            if new is None and cid in moved:
                item["to_stretch"] = moved[cid]
            out.append(item)
            continue
        for k in sorted((set(old) | set(new)) - _SKIP["annotated_cut"]):
            if old.get(k) != new.get(k):
                item = {"kind": "annotated_cut", "id": cid, "change": k, "old": old.get(k), "new": new.get(k)}
                if k in ("start", "end"):
                    item["agree"] = _end_agree(new, k)
                out.append(item)
    return out


def _by_symbol_ids(state: Mapping, key: str, pattern: str) -> dict:
    """状态里这个 pattern 的某种记录(feedback / annotated_cuts),按编号,带上所在股票 symbol。"""
    return {o["id"]: {**o, "symbol": c["symbol"]} for c in state.get("charts", []) for o in c.get(key, [])
            if o["pattern"] == pattern}


def _shared_items(f_old: Mapping, f_new: Mapping) -> list[dict]:
    """共享的一行「各处一起改」:新状态里带同一个行一级 issue 的有两处以上、其中原话比旧状态里同一个 issue 那一行
    改过的,报一项,places 是改过的那几处(模块说明)。"""
    places: dict = {}
    for fid, fb in f_new.items():
        for line in fb.get("lines") or ():
            if line.get("issue"):
                places.setdefault(line["issue"], []).append((fid, line))
    out = []
    for iid in sorted(places):
        if len({fid for fid, _ in places[iid]}) < 2:
            continue
        changed = []
        for fid, line in places[iid]:
            was = next((x for x in (f_old.get(fid) or {}).get("lines") or () if x.get("issue") == iid), None)
            if was is not None and _line_key(was) != _line_key(line):
                changed.append(fid)
        if changed:
            out.append({"kind": "issue", "id": iid, "change": "all", "places": sorted(set(changed))})
    return out


def lines_changes(old_state: Mapping, new_state: Mapping, pattern: str) -> list[dict]:
    """这个 pattern 的反馈、样本逐行的变化,共享的一行「各处一起改」,切法记录的增删改(模块说明;次序在
    pattern_changes 里统一排)。"""
    cuts_old = _by_symbol_ids(old_state, "annotated_cuts", pattern)
    cuts_new = _by_symbol_ids(new_state, "annotated_cuts", pattern)
    out: list[dict] = []
    f_old, f_new = _by_symbol_ids(old_state, "feedback", pattern), _by_symbol_ids(new_state, "feedback", pattern)
    for fid in sorted(f_old.keys() | f_new.keys()):
        old, new = f_old.get(fid), f_new.get(fid)
        if old is not None and new is not None:
            if old.get("lines") or new.get("lines"):
                out += _line_items("feedback", fid, old, new, cuts_old, cuts_new)
        elif (old or new).get("lines"):
            out.append({"kind": "feedback", "id": fid, "change": "added" if old is None else "removed"})
    s_old = {i: s for i, s in _by_id(old_state, "samples").items() if s["pattern"] == pattern}
    s_new = {i: s for i, s in _by_id(new_state, "samples").items() if s["pattern"] == pattern}
    for sid in sorted(s_old.keys() & s_new.keys()):
        if s_old[sid].get("lines") or s_new[sid].get("lines"):
            out += _line_items("sample", sid, s_old[sid], s_new[sid], cuts_old, cuts_new)
    out += _shared_items(f_old, f_new)
    moved: dict = {}
    for c in out:
        if c["change"] == "to_stretch":
            moved.setdefault(c["cut"], []).append(f"{c['id']}/{c['line']}")
    return out + _cut_items(cuts_old, cuts_new, moved)


def feature_changes(old_state: Mapping, new_state: Mapping) -> list[dict]:
    """全部特征的定义在两份重放状态之间的变化:[{kind: feature, id, change, part, old, new}](见模块说明)。"""
    f_old = {f["id"]: f.get("definition") for f in old_state.get("features", [])}
    f_new = {f["id"]: f.get("definition") for f in new_state.get("features", [])}
    return [{"kind": "feature", "id": fid, **c}
            for fid in sorted(f_old.keys() | f_new.keys())
            for c in diff_definitions(f_old.get(fid), f_new.get(fid))]


def pattern_changes(old_state: Mapping, new_state: Mapping, pattern: str) -> list[dict]:
    """pattern 在两份重放状态之间的变化:[{kind, id, change}](取值见模块说明)。

    参数:old_state、new_state 是 read_annotations(...)["state"](旧的通常带 as_of 读出);pattern 是标注里的
    pattern 名。只认这个 pattern 的样本、它们的成员框、pattern 本身和全部特征的定义,别的 pattern、别的框不管。
    """
    out: list[dict] = []
    pats_old = {p["name"]: p for p in old_state.get("patterns", [])}
    pats_new = {p["name"]: p for p in new_state.get("patterns", [])}
    out += _added_removed("pattern", pattern, pats_old.get(pattern), pats_new.get(pattern))

    s_old, s_new = _by_id(old_state, "samples"), _by_id(new_state, "samples")
    mine_old = {i: s for i, s in s_old.items() if s["pattern"] == pattern}
    mine_new = {i: s for i, s in s_new.items() if s["pattern"] == pattern}
    for sid in mine_old.keys() | mine_new.keys():
        old, new = mine_old.get(sid), mine_new.get(sid)
        if old is not None and new is not None:
            out += _field_changes("sample", sid, old, new)
        elif old is None:   # 现在在这个 pattern 下:原来没有这个样本是新增,原来在别处是挪进
            out.append({"kind": "sample", "id": sid, "change": "moved_in" if sid in s_old else "added"})
        else:
            out.append({"kind": "sample", "id": sid, "change": "moved_out" if sid in s_new else "removed"})

    b_old, b_new = _by_id(old_state, "boxes"), _by_id(new_state, "boxes")
    box_ids = {b for s in mine_old.values() for b in s["members"]} | \
              {b for s in mine_new.values() for b in s["members"]}
    for bid in box_ids:
        out += _added_removed("box", bid, b_old.get(bid), b_new.get(bid))

    # 字段改动按 change 名排、逐行的几项保留行的先后,同一个对象里字段改动在前;特征的几条保留 diff_definitions 的
    # 次序(不按 change 名排),插在 pattern 与样本之间
    keyed = [((_KIND_ORDER[c["kind"]], c["id"], 0, c["change"], 0), c) for c in out]
    keyed += [((_KIND_ORDER[c["kind"]], c["id"], 1, "", k), c) for k, c in enumerate(lines_changes(old_state, new_state, pattern))]
    out = [c for _, c in sorted(keyed, key=lambda kc: kc[0])]
    head = [c for c in out if c["kind"] == "pattern"]
    return head + feature_changes(old_state, new_state) + out[len(head):]
