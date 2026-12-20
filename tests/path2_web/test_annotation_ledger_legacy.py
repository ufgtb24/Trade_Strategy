"""旧格式会话账本的识别与换快照(path2_web/annotation/ledger_legacy.py),以及一条命令的定格(path2_web/annotation/ledger.py)
在旧格式账本上的样子。新格式的账本见 test_annotation_ledger.py。

只用合成数据:mapping 写在临时目录(样子照旧账本:长 state、流式映射、折行的快照、嵌套的「」),定格用
test_annotation_revision 的假 app 与临时标注,不读真实标注、不读行情。固定句的样例在 fixtures/ledger_legacy.yaml。

钉住的要求:
- 每种固定句都认得出,取出的值对:出局核对、两轮之间的决定、逐天说的话、升级题(含更早没写组名的写法)、切法题的每种作答、
  同意不再作数、引特征条目、读法、出自特征、对着切法记录、读哪一段、node 改名(改过几次、又改回去的走到现在的名字)、
  旧反馈标准化;几样同在一行时互不混;
- 原话里的固定句、标志不算;不成对的「不遮后面真的固定句;写法对不上的旧行认不出;
- 引特征条目时特征、条目不在现在的定义里,拒写并说出有哪几条(新格式记条件也用这一套);
- 换快照只动快照那一块,别的行(连同别块里的注释、流式写法)逐字不动;会话段不在末尾、写法认不出时拒写;
- 写后校验不过(写坏、写错值、碰了别处)不落盘、不留临时文件;
- mapping 原有的问题(如 features 指向不存在的 node)不拦写入,写入不能让它变;
- 定格命令:存原样、写快照、核对;还没有 app 只定格;核对不过用原样恢复;从 round 文件补写快照;命令行外壳拒写时以 1
  退出、打印原因;
- 摘要「还没评的日子」把 from_choice、by_session 的行算作在 app 里的条件,noted 不算;
- 样例账本转成新形状后每一样的值;更早没写组名的升级题照 from 每条反馈各记一处。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger_legacy as L
from path2_web.annotation import ledger as N
from path2_web.annotation import note_lines
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _digest, _fb, _fb_all_parts, _ref, _sample, _save, _section, _start, env)

ROW1 = ('    - {where: bo.no_chase, from: [f-pc-1], state: "pending 2026-11-16 两轮之间用户定：「「上方有前高」针对的是阶跃」'
        '「我的本意是：不是近期最强势的走势」；图：AAA 2025-03-11；待下一轮实施"}')
ROW2 = '    - {where: bo.calm, from: [s-pc-2], state: "from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"}'
ROW3 = ('    - {where: bo.today, from: [f-pc-2, f-pc-4], state: "declined 2026-11-17 两轮之间用户说：「这两天「不算」放量不够」'
        '「后面能盖过前面」；AAA 2025-05-08、AAA 2025-05-09 记不算"}')
BASE = f"""# compare 用的 mapping(合成)
pattern: p
reference: bo    # 基准 node
features:
  w-pc-1: bo
notes:
  bo: 放量突破
session:
  snapshot:
    seen: {{pc: 12}}
    samples: [s-pc-1, s-pc-2, s-pc-3, s-pc-4, s-pc-5, s-pc-6, s-pc-7, s-pc-8, s-pc-9, s-pc-10,
      s-pc-11, s-pc-12]
    at: '2026-11-16'
  conditions:
{ROW1}
{ROW2}
{ROW3}
  # 原因标签
  tags:
    f-pc-1: unhandled
    f-pc-3: unhandled
  verdicts:
    f-pc-2: {{upheld: [], cleared: [2025-05-08, 2025-05-09]}}
