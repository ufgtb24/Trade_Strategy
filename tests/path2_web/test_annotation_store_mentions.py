"""标注存储接住引用的三样新东西(path2_web/annotation/store.py 模块说明「退出、自动匹配开关、pattern 定义里的引用」)。

钉住的要求:
- 行里的退出({exit: 字},原来是原子的带 prior: "atom"):反馈、正样本的 lines,pattern 定义的 definition_lines 里合法
  写进去、重放原样;改了它旁边的字之后仍退着;退出的字照样连进 note / definition;
- 文字之外的退出(特征的 definition_exits,反馈、样本的 note_exits):特征定义、盲看标记(两种形状)、旧写法 note
  上合法写进去、重放原样,那段文字逐字不变;盲看标记只有 note_exits 能增删,别的照旧改不了(保存拒、同步来的
  列进 violations);盲看标记的行里不能塞行里的退出;
- 特征上的自动匹配开关:只存 false,重放原样;
- pattern 定义里的引用:带引用的各行和纯文字对不上整批拒,纯文字照旧留着、一字不变;
- 每样只有一种写法,和「没用」等价的写法一律拒(开关写成开、空清单、没有标记的带引用行);各条形状规则各一例被拒;
- 没用到这三样时,新版写出的批次里没有任何新键;新键都排在各自可选键的最后(旧记录的键序不变);
- 读法:text_marks / body_marks / exit_spans 给出的位置是 Python 字符下标(生僻字、emoji 各占一位),另给只带原子
  的写法;文字之外的退出按行认:别的行增删不影响它,一字不差的几行只退指的那一行,对不上的跳过;auto_match、
  definition_lines;
- 共享:共享的一行里退出算内容;旧形状 issue 的各处 note_exits 也要相同;
- 重名的两条特征记录读得出(规则不收紧);
- 改名一批(页面的特征改名一次改全,规格 `.scratch/feature-unification/spec.md` 第 6 节):特征记录的名字与各处主动引用的字
  (连同先标上的)一起变、共享的一行各处一起换、note 照 lines 重算对得上,整批放行;盲看标记、特征定义逐字不变;名字历史
  记下改名前的名字;撤销那一批放行后逐字恢复。
旧版本的存储代码读新版写出的批次(没用新东西读得出、用了就报错)不在这里测,见票 02 的 FU-V6 证据脚本
(要取开工前那个提交的代码)。现有标注的 golden 重放逐键不变见 test_annotation_store.py。
"""
from __future__ import annotations

import json

import pytest

from path2_web.annotation import store
from tests.path2_web.test_annotation_store import (
    _STEP, _adir, _cfg, _delete, _feature, _feedback, _lblind, _lfb, _line, _lsample, _op, _plain, _rejected, _rev,
    _sample, _value, _write_raw)

NEW_KEYS = {"auto_match", "definition_exits", "definition_lines", "note_exits"}
DEF = "释义：放量之后企稳\n都要有：\n1. 持续放量\n出处：f-pc-1「放量不够」"


def _pattern(name, definition=None, base=None, **extra):
    v = {"name": name, **({"definition": definition} if definition is not None else {}), **extra}
    return _op("pattern", name, v, base)


def _state(cfg) -> dict:
    return store.read_annotations(cfg)["state"]


def _records(cfg) -> dict:
    """状态里的全部对象:编号(pattern 是名字)→ 值。"""
    st = _state(cfg)
    out = {f["id"]: f for f in st["features"]} | {p["name"]: p for p in st["patterns"]}
    for c in st["charts"]:
        for key in ("boxes", "samples", "feedback"):
            out |= {r["id"]: r for r in c.get(key, [])}
    return out


def _bad(adir, cfg, op, fragment: str) -> None:
    [reason] = _rejected(adir, cfg, [op], "bad_op")
    assert fragment in reason["message"], reason
    assert fragment in reason["message_bi"]["en"] and reason["message_bi"]["zh"] == reason["message"]


# ---------------------------------------------------------------- 写进去、重放原样

