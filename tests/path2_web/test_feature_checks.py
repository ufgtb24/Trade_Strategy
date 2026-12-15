"""特征定义的几样核对(path2_web/annotation/feature_checks.py)与它的命令行外壳(skill 脚本 feature_check.py),
以及摘要里的「按特征分组」「提到特征名、没引它任何一条的条件」两节。

只用合成数据:标注状态在测试里现造(命令行那几个写进临时标注目录),mapping 是内存里的样子或临时文件,app 是假的
(spec 只有 node 与 where、事件只有起止与字段),不读真实标注、不读行情。

钉住的要求(spec 第 12 节「让尺子量偏露出来的三件」「增删条目时的四项核对」、K6;feature-unification spec 第 9 节、
第 11 节 R1、R2、R12、R16、第 12 节「退出生效」「默认读法带记录种类」、D16、D20):
- 找名字照认引用的规则(path2_web/annotation/mentions.py,例句表另测):取最长的那个,「平台交界放量」里不另算
  「放量」;原子(主动引用)是边界,「持续放量」这个原子里不另算「放量」;原话经存储的读法摊开,退出的不算,
  pattern 定义里的原子同样是边界;
- 按特征分组:五种文字(feedback 原话、sample 原话、pattern 定义、特征定义、框的 note)各认得出、每处带记录种类,
  特征定义写到它自己的不认;退出的一处、自动匹配关着的特征没标的字不出现;主动引用与自动匹配分开列;三种次数
  (样本上有它、因它失败、sample 原话里说到)各算各的,pattern 定义、特征定义、框的 note 里的不进任何次数;负样本、
  盲看标记原话里的单列、不进次数;只认现在的名字,写着旧名的主动引用照名字历史认、旧名指向不止一个或查不到的进
  没接上那一栏;重名的并成一组;两种对不上;摘要那一例跨两轮真改一次名、定格后再改名不影响这一轮;
- 用到(feature-unification spec 第 10 节、R13、R14):五个来源(mapping、样本收的框与属性、pattern 定义、样本原话、
  feedback 原话)各一例算成用到,特征定义、框的 note 里的不算;只有退出的一处、自动匹配关着的特征没标的字不算;写着
  旧名的主动引用照名字历史算;只在 feedback 原话里用到的不进「还没对到 node 的特征」,加一个属性、写进 pattern
  定义或正样本原话之后进;摘要「定义」一节把只在 feedback 里用到的另列、带定义原文;
- K6:no_dump 那种说明写着「机构已经派发获利」、条件行不引派发任何一条的,说明与那一行都列出;引了一条的不列;
  没有条目可引的特征、noted 行、mapping 已把它对到那个 node 的 node 说明不列;
- 四项核对 ④ 四种作用(加有一种就算 / 加都要有 / 加辅证或反证 / 改口径)各一例,宽窄判得对,删是加的反向;
  ① 读别的特征的定义(R16、D24):写到它的行列出、四段写法的写明在哪一段第几条,它自己的定义不认、退出的不算,
  命令行新建特征(--draft)那条路同样;
  ①～③ 在构造的标注上列得全(pattern 定义、mapping、引它的账本行与 K6 行;反馈、样本 note 与账本原话;按宽窄 ×
  怎么用列正样本或旧反馈);原地改字当删一条、加一条;
- 例图考题:app 字段对一张「算」的认不出、对一张「不算」的认出了,两处都列出;都对上时不列;没有事件的判不了、
  不当成对上;只引辅证、反证的行不参与;
- 第 13 节「会话认市场行为」表里能由脚本判的一行(no_dump 不引派发任何一条)由 K6 列出(同上);
- 命令行:four 的 --draft、exam 注入假 app 跑得通;找不到特征以 1 退出;
- 处理清单漏项:K6 的每一处都要被某一条 @covers 覆盖(cite:<where>/<特征编号>),按定格时的 mapping 算。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import feature_checks as FC
from path2_web.annotation import plan_marks, store
from path2_web.annotation import round_checks as rc
from path2_web.annotation.ledger import before_path
from path2_web.annotation.feature_definition import parse_definition
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _digest, _finish, _link, _printed_session, _rev, _sample, _save, _section, _start, env)
from tests.path2_web.test_annotation_revision import _fb as _rev_fb

DUMP = """机构把股价拉上去赚了钱，在高位卖出离场
出处：f-pc-9「机构派发」
都要有：
1. 必须伴随下跌迹象
出处：f-pc-9「派发必须伴随下跌迹象」
有一种就算：
1. 几天之内快速、猛烈地跌回，吃掉拉升涨幅的大半
出处：f-pc-9「快速猛烈地跌回」
会话加：几天之内
口径 1：峰值钉在阶跃里
出处：f-pc-9「峰值钉在阶跃里」
2. 持续阴跌、回吐得多、没有支撑
出处：f-pc-9「持续阴跌」
辅证：
1. 拉升涨幅过大
出处：f-pc-9「涨幅过大」
反证：
1. 当天有稳住的迹象
出处：f-pc-9「稳住」
例图（算）：
AAA 2024-01-03～2024-01-05
BBB 2024-02-01 起
例图（不算）：
CCC 2024-03-04"""

DUMP_ID = "w-pc-40"
CITE1 = f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」有一种就算 1，拿来挡"


def _feature(fid, name, definition=None):
    f = {"id": fid, "name": name}
    if definition is not None:
        f["definition"] = definition
    return f


FEATURES = [_feature(DUMP_ID, "派发", DUMP), _feature("w-pc-19", "放量"),
            _feature("w-pc-26", "平台交界放量", "阶跃发生时，伴随放量"), _feature("w-pc-8", "底部平稳", "跌到低位")]


def _fb(fid, symbol, day, note, pattern="p", source="picked"):
    return {"id": fid, "pattern": pattern, "start": day, "end": day, "target": "point", "source": source,
            "note": note}


def _s(sid, day, note=None, judgment="pos", pattern="p"):
    s = {"id": sid, "date": day, "pattern": pattern, "judgment": judgment, "members": []}
    if note is not None:
        s["note"] = note
    return s


def _state(features=FEATURES, definition="横盘后放量突破，机构派发的不买", charts=None, patterns=None):
    return {"features": features,
            "patterns": patterns if patterns is not None else [{"name": "p", "definition": definition}],
            "charts": charts or []}


def _mapping(rows=(), notes=None, features=None, pattern="p", app="new_step", session=None):
    """一个 app 的 mapping:rows 是旧格式账本的条件行(读的时候转成现在的值);session 给了就用它(新格式)。"""
    return {"app": app, "pattern": pattern, "notes": notes or {}, "features": features or {},
            "session": session if session is not None else {"conditions": [dict(r) for r in rows]},
            "session_problem": None}


def _new(conds=None, places=None, todos=None) -> dict:
    """新格式的会话段:条件 {where: 现在的值}、他说的一处的值、待办。"""
    s = {"format": 2}
    if conds:
        s["by_session"] = {"conditions": conds}
    user = {k: v for k, v in (("places", places), ("todos", todos)) if v}
    if user:
        s["user"] = user
    return s


NO_DUMP_NOTE = {"plateau.no_dump": "机构已经派发获利(冲高后几天之内把阶跃涨幅吃掉大半)"}
NO_DUMP_ROW = {"where": "plateau.no_dump", "from": ["f-pc-90"],
               "state": "from_choice 2026-11-16 两轮之间用户定：「加一个 invalidation 的「高位派发」退出机制」"}


# ───────────────────────── 按特征分组 ─────────────────────────

def _fbox(bid, feature, attrs=None, note=None):
    """按特征分组用的框:起止随便给,只看 feature、attrs、note。"""
    return {**_box(bid, "2024-01-02", "2024-01-05", feature=feature, attrs=attrs), **({"note": note} if note else {})}


def _groups(bf) -> dict:
    return {g.name: g for g in bf.groups}


def _where(places) -> list:
    return [(p.record.kind, p.record.source, p.record.rid, p.state, p.text) for p in places]


def test_by_feature_takes_the_longest_name_and_stops_at_atoms():
    """取最长的名字;一行一行写的原话里,原子「持续放量」里面的「放量」不算,原子外面没标的「放量」照算;没有特征叫
    「持续放量」,这两个原子按字成组列在没接上的那一栏。"""
    body = ["平台交界放量不够，前期", {"atom": "持续放量"}, "太久了"]
    fb = dict(_fb("f-pc-3", "AAA", "2024-01-05", "平台交界放量不够，前期持续放量太久了"), lines=[{"body": body}])
    fb2 = dict(_fb("f-pc-4", "AAA", "2024-01-06", "持续放量\n后来又放量"),
               lines=[{"body": [{"atom": "持续放量"}]}, {"body": ["后来又放量"]}])
    charts = [{"symbol": "AAA", "boxes": [], "samples": [], "feedback": [fb, fb2]}]
    bf = FC.by_feature(_state(definition="横盘后突破", charts=charts), "p")
    g = _groups(bf)
    assert set(g) == {"放量", "平台交界放量"}
    assert _where(g["放量"].places) == [("feature_definition", None, "w-pc-26", "auto_matched", "放量"),
                                       ("feedback", "picked", "f-pc-4", "auto_matched", "放量")]
    assert [(p.line, p.n, p.line_text) for p in g["放量"].places][1] == (2, 1, "后来又放量")
    assert _where(g["平台交界放量"].places) == [("feedback", "picked", "f-pc-3", "auto_matched", "平台交界放量")]
    ((text, fids, ps),) = bf.unlinked
    assert (text, fids) == ("持续放量", ())
    # 第几处:主动引用、自动匹配一起按位置数(f-pc-3 第 1 行先是自动匹配的「平台交界放量」)
    assert [(p.record.rid, p.line, p.n, p.state) for p in ps] == [("f-pc-3", 1, 2, "marked"), ("f-pc-4", 1, 1, "marked")]


def test_by_feature_reads_five_kinds_and_counts_three_ways_apart():
    """五种文字各认得出、每处带记录种类;特征定义写到它自己的不认;三种次数各算各的:同一个特征既在正样本的框上、
    又在 feedback 原话里、又在正样本原话里,三个数各是各的;pattern 定义、特征定义、框的 note 里的不进任何次数;负样本
    原话、盲看标记原话里的单列,不进次数;别的 pattern 的反馈、不是这个 pattern 的样本收的框的 note 不读。"""
    feats = [_feature("w-pc-1", "放量", "放量就是量比前段大"), _feature("w-pc-2", "派发", "机构派发离场，常见放量")]
    pos = dict(_s("s-pc-5", "2024-01-08", "这里放量了"), members=["b-pc-9"])
    neg = dict(_s("s-pc-6", "2024-01-09", "也放量", judgment="neg"), members=["b-pc-10"])
    blind = dict(_fb("f-pc-4", "AAA", "2024-01-06", "放量", source="random"), answer="neg")
    charts = [{"symbol": "AAA",
               "boxes": [_fbox("b-pc-9", "w-pc-1", note="放量不够"), _fbox("b-pc-10", "w-pc-1"),
                         _fbox("b-pc-11", "w-pc-1", note="放量")],
               "samples": [pos, neg],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "放量之后跌了"), blind,
                            _fb("f-pc-7", "AAA", "2024-01-07", "放量", pattern="q")]}]
    bf = FC.by_feature(_state(features=feats, definition="横盘后放量突破", charts=charts), "p")
    assert set(_groups(bf)) == {"放量"}                      # 派发只写在它自己的定义里
    g = _groups(bf)["放量"]
    assert [(p.record.kind, p.record.source, p.record.rid) for p in g.places] == [
        ("pattern_definition", None, "p"), ("feature_definition", None, "w-pc-2"), ("box_note", None, "b-pc-9"),
        ("feedback", "picked", "f-pc-3"), ("feedback", "blind", "f-pc-4"), ("sample", "pos", "s-pc-5"),
        ("sample", "neg", "s-pc-6")]
    assert all(p.state == "auto_matched" for p in g.places)
    assert [p.counted_as for p in g.places] == [None, None, None, "failed", None, "said", None]
    assert [p.record.rid for p in g.places if p.aside] == ["f-pc-4", "s-pc-6"]
    assert (g.boxes, g.failed, g.said, g.neg_boxes, g.boxes_no) == (("b-pc-9",), ("f-pc-3",), ("s-pc-5",), ("b-pc-10",), ())


def test_by_feature_puts_question_answers_aside():
    """题带出的作答(source asked)答「是」「不是」都自成一格 asked、单列、不进「因它失败」:它们是 skill 挑来问的日子,
    不和用户自己挑的混在一起(D14);页面上「找特征」的来源同一个分法(hints.ts);处理清单的「按特征分组」一节照常出,
    写成单列的那种,不报错。"""
    from path2_web.annotation.revision import _digest_features
    no = dict(_fb("f-pc-4", "AAA", "2024-01-06", "放量不够", source="asked"), answer="neg", question="q-pc-1",
              reference={"node": "step", "spans": [["2024-01-02", "2024-01-03"]]})
    yes = dict(_fb("f-pc-5", "AAA", "2024-01-07", "放量够了", source="asked"), answer="pos", question="q-pc-2",
               reference={"node": "step", "spans": [["2024-01-02", "2024-01-03"]]})
    charts = [{"symbol": "AAA", "boxes": [], "samples": [],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "放量之后跌了"), no, yes]}]
    state = _state(definition="横盘后突破", charts=charts)
    g = _groups(FC.by_feature(state, "p"))["放量"]
    assert [(p.record.rid, p.record.source, p.counted_as, p.aside) for p in g.places if p.record.kind == "feedback"] == [
        ("f-pc-3", "picked", "failed", False), ("f-pc-4", "asked", None, True), ("f-pc-5", "asked", None, True)]
    assert g.failed == ("f-pc-3",)
    assert [p.record.source for p in FC.record_places("feedback", "f-pc-4", {**no, "symbol": "AAA"}, FEATURES)] == ["asked"]
    sec = "\n".join(_digest_features(state, "p", set()))
    assert "因它失败 1 条 feedback" in sec and "f-pc-4" in sec and "f-pc-5" in sec


def test_by_feature_leaves_out_exits_and_unmarked_words_when_auto_match_is_off():
    """退出的一处不出现;自动匹配关着的特征没标的字不出现、亲手标的照算;第几处按位置数,主动引用、自动匹配、没接上的
    主动引用都占号,退出的、关着的不占号(处理清单 mention: 的号,票 06);引用之外的字里退出的字算普通的字。"""
    feats = [_feature("w-pc-1", "放量"), {**_feature("w-pc-2", "派发"), "auto_match": False}]
    line = {"body": [{"exit": "放量", "prior": "atom"}, "后", {"atom": "持续阴跌"}, "，又放量，", {"atom": "派发"}, "，派发"]}
    fb = dict(_fb("f-pc-3", "AAA", "2024-01-05", "放量后持续阴跌，又放量，派发，派发"), lines=[line])
    charts = [{"symbol": "AAA", "boxes": [], "samples": [], "feedback": [fb]}]
    bf = FC.by_feature(_state(features=feats, definition="横盘后突破", charts=charts), "p")
    g = _groups(bf)
    assert [(p.state, p.text, p.n) for p in g["放量"].places] == [("auto_matched", "放量", 2)]
    assert [(p.state, p.text, p.n) for p in g["派发"].places] == [("marked", "派发", 3)]
    assert [(p.text, p.n) for _, _, ps in bf.unlinked for p in ps] == [("持续阴跌", 1)]
    places = FC.record_places("feedback", "f-pc-3", fb, feats)
    assert [(p.n, p.at, p.text) for p in places] == [(1, 3, "持续阴跌"), (2, 9, "放量"), (3, 12, "派发")]
    assert FC.outside_text(places[0].line_text, places) == "放量后，又，，派发"


def test_by_feature_reads_former_names_by_history_only_for_marked_words():
    """只认现在的名字;主动引用写着旧名的照名字历史认成现在那个特征并标 former;旧名指向不止一个、或查不到的进没接上
    那一栏(前者带出指向的几个);没标的旧名不认。"""
    feats = [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "横盘")]
    history = {"稳定": ["w-pc-1"], "平台": ["w-pc-1", "w-pc-2"]}
    line = {"body": [{"atom": "稳定"}, "，", {"atom": "平台"}, "，", {"atom": "新说法"}, "，没标的稳定"]}
    fb = dict(_fb("f-pc-3", "AAA", "2024-01-05", "稳定，平台，新说法，没标的稳定"), lines=[line])
    charts = [{"symbol": "AAA", "boxes": [], "samples": [], "feedback": [fb]}]
    bf = FC.by_feature(_state(features=feats, definition="横盘后突破", charts=charts), "p", history=history)
    g = _groups(bf)
    assert [(p.text, p.state, p.link, p.fids) for p in g["企稳"].places] == [("稳定", "marked", "former", ("w-pc-1",))]
    assert [(p.record.kind, p.state) for p in g["横盘"].places] == [("pattern_definition", "auto_matched")]
    assert [(t, f, len(ps)) for t, f, ps in bf.unlinked] == [("平台", ("w-pc-1", "w-pc-2"), 1), ("新说法", (), 1)]
    nohist = FC.by_feature(_state(features=feats, definition="横盘后突破", charts=charts), "p")
    assert "企稳" not in _groups(nohist) and [t for t, _, _ in nohist.unlinked] == ["稳定", "平台", "新说法"]


def test_by_feature_puts_same_named_features_in_one_group():
    """有两条特征都叫「放量」:并成一组、两个编号都列出,另列在重名里;框按其中任一条都算样本上有它。"""
    feats = [_feature("w-pc-1", "放量"), _feature("w-upc-2", "放量")]
    pos = dict(_s("s-pc-5", "2024-01-08"), members=["b-pc-9"])
    charts = [{"symbol": "AAA", "boxes": [_fbox("b-pc-9", "w-upc-2")], "samples": [pos],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "放量")]}]
    bf = FC.by_feature(_state(features=feats, definition="横盘后突破", charts=charts), "p")
    ((g),) = bf.groups
    assert (g.name, g.fids, g.boxes, g.failed) == ("放量", ("w-pc-1", "w-upc-2"), ("b-pc-9",), ("f-pc-3",))
    assert bf.duplicates == (("放量", ("w-pc-1", "w-upc-2")),)


EXCLUDING = "机构离场\n都要有：\n1. 下跌\n例图（算）：\nAAA 2024-03-04\n例图（不算）：\nCCC 2024-03-04\nDDD 2024-05-01 起"


def test_by_feature_lists_two_kinds_of_mismatch():
    """两种对不上:正样本原话说到放量、它收的框里没有直接框它、属性也只标了「否」(属性「否」不当成有);原话引用了派发、
    派发的定义「例图（不算）」里有同一只股票碰上的日子(只给了起点的按交易日算,拿不到交易日的列成核不了;算的例图、
    别的日子、不进次数的种类不列)。"""
    feats = [_feature("w-pc-1", "放量"), _feature("w-pc-2", "派发", EXCLUDING), _feature("w-pc-3", "横盘")]
    s5 = dict(_s("s-pc-5", "2024-01-08", "这里放量了"), members=["b-pc-9"])
    s6 = dict(_s("s-pc-6", "2024-01-09", "放量"), members=["b-pc-10"])
    charts = [{"symbol": "AAA", "boxes": [_fbox("b-pc-9", "w-pc-3", attrs={"w-pc-1": False}),
                                          _fbox("b-pc-10", "w-pc-3", attrs={"w-pc-1": True})],
               "samples": [s5, s6], "feedback": [_fb("f-pc-3", "AAA", "2024-03-04", "坐实派发")]},
              {"symbol": "CCC", "boxes": [], "samples": [],
               "feedback": [_fb("f-pc-4", "CCC", "2024-03-04", "坐实派发"), _fb("f-pc-5", "CCC", "2024-03-05", "派发")]},
              {"symbol": "DDD", "boxes": [], "samples": [], "feedback": [_fb("f-pc-6", "DDD", "2024-05-03", "派发")]}]
    state = _state(features=feats, definition="横盘后突破", charts=charts)
    days = {"DDD": ["2024-04-30", "2024-05-01", "2024-05-02", "2024-05-03"]}
    bf = FC.by_feature(state, "p", dates=days)
    ((u,),) = (bf.unboxed,)
    assert (u.sample.rid, u.group.name, u.boxes_no) == ("s-pc-5", "放量", ("b-pc-9",))
    assert [(e.place.record.rid, e.fid, e.example.symbol, e.checked) for e in bf.excluded_days] == [
        ("f-pc-4", "w-pc-2", "CCC", True), ("f-pc-6", "w-pc-2", "DDD", True)]
    bf = FC.by_feature(state, "p")
    assert [(e.place.record.rid, e.checked) for e in bf.excluded_days] == [("f-pc-4", True), ("f-pc-6", False)]
    bf = FC.by_feature(state, "p", dates={"DDD": []})                 # 给了这只股票、却是空的:同样核不了
    assert [(e.place.record.rid, e.checked) for e in bf.excluded_days] == [("f-pc-4", True), ("f-pc-6", False)]
    early = _fb("f-pc-7", "DDD", "2024-04-29", "派发")              # 在例图起点之前就完了:碰不上,不列成核不了
    charts[2]["feedback"].append(early)
    assert "f-pc-7" not in [e.place.record.rid for e in FC.by_feature(state, "p").excluded_days]


# ───────────────────────── 这个 pattern 用到的特征 ─────────────────────────

USE_FEATURES = [_feature("w-pc-1", "放量"), _feature("w-pc-2", "稳定"), _feature("w-pc-3", "派发"),
                _feature("w-pc-4", "长下影"), _feature("w-pc-5", "持续阴跌"), _feature("w-pc-6", "大阴线"),
                _feature("w-pc-7", "缩量", "量比前一段小，放量的反面")]


def _use_state(definition="横盘后放量突破", pos_note="这里稳定了", neg_note="持续阴跌", attrs=None, extra_fb=()):
    """一只股票:正样本(收一个框,属性 attrs)、负样本、一条 feedback 原话写着派发、一条盲看标记原话写着大阴线。"""
    pos = dict(_s("s-pc-8", "2024-01-08", pos_note), members=["b-pc-9"])
    neg = dict(_s("s-pc-10", "2024-01-09", neg_note, judgment="neg"), members=[])
    blind = dict(_fb("f-pc-12", "AAA", "2024-01-06", "大阴线", source="random"), answer="neg")
    charts = [{"symbol": "AAA", "boxes": [_fbox("b-pc-9", None, attrs=attrs if attrs is not None else {"w-pc-4": False},
                                                note="放量不够")],
               "samples": [pos, neg],
               "feedback": [_fb("f-pc-11", "AAA", "2024-01-05", "坐实派发"), blind, *extra_fb]}]
    return _state(features=USE_FEATURES, definition=definition, charts=charts)


def test_used_features_five_sources_each():
    """「用到」五个来源各一例(feature-unification spec 第 10 节):mapping 写了的、样本收的框上记了属性的(标「否」也算)、
    pattern 定义、样本原话(正负都算)、feedback 原话(盲看标记也算)里引用了的;特征定义、框的 note 里的不算用到;
    次数按框数、处数。"""
    uses = FC.used_features(_use_state(), "p", _mapping(features={"w-pc-6": "bo"}))
    assert uses == {"w-pc-1": {"pattern_definition": 1}, "w-pc-2": {"pos": 1}, "w-pc-3": {"picked": 1},
                    "w-pc-4": {"box": 1}, "w-pc-5": {"neg": 1}, "w-pc-6": {"mapping": 1, "blind": 1}}
    assert "w-pc-7" not in uses                     # 只在框的 note、别的特征的定义里写到的不算
    assert FC.node_list(uses) == ["w-pc-1", "w-pc-2", "w-pc-4", "w-pc-6"]
    assert FC.unmapped_features(_use_state(), "p", _mapping(features={"w-pc-6": "bo"})) == {
        "w-pc-1": "放量", "w-pc-2": "稳定", "w-pc-4": "长下影"}


def test_used_features_exit_and_auto_match_off_do_not_count():
    """只有退出的一处、或自动匹配关着的特征没标的字:不算用到。"""
    fb = dict(_fb("f-pc-13", "AAA", "2024-01-07", "放量突破"), lines=[{"body": [{"exit": "放量"}, "突破"]}])
    state = _use_state(definition="横盘后突破", extra_fb=[fb])
    assert "w-pc-1" not in FC.used_features(state, "p")
    off = dict(state, features=[{**f, "auto_match": False} if f["id"] == "w-pc-3" else f for f in USE_FEATURES])
    assert "w-pc-3" not in FC.used_features(off, "p")


def test_pattern_definition_exit_and_mark():
    """pattern 定义里退出的一处不算用到,这个 pattern 不再因它用到那个特征,也不进「还没对到 node 的特征」;主动引用的
    一处照算 pattern_definition(票 17:页面上能在 pattern 定义里标字、逐处退出)。"""
    state = _use_state()
    pat = state["patterns"][0]
    state["patterns"][0] = {**pat, "definition_lines": [{"body": ["横盘后", {"exit": "放量"}, "突破"]}]}
    assert "w-pc-1" not in FC.used_features(state, "p") and "w-pc-1" not in FC.unmapped_features(state, "p")
    state["patterns"][0] = {**pat, "definition_lines": [{"body": ["横盘后", {"atom": "放量"}, "突破"]}]}
    assert FC.used_features(state, "p")["w-pc-1"] == {"pattern_definition": 1}


@pytest.mark.parametrize("how", ["attr", "pattern_definition", "pos_note"])
def test_feedback_only_feature_joins_the_list_once_used_elsewhere(how):
    """只在 feedback 原话里用到的特征(派发)不进「还没对到 node 的特征」;给它加一个属性、写进 pattern 定义、写进正样本
    原话之后,它当场就进。"""
    assert "w-pc-3" not in FC.unmapped_features(_use_state(), "p", _mapping())
    kw = {"attr": {"attrs": {"w-pc-4": False, "w-pc-3": True}}, "pattern_definition": {"definition": "派发的不买"},
          "pos_note": {"pos_note": "没有派发"}}[how]
    assert "w-pc-3" in FC.unmapped_features(_use_state(**kw), "p", _mapping())


def test_used_features_reads_former_names_of_marked_words():
    """写着旧名的主动引用照名字历史认成现在那个特征,算用到(同按特征分组)。"""
    fb = dict(_fb("f-pc-13", "AAA", "2024-01-07", "坐实出货"), lines=[{"body": ["坐实", {"atom": "出货"}]}])
    state = _use_state(extra_fb=[fb])
    assert FC.used_features(state, "p", history={"出货": ["w-pc-3"]})["w-pc-3"] == {"picked": 2}
    assert FC.used_features(state, "p")["w-pc-3"] == {"picked": 1}


# ───────────────────────── K6 ─────────────────────────

def test_k6_lists_no_dump_note_and_row_without_a_cite():
    """no_dump 的说明写着「机构已经派发获利」、账本里这条条件的理由提到派发、却不引派发的任何一条:说明和那条条件都列出。
    旧账本那一行的自由文字(他的话、会话的注记)不是条件现在的值,不在里面找。"""
    cond = {"plateau.no_dump": {"from": ["f-pc-90"], "why": "高位派发就不买"}}
    (hit,) = FC.unlinked_mentions(FEATURES, _mapping(notes=NO_DUMP_NOTE, session=_new(cond)))
    assert (hit.where, hit.fid, hit.name) == ("plateau.no_dump", DUMP_ID, "派发")
    assert [w for w, _ in hit.sources] == ["账本条件 `plateau.no_dump`", "mapping 说明"]
    (hit,) = FC.unlinked_mentions(FEATURES, _mapping([NO_DUMP_ROW], NO_DUMP_NOTE))
    assert [w for w, _ in hit.sources] == ["mapping 说明"]
    lines = FC.unlinked_lines([hit])
    assert lines[0] == (f"- `plateau.no_dump` 提到「派发」（{DUMP_ID}），没引它任何一条"
                        f"（清单里写 `cite:plateau.no_dump/{DUMP_ID}`）：")


def test_k6_passes_once_the_row_cites_an_item():
    cited = {**NO_DUMP_ROW, "state": NO_DUMP_ROW["state"] + CITE1}
    assert FC.unlinked_mentions(FEATURES, _mapping([cited], NO_DUMP_NOTE)) == []
    # 同一个 where 的另一行引了也算(说明按 where 连到账本行)
    other = {"where": "plateau.no_dump", "from": [], "state": "by_session 2026-11-22 量过" + CITE1}
    assert FC.unlinked_mentions(FEATURES, _mapping([NO_DUMP_ROW, other], NO_DUMP_NOTE)) == []


def test_k6_ignores_uncitable_features_noted_rows_and_mapped_node_notes():
    notes = {"plateau.step_vol": "平台交界放量", "step": "阶跃里派发",
             "plateau.calm": "底部平稳"}                      # 平台交界放量、底部平稳没有条目可引;「放量」被长名占了
    noted = {"where": "none", "from": ["f-pc-1"], "state": "noted 2026-11-22 两轮之间用户定：「派发必须伴随下跌迹象」"}
    assert FC.unlinked_mentions(FEATURES, _mapping([noted], notes, features={DUMP_ID: "step"})) == []
    # node 说明:mapping 没把派发对到这个 node 时照样列
    (hit,) = FC.unlinked_mentions(FEATURES, _mapping([], {"step": "阶跃里派发"}))
    assert hit.where == "step"
    # 旧账本 where 为 none 的行不是 app 里的条件(读成现在的值时没有它):不列
    none_row = {"where": "none", "from": ["f-pc-1"], "state": "pending 2026-11-22 派发的不买"}
    assert FC.unlinked_mentions(FEATURES, _mapping([none_row])) == []


# ───────────────────────── 四项核对 ─────────────────────────

def _box(bid, start, end, feature=None, attrs=None):
    b = {"id": bid, "feature": feature, "start": start, "end": end}
    if attrs is not None:
        b["attrs"] = attrs
    return b


BOX_CHARTS = [{"symbol": "AAA",
               "boxes": [_box("b-pc-1", "2024-01-02", "2024-01-05", feature=DUMP_ID),
                         _box("b-pc-2", "2024-02-02", "2024-02-05", feature="w-pc-8", attrs={DUMP_ID: True}),
                         _box("b-pc-3", "2024-03-02", "2024-03-05", feature="w-pc-8", attrs={DUMP_ID: False})],
               "samples": [_s("s-pc-1", "2024-01-08", "放量以后派发", pattern="p"),
                           _s("s-pc-2", "2024-01-09", judgment="neg")],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "坐实派发"),
                            _fb("f-pc-4", "AAA", "2024-01-06", "不该买")]}]


def _four(changes, rows=(), notes=None, charts=BOX_CHARTS, definition="横盘后放量突破，机构派发的不买"):
    state = _state(charts=charts, definition=definition)
    return FC.four_checks(state, state["features"][0], changes, [_mapping(rows, notes)])


@pytest.mark.parametrize("change, word, boxes", [
    (FC.Change("add", "有一种就算"), "变宽", ["b-pc-3"]),
    (FC.Change("remove", "都要有", 1), "变宽", ["b-pc-3"]),
    (FC.Change("add", "都要有"), "变窄", ["b-pc-1", "b-pc-2"]),
    (FC.Change("remove", "有一种就算", 2), "变窄", ["b-pc-1", "b-pc-2"]),
    (FC.Change("add", "辅证"), "不变", []),
    (FC.Change("add", "反证"), "不变", []),
    (FC.Change("measure", "有一种就算", 1), "例图上跑一次", []),
])
def test_four_checks_width_by_role(change, word, boxes):
    """④ 按作用机械判宽窄:变宽列标成「否」的框,变窄列标成「是」的和框这个特征的;辅证反证不变;改口径跑例图。"""
    flips = "\n".join(_four([change]).flips)
    assert word in flips
    assert [b for b in ("b-pc-1", "b-pc-2", "b-pc-3") if b in flips] == boxes


def test_four_checks_same_needs_no_in_app_row_citing_that_role():
    row = {"where": "plateau.calm", "from": [], "state": "by_session 2026-11-22 稳住才买"
           + f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」反证 1，拿来要求"}
    flips = "\n".join(_four([FC.Change("add", "反证")], rows=[row]).flips)
    assert "前提不成立" in flips and "账本里的条件 `plateau.calm` 引了 反证 1" in flips


def test_four_checks_lists_uses_words_and_samples():
    cited = {**NO_DUMP_ROW, "where": "plateau.dump2", "state": "by_session 2026-11-22 急跌就不买" + CITE1}
    quote = {"where": "none", "from": ["f-pc-1"], "state": "noted 2026-11-22 两轮之间用户定：「派发必须伴随下跌迹象」"}
    rep = _four([FC.Change("remove", "有一种就算", 1)], rows=[NO_DUMP_ROW, cited, quote], notes=NO_DUMP_NOTE)
    uses = "\n".join(rep.uses)
    assert "pattern `p` 的定义：\n  - 横盘后放量突破，机构派发的不买" in uses
    assert "账本里的条件 `plateau.dump2` 引了：有一种就算 1（拿来挡，正是这次删、改口径的那一条）" in uses
    assert "提到它、没引它任何一条的" in uses and "`plateau.no_dump` 提到「派发」" in uses
    words = "\n".join(rep.words)
    assert "反馈 f-pc-3（p，AAA 2024-01-05）：坐实派发" in words and "f-pc-4" not in words
    assert "样本 s-pc-1（p，AAA 2024-01-08）：放量以后派发" in words
    # 旧账本:他的话在待迁移那一组(还没进定义,算他现在的话),照列;会话自己写的字不列
    assert ("账本里待迁移的他的话(旧账本 `plateau.no_dump` 那一行,2026-11-16)：「加一个 invalidation 的「高位派发」退出机制」"
            in words)
    assert "账本里待迁移的他的话(旧账本 `none` 那一行,2026-11-22)：「派发必须伴随下跌迹象」" in words
    assert "急跌就不买" not in words
    # 删「有一种就算」变窄,拿来挡的条件 → 旧反馈;pattern 定义、K6 那几处没写怎么用 → 正样本与旧反馈都列
    samples = "\n".join(rep.samples)
    assert "pattern `p`：正样本、旧反馈" in samples and "正样本 s-pc-1 AAA 2024-01-08" in samples
    assert "s-pc-2" not in samples and "反馈 f-pc-3 AAA 2024-01-05" in samples


def test_four_checks_lists_other_feature_definitions_not_its_own():
    """① 读别的特征的定义(R16、D24):写到它的那几行列出,四段写法的写明在哪一段第几条(出处行算它挂的那一条);
    旧写法的只写第几行;它自己的定义写到自己不列;退出的一处不算。别的特征的定义只在 ① 列,② 不重列。"""
    feats = [*FEATURES, _feature("w-pc-30", "持续阴跌")]
    uses = "\n".join(FC.four_checks(_state(features=feats), feats[-1], [FC.Change("add", "辅证")], []).uses)
    assert (f"- 特征「派发」（{DUMP_ID}）的定义：\n  - 第 12 行（有一种就算 2）：2. 持续阴跌、回吐得多、没有支撑\n"
            "  - 第 13 行（有一种就算 2）：出处：f-pc-9「持续阴跌」") in uses
    vol = FC.four_checks(_state(), FEATURES[1], [FC.Change("add", "辅证")], [])
    assert "- 特征「平台交界放量」（w-pc-26）的定义：\n  - 第 1 行：阶跃发生时，伴随放量" in "\n".join(vol.uses)
    assert "平台交界放量" not in "\n".join(vol.words)
    own = "\n".join(FC.four_checks(_state(), FEATURES[0], [FC.Change("add", "辅证")], []).uses)
    assert "特征「" not in own                                         # 派发的定义写到「派发」,不认它自己
    exited = [FEATURES[0], FEATURES[1], {**FEATURES[2], "definition_exits": [
        {"line": "阶跃发生时，伴随放量", "line_nth": 0, "text": "放量", "nth": 0}]}, FEATURES[3]]
    gone = FC.four_checks(_state(features=exited), FEATURES[1], [FC.Change("add", "辅证")], [])
    assert "特征「" not in "\n".join(gone.uses)


def test_four_checks_samples_follow_width_times_use():
    """③ 只有拿来挡的引用、改动变宽 → 只列正样本;变窄 → 只列旧反馈。"""
    cited = {"where": "plateau.dump2", "from": [], "state": "by_session 2026-11-22 急跌就不买" + CITE1}
    wide = "\n".join(_four([FC.Change("add", "有一种就算")], rows=[cited], definition="横盘").samples)
    assert "pattern `p`：正样本" in wide and "旧反馈" not in wide
    narrow = "\n".join(_four([FC.Change("add", "都要有")], rows=[cited], definition="横盘").samples)
    assert "pattern `p`：旧反馈" in narrow and "正样本" not in narrow


def test_changes_from_definitions():
    new = DUMP.replace("2. 持续阴跌、回吐得多、没有支撑", "3. 持续阴跌、没有支撑").replace(
        "口径 1：峰值钉在阶跃里", "口径 1：峰值钉在阶跃里的实体顶").replace("1. 拉升涨幅过大", "1. 拉升涨幅很大")
    got = FC.changes_from_definitions(DUMP, new)
    assert FC.Change("measure", "有一种就算", 1) in got
    assert FC.Change("remove", "有一种就算", 2) in got and FC.Change("add", "有一种就算", 3) in got
    assert FC.Change("remove", "辅证", 1) in got and FC.Change("add", "辅证", 1) in got     # 原地改字当删一加一
    assert FC.changes_from_definitions("跌到低位", DUMP)[0] == FC.Change("add", "都要有", 1)


# ───────────────────────── 例图考题 ─────────────────────────

DAYS = ["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05", "2024-01-08",
        "2024-02-01", "2024-02-02", "2024-03-04", "2024-03-05"]


def _ev(end, dump, node="plateau", start=0):
    return SimpleNamespace(node_id=node, start_idx=start, end_idx=DAYS.index(end), dump=dump)


SPEC = SimpleNamespace(nodes=[SimpleNamespace(node_id="plateau",
                                              where=[("no_dump", lambda ev: not (ev.dump >= 0.7)),
                                                     ("calm", lambda ev: True)])])
DUMP_ROW = {"where": "plateau.no_dump", "from": [], "state": "from_choice 2026-11-16 急跌吃掉大半就作废" + CITE1}


def _exam(events, rows=(DUMP_ROW,), definition=DUMP):
    return FC.exam(parse_definition(definition), DUMP_ID, _mapping(rows), lambda symbol: (SPEC, events, DAYS))


def _verdicts(result):
    return [(x.example.symbol, x.verdict) for x in result.lines]


def test_exam_lists_missed_and_wrong_examples():
    """算的 AAA 那几天 dump 都不够线(认不出)、不算的 CCC 那天 dump 过线(认出了):两处都列出。"""
    events = [_ev("2024-01-03", 0.3), _ev("2024-01-05", 0.5), _ev("2024-02-02", 0.9), _ev("2024-03-04", 0.8)]
    got = _exam(events)
    assert _verdicts(got) == [("AAA", "missed"), ("BBB", "ok"), ("CCC", "wrong")]
    text = "\n".join(FC.exam_lines("派发", DUMP_ID, "new_step", got))
    assert "对不上 2 张（共 3 张例图）" in text
    assert "- 该认没认：例图（算）AAA 2024-01-03～2024-01-05——查了 3 天，一天都没认出" in text
    assert "- 不该认却认了：例图（不算）CCC 2024-03-04——认出的日子 1 天" in text
    assert "BBB 2024-02-01 起（查从起点起 20 个交易日）——认出的日子 2 天（查了 4 天），最早 2024-02-02" in text


def test_exam_all_matched_lists_nothing():
    events = [_ev("2024-01-04", 0.8), _ev("2024-02-02", 0.9), _ev("2024-03-04", 0.2)]
    got = _exam(events)
    assert _verdicts(got) == [("AAA", "ok"), ("BBB", "ok"), ("CCC", "ok")]
    assert "对不上 0 张" in "\n".join(FC.exam_lines("派发", DUMP_ID, "new_step", got))


def test_exam_without_events_is_unknown_not_ok():
    """不算的例图那天 node 上一个事件都没有:判不了,不当成对上。"""
    got = _exam([_ev("2024-01-04", 0.8), _ev("2024-02-02", 0.9)])
    assert _verdicts(got)[2] == ("CCC", "unknown")


def test_exam_uses_require_rows_and_skips_rows_citing_only_side_items():
    req = {"where": "plateau.calm", "from": [], "state": "by_session 2026-11-22 x"
           + f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」有一种就算 2，拿来要求"}
    side = {"where": "plateau.quiet", "from": [], "state": "by_session 2026-11-22 y"
            + f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」反证 1，拿来挡"}
    got = _exam([_ev("2024-01-04", 0.1), _ev("2024-02-02", 0.1), _ev("2024-03-04", 0.1)], rows=(req, side))
    assert _verdicts(got) == [("AAA", "ok"), ("BBB", "ok"), ("CCC", "wrong")]      # calm 恒过、拿来要求 = 恒认出
    assert got.skipped == ["账本里的条件 `plateau.quiet` 只引了 反证 1，不参与判是不是这个特征"]
    none = _exam([], rows=(side,))
    assert none.deciders == [] and none.lines == []


def test_exam_combines_must_and_one_kind_like_the_definition():
    """照定义的组合判:引到的「都要有」也要认出才算认出;app 只引了「都要有」的,也照它判(考 app 现在量的那几条)。"""
    must = {"where": "plateau.drop", "from": [], "state": "by_session 2026-11-22 要有下跌"
            + f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」都要有 1，拿来要求"}
    spec = SimpleNamespace(nodes=[SimpleNamespace(node_id="plateau", where=[
        ("no_dump", lambda ev: not (ev.dump >= 0.7)), ("drop", lambda ev: ev.dump > 0.2)])])
    events = [_ev("2024-01-04", 0.8), _ev("2024-02-02", 0.1), _ev("2024-03-04", 0.1)]
    both = FC.exam(parse_definition(DUMP), DUMP_ID, _mapping([DUMP_ROW, must]), lambda s: (spec, events, DAYS))
    assert _verdicts(both) == [("AAA", "ok"), ("BBB", "missed"), ("CCC", "ok")]
    alone = FC.exam(parse_definition(DUMP), DUMP_ID, _mapping([must]), lambda s: (spec, events, DAYS))
    assert [d.parts for d in alone.deciders] == [("都要有 1",)]
    assert _verdicts(alone) == [("AAA", "ok"), ("BBB", "missed"), ("CCC", "ok")]


def test_exam_reports_a_where_not_in_the_app():
    bad = {**DUMP_ROW, "where": "plateau.gone"}
    got = _exam([_ev("2024-01-04", 0.8)], rows=(bad,))
    assert got.problems == ["账本里的条件 `plateau.gone` 在 app 里找不到这条 where（要写成 node.where 名）"]
    assert {v for _, v in _verdicts(got)} == {"unknown"}


# ───────────────────────── 命令行 ─────────────────────────

def _script():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "feature_check.py"
    spec = importlib.util.spec_from_file_location("_ars_feature_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def ann(tmp_path):
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    op = lambda kind, oid, value: {"kind": kind, "id": oid, "base": None, "value": value}   # noqa: E731
    store.append_batch(cfg, [op("feature", DUMP_ID, {"id": DUMP_ID, "name": "派发", "definition": DUMP}),
                             op("pattern", "p", {"name": "p", "definition": "机构派发的不买"})])
    mdir = tmp_path / "new_step"
    mdir.mkdir()
    mfile = mdir / "mapping.yaml"
    mfile.write_text(yaml.safe_dump({"pattern": "p", "features": {}, "notes": NO_DUMP_NOTE,
                                     "session": {"conditions": [DUMP_ROW]}}, allow_unicode=True), encoding="utf-8")
    return SimpleNamespace(cfg=cfg, mfile=mfile, tmp=tmp_path)


EMPTY = SimpleNamespace(ids=lambda: [], get=lambda a: None)


def _run(ann, *argv, registry=EMPTY, runner=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = _script().main(["--mapping", f"p={ann.mfile}", *argv], cfg=ann.cfg, registry=registry, runner=runner)
    return code, buf.getvalue()


def test_cli_four_with_a_draft(ann):
    draft = ann.tmp / "def.txt"
    draft.write_text(DUMP.replace("辅证：", "3. 跳空跌破\n出处：f-pc-9「跳空」\n辅证："), encoding="utf-8")
    code, out = _run(ann, "four", "派发", "--draft", str(draft))
    assert code == 0, out
    assert "改动：加一条「有一种就算」（有一种就算 3）" in out
    assert "账本里的条件 `plateau.no_dump` 引了：有一种就算 1（拿来挡）" in out
    assert "变宽" in out and out.rstrip().endswith(_script().REREAD)


def test_cli_exam_runs_the_injected_app(ann):
    fake_mod = SimpleNamespace(__name__="fake")
    registry = SimpleNamespace(ids=lambda: [], get=lambda a: fake_mod if a == "new_step" else None)
    events = [_ev("2024-01-03", 0.3), _ev("2024-02-02", 0.9), _ev("2024-03-04", 0.8)]
    code, out = _run(ann, "exam", "w-pc-40", registry=registry,
                     runner=lambda mod, cfg: (lambda symbol: (SPEC, events, DAYS)))
    assert code == 0, out
    assert "## app `new_step`" in out and "对不上 2 张（共 3 张例图）" in out


def test_cli_four_for_a_feature_not_created_yet(ann, tmp_path):
    """要新建的特征(还不在标注里)照 --draft 跑:草稿当定义、全部条目算新加,名字照样找得到 mapping 说明与原话。"""
    draft = tmp_path / "new.txt"
    draft.write_text(DUMP, encoding="utf-8")
    adir = tmp_path / "annotations-without-the-feature"               # 一份还没有派发这个特征的标注
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "pattern", "id": "p", "base": None,
                              "value": {"name": "p", "definition": "机构派发的不买"}},
                             {"kind": "feature", "id": "w-pc-41", "base": None,
                              "value": {"id": "w-pc-41", "name": "出货", "definition": "就是派发的一种"}}])
    code, out = _run(SimpleNamespace(cfg=cfg, mfile=ann.mfile), "four", "派发", "--draft", str(draft))
    assert code == 0, out
    assert "# 四项核对：「派发」（新建）" in out
    assert "改动：加一条「都要有」（都要有 1）；加一条「有一种就算」（有一种就算 1）" in out
    assert "pattern `p` 的定义：\n  - 机构派发的不买" in out and "`plateau.no_dump` 提到「派发」" in out
    # 别的特征的定义写到它的列在 ①;草稿(它自己的定义)写到「派发」的不列
    assert "- 特征「出货」（w-pc-41）的定义：\n  - 第 1 行：就是派发的一种" in out and "（新建）的定义" not in out


def test_cli_unknown_feature_exits_1(ann):
    code, out = _run(ann, "four", "高位出货", "--add", "有一种就算")
    assert code == 1 and out.startswith("读不出：标注里没有叫「高位出货」的特征")


# ───────────────────────── 摘要的两节 ─────────────────────────


def test_digest_groups_by_feature_by_current_name_and_k6(env, capsys):
    """摘要「按特征分组」:没画框、没 map 的派发也成一组、带定义原文;上一轮叫「出货」、这一轮改叫「派发」,只认现在的
    名字——写着「出货」的那条 note 不再引用到它,而原话里标成原子的「出货」照名字历史认成派发、标出写的是旧名;
    定格之后又改名的,摘要照定格时的名字(名字历史也截到定格)。主动引用与自动匹配分开列,每处带记录种类与状态。
    「提到特征名、没引它任何一条的条件」:mapping 说明写着派发、账本不引它任何一条的列出。"""
    op = lambda kind, oid, value, base=None: {"kind": kind, "id": oid, "base": base, "value": value}   # noqa: E731
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "出货", "definition": DUMP}),
          op("pattern", "p", {"name": "p", "definition": "横盘后放量突破"}),
          _sample("s-pc-1", "AAA", D[10]), _rev_fb("f-pc-2", "AAA", D[11], note="这里是出货"))
    env.write_mapping(notes={"bo": "放量突破，机构派发的不买"})
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11], D[13]]})}
    _start(env, name="r1.json")
    session = _printed_session(capsys.readouterr().out)
    env.write_mapping(session=session, notes={"bo": "放量突破，机构派发的不买"})
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "派发", "definition": DUMP},
                  base=_rev(env, "feature", DUMP_ID)),
          _rev_fb("f-pc-3", "AAA", D[12], note="坐实派发"),
          _rev_fb("f-pc-4", "AAA", D[13], note="坐实出货", lines=[{"body": ["坐实", {"atom": "出货"}]}]))
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "高位派发", "definition": DUMP},
                  base=_rev(env, "feature", DUMP_ID)))
    digest = _digest(env, name="r2.json")

    sec = _section(digest, "按特征分组")
    assert f"### `{DUMP_ID}` 派发" in sec and "高位派发" not in sec and "f-pc-2" not in sec
    assert f"- 次数：样本上有它 0 个框；因它失败 2 条 feedback，还在买 1 条；sample 原话里说到 0 个 sample" in sec
    # 派发只在 feedback 原话里用到:定义原文在「定义」一节只在 feedback 里用到的那一组,这里写见上
    assert "- 定义：见上「定义」一节" in sec
    defs = _section(digest, "定义")
    elsewhere = defs[defs.index("只在 feedback 原话、negative sample 原话里用到的特征"):]
    assert f"- `{DUMP_ID}` 派发（用在：feedback 原话 2 处）\n  > 机构把股价拉上去赚了钱，在高位卖出离场" in elsewhere
    assert "还没对到 node 的特征：" not in defs and "还没对到 node 的特征（还没有 app）：" not in defs
    marked = sec[sec.index("- 主动引用（1 处）："):sec.index("- 自动匹配（1 处）：")]
    assert (f"  - feedback 原话 [AAA {D[13]}]({_link(D[13])}) f-pc-4 第 1 行第 1 处（`mention:f-pc-4/1/1`）「出货」（写的是旧名，现名「派发」）："
            "「坐实出货」；行首：没挂；`matched`") in marked
    auto = sec[sec.index("- 自动匹配（1 处）："):]
    assert (f"  - feedback 原话 [AAA {D[12]}]({_link(D[12])}) f-pc-3 第 1 行第 1 处（`mention:f-pc-3/1/1`）「派发」："
            "「坐实派发」；`unmatched`") in auto
    changes = _section(digest, "上一轮以来的变化")       # 改名本身一项;旧名的那条原子是改名之后才写的,不算一起换的
    assert (f"- feature `{DUMP_ID}`（派发）：`name`\n  - 改名：「出货」→「派发」；这个 pattern 里没有一起换字的主动引用"
            in changes)
    k6 = _section(digest, "提到特征名、没引它任何一条的条件")
    assert f"- `bo` 提到「派发」（{DUMP_ID}），没引它任何一条（清单里写 `cite:bo/{DUMP_ID}`）：" in k6
    assert "  - mapping 说明：放量突破，机构派发的不买" in k6


def test_digest_feature_section_lists_kinds_asides_mismatches_and_duplicates():
    """「按特征分组」一节只凭状态出(没比):每处写记录种类;负样本、盲看标记原话里的单列并写明主动引用还是自动匹配;
    重名的两条并成一组并另列;两种对不上各一行;一处引用都没有的行按行成组。"""
    from path2_web.annotation.revision import _digest_features
    feats = [_feature("w-pc-1", "放量"), _feature("w-upc-9", "放量"), _feature("w-pc-2", "派发", EXCLUDING)]
    pos = dict(_s("s-pc-5", "2024-01-08", "这里放量了"), members=["b-pc-9"])
    neg = dict(_s("s-pc-6", "2024-01-09", "放量", judgment="neg"), members=[])
    blind = dict(_fb("f-pc-4", "AAA", "2024-01-06", "放量", source="random"), answer="neg")
    plain = dict(_fb("f-pc-8", "AAA", "2024-01-07", "量不够"), lines=[{"body": ["量不够"]}])
    charts = [{"symbol": "AAA", "boxes": [_fbox("b-pc-9", "w-pc-2", attrs={"w-pc-1": False}, note="放量不够")],
               "samples": [pos, neg], "feedback": [blind, plain]},
              {"symbol": "CCC", "boxes": [], "samples": [], "feedback": [_fb("f-pc-3", "CCC", "2024-03-04", "坐实派发")]}]
    sec = "\n".join(_digest_features(_state(features=feats, definition="横盘后放量突破", charts=charts), "p", set()))
    assert "### `w-pc-1`、`w-upc-9` 放量（重名的几条并在这一组）" in sec
    assert "- 次数：样本上有它 0 个框；因它失败 0 条 feedback；sample 原话里说到 1 个 sample" in sec
    assert "- positive sample 收的框里属性标「否」（没有它）：b-pc-9" in sec
    assert "  - pattern 定义 第 1 行「放量」：「横盘后放量突破」" in sec
    assert "  - 框的 note b-pc-9（AAA 2024-01-02～2024-01-05） 第 1 行「放量」：「放量不够」" in sec
    assert "  - positive sample 原话 AAA 2024-01-08 s-pc-5 第 1 行第 1 处（`mention:s-pc-5/1/1`）「放量」：「这里放量了」" in sec
    aside = sec[sec.index("- 单列（negative sample 原话、盲看标记原话、题带出的作答，不进次数；2 处）："):]
    assert "  - 盲看标记原话 AAA 2024-01-06 f-pc-4 第 1 行第 1 处（`mention:f-pc-4/1/1`）自动匹配「放量」：「放量」" in aside
    assert "  - negative sample 原话 AAA 2024-01-09 s-pc-6 第 1 行第 1 处（`mention:s-pc-6/1/1`）自动匹配「放量」：「放量」" in aside
    assert "- feedback 原话 CCC 2024-03-04 f-pc-3 第 1 行第 1 处（`mention:f-pc-3/1/1`）「派发」：「坐实派发」；没比" in sec
    assert "#### `f-pc-8/1`（1 处）" in sec and "- AAA 2024-01-07 f-pc-8 第 1 行：「量不够」；行首：没挂；没比" in sec
    assert ("- AAA 2024-01-08 s-pc-5 的原话引用了「放量」，它收的框里没有直接框它、属性也没标「是」"
            "（属性标「否」：b-pc-9）") in sec
    assert ("- feedback 原话 CCC 2024-03-04 f-pc-3 第 1 行第 1 处（`mention:f-pc-3/1/1`）自动匹配「派发」；`w-pc-2` 派发 的定义「例图（不算）」有 "
            "CCC 2024-03-04") in sec
    assert "- 「放量」：`w-pc-1`、`w-upc-9`" in sec[sec.index("### 重名的特征"):]


def test_plan_check_needs_a_place_for_each_k6_item(env, capsys):
    """处理清单漏项:摘要 K6 那一节的每一处都要有去处(cite:<where>/<特征编号>,哪一段由会话定);mapping 说明在
    这一轮改掉了也照定格时的算(同摘要)。"""
    op = lambda kind, oid, value: {"kind": kind, "id": oid, "base": None, "value": value}   # noqa: E731
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "派发", "definition": DUMP}),
          _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping(notes={"bo": "放量突破，机构派发的不买"})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = env.round("p/r1.json")
    R.parent.mkdir(parents=True, exist_ok=True)
    before_path(R).write_bytes(mapping_mod.mapping_path(bo_only).read_bytes())
    _start(env, name="p/r1.json")
    env.write_mapping(session=_printed_session(capsys.readouterr().out), notes={"bo": "放量突破"})

    def plan(sec3):
        plan_marks.plan_path(R).write_text(
            "# 清单\n\n## 一、我这一版直接改\n1. 正样本\n<!-- @covers 1: s-pc-1 -->\n## 二、要你定\n"
            f"## 三、这一轮不改\n{sec3}\n## 出局清单\n<!-- @outbound -->\n<!-- @end -->\n", encoding="utf-8")
        return rc.check_plan("p", R, cfg=env.cfg, registry=env.registry, before_answers=True)

    out = plan("")
    assert any(f"没引它任何一条的 bo:没有去处" in p and f"cite:bo/{DUMP_ID}" in p for p in out.problems), out.problems
    out = plan(f"2. bo 只是提到派发\n<!-- @covers 2: cite:bo/{DUMP_ID} -->")
    assert not [p for p in out.problems if "cite:" in p], out.problems
    assert plan_marks.token_problem(f"cite:bo/{DUMP_ID}") is None
    assert plan_marks.token_problem("cite:bo/f-pc-1") is not None




def test_digest_points_out_places_of_one_feature_on_different_nodes():
    """反方向题对着同一个特征的各处引用出(R7,FU-V9 的触发):一个特征的几处引用挂在不同 node 上时,「按特征分组」那一组
    点出各处挂的 node,提醒看图是不是同一件事、两种样子就出反方向题;各处都挂同一个 node、或没挂 node 的不点。"""
    from path2_web.annotation.revision import _digest_features

    def fb(fid, day, node, word="持续放量"):
        line = {"body": [{"atom": word}, "太久"], "nodes": [{"node": node, "seen": [[day, day]]}] if node else []}
        return dict(_fb(fid, "AAA", day, f"{word}太久"), lines=[line])
    feats = [_feature("w-pc-1", "持续放量"), _feature("w-pc-2", "阴跌")]
    charts = [{"symbol": "AAA", "boxes": [], "samples": [],
               "feedback": [fb("f-pc-3", "2024-01-05", "step"), fb("f-pc-4", "2024-01-06", "new_plat"),
                            fb("f-pc-5", "2024-01-07", "step"), fb("f-pc-6", "2024-01-08", None),
                            fb("f-pc-7", "2024-01-09", "step", "阴跌"), fb("f-pc-8", "2024-01-10", "step", "阴跌")]}]
    sec = "\n".join(_digest_features(_state(features=feats, definition="横盘后突破", charts=charts), "p", set()))
    one = sec[sec.index("### `w-pc-1` 持续放量"):sec.index("### `w-pc-2` 阴跌")]
    assert ("- 各处挂的 node 不同：`step`（f-pc-3 第 1 行、f-pc-5 第 1 行）；`new_plat`（f-pc-4 第 1 行）。"
            "看图是不是同一件事；是两种样子就进第二段出反方向题，不自己拆开或合并") in one
    assert "挂的 node 不同" not in sec[sec.index("### `w-pc-2` 阴跌"):]