"""


@pytest.fixture
def mp(tmp_path):
    """临时目录里一份 BASE 样子的 mapping 文件。"""
    p = tmp_path / "mapping.yaml"
    p.write_text(BASE, encoding="utf-8")
    return p


def _lines():
    return BASE.split("\n")


def _read(p) -> str:
    return Path(p).read_text(encoding="utf-8")


def _session(p) -> dict:
    return yaml.safe_load(_read(p))["session"]


def _no_tmp_left(p: Path):
    assert sorted(x.name for x in p.parent.iterdir() if x.name.endswith(".tmp")) == []


# ───────────────────────── 换快照 ─────────────────────────

SNAP = {"seen": {"pc": 20}, "samples": [], "at": "2026-11-18"}


def test_snapshot_replaces_only_the_snapshot_block(mp):
    msg = L.write_snapshot(mp, {"seen": {"pc": 20, "upc": 3}, "samples": ["s-pc-1", "s-pc-30"], "at": "2026-11-18"})
    assert "snapshot" in msg
    lines = _lines()
    s = lines.index("  snapshot:")
    expected = lines[:s + 1] + ["    seen: {pc: 20, upc: 3}", "    samples: [s-pc-1, s-pc-30]", "    at: '2026-11-18'"] \
        + lines[s + 5:]
    assert _read(mp) == "\n".join(expected)
    assert L.write_snapshot(mp, {"seen": {"pc": 20, "upc": 3}, "samples": ["s-pc-1", "s-pc-30"],
                                 "at": "2026-11-18"}) == "快照已经是这一份,没写"


def test_snapshot_added_where_missing(tmp_path):
    """会话段里没有快照:插在会话段开头;没有会话段:连 session: 加在文件末尾(末尾缺换行就补上)。"""
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("\n".join(_lines()[8:13]) + "\n", ""), encoding="utf-8")
    assert "snapshot" not in _session(p)
    L.write_snapshot(p, {"seen": {"pc": 1}, "samples": []})
    assert _read(p) == BASE.replace("\n".join(_lines()[9:13]) + "\n", "    seen: {pc: 1}\n    samples: []\n")

    head = "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}"
    p.write_text(head, encoding="utf-8")         # 末尾没有换行
    L.write_snapshot(p, {"seen": {"pc": 2}, "samples": ["s-pc-1"], "at": "2026-11-18"})
    assert _read(p) == head + "\nsession:\n  snapshot:\n    seen: {pc: 2}\n    samples: [s-pc-1]\n    at: '2026-11-18'\n"


def test_snapshot_leaves_comments_and_flow_blocks_of_other_parts(tmp_path):
    """别块里的注释、流式写法照留,快照块后面、下一块前面的注释行也照留;快照那一块里面的注释随它一起换掉(定格不能
    因为它停在半截)。"""
    p = tmp_path / "m.yaml"
    old_tags = "  tags:\n    f-pc-1: unhandled\n    f-pc-3: unhandled\n"
    text = BASE.replace(old_tags, "  tags: {f-pc-3: unhandled}   # 第 2 轮挂的\n").replace(
        "    seen: {pc: 12}\n", "    seen: {pc: 12}   # 上一轮\n").replace(ROW2, ROW2 + "  # 第 1 轮定的").replace(
        "  conditions:\n", "  # 下面按条件排\n  conditions:\n")
    p.write_text(text, encoding="utf-8")
    L.write_snapshot(p, SNAP)
    cut = "  conditions:"
    assert _read(p).split(cut)[1] == text.split(cut)[1]
    assert _read(p).split(cut)[0] == BASE.split("  snapshot:")[0] + (
        "  snapshot:\n    seen: {pc: 20}\n    samples: []\n    at: '2026-11-18'\n  # 下面按条件排\n")


@pytest.mark.parametrize("snap, pattern", [
    ({"seen": {"pc": -1}, "samples": []}, "快照形状不对"),
    ({**SNAP, "extra": 1}, "快照只能有"),
])
def test_bad_snapshot_refused_and_file_untouched(mp, snap, pattern):
    with pytest.raises(L.LedgerError, match=pattern):
        L.write_snapshot(mp, snap)
    assert _read(mp) == BASE
    _no_tmp_left(mp)


@pytest.mark.parametrize("text, pattern", [
    (BASE.replace("notes:\n  bo: 放量突破\n", "") + "notes:\n  bo: 放量突破\n", "不是 mapping.yaml 最后一个顶层键"),
    ("pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\nsession: {snapshot: {seen: {pc: 1}, samples: []}}\n", "块状"),
    (BASE.replace("    f-pc-3: unhandled", "     f-pc-3: unhandled"), "读不出|认不出|缩进"),
    ("pattern: [p\n", "读不出"),
])
def test_unrecognized_layout_refused(tmp_path, text, pattern):
    p = tmp_path / "m.yaml"
    p.write_text(text, encoding="utf-8")
    with pytest.raises(L.LedgerError, match=pattern):
        L.write_snapshot(p, SNAP)
    assert _read(p) == text


@pytest.mark.parametrize("breaker", ["bad_yaml", "wrong_value", "outside"])
def test_failed_post_write_check_is_not_written(mp, monkeypatch, breaker):
    """构造写后校验不过:渲染写坏、写出的值不对、改动落到别处——都不落盘、不留临时文件。"""
    if breaker == "bad_yaml":
        monkeypatch.setattr(L, "_snapshot_lines", lambda indent, snap: ["  snapshot:", '    seen: {pc: "x, samples: ['])
    elif breaker == "wrong_value":
        monkeypatch.setattr(L, "_snapshot_lines", lambda indent, snap: ["  snapshot:", "    seen: {pc: 21}", "    samples: []"])
    else:
        text = L._Edit.text
        monkeypatch.setattr(L._Edit, "text", lambda self: text(self).replace(ROW2, ROW2 + "  # 多出来的"))
    with pytest.raises(L.LedgerError, match="写后校验没过"):
        L.write_snapshot(mp, SNAP)
    assert _read(mp) == BASE
    _no_tmp_left(mp)


# 带 app 模块的校验

def _fake_mod(nodes=("bo",)):
    topo = SimpleNamespace(nodes=[SimpleNamespace(node_id=n) for n in nodes])
    specs = [SimpleNamespace(node_id=n, where=(), produced_by=None) for n in nodes]
    return SimpleNamespace(__name__="path2_apps.fake.dag_spec", load_params=lambda: None,
                           build_pattern=lambda p: SimpleNamespace(to_topology=lambda: topo, nodes=specs))


def test_existing_mapping_problem_does_not_block_and_must_not_change(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("  w-pc-1: bo", "  w-pc-1: zz"), encoding="utf-8")
    mod = _fake_mod()
    before = mapping_mod._read_one("fake", mod, path=p)
    assert before["problem"] == "node not in app fake: zz" and before["session_problem"] is None
    L.write_snapshot(p, {"seen": {"pc": 1}, "samples": []}, mod=mod)
    after = mapping_mod._read_one("fake", mod, path=p)
    assert after["problem"] == before["problem"] and after["session"]["snapshot"] == {"seen": {"pc": 1}, "samples": []}


# ───────────────────────── 识别固定句 ─────────────────────────
# 样例账本里每一行是当时的记账命令真写出来的;下面按 where(重名的 none 行另按 from)取那一行的 state。

SAMPLES = yaml.safe_load((Path(__file__).parent / "fixtures" / "ledger_legacy.yaml").read_text(encoding="utf-8"))["session"]


def _state(where: str, *ids: str) -> str:
    (row,) = [r for r in SAMPLES["conditions"] if r["where"] == where and set(ids) <= set(r["from"])]
    return row["state"]


def _got(state: str, *names: str) -> list:
    return [tuple(getattr(d, n) for n in names) for d in L.decisions(state)]


def test_sample_ledger_is_a_readable_old_ledger(tmp_path):
    """样例本身是读得出的旧账本:形状检查没问题、每一块认得出、转得成新形状;换快照照样行。"""
    assert mapping_mod._session_problem(SAMPLES) is None
    assert {L.head_of(r["state"]) for r in SAMPLES["conditions"]} <= set(L.HEADS)
    assert N.read_session(SAMPLES).legacy
    p = tmp_path / "m.yaml"
    text = (Path(__file__).parent / "fixtures" / "ledger_legacy.yaml").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    L.write_snapshot(p, SNAP)
    assert _read(p).split("  conditions:")[1] == text.split("  conditions:")[1]


def test_sample_ledger_converts_to_these_values():
    """样例转成新形状后每一样的值:条件(连同日期)、读法、标签、他说的每一处、待办、待迁移的自由文字。"""
    conv = N.read_session(SAMPLES).conversion
    by_session, user = conv.session["by_session"], conv.session["user"]

    def cite(item, use):
        return {"feature": "w-pc-40", "item": item, "use": use}
    assert by_session == {
        "conditions": {
            "bo.above": {"from": ["f-pc-6"], "at": "2026-11-18"},
            "bo.calm": {"from": ["s-pc-2"], "at": "2026-11-16"},
            "bo.no_dump": {"from": ["f-pc-2"], "at": "2026-11-22",
                           "reads": [cite("有一种就算 1", "block"), cite("有一种就算 1 / 口径 1", "block"),
                                     cite("都要有 1", "require")]},
            "bo.out": {"from": ["f-pc-1"], "at": "2026-11-18"},
            "step.long": {"from": ["f-pc-2", "f-pc-4"], "at": "2026-11-30", "segment": ["bo", "step"],
                          "lines": ["f-pc-2/1", "f-pc-4/1"], "sources": ["w-pc-41", "w-pc-40"],
                          "cuts": ["c-pc-1", "c-pc-2"]}},
        "readings": {"f-pc-2/3": {"mark": "2c834f", "text": "「持续阴跌」照派发第 2 种读，截到当天", "at": "2026-11-22"},
                     "s-pc-2/2": {"mark": "ea9133", "text": "「站稳」按收盘读", "at": "2026-11-22"}},
        "tags": {"f-pc-1": "unhandled", "f-pc-3": "unhandled"}}

    def said(value, quote, at, **more):
        return {"value": value, "quote": quote, "at": at, **more}
    twice, consent = "这两天「不算」放量不够」「后面能盖过前面", "用户同意不再作数（f-pc-9）：「这句是我引的」"
    assert user["places"] == {
        "counts f-pc-12": said("no", consent, "2026-11-18"), "counts f-pc-13": said("no", consent, "2026-11-18"),
        "days f-pc-1 2025-05-13": said("cleared", "以后这种别买", "2026-11-18"),
        "days f-pc-2 2025-05-08": said("cleared", twice, "2026-11-17"),
        "days f-pc-2 2025-05-09": said("cleared", twice, "2026-11-17"),
        "days f-pc-2 2025-05-12": said("cleared", "「阶跃放量不够」是一个 setback 毛病，好转了照样买", "2026-11-18"),
        "days f-pc-8 2025-02-03": said("cleared", "不算这条的错", "2026-11-18"),
        "days f-pc-9 2025-02-03": said("upheld", "还在阴跌", "2026-11-18"),
        "escalation i-pc-7": said("accept", None, "2026-11-18"),
        "escalation w-pc-3": said("hindsight", None, "2026-11-19"),
        "escalation f-pc-2/3": said("retranslate", None, "2026-11-20"),
        "escalation f-pc-11": said("mark", None, "2026-11-21", charts="AAA 2025-03-11、BBB 2025-04-01")}
    assert [(t["id"], t["what"].split("：")[0], t["quote"], t["at"], t.get("single_task")) for t in user["todos"]] == [
        ("t-1", "bo.no_chase", "「上方有前高」针对的是阶跃」「我的本意是：不是近期最强势的走势", "2026-11-16", None),
        ("t-2", "bo.spike", "以后「冲高回落」的先别买", "2026-11-18", None),
        ("t-3", "bo.fail", "冲高回落吃掉一半就算这次失败", "2026-11-18", None),
        ("t-4", "bo.tricky", L.decisions(_state("bo.tricky"))[0].quote, "2026-11-18", None),
        ("t-5", "bo.no_fall", "还在阴跌", "2026-11-18", None),
        ("t-6", "bo.cut", None, "2026-11-18", "cut"), ("t-7", "step.cut", None, "2026-11-30", "cut")]
    assert {t["when"] for t in user["todos"]} == {"next"}
    assert user["todos"][5]["what"] == "bo.cut：切法题：用户定为改切法；涉及 AAA 2025-01-07、BBB 2025-02-03"
    # 自由文字:会话自己的话不当现在的值;带他的话的进待迁移
    assert [(x["date"], x["text"]) for x in conv.to_migrate if x["where"] == "bo.above"] == [
        ("2026-11-21", "用户同意照收盘价算")]


def test_escalation_without_a_group_name_converts_per_feedback():
    """更早没写组名的升级题:照那一行的 from,每条反馈各记一处;同一处后写的盖先写的。"""
    row = {"where": "bo.x", "from": ["f-pc-1", "f-pc-2", "f-pc-4", "w-pc-3"],
           "state": "declined 2026-11-16 升级题：用户定为接受；2026-11-18 升级题（f-pc-2）：用户定为换个译法"}
    assert N.convert_legacy({"conditions": [row]}).session["user"]["places"] == {
        "escalation f-pc-1": {"value": "accept", "quote": None, "at": "2026-11-16"},
        "escalation f-pc-2": {"value": "retranslate", "quote": None, "at": "2026-11-18"},
        "escalation f-pc-4": {"value": "accept", "quote": None, "at": "2026-11-16"}}


def test_outbound():
    assert _got(_state("bo.out"), "kind", "date", "value", "quote") == [
        ("outbound", "2026-11-18", "setback", "跌回去站回来照样买"), ("outbound", "2026-11-19", "invalidation", None),
        ("outbound", "2026-11-20", "setback", "2026-11-17 两轮之间用户定：「别买」")]     # 原话里那句两轮之间不算


def test_between_with_charts_and_the_two_marks():
    assert _got(_state("bo.spike"), "kind", "date", "quote", "charts", "setback", "invalidation") == [
        ("between", "2026-11-18", "以后「冲高回落」的先别买", "AAA 2025-03-11", True, False)]
    assert _got(_state("bo.fail"), "kind", "quote", "charts", "setback", "invalidation") == [
        ("between", "冲高回落吃掉一半就算这次失败", None, False, True)]
    assert _got(ROW1, "quote", "charts", "setback", "invalidation") == [           # 原话连着几段
        ("「上方有前高」针对的是阶跃」「我的本意是：不是近期最强势的走势", "AAA 2025-03-11", False, False)]


def test_said_both_ways():
    assert _got(_state("none", "f-pc-8"), "kind", "value", "quote", "charts", "setback") == [
        ("said", "cleared", "不算这条的错", "BBB 2025-02-03", False)]
    assert _got(_state("bo.no_fall"), "kind", "value", "quote", "charts") == [
        ("said", "upheld", "还在阴跌", "CCC 2025-02-03")]
    assert _got(_state("bo.no_chase"), "kind", "value", "setback") == [("between", None, False), ("said", "cleared", True)]
    in_passing = ('declined 2026-11-17 两轮之间用户说：「不算」；AAA 2025-05-08 记不算；放量不够没被明说成失败，按 setback 理解，'
                  '不为这两天加条件')                      # 标志只认单独的一段,写在别的话中间的不算
    assert _got(in_passing, "setback") == [(False,)]


def test_marks_inside_quotes_do_not_count():
    """用户原话里出现固定句的开头、固定标志:识别只看原话以外。"""
    assert _got(_state("bo.today"), "quote", "setback") == [
        ("这两天「不算」放量不够」「后面能盖过前面", False), ("「阶跃放量不够」是一个 setback 毛病，好转了照样买", False)]
    (d,) = L.decisions(_state("bo.tricky"))
    assert (d.kind, d.setback, d.invalidation) == ("between", False, False)
    assert d.quote == "按 setback 理解；2026-11-17 出局核对：用户定为 invalidation；用户明说这样就算这次失败"


def test_escalation_four_answers_and_group_names():
    """升级题:四种答法;组名是旧反馈的 issue 名、特征编号、<反馈编号>/<行号>、反馈编号时都原样认回。"""
    assert _got(_state("bo.esc"), "kind", "date", "value", "ids", "charts") == [
        ("escalation", "2026-11-18", "accept", ("i-pc-7",), None),
        ("escalation", "2026-11-19", "hindsight", ("w-pc-3",), None),
        ("escalation", "2026-11-20", "retranslate", ("f-pc-2/3",), None),
        ("escalation", "2026-11-21", "mark", ("f-pc-11",), "AAA 2025-03-11、BBB 2025-04-01")]
    assert _got("declined 2026-11-16 升级题：用户定为接受", "kind", "date", "value", "ids") == [
        ("escalation", "2026-11-16", "accept", ())]


def test_consent():
    assert _got(_state("none", "f-pc-12"), "kind", "ids", "quote") == [
        ("consent", ("f-pc-12", "f-pc-13"), "用户同意不再作数（f-pc-9）：「这句是我引的」")]


def test_cut_answers():
    """切法题:每种作答、说的是哪一头;同一行里的「对着切法记录」另认。"""
    assert _got(_state("bo.cut"), "kind", "value", "end", "charts") == [
        ("cut", "change", None, "AAA 2025-01-07、BBB 2025-02-03")]
    assert _got(_state("step.cut"), "kind", "value", "end") == [
        ("cut", v, e) for v, e in (("intended", None), ("casual", "end"), ("keep", "end"), ("to:step", "start"),
                                   ("separate", None), ("prevail:c-pc-1", None), ("prevail:f-pc-2/2", None),
                                   ("absent", None), ("merge", None), ("text_dates", None))]
    assert [(r.ids, r.nodes) for r in L.cut_refs(_state("step.cut"))] == [(("c-pc-2",), ("step",))]


def test_cites_and_readings_in_one_row():
    """引特征条目与读法同在一行:各认各的,不混进 decisions;谁认的、拿来挡还是要求、口径都取得出。"""
    state = _state("bo.no_dump")
    assert [(c.date, c.fid, c.name, c.part, c.measure, c.use, c.by) for c in L.cites(state)] == [
        ("2026-11-22", "w-pc-40", "派发", "有一种就算 1", None, "block", "session"),
        ("2026-11-22", "w-pc-40", "派发", "有一种就算 1 / 口径 1", 1, "block", "session"),
        ("2026-11-22", "w-pc-40", "派发", "都要有 1", None, "require", "user")]
    mark = note_lines.line_mark("3. 2023-01-13 后持续阴跌")
    assert [(r.date, r.fid, r.line, r.mark, r.text) for r in L.readings(state)] == [
        ("2026-11-22", "f-pc-2", 3, mark, "「持续阴跌」照派发第 2 种读，截到当天")]
    assert L.decisions(state) == []
    assert [(r.fid, r.line) for r in L.readings(_state("bo.calm"))] == [("s-pc-2", 2)]          # 样本的 note 也能记
    assert _got(_state("bo.calm"), "kind", "value") == [("outbound", "setback")]


def test_feature_sources_cut_refs_and_reads_in_one_row():
    state = _state("step.long")
    assert [(a.date, a.fid, a.name, a.part, a.by) for a in L.feature_sources(state)] == [
        ("2026-11-30", "w-pc-41", "持续阴跌", None, "session"), ("2026-11-30", "w-pc-40", "派发", None, "session"),
        ("2026-11-30", "w-pc-40", "派发", "有一种就算 2", "session"),
        ("2026-11-30", "w-pc-40", "派发", "有一种就算 1 / 口径 1", "user")]
    assert [(r.date, r.ids, r.nodes) for r in L.cut_refs(state)] == [("2026-11-30", ("c-pc-1", "c-pc-2"), ("bo", "step"))]
    assert [(r.date, r.nodes, r.lines) for r in L.reads(state)] == [
        ("2026-11-30", ("bo",), (("f-pc-2", 1),)), ("2026-11-30", ("bo", "step"), ()),
        ("2026-12-01", ("step",), (("f-pc-2", 1), ("f-pc-4", 1)))]
    assert L.decisions(state) == [] and L.cites(state) == []


def test_renames_follow_to_the_current_name():
    """顺着改过几次的走到最后的名字;改回去的按后记的算。"""
    said = _state("plat")
    assert [(r.date, r.old, r.new) for r in L.renames_in(said)] == [
        ("2026-11-28", "old_plat", "plat"), ("2026-11-29", "plat", "base"), ("2026-11-30", "base", "plat"),
        ("2026-12-01", "plat", "base")]

    def upto(n):
        return L.renames({"conditions": [{"where": "plat", "from": [], "state": "；".join(said.split("；")[:n])}]})
    assert upto(1) == {"old_plat": "plat"} and upto(2) == {"old_plat": "base", "plat": "base"}
    assert upto(3) == {"old_plat": "plat", "base": "plat"} and upto(4) == L.renames(SAMPLES) == {"old_plat": "base", "plat": "base"}
    assert L.current_node("old_plat", L.renames(SAMPLES)) == "base" and L.current_node("bo", L.renames(SAMPLES)) == "bo"


def test_standardizations():
    table = "outputs/rounds/new_step/2026-12-01.standardize.json"
    assert [(s.date, s.batch, s.table, s.answers) for s in L.standardizations_in(_state("none", "s-pc-2"))] == [
        ("2026-12-01", "pc-20261201T080000.000Z-12", table, "1 阴跌：是，统一成「持续阴跌」；2 放量太久：不是")]
    assert [s.answers for s in L.standardizations_in(
        "noted 2026-12-01 旧反馈换成新写法：批次 pc-20261201T080000.000Z-12；表 x.json")] == [None]


@pytest.mark.parametrize("recognize, sentence", [
    (L.cites, "引特征条目（会话读出）：w-pc-40「派发」有一种就算 1，拿来挡"),
    (L.readings, "读法（会话读出）：f-pc-2/1 #abcdef 读作：x"),
    (L.feature_sources, "出自特征 w-pc-41「持续阴跌」"),
    (L.cut_refs, "对着切法记录 c-pc-1（bo）"),
    (L.reads, "读哪一段：bo"),
    (L.renames_in, "node 改名：old_plat → plat"),
    (L.standardizations_in, "旧反馈换成新写法：批次 pc-20261201T080000.000Z-12；表 x"),
])
def test_sentences_quoted_by_the_user_are_not_recognized(recognize, sentence):
    """同样的字样写在行里认得出,出现在用户原话里不算。"""
    assert len(recognize(f"noted 2026-11-30 {sentence}")) == 1
    assert recognize(f"noted 2026-11-30 两轮之间用户定：「2026-11-30 {sentence}」") == []


def test_old_rows_recognized_only_with_the_fixed_sentence():
    """旧行兼容:写了「出局核对：用户定为」的认得出;只写「出局核对：」或只写「用户定为 invalidation」的认不出。"""
    assert [d.kind for d in L.decisions("from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读")] == \
        ["outbound"]
    assert L.decisions("from_definition 2026-11-16 出局核对：波动小原来从阶跃后第一天累计振幅、回不来") == []
    assert L.decisions("from_definition 2026-11-16 用户定为 invalidation（第 1 轮交报告后提出）") == []
    assert L.decisions("from_definition 2026-11-16 两轮之间（第 1 轮交报告后）用户提了四点") == []


def test_outbound_recognized_only_with_a_fixed_word():
    assert [d.value for d in L.decisions("from_choice 2026-11-18 出局核对：用户定为 invalidation，原话「从此不买」")] == \
        ["invalidation"]
    assert L.decisions("from_choice 2026-11-18 出局核对：用户定为 同意这个上限") == []
    assert L.decisions("from_choice 2026-11-18 出局核对：用户定为 setbackx") == []


def test_unpaired_open_quote_does_not_hide_later_sentences():
    """自由文字里多出来的「(没有成对的」)照原样,不遮它后面的字:后面的固定句照认。"""
    state = ("by_session 2026-11-16 门槛「先这样；2026-11-17 出局核对：用户定为 invalidation；"
             "2026-11-18 两轮之间用户定：「好」；用户明说这样就算这次失败")
    ds = L.decisions(state)
    assert [(d.kind, d.value) for d in ds] == [("outbound", "invalidation"), ("between", None)]
    assert ds[1].invalidation
    later_quote = "pending 2026-11-17 两轮之间用户定：「a」；他另说「x；按 setback 理解；用户明说这样就算这次失败；y」"
    (d,) = L.decisions(later_quote)                    # 标志只认原话以外单独的一段:后面引的话里的不算
    assert (d.setback, d.invalidation) == (False, False)
    later_quote = later_quote.replace("两轮之间用户定", "两轮之间用户说").replace("「a」", "「a」；AAA 2025-01-02 记不算")
    (d,) = L.decisions(later_quote)
    assert d.kind == "said" and not d.setback
    quoted = "by_session 2026-11-16 门槛「先这样；2026-11-18 两轮之间用户定：「用户明说这样就算这次失败」"
    (d,) = L.decisions(quoted)                         # 多出来的「后面,成对的原话照样遮掉
    assert d.kind == "between" and not d.invalidation


def test_old_atom_source_sentence_is_not_recognized():
    """按原子记的旧句子「出自原子「…」」不再认(现有账本里没有这种存量):它只是普通的字,也不当成出自特征。"""
    assert L.feature_sources("by_session 2026-11-30 门槛；2026-11-30 出自原子「持续阴跌」") == []
    assert not hasattr(L, "atom_sources")


# ───────────────────────── 查特征定义里的一条 ─────────────────────────

DUMP_DEF = """机构把股价拉上去赚了钱，在高位卖出离场
出处：f-pc-9「机构派发」
都要有：
1. 必须伴随下跌迹象
出处：f-pc-9「派发必须伴随下跌迹象」
有一种就算：
1. 几天之内快速、猛烈地跌回，吃掉拉升涨幅的大半
出处：f-pc-9「快速猛烈地跌回」
会话加：几天之内
口径 1：峰值钉在阶跃里，取阶跃内最高的实体顶
出处：f-pc-9「峰值钉在阶跃里」
2. 持续阴跌、回吐得多、没有支撑
出处：f-pc-9「持续阴跌」
反证：
1. 当天有稳住的迹象
出处：f-pc-9「稳住」"""
FEATURES = [{"id": "w-pc-40", "name": "派发", "definition": DUMP_DEF},
            {"id": "w-pc-8", "name": "底部平稳", "definition": "股票跌到长期相对低位"}]


def test_feature_item_by_name_or_id():
    """按名字或编号找得到,每段、口径都能指;写法里的空白可多可少。"""
    for key in ("派发", "w-pc-40"):
        for item, part in (("都要有 1", "都要有 1"), ("反证1", "反证 1"), ("有一种就算 1/口径 1", "有一种就算 1 / 口径 1")):
            assert L._feature_item(key, item, FEATURES) == ("w-pc-40", "派发", part)


@pytest.mark.parametrize("feature, item, pattern", [
    ("高位出货", "有一种就算 1", "没有叫「高位出货」的特征"),
    ("派发", "有一种就算 3", "现在的定义里没有「有一种就算 3」;有的是: 都要有 1、有一种就算 1、"
                            "有一种就算 1 / 口径 1、有一种就算 2、反证 1"),
    ("派发", "有一种就算 1 / 口径 2", "没有「有一种就算 1 / 口径 2」"),
    ("派发", "第 1 种", "条目要写成"),
    ("底部平稳", "都要有 1", "不是四段写法,没有条目可引"),
    ("w-pc-9", "都要有 1", "写进账本会认不回来"),                    # 特征名里带「」
    ("w-pc-10", "都要有 1", "半角双引号"),
])
def test_missing_feature_or_item_refused(feature, item, pattern):
    feats = [*FEATURES, {"id": "w-pc-9", "name": "他说「不行」", "definition": DUMP_DEF},
             {"id": "w-pc-10", "name": '他说"不行"', "definition": DUMP_DEF}]
    with pytest.raises(L.LedgerError, match=pattern):
        L._feature_item(feature, item, feats)


# ───────────────────────── 定格 ─────────────────────────

def _mapping_file(env, text: str) -> Path:
    p = mapping_mod.mapping_path(bo_only)          # 假 env 把它指到临时目录
    p.write_text(text, encoding="utf-8")
    return p


def test_freeze_saves_original_writes_snapshot_and_checks(env):
    _save(env, _sample("s-pc-1", "AAA", D[10]), _fb("f-pc-1", "AAA", D[20]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    rnd, msg = N.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert env.round().is_file() and rnd["prev"] == {"seen": {"pc": 12}, "samples": [f"s-pc-{i}" for i in range(1, 13)],
                                                     "at": "2026-11-16"}
    assert N.before_path(env.round()).read_text(encoding="utf-8") == BASE
    snap = _session(p)["snapshot"]
    assert snap == rnd["snapshot"]
    lines = _lines()
    s = lines.index("  snapshot:")
    new = _read(p).split("\n")
    assert new[:s + 1] == lines[:s + 1] and new[s + 4:] == lines[s + 5:]   # 只有快照那几行换了
    assert "# round 文件" in msg and "快照已写进" in msg and "原样存在" in msg
    _no_tmp_left(p)


def test_freeze_without_app_only_freezes(env):
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    rnd, msg = N.freeze_round("p", env.round(), no_app=True, cfg=env.cfg, registry=env.registry)
    assert rnd["app_id"] is None and env.round().is_file()
    assert not N.before_path(env.round()).exists() and "snapshot" in msg


def test_freeze_restores_original_when_check_fails(env, monkeypatch):
    """写快照时碰了别处:真的写进快照之后又改了一个标签(假装写入函数手滑)。快照本身对,只有「除快照外逐字没变」
    那一项抓得住它:核对不过,用原样恢复(逐字节相同)、报错;round 文件已在。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    real = L.write_snapshot

    def sloppy(path, snapshot, *, mod=None):
        msg = real(path, snapshot, mod=mod)
        text = Path(path).read_text(encoding="utf-8")
        assert yaml.safe_load(text)["session"]["snapshot"] == snapshot     # 快照确实写对了
        Path(path).write_text(text.replace("    f-pc-3: unhandled", "    f-pc-3: accepted"), encoding="utf-8")
        return msg
    monkeypatch.setattr(L, "write_snapshot", sloppy)
    with pytest.raises(L.LedgerError, match="除快照那一块以外有改动.*已用写之前的原样恢复"):
        N.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert p.read_bytes() == BASE.encode("utf-8") and env.round().is_file()
    assert N.before_path(env.round()).read_bytes() == BASE.encode("utf-8")