def test_three_new_things_round_trip(tmp_path):
    """行里的退出(反馈、正样本、pattern 定义)、文字之外的退出(特征定义、盲看标记两种形状、旧写法反馈与样本的
    note)、自动匹配开关、pattern 定义里的引用:合法写进去、重放原样;新键排在各自可选键的最后。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    fb_lines = [_line("持续", {"exit": "放量"}, "了", {"exit": "企稳", "prior": "atom"}, nodes=[_STEP]),
                _line({"atom": "派发"}, "不明显")]
    pat_lines = [{"body": ["右侧在企稳后", {"atom": "站上新平台"}]}, {"body": ["大涨幅，", {"exit": "放量"}]}]
    ops = [
        _feature("w-pc-1", "放量", definition=DEF, auto_match=False,
                 definition_exits=[{"line": "1. 持续放量", "line_nth": 0, "text": "放量", "nth": 0}]),
        _lfb("f-pc-2", "2024-03-08", fb_lines),
        _lsample("s-pc-3", "2024-03-12", [_line("底部", {"exit": "放量", "prior": "atom"})]),
        _pattern("new_step", store.lines_note(pat_lines), definition_lines=pat_lines),
        _feedback("f-pc-4", "2024-04-02", source="random", note="看着像放量",
                  note_exits=[{"line": "看着像放量", "line_nth": 0, "text": "放量", "nth": 0}]),
        {**_lblind("f-pc-5", "2024-04-03", [_line("看着像", {"atom": "持续阴跌"}), _line("放量")])},
        _plain("f-pc-6", "2024-03-11", note="放量后放量\n不该买",
               note_exits=[{"line": "放量后放量", "line_nth": 0, "text": "放量", "nth": 1}]),
        _sample("s-pc-7", "2024-03-13", [], note="放量", note_exits=[{"line": "放量", "line_nth": 0, "text": "放量", "nth": 0}]),
    ]
    ops[5]["value"]["note_exits"] = [{"line": "看着像持续阴跌", "line_nth": 0, "text": "持续阴跌", "nth": 0}]
    store.append_batch(cfg, ops)
    got = _records(cfg)
    for op in ops:
        assert got[op["id"]] == _value(op), op["id"]
    assert list(got["w-pc-1"]) == ["id", "name", "definition", "auto_match", "definition_exits"]
    assert list(got["new_step"]) == ["name", "definition", "definition_lines"]
    assert list(got["f-pc-4"])[-1] == "note_exits" and list(got["s-pc-7"])[-1] == "note_exits"
    assert got["f-pc-2"]["note"] == "持续放量了企稳\n派发不明显"                 # 退出的字照样连进 note
    assert got["new_step"]["definition"] == "右侧在企稳后站上新平台\n大涨幅，放量"


def test_batches_without_new_things_carry_no_new_key(tmp_path):
    """没用到这三样时(特征、pattern 定义、带原子的 lines、旧写法 note、盲看标记照常写),批次文件里没有任何新键、
    原话里没有退出元素。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量", definition=DEF), _pattern("new_step", "大涨幅，放量"),
                             _lfb("f-pc-2", "2024-03-08", [_line("持续", {"atom": "放量"}, nodes=[_STEP])]),
                             _plain("f-pc-3", "2024-03-11"), _lblind("f-pc-4", "2024-04-02", [_line("看着像")])])
    [path] = adir.iterdir()
    text = path.read_text(encoding="utf-8")
    assert not any(f'"{k}"' in text for k in NEW_KEYS) and '"exit"' not in text and '"prior"' not in text


def test_duplicate_feature_names_still_read(tmp_path):
    """两台机器各建一条同名的特征记录:照旧读得出(规则不收紧),带不带新键都一样。"""
    pc_dir = _adir(tmp_path, "pc")
    _write_raw(pc_dir, "pc", "20261103T100000.000Z", 1, [_feature("w-pc-1", "放量")])
    _write_raw(pc_dir, "upc", "20261103T100001.000Z", 1, [_feature("w-upc-2", "放量", auto_match=False)])
    st = _state(_cfg(pc_dir, "pc"))
    assert [(f["id"], f["name"], store.auto_match(f)) for f in st["features"]] == [
        ("w-pc-1", "放量", True), ("w-upc-2", "放量", False)]


# ---------------------------------------------------------------- 退出随字移动、文字之外的按行认

