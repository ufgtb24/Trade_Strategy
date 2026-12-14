"""一个 pattern 的标注自上次以来改了什么(spec 6.14「会话每轮的固定动作」第 2 条)。

会话每轮开头定格(mapping 会话段的 snapshot.seen,见 path2_web/mapping.py),下一轮用
`read_annotations(cfg, as_of=seen)` 读出当时的状态,和现在的状态一起交给 pattern_changes 求差。
会话求差、后端的 GET /annotations/changes(以后页面的 `edited n`)都用这一个函数。纯计算,不读文件、不读行情。

比哪些东西
----------
- pattern 本身:定义等字段(名字是它的编号,不比;带引用的各行 definition_lines 不当一个字段报,改报 pattern 定义
  里引用与退出的增删,见下「退出、自动匹配开关、pattern 定义里的引用」);
- 全部特征:特征跨 pattern 共用,没被这个 pattern 用到的(如只在原话里引用的市场行为)也比,所以不按这个 pattern
  收窄。比新建、删除、改名(见下「改名」)、自动匹配开关、定义,以及定义上文字之外的退出;定义逐条怎么比见
  feature_definition.py 的 diff_definitions(含单条原地改字;这是发现它的唯一办法),一边没有这个特征就当它那一边
  没有定义;
- 这个 pattern 的样本:旧状态或新状态里 pattern 是它的样本——新增、删除、挪进、挪出,两边都在它下面时比各字段;
- 这些样本的成员框:旧状态里这些样本的成员 ∪ 新状态里这些样本的成员——新增、删除、各字段改动。
  只是成员关系变了(框本身没改)记在样本的 members 上,不记在框上。

- 一行一行的原话(lines;原子反馈 spec 第 5 节「上一轮以来的变化」):这个 pattern 的反馈(不论来源)与样本,新旧
  任一边带 lines 的,逐行比行首与原话(见下「行」);只有一边有、那一边带 lines 的反馈记 added / removed;
- 共享的一行「各处一起改」:行上带同一个共享标识(行一级的 issue)的几处,原话一起改了,报一项、列出改了哪几处;
- 这个 pattern 的切法记录:新增、删除、各字段改动。
没有 lines、没有切法记录的标注上不出这几种(旧写法的反馈不比,只比它文字之外的退出)。

改名
----
改特征名时页面同一批把能改的主动引用(反馈、样本原话与 pattern 定义里的原子)一起换成新名。先把这次换字换进旧状态
(renamed_old)再比,所以这些原话不逐条报成改过,只在那个特征的 name 一项里写换了几处(places,按这个 pattern 的
反馈原话、样本原话、pattern 定义分开数)。逐处配对:同一条记录新旧两边的原话按元素排成一串,旧的一边写着旧名的
原子按新名比,对上新状态里同一处写着新名的原子(或改名之后又退出的、写着新名的退出)才算这次改名换的;改名之前
先退出了的(新状态里那一处是写着旧名的退出)、盲看标记里改不了的(新状态里照旧写着旧名)、改名之后在同一条记录里
另标的同样的字,都对不上,不换也不数。改名时页面还能先把没标、写着旧名的字标上一起换(「先把能标的标上」):逐处
配对之后,一行和新状态里同一行(按行号)还对不上时,再试一次「这一行里写着旧名的普通字都标上、写着旧名的主动引用都
换成新名」,换出来和新状态那一行的原话一字不差,就整行算这次改名换的(连同标上的那几处一起数);差一点都不算,照常报
(页面只标眼下自动匹配上的,旧名套在更长的特征名里的不标;这里不认长名字,这样的行对不上,照常报成原话改过)。
合并(改成已有的名字)不在此列:被并的特征记一项删除,原话改字照常逐条报。

退出、自动匹配开关、pattern 定义里的引用
------------------------------------------
- 行里的退出(原话元素 {exit: 字, prior?}):对上的两行之间按 (字, prior) 比,多了 exit_added、少了 exit_removed,
  prior 为 "atom" 的带上它。一个原子退出(原子少了、同样的字多了一处 prior atom 的退出)只报一项 exit_added,
  恢复成原子只报一项 exit_removed,不再另报原子增删;
- 文字之外的退出(反馈、样本的 note_exits,特征的 definition_exits):按 (那一行、line_nth、字、nth) 比,报
  exit_added / exit_removed,带 in_line(那一行的字);
- 特征上的自动匹配开关:auto_match,old、new 是开没开(True / False);
- pattern 定义里的引用:整段定义比原子与行里的退出(不分行;文字本身改了另由 definition 报),报 atom_added /
  atom_removed / exit_added / exit_removed,同上合并主动引用退出与恢复。

行
--
新旧两边各自的行(heads.record_lines:旧写法的 note 按换行拆成没有行首的行)按原话对齐:原话相同的一行对上;
一段连着改的几行里,保持先后、挑去掉标记后的字相似度不低于 LINE_SIMILAR 的配成对(总相似度最大),配不上的是增删。
对上的两行再比:
- 原话:去掉标记后的字变了报 text(只把一段已有的字标成原子、字没变时不报);原子按字比,少了的 atom_removed、多了的
  atom_added(原子改了字就是另一个原子:一删一加;改名换的字已先换进旧状态,不在此列);行里的退出见上;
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
- 特征的几条:added / removed 带 name(新建、删掉时的名字);name 带 old、new 与 places({反馈 feedback / 样本 sample /
  pattern 定义 pattern_definition: 这个 pattern 里换了几处主动引用},没换的种类不出现);auto_match 带 old、new;
  定义逐条的几条带 part、old、new,change 取 diff_definitions 的那几种(definition 一条在这几条最前,带改前改后
  全文);文字之外的退出见上。同一个特征按 新建或删除、改名、自动匹配开关、定义、退出 的次序。
- pattern 的几条另有 atom_added / atom_removed / exit_added / exit_removed(定义里的引用与退出,带 old 或 new 与
  可能的 prior);反馈、样本另有文字之外的退出 exit_added / exit_removed(不带 line)。
- 行的几项(kind 是 feedback 或 sample)带 line(新状态里的行号,从 1 起;删掉的行是旧状态里的行号),行号新旧不同
  时另带 was(旧行号);change 取 line_added、line_removed、text、atom_added、atom_removed、node_added、node_removed、
  seen、ref、seen_from、stretch_added、stretch_removed、stretch、to_stretch、issue、from;按需带 node、old、new、cut。
- 反馈只有一边、那一边带 lines 的:change 为 added / removed。
- 共享的一行:kind issue、change all,places 是原话改过的那几处反馈编号。
- 切法记录:added / removed 带 node 与 form(cut 拨过或认可的 / deny 否认 / add 补认),删掉的可带 to_stretch
  (["<反馈编号>/<行号>"]);字段改动带 old、new,start、end 两项另带 agree(新值等于见到的段这一头:True;不等:
  False;见到的段各段这一头不同、新值又是其中之一,分不开是认可还是拨过:None)。
按 pattern、特征、样本、框、反馈、共享的一行、切法记录的次序排;特征按编号、同一特征照 diff_definitions 的次序;
其余同类按编号,同一个对象里先是字段改动(按 change 排),再是逐行的几项(按行的先后)。会话代写的几项排在最后(见下)。

会话代写的批次
--------------
两次之间会话代写定义的那几批(他对起草题点了「好」之后写的,store 模块说明「会话代写的批次」;新状态的 drafted 里有、
旧状态里没有的,authorship.drafted_since)不算他的改动:被它们改过的这个 pattern、特征,改动按批次切段
(authorship.segments)——他的那几段照常报成上面那些项,会话代写的每一批单列一项 {kind: drafted, id: 起草题题号
(标记出现之前认出的旧批次没有题号,用批次名), change: definition, batch: 批次名, target: pattern / feature,
of: pattern 名或特征编号, items: [这一批的改动,形状同上面的项]}。所以同一个特征他先改了一处、会话又代写了一处,
他改的那处照报、会话写的那处只在 drafted 里;别的 pattern 的定义不管。旧状态带 as_of 读出时,它的 drafted 只到
那次定格为止,差出来的就是这两次之间的。
"""
from __future__ import annotations