def test_freeze_refuses_before_freezing_when_snapshot_cannot_be_written(env):
    """会话段不在末尾:写不进快照,就连定格也不做(不留下定格了、快照却没写的半截)。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    text = BASE.replace("notes:\n  bo: 放量突破\n", "") + "notes:\n  bo: 放量突破\n"
    p = _mapping_file(env, text)
    with pytest.raises(L.LedgerError, match="还没定格.*最后一个顶层键"):
        N.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert not env.round().exists() and not N.before_path(env.round()).exists() and _read(p) == text


def test_write_round_snapshot_from_an_existing_round(env):
    """round 文件已在、快照没写进去(续跑):从 round 文件补写;再写一次不动文件。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    rnd = _start(env)
    msg = N.write_round_snapshot(env.round(), p)
    assert _session(p)["snapshot"] == rnd["snapshot"] and "快照已写进" in msg
    assert N.write_round_snapshot(env.round(), p) == "快照已经是这一份,没写"
    assert N.write_round_snapshot(env.round(), p, save_before=True) == "快照已经是这一份,没写"   # 重跑不存原样
    assert not N.before_path(env.round()).exists()


def test_write_round_snapshot_refuses_an_older_round(env):
    """这个 pattern 之后已经定格了新的一轮:不补写旧轮次的快照(会把账本里新一轮的快照换回去);最新那一轮照写。"""
    import shutil
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    _start(env)
    old = env.round().with_name("2026-11-18-1.json")
    newer = old.with_name("2099-01-01-1.json")
    shutil.copy(env.round(), newer)
    shutil.move(env.round(), old)
    before = _read(p)
    with pytest.raises(L.LedgerError, match="之后已经定格了新的一轮.*2099-01-01-1.json"):
        N.write_round_snapshot(old, p)
    assert _read(p) == before
    assert "快照已写进" in N.write_round_snapshot(newer, p)