def test_line_exit_survives_edits_next_to_it(tmp_path):
    """一处行里的退出,下一批改了它两边的字(前面加字、后面删字)之后仍然退着,位置跟着字走。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    first = [_line("持续", {"exit": "放量"}, "很大")]
    store.append_batch(cfg, [_lfb("f-pc-1", "2024-03-08", first)])
    edited = [_line("这几天一直持续", {"exit": "放量"}, "了")]
    store.append_batch(cfg, [_lfb("f-pc-1", "2024-03-08", edited, base=_rev(cfg, "feedback", "f-pc-1"))])
    fb = _records(cfg)["f-pc-1"]
    m = store.text_marks("feedback", fb)
    assert fb["lines"] == edited and m["text"] == "这几天一直持续放量了"
    assert [m["text"][s:e] for s, e in m["exits"]] == ["放量"] and m["exits"] == [(7, 9)]


def test_outside_exit_follows_its_line_not_offsets(tmp_path):
    """特征定义上文字之外的退出按行认:在它前面插进一条(会话重写定义的样子),它仍退着原来那一行的那一处;那一行
    删掉后对不上、跳过,读得出;原样回来又生效。定义的字始终由写的人给,存储不动它。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    ex = [{"line": "1. 持续放量", "line_nth": 0, "text": "放量", "nth": 0}]
    store.append_batch(cfg, [_feature("w-pc-1", "派发", definition=DEF, definition_exits=ex)])
    grown = DEF.replace("都要有：\n", "都要有：\n0. 放量之前先放量\n")
    for definition, want in ((grown, ["放量"]), ("释义：放量之后企稳", []), (DEF, ["放量"])):
        store.append_batch(cfg, [_feature("w-pc-1", "派发", definition=definition, definition_exits=ex,
                                          base=_rev(cfg, "feature", "w-pc-1"))])
        f = _records(cfg)["w-pc-1"]
        m = store.text_marks("feature", f)
        assert f["definition"] == definition and [m["text"][s:e] for s, e in m["exits"]] == want
        if want:
            line_start = definition.index("1. 持续放量")
            assert m["exits"] == [(line_start + 5, line_start + 7)]


def test_exit_spans_reading_rules():
    """exit_spans:按行认;一字不差的几行只退 line_nth 指的那一行(「这一处」,别处同样的字照认);nth 数重叠的出现;
    对不上的(行不在、line_nth 超出、次数不够)跳过;位置按 Python 字符数(emoji、生僻字各占一位)。"""
    text = "aaa\n🙂放量𠀀放量\n🙂放量𠀀放量\n没有"
    exits = [{"line": "aaa", "line_nth": 0, "text": "aa", "nth": 1},
             {"line": "🙂放量𠀀放量", "line_nth": 1, "text": "放量", "nth": 1},
             {"line": "🙂放量𠀀放量", "line_nth": 2, "text": "放量", "nth": 0},
             {"line": "不在了", "line_nth": 0, "text": "在", "nth": 0},
             {"line": "没有", "line_nth": 0, "text": "有", "nth": 3}]
    assert store.exit_spans(text, exits) == [(1, 3), (15, 17)]
    assert [text[s:e] for s, e in store.exit_spans(text, exits)] == ["aa", "放量"]
    first = [{"line": "放量", "line_nth": 0, "text": "放量", "nth": 0}]
    assert store.exit_spans("放量\n不对\n放量", first) == [(0, 2)]               # 一字不差的另一行照认


def test_text_marks_and_readers():
    """text_marks 给出整段文字、只带原子的写法(退出摊回普通的字)、原子与退出的位置(多行接上换行,行里的与文字
    之外的退出合在一起);definition_lines 没存引用时由纯文字拆;auto_match 缺省为开。"""
    fb = {"note": "持续放量\n🙂派发", "lines": [{"body": ["持续", {"exit": "放量", "prior": "atom"}]},
                                              {"body": ["🙂", {"atom": "派发"}]}]}
    assert store.text_marks("feedback", fb) == {"text": "持续放量\n🙂派发", "body": ["持续放量\n🙂", {"atom": "派发"}],
                                                "atoms": [(6, 8)], "exits": [(2, 4)]}
    assert store.body_marks(fb["lines"][0]["body"]) == {"text": "持续放量", "body": ["持续放量"], "atoms": [],
                                                        "exits": [(2, 4)]}
    blind = {"note": "看着像持续阴跌", "lines": [{"body": ["看着像", {"atom": "持续阴跌"}]}], "source": "random",
             "note_exits": [{"line": "看着像持续阴跌", "line_nth": 0, "text": "持续阴跌", "nth": 0}]}
    assert store.text_marks("feedback", blind) == {"text": "看着像持续阴跌", "body": ["看着像", {"atom": "持续阴跌"}],
                                                   "atoms": [(3, 7)], "exits": [(3, 7)]}
    old = {"note": "放量后放量\n不该买",
           "note_exits": [{"line": "放量后放量", "line_nth": 0, "text": "放量", "nth": 1}]}
    assert store.text_marks("sample", old) == {"text": "放量后放量\n不该买", "body": ["放量后放量\n不该买"], "atoms": [],
                                               "exits": [(3, 5)]}
    assert store.text_marks("box", {"note": "放量不够"}) == {"text": "放量不够", "body": ["放量不够"], "atoms": [],
                                                           "exits": []}
    assert store.text_marks("feature", {"name": "派发"}) == {"text": "", "body": [], "atoms": [], "exits": []}
    plain = {"name": "p", "definition": "一\n\n大涨幅，放量"}
    assert store.definition_lines(plain) == [{"body": ["一"]}, {"body": []}, {"body": ["大涨幅，放量"]}]
    assert store.text_marks("pattern", plain) == {"text": plain["definition"], "body": [plain["definition"]],
                                                  "atoms": [], "exits": []}
    assert store.definition_lines({"name": "p"}) == []
    marked = {"name": "p", "definition": "a\n放量", "definition_lines": [{"body": ["a"]}, {"body": [{"exit": "放量"}]}]}
    assert store.definition_lines(marked) is marked["definition_lines"]
    assert store.text_marks("pattern", marked)["exits"] == [(2, 4)]
    assert store.auto_match({"id": "w", "name": "x"}) is True
    assert store.auto_match({"id": "w", "name": "x", "auto_match": False}) is False


