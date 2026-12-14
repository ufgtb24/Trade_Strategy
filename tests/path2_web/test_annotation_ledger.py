"""会话账本的写入(path2_web/annotation/ledger.py)、一条命令的定格、抽看回答的写入。

只用合成数据:mapping 写在临时目录(样子照现有账本:长 state、流式映射、折行的快照、嵌套的「」),定格用
test_annotation_revision 的假 app 与临时标注,不读真实标注、不读行情。

钉住的要求:
- 每种操作写出的文本(快照、新加条件行、接着写、换开头词、标签、逐天判断、各种固定句),只有被碰的那一小块变了;
- 第一次在现有样子的账本上写,旧行逐字不动;
- 会话段不在末尾、写法认不出时拒写;非法开头词、非法标签、半角双引号、同一天两边都记、from 写成 issue 名,都拒写,
  原文件逐字不变;
- redefined 找不到用户同意的记录就拒写,账本里或本轮 .plan.md 里有就放行;
- 写后校验不过(写坏、写错值、碰了别处)不落盘、不留临时文件;
- mapping 原有的问题(如 features 指向不存在的 node)不拦写入,写入不能让它变;
- 固定句写进去后认得出(decisions),旧行里写法对得上的也认得出;
- 定格命令:存原样、写快照、核对;还没有 app 只定格;核对不过用原样恢复;从 round 文件补写快照;
- 抽看回答只改那一个买点;命令行外壳拒写时以 1 退出、打印原因;
- 改版报告把 from_choice、by_session 的行算作在 app 里的条件,noted 不算;
- 会话取的读法(票 05):记在 from 含那条反馈(或样本)的行上、只记行号和那一行的指纹(不抄原话),认得回来,和引特征
  条目同在一行时两样都认得出;那一行不存在、记录不在这个 pattern 里、接的行 from 不含它、自由文字里手拼,都拒写;
  命令行给 --round 时按定格时的标注取那一行。
- 行首新写法上的四样(票 20):出自特征、对着切法记录、读哪一段、node 改名,各自写得进、认得回来,和别的固定句同在
  一行时互不混;写法不对、对不上标注或 app 时照现行校验拒写、原文件逐字不变;自由文字里手拼拒写、原话里的同样字样
  不算;切法题的新作答(有意改、随手拨的、归哪个 node、单独一段、以哪处为准、否认的两种、原话日期就是起止)与说的是哪
  一头认得回来,新起的切法行要写成 <node>.cut;命令行的 source、cutref、reads、rename、cut --cuts 经 read_annotations
  读标注。出自特征记编号和写下时的名字,特征改名后按编号仍找得到、名字原样留着;按原子记的旧句子不再认;升级题的
  组名按特征成组写特征编号,atom:<原子的字> 不再收(票 07)。
"""
from __future__ import annotations

import datetime as dt
import difflib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger as L
from path2_web.annotation import plan_marks
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _cut, _fb, _fb_all_parts, _line, _lines_fb, _ref, _report, _sample, _save, _start, env)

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


def _with(replace: dict = None, insert: dict = None, delete=()) -> str:
    """BASE 换掉 / 插进 / 删掉几行之后的文本:replace {原行: 新行},insert {在这一行之前: [新行]},delete [原行]。"""
    out = []
    for l in _lines():
        out += (insert or {}).get(l, [])
        if l in delete:
            continue
        out.append((replace or {}).get(l, l))
    return "\n".join(out)


def _read(p) -> str:
    return Path(p).read_text(encoding="utf-8")


def _session(p) -> dict:
    return yaml.safe_load(_read(p))["session"]


def _changed(before: str, after: str) -> list:
    """原文件里被改动的行号(从 1 起;插入记在插入点)。"""
    out = []
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, before.split("\n"), after.split("\n")).get_opcodes():
        if tag != "equal":
            out += list(range(i1 + 1, max(i2, i1 + 1) + 1)) if tag != "insert" else [i1 + 1]
    return out


def _no_tmp_left(p: Path):
    assert sorted(x.name for x in p.parent.iterdir() if x.name.endswith(".tmp")) == []


# ───────────────────────── 每种操作写出的文本 ─────────────────────────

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


def test_add_condition_appends_one_canonical_row(mp):
    L.add_condition(mp, "bo.new", ["f-pc-5", "s-pc-3"], "unmeasured", "用户同意新加：前一天放量长阴", date="2026-11-18")
    row = '    - {where: bo.new, from: [f-pc-5, s-pc-3], state: "unmeasured 2026-11-18 用户同意新加：前一天放量长阴"}'
    assert _read(mp) == _with(insert={"  # 原因标签": [row]})


def test_append_keeps_where_and_from_bytes_and_can_change_head(mp):
    L.append_condition(mp, "按新词表重标", where="bo.calm", head="from_choice", date="2026-11-18")
    new = ROW2.replace('state: "from_definition', 'state: "from_choice')[:-2] + '；2026-11-18 按新词表重标"}'
    assert _read(mp) == _with(replace={ROW2: new})
    L.append_condition(mp, "第 3 轮实施", where="bo.no_chase", head="from_choice", date="2026-11-18")
    assert _session(mp)["conditions"][0]["state"].startswith("from_choice 2026-11-16 两轮之间用户定：「「上方")
    assert _session(mp)["conditions"][0]["state"].endswith("待下一轮实施；2026-11-18 第 3 轮实施")


def test_leading_date_written_by_session_is_not_doubled(mp):
    """会话在正文开头又写了一遍当天的日期:账本自己加日期,去掉重复的那个(只去开头、只去同一天)。"""
    L.append_condition(mp, "2026-11-18 第 3 轮实施", where="bo.calm", date="2026-11-18")
    assert _session(mp)["conditions"][1]["state"].endswith("；2026-11-18 第 3 轮实施")
    L.add_condition(mp, "bo.dated", ["f-pc-5"], "unmeasured", "2026-11-18 用户同意新加", date="2026-11-18")
    assert _session(mp)["conditions"][-1]["state"] == "unmeasured 2026-11-18 用户同意新加"
    L.append_condition(mp, "2026-11-17 那天说的", where="bo.dated", date="2026-11-18")   # 别的日期是内容,不动
    assert _session(mp)["conditions"][-1]["state"].endswith("；2026-11-18 2026-11-17 那天说的")
    L.append_condition(mp, "2026-11-18～11-20 那几天不算", where="bo.dated", date="2026-11-18")  # 日期连着字:内容
    assert _session(mp)["conditions"][-1]["state"].endswith("；2026-11-18 2026-11-18～11-20 那几天不算")


def test_append_rewrites_a_block_style_row_as_one_line(tmp_path):
    """写成多行块状的那一行被接着写时重写成标准的一行;别的行不动。"""
    p = tmp_path / "m.yaml"
    multi = ["    - where: bo.calm", "      from: [s-pc-2]",
             '      state: "from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"']
    p.write_text(BASE.replace(ROW2, "\n".join(multi)), encoding="utf-8")
    L.append_condition(p, "补一句", where="bo.calm", date="2026-11-18")
    assert _read(p) == _with(replace={ROW2: ROW2[:-2] + '；2026-11-18 补一句"}'})


def test_tags_set_replace_add_remove(mp):
    L.set_tag(mp, "f-pc-3", "hindsight")
    L.set_tag(mp, "f-pc-9", "accepted")
    assert _read(mp) == _with(replace={"    f-pc-3: unhandled": "    f-pc-3: hindsight"},
                              insert={"  verdicts:": ["    f-pc-9: accepted"]})
    assert L.set_tag(mp, "f-pc-9", "accepted") == "f-pc-9 已经挂着 accepted,没写"
    L.remove_tag(mp, "f-pc-9")
    L.remove_tag(mp, "f-pc-1")
    assert _read(mp) == _with(replace={"    f-pc-3: unhandled": "    f-pc-3: hindsight"},
                              delete=["    f-pc-1: unhandled"])
    L.remove_tag(mp, "f-pc-3")                        # 最后一条:整块去掉
    assert _read(mp) == _with(delete=["  tags:", "    f-pc-1: unhandled", "    f-pc-3: unhandled"])
    assert "tags" not in _session(mp)
    L.set_tag(mp, "f-pc-1", "unhandled")             # 再挂:按次序插回 verdicts 前面
    assert _read(mp) == _with(delete=["    f-pc-3: unhandled"])


def test_flow_style_block_is_rewritten_when_touched(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("  tags:\n    f-pc-1: unhandled\n    f-pc-3: unhandled\n", "  tags: {}\n"),
                 encoding="utf-8")
    L.set_tag(p, "f-pc-7", "for_tuning")
    assert _read(p) == BASE.replace("  tags:\n    f-pc-1: unhandled\n    f-pc-3: unhandled\n",
                                    "  tags:\n    f-pc-7: for_tuning\n")


def test_verdict_record_and_move(mp):
    L.record_verdict(mp, "f-pc-2", "不算", ["2025-05-12"])
    L.record_verdict(mp, "f-pc-6", "还算", ["2025-01-03", "2025-01-02"])
    assert _read(mp) == _with(
        replace={"    f-pc-2: {upheld: [], cleared: [2025-05-08, 2025-05-09]}":
                 "    f-pc-2: {upheld: [], cleared: [2025-05-08, 2025-05-09, 2025-05-12]}"}) \
        + "    f-pc-6: {upheld: [2025-01-02, 2025-01-03], cleared: []}\n"
    before = _read(mp)
    with pytest.raises(L.LedgerError, match="已经记在「不算」那边"):
        L.record_verdict(mp, "f-pc-2", "还算", ["2025-05-08"])
    assert _read(mp) == before
    L.record_verdict(mp, "f-pc-2", "还算", ["2025-05-08"], move=True)
    assert _session(mp)["verdicts"]["f-pc-2"] == {"upheld": [dt.date(2025, 5, 8)],
                                                  "cleared": [dt.date(2025, 5, 9), dt.date(2025, 5, 12)]}


# ───────────────────────── 固定句 ─────────────────────────

def test_outbound_and_cut_sentences_new_and_appended(mp):
    L.record_outbound(mp, "setback", where="bo.calm", quote="跌回去站回来照样买", how="改成只读当天", date="2026-11-18")
    assert _session(mp)["conditions"][1]["state"].endswith(
        "；2026-11-18 出局核对：用户定为 setback，原话「跌回去站回来照样买」；改成只读当天")
    L.record_outbound(mp, "invalidation", where="bo.max_wait", new=True, date="2026-11-18")
    L.record_cut(mp, "change", "AAA 2025-01-07、BBB 2025-02-03", where="bo.cut", new=True, from_ids=["f-pc-5"],
                 date="2026-11-18")
    rows = _session(mp)["conditions"]
    assert rows[3] == {"where": "bo.max_wait", "from": [],
                       "state": "from_choice 2026-11-18 出局核对：用户定为 invalidation"}
    assert rows[4] == {"where": "bo.cut", "from": ["f-pc-5"],          # 改切法:自动记成待实施
                       "state": "pending 2026-11-18 切法题：用户定为改切法；涉及 AAA 2025-01-07、BBB 2025-02-03"}
    with pytest.raises(L.LedgerError, match="已经有 where=bo.calm"):
        L.record_outbound(mp, "setback", where="bo.calm", new=True)
    with pytest.raises(L.LedgerError, match="加 --new"):
        L.record_outbound(mp, "setback", where="bo.typo")
    assert [d.kind for d in L.decisions(rows[1]["state"])] == ["outbound", "outbound"]
    d = L.decisions(rows[1]["state"])[1]
    assert (d.date, d.value, d.quote) == ("2026-11-18", "setback", "跌回去站回来照样买")
    assert [(d.kind, d.value, d.charts) for d in L.decisions(rows[4]["state"])] == \
        [("cut", "change", "AAA 2025-01-07、BBB 2025-02-03")]


def test_outbound_and_cut_switch_source_heads_to_from_choice(mp, tmp_path):
    """接在已有行后面:原行开头词是来源词(from_definition、by_session)的自动换成 from_choice;是去向词的不换;
    给了 head 照给的。新起一行照旧是 from_choice。"""
    L.record_outbound(mp, "setback", where="bo.calm", date="2026-11-18")               # ROW2 原是 from_definition
    assert L.head_of(_session(mp)["conditions"][1]["state"]) == "from_choice"
    L.record_outbound(mp, "invalidation", where="bo.no_chase", date="2026-11-18")       # ROW1 原是 pending:不换
    assert L.head_of(_session(mp)["conditions"][0]["state"]) == "pending"
    L.record_outbound(mp, "invalidation", where="bo.today", head="noted", date="2026-11-18")   # 给了 head 照给的
    assert L.head_of(_session(mp)["conditions"][2]["state"]) == "noted"
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("state: \"from_definition 2026-11-16 出局核对", "state: \"by_session 2026-11-16 出局核对"),
                 encoding="utf-8")
    L.record_cut(p, "keep", "AAA 2025-01-07", where="bo.calm", date="2026-11-18")
    state = _session(p)["conditions"][1]["state"]
    assert L.head_of(state) == "from_choice" and state.endswith("；2026-11-18 切法题：用户定为现在的切法对；涉及 AAA 2025-01-07")
    with pytest.raises(L.LedgerError, match="要改切法:记在 <node>.cut 行上"):      # 改切法落在别的行上:要明说去向
        L.record_cut(p, "change", "AAA 2025-01-07", where="bo.no_chase", date="2026-11-18")
    L.record_cut(p, "change", "AAA 2025-01-07", where="bo.no_chase", head="pending", date="2026-11-18")
    assert L.head_of(_session(p)["conditions"][0]["state"]) == "pending"


def test_oral_cut_for_one_place_can_be_noted(mp):
    """用户口头给某一处的切法、不愿去拨:between 新起 <node>.cut 行,给 --head noted 照记(不是待实施的改切法)。"""
    L.record_between(mp, "这一段应该算到 01-13", where="step.cut", charts="AAA 2025-01-13", new=True, head="noted",
                     date="2026-12-12")
    row = _session(mp)["conditions"][-1]
    assert row["where"] == "step.cut" and L.head_of(row["state"]) == "noted" and "待下一轮实施" not in row["state"]


def test_setback_flag_only_from_its_switch(mp):
    """「按 setback 理解」是固定标志:between、said 的 setback 开关生成,识别得出;自由文字里写它拒写;旧行里写在
    别的话中间的不算。"""
    L.record_between(mp, "这种冲高回落的以后别买", where="bo.spike", charts="AAA 2025-03-11", new=True,
                     setback=True, date="2026-11-18")
    state = _session(mp)["conditions"][-1]["state"]
    assert state == "pending 2026-11-18 两轮之间用户定：「这种冲高回落的以后别买」；图：AAA 2025-03-11；按 setback 理解；待下一轮实施"
    (d,) = L.decisions(state)
    assert d.kind == "between" and d.setback
    L.record_said(mp, "f-pc-1", "AAA", ["2025-05-12"], "不算", "以后这种别买", setback=True, date="2026-11-18")
    said = [d for d in L.decisions(_session(mp)["conditions"][0]["state"]) if d.kind == "said"]
    assert [d.setback for d in said] == [True]
    assert [d.setback for d in L.decisions(ROW1)] == [False]
    legacy = ('declined 2026-11-17 两轮之间用户说：「不算」；AAA 2025-05-08 记不算；放量不够没被明说成失败，按 setback 理解，'
              '不为这两天加条件')
    assert [d.setback for d in L.decisions(legacy)] == [False]
    text = _read(mp)
    with pytest.raises(L.LedgerError, match="固定句的开头「按 setback 理解」"):
        L.record_between(mp, "以后别买", where="bo.spike2", new=True, extra="按 setback 理解")
    with pytest.raises(L.LedgerError, match="按 setback 理解"):
        L.add_condition(mp, "bo.x", [], "noted", "这句按 setback 理解")
    assert _read(mp) == text


