"""一个 pattern 自上次以来的变化(path2_web/annotation/changes.py 的 pattern_changes,spec 6.14 第 2 条)。

钉住的要求:
- 只认这个 pattern 的样本(新旧任一状态里在它下面)、这些样本新旧成员框的并集、pattern 本身;
- 样本新增 / 删除 / 挪进 / 挪出各记一条,两边都在时一个改了的字段一条(members_edited 不单列);
- 成员框新增 / 删除 / 起止、特征、属性改动;只是成员关系变了记在样本的 members 上;
- 别的 pattern 的样本、不是成员的框、没变的东西不出现;两份相同的状态没有变化;
- 特征定义的改动对全部特征都报(没画过框、没被这个 pattern 用到的也报),排在 pattern 之后、样本之前:
  释义改、条目加、条目删、单条原地改字、例图加各报出对应的一项,先带一条改前改后全文;没改的特征不报;
  不是四段写法的旧定义改了照样报改前改后;新建的特征带着定义算「从没有到有」。
状态直接手写成 read_annotations(...)["state"] 的形状。
"""
from __future__ import annotations

from path2_web.annotation.changes import pattern_changes


def _state(samples=(), boxes=(), patterns=(), features=()):
    """一只股票 AAA 上的样本与框;patterns 是 [{name, definition?}],features 是 [{id, name, definition?}]。"""
    return {"features": list(features), "patterns": list(patterns),
            "charts": [{"symbol": "AAA", "boxes": list(boxes), "samples": list(samples)}]}


def _s(oid, pattern="p", judgment="pos", members=(), **extra):
    return {"id": oid, "date": "2025-06-10", "pattern": pattern, "judgment": judgment, "members": list(members),
            **extra}


def _b(oid, start="2025-06-01", end="2025-06-05", feature=None, **extra):
    return {"id": oid, "feature": feature, "start": start, "end": end, **extra}


def _ch(changes):
    return [(c["kind"], c["id"], c["change"]) for c in changes]


def test_same_state_no_changes():
    st = _state([_s("s-pc-1", members=["b-pc-2"])], [_b("b-pc-2")], [{"name": "p", "definition": "d"}])
    assert pattern_changes(st, st, "p") == []


def test_samples_added_removed_moved_and_edited():
    old = _state([_s("s-pc-1"), _s("s-pc-2"), _s("s-pc-3", pattern="q"), _s("s-pc-4"), _s("s-pc-5", note="a"),
                  _s("s-pc-6", pattern="q")])
    new = _state([_s("s-pc-1", judgment="neg"),                     # 改判
                  _s("s-pc-3"),                                       # 从 q 挪进
                  _s("s-pc-4", pattern=None),                         # 挪到 unsorted
                  _s("s-pc-5", note="b"),                             # 改 note
                  _s("s-pc-6", pattern="q", judgment="neg"),          # 别的 pattern 的改动不管
                  _s("s-pc-7")])                                      # 新增
    # s-pc-2 删掉了
    assert _ch(pattern_changes(old, new, "p")) == [
        ("sample", "s-pc-1", "judgment"), ("sample", "s-pc-2", "removed"), ("sample", "s-pc-3", "moved_in"),
        ("sample", "s-pc-4", "moved_out"), ("sample", "s-pc-5", "note"), ("sample", "s-pc-7", "added")]


def test_members_change_is_on_the_sample_and_members_edited_not_listed():
    old = _state([_s("s-pc-1", members=["b-pc-2"])], [_b("b-pc-2"), _b("b-pc-3")])
    new = _state([_s("s-pc-1", members=["b-pc-2", "b-pc-3"], members_edited=True)], [_b("b-pc-2"), _b("b-pc-3")])
    assert _ch(pattern_changes(old, new, "p")) == [("sample", "s-pc-1", "members")]


def test_member_boxes_old_or_new_are_compared():
    old = _state([_s("s-pc-1", members=["b-pc-2", "b-pc-3", "b-pc-4"]), _s("s-pc-9", pattern="q", members=["b-pc-8"])],
                 [_b("b-pc-2"), _b("b-pc-3"), _b("b-pc-4", attrs={"w-pc-1": True}), _b("b-pc-8"), _b("b-pc-7")])
    new = _state([_s("s-pc-1", members=["b-pc-2", "b-pc-4", "b-pc-5"]), _s("s-pc-9", pattern="q", members=["b-pc-8"])],
                 [_b("b-pc-2", start="2025-05-30", feature="w-pc-1"),            # 起点、特征改了
                  _b("b-pc-4", attrs={"w-pc-1": False}),                         # 属性改了
                  _b("b-pc-5"),                                                 # 新框
                  _b("b-pc-8", end="2025-06-06"),                               # 别的 pattern 的样本的框
                  _b("b-pc-7", end="2025-06-06")])                              # 不是成员的框
    # b-pc-3 连同成员关系一起删掉
    assert _ch(pattern_changes(old, new, "p")) == [
        ("sample", "s-pc-1", "members"),
        ("box", "b-pc-2", "feature"), ("box", "b-pc-2", "start"), ("box", "b-pc-3", "removed"),
        ("box", "b-pc-4", "attrs"), ("box", "b-pc-5", "added")]