def test_pattern_definition_lines_with_blank_and_trailing_lines(tmp_path):
    """带引用的 pattern 定义:空行、末尾换行照样由各行连出,纯文字一字不变。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    lines = [{"body": [{"atom": "站上新平台"}]}, {"body": []}, {"body": ["尾巴"]}, {"body": []}]
    store.append_batch(cfg, [_pattern("new_step", "站上新平台\n\n尾巴\n", definition_lines=lines)])
    assert _records(cfg)["new_step"] == {"name": "new_step", "definition": "站上新平台\n\n尾巴\n",
                                         "definition_lines": lines}


# ---------------------------------------------------------------- 盲看标记

def test_blind_mark_exits_live_outside_and_are_the_only_free_key(tmp_path):
    """盲看标记:只加、改、去掉 note_exits 放行,原话一个字不动;加退出的同时动别的键被拒(blind_immutable);
    往它的行里塞行里的退出被拒;同步来的只改 note_exits 不进 violations,改了别的照旧列出。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    blind = _lblind("f-pc-1", "2024-03-08", [_line("看着像", {"atom": "持续阴跌"}, nodes=[_STEP])])
    store.append_batch(cfg, [blind])
    v = blind["value"]
    ex = [{"line": "看着像持续阴跌", "line_nth": 0, "text": "持续阴跌", "nth": 0}]
    for value in ({**v, "note_exits": ex}, {**v, "note_exits": [{**ex[0], "text": "看"}]}, v):
        store.append_batch(cfg, [_op("feedback", "f-pc-1", value, _rev(cfg, "feedback", "f-pc-1"))])
        assert _records(cfg)["f-pc-1"] == _value(_op("feedback", "f-pc-1", value))
    base = _rev(cfg, "feedback", "f-pc-1")
    reasons = _rejected(adir, cfg, [_op("feedback", "f-pc-1", {**v, "note_exits": ex, "answer": "off_pattern"}, base)],
                        "blind_immutable")
    assert [r["feedback"] for r in reasons] == ["f-pc-1"] and "answer" in reasons[0]["message"]
    inline = [_line("看着像", {"exit": "持续阴跌", "prior": "atom"}, nodes=[_STEP])]
    _bad(adir, cfg, _op("feedback", "f-pc-1", {**v, "lines": inline}, base), "盲看标记的原话里不能有行里的退出")
    _bad(adir, cfg, _lblind("f-pc-2", "2024-03-09", [_line({"exit": "放量"})]), "盲看标记的原话里不能有行里的退出")
    _write_raw(adir, "upc", "20991231T000000.000Z", 1,
               [_op("feedback", "f-pc-1", {**v, "note_exits": ex}, base)])
    assert store.read_annotations(cfg)["violations"] == []
    _write_raw(adir, "upc", "20991231T000001.000Z", 2,
               [_op("feedback", "f-pc-1",
                    {**v, "note": "改了", "lines": [_line("改了", nodes=[_STEP])], "note_exits": ex}, base)])
    [violation] = store.read_annotations(cfg)["violations"]
    assert violation["code"] == "blind_immutable" and "lines" in violation["message"]