def test_between_sentence_new_row_and_on_existing_row(mp):
    L.record_between(mp, "以后「冲高回落」的先别买", where="bo.no_spike", charts="AAA 2025-03-11", new=True,
                     from_ids=["f-pc-7"], setback=True, date="2026-11-18")
    row = _session(mp)["conditions"][3]
    assert row == {"where": "bo.no_spike", "from": ["f-pc-7"],
                   "state": "pending 2026-11-18 两轮之间用户定：「以后「冲高回落」的先别买」；图：AAA 2025-03-11；"
                            "按 setback 理解；待下一轮实施"}
    L.record_between(mp, "改成看收盘", where="bo.calm", head="pending", date="2026-11-18")
    assert _session(mp)["conditions"][1]["state"] == (
        "pending 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘；"
        "2026-11-18 两轮之间用户定：「改成看收盘」；待下一轮实施")
    (d,) = L.decisions(row["state"])
    assert (d.kind, d.date, d.quote, d.charts, d.setback) == ("between", "2026-11-18", "以后「冲高回落」的先别买",
                                                             "AAA 2025-03-11", True)


def test_said_writes_verdict_and_quote_in_one_transaction(mp):
    """两轮之间的逐天判断:verdicts 和条件行一次写好;不算的新起 noted 行;还算的新起 pending 行要给拟改。"""
    before = _read(mp)
    L.record_said(mp, "f-pc-2", "AAA", ["2025-05-12"], "不算", "这天也不算", date="2026-11-18")
    after = _read(mp)
    rows = _session(mp)["conditions"]
    assert rows[2]["state"].endswith("；2026-11-18 两轮之间用户说：「这天也不算」；AAA 2025-05-12 记不算")
    assert [str(d) for d in _session(mp)["verdicts"]["f-pc-2"]["cleared"]] == ["2025-05-08", "2025-05-09", "2025-05-12"]
    assert len(_changed(before, after)) == 2          # 只动了那一行条件和那一条逐天判断

    L.record_said(mp, "f-pc-8", "BBB", ["2025-02-03"], "不算", "不算这条的错", new=True, date="2026-11-18")
    assert _session(mp)["conditions"][3] == {
        "where": "none", "from": ["f-pc-8"],
        "state": "noted 2026-11-18 两轮之间用户说：「不算这条的错」；BBB 2025-02-03 记不算"}
    with pytest.raises(L.LedgerError, match="proposal"):
        L.record_said(mp, "f-pc-9", "CCC", ["2025-02-03"], "还算", "还在阴跌", new=True)
    L.record_said(mp, "f-pc-9", "CCC", ["2025-02-03"], "还算", "还在阴跌", new=True, where="bo.no_fall",
                  proposal="跌破前低先不买", date="2026-11-18")
    row = _session(mp)["conditions"][4]
    assert row["state"] == ("pending 2026-11-18 两轮之间用户说还算：「还在阴跌」；CCC 2025-02-03 记还算；"
                            "拟改：跌破前低先不买（会话拟，未经用户同意）")
    (d,) = L.decisions(row["state"])
    assert (d.kind, d.value, d.quote, d.charts) == ("said", "upheld", "还在阴跌", "CCC 2025-02-03")
    (d,) = L.decisions(ROW3.split('state: "')[1][:-2])        # 旧行里连着两段原话的写法
    assert (d.kind, d.value, d.quote) == ("said", "cleared", "这两天「不算」放量不够」「后面能盖过前面")


def test_escalation_four_answers(mp):
    """升级题:句子里写明答的是哪个 issue(一行的 from 可能跨几个 issue);接在 from 有交集的每一行后面。"""
    L.record_escalation(mp, "i-pc-1", ["f-pc-2", "f-pc-4"], "accept", date="2026-11-18")
    assert _session(mp)["conditions"][2]["state"].endswith("；2026-11-18 升级题（i-pc-1）：用户定为接受")
    L.record_escalation(mp, "f-pc-1", ["f-pc-1"], "mark", charts="AAA 2025-03-11、BBB 2025-04-01", date="2026-11-18")
    assert _session(mp)["conditions"][0]["state"].endswith(
        "；2026-11-18 升级题（f-pc-1）：用户选去图上标（AAA 2025-03-11、BBB 2025-04-01）")
    with pytest.raises(L.LedgerError, match="--new"):
        L.record_escalation(mp, "i-pc-7", ["f-pc-11"], "hindsight")
    with pytest.raises(L.LedgerError, match="组名"):
        L.record_escalation(mp, "i pc", ["f-pc-2"], "accept")
    L.record_escalation(mp, "i-pc-7", ["f-pc-11", "f-pc-12"], "hindsight", where="bo", new=True, date="2026-11-18")
    with pytest.raises(L.LedgerError, match="head"):
        L.record_escalation(mp, "f-pc-13", ["f-pc-13"], "retranslate", where="bo.x", new=True)
    L.record_escalation(mp, "f-pc-13", ["f-pc-13"], "retranslate", where="bo.x", new=True, head="unmeasured",
                        date="2026-11-18")
    with pytest.raises(L.LedgerError, match="已经有 where=bo 的行.*--where 或 --row"):    # 新起的行 where 不能重名
        L.record_escalation(mp, "f-pc-14", ["f-pc-14"], "mark", charts="DDD 2025-01-02", where="bo", new=True)
    msg = L.record_escalation(mp, "f-pc-14", ["f-pc-14"], "mark", charts="DDD 2025-01-02", where="bo",
                              date="2026-11-18")       # 指明了那一行就接着写它,from 不含也接,说明里点出
    assert "from 不含 f-pc-14" in msg
    rows = _session(mp)["conditions"]
    assert [(r["where"], r["from"], r["state"]) for r in rows[3:]] == [
        ("bo", ["f-pc-11", "f-pc-12"], "declined 2026-11-18 升级题（i-pc-7）：用户定为这一类当天看不出"
                                       "；2026-11-18 升级题（f-pc-14）：用户选去图上标（DDD 2025-01-02）"),
        ("bo.x", ["f-pc-13"], "unmeasured 2026-11-18 升级题（f-pc-13）：用户定为换个译法")]
    got = [(d.ids, d.date, d.value, d.charts) for r in rows for d in L.decisions(r["state"]) if d.kind == "escalation"]
    assert got == [(("f-pc-1",), "2026-11-18", "mark", "AAA 2025-03-11、BBB 2025-04-01"),
                   (("i-pc-1",), "2026-11-18", "accept", None), (("i-pc-7",), "2026-11-18", "hindsight", None),
                   (("f-pc-14",), "2026-11-18", "mark", "DDD 2025-01-02"), (("f-pc-13",), "2026-11-18", "retranslate", None)]
    (d,) = L.decisions("declined 2026-11-16 升级题：用户定为接受")          # 旧写法(没写 issue)照认,ids 为空
    assert (d.kind, d.value, d.ids) == ("escalation", "accept", ())


def test_old_rows_recognized_only_with_the_fixed_sentence():
    """旧行兼容:写了「出局核对：用户定为」的认得出;只写「出局核对：」或只写「用户定为 invalidation」的认不出。"""
    assert [d.kind for d in L.decisions("from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读")] == \
        ["outbound"]
    assert L.decisions("from_definition 2026-11-16 出局核对：波动小原来从阶跃后第一天累计振幅、回不来") == []
    assert L.decisions("from_definition 2026-11-16 用户定为 invalidation（第 1 轮交报告后提出）") == []
    assert L.decisions("from_definition 2026-11-16 两轮之间（第 1 轮交报告后）用户提了四点") == []


# ───────────────────────── 拒写 ─────────────────────────

@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.add_condition(p, "bo.x", ["f-pc-1"], "from_def", "t"), "不在九个之内"),
    (lambda p: L.add_condition(p, "bo.x", ["f-pc-1"], "noted", '他说 "不买"'), "半角双引号"),
    (lambda p: L.add_condition(p, "bo.x", ["i-pc-1"], "noted", "t"), "不是 issue 名"),
    (lambda p: L.add_condition(p, "bo.calm", ["s-pc-2"], "noted", "t"), "已经有 where=bo.calm 的行"),
    (lambda p: L.add_condition(p, "bo.calm", ["f-pc-9"], "noted", "t"), "已经有 where=bo.calm 的行"),
    (lambda p: L.append_condition(p, "t", where="bo.calm", head="bogus"), "不在九个之内"),
    (lambda p: L.append_condition(p, "t", where="bo.nope"), "没有对得上的行"),
    (lambda p: L.set_tag(p, "f-pc-1", "bogus"), "不在六个之内"),
    (lambda p: L.set_tag(p, "f-pc-1", "redefined"), "找不到用户同意"),
    (lambda p: L.record_verdict(p, "f-pc-2", "upheld", ["2025-05-09"]), "同一天不能两边都记"),
    (lambda p: L.record_verdict(p, "f-pc-2", "不算", ["2025-13-01"]), "不是真实日期"),
    (lambda p: L.record_between(p, "原话「没收尾", where="bo.y", new=True), "不成对"),
    (lambda p: L.record_said(p, "f-pc-2", "AAA", ["2025-05-08"], "还算", "x"), "两边都记"),
    (lambda p: L.write_snapshot(p, {"seen": {"pc": -1}, "samples": []}), "快照形状不对"),
])
def test_bad_input_refused_and_file_untouched(mp, call, pattern):
    with pytest.raises(L.LedgerError, match=pattern):
        call(mp)
    assert _read(mp) == BASE
    _no_tmp_left(mp)


def test_append_to_one_word_state(tmp_path):
    """state 只有一个词(没写日期理由)的旧行:换开头词后接着写,不丢「；日期」。"""
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace('state: "from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"',
                              "state: unmeasured"), encoding="utf-8")
    L.append_condition(p, "量过只差门槛", where="bo.calm", head="for_tuning", date="2026-11-18")
    assert _session(p)["conditions"][1]["state"] == "for_tuning；2026-11-18 量过只差门槛"


def test_append_to_row_with_unknown_head_needs_a_new_head(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace('state: "from_definition 2026-11-16 出局', 'state: "old_word 2026-11-16 出局'),
                 encoding="utf-8")
    with pytest.raises(L.LedgerError, match="原来的开头词 'old_word'"):
        L.append_condition(p, "t", where="bo.calm")
    L.append_condition(p, "重标", where="bo.calm", head="from_choice", date="2026-11-18")
    assert _session(p)["conditions"][1]["state"].startswith("from_choice 2026-11-16 出局核对")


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
        L.set_tag(p, "f-pc-1", "accepted")
    assert _read(p) == text


@pytest.mark.parametrize("breaker", ["bad_yaml", "wrong_value", "outside"])
def test_failed_post_write_check_is_not_written(mp, monkeypatch, breaker):
    """构造写后校验不过:渲染写坏、写出的值不对、改动落到别处——都不落盘、不留临时文件。"""
    if breaker == "bad_yaml":
        monkeypatch.setattr(L, "_row_line", lambda indent, row: " " * indent + '- {where: "x, from: [}')
        call = lambda: L.add_condition(mp, "bo.x", ["f-pc-1"], "noted", "t")
    elif breaker == "wrong_value":
        monkeypatch.setattr(L, "_tag_line", lambda indent, fid, tag: " " * indent + f"{fid}: accepted")
        call = lambda: L.set_tag(mp, "f-pc-9", "hindsight")
    else:
        monkeypatch.setattr(L._Txn, "allowed", lambda self: [(0, 0)])
        call = lambda: L.set_tag(mp, "f-pc-9", "hindsight")
    with pytest.raises(L.LedgerError, match="写后校验没过"):
        call()
    assert _read(mp) == BASE
    _no_tmp_left(mp)


def test_many_writes_keep_old_rows_byte_for_byte(mp):
    """在现有样子的账本上写一串:旧的三行条件、嵌套「」的长 state、折行的快照以外,逐字不动。"""
    L.add_condition(mp, "bo.a", [], "by_session", "门槛由正样本定", date="2026-11-18")
    L.set_tag(mp, "f-pc-5", "for_tuning")
    L.record_verdict(mp, "f-pc-5", "不算", ["2025-01-02"])
    L.record_consent(mp, ["f-pc-3"], "这条不算了", new=True, date="2026-11-18")
    text = _read(mp)
    for line in [ROW1, ROW2, ROW3, "    f-pc-1: unhandled", "    f-pc-3: unhandled",
                 "    f-pc-2: {upheld: [], cleared: [2025-05-08, 2025-05-09]}", "notes:", "  bo: 放量突破",
                 "    samples: [s-pc-1, s-pc-2, s-pc-3, s-pc-4, s-pc-5, s-pc-6, s-pc-7, s-pc-8, s-pc-9, s-pc-10,"]:
        assert line in text.split("\n")
    assert text.startswith("\n".join(_lines()[:_lines().index(ROW3) + 1]))


# ───────────────────────── redefined 的把关 ─────────────────────────

PLAN_OK = """# 处理清单
## 一、我这一版直接改
1. 「理由」
<!-- @covers 1: f-pc-1 -->
## 二、要你定
2. 「定义放宽后这条还作数吗」
<!-- @covers 2: f-pc-3 -->
<!-- @redefined 2: f-pc-3 => 「定义改了，这条不算了」 -->
## 三、这一轮不改
没有
<!-- @outbound -->
<!-- @end -->
"""