# ───────────────────────── 摘要认开头词 ─────────────────────────

def test_report_counts_from_choice_and_by_session_as_in_app(env):
    _save(env, _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping(session={"conditions": [
        {"where": "bo.a", "from": ["f-pc-1"], "state": "from_choice 2026-11-18 出局核对：用户定为 setback"},
        {"where": "bo.b", "from": ["f-pc-1"], "state": "by_session 2026-11-18 门槛由正样本定"},
        {"where": "bo.c", "from": ["f-pc-1"], "state": "noted 2026-11-18 只记了用户的话"}]})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}
    _start(env)
    block = "\n".join(_fb_all_parts(_section(_digest(env), "issue"))["unjudged"])
    assert "  - 译出的条件：`bo.a`、`bo.b`；在你标的那几天：（这只股票没跑出逐天读数）" in block


# ───────────────────────── 命令行外壳 ─────────────────────────

def _script(name: str):
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_freeze_cli_exit_codes(monkeypatch, capsys):
    cli = _script("freeze")

    def refuse(pattern, round_path, *, no_app=False, **_kw):
        raise L.LedgerError("还没定格(没写 round 文件):会话段不是最后一个顶层键")
    monkeypatch.setattr(N, "freeze_round", refuse)
    assert cli.main(["p", "r.json"]) == 1
    out = capsys.readouterr().out
    assert out.startswith("定格没做成：还没定格") and out.rstrip().endswith(cli.REREAD)
    monkeypatch.setattr(N, "freeze_round", lambda pattern, round_path, *, no_app=False, **_kw: ({}, "快照已写进 x"))
    assert cli.main(["p", "r.json", "--no-app"]) == 0
    assert capsys.readouterr().out.startswith("快照已写进 x")