# ---------------------------------------------------------------- 拒收

_FB = [_line("持续放量")]
_EX = [{"line": "持续放量", "line_nth": 0, "text": "放量", "nth": 0}]


@pytest.mark.parametrize("op, fragment", [
    # 自动匹配开关只存 false
    (_feature("w-pc-1", "放量", auto_match=True), "auto_match 只存 false"),
    (_feature("w-pc-1", "放量", auto_match="off"), "auto_match 只存 false"),
    # 特征定义上的退出
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[]), "definition_exits 应为非空数组"),
    (_feature("w-pc-1", "放量", definition_exits=_EX), "必有 definition"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{"line": "持续放量", "line_nth": 0, "text": "放量"}]),
     "每一项应为"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "nth": 1}]), "没有第 1 处"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "nth": True}]), "nth 应为"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "nth": -1}]), "nth 应为"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "line_nth": -1}]), "line_nth"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "line_nth": "0"}]), "line_nth"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "text": ""}]), "text 应为"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=[{**_EX[0], "line": "a\nb"}]), "line 应为"),
    (_feature("w-pc-1", "放量", definition="持续放量", definition_exits=_EX + _EX), "不止一次"),
    # 反馈、样本上的 note_exits
    (_lfb("f-pc-1", "2024-03-08", _FB, note_exits=_EX), "带 lines 的记录不带 note_exits"),
    (_lsample("s-pc-1", "2024-03-12", _FB, note_exits=_EX), "带 lines 的记录不带 note_exits"),
    (_sample("s-pc-1", "2024-03-12", [], note_exits=_EX), "note 不能为空"),
    (_plain("f-pc-1", "2024-03-08", note="持续放量", note_exits=[]), "note_exits 应为非空数组"),
    # 行里的退出元素
    (_lfb("f-pc-1", "2024-03-08", [_line("持续", {"exit": ""})]), "的退出应为"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"exit": "放\n量"})]), "的退出应为"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"exit": "放量", "prior": "auto"})]), "的退出应为"),
    (_lfb("f-pc-1", "2024-03-08", [_line({"exit": "放量", "atom": "放量"})]), "的退出应为"),
    (_lsample("s-pc-1", "2024-03-12", [_line({"exit": "放量", "prior": True})]), "的退出应为"),
    # pattern 定义里的引用
    (_pattern("new_step", "别的字", definition_lines=[{"body": [{"atom": "放量"}]}]), "definition 应等于"),
    (_pattern("new_step", definition_lines=[{"body": [{"atom": "放量"}]}]), "definition 应等于"),
    (_pattern("new_step", "放量", definition_lines=[{"body": ["放量"]}]), "一处原子、退出都没有"),
    (_pattern("new_step", "", definition_lines=[]), "definition_lines 应为非空数组"),
    (_pattern("new_step", "放量", definition_lines=[{"body": [{"atom": "放量"}], "nodes": [_STEP]}]),
     "多出 ['nodes']"),
    (_pattern("new_step", "放量", definition_lines=[{"body": [{"atom": "放\r量"}]}]), "的元素只能是"),
])
def test_bad_new_shapes_are_rejected(tmp_path, op, fragment):
    adir = _adir(tmp_path)
    _bad(adir, _cfg(adir, "pc"), op, fragment)


def test_shared_line_and_old_issue_count_exits_as_content(tmp_path):
    """共享的一行(行上的 issue):一处有退出、另一处没有算内容不同(issue_diverged);旧形状的顶层 issue:
    各处 note_exits 不同同样被拒,相同放行。"""
    adir = _adir(tmp_path)
    cfg = _cfg(adir, "pc")
    a = _lfb("f-pc-1", "2024-03-08", [_line("持续", {"exit": "放量"}, issue="i-pc-9")])
    b = _lfb("f-pc-2", "2024-03-11", [_line("持续放量", issue="i-pc-9")])
    [reason] = _rejected(adir, cfg, [a, b], "issue_diverged")
    assert "退出" in reason["message"]
    c = _plain("f-pc-3", "2024-03-08", note="持续放量", issue="i-pc-8", note_exits=_EX)
    d = _plain("f-pc-4", "2024-03-11", note="持续放量", issue="i-pc-8")
    _rejected(adir, cfg, [c, d], "issue_diverged")
    store.append_batch(cfg, [c, _plain("f-pc-4", "2024-03-11", note="持续放量", issue="i-pc-8", note_exits=_EX)])