def test_redefined_needs_a_consent_record(mp, tmp_path):
    with pytest.raises(L.LedgerError, match="找不到用户同意 f-pc-3"):
        L.set_tag(mp, "f-pc-3", "redefined")
    plan = tmp_path / "r.plan.md"
    plan.write_text(PLAN_OK, encoding="utf-8")
    assert "本轮清单第 2 题" in L.find_redefined_consent(_session(mp), "f-pc-3", plan)
    assert L.find_redefined_consent(_session(mp), "f-pc-1", plan) is None
    before = _read(mp)
    msg = L.set_tag(mp, "f-pc-3", "redefined", plan=plan, date="2026-11-18")
    assert _session(mp)["tags"]["f-pc-3"] == "redefined" and "本轮清单第 2 题" in msg and "from 不含" not in msg
    # 清单里的回答在同一次写入里记进账本(f-pc-3 没有条件行:新起 noted 行),从此只认账本
    assert _session(mp)["conditions"][-1] == {"where": "none", "from": ["f-pc-3"],
                                              "state": "noted 2026-11-18 用户同意不再作数（f-pc-3）：「定义改了，这条不算了」"}
    assert "账本 none 那一行" in L.find_redefined_consent(_session(mp), "f-pc-3")
    assert len(_changed(before, _read(mp))) == 2          # 只加了条件末尾一行、标签末尾一行

    plan.write_text(PLAN_OK.replace("<!-- @end -->\n", ""), encoding="utf-8")     # 标记写错:原样报出
    with pytest.raises(plan_marks.PlanMarkError, match="没有 @end"):
        L.set_tag(mp, "f-pc-1", "redefined", plan=plan)

    L.record_consent(mp, ["f-pc-1"], "这条按新定义不算了", date="2026-11-18")      # 接在 from 含它的那一行后面
    assert _session(mp)["conditions"][0]["state"].endswith("；2026-11-18 用户同意不再作数（f-pc-1）：「这条按新定义不算了」")
    L.set_tag(mp, "f-pc-1", "redefined")
    assert _session(mp)["tags"]["f-pc-1"] == "redefined"
    (d,) = [d for d in L.decisions(_session(mp)["conditions"][0]["state"]) if d.kind == "consent"]
    assert (d.ids, d.quote) == (("f-pc-1",), "这条按新定义不算了")


def test_redefined_from_plan_goes_onto_the_row_of_that_feedback(mp, tmp_path):
    """清单里同意的那几条反馈已有条件行:接在那一行后面;对得上的行不止一行时要 where 或 row 指明,不写。"""
    plan = tmp_path / "r.plan.md"
    plan.write_text(PLAN_OK.replace("f-pc-3", "f-pc-2"), encoding="utf-8")
    L.set_tag(mp, "f-pc-2", "redefined", plan=plan, date="2026-11-18")
    assert _session(mp)["conditions"][2]["state"].endswith("；2026-11-18 用户同意不再作数（f-pc-2）：「定义改了，这条不算了」")
    two = _read(mp).replace("from: [s-pc-2]", "from: [s-pc-2, f-pc-1]")
    mp.write_text(two, encoding="utf-8")
    plan.write_text(PLAN_OK.replace("f-pc-3", "f-pc-1"), encoding="utf-8")
    with pytest.raises(L.LedgerError, match="不止一行,用 --where 或 --row 指明"):
        L.set_tag(mp, "f-pc-1", "redefined", plan=plan)
    assert _read(mp) == two
    L.set_tag(mp, "f-pc-1", "redefined", plan=plan, where="bo.calm", date="2026-11-18")
    assert "用户同意不再作数（f-pc-1）" in _session(mp)["conditions"][1]["state"]


# ───────────────────────── 带 app 模块的校验 ─────────────────────────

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


# ───────────────────────── 定格 ─────────────────────────

def _mapping_file(env, text: str) -> Path:
    p = mapping_mod.mapping_path(bo_only)          # 假 env 把它指到临时目录
    p.write_text(text, encoding="utf-8")
    return p


def test_freeze_saves_original_writes_snapshot_and_checks(env):
    _save(env, _sample("s-pc-1", "AAA", D[10]), _fb("f-pc-1", "AAA", D[20]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    rnd, msg = L.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert env.round().is_file() and rnd["prev"] == {"seen": {"pc": 12}, "samples": [f"s-pc-{i}" for i in range(1, 13)],
                                                     "at": "2026-11-16"}
    assert L.before_path(env.round()).read_text(encoding="utf-8") == BASE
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
    rnd, msg = L.freeze_round("p", env.round(), no_app=True, cfg=env.cfg, registry=env.registry)
    assert rnd["app_id"] is None and env.round().is_file()
    assert not L.before_path(env.round()).exists() and "snapshot" in msg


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
        L.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert p.read_bytes() == BASE.encode("utf-8") and env.round().is_file()
    assert L.before_path(env.round()).read_bytes() == BASE.encode("utf-8")


def test_freeze_refuses_before_freezing_when_snapshot_cannot_be_written(env):
    """会话段不在末尾:写不进快照,就连定格也不做(不留下定格了、快照却没写的半截)。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    text = BASE.replace("notes:\n  bo: 放量突破\n", "") + "notes:\n  bo: 放量突破\n"
    p = _mapping_file(env, text)
    with pytest.raises(L.LedgerError, match="还没定格.*最后一个顶层键"):
        L.freeze_round("p", env.round(), cfg=env.cfg, registry=env.registry)
    assert not env.round().exists() and not L.before_path(env.round()).exists() and _read(p) == text


def test_write_round_snapshot_from_an_existing_round(env):
    """round 文件已在、快照没写进去(续跑):从 round 文件补写;再写一次不动文件。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    p = _mapping_file(env, BASE)
    rnd = _start(env)
    msg = L.write_round_snapshot(env.round(), p)
    assert _session(p)["snapshot"] == rnd["snapshot"] and "快照已写进" in msg
    assert L.write_round_snapshot(env.round(), p) == "快照已经是这一份,没写"
    assert L.write_round_snapshot(env.round(), p, save_before=True) == "快照已经是这一份,没写"   # 重跑不存原样
    assert not L.before_path(env.round()).exists()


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
        L.write_round_snapshot(old, p)
    assert _read(p) == before
    assert "快照已写进" in L.write_round_snapshot(newer, p)


# ───────────────────────── 改版报告认新开头词 ─────────────────────────

def test_report_counts_from_choice_and_by_session_as_in_app(env):
    _save(env, _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping(session={"conditions": [
        {"where": "bo.a", "from": ["f-pc-1"], "state": "from_choice 2026-11-18 出局核对：用户定为 setback"},
        {"where": "bo.b", "from": ["f-pc-1"], "state": "by_session 2026-11-18 门槛由正样本定"},
        {"where": "bo.c", "from": ["f-pc-1"], "state": "noted 2026-11-18 只记了用户的话"}]})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}
    _start(env)
    block = "\n".join(_fb_all_parts(_report(env))["unjudged"])
    assert "  - 译出的条件：`bo.a`、`bo.b`；在你标的那几天：（这只股票没跑出逐天读数）" in block


# ───────────────────────── 审查后补的 ─────────────────────────

def test_escalation_group_names_round_trip(mp):
    """按组升级(票 21):特征组(特征编号)、没有引用的一行 <反馈编号>/<行号>、共享标识、旧反馈的 issue 名,写进升级题
    的句子后由 decisions 认回同一个组名,和清单里的 escalate:<组名> 对得上;组名里有括号的拒写;按原子成组的旧写法
    atom:<原子的字> 不再收(D27:账本里没有这种存量),原文件不变。"""
    from path2_web.annotation import plan_marks
    for i, group in enumerate(("w-pc-3", "f-pc-2/3", "i-pc-9")):
        L.record_escalation(mp, group, ["f-pc-2"], "accept", date=f"2026-11-1{i}")
    found = [d.ids for r in _session(mp)["conditions"] for d in L.decisions(r["state"]) if d.kind == "escalation"]
    assert found == [("w-pc-3",), ("f-pc-2/3",), ("i-pc-9",)]
    toks = plan_marks.parse_plan(
        "## 一、我这一版直接改\n## 二、要你定\n1. 升级\n<!-- @covers 1: escalate:w-pc-3 escalate:f-pc-2/3 -->\n"
        "<!-- @defer 1: 下一轮 -->\n## 三、这一轮不改\n## 出局清单\n<!-- @outbound -->\n<!-- @end -->\n"
    ).items[1].tokens
    assert toks == tuple(f"escalate:{g[0]}" for g in found[:2])
    text = _read(mp)
    with pytest.raises(L.LedgerError, match="组名"):
        L.record_escalation(mp, "w-pc-3（大）", ["f-pc-2"], "accept")
    for old in ("atom:持续阴跌", "atom:放量、滞涨"):
        with pytest.raises(L.LedgerError, match="按原子成组的旧写法"):
            L.record_escalation(mp, old, ["f-pc-2"], "accept")
    assert _read(mp) == text


def test_escalation_on_two_adjacent_rows(tmp_path):
    """升级题命中相邻两行(difflib 把它们并成一个 replace):照写,只动这两行。"""
    p = tmp_path / "m.yaml"
    text = BASE.replace("from: [s-pc-2]", "from: [s-pc-2, f-pc-2]")
    p.write_text(text, encoding="utf-8")
    L.record_escalation(p, "i-pc-1", ["f-pc-2"], "accept", date="2026-11-18")
    rows = _session(p)["conditions"]
    assert [r["state"].endswith("；2026-11-18 升级题（i-pc-1）：用户定为接受") for r in rows] == [False, True, True]
    before, after = text.split("\n"), _read(p).split("\n")
    assert [i for i, (a, b) in enumerate(zip(before, after)) if a != b] == [15, 16] and len(before) == len(after)


@pytest.mark.parametrize("call", [
    lambda p: L.add_condition(p, "bo.x", ["f-pc-1"], "noted", "用户同意不再作数（f-pc-1）：「不算了」"),
    lambda p: L.append_condition(p, "2026-11-18 出局核对：用户定为 setback", where="bo.calm"),
    lambda p: L.append_condition(p, "升级题：用户定为接受", where="bo.calm"),
    lambda p: L.record_outbound(p, "setback", where="bo.calm", how="两轮之间用户定：「改」"),
    lambda p: L.record_outbound(p, "setback", where="bo.calm", how="用户明说这样就算这次失败"),
    lambda p: L.append_condition(p, "按 setback 理解", where="bo.calm"),
    lambda p: L.record_between(p, "x", where="bo.calm", extra="两轮之间用户说：「y」"),
    lambda p: L.record_between(p, "x", where="bo.calm", charts="AAA 2025-01-02 升级题"),
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "还算", "x", new=True, where="bo.y",
                            proposal="用户同意不再作数（f-pc-9）：「z」"),
])
def test_fixed_sentences_only_from_their_own_command(mp, call):
    """自由文字里写固定句的开头一律拒写(含手写一句「用户同意不再作数」去放行 redefined 的绕法)。"""
    with pytest.raises(L.LedgerError, match="固定句只能由专用的子命令写"):
        call(mp)
    assert _read(mp) == BASE
    with pytest.raises(L.LedgerError, match="找不到用户同意 f-pc-1"):
        L.set_tag(mp, "f-pc-1", "redefined")


def test_comments_block_edits_of_their_line_but_trailing_comment_lines_stay(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("    f-pc-3: unhandled", "    f-pc-3: unhandled   # 第 2 轮挂的"), encoding="utf-8")
    with pytest.raises(L.LedgerError, match="带注释.*先把注释挪"):
        L.set_tag(p, "f-pc-3", "hindsight")
    with pytest.raises(L.LedgerError, match="带注释"):
        L.remove_tag(p, "f-pc-3")
    L.set_tag(p, "f-pc-1", "hindsight")                  # 别的行照写,注释留着
    assert "    f-pc-3: unhandled   # 第 2 轮挂的" in _read(p).split("\n")

    p.write_text(BASE.replace(ROW2, ROW2 + "  # 第 1 轮定的"), encoding="utf-8")
    with pytest.raises(L.LedgerError, match="带注释"):
        L.append_condition(p, "t", where="bo.calm")

    tail = "      # 这条是第 1 轮挂的"                       # 条目末尾的注释行(比条目还深)
    text = BASE.replace("    f-pc-1: unhandled\n", "    f-pc-1: unhandled\n" + tail + "\n").replace(
        ROW3 + "\n", ROW3 + "\n      # 条件末尾的注释\n")
    p.write_text(text, encoding="utf-8")
    L.remove_tag(p, "f-pc-1")
    L.add_condition(p, "bo.z", [], "noted", "t", date="2026-11-18")
    out = _read(p).split("\n")
    assert tail in out and "    f-pc-1: unhandled" not in out
    assert out.index("      # 条件末尾的注释") == out.index(ROW3) + 2            # 新行加在注释之前,注释没丢


def test_said_new_without_session_writes_one_session_header(tmp_path):
    p = tmp_path / "m.yaml"
    head = "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n"
    p.write_text(head, encoding="utf-8")
    L.record_said(p, "f-pc-8", "BBB", ["2025-02-03"], "不算", "不算这条的错", new=True, date="2026-11-18")
    assert _read(p) == head + (
        "session:\n  conditions:\n"
        '    - {where: none, from: [f-pc-8], state: "noted 2026-11-18 两轮之间用户说：「不算这条的错」；BBB 2025-02-03 记不算"}\n'
        "  verdicts:\n    f-pc-8: {upheld: [], cleared: [2025-02-03]}\n")


def test_flow_verdicts_missing_a_key_still_written(tmp_path):
    """流式写法的逐天判断里别的反馈只写了一个键:整块重写时补全两个键,期望值照同一个算法算,不误拒。"""
    p = tmp_path / "m.yaml"
    p.write_text(BASE.replace("  verdicts:\n    f-pc-2: {upheld: [], cleared: [2025-05-08, 2025-05-09]}\n",
                              "  verdicts: {f-pc-2: {cleared: [2025-05-08]}}\n"), encoding="utf-8")
    L.record_verdict(p, "f-pc-6", "还算", ["2025-01-02"])
    assert _read(p).endswith("  verdicts:\n    f-pc-2: {upheld: [], cleared: [2025-05-08]}\n"
                             "    f-pc-6: {upheld: [2025-01-02], cleared: []}\n")


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_outbound(p, "同意这个上限", where="bo.calm"), "只能是 setback / invalidation"),
    (lambda p: L.record_outbound(p, "set back", where="bo.calm"), "只能是 setback / invalidation"),
    (lambda p: L.record_escalation(p, "i-pc-1", ["f-pc-2"], "mark", charts="AAA 2025-01-02（阶跃那天）"),
     "全角括号"),
    (lambda p: L.add_condition(p, "bo calm", [], "noted", "t"), "标识符"),
    (lambda p: L.add_condition(p, "bo.a.b", [], "noted", "t"), "标识符"),
    (lambda p: L.record_between(p, "x", where="冲高回落", new=True), "标识符"),
    (lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "还算", "x", new=True, where="bo.calm",
                             proposal="p"), "已经有 where=bo.calm"),
])
def test_choices_charts_and_where_are_restricted(mp, call, pattern):
    with pytest.raises(L.LedgerError, match=pattern):
        call(mp)
    assert _read(mp) == BASE


def test_outbound_recognized_only_with_a_fixed_word():
    assert [d.value for d in L.decisions("from_choice 2026-11-18 出局核对：用户定为 invalidation，原话「从此不买」")] == \
        ["invalidation"]
    assert L.decisions("from_choice 2026-11-18 出局核对：用户定为 同意这个上限") == []
    assert L.decisions("from_choice 2026-11-18 出局核对：用户定为 setbackx") == []


def test_ledger_cli_reports_missing_round_file(mp, tmp_path, capsys):
    cli = _script("ledger")
    assert cli.main(["p", "--mapping", str(mp), "snapshot", str(tmp_path / "nope.json")]) == 1
    out = capsys.readouterr().out
    assert out.startswith("没写：") and "nope.json" in out and out.rstrip().endswith(cli.REREAD)
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    assert cli.main(["p", "--mapping", str(mp), "snapshot", str(bad)]) == 1
    assert _read(mp) == BASE