def test_moved_out_sample_boxes_still_compared():
    """挪出去的样本,它旧的成员框照样比(新旧任一状态里在这个 pattern 下的样本都算)。"""
    old = _state([_s("s-pc-1", members=["b-pc-2"])], [_b("b-pc-2")])
    new = _state([_s("s-pc-1", pattern="q", members=["b-pc-2"])], [_b("b-pc-2", end="2025-06-04")])
    assert _ch(pattern_changes(old, new, "p")) == [("sample", "s-pc-1", "moved_out"), ("box", "b-pc-2", "end")]


def test_pattern_definition_and_existence():
    p1 = {"name": "p", "definition": "旧说法"}
    assert _ch(pattern_changes(_state(patterns=[p1]), _state(patterns=[{**p1, "definition": "新说法"}]), "p")) == \
        [("pattern", "p", "definition")]
    assert _ch(pattern_changes(_state(), _state(patterns=[p1]), "p")) == [("pattern", "p", "added")]
    assert _ch(pattern_changes(_state(patterns=[p1]), _state(), "p")) == [("pattern", "p", "removed")]
    other = {"name": "q", "definition": "x"}
    assert pattern_changes(_state(patterns=[other]), _state(patterns=[{**other, "definition": "y"}]), "p") == []


FOUR_PART = """在高位卖出离场
都要有：
1. 必须伴随下跌迹象
有一种就算：
1. 几天之内快速跌回，吃掉涨幅的大半
例图（算）：
IXHL 2025-07-24～2025-08-06
"""


def _f(fid, definition=None, name=None):
    f = {"id": fid, "name": name or fid}
    return {**f, "definition": definition} if definition is not None else f


def _fch(changes):
    return [(c["kind"], c["id"], c["change"], c.get("part")) for c in changes]


def test_feature_definition_changes_each_reported():
    """释义改、条目加、条目删、单条原地改字、例图加:各报出对应的一项;没有框用到这几个特征也报。"""
    edits = {
        "w-pc-1": FOUR_PART.replace("在高位卖出离场", "在高位悄悄卖出离场"),
        "w-pc-2": FOUR_PART.replace("例图（算）", "2. 持续阴跌\n例图（算）"),
        "w-pc-3": FOUR_PART.replace("都要有：\n1. 必须伴随下跌迹象\n", "都要有：\n"),
        "w-pc-4": FOUR_PART.replace("吃掉涨幅的大半", "吃掉涨幅的一半以上"),
        "w-pc-5": FOUR_PART + "例图（不算）：\nIZM 2024-04-16\n",
    }
    old = _state(features=[_f(fid, FOUR_PART) for fid in edits] + [_f("w-pc-6", FOUR_PART)])
    new = _state(features=[_f(fid, text) for fid, text in edits.items()] + [_f("w-pc-6", FOUR_PART)])
    got = _fch(pattern_changes(old, new, "p"))
    assert [g for g in got if g[2] != "definition"] == [
        ("feature", "w-pc-1", "gloss", "释义"),
        ("feature", "w-pc-2", "item_added", "有一种就算 2"),
        ("feature", "w-pc-3", "item_removed", "都要有 1"),
        ("feature", "w-pc-4", "item_reworded", "有一种就算 1"),
        ("feature", "w-pc-5", "example_added", "例图（不算）")]
    assert [g[1] for g in got if g[2] == "definition"] == list(edits)          # w-pc-6 没改,不报
    reworded = next(c for c in pattern_changes(old, new, "p") if c["change"] == "item_reworded")
    assert (reworded["old"], reworded["new"]) == ("几天之内快速跌回，吃掉涨幅的大半", "几天之内快速跌回，吃掉涨幅的一半以上")


def test_old_free_text_feature_definition_change_reports_before_and_after():
    old_text = "- 股票跌到长期相对低位\n- 波动率变小"
    old = _state(features=[_f("w-pc-8", old_text)])
    new = _state(features=[_f("w-pc-8", old_text + "\n- 一根大阳线不算")])
    assert pattern_changes(old, new, "p") == [{"kind": "feature", "id": "w-pc-8", "change": "definition", "part": None,
                                               "old": old_text, "new": old_text + "\n- 一根大阳线不算"}]


