"""特征定义的几样核对(path2_web/annotation/feature_checks.py)与它的命令行外壳(skill 脚本 feature_check.py),
以及摘要新加的「被点名的特征」「提到特征名、没引它任何一条的条件」两节。

只用合成数据:标注状态在测试里现造(命令行那几个写进临时标注目录),mapping 是内存里的样子或临时文件,app 是假的
(spec 只有 node 与 where、事件只有起止与字段),不读真实标注、不读行情。

钉住的要求(spec 第 12 节「让尺子量偏露出来的三件」「增删条目时的四项核对」、K6、摘要「被点名的特征」):
- 找名字取最长的那个:「平台交界放量」里不另算「放量」;
- 被点名的特征:pattern 定义、反馈 note、正样本 note 里出现名字的都列出、带定义原文;上一轮以来改过名的,改名前后
  两个名字都找得到;负样本 note、别的 pattern 不算;
- K6:no_dump 那种说明写着「机构已经派发获利」、条件行不引派发任何一条的,说明与那一行都列出;引了一条的不列;
  没有条目可引的特征、noted 行、mapping 已把它对到那个 node 的 node 说明不列;
- 四项核对 ④ 四种作用(加有一种就算 / 加都要有 / 加辅证或反证 / 改口径)各一例,宽窄判得对,删是加的反向;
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
    D, _buys, _digest, _finish, _printed_session, _rev, _sample, _save, _section, _start, env)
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


def _mapping(rows=(), notes=None, features=None, pattern="p", app="new_step"):
    return {"app": app, "pattern": pattern, "notes": notes or {}, "features": features or {},
            "session": {"conditions": [dict(r) for r in rows]}, "session_problem": None}


NO_DUMP_NOTE = {"plateau.no_dump": "机构已经派发获利(冲高后几天之内把阶跃涨幅吃掉大半)"}
NO_DUMP_ROW = {"where": "plateau.no_dump", "from": ["f-pc-90"],
               "state": "from_choice 2026-11-16 两轮之间用户定：「加一个 invalidation 的「高位派发」退出机制」"}


# ───────────────────────── 找名字 ─────────────────────────

def test_find_names_takes_the_longest_name():
    index = FC.name_index(FEATURES)
    assert [n for n, _ in FC.find_names("平台交界放量不够，放量也不够", index)] == ["平台交界放量", "放量"]
    assert FC.find_names("", index) == [] and FC.find_names(None, index) == []


# ───────────────────────── 被点名的特征 ─────────────────────────

def test_named_features_in_definition_feedback_and_positive_notes():
    charts = [{"symbol": "AAA", "boxes": [], "samples": [_s("s-pc-1", "2024-01-08", "底部平稳以后才买"),
                                                         _s("s-pc-2", "2024-01-09", "放量但派发", judgment="neg")],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "08-01 后持续阴跌，坐实派发"),
                            _fb("f-pc-4", "AAA", "2024-01-06", "派发", pattern="q")]}]
    got = {n.fid: n for n in FC.named_features(_state(charts=charts), "p")}
    assert set(got) == {DUMP_ID, "w-pc-19", "w-pc-8"}           # 负样本、别的 pattern 的反馈不算
    assert got[DUMP_ID].places == (("pattern 定义", "派发"), ("f-pc-3", "派发"))
    assert got[DUMP_ID].definition == DUMP and got[DUMP_ID].old_names == ()
    assert got["w-pc-19"].places == (("pattern 定义", "放量"),)
    assert got["w-pc-8"].places == (("s-pc-1", "底部平稳"),)


def test_named_features_find_both_names_after_a_rename():
    """改名前后的名字都找得到:两轮前叫「出货」、上一轮叫「高位出货」、现在叫「派发」,三种写法的 note 都点到它
    (改名早于上一轮定格的也找)。"""
    older = _state(features=[_feature(DUMP_ID, "出货", DUMP)])
    prev = _state(features=[_feature(DUMP_ID, "高位出货", DUMP)])
    charts = [{"symbol": "AAA", "boxes": [], "samples": [],
               "feedback": [_fb("f-pc-3", "AAA", "2024-01-05", "这里是出货"),
                            _fb("f-pc-4", "AAA", "2024-01-06", "这里是高位出货"),
                            _fb("f-pc-5", "AAA", "2024-01-08", "这里是派发")]}]
    now = _state(features=[_feature(DUMP_ID, "派发", DUMP)], definition="横盘后突破", charts=charts)
    (n,) = FC.named_features(now, "p", [older, prev])
    assert (n.fid, n.name, n.old_names) == (DUMP_ID, "派发", ("出货", "高位出货"))
    assert n.places == (("f-pc-3", "出货"), ("f-pc-4", "高位出货"), ("f-pc-5", "派发"))
    assert FC.named_features(now, "p") and FC.named_features(now, "p")[0].places == (("f-pc-5", "派发"),)


# ───────────────────────── K6 ─────────────────────────

def test_k6_lists_no_dump_note_and_row_without_a_cite():
    """no_dump 的说明写着「机构已经派发获利」、条件行不引派发的任何一条:说明和那一行都列出。"""
    (hit,) = FC.unlinked_mentions(FEATURES, _mapping([NO_DUMP_ROW], NO_DUMP_NOTE))
    assert (hit.where, hit.fid, hit.name) == ("plateau.no_dump", DUMP_ID, "派发")
    assert [w for w, _ in hit.sources] == ["账本第 1 行", "mapping 说明"]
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
    # where 为 none 的条件行只看自己
    none_row = {"where": "none", "from": ["f-pc-1"], "state": "pending 2026-11-22 派发的不买"}
    (hit,) = FC.unlinked_mentions(FEATURES, _mapping([none_row]))
    assert (hit.label, hit.token) == ("none（账本第 1 行）", f"cite:none/{DUMP_ID}")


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
    assert "前提不成立" in flips and "账本第 1 行 `plateau.calm` 引了 反证 1" in flips


def test_four_checks_lists_uses_words_and_samples():
    cited = {**NO_DUMP_ROW, "where": "plateau.dump2", "state": "by_session 2026-11-22 急跌就不买" + CITE1}
    quote = {"where": "none", "from": ["f-pc-1"], "state": "noted 2026-11-22 两轮之间用户定：「派发必须伴随下跌迹象」"}
    rep = _four([FC.Change("remove", "有一种就算", 1)], rows=[NO_DUMP_ROW, cited, quote], notes=NO_DUMP_NOTE)
    uses = "\n".join(rep.uses)
    assert "pattern `p` 的定义：\n  - 横盘后放量突破，机构派发的不买" in uses
    assert "账本第 2 行 `plateau.dump2`（by_session）引了：有一种就算 1（拿来挡，正是这次删、改口径的那一条）" in uses
    assert "提到它、没引它任何一条的" in uses and "`plateau.no_dump` 提到「派发」" in uses
    words = "\n".join(rep.words)
    assert "反馈 f-pc-3（p，AAA 2024-01-05）：坐实派发" in words and "f-pc-4" not in words
    assert "样本 s-pc-1（p，AAA 2024-01-08）：放量以后派发" in words
    assert "账本第 1 行 `plateau.no_dump` 2026-11-16 用户原话：「加一个 invalidation 的「高位派发」退出机制」" in words
    assert "账本第 3 行 `none` 2026-11-22 用户原话：「派发必须伴随下跌迹象」" in words
    # 删「有一种就算」变窄,拿来挡的条件 → 旧反馈;pattern 定义、K6 那几处没写怎么用 → 正样本与旧反馈都列
    samples = "\n".join(rep.samples)
    assert "pattern `p`：正样本、旧反馈" in samples and "正样本 s-pc-1 AAA 2024-01-08" in samples
    assert "s-pc-2" not in samples and "反馈 f-pc-3 AAA 2024-01-05" in samples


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
    side = {"where": "plateau.calm", "from": [], "state": "by_session 2026-11-22 y"
            + f"；2026-11-22 引特征条目（会话读出）：{DUMP_ID}「派发」反证 1，拿来挡"}
    got = _exam([_ev("2024-01-04", 0.1), _ev("2024-02-02", 0.1), _ev("2024-03-04", 0.1)], rows=(req, side))
    assert _verdicts(got) == [("AAA", "ok"), ("BBB", "ok"), ("CCC", "wrong")]      # calm 恒过、拿来要求 = 恒认出
    assert got.skipped == ["账本第 2 行 `plateau.calm` 只引了 反证 1，不参与判是不是这个特征"]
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
    assert got.problems == ["账本第 1 行 `plateau.gone` 在 app 里找不到这条 where（要写成 node.where 名）"]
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
    assert "账本第 1 行 `plateau.no_dump`（from_choice）引了：有一种就算 1（拿来挡）" in out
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
                              "value": {"name": "p", "definition": "机构派发的不买"}}])
    code, out = _run(SimpleNamespace(cfg=cfg, mfile=ann.mfile), "four", "派发", "--draft", str(draft))
    assert code == 0, out
    assert "# 四项核对：「派发」（新建）" in out
    assert "改动：加一条「都要有」（都要有 1）；加一条「有一种就算」（有一种就算 1）" in out
    assert "pattern `p` 的定义：\n  - 机构派发的不买" in out and "`plateau.no_dump` 提到「派发」" in out


def test_cli_unknown_feature_exits_1(ann):
    code, out = _run(ann, "four", "高位出货", "--add", "有一种就算")
    assert code == 1 and out.startswith("读不出：标注里没有叫「高位出货」的特征")


# ───────────────────────── 摘要的两节 ─────────────────────────


def test_digest_lists_named_features_with_both_names_and_k6(env, capsys):
    """摘要「被点名的特征」:没画框、没 map 的派发也列出、带定义原文;上一轮叫「出货」、这一轮改叫「派发」,两种写法的
    note 都点到它。「提到特征名、没引它任何一条的条件」:mapping 说明写着派发、账本不引它任何一条的列出。"""
    op = lambda kind, oid, value, base=None: {"kind": kind, "id": oid, "base": base, "value": value}   # noqa: E731
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "出货", "definition": DUMP}),
          op("pattern", "p", {"name": "p", "definition": "横盘后放量突破"}),
          _sample("s-pc-1", "AAA", D[10]), _rev_fb("f-pc-2", "AAA", D[11], note="这里是出货"))
    env.write_mapping(notes={"bo": "放量突破，机构派发的不买"})
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11]]})}
    _start(env, name="r1.json")
    session = _printed_session(capsys.readouterr().out)
    env.write_mapping(session=session, notes={"bo": "放量突破，机构派发的不买"})
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "派发", "definition": DUMP},
                  base=_rev(env, "feature", DUMP_ID)),
          _rev_fb("f-pc-3", "AAA", D[12], note="坐实派发"))
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    digest = _digest(env, name="r2.json")

    sec = _section(digest, "被点名的特征")
    assert f"- `{DUMP_ID}` 派发（以前叫「出货」，改名前后的名字都找了）：f-pc-2「出货」、f-pc-3「派发」" in sec
    assert "  > 机构把股价拉上去赚了钱，在高位卖出离场" in sec
    k6 = _section(digest, "提到特征名、没引它任何一条的条件")
    assert f"- `bo` 提到「派发」（{DUMP_ID}），没引它任何一条（清单里写 `cite:bo/{DUMP_ID}`）：" in k6
    assert "  - mapping 说明：放量突破，机构派发的不买" in k6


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


def test_digest_finds_names_from_rounds_before_the_last_one(env, capsys):
    """改名发生在第 1、2 轮之间:第 3 轮的摘要照样按第 1 轮时的名字找(读同一目录里更早的 round 文件)。"""
    op = lambda kind, oid, value, base=None: {"kind": kind, "id": oid, "base": base, "value": value}   # noqa: E731
    _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "出货", "definition": DUMP}),
          _sample("s-pc-1", "AAA", D[10]), _rev_fb("f-pc-2", "AAA", D[11], note="这里是出货"))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11]]})}
    for k, name in enumerate(("出货", "派发", "派发"), 1):
        if k == 2:
            _save(env, op("feature", DUMP_ID, {"id": DUMP_ID, "name": "派发", "definition": DUMP},
                          base=_rev(env, "feature", DUMP_ID)))
        _start(env, name=f"r{k}.json")
        env.write_mapping(session=_printed_session(capsys.readouterr().out))
        if k < 3:
            _finish(env, f"r{k}.json")
    sec = _section(_digest(env, name="r3.json"), "被点名的特征")
    assert f"- `{DUMP_ID}` 派发（以前叫「出货」，改名前后的名字都找了）：f-pc-2「出货」" in sec