# ───────────────────────── 抽看的回答 ─────────────────────────

def _pool(tmp_path) -> Path:
    doc = {"pattern": "p", "app": "a", "app_ver": "abc", "made": "2026-11-18",
           "scan": {"start": "2020-01-01", "end": "2025-12-31", "stocks": 10, "errors": 0, "buy_stocks": 3, "buy_days": 9},
           "excluded": {"annotated": 1, "sampled_before": 0},
           "samples": [{"symbol": s, "date": d, "link": f"http://x/#symbol={s}", "answer": None, "note": None}
                       for s, d in (("AAA", "2025-01-02"), ("BBB", "2025-02-03"))]}
    p = tmp_path / "pool" / "2026-11-18-abc.yaml"
    p.parent.mkdir(parents=True)
    p.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return p


def test_pool_answer_changes_only_that_buy_point(tmp_path):
    p = _pool(tmp_path)
    before = yaml.safe_load(_read(p))
    L.record_pool_answer(p, "BBB", "no", "阶跃太短，不像")
    after = yaml.safe_load(_read(p))
    before["samples"][1].update(answer="no", note="阶跃太短，不像")
    assert after == before
    for bad, pattern in ((("BBB", "nope", None), "yes / no / unsure"), (("BBB", "no", '他说 "不像"'), "半角双引号"),
                         (("ZZZ", "no", None), "没有 ZZZ")):
        with pytest.raises(L.LedgerError, match=pattern):
            L.record_pool_answer(p, *bad)
        assert yaml.safe_load(_read(p)) == before


# ───────────────────────── 命令行外壳 ─────────────────────────

def _script(name: str):
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_ledger_cli_writes_and_refuses(mp, capsys):
    cli = _script("ledger")
    assert cli.main(["p", "--mapping", str(mp), "--date", "2026-11-18", "verdict", "f-pc-2", "不算", "2025-05-12"]) == 0
    out = capsys.readouterr().out
    assert "f-pc-2 记了「不算」: 2025-05-12" in out and out.rstrip().endswith(cli.REREAD)
    text = _read(mp)
    assert cli.main(["p", "--mapping", str(mp), "tag", "f-pc-1", "bogus"]) == 1
    out = capsys.readouterr().out
    assert out.startswith("没写：标签 'bogus' 不在六个之内") and _read(mp) == text
    assert cli.main(["p", "--mapping", str(mp), "--date", "2026-11-18", "escalation", "--issue", "f-pc-1",
                     "--ids", "f-pc-1", "--answer", "accept"]) == 0
    assert _session(mp)["conditions"][0]["state"].endswith("；2026-11-18 升级题（f-pc-1）：用户定为接受")


def test_freeze_cli_exit_codes(monkeypatch, capsys):
    cli = _script("freeze")

    def refuse(pattern, round_path, *, no_app=False, **_kw):
        raise L.LedgerError("还没定格(没写 round 文件):会话段不是最后一个顶层键")
    monkeypatch.setattr(L, "freeze_round", refuse)
    assert cli.main(["p", "r.json"]) == 1
    out = capsys.readouterr().out
    assert out.startswith("定格没做成：还没定格") and out.rstrip().endswith(cli.REREAD)
    monkeypatch.setattr(L, "freeze_round", lambda pattern, round_path, *, no_app=False, **_kw: ({}, "快照已写进 x"))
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
    monkeypatch.setattr(L, "freeze_round", lambda *a, **k: called.append(k))
    code = _script("freeze").main(["p", str(env.round()), "--annotation-dir", str(tmp_path / "nope")])
    out = capsys.readouterr().out
    assert code == 1 and "定格没做成：改指的标注目录不存在" in out and not called and not env.round().exists()


def test_freeze_script_without_the_option_is_unchanged(tmp_path, monkeypatch, capsys):
    """不带 --annotation-dir:照旧不传 cfg(freeze_round 读配置里的标注目录),只多传代码版本。"""
    got = []
    monkeypatch.setattr(L, "freeze_round", lambda *a, **k: (got.append((a, k)), ({}, "ok"))[1])
    assert _script("freeze").main(["p", str(tmp_path / "r.json")]) == 0
    ((args, kw),) = got
    assert args == ("p", str(tmp_path / "r.json")) and kw["cfg"] is None and kw["no_app"] is False
    version = kw["code_version"]
    assert set(version) == {"skill", "session"} and version["skill"]["dir"] == ".claude/skills/annotation-round"


def test_pool_sample_cli_records_answer(tmp_path, capsys):
    p = _pool(tmp_path / "p")
    cli = _script("pool_sample")
    assert cli.main(["p", "--rounds-dir", str(tmp_path), "--answer", "AAA", "yes", "--note", "是这个样子"]) == 0
    out = capsys.readouterr().out
    assert "AAA 2025-01-02 记了 yes（是这个样子）" in out and "1. AAA 2025-01-02  是（是这个样子）" in out
    assert cli.main(["p", "--rounds-dir", str(tmp_path), "--answer", "AAA", "yes", "--note", 'a"b']) == 1
    assert yaml.safe_load(_read(p))["samples"][0]["note"] == "是这个样子"


def test_pool_sample_counts_cut_only_stocks_as_annotated(tmp_path):
    """抽看没标过的买点时,有这个 pattern 的切法记录的股票算标过(原子反馈 spec 第 3 节):只有切法记录、没有样本和
    反馈的也不抽;别的 pattern 的切法记录不算。"""
    from path2_web.annotation import store
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}

    def cut(oid, symbol, pattern):
        return {"kind": "annotated_cut", "id": oid, "base": None,
                "value": {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only",
                          "app_ver": "0123456789abcdef", "node": "bo", "seen": [["2025-01-02", "2025-01-03"]],
                          "end": "2025-01-06"}}
    store.append_batch(cfg, [cut("c-pc-1", "AAA", "p"), cut("c-pc-2", "BBB", "q"),
                             {"kind": "sample", "id": "s-pc-3", "base": None,
                              "value": {"id": "s-pc-3", "symbol": "CCC", "date": "2025-01-02", "pattern": "p",
                                        "judgment": "pos", "members": []}}])
    assert _script("pool_sample")._annotated_symbols(cfg, "p") == {"AAA", "CCC"}


# ───────────────────────── 两轮之间明说算失败(--invalidation) ─────────────────────────

def test_invalidation_flag_only_from_its_switch(mp):
    """between --invalidation 生成固定标志「用户明说这样就算这次失败」;和 --setback 只能给一个;自由文字里写它拒写。"""
    L.record_between(mp, "冲高回落吃掉一半就算这次失败", where="bo.spike", new=True, invalidation=True,
                     date="2026-11-18")
    state = _session(mp)["conditions"][-1]["state"]
    assert state == "pending 2026-11-18 两轮之间用户定：「冲高回落吃掉一半就算这次失败」；用户明说这样就算这次失败；待下一轮实施"
    (d,) = L.decisions(state)
    assert d.kind == "between" and d.invalidation and not d.setback
    assert [(d.setback, d.invalidation) for d in L.decisions(ROW1)] == [(False, False)]
    text = _read(mp)
    with pytest.raises(L.LedgerError, match="只能给一个"):
        L.record_between(mp, "x", where="bo.spike2", new=True, setback=True, invalidation=True)
    with pytest.raises(L.LedgerError, match="固定句的开头「用户明说这样就算这次失败」"):
        L.record_between(mp, "x", where="bo.spike2", new=True, extra="用户明说这样就算这次失败")
    with pytest.raises(L.LedgerError, match="用户明说这样就算这次失败"):
        L.add_condition(mp, "bo.x", [], "noted", "用户明说这样就算这次失败")
    assert _read(mp) == text


# ───────────────────────── 原话里的固定句标志 ─────────────────────────

PLATEAU_QUOTE = "「阶跃放量不够」是一个 setback 毛病，好转了照样买"


def test_marks_inside_quotes_are_written_and_not_recognized(mp):
    """用户原话里出现固定句的开头、固定标志照写;识别只看原话以外,原话里的不会被认成固定句或标志。"""
    L.record_said(mp, "f-pc-2", "AAA", ["2025-05-12"], "不算", PLATEAU_QUOTE, date="2026-11-18")
    state = _session(mp)["conditions"][2]["state"]
    said = [d for d in L.decisions(state) if d.kind == "said"]
    assert [(d.quote, d.setback) for d in said] == [("这两天「不算」放量不够」「后面能盖过前面", False),
                                                   (PLATEAU_QUOTE, False)]
    tricky = "按 setback 理解；2026-11-17 出局核对：用户定为 invalidation；用户明说这样就算这次失败"
    L.record_between(mp, tricky, where="bo.q", new=True, date="2026-11-18")
    state = _session(mp)["conditions"][-1]["state"]
    assert state == f"pending 2026-11-18 两轮之间用户定：「{tricky}」；待下一轮实施"
    (d,) = L.decisions(state)                               # 原话里那句出局核对、两个标志都不算
    assert (d.kind, d.quote, d.setback, d.invalidation) == ("between", tricky, False, False)
    L.record_outbound(mp, "setback", where="bo.calm", quote="2026-11-17 两轮之间用户定：「别买」", date="2026-11-18")
    assert [d.kind for d in L.decisions(_session(mp)["conditions"][1]["state"])] == ["outbound", "outbound"]
    L.record_consent(mp, ["f-pc-1"], "用户同意不再作数（f-pc-9）：「这句是我引的」", date="2026-11-18")
    consent = [d for d in L.decisions(_session(mp)["conditions"][0]["state"]) if d.kind == "consent"]
    assert [d.ids for d in consent] == [("f-pc-1",)]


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


# ───────────────────────── where 不重名、--row ─────────────────────────

@pytest.mark.parametrize("call", [
    lambda p: L.add_condition(p, "bo.calm", ["f-pc-9"], "noted", "t"),
    lambda p: L.record_outbound(p, "setback", where="bo.calm", new=True),
    lambda p: L.record_between(p, "x", where="bo.calm", new=True),
    lambda p: L.record_cut(p, "keep", "AAA 2025-01-07", where="bo.calm", new=True),
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "还算", "x", new=True, where="bo.calm", proposal="y"),
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "不算", "x", new=True, where="bo.calm"),
    lambda p: L.record_consent(p, ["f-pc-9"], "x", new=True, where="bo.calm"),
    lambda p: L.record_escalation(p, "i-pc-9", ["f-pc-9"], "accept", new=True, where="bo.calm"),
])
def test_new_row_where_must_not_repeat(mp, call):
    with pytest.raises(L.LedgerError, match="已经有 where=bo.calm 的行.*用 --where 或 --row 指明"):
        call(mp)
    assert _read(mp) == BASE


def test_none_rows_may_repeat_but_not_with_the_same_from(mp):
    """没点 node 的 none 是占位:几行都写它不算重名;where、from 都一样的仍拒(同一条条件只占一行)。"""
    L.record_consent(mp, ["f-pc-8"], "不算了", new=True, date="2026-11-18")
    msg = L.record_said(mp, "f-pc-9", "CCC", ["2025-02-03"], "不算", "这天不算", new=True, date="2026-11-18")
    assert "from 不含" not in msg                       # 新起的行 from 就是它,不点
    assert [(r["where"], r["from"]) for r in _session(mp)["conditions"][3:]] == [("none", ["f-pc-8"]),
                                                                                  ("none", ["f-pc-9"])]
    with pytest.raises(L.LedgerError, match="已经有 where=none 的行"):
        L.add_condition(mp, "none", ["f-pc-8"], "noted", "t")
    with pytest.raises(L.LedgerError, match="不止一行,用 --where 或 --row 指明"):
        L.append_condition(mp, "t", where="none")
    L.append_condition(mp, "补一句", row=5, date="2026-11-18")
    assert _session(mp)["conditions"][4]["state"].endswith("；2026-11-18 补一句")


DUP_ROW = '    - {where: bo.calm, from: [f-pc-5], state: "by_session 2026-11-16 门槛先取 3 天"}'
DUP = BASE.replace(f"{ROW3}\n", f"{ROW3}\n{DUP_ROW}\n")     # 老账本:第 2、4 行 where 都是 bo.calm


@pytest.fixture
def dup(tmp_path):
    p = tmp_path / "mapping.yaml"
    p.write_text(DUP, encoding="utf-8")
    return p


def test_row_picks_one_of_the_rows_with_the_same_where(dup):
    """where 重名的老账本:只给 where 拒写并提示 --where 或 --row;给了 row 就落在那一行,开头词、「待下一轮实施」都
    按那一行定。"""
    with pytest.raises(L.LedgerError, match="不止一行,用 --where 或 --row 指明"):
        L.record_outbound(dup, "setback", where="bo.calm")
    assert _read(dup) == DUP
    L.record_outbound(dup, "invalidation", where="bo.calm", row=4, date="2026-11-18")
    rows = _session(dup)["conditions"]
    assert rows[3]["state"] == "from_choice 2026-11-16 门槛先取 3 天；2026-11-18 出局核对：用户定为 invalidation"
    assert rows[1]["state"] == "from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"
    L.record_between(dup, "改成看收盘", row=2, head="pending", date="2026-11-18")         # 只给 row 也行
    assert _session(dup)["conditions"][1]["state"].endswith("；2026-11-18 两轮之间用户定：「改成看收盘」；待下一轮实施")
    L.record_between(dup, "先这样", where="bo.calm", row=4, date="2026-11-18")           # 那一行不是 pending:不加
    assert _session(dup)["conditions"][3]["state"].endswith("；2026-11-18 两轮之间用户定：「先这样」")
    with pytest.raises(L.LedgerError, match="没有对得上的行"):
        L.record_cut(dup, "keep", "AAA 2025-01-07", where="bo.calm", row=1)           # 第 1 行不是 bo.calm


def _cli_mp(cli, dup, *args):
    return cli.main(["p", "--mapping", str(dup), "--date", "2026-11-18", *args])


@pytest.mark.parametrize("args", [
    ["outbound", "--where", "bo.calm", "--choice", "setback"],
    ["between", "--where", "bo.calm", "--quote", "x"],
    ["cut", "--where", "bo.calm", "--choice", "keep", "--charts", "AAA 2025-01-07"],
    ["said", "f-pc-9", "--symbol", "AAA", "--verdict", "不算", "--days", "2025-01-07", "--quote", "x",
     "--where", "bo.calm"],
    ["consent", "--ids", "f-pc-9", "--quote", "x", "--where", "bo.calm"],
    ["escalation", "--issue", "f-pc-9", "--ids", "f-pc-9", "--answer", "accept", "--where", "bo.calm"],
    ["append", "--where", "bo.calm", "--text", "t"],
])
def test_cli_row_disambiguates_every_subcommand(dup, capsys, args):
    """每个能接着写已有行的子命令:where 重名时提示「用 --where 或 --row 指明」,照提示加 --row 就写得进。"""
    cli = _script("ledger")
    assert _cli_mp(cli, dup, *args) == 1
    out = capsys.readouterr().out
    assert out.startswith("没写：对得上的条件行不止一行,用 --where 或 --row 指明") and _read(dup) == DUP
    assert _cli_mp(cli, dup, *args, "--row", "4") == 0
    capsys.readouterr()
    rows = _session(dup)["conditions"]
    assert rows[3]["state"] != "by_session 2026-11-16 门槛先取 3 天" and rows[1]["state"] == \
        "from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"