def test_feature_changes_order_and_new_feature():
    """特征排在 pattern 之后、样本之前;新建的特征带着定义报从没有到有,不带定义的新特征、改名不报。"""
    old = _state([_s("s-pc-1")], patterns=[{"name": "p", "definition": "a"}], features=[_f("w-pc-2", name="旧名")])
    new = _state([_s("s-pc-1", note="x")], patterns=[{"name": "p", "definition": "b"}],
                 features=[_f("w-pc-2", name="新名"), _f("w-pc-3", "在高位卖出离场"), _f("w-pc-4")])
    assert _fch(pattern_changes(old, new, "p")) == [
        ("pattern", "p", "definition", None), ("feature", "w-pc-3", "definition", None),
        ("sample", "s-pc-1", "note", None)]


# ───────────────────── 一行一行的原话、行首、切法记录(原子反馈 spec 第 5 节「上一轮以来的变化」) ─────────────────────

def _lstate(feedback=(), cuts=(), samples=()):
    """一只股票 AAA 上的反馈、切法记录、样本(新写法)。没有反馈、切法记录时不出那两个键(同重放状态)。"""
    chart = {"symbol": "AAA", "boxes": [], "samples": list(samples)}
    if feedback:
        chart["feedback"] = list(feedback)
    if cuts:
        chart["annotated_cuts"] = list(cuts)
    return {"features": [], "patterns": [], "charts": [chart]}


def _blk(node, *seen, **extra):
    return {"node": node, "seen": [list(x) for x in seen], "ver": "v1", **extra}


def _ln(*body, nodes=(), **extra):
    line = {"body": list(body), **extra}
    if nodes:
        line["nodes"] = list(nodes)
    return line


def _lfb(oid, *lines, pattern="p"):
    lines = list(lines)
    return {"id": oid, "pattern": pattern, "app_id": "a", "app_ver": "v1", "start": "2025-07-25", "end": "2025-08-12",
            "target": "range", "source": "picked", "lines": lines,
            "note": "\n".join("".join(e if isinstance(e, str) else e["atom"] for e in l["body"]) for l in lines)}


def _lcut(oid, node="step", seen=(("2025-07-25", "2025-07-30"),), pattern="p", **extra):
    return {"id": oid, "pattern": pattern, "app_id": "a", "app_ver": "v1", "node": node,
            "seen": [list(x) for x in seen], **extra}


def _lch(changes):
    """(kind, id, change, line, node)。"""
    return [(c["kind"], c["id"], c["change"], c.get("line"), c.get("node")) for c in changes]


STEP = _blk("step", ("2025-07-25", "2025-07-30"))
ATOM = {"atom": "持续阴跌"}


def test_old_states_without_lines_or_cuts_unchanged():
    """旧标注(没有 lines、没有切法记录):旧写法的反馈改了 note 照旧不比,样本照旧按字段报,和以前逐项相同。"""
    fb = {"id": "f-pc-1", "pattern": "p", "app_id": "a", "app_ver": "v1", "start": "2025-07-25", "end": "2025-07-25",
          "target": "point", "source": "picked", "note": "不该买"}
    old = _lstate([fb], samples=[_s("s-pc-2")])
    new = _lstate([{**fb, "note": "不该买，阴跌"}], samples=[_s("s-pc-2", note="x")])
    assert _lch(pattern_changes(old, new, "p")) == [("sample", "s-pc-2", "note", None, None)]


def test_line_heads_each_change_reported():
    """行首块增删、换绑一组(见到的段)、现象时段增删改,各报一项;只改 show(收起日期)、ver 不报。"""
    old = _lstate([_lfb("f-pc-1", _ln("放量", nodes=[STEP]), _ln("跌", stretch={"start": "2025-08-02", "end": "2025-08-09"}),
                         _ln("平", nodes=[_blk("plat", ("2025-08-01", "2025-08-12"))]))])
    new = _lstate([_lfb("f-pc-1",
                        _ln("放量", nodes=[{**STEP, "show": False, "ver": "v2"}, _blk("old_plat", ("2025-07-01", "2025-07-24"))]),
                        _ln("跌", stretch={"start": "2025-08-02", "end": "2025-08-12"}),
                        _ln("平", nodes=[_blk("plat", ("2025-08-01", "2025-08-20"))], stretch={"start": "2025-08-05", "to_day": True}))])
    assert _lch(pattern_changes(old, new, "p")) == [
        ("feedback", "f-pc-1", "node_added", 1, "old_plat"),
        ("feedback", "f-pc-1", "stretch", 2, None),
        ("feedback", "f-pc-1", "seen", 3, "plat"),
        ("feedback", "f-pc-1", "stretch_added", 3, None)]
    moved = pattern_changes(old, new, "p")[2]
    assert (moved["old"], moved["new"]) == ([["2025-08-01", "2025-08-12"]], [["2025-08-01", "2025-08-20"]])
    back = pattern_changes(new, old, "p")
    assert ("feedback", "f-pc-1", "node_removed", 1, "old_plat") in _lch(back)
    assert ("feedback", "f-pc-1", "stretch_removed", 3, None) in _lch(back)