# 定格脚本 freeze.py:--annotation-dir 改指标注副本(重放与修的运行用),round 文件记代码版本

def _listing(d) -> dict:
    return {f.name: f.stat().st_size for f in Path(d).iterdir()}


def test_freeze_script_reads_only_the_redirected_annotation_dir(env, tmp_path, monkeypatch, capsys):
    """--annotation-dir(相对路径按当前目录):读的是给的那份——pattern q 只在那份里,读了配置里那份就会报「名字
    敲错了」;配置里那份一个文件不动。round 文件记下 skill 目录与会话侧代码各自的提交号。"""
    from path2_web import config
    from path2_web.annotation import revision, store
    _save(env, _sample("s-pc-1", "AAA", D[10]))                 # 配置里那份(当它是真标注)
    copy = tmp_path / "copy"
    copy.mkdir()
    store.append_batch({**env.cfg, "annotation_dir": str(copy)}, [_sample("s-pc-1", "BBB", D[10], pattern="q")])
    real_before = _listing(env.adir)
    monkeypatch.setattr(config, "load_config", lambda *a, **k: dict(env.cfg))
    monkeypatch.setattr(revision, "_registry", lambda: env.registry)
    monkeypatch.chdir(tmp_path)
    code = _script("freeze").main(["q", str(env.round()), "--no-app", "--annotation-dir", "copy"])
    out = capsys.readouterr().out
    assert code == 0, out
    rnd = json.loads(env.round().read_text(encoding="utf-8"))
    assert rnd["pattern"] == "q" and rnd["snapshot"]["samples"] == ["s-pc-1"] and rnd["snapshot"]["seen"] == {"pc": 1}
    assert _listing(env.adir) == real_before
    skill, session = rnd["code_version"]["skill"], rnd["code_version"]["session"]
    assert skill["dir"] == ".claude/skills/annotation-round" and session["dir"] == "path2_web"
    assert all(len(part["commit"]) == 40 and isinstance(part["dirty"], list) for part in (skill, session))