def test_named_rows_prefer_the_one_holding_the_feedback(dup):
    """--where 指明的几行里,from 含这条反馈的那一行优先(老账本 where 重名时不必再给 --row)。"""
    msg = L.record_said(dup, "f-pc-5", "AAA", ["2025-01-07"], "不算", "这天不算", where="bo.calm", date="2026-11-18")
    assert "from 不含" not in msg
    assert _session(dup)["conditions"][3]["state"].endswith("；2026-11-18 两轮之间用户说：「这天不算」；AAA 2025-01-07 记不算")
    L.record_consent(dup, ["f-pc-5"], "不算了", where="bo.calm", date="2026-11-18")
    L.record_escalation(dup, "f-pc-5", ["f-pc-5"], "accept", where="bo.calm", date="2026-11-18")
    state = _session(dup)["conditions"][3]["state"]
    assert state.endswith("；2026-11-18 用户同意不再作数（f-pc-5）：「不算了」；2026-11-18 升级题（f-pc-5）：用户定为接受")


def _plan_for(tmp_path, fid):
    R = tmp_path / "2026-11-18-1.json"
    plan_marks.plan_path(R).write_text(PLAN_OK.replace("f-pc-3", fid), encoding="utf-8")
    return R


@pytest.mark.parametrize("args, note", [
    (["outbound", "--where", "bo.calm", "--choice", "setback"], False),
    (["between", "--where", "bo.calm", "--quote", "x"], False),
    (["cut", "--where", "bo.calm", "--choice", "keep", "--charts", "AAA 2025-01-07"], False),
    (["said", "f-pc-9", "--symbol", "AAA", "--verdict", "不算", "--days", "2025-01-07", "--quote", "x",
      "--where", "bo.calm"], True),
    (["consent", "--ids", "f-pc-9", "--quote", "x", "--where", "bo.calm"], True),
    (["escalation", "--issue", "f-pc-9", "--ids", "f-pc-9", "--answer", "accept", "--where", "bo.calm"], True),
])
def test_cli_follow_the_hint_when_the_where_exists(mp, capsys, args, note):
    """--new 的 where 已有同名行:拒写并提示接着写那一行;照提示去掉 --new,就接在那一行后面(from 不含这条反馈的,
    说明里点出)。"""
    cli = _script("ledger")
    assert _cli_mp(cli, mp, *args, "--new") == 1
    out = capsys.readouterr().out
    assert out.startswith("没写：已经有 where=bo.calm 的行") and "去掉 --new" in out and _read(mp) == BASE
    assert _cli_mp(cli, mp, *args) == 0
    out = capsys.readouterr().out
    assert ("from 不含 f-pc-9" in out) == note
    rows = _session(mp)["conditions"]
    assert len(rows) == 3 and rows[1]["state"].split(" ", 1)[1].startswith(
        "2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘；2026-11-18 ")


def test_cli_tag_where_names_a_row_without_that_feedback(mp, tmp_path, capsys):
    cli = _script("ledger")
    R = _plan_for(tmp_path, "f-pc-9")
    assert _cli_mp(cli, mp, "tag", "f-pc-9", "redefined", "--round", str(R), "--where", "bo.calm") == 0
    assert "from 不含 f-pc-9" in capsys.readouterr().out
    assert _session(mp)["conditions"][1]["state"].endswith("；2026-11-18 用户同意不再作数（f-pc-9）：「定义改了，这条不算了」")


def test_cli_tag_row_for_the_consent_from_the_plan(dup, tmp_path, capsys):
    """tag --round:清单里的同意记录接在哪一行,from 含它的行不止一行时用 --row 指明。"""
    cli = _script("ledger")
    two = DUP.replace("from: [s-pc-2]", "from: [s-pc-2, f-pc-5]")
    dup.write_text(two, encoding="utf-8")
    R = tmp_path / "2026-11-18-1.json"
    plan_marks.plan_path(R).write_text(PLAN_OK.replace("f-pc-3", "f-pc-5"), encoding="utf-8")
    assert _cli_mp(cli, dup, "tag", "f-pc-5", "redefined", "--round", str(R)) == 1
    assert "用 --where 或 --row 指明" in capsys.readouterr().out and _read(dup) == two
    assert _cli_mp(cli, dup, "tag", "f-pc-5", "redefined", "--round", str(R), "--row", "4") == 0
    capsys.readouterr()
    assert _session(dup)["conditions"][3]["state"].endswith("；2026-11-18 用户同意不再作数（f-pc-5）：「定义改了，这条不算了」")
    assert _session(dup)["tags"]["f-pc-5"] == "redefined"


def test_cli_setback_and_invalidation_switches_write_their_marks(mp, capsys):
    """between --setback、said --setback、between --invalidation 经命令行确实写出各自的标志。"""
    cli = _script("ledger")
    assert _cli_mp(cli, mp, "between", "--where", "bo.a", "--new", "--quote", "以后别买", "--setback") == 0
    assert _session(mp)["conditions"][-1]["state"] == \
        "pending 2026-11-18 两轮之间用户定：「以后别买」；按 setback 理解；待下一轮实施"
    assert _cli_mp(cli, mp, "said", "f-pc-2", "--symbol", "AAA", "--verdict", "不算", "--days", "2025-05-12",
                   "--quote", "以后这种别买", "--setback") == 0
    assert _session(mp)["conditions"][2]["state"].endswith(
        "；2026-11-18 两轮之间用户说：「以后这种别买」；AAA 2025-05-12 记不算；按 setback 理解")
    assert _cli_mp(cli, mp, "between", "--where", "bo.b", "--new", "--quote", "跌回去就算这次失败", "--invalidation") == 0
    state = _session(mp)["conditions"][-1]["state"]
    assert state == "pending 2026-11-18 两轮之间用户定：「跌回去就算这次失败」；用户明说这样就算这次失败；待下一轮实施"
    assert L.decisions(state)[0].invalidation
    assert _cli_mp(cli, mp, "between", "--where", "bo.c", "--new", "--quote", "x", "--setback", "--invalidation") == 1
    assert "只能给一个" in capsys.readouterr().out


@pytest.mark.parametrize("call", [
    lambda p: L.add_condition(p, "none", ["f-pc-9"], "pending", "t"),
    lambda p: L.record_between(p, "x", where="none", new=True),
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "还算", "x", new=True, where="none", proposal="y"),
    lambda p: L.append_condition(p, "t", where="none", head="pending"),
    lambda p: L.record_between(p, "x", where="none", head="pending"),
])
def test_pending_row_where_must_not_be_none(tmp_path, call):
    """清单里按 pending:<where> 认待办行:写完是 pending 的行 where 不能是 none(新起的、接着写换成 pending 的都拒)。"""
    p = tmp_path / "m.yaml"
    text = BASE.replace(f"{ROW3}\n", f'{ROW3}\n    - {{where: none, from: [f-pc-8], state: "noted 2026-11-16 只记下"}}\n')
    p.write_text(text, encoding="utf-8")
    with pytest.raises(L.LedgerError, match="pending 行的 where 不能是 none"):
        call(p)
    assert _read(p) == text
    L.record_between(p, "x", where="none", date="2026-11-18")         # 不换成 pending 的照写
    assert _session(p)["conditions"][3]["state"] == "noted 2026-11-16 只记下；2026-11-18 两轮之间用户定：「x」"


# ───────────────────────── 复审补的几处 ─────────────────────────

@pytest.mark.parametrize("call", [
    lambda p: L.append_condition(p, "用户回「同意，先这样", where="bo.calm"),
    lambda p: L.record_outbound(p, "setback", where="bo.calm", how="改成「只读当天"),
    lambda p: L.record_between(p, "x", where="bo.calm", extra="补充」多了一个"),
    lambda p: L.record_between(p, "x", where="bo.calm", charts="AAA 2025-01-02「"),
    lambda p: L.add_condition(p, "bo.x", [], "noted", "理由「没收尾"),
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "还算", "x", new=True, where="bo.y",
                            proposal="改成「看收盘"),
])
def test_free_text_quotes_must_pair(mp, call):
    """自由文字里的「」也要成对:不成对时识别固定句会把后面真的固定句一起遮掉。"""
    with pytest.raises(L.LedgerError, match="「」不成对"):
        call(mp)
    assert _read(mp) == BASE


def test_unpaired_free_text_cannot_hide_a_later_setback(mp):
    """复审的复现路径:同一行先 invalidation,接着写一段不成对的话,再 setback——不成对那段写不进去,最晚那句仍是
    setback。"""
    L.record_outbound(mp, "invalidation", where="bo.calm", date="2026-11-17")
    with pytest.raises(L.LedgerError, match="不成对"):
        L.append_condition(mp, "用户回「同意，先这样", where="bo.calm")
    L.record_outbound(mp, "setback", where="bo.calm", date="2026-11-18")
    L.append_condition(mp, "补一句", where="bo.calm", date="2026-11-18")
    ds = [d for d in L.decisions(_session(mp)["conditions"][1]["state"]) if d.kind == "outbound"]
    assert [(d.date, d.value) for d in ds][-1] == ("2026-11-18", "setback")


NONE_ROW = '    - {where: none, from: [f-pc-8], state: "noted 2026-11-16 只记下"}'


@pytest.fixture
def one_none(tmp_path):
    p = tmp_path / "mapping.yaml"
    p.write_text(BASE.replace(f"{ROW3}\n", f"{ROW3}\n{NONE_ROW}\n"), encoding="utf-8")   # 第 4 行是 f-pc-8 的 none 行
    return p


@pytest.mark.parametrize("call", [
    lambda p: L.record_said(p, "f-pc-9", "CCC", ["2025-02-03"], "不算", "x", where="none"),
    lambda p: L.record_escalation(p, "f-pc-9", ["f-pc-9"], "accept", where="none"),
    lambda p: L.record_consent(p, ["f-pc-9"], "x", where="none"),
])
def test_where_none_does_not_fall_back_to_another_feedbacks_row(one_none, call):
    """--where none 只有一行(别的反馈的)时不接过去:none 是占位、各管各的;要接就给 --row。"""
    text = _read(one_none)
    with pytest.raises(L.LedgerError, match="where=none 的行里没有 from 含 f-pc-9 的.*--row"):
        call(one_none)
    assert _read(one_none) == text


def test_where_none_with_row_or_own_feedback_is_fine(one_none, tmp_path):
    L.record_said(one_none, "f-pc-8", "CCC", ["2025-02-03"], "不算", "这天不算", where="none", date="2026-11-18")
    assert _session(one_none)["conditions"][3]["state"].endswith("；2026-11-18 两轮之间用户说：「这天不算」；CCC 2025-02-03 记不算")
    msg = L.record_consent(one_none, ["f-pc-9"], "不算了", where="none", row=4, date="2026-11-18")
    assert "from 不含 f-pc-9" in msg
    plan = tmp_path / "r.plan.md"                          # tag:--where none 对不上就新起一行 none
    plan.write_text(PLAN_OK.replace("f-pc-3", "f-pc-7"), encoding="utf-8")
    L.set_tag(one_none, "f-pc-7", "redefined", plan=plan, where="none", date="2026-11-18")
    rows = _session(one_none)["conditions"]
    assert rows[-1] == {"where": "none", "from": ["f-pc-7"],
                        "state": "noted 2026-11-18 用户同意不再作数（f-pc-7）：「定义改了，这条不算了」"}
    assert len(rows) == 5


def test_not_found_hints_per_subcommand(mp, tmp_path):
    with pytest.raises(L.LedgerError, match="没有对得上的行.*要新加一行用 add"):
        L.append_condition(mp, "t", where="bo.nope")
    plan = tmp_path / "r.plan.md"
    plan.write_text(PLAN_OK, encoding="utf-8")
    with pytest.raises(L.LedgerError, match="没有对得上的行.*去掉 --where / --row"):
        L.set_tag(mp, "f-pc-3", "redefined", plan=plan, row=9)
    assert _read(mp) == BASE


@pytest.mark.parametrize("call", [
    lambda p: L.record_outbound(p, "invalidation", where="none", new=True),
    lambda p: L.record_outbound(p, "invalidation", row=4),
    lambda p: L.record_outbound(p, "setback", where="none", row=4),
    lambda p: L.record_between(p, "这次就算失败", where="none", new=True, head="noted", invalidation=True),
    lambda p: L.record_between(p, "这次就算失败", row=4, invalidation=True),
])
def test_unreturnable_support_not_on_none_rows(one_none, call):
    """出局核对、两轮之间明说算失败的话不能落在 none 行上(出局清单按 where 找,none 对不上哪一处)。"""
    text = _read(one_none)
    with pytest.raises(L.LedgerError, match="不能记在 where 为 none 的行上"):
        call(one_none)
    assert _read(one_none) == text
    L.record_between(one_none, "先这样", row=4, date="2026-11-18")         # 不带 --invalidation 的照写


# ───────────────────────── 引特征条目(票 04) ─────────────────────────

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


def test_cite_written_and_read_back_on_an_existing_row(mp):
    """引条目的条件行写得进、读得出:接在 where 那一行后面,开头词不动,只动那一行;所有作用、口径都能引。"""
    out = L.record_cite(mp, "派发", ["有一种就算 1", "有一种就算 1 / 口径 1"], "block", features=FEATURES,
                        where="bo.calm", date="2026-11-22")
    assert "接着写了条件 第 2 行" in out
    state = _session(mp)["conditions"][1]["state"]
    assert state == ("from_definition 2026-11-16 出局核对：用户定为 setback；守住改成只读当天收盘"
                     "；2026-11-22 引特征条目（会话读出）：w-pc-40「派发」有一种就算 1，拿来挡"
                     "；2026-11-22 引特征条目（会话读出）：w-pc-40「派发」有一种就算 1 / 口径 1，拿来挡")
    assert _changed(BASE, _read(mp)) == [_lines().index(ROW2) + 1]
    got = L.cites(state)
    assert [(c.fid, c.name, c.part, c.measure, c.use, c.date, c.by) for c in got] == [
        ("w-pc-40", "派发", "有一种就算 1", None, "block", "2026-11-22", "session"),
        ("w-pc-40", "派发", "有一种就算 1 / 口径 1", 1, "block", "2026-11-22", "session")]
    # 固定句照旧认得出,引条目不混进 decisions
    assert [d.kind for d in L.decisions(state)] == ["outbound"]
    for item in ("都要有 1", "反证 1", "有一种就算 2"):
        L.record_cite(mp, "w-pc-40", [item], "require", features=FEATURES, where="bo.today", date="2026-11-22")
    assert [c.part for c in L.cites(_session(mp)["conditions"][2]["state"])] == ["都要有 1", "反证 1", "有一种就算 2"]
    assert all(c.use == "require" for c in L.cites(_session(mp)["conditions"][2]["state"]))