def test_dialed_agreed_denied_and_added_cuts_each_reported():
    """拨过的头、认可、否认、补认存在切法记录里:各报一项;start / end 带 agree(等不等于见到的段这一头)。
    切法记录删掉、改段各一项;别的 pattern 的不报。"""
    old = _lstate(cuts=[_lcut("c-pc-1", end="2025-08-01"), _lcut("c-pc-2", node="plat", seen=(("2025-08-01", "2025-08-12"),)),
                        _lcut("c-pc-9", pattern="q", end="2025-08-01")])
    new = _lstate(cuts=[_lcut("c-pc-1", end="2025-08-02", start="2025-07-25"),          # 终点再拨,起点认可
                        _lcut("c-pc-3", node="old_plat", seen=(("2025-07-01", "2025-07-24"),), deny=True),
                        _lcut("c-pc-4", node="bo", seen=(), add=True, start="2025-08-05", end="2025-08-05")])
    got = pattern_changes(old, new, "p")
    assert _lch(got) == [("annotated_cut", "c-pc-1", "end", None, None), ("annotated_cut", "c-pc-1", "start", None, None),
                         ("annotated_cut", "c-pc-2", "removed", None, "plat"),
                         ("annotated_cut", "c-pc-3", "added", None, "old_plat"),
                         ("annotated_cut", "c-pc-4", "added", None, "bo")]
    end, start = got[0], got[1]
    assert (end["old"], end["new"], end["agree"]) == ("2025-08-01", "2025-08-02", False)
    assert (start["old"], start["new"], start["agree"]) == (None, "2025-07-25", True)
    assert [c["form"] for c in got[2:]] == ["cut", "deny", "add"]


def test_agree_is_unknown_when_seen_spans_differ_at_that_end():
    """见到的段各段这一头不同(开口)、新值又是其中之一:分不开是认可还是拨过,agree 为 None。"""
    seen = (("2025-07-25", "2025-07-30"), ("2025-07-25", "2025-08-01"))
    got = pattern_changes(_lstate(cuts=[_lcut("c-pc-1", seen=seen, start="2025-07-28")]),
                          _lstate(cuts=[_lcut("c-pc-1", seen=seen, start="2025-07-28", end="2025-07-30")]), "p")
    assert [(c["change"], c["agree"]) for c in got] == [("end", None)]


def test_to_stretch_reported_once_and_cut_removal_points_back():
    """转成现象时段:新的现象时段等于这一行挂的 node 的切法记录那段、那份记录删掉了 → 这一行报 to_stretch(不另报
    stretch_added),切法记录的删除带 to_stretch 指回这一行。"""
    old = _lstate([_lfb("f-pc-1", _ln("耗时较久", nodes=[STEP]))], cuts=[_lcut("c-pc-2", end="2025-08-01")])
    new = _lstate([_lfb("f-pc-1", _ln("耗时较久", nodes=[STEP], stretch={"start": "2025-07-25", "end": "2025-08-01"}))])
    got = pattern_changes(old, new, "p")
    assert _lch(got) == [("feedback", "f-pc-1", "to_stretch", 1, "step"), ("annotated_cut", "c-pc-2", "removed", None, "step")]
    assert got[0]["cut"] == "c-pc-2" and got[1]["to_stretch"] == ["f-pc-1/1"]
    # 另一只股票上同 node、同日期的切法记录删了,这一行照旧只报 stretch_added(只认这一行挂的 node 对着的那份)
    other = _lstate([_lfb("f-pc-1", _ln("耗时较久", nodes=[STEP]))])
    other["charts"].append({"symbol": "BBB", "boxes": [], "samples": [], "annotated_cuts": [_lcut("c-pc-2", end="2025-08-01")]})
    assert [c["change"] for c in pattern_changes(other, new, "p")] == ["stretch_added", "removed"]