import difflib
from collections import Counter
from typing import Mapping, Optional

from path2_web.annotation import heads
from path2_web.annotation.authorship import DRAFTED, by_object, drafted_since, segments
from path2_web.annotation.feature_definition import diff_definitions
from path2_web.annotation.store import auto_match, cut_span, definition_lines, lines_note

_KIND_ORDER = {"pattern": 0, "sample": 1, "box": 2, "feedback": 3, "issue": 4, "annotated_cut": 5}
_SKIP = {
    "pattern": {"name", "definition_lines"},
    "sample": {"id", "pattern", "members_edited", "lines", "note_exits"},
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
    """对齐用的一行原话:字串照抄,标记(原子、行里的退出)写成排好键的元组,如 (('atom', 字),)。"""
    return tuple(e if isinstance(e, str) else tuple(sorted(e.items())) for e in line.get("body") or ())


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


def _mark_counts(lines) -> tuple[Counter, Counter]:
    """几行原话里的原子与行里的退出:(原子的字 → 几个, (退出的字, prior) → 几个);prior 是 "atom"(原来是原子)或
    None(原来是自动匹配)。"""
    atoms, exits = Counter(), Counter()
    for line in lines:
        for e in line.get("body") or ():
            if isinstance(e, dict) and "atom" in e:
                atoms[e["atom"]] += 1
            elif isinstance(e, dict) and "exit" in e:
                exits[(e["exit"], e.get("prior"))] += 1
    return atoms, exits


def _mark_items(at: Mapping, old: tuple, new: tuple) -> list[dict]:
    """原子与行里的退出的增删(模块说明「行」与「退出、自动匹配开关」):at 是每条都带的键;old、new 是 _mark_counts 的
    结果。一个原子少了、同样的字多了一处原来是原子的退出,只报一项 exit_added(prior atom,主动引用退出);反过来
    只报一项 exit_removed(prior atom,恢复成主动引用)。"""
    (a_old, x_old), (a_new, x_new) = old, new
    a_gone, a_came = a_old - a_new, a_new - a_old
    x_came, x_gone = list((x_new - x_old).elements()), list((x_old - x_new).elements())
    for word, prior in x_came:
        if prior == "atom" and a_gone[word] > 0:
            a_gone[word] -= 1
    for word, prior in x_gone:
        if prior == "atom" and a_came[word] > 0:
            a_came[word] -= 1
    out = [{**at, "change": "atom_removed", "old": a} for a in (+a_gone).elements()]
    out += [{**at, "change": "atom_added", "new": a} for a in (+a_came).elements()]
    out += [{**at, "change": "exit_added", "new": w, **({"prior": p} if p else {})} for w, p in x_came]
    out += [{**at, "change": "exit_removed", "old": w, **({"prior": p} if p else {})} for w, p in x_gone]
    return out


def _outside_exit_items(kind: str, oid: str, old: Optional[list], new: Optional[list]) -> list[dict]:
    """文字之外的退出清单(note_exits、definition_exits)的增删:每项按 (那一行、它在一字不差的几行里第几、退出的字、
    第几次出现) 对;多了的 exit_added、少了的 exit_removed,带 in_line(那一行的字)。"""
    def keyed(xs):
        return {(e["line"], e["line_nth"], e["text"], e["nth"]): e for e in xs or ()}
    o, n = keyed(old), keyed(new)
    out = [{"kind": kind, "id": oid, "change": "exit_added", "new": n[k]["text"], "in_line": n[k]["line"]}
           for k in sorted(n.keys() - o.keys())]
    return out + [{"kind": kind, "id": oid, "change": "exit_removed", "old": o[k]["text"], "in_line": o[k]["line"]}
                  for k in sorted(o.keys() - n.keys())]


def _pair_items(kind: str, rec: Mapping, i: int, j: int, old: Mapping, new: Mapping,
                cuts_old: Mapping, cuts_new: Mapping) -> list[dict]:
    """记录 rec 里对上的两行(旧第 i+1 行、新第 j+1 行)之间的变化(模块说明「行」)。"""
    at = {"kind": kind, "id": rec["id"], "line": j + 1, **({"was": i + 1} if i != j else {})}
    out = []
    if heads.line_text(old) != heads.line_text(new):
        out.append({**at, "change": "text", "old": heads.line_text(old), "new": heads.line_text(new)})
    out += _mark_items(at, _mark_counts([old]), _mark_counts([new]))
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
            out += _outside_exit_items("feedback", fid, old.get("note_exits"), new.get("note_exits"))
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


def feature_changes(old_state: Mapping, new_state: Mapping, renamed: Optional[Mapping] = None) -> list[dict]:
    """全部特征在两份重放状态之间的变化(见模块说明「比哪些东西」「每条变化」):每个特征依次是新建或删除、改名、
    自动匹配开关(新建时就关着的也报)、定义逐条的变化、定义上文字之外的退出。renamed 是 renamed_old 数出的
    {特征编号: {记录种类: 换了几处}},写进改名那一项的 places(不给为空)。"""
    f_old = {f["id"]: f for f in old_state.get("features", [])}
    f_new = {f["id"]: f for f in new_state.get("features", [])}
    out: list[dict] = []
    for fid in sorted(f_old.keys() | f_new.keys()):
        out += _feature_items(fid, f_old.get(fid), f_new.get(fid), renamed)
    return out


def _feature_items(fid: str, old: Optional[Mapping], new: Optional[Mapping],
                   renamed: Optional[Mapping] = None) -> list[dict]:
    """一个特征新旧两份值之间的变化(feature_changes 的一个特征;两边都没有为 [])。"""
    out: list[dict] = []
    if old is not None or new is not None:
        at = {"kind": "feature", "id": fid}
        if old is None:
            out.append({**at, "change": "added", "name": new.get("name")})
            if not auto_match(new):                     # 新建就关着自动匹配:开关照样报出来,不并进只有名字的那一行
                out.append({**at, "change": "auto_match", "old": True, "new": False})
        elif new is None:
            out.append({**at, "change": "removed", "name": old.get("name")})
        else:
            if old.get("name") != new.get("name"):
                out.append({**at, "change": "name", "old": old.get("name"), "new": new.get("name"),
                            "places": dict((renamed or {}).get(fid) or {})})
            if auto_match(old) != auto_match(new):
                out.append({**at, "change": "auto_match", "old": auto_match(old), "new": auto_match(new)})
        out += [{**at, **c} for c in diff_definitions((old or {}).get("definition"), (new or {}).get("definition"))]
        if new is not None:
            out += _outside_exit_items("feature", fid, (old or {}).get("definition_exits"), new.get("definition_exits"))
    return out


def _renames(old_state: Mapping, new_state: Mapping) -> dict:
    """两份状态之间改了名的特征:{旧名: (编号, 新名)}(编号相同、名字不同)。"""
    names = {f["id"]: f.get("name") for f in old_state.get("features", [])}
    return {names[f["id"]]: (f["id"], f.get("name")) for f in new_state.get("features", [])
            if f["id"] in names and names[f["id"]] and names[f["id"]] != f.get("name")}


def _element_key(e, renames: Optional[Mapping] = None) -> tuple:
    """原话的一个元素写成配对用的键:原子和原来是原子的退出(prior atom)同一种键,只看字(改名之后再退出的那一处,
    新状态里是写着新名的退出,照样对得上);renames 给了时,写着旧名的原子按新名比。"""
    if isinstance(e, str):
        return ("text", e)
    if "atom" in e:
        return ("mark", renames[e["atom"]][1] if renames and e["atom"] in renames else e["atom"])
    if e.get("prior") == "atom":
        return ("mark", e["exit"])
    return tuple(sorted(e.items()))


def _renamed_lines(lines: list, new_lines: list, renames: Mapping) -> tuple[Optional[list], Counter]:
    """一条记录的行(旧状态里的)按改名换字,逐处配对(模块说明「改名」):两边的原话按元素排成一串(行与行之间夹一个
    换行),旧的一边写着旧名的原子按新名比,对上新状态里同一处写着新名的原子(或改名后又退出的那一处),才算这次改名
    换的;先退出了的、盲看标记里改不了的、改名后另标的同样的字都对不上,不换。之后还对不上的行,再按「先把能标的标上」
    整行试一次(_marked_and_renamed)。返回 (换过的行或 None, {编号: 几处})。"""
    def tokens(ls, ren=None):
        out = []
        for i, line in enumerate(ls):
            if i:
                out.append((None, None, ("newline",)))
            out += [(i, j, _element_key(e, ren)) for j, e in enumerate(line.get("body") or ())]
        return out

    old_t, new_t = tokens(lines, renames), tokens(new_lines)
    sm = difflib.SequenceMatcher(a=[k for _, _, k in old_t], b=[k for _, _, k in new_t], autojunk=False)
    hit: set = set()
    for a, _, size in sm.get_matching_blocks():
        for i, j, _ in old_t[a:a + size]:
            e = None if i is None else lines[i]["body"][j]
            if isinstance(e, dict) and e.get("atom") in renames:
                hit.add((i, j))
    swapped = [{**line, "body": [{"atom": renames[e["atom"]][1]} if (i, j) in hit else e
                                 for j, e in enumerate(line.get("body") or ())]} for i, line in enumerate(lines)]
    counts = Counter(renames[lines[i]["body"][j]["atom"]][0] for i, j in hit)
    for i, line in enumerate(lines):                                  # 先把能标的标上:整行换得出来才算
        if i >= len(new_lines) or swapped[i].get("body") == new_lines[i].get("body"):
            continue
        body, n = _marked_and_renamed(line.get("body") or (), renames)
        if n and body == new_lines[i].get("body"):
            counts -= Counter(renames[lines[i]["body"][j]["atom"]][0] for ii, j in hit if ii == i)
            counts += n
            swapped[i] = {**line, "body": body}
    if not counts:
        return None, Counter()
    return swapped, counts


def _marked_and_renamed(body, renames: Mapping) -> tuple[list, Counter]:
    """一行原话里写着旧名的主动引用换成新名,普通字里写着旧名的(从左往右、先比长的)都标成写着新名的主动引用;退出不动。
    返回 (换出来的原话, {编号: 换了几处});一处都没有时次数为空。"""
    names = sorted(renames, key=len, reverse=True)
    out, n = [], Counter()

    def text(t: str) -> None:
        if t:
            if out and isinstance(out[-1], str):
                out[-1] += t
            else:
                out.append(t)

    for e in body:
        if isinstance(e, dict) and e.get("atom") in renames:
            fid, to = renames[e["atom"]]
            out.append({"atom": to})
            n[fid] += 1
        elif isinstance(e, str):
            i, start = 0, 0
            while i < len(e):
                hit = next((w for w in names if w and e.startswith(w, i)), None)
                if hit is None:
                    i += 1
                    continue
                text(e[start:i])
                fid, to = renames[hit]
                out.append({"atom": to})
                n[fid] += 1
                i = start = i + len(hit)
            text(e[start:])
        else:
            out.append(e)
    return out, n


def renamed_old(old_state: Mapping, new_state: Mapping, pattern: str) -> tuple[Mapping, dict]:
    """改名带出的原话改动先换进旧状态(模块说明「改名」):这个 pattern 的反馈、样本(两边都在、带 lines 的)与 pattern
    定义(两边都在;旧的一边是纯文字时按 definition_lines 拆成的各行比,先把能标的标上那种也认得出),旧状态里写着改了名
    的特征旧名的原子换成新名,由行派生的 note、definition 跟着重算。返回 (换过的旧状态,
    {特征编号: {记录种类: 换了几处}});没有改名时原样返回旧状态。"""
    renames = _renames(old_state, new_state)
    if not renames:
        return old_state, {}
    counts: dict = {}

    def tally(kind: str, c: Counter) -> None:
        for fid, n in c.items():
            counts.setdefault(fid, {}).setdefault(kind, 0)
            counts[fid][kind] += n

    new_recs = {(key, o["id"]): o for c in new_state.get("charts", []) for key in ("feedback", "samples")
                for o in c.get(key, []) or []}
    charts = []
    for c in old_state.get("charts", []):
        chart = dict(c)
        for key in ("feedback", "samples"):
            if key not in c:
                continue
            objs = []
            for o in c[key] or []:
                now = new_recs.get((key, o["id"]))
                if o.get("pattern") == pattern and o.get("lines") and now is not None:
                    lines, n = _renamed_lines(o["lines"], now.get("lines") or [], renames)
                    if lines is not None:
                        tally("feedback" if key == "feedback" else "sample", n)
                        o = {**o, "lines": lines, "note": lines_note(lines)}
                objs.append(o)
            chart[key] = objs
        charts.append(chart)
    patterns = []
    p_new = {p["name"]: p for p in new_state.get("patterns", [])}
    for p in old_state.get("patterns", []):
        # 旧状态里还是纯文字的定义也比(页面改名时先把定义里没标的标上,旧的一边就没有 definition_lines)
        if p["name"] == pattern and p.get("definition") and p["name"] in p_new:
            lines, n = _renamed_lines(definition_lines(p), definition_lines(p_new[p["name"]]), renames)
            if lines is not None:
                tally("pattern_definition", n)
                p = {**p, "definition_lines": lines, "definition": lines_note(lines)}
        patterns.append(p)
    return {**old_state, "charts": charts, "patterns": patterns}, counts


def _pattern_mark_items(pattern: str, old: Optional[Mapping], new: Optional[Mapping]) -> list[dict]:
    """pattern 定义里引用的增删与退出的增删(整段定义比,不分行;文字本身的改动另由 definition 那一项报)。"""
    if old is None or new is None:
        return []
    return _mark_items({"kind": "pattern", "id": pattern}, _mark_counts(definition_lines(old)),
                       _mark_counts(definition_lines(new)))


def _pattern_items(pattern: str, old: Optional[Mapping], new: Optional[Mapping]) -> list[dict]:
    """pattern 本身新旧两份值之间的变化:新增、删除或各字段,加定义里引用与退出的增删。"""
    return _added_removed("pattern", pattern, old, new) + _pattern_mark_items(pattern, old, new)


def _drafted_item(d: Mapping, items: list[dict]) -> dict:
    """会话代写的一批单列的那一项(模块说明「会话代写的批次」)。"""
    return {"kind": "drafted", "id": d["question"] or d["batch"], "change": "definition", "batch": d["batch"],
            "target": d["kind"], "of": d["id"], "items": items}


def _split(old: Optional[Mapping], new: Optional[Mapping], entries: list, items, drafted: list) -> list[dict]:
    """一个被会话代写过的对象:按批次切段(authorship.segments),他的那几段的变化返回,会话代写的每一批单列一项加进
    drafted。items(改前, 改后) 给出一段的变化。"""
    out = []
    for who, a, b, d in segments(old, entries, new):
        if who == DRAFTED:
            drafted.append(_drafted_item(d, items(a, b)))
        else:
            out += items(a, b)
    return out


def pattern_changes(old_state: Mapping, new_state: Mapping, pattern: str) -> list[dict]:
    """pattern 在两份重放状态之间的变化:[{kind, id, change}](取值见模块说明)。

    参数:old_state、new_state 是 read_annotations(...)["state"](旧的通常带 as_of 读出);pattern 是标注里的
    pattern 名。只认这个 pattern 的样本、它们的成员框、反馈与切法记录、pattern 本身(含定义里的引用与退出)和全部
    特征(新建、删除、改名、自动匹配开关、定义、定义上的退出),别的 pattern、别的框不管。改名一起换的字先换进旧状态
    再比(renamed_old);传进来的旧状态已经换过时,name 一项的 places 为空。两次之间会话代写的批次单列(模块说明
    「会话代写的批次」)。
    """
    old_state, renamed = renamed_old(old_state, new_state, pattern)
    split = by_object(d for d in drafted_since(old_state, new_state) if d["kind"] == "feature" or d["id"] == pattern)
    drafted: list[dict] = []
    out: list[dict] = []
    pats_old = {p["name"]: p for p in old_state.get("patterns", [])}
    pats_new = {p["name"]: p for p in new_state.get("patterns", [])}
    if ("pattern", pattern) in split:
        out += _split(pats_old.get(pattern), pats_new.get(pattern), split[("pattern", pattern)],
                      lambda a, b: _pattern_items(pattern, a, b), drafted)
    else:
        out += _pattern_items(pattern, pats_old.get(pattern), pats_new.get(pattern))

    s_old, s_new = _by_id(old_state, "samples"), _by_id(new_state, "samples")
    mine_old = {i: s for i, s in s_old.items() if s["pattern"] == pattern}
    mine_new = {i: s for i, s in s_new.items() if s["pattern"] == pattern}
    for sid in mine_old.keys() | mine_new.keys():
        old, new = mine_old.get(sid), mine_new.get(sid)
        if old is not None and new is not None:
            out += _field_changes("sample", sid, old, new)
            out += _outside_exit_items("sample", sid, old.get("note_exits"), new.get("note_exits"))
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
    f_old = {f["id"]: f for f in old_state.get("features", [])}
    f_new = {f["id"]: f for f in new_state.get("features", [])}
    features: list[dict] = []
    for fid in sorted(f_old.keys() | f_new.keys()):
        if ("feature", fid) in split:
            features += _split(f_old.get(fid), f_new.get(fid), split[("feature", fid)],
                               lambda a, b, fid=fid: _feature_items(fid, a, b, renamed), drafted)
        else:
            features += _feature_items(fid, f_old.get(fid), f_new.get(fid), renamed)
    return head + features + out[len(head):] + drafted