def test_cite_on_a_new_row_needs_where_and_head(mp):
    with pytest.raises(L.LedgerError, match="--head"):
        L.record_cite(mp, "派发", ["有一种就算 1"], "block", features=FEATURES, where="bo.no_dump", new=True)
    L.record_cite(mp, "派发", ["有一种就算 1"], "block", features=FEATURES, where="bo.no_dump", new=True,
                  from_ids=["f-pc-9"], head="by_session", date="2026-11-22")
    row = _session(mp)["conditions"][-1]
    assert row == {"where": "bo.no_dump", "from": ["f-pc-9"],
                   "state": "by_session 2026-11-22 引特征条目（会话读出）：w-pc-40「派发」有一种就算 1，拿来挡"}


def test_cite_answered_by_the_user_says_so(mp):
    """用户在题里答了「这条条件是第 n 种」的,句中写「用户定」;缺省写「会话读出」,不记成用户的。"""
    L.record_cite(mp, "派发", ["有一种就算 2"], "block", features=FEATURES, by="user", where="bo.calm",
                  date="2026-11-22")
    state = _session(mp)["conditions"][1]["state"]
    assert state.endswith("；2026-11-22 引特征条目（用户定）：w-pc-40「派发」有一种就算 2，拿来挡")
    assert L.cites(state)[0].by == "user"
    with pytest.raises(L.LedgerError, match="谁认的只能是"):
        L.record_cite(mp, "派发", ["有一种就算 1"], "block", features=FEATURES, by="both", where="bo.calm")


def test_cite_same_item_twice_is_not_rewritten(mp):
    L.record_cite(mp, "派发", ["有一种就算 1"], "block", features=FEATURES, where="bo.calm", date="2026-11-22")
    text = _read(mp)
    assert L.record_cite(mp, "派发", ["有一种就算 1"], "block", features=FEATURES, where="bo.calm") == \
        "这一行已经引了这几条,没写"
    assert _read(mp) == text


@pytest.mark.parametrize("feature, item, use, pattern", [
    ("高位出货", "有一种就算 1", "block", "没有叫「高位出货」的特征"),
    ("派发", "有一种就算 3", "block", "现在的定义里没有「有一种就算 3」;有的是: 都要有 1、有一种就算 1、"
                                     "有一种就算 1 / 口径 1、有一种就算 2、反证 1"),
    ("派发", "有一种就算 1 / 口径 2", "block", "没有「有一种就算 1 / 口径 2」"),
    ("派发", "第 1 种", "block", "条目要写成"),
    ("底部平稳", "都要有 1", "block", "不是四段写法,没有条目可引"),
    ("派发", "有一种就算 1", "both", "--use 只能是"),
])
def test_cite_of_missing_feature_or_item_refused(mp, feature, item, use, pattern):
    """引了不存在的特征或条目时照现行校验拒:拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=pattern.replace("(", r"\(").replace(")", r"\)").replace("|", r"\|")):
        L.record_cite(mp, feature, [item], use, features=FEATURES, where="bo.calm")
    assert _read(mp) == BASE


def test_cite_mark_only_from_its_own_command(mp):
    """自由文字里手写一句「引特征条目」拒写;用户原话里出现同样字样不算引用。"""
    with pytest.raises(L.LedgerError, match="固定句只能由专用的子命令写,这一句改用 cite"):
        L.append_condition(mp, "引特征条目（用户定）：w-pc-40「派发」有一种就算 1，拿来挡", where="bo.calm")
    assert _read(mp) == BASE
    assert L.cites("noted 2026-11-22 两轮之间用户定：「2026-11-22 引特征条目（会话读出）：w-pc-40「派发」有一种就算 1，拿来挡」") == []


def test_ledger_cli_cite_reads_features_from_annotations(mp, tmp_path, capsys):
    """命令行的 cite 经 read_annotations 读标注里现在的特征;引不存在的条目以 1 退出、文件不动。"""
    from path2_web.annotation import store
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "feature", "id": "w-pc-40", "base": None,
                              "value": {"id": "w-pc-40", "name": "派发", "definition": DUMP_DEF}}])
    cli = _script("ledger")
    args = ["p", "--mapping", str(mp), "--date", "2026-11-22", "cite", "--where", "bo.calm", "--feature", "派发",
            "--use", "block", "--item"]
    assert cli.main(args + ["有一种就算 9"], cfg=cfg) == 1
    assert capsys.readouterr().out.startswith("没写：特征「派发」(w-pc-40)现在的定义里没有「有一种就算 9」")
    assert _read(mp) == BASE
    assert cli.main(args + ["有一种就算 2"], cfg=cfg) == 0
    assert L.cites(_session(mp)["conditions"][1]["state"])[0].part == "有一种就算 2"


# ───────────────────────── 会话取的读法(票 05) ─────────────────────────

JZ = ("1. old_plat 是一个持续下降的趋势，没有经历底部平稳，机构吸筹不足。\n"
      "2. 2023-01-05→2023-01-13 阶跃上涨耗时较久，且经历持续放量\n"
      "3. 2023-01-13 后持续阴跌")
FEEDBACK = {"f-pc-2": {"id": "f-pc-2", "pattern": "p", "note": JZ}, "f-pc-4": {"id": "f-pc-4", "pattern": "p", "note": "不该买"},
            "s-pc-2": {"id": "s-pc-2", "pattern": "p", "note": "放量突破\n站稳三天"}}


def test_reading_written_and_read_back(mp):
    """记读法一过:接在 from 含这条反馈的那一行后面,只动那一行,认得回来;同一行有引特征条目时两样都认得出、固定句照旧;
    一句不译成条件的半句(「机构吸筹不足」是理由)落在新起的 noted 行上;重记同一条不写文件。原话不抄进账本。"""
    L.record_cite(mp, "派发", ["有一种就算 2"], "block", features=FEATURES, where="bo.today", date="2026-11-22")
    out = L.record_reading(mp, "f-pc-2", 3, "「持续阴跌」照派发第 2 种读，截到当天", records=FEEDBACK, where="bo.today",
                           date="2026-11-22")
    assert "接着写了条件 第 3 行" in out
    state = _session(mp)["conditions"][2]["state"]
    mark = plan_marks.line_mark("3. 2023-01-13 后持续阴跌")
    assert state.endswith(f"；2026-11-22 读法（会话读出）：f-pc-2/3 #{mark} 读作：「持续阴跌」照派发第 2 种读，截到当天")
    assert "后持续阴跌」" not in state.split("读法")[1]      # 那一行的原话没抄进来,只记行号和指纹
    assert [(r.date, r.fid, r.line, r.mark, r.text) for r in L.readings(state)] == [
        ("2026-11-22", "f-pc-2", 3, mark, "「持续阴跌」照派发第 2 种读，截到当天")]
    assert [c.part for c in L.cites(state)] == ["有一种就算 2"]
    assert [d.kind for d in L.decisions(state)] == ["said"]
    L.record_reading(mp, "f-pc-2", 1, "「机构吸筹不足」是理由，不译成条件", records=FEEDBACK, where="none", new=True,
                     date="2026-11-22")
    row = _session(mp)["conditions"][-1]
    assert row["where"] == "none" and row["from"] == ["f-pc-2"] and row["state"].startswith("noted 2026-11-22 读法（会话读出）：f-pc-2/1 #")
    assert L.readings(row["state"])[0].text == "「机构吸筹不足」是理由，不译成条件"
    text = _read(mp)
    assert L.record_reading(mp, "f-pc-2", 3, "「持续阴跌」照派发第 2 种读，截到当天", records=FEEDBACK,
                            where="bo.today") == "这一行已经记了这条读法,没写"
    assert _read(mp) == text
    L.record_reading(mp, "s-pc-2", 2, "「站稳」按收盘读", records=FEEDBACK, where="bo.calm", date="2026-11-22")
    r = L.readings(_session(mp)["conditions"][1]["state"])[0]
    assert (r.fid, r.line) == ("s-pc-2", 2)                         # 样本的 note 也能记


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_reading(p, "f-pc-2", 4, "按字面读", records=FEEDBACK, where="bo.today"),
     "f-pc-2 的 note 没有第 4 行(有字的行是第 1、2、3 行"),
    (lambda p: L.record_reading(p, "f-pc-9", 1, "按字面读", records=FEEDBACK, where="bo.today"), "标注里没有 f-pc-9"),
    (lambda p: L.record_reading(p, "f-pc-2", 1, "按字面读", records=FEEDBACK, where="bo.calm"),
     "读法要记在 from 含 f-pc-2 的行上"),
    (lambda p: L.record_reading(p, "f-pc-2", 1, "按字面读", records=FEEDBACK, where="none", new=True,
                                from_ids=["f-pc-4"]), "--from 要含 f-pc-2"),
    (lambda p: L.record_reading(p, "f-pc-2", 0, "按字面读", records=FEEDBACK, where="bo.today"), "--line 是 note 的行号"),
    (lambda p: L.append_condition(p, "读法（会话读出）：f-pc-2/1 #abcdef 读作：随便", where="bo.today"),
     "这一句改用 reading"),
])
def test_reading_refused(mp, call, pattern):
    """记读法一不过:那一行不存在、反馈不在这个 pattern 里、接的行 from 不含它、自由文字里手拼,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=pattern.replace("(", r"\(").replace(")", r"\)")):
        call(mp)
    assert _read(mp) == BASE
    assert L.readings("noted 2026-11-22 两轮之间用户定：「2026-11-22 读法（会话读出）：f-pc-2/1 #abcdef 读作：x」") == []


def test_ledger_cli_reading_reads_feedback_from_annotations(mp, tmp_path, capsys):
    """命令行的 reading 经 read_annotations 读这个 pattern 现在的反馈;行号对不上以 1 退出、文件不动。"""
    from path2_web.annotation import store
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_fb("f-pc-2", "AAA", D[20], note=JZ, reference=_ref(D[20]))])
    cli = _script("ledger")
    args = ["p", "--mapping", str(mp), "--date", "2026-11-22", "reading", "--where", "bo.today", "--fid", "f-pc-2",
            "--text", "按字面读", "--line"]
    assert cli.main(args + ["5"], cfg=cfg) == 1
    assert capsys.readouterr().out.startswith("没写：f-pc-2 的 note 没有第 5 行")
    assert _read(mp) == BASE
    assert cli.main(args + ["2"], cfg=cfg) == 0
    assert L.readings(_session(mp)["conditions"][2]["state"])[0].line == 2


def test_ledger_cli_reading_with_round_uses_the_frozen_note(mp, tmp_path, capsys):
    """轮次里记账给 --round:按定格时的标注取那一行,指纹是会话读到的那一版字;定格之后用户改了那一行,指纹照旧是改之前的。"""
    from path2_web.annotation import store
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    fb = _fb("f-pc-2", "AAA", D[20], note=JZ, reference=_ref(D[20]))
    store.append_batch(cfg, [fb])
    rnd = tmp_path / "2026-11-22-1.json"
    rnd.write_text('{"pattern": "p", "snapshot": {"seen": {"pc": 1}}}', encoding="utf-8")
    fb2 = _fb("f-pc-2", "AAA", D[20], note=JZ.replace("持续阴跌", "缓慢阴跌"), reference=_ref(D[20]))
    fb2["base"] = store.read_annotations(cfg)["revs"]["feedback"]["f-pc-2"]      # 定格之后用户改了第 3 行
    store.append_batch(cfg, [fb2])
    cli = _script("ledger")
    args = ["p", "--mapping", str(mp), "--date", "2026-11-22", "reading", "--where", "bo.today", "--fid", "f-pc-2",
            "--line", "3", "--text", "按字面读"]
    assert cli.main(args + ["--round", str(rnd)], cfg=cfg) == 0
    got = L.readings(_session(mp)["conditions"][2]["state"])[0]
    assert got.mark == plan_marks.line_mark("3. 2023-01-13 后持续阴跌")
    assert got.mark != plan_marks.line_mark("3. 2023-01-13 后缓慢阴跌")


# ───────────────────────── 行首新写法上的四样(票 20) ─────────────────────────

# 这个 pattern 的反馈与样本:f-pc-2 两行(第 1 行两个原子,第 2 行一个),f-pc-4 旧写法一行,s-pc-2 一行一个原子
HEAD = {"f-pc-2": {"id": "f-pc-2", "pattern": "p", "lines": [
            {"body": [{"atom": "持续阴跌"}, "、", {"atom": "回吐比例过大"}, "，坐实派发"],
             "nodes": [{"node": "bo", "seen": [["2025-01-02", "2025-01-06"]]}]},
            {"body": ["阶跃上涨", {"atom": "耗时较久"}]}]},
        "f-pc-4": {"id": "f-pc-4", "pattern": "p", "note": "不该买"},
        "s-pc-2": {"id": "s-pc-2", "pattern": "p", "lines": [{"body": [{"atom": "持续阴跌"}]}]}}
CUTS = {"c-pc-1": {"id": "c-pc-1", "pattern": "p", "node": "bo", "symbol": "AAA"},
        "c-pc-2": {"id": "c-pc-2", "pattern": "p", "node": "step", "symbol": "AAA"},
        "c-pc-3": {"id": "c-pc-3", "pattern": "p", "node": "step", "symbol": "BBB"}}
ROW3_STATE = 'declined 2026-11-17 两轮之间用户说：「这两天「不算」放量不够」「后面能盖过前面」；AAA 2025-05-08、AAA 2025-05-09 记不算'


def _esc(text: str) -> str:
    """把报错原文当正则用时,转义里面的括号和竖线。"""
    return text.replace("(", r"\(").replace(")", r"\)").replace("|", r"\|")


# 这个 pattern 的反馈与样本原话里引用了各特征的行(feature_lines 的结果的样子):f-pc-2 第 1 行引用持续阴跌、派发,
# 第 2 行引用耗时较久;s-pc-2 第 1 行引用持续阴跌;底部平稳哪儿都没被引用
SRC_FEATURES = FEATURES + [{"id": "w-pc-41", "name": "持续阴跌"}, {"id": "w-pc-42", "name": "耗时较久"}]
SRC_LINES = {"w-pc-41": [("f-pc-2", 1), ("s-pc-2", 1)], "w-pc-40": [("f-pc-2", 1)], "w-pc-42": [("f-pc-2", 2)]}