def test_line_text_and_atoms_each_reported():
    """单条原地改字报 text;把已有的字标成原子只报 atom_added、不报 text;原子改字 = 一删一加;行的增删;
    挪了位置的行按原话对上、带 was。"""
    old = _lstate([_lfb("f-pc-1", _ln("阶跃终点不对"), _ln("持续阴跌，坐实派发"), _ln({"atom": "回吐比例过大"}))])
    new = _lstate([_lfb("f-pc-1", _ln("新加的第一行"), _ln("阶跃终点不对，应在最高点"), _ln(ATOM, "，坐实派发"),
                        _ln({"atom": "回吐比例太大"}))])
    assert _lch(pattern_changes(old, new, "p")) == [
        ("feedback", "f-pc-1", "line_added", 1, None),
        ("feedback", "f-pc-1", "text", 2, None),
        ("feedback", "f-pc-1", "atom_added", 3, None),
        ("feedback", "f-pc-1", "text", 4, None), ("feedback", "f-pc-1", "atom_removed", 4, None),
        ("feedback", "f-pc-1", "atom_added", 4, None)]
    got = pattern_changes(old, new, "p")
    assert got[1]["was"] == 1 and (got[1]["old"], got[1]["new"]) == ("阶跃终点不对", "阶跃终点不对，应在最高点")
    assert got[2]["new"] == "持续阴跌" and "text" not in [c["change"] for c in got if c.get("line") == 3]
    gone = pattern_changes(new, old, "p")
    assert ("feedback", "f-pc-1", "line_removed", 1, None) in _lch(gone)


def test_shared_line_changed_everywhere_reports_which_places():
    """共享的一行「各处一起改」:带同一个行一级 issue 的几处原话一起改了 → 报一项、列出改了哪几处;只改一处另立新
    issue(only this)报那一处的 issue 改动;行首不属于共享内容。"""
    def three(text, iid_b="i-pc-9"):
        return [_lfb("f-pc-1", _ln(text, issue="i-pc-9")), _lfb("f-pc-2", _ln(text, issue=iid_b)),
                _lfb("f-pc-3", _ln(text, issue="i-pc-9", nodes=[STEP]))]
    old, new = _lstate(three("阴跌")), _lstate(three("持续阴跌"))
    got = pattern_changes(old, new, "p")
    assert ("issue", "i-pc-9", "all", None, None) in _lch(got)
    assert next(c for c in got if c["kind"] == "issue")["places"] == ["f-pc-1", "f-pc-2", "f-pc-3"]
    only = pattern_changes(old, _lstate([*three("阴跌")[:1], _lfb("f-pc-2", _ln("阴跌，量大", issue="i-pc-10")),
                                         three("阴跌")[2]]), "p")
    assert [(c["change"], c["old"], c["new"]) for c in only if c["change"] == "issue"] == [("issue", "i-pc-9", "i-pc-10")]
    assert not [c for c in only if c["kind"] == "issue"]


def test_feedback_converted_from_old_shape_and_new_with_lines():
    """旧写法的反馈改成新写法:旧 note 按换行当没有行首的行比,只报加上的行首与原子;新标的带 lines 的反馈报 added,
    删掉的报 removed;样本的 lines 改逐行报,不当一个字段报。"""
    old_fb = {"id": "f-pc-1", "pattern": "p", "app_id": "a", "app_ver": "v1", "start": "2025-07-25", "end": "2025-08-12",
              "target": "range", "source": "picked", "note": "持续阴跌\n回吐比例过大", "nodes": ["step"]}
    new_fb = {**_lfb("f-pc-1", _ln(ATOM), _ln("回吐比例过大", nodes=[STEP])), "nodes": ["step"]}
    s_old, s_new = _s("s-pc-5", note="稳了", lines=[_ln("稳了")]), _s("s-pc-5", note="稳了", lines=[_ln("稳了", nodes=[STEP])])
    got = pattern_changes(_lstate([old_fb], samples=[s_old]), _lstate([new_fb, _lfb("f-pc-2", _ln("x"))], samples=[s_new]), "p")
    assert _lch(got) == [("sample", "s-pc-5", "node_added", 1, "step"),
                         ("feedback", "f-pc-1", "atom_added", 1, None), ("feedback", "f-pc-1", "node_added", 2, "step"),
                         ("feedback", "f-pc-2", "added", None, None)]
    assert ("feedback", "f-pc-2", "removed", None, None) in _lch(pattern_changes(_lstate([_lfb("f-pc-2", _ln("x"))]),
                                                                                 _lstate(), "p"))