def test_freeze_script_refuses_a_missing_annotation_dir(env, tmp_path, monkeypatch, capsys):
    """给的目录不存在:不定格、不回落到配置里那份。"""
    called = []
    monkeypatch.setattr(N, "freeze_round", lambda *a, **k: called.append(k))
    code = _script("freeze").main(["p", str(env.round()), "--annotation-dir", str(tmp_path / "nope")])
    out = capsys.readouterr().out
    assert code == 1 and "定格没做成：改指的标注目录不存在" in out and not called and not env.round().exists()


def test_freeze_script_without_the_option_is_unchanged(tmp_path, monkeypatch, capsys):
    """不带 --annotation-dir:照旧不传 cfg(freeze_round 读配置里的标注目录),只多传代码版本。"""
    got = []
    monkeypatch.setattr(N, "freeze_round", lambda *a, **k: (got.append((a, k)), ({}, "ok"))[1])
    assert _script("freeze").main(["p", str(tmp_path / "r.json")]) == 0
    ((args, kw),) = got
    assert args == ("p", str(tmp_path / "r.json")) and kw["cfg"] is None and kw["no_app"] is False
    version = kw["code_version"]
    assert set(version) == {"skill", "session"} and version["skill"]["dir"] == ".claude/skills/annotation-round"