def test_feature_source_written_and_read_back(mp):
    """出自特征一过:接在那一行后面,开头词不动、只动那一行,每个特征一句「出自特征 <编号>「<名字>」」(名字或编号都
    认得出特征)、认得回来(缺省会话读出,不带条目);对着定义里哪一条时写明谁认的;别的固定句照旧认得出;同一句不重写;
    新起一行要给 head。"""
    out = L.record_feature_source(mp, ["持续阴跌", "w-pc-40"], refs=SRC_LINES, features=SRC_FEATURES,
                                  where="bo.today", date="2026-11-30")
    assert "接着写了条件 第 3 行" in out
    state = _session(mp)["conditions"][2]["state"]
    assert state == ROW3_STATE + "；2026-11-30 出自特征 w-pc-41「持续阴跌」；2026-11-30 出自特征 w-pc-40「派发」"
    assert _changed(BASE, _read(mp)) == [_lines().index(ROW3) + 1]
    assert [(a.date, a.fid, a.name, a.part, a.by) for a in L.feature_sources(state)] == [
        ("2026-11-30", "w-pc-41", "持续阴跌", None, "session"), ("2026-11-30", "w-pc-40", "派发", None, "session")]
    assert [d.kind for d in L.decisions(state)] == ["said"] and L.cites(state) == []
    text = _read(mp)
    assert L.record_feature_source(mp, ["w-pc-41"], refs=SRC_LINES, features=SRC_FEATURES,
                                   where="bo.today") == "这一行已经记了这几句,没写"
    assert _read(mp) == text
    L.record_feature_source(mp, ["派发"], refs=SRC_LINES, features=SRC_FEATURES, item="有一种就算 2",
                            where="bo.today", date="2026-11-30")
    L.record_feature_source(mp, ["w-pc-40"], refs=SRC_LINES, features=SRC_FEATURES, item="有一种就算 1 / 口径 1",
                            by="user", where="bo.today", date="2026-11-30")
    state = _session(mp)["conditions"][2]["state"]
    assert state.endswith("；2026-11-30 出自特征 w-pc-40「派发」，有一种就算 2（会话读出）"
                          "；2026-11-30 出自特征 w-pc-40「派发」，有一种就算 1 / 口径 1（用户定）")
    got = L.feature_sources(state)[2:]
    assert [(a.fid, a.name, a.role, a.number, a.measure, a.part, a.by) for a in got] == [
        ("w-pc-40", "派发", "有一种就算", 2, None, "有一种就算 2", "session"),
        ("w-pc-40", "派发", "有一种就算", 1, 1, "有一种就算 1 / 口径 1", "user")]
    assert [d.kind for d in L.decisions(state)] == ["said"] and L.cites(state) == []
    with pytest.raises(L.LedgerError, match="--head"):
        L.record_feature_source(mp, ["耗时较久"], refs=SRC_LINES, features=SRC_FEATURES, where="step.long", new=True,
                                from_ids=["f-pc-2"])
    L.record_feature_source(mp, ["耗时较久"], refs=SRC_LINES, features=SRC_FEATURES, where="step.long", new=True,
                            from_ids=["f-pc-2"], head="unmeasured", date="2026-11-30")
    assert _session(mp)["conditions"][-1] == {"where": "step.long", "from": ["f-pc-2"],
                                              "state": "unmeasured 2026-11-30 出自特征 w-pc-42「耗时较久」"}


def test_feature_source_found_by_id_after_rename(mp):
    """记下之后特征改了名:按编号仍找得到这一行,写下时的名字原样留着;用新名字再记同一个特征(同一条)认得出是
    同一个,不重写。"""
    L.record_feature_source(mp, ["持续阴跌"], refs=SRC_LINES, features=SRC_FEATURES, where="bo.today",
                            date="2026-11-30")
    renamed = [dict(f, name="缓慢阴跌") if f["id"] == "w-pc-41" else f for f in SRC_FEATURES]
    rows = _session(mp)["conditions"]
    hit = [(i, s.name) for i, r in enumerate(rows, 1) for s in L.feature_sources(r["state"]) if s.fid == "w-pc-41"]
    assert hit == [(3, "持续阴跌")]
    text = _read(mp)
    assert L.record_feature_source(mp, ["缓慢阴跌"], refs=SRC_LINES, features=renamed,
                                   where="bo.today") == "这一行已经记了这几句,没写"
    assert _read(mp) == text


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_feature_source(p, ["高位出货"], refs=SRC_LINES, features=SRC_FEATURES, where="bo.today"),
     "标注里没有叫「高位出货」的特征"),
    (lambda p: L.record_feature_source(p, ["底部平稳"], refs=SRC_LINES, features=SRC_FEATURES, where="bo.today"),
     "这个 pattern 的反馈与样本原话里没有引用特征「底部平稳」(w-pc-8);引用了的有: 持续阴跌（w-pc-41）、派发（w-pc-40）、"
     "耗时较久（w-pc-42）"),
    (lambda p: L.record_feature_source(p, ["耗时较久"], refs=SRC_LINES, features=SRC_FEATURES, where="bo.calm"),
     "特征 w-pc-42 在 f-pc-2 的原话里被引用,这一行的 from 里一条都没有"),
    (lambda p: L.record_feature_source(p, ["耗时较久"], refs=SRC_LINES, features=SRC_FEATURES, where="step.long",
                                       new=True, from_ids=["s-pc-2"], head="noted"), "--from 里一条都没有"),
    (lambda p: L.record_feature_source(p, ["持续阴跌", "派发"], refs=SRC_LINES, features=SRC_FEATURES,
                                       item="有一种就算 2", where="bo.today"), "--item 只能配一个 --feature"),
    (lambda p: L.record_feature_source(p, ["派发"], refs=SRC_LINES, features=SRC_FEATURES, item="有一种就算 3",
                                       where="bo.today"), "现在的定义里没有「有一种就算 3」"),
    (lambda p: L.record_feature_source(p, ["持续阴跌"], refs=SRC_LINES, features=SRC_FEATURES, item="有一种就算 2",
                                       where="bo.today"), "定义不是四段写法"),
    (lambda p: L.record_feature_source(p, ["派发"], refs=SRC_LINES, features=SRC_FEATURES, item="有一种就算 2",
                                       by="both", where="bo.today"), "谁认的只能是"),
    (lambda p: L.record_feature_source(p, [], refs=SRC_LINES, features=SRC_FEATURES, where="bo.today"),
     "要给至少一个 --feature"),
    (lambda p: L.append_condition(p, "出自特征 w-pc-41「持续阴跌」", where="bo.today"), "这一句改用 source"),
])
def test_feature_source_refused(mp, call, pattern):
    """出自特征一不过:特征不在标注里、这个 pattern 的原话里没引用它、引用它的记录不在这一行 from 里、条目给了几个特征、
    条目不在定义里、自由文字里手拼,都拒写,原文件逐字不变;原话里的同样字样不算。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE
    assert L.feature_sources("noted 2026-11-30 两轮之间用户定：「2026-11-30 出自特征 w-pc-41「持续阴跌」」") == []


def test_old_atom_source_sentence_is_not_recognized():
    """按原子记的旧句子「出自原子「…」」不再认(现有账本里没有这种存量):它只是普通的字,也不当成出自特征。"""
    assert L.feature_sources("by_session 2026-11-30 门槛；2026-11-30 出自原子「持续阴跌」") == []
    assert not hasattr(L, "atom_sources")


def test_cut_ref_written_and_read_back(mp):
    """对着切法记录一过:只记编号和 node,认得回来;已对着的不重写,只补没对着的那几份;新起的行要给 head。"""
    L.record_cut_ref(mp, ["c-pc-1", "c-pc-2"], cut_records=CUTS, where="bo.today", date="2026-11-30")
    state = _session(mp)["conditions"][2]["state"]
    assert state == ROW3_STATE + "；2026-11-30 对着切法记录 c-pc-1（bo）、c-pc-2（step）"
    assert [(r.date, r.ids, r.nodes) for r in L.cut_refs(state)] == [("2026-11-30", ("c-pc-1", "c-pc-2"), ("bo", "step"))]
    assert [d.kind for d in L.decisions(state)] == ["said"]
    text = _read(mp)
    assert L.record_cut_ref(mp, ["c-pc-2"], cut_records=CUTS, where="bo.today") == "这一行已经对着这几份切法记录,没写"
    assert _read(mp) == text
    L.record_cut_ref(mp, ["c-pc-2", "c-pc-3"], cut_records=CUTS, where="bo.today", date="2026-11-30")
    state = _session(mp)["conditions"][2]["state"]
    assert state.endswith("；2026-11-30 对着切法记录 c-pc-3（step）")
    assert [c for r in L.cut_refs(state) for c in r.ids] == ["c-pc-1", "c-pc-2", "c-pc-3"]
    with pytest.raises(L.LedgerError, match="--head"):
        L.record_cut_ref(mp, ["c-pc-1"], cut_records=CUTS, where="step.cut", new=True)


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_cut_ref(p, ["cut-1"], cut_records=CUTS, where="bo.today"), "切法记录的编号要写成 c-<机器名>-<n>"),
    (lambda p: L.record_cut_ref(p, ["c-pc-9"], cut_records=CUTS, where="bo.today"),
     "这个 pattern 的标注里没有切法记录 c-pc-9;有的是: c-pc-1、c-pc-2、c-pc-3"),
    (lambda p: L.record_cut_ref(p, [], cut_records=CUTS, where="bo.today"), "要给至少一份切法记录"),
    (lambda p: L.append_condition(p, "对着切法记录 c-pc-1（bo）", where="bo.today"), "这一句改用 cutref"),
])
def test_cut_ref_refused(mp, call, pattern):
    """对着切法记录一不过:编号写法不对、不是这个 pattern 的切法记录、没给编号、自由文字里手拼,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE
    assert L.cut_refs("noted 2026-11-30 两轮之间用户定：「2026-11-30 对着切法记录 c-pc-1（bo）」") == []


def test_reads_written_and_read_back(mp):
    """读哪一段一过:写明读哪几个 node 的段、从哪几行推出(带 lines 的按 lines 数,旧写法按 note 的换行数),认得回来;
    不写出自哪几行也行;新起的行 from 缺省是那几行的记录;同一句不重写;给了 app 模块时 node 在 app 里就放行。"""
    L.record_reads(mp, ["bo"], lines=["f-pc-2/1", "f-pc-4/1"], records=HEAD, where="bo.today", date="2026-11-30")
    state = _session(mp)["conditions"][2]["state"]
    assert state == ROW3_STATE + "；2026-11-30 读哪一段：bo（出自 f-pc-2/1、f-pc-4/1）"
    assert [(r.date, r.nodes, r.lines) for r in L.reads(state)] == [
        ("2026-11-30", ("bo",), (("f-pc-2", 1), ("f-pc-4", 1)))]
    text = _read(mp)
    assert L.record_reads(mp, ["bo"], lines=["f-pc-2/1", "f-pc-4/1"], records=HEAD, where="bo.today") == \
        "这一行已经记了这几句,没写"
    assert _read(mp) == text
    L.record_reads(mp, ["bo", "step"], where="bo.calm", mod=_fake_mod(("bo", "step")), date="2026-11-30")
    assert L.reads(_session(mp)["conditions"][1]["state"])[0].nodes == ("bo", "step")
    L.record_reads(mp, ["step"], lines=["f-pc-2/2"], records=HEAD, where="step.long", new=True, head="unmeasured",
                   date="2026-11-30")
    row = _session(mp)["conditions"][-1]
    assert row == {"where": "step.long", "from": ["f-pc-2"],
                   "state": "unmeasured 2026-11-30 读哪一段：step（出自 f-pc-2/2）"}


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_reads(p, ["bo.calm"], where="bo.today"), "读的段要写成 node 名"),
    (lambda p: L.record_reads(p, [], where="bo.today"), "要给至少一个 node"),
    (lambda p: L.record_reads(p, ["plat"], where="bo.today", mod=_fake_mod(("bo", "step"))),
     "读的段 'plat' 不是这个 app 现在的 node;有的是: bo, step"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-2/3"], records=HEAD, where="bo.today"), "f-pc-2 没有第 3 行(它有 2 行)"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-9/1"], records=HEAD, where="bo.today"), "标注里没有 f-pc-9"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-2"], records=HEAD, where="bo.today"), "行要写成 <记录编号>/<行号>"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-2/1"], where="bo.today"), "要连同标注里的记录一起给"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-2/1"], records=HEAD, where="bo.calm"), "这一行的 from 不含 f-pc-2"),
    (lambda p: L.record_reads(p, ["bo"], lines=["f-pc-2/1"], records=HEAD, where="bo.x", new=True, from_ids=["f-pc-4"],
                              head="noted"), "--from 要含 f-pc-2"),
    (lambda p: L.append_condition(p, "读哪一段：bo", where="bo.today"), "这一句改用 reads"),
])
def test_reads_refused(mp, call, pattern):
    """读哪一段一不过:node 写法不对或不在 app 里、行号越界、记录不在、行的写法不对、出自的记录不在这一行的 from 里、
    自由文字里手拼,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE
    assert L.reads("noted 2026-11-30 两轮之间用户定：「2026-11-30 读哪一段：bo」") == []


def test_rename_written_and_read_back(mp):
    """node 改名一过:新起 noted 行(where 是新名、from 为空)或接着写;顺着改过几次的走到最后的名字;改回去的照记、按后记
    的算;同一句不重写;给了 app 模块时新名在、旧名不在就放行。"""
    L.record_rename(mp, "old_plat", "plat", new_row=True, mod=_fake_mod(("bo", "plat")), date="2026-11-28")
    row = _session(mp)["conditions"][-1]
    assert row == {"where": "plat", "from": [], "state": "noted 2026-11-28 node 改名：old_plat → plat"}
    assert [(r.date, r.old, r.new) for r in L.renames_in(row["state"])] == [("2026-11-28", "old_plat", "plat")]
    L.record_rename(mp, "plat", "base", where="plat", date="2026-11-29")
    assert L.renames(_session(mp)) == {"old_plat": "base", "plat": "base"}
    assert L.current_node("old_plat", L.renames(_session(mp))) == "base"
    assert L.current_node("bo", L.renames(_session(mp))) == "bo"
    text = _read(mp)
    assert L.record_rename(mp, "plat", "base", where="plat") == "已经记了这次改名(旧名现在就对到这个新名),没写"
    assert L.record_rename(mp, "old_plat", "base", where="plat") == "已经记了这次改名(旧名现在就对到这个新名),没写"
    assert _read(mp) == text
    L.record_rename(mp, "base", "plat", where="plat", date="2026-11-30")      # 又改回 plat
    assert L.renames(_session(mp)) == {"old_plat": "plat", "base": "plat"}
    L.record_rename(mp, "plat", "base", where="plat", date="2026-12-01")      # 再改过去:同一句照记,按后记的算
    assert L.renames(_session(mp)) == {"old_plat": "base", "plat": "base"}


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_rename(p, "plat", "plat", new_row=True), "旧名和新名一样"),
    (lambda p: L.record_rename(p, "old.plat", "plat", new_row=True), "旧名要写成 node 名"),
    (lambda p: L.record_rename(p, "old_plat", "plat", new_row=True, mod=_fake_mod(("bo", "old_plat", "plat"))),
     "old_plat 还是这个 app 现在的 node:旧名还在就不是改名"),
    (lambda p: L.record_rename(p, "old_plat", "plat", new_row=True, mod=_fake_mod(("bo",))),
     "新名 'plat' 不是这个 app 现在的 node"),
    (lambda p: L.record_rename(p, "old_plat", "plat"), "没有对得上的行"),
    (lambda p: L.append_condition(p, "node 改名：old_plat → plat", where="bo.today"), "这一句改用 rename"),
])
def test_rename_refused(mp, call, pattern):
    """node 改名一不过:旧名新名一样、写法不对、旧名还在 app 里(是拆分或另起)、新名不在 app 里、没有那一行又没要新起、
    自由文字里手拼,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE
    assert L.renames_in("noted 2026-11-30 两轮之间用户定：「2026-11-30 node 改名：old_plat → plat」") == []