def test_deleting_and_restoring_keeps_new_keys(tmp_path):
    """删掉之后用原编号写回(撤销删除)原样带着新键;合并认法不受新键影响。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    f = _feature("w-pc-1", "放量", auto_match=False)
    store.append_batch(cfg, [f])
    store.append_batch(cfg, [_delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1"))])
    store.append_batch(cfg, [_op("feature", "w-pc-1", f["value"], _rev(cfg, "feature", "w-pc-1"))])
    assert _records(cfg)["w-pc-1"] == {"id": "w-pc-1", "name": "放量", "auto_match": False}
    assert json.loads(json.dumps(_state(cfg)))["features"] == [{"id": "w-pc-1", "name": "放量", "auto_match": False}]


# ---------------------------------------------------------------- 改名一批


def test_rename_batch_changes_name_and_marks_together_and_undo_restores(tmp_path):
    """页面改名写出的那种一批:特征「稳定」改名「企稳」,共享一行的两条反馈、一个正样本里的主动引用换字(其中一行先把
    没标的「稳定」标上再换),note 照 lines 重连;盲看标记、别的特征的定义不动。整批放行,重放出改后的样子;名字历史
    记下「稳定」;撤销那一批(名字改回、各行换回)也放行,读出来和改名之前逐字一样。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    shared = _line("没有真的", {"atom": "稳定"}, nodes=[_STEP], issue="i-pc-1")
    store.append_batch(cfg, [
        _feature("w-pc-1", "稳定"), _feature("w-pc-2", "派发", definition="高位不稳定的出货"),
        _lfb("f-pc-3", "2024-03-08", [shared, _line("价格稳定了"), _line({"exit": "稳定", "prior": "atom"}, "不算")]),
        _lfb("f-pc-4", "2023-05-22", [_line("没有真的", {"atom": "稳定"}, issue="i-pc-1")], symbol="MSFT"),
        _lsample("s-pc-5", "2024-03-01", [_line("回踩", {"atom": "稳定"})]),
        _lblind("f-pc-6", "2024-03-11", [_line("像", {"atom": "稳定"}, "，又稳定")])])
    before = _records(cfg)

    def renamed(rec: dict, lines: list) -> dict:
        out = {**rec, "lines": lines, "note": store.lines_note(lines)}
        out.pop("symbol", None)
        return out

    def put(oid: str, rec: dict, symbol: str, kind: str = "feedback") -> dict:
        return _op(kind, oid, {**rec, "symbol": symbol}, _rev(cfg, kind, oid))

    new_shared = {**shared, "body": ["没有真的", {"atom": "企稳"}]}
    after_lines = {"f-pc-3": [new_shared, _line("价格", {"atom": "企稳"}, "了"), before["f-pc-3"]["lines"][2]],
                   "f-pc-4": [_line("没有真的", {"atom": "企稳"}, issue="i-pc-1")],
                   "s-pc-5": [_line("回踩", {"atom": "企稳"})]}
    store.append_batch(cfg, [
        _feature("w-pc-1", "企稳", base=_rev(cfg, "feature", "w-pc-1")),
        put("f-pc-3", renamed(before["f-pc-3"], after_lines["f-pc-3"]), "AAPL"),
        put("f-pc-4", renamed(before["f-pc-4"], after_lines["f-pc-4"]), "MSFT"),
        put("s-pc-5", renamed(before["s-pc-5"], after_lines["s-pc-5"]), "AAPL", "sample")])
    got = _records(cfg)
    assert got["w-pc-1"] == {"id": "w-pc-1", "name": "企稳"}
    assert got["f-pc-3"]["note"] == "没有真的企稳\n价格企稳了\n稳定不算"
    assert got["f-pc-4"]["lines"][0]["body"] == got["f-pc-3"]["lines"][0]["body"]
    assert got["s-pc-5"]["note"] == "回踩企稳"
    for oid in ("f-pc-6", "w-pc-2"):
        assert got[oid] == before[oid]
    assert store.read_annotations(cfg)["name_history"]["by_name"] == {"稳定": ["w-pc-1"]}

    store.append_batch(cfg, [
        _feature("w-pc-1", "稳定", base=_rev(cfg, "feature", "w-pc-1")),
        *(put(oid, renamed(got[oid], before[oid]["lines"]), sym, kind)
          for oid, sym, kind in (("f-pc-3", "AAPL", "feedback"), ("f-pc-4", "MSFT", "feedback"), ("s-pc-5", "AAPL", "sample")))])
    assert _records(cfg) == before