@pytest.mark.parametrize("choice, end, text", [
    ("intended", None, "有意改，照用户拨的"),
    ("casual", "end", "随手拨的，照原来的认法（终点）"),
    ("keep", "end", "现在的切法对（终点）"),
    ("to:step", "start", "这几根归 step（起点）"),
    ("separate", None, "这几根是单独的一段"),
    ("prevail:c-pc-1", None, "以 c-pc-1 那处为准"),
    ("prevail:f-pc-2/2", None, "以 f-pc-2/2 那处为准"),
    ("absent", None, "否认的那段根本不该有"),
    ("merge", None, "否认的那段并进前一次就对了"),
    ("text_dates", None, "原话里的日期就是这一块的起止"),
])
def test_cut_answers_written_and_read_back(mp, choice, end, text):
    """切法题的新作答一过:新起的 <node>.cut 行写得进,作答与说的是哪一头认得回来(decisions 的 value / end);要改
    切法的作答(有意改、这几根归哪、单独一段)开头词自动是 pending,其余 from_choice。"""
    L.record_cut(mp, choice, "AAA 2025-01-07", end=end, where="step.cut", new=True, from_ids=["f-pc-2"],
                 date="2026-11-30")
    row = _session(mp)["conditions"][-1]
    head = "pending" if choice in L.CUT_CHANGES or choice.startswith(L.CUT_TO) else "from_choice"
    assert row == {"where": "step.cut", "from": ["f-pc-2"],
                   "state": f"{head} 2026-11-30 切法题：用户定为{text}；涉及 AAA 2025-01-07"}
    assert [(d.kind, d.value, d.end, d.charts) for d in L.decisions(row["state"])] == \
        [("cut", choice, end, "AAA 2025-01-07")]


def test_cut_with_cut_records_writes_both_sentences_in_one_write(mp):
    """切法题带上问的是哪几份切法记录:同一次写入里接一句「对着切法记录」,两样都认得出;接着写老账本里别的行照旧放行。"""
    L.record_cut(mp, "intended", "AAA 2025-01-07", cuts=["c-pc-2"], cut_records=CUTS, where="bo.calm",
                 head="from_choice", date="2026-11-30")
    state = _session(mp)["conditions"][1]["state"]
    assert state.endswith("；2026-11-30 切法题：用户定为有意改，照用户拨的；涉及 AAA 2025-01-07"
                          "；2026-11-30 对着切法记录 c-pc-2（step）")
    assert [(d.kind, d.value) for d in L.decisions(state)] == [("outbound", "setback"), ("cut", "intended")]
    assert L.cut_refs(state)[0].ids == ("c-pc-2",)
    assert _changed(BASE, _read(mp)) == [_lines().index(ROW2) + 1]


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_cut(p, "keep", "AAA 2025-01-07", where="step.long", new=True), "切法题新起的行 where 写成 <node>.cut"),
    (lambda p: L.record_cut(p, "keep", "AAA 2025-01-07", where="step", new=True), "切法题新起的行 where 写成 <node>.cut"),
    (lambda p: L.record_cut(p, "maybe", "AAA 2025-01-07", where="step.cut", new=True), "切法题的作答只能是"),
    (lambda p: L.record_cut(p, "to:step.x", "AAA 2025-01-07", where="step.cut", new=True), "这几根归的 node要写成 node 名"),
    (lambda p: L.record_cut(p, "to:plat", "AAA 2025-01-07", where="step.cut", new=True, mod=_fake_mod(("bo", "step"))),
     "这几根归的 node 'plat' 不是这个 app 现在的 node"),
    (lambda p: L.record_cut(p, "prevail:AAA", "AAA 2025-01-07", where="step.cut", new=True), "以哪处为准要写成 prevail:<编号>"),
    (lambda p: L.record_cut(p, "keep", "AAA 2025-01-07", end="middle", where="step.cut", new=True), "只能是 start / end"),
    (lambda p: L.record_cut(p, "keep", "AAA 2025-01-07", cuts=["c-pc-9"], cut_records=CUTS, where="step.cut", new=True),
     "没有切法记录 c-pc-9"),
])
def test_cut_answers_refused(mp, call, pattern):
    """切法题一不过:新起的行不是 <node>.cut、作答不在取值之内、归的 node 写法不对或不在 app 里、以哪处为准写法不对、说的
    那一头不对、问的切法记录不在,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE


def test_cut_new_row_on_none_is_refused_even_when_a_none_row_exists(one_none):
    """where 为 none 的行本来能重名:已有一行 none 时,切法题 --new --where none 照样拒(要写成 <node>.cut)。"""
    before = _read(one_none)
    with pytest.raises(L.LedgerError, match="切法题新起的行 where 写成 <node>.cut"):
        L.record_cut(one_none, "keep", "AAA 2025-01-07", where="none", new=True, from_ids=["f-pc-9"])
    assert _read(one_none) == before


def test_feature_source_name_with_brackets_refused(mp):
    """特征名里带「」或「；」:写进句子会认不回来,拒写并请用户在页面上改名,原文件不变。"""
    feats = [{"id": "w-pc-9", "name": "他说「不行」"}]
    with pytest.raises(L.LedgerError, match="写进账本会认不回来"):
        L.record_feature_source(mp, ["w-pc-9"], refs={"w-pc-9": [("f-pc-1", 1)]}, features=feats,
                                where="bo.no_chase")
    assert _read(mp) == BASE


def _head_cfg(tmp_path):
    """临时标注目录:特征持续阴跌(w-pc-41)、耗时较久(w-pc-42);AAA 一条带行首的反馈 f-pc-2(两行,主动引用「持续阴跌」
    「耗时较久」)和一份切法记录 c-pc-1(step)。"""
    from path2_web.annotation import store
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    lines = [_line({"atom": "持续阴跌"}, "，坐实派发", nodes=[("step", [(D[18], D[20])])]),
             _line("阶跃上涨", {"atom": "耗时较久"})]
    feats = [{"kind": "feature", "id": f, "base": None, "value": {"id": f, "name": n}}
             for f, n in (("w-pc-41", "持续阴跌"), ("w-pc-42", "耗时较久"))]
    store.append_batch(cfg, [*feats, _lines_fb("f-pc-2", "AAA", D[20], lines=lines, target="point",
                                               reference=_ref(D[20])),
                             _cut("c-pc-1", "AAA", [(D[18], D[20])], node="step", end=D[21])])
    return cfg


def test_ledger_cli_head_subcommands_read_annotations(mp, tmp_path, capsys):
    """命令行的 source、cutref、reads、cut --cuts 经 read_annotations 读这个 pattern 现在的标注;对不上的以 1 退出、
    文件不动;rename 不读标注。"""
    cfg = _head_cfg(tmp_path)
    cli = _script("ledger")
    run = lambda *args: cli.main(["p", "--mapping", str(mp), "--date", "2026-11-30", *args], cfg=cfg)
    assert run("source", "--where", "bo.today", "--feature", "高位出货") == 1
    assert capsys.readouterr().out.startswith("没写：标注里没有叫「高位出货」的特征")
    assert run("cutref", "--where", "bo.today", "--cuts", "c-pc-9") == 1
    assert capsys.readouterr().out.startswith("没写：这个 pattern 的标注里没有切法记录 c-pc-9")
    assert run("reads", "--where", "bo.today", "--node", "step", "--line", "f-pc-2/3") == 1
    assert capsys.readouterr().out.startswith("没写：f-pc-2 没有第 3 行")
    assert _read(mp) == BASE
    assert run("source", "--where", "bo.today", "--feature", "持续阴跌") == 0
    assert run("cutref", "--where", "bo.today", "--cuts", "c-pc-1") == 0
    assert run("reads", "--where", "bo.today", "--node", "step", "--line", "f-pc-2/2") == 0
    assert run("cut", "--where", "step.cut", "--new", "--from", "f-pc-2", "--choice", "to:plat", "--end", "end",
               "--charts", f"AAA {D[20]}", "--cuts", "c-pc-1") == 0
    assert run("rename", "old_plat", "plat", "--new") == 0
    rows = _session(mp)["conditions"]
    state = rows[2]["state"]
    assert [(a.fid, a.name) for a in L.feature_sources(state)] == [("w-pc-41", "持续阴跌")]
    assert [(r.ids, r.nodes) for r in L.cut_refs(state)] == [(("c-pc-1",), ("step",))]
    assert L.reads(state)[0].lines == (("f-pc-2", 2),)
    assert [(d.value, d.end) for d in L.decisions(rows[-2]["state"])] == [("to:plat", "end")]
    assert L.cut_refs(rows[-2]["state"])[0].ids == ("c-pc-1",)
    assert rows[-1] == {"where": "plat", "from": [], "state": "noted 2026-11-30 node 改名：old_plat → plat"}


def test_ledger_cli_source_after_feature_rename(mp, tmp_path):
    """命令行 source 经 read_annotations 读特征与名字历史:特征改名之后,写着旧名的主动引用照名字历史认成它,用现在的
    名字或编号都记得进,句中记的是现在的名字;给 --round 按定格时的标注(那时还叫旧名)记旧名。"""
    from path2_web.annotation import store
    cfg = _head_cfg(tmp_path)
    rnd = tmp_path / "2026-11-30-1.json"
    rnd.write_text('{"pattern": "p", "snapshot": {"seen": {"pc": 1}}}', encoding="utf-8")
    rev = store.read_annotations(cfg)["revs"]["feature"]["w-pc-41"]
    store.append_batch(cfg, [{"kind": "feature", "id": "w-pc-41", "base": rev,
                              "value": {"id": "w-pc-41", "name": "缓慢阴跌"}}])
    cli = _script("ledger")
    run = lambda *args: cli.main(["p", "--mapping", str(mp), "--date", "2026-11-30", *args], cfg=cfg)
    assert run("source", "--where", "bo.today", "--feature", "缓慢阴跌") == 0
    assert run("source", "--where", "step.long", "--new", "--from", "f-pc-2", "--head", "noted",
               "--feature", "持续阴跌", "--round", str(rnd)) == 0
    rows = _session(mp)["conditions"]
    assert [(a.fid, a.name) for a in L.feature_sources(rows[2]["state"])] == [("w-pc-41", "缓慢阴跌")]
    assert [(a.fid, a.name) for a in L.feature_sources(rows[-1]["state"])] == [("w-pc-41", "持续阴跌")]


# ───────────────────────── 旧反馈标准化那一批 ─────────────────────────
STD_BATCH = "pc-20261201T080000.000Z-12"


def test_standardize_written_and_read_back(mp):
    """记一条旧反馈标准化:新起 noted 行(where none,from 是换了的记录),句中写批次、表文件、用户的回答;认得回来;
    同一批再记不重写;原话里的同样字样不认。"""
    L.record_standardize(mp, STD_BATCH, "outputs/rounds/new_step/2026-12-01.standardize.json", ["f-pc-1", "s-pc-2"],
                         answers="1 阴跌：是，统一成「持续阴跌」；2 放量太久：不是", date="2026-12-01")
    row = _session(mp)["conditions"][-1]
    assert row == {"where": "none", "from": ["f-pc-1", "s-pc-2"],
                   "state": f"noted 2026-12-01 旧反馈换成新写法：批次 {STD_BATCH}；"
                            "表 outputs/rounds/new_step/2026-12-01.standardize.json；"
                            "用户答题：「1 阴跌：是，统一成「持续阴跌」；2 放量太久：不是」"}
    got = L.standardizations(_session(mp))
    assert [(s.date, s.batch, s.table, s.answers) for s in got] == [
        ("2026-12-01", STD_BATCH, "outputs/rounds/new_step/2026-12-01.standardize.json",
         "1 阴跌：是，统一成「持续阴跌」；2 放量太久：不是")]
    text = _read(mp)
    assert L.record_standardize(mp, STD_BATCH, "x.json", ["f-pc-1"]) == f"已经记了这一批({STD_BATCH}),没写"
    assert _read(mp) == text
    assert L.standardizations_in(f"noted 2026-12-01 两轮之间用户定：「2026-12-01 旧反馈换成新写法：批次 {STD_BATCH}；表 x」") == []
    assert [s.answers for s in L.standardizations_in(f"noted 2026-12-01 旧反馈换成新写法：批次 {STD_BATCH}；表 x.json")] \
        == [None]


@pytest.mark.parametrize("call, pattern", [
    (lambda p: L.record_standardize(p, "pc-12", "x.json", ["f-pc-1"]), "批次要写成批次文件名去掉 .json"),
    (lambda p: L.record_standardize(p, STD_BATCH + ".json", "x.json", ["f-pc-1"]), "批次要写成批次文件名去掉 .json"),
    (lambda p: L.record_standardize(p, STD_BATCH, "my table.json", ["f-pc-1"]), "表文件路径不能是空的"),
    (lambda p: L.record_standardize(p, STD_BATCH, "x.json", []), "这一批没换任何记录"),
    (lambda p: L.record_standardize(p, STD_BATCH, "x.json", ["i-pc-1"]), "换了的记录 里要写反馈或样本编号"),
    (lambda p: L.record_standardize(p, STD_BATCH, "x.json", ["f-pc-1"], answers="是「持续阴跌"), "用户的回答里的「」不成对"),
    (lambda p: L.append_condition(p, f"旧反馈换成新写法：批次 {STD_BATCH}；表 x.json", where="bo.today"),
     "这一句改用 standardize"),
])
def test_standardize_refused(mp, call, pattern):
    """旧反馈标准化一不过:批次写法不对、表文件路径带空白、没换任何记录、from 不是记录编号、回答里「」不成对、自由文字里
    手拼,都拒写,原文件逐字不变。"""
    with pytest.raises(L.LedgerError, match=_esc(pattern)):
        call(mp)
    assert _read(mp) == BASE


def test_ledger_cli_standardize_reads_the_batch_through_store(mp, tmp_path, capsys):
    """命令行 standardize 经 store 的 batch_changes 取这一批换了的这个 pattern 的记录当 from;批次不在以 1 退出、文件不动。"""
    from path2_web.annotation import store
    cfg = _head_cfg(tmp_path)
    cur = store.read_annotations(cfg)
    fb = next(f for c in cur["state"]["charts"] for f in c.get("feedback", ()) if f["id"] == "f-pc-2")
    name = store.append_batch(cfg, [{"kind": "feedback", "id": "f-pc-2", "base": cur["revs"]["feedback"]["f-pc-2"],
                                     "value": {**fb, "symbol": "AAA"}}])
    cli = _script("ledger")
    run = lambda *args: cli.main(["p", "--mapping", str(mp), "--date", "2026-12-01", *args], cfg=cfg)
    assert run("standardize", "--batch", STD_BATCH, "--table", "x.json") == 1
    assert capsys.readouterr().out.startswith(f"没写：标注目录里没有批次 {STD_BATCH}")
    assert _read(mp) == BASE
    assert run("standardize", "--batch", name[:-len(".json")], "--table", "x.json", "--answers", "没有题") == 0
    row = _session(mp)["conditions"][-1]
    assert row["from"] == ["f-pc-2"] and L.standardizations(_session(mp))[0].batch == name[:-len(".json")]
