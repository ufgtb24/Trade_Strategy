"""特征定义正文的解析与两版求差(path2_web/annotation/feature_definition.py)。

钉住的要求:
- 四段写法拆得出释义、四个作用段里带编号的条目、条目下的口径、例图(算 / 不算),每条下面的出处与「会话加」
  原样挂在那一条上(不改字、不归一);
- 例图一行一处:股票 起～止,止可以只写月-日、可以只给起点(「起」或「～」后空着)、只写一天就是起止同一天,
  后面可以跟说明;止早于起、日期写错的认不出,记进 problems;
- 不是四段写法的旧定义(用户原来写的几行字,含「- 」开头的列表)只留原文,不拆、不报问题;
- 一条的措辞写成几行(出处、会话加之前的那几行)算这一条的措辞,改了其中一行照样是这一条改字;
- 认不出的行一律进 problems,不抛异常:段外的条目、没有可挂的出处与口径、同一段编号重复(只认第一条)、
  挂过出处以后又冒出来的散行;
- 求差:文字相同不报;不同时先报 definition(改前改后全文);两版都是四段写法时再报释义、条目增删、
  同一编号改字、口径、出处与「会话加」、例图增减;只改出处不算改字;一条换段是旧段删、新段加;例图按股票与
  起止认,只改说明报 source、不报增减。
"""
from __future__ import annotations

from path2_web.annotation.feature_definition import diff_definitions, parse_definition

FOUR_PART = """机构把股价拉上去赚了钱，在高位卖出离场
  出处：f-pc-90「机构拉高出货」
都要有：
1. 必须伴随下跌迹象
  出处：f-pc-93「派发必须伴随下跌迹象」
有一种就算：
1. 拉升后几天之内快速、猛烈地跌回，吃掉拉升涨幅的大半
  出处：f-pc-107「跌回去了」
  会话加：几天之内
  会话加：大半
  口径 1：峰值钉在阶跃里，取阶跃内最高的实体顶
    出处：账本 2026-11-21「峰值钉在阶跃里」
2. 拉升后持续阴跌、回吐得多，没有支撑
辅证：
1. 拉升涨幅过大
反证：
1. 当天有稳住的迹象：收阳，或收盘高于前一日
例图（算）：
IXHL 2025-07-24～2025-08-06
TNXP 2024-12-17 起
GOVX 2022-08-01～
例图(不算)：
IZM 2024-04-16：还没发生
  出处：f-pc-90「还没有发生」
CAPR 2025-12-05～12-09
"""


def _ch(entries):
    return [(e["change"], e["part"]) for e in entries]


# ── 解析 ──

def test_four_sections_items_measures_and_sources():
    d = parse_definition(FOUR_PART)
    assert d.structured and d.problems == ()
    assert d.gloss.text == "机构把股价拉上去赚了钱，在高位卖出离场"
    assert d.gloss.sources == ("f-pc-90「机构拉高出货」",)
    assert [(i.role, i.number) for i in d.items] == [("都要有", 1), ("有一种就算", 1), ("有一种就算", 2),
                                                    ("辅证", 1), ("反证", 1)]
    first = d.item("有一种就算", 1)
    assert first.text == "拉升后几天之内快速、猛烈地跌回，吃掉拉升涨幅的大半"
    assert first.sources == ("f-pc-107「跌回去了」",) and first.session_added == ("几天之内", "大半")
    assert [(m.number, m.text, m.sources) for m in first.measures] == [
        (1, "峰值钉在阶跃里，取阶跃内最高的实体顶", ("账本 2026-11-21「峰值钉在阶跃里」",))]
    assert d.item("有一种就算", 2).sources == () and d.item("有一种就算", 3) is None
    assert d.item("都要有", 1).line == 4


def test_examples_one_per_line():
    d = parse_definition(FOUR_PART)
    got = [(e.side, e.symbol, e.start, e.end, e.note) for e in d.examples]
    assert got == [("算", "IXHL", "2025-07-24", "2025-08-06", ""),
                   ("算", "TNXP", "2024-12-17", None, ""),
                   ("算", "GOVX", "2022-08-01", None, ""),
                   ("不算", "IZM", "2024-04-16", "2024-04-16", "还没发生"),
                   ("不算", "CAPR", "2025-12-05", "2025-12-09", "")]
    assert d.examples[3].sources == ("f-pc-90「还没有发生」",)
    assert d.examples[3].raw == "IZM 2024-04-16：还没发生"


def test_bad_example_lines_are_problems():
    d = parse_definition("释义：一句话\n例图（算）：\nIXHL 2025-08-06～2025-07-24\nIXHL 2025-13-01\n就是这张\nAAA 2025-01-02")
    assert d.gloss.text == "一句话"
    assert [(p.line, p.reason) for p in d.problems] == [(3, "example"), (4, "example"), (5, "example")]
    assert [e.symbol for e in d.examples] == ["AAA"]


def test_variants_of_headers_and_numbers():
    d = parse_definition("一句话\n都要有\n1、甲\n有一种就算:\n2）乙\n3. 丙\n例图(算)\nAAA 2025-01-02")
    assert d.problems == ()
    assert [(i.role, i.number, i.text) for i in d.items] == [("都要有", 1, "甲"), ("有一种就算", 2, "乙"),
                                                             ("有一种就算", 3, "丙")]
    assert len(d.examples) == 1


def test_unplaceable_lines_are_problems_not_errors():
    text = "\n".join(["出处：挂不上", "一句话", "第二句", "1. 段外的条目", "口径 1：没有条目",
                      "辅证：", "出处：段头下面还没有条目", "口径 1：还是没有", "1. 甲", "1. 重复的编号", "出处：跟着重复的",
                      "随手一行"])
    d = parse_definition(text)
    assert d.gloss.text == "一句话\n第二句" and d.gloss.sources == ()              # 第二句是释义的续行
    assert [(i.role, i.number, i.text, i.sources) for i in d.items] == [("辅证", 1, "甲", ())]
    assert [(p.line, p.reason) for p in d.problems] == [
        (1, "orphan"), (4, "stray"), (5, "orphan"), (7, "orphan"), (8, "orphan"),
        (10, "duplicate"), (11, "orphan"), (12, "stray")]


def test_item_written_over_several_lines():
    """出处之前的几行都是这一条的措辞;挂了出处以后再冒出来的散行认不出。"""
    d = parse_definition("一句话\n有一种就算：\n1. 拉升后几天之内\n快速跌回\n  出处：原话\n后来补的一行\n"
                         "口径 1：峰值钉在\n阶跃里")
    first = d.item("有一种就算", 1)
    assert first.text == "拉升后几天之内\n快速跌回" and first.sources == ("原话",)
    assert first.measures[0].text == "峰值钉在\n阶跃里"
    assert [(p.line, p.reason) for p in d.problems] == [(6, "stray")]


def test_continuation_starting_with_a_decimal_is_not_a_number():
    d = parse_definition("一句话\n辅证：\n1. 拉升涨幅\n6.4 倍以上")
    assert [(i.number, i.text) for i in d.items] == [(1, "拉升涨幅\n6.4 倍以上")] and d.problems == ()


def test_old_free_text_definitions_are_kept_as_is():
    for text in ["- 股票跌倒长期相对低位\n- 波动率相对于前期明显变小\n- 相对于之前的下跌趋势，股价基本保持水平不变。",
                 "股价呈现明显的两段台阶走势\n稳定到一个比之前稳定价位更高的价位", "阶跃发生时，伴随放量", ""]:
        d = parse_definition(text)
        assert not d.structured and d.text == text
        assert d.gloss is None and d.items == () and d.examples == () and d.problems == ()
    assert parse_definition(None).text == ""


def test_gloss_with_source_only_is_structured():
    d = parse_definition("在高位卖出离场\n出处：f-pc-1「卖出离场」")
    assert d.structured and d.gloss.sources == ("f-pc-1「卖出离场」",) and d.items == ()


# ── 两版求差 ──

def _edit(old: str, new: str) -> str:
    assert old in FOUR_PART
    return FOUR_PART.replace(old, new)


def test_same_text_no_changes():
    assert diff_definitions(FOUR_PART, FOUR_PART) == []
    assert diff_definitions(None, "") == []


def test_definition_entry_carries_full_before_and_after():
    new = _edit("2. 拉升后持续阴跌", "3. 拉升后持续阴跌")
    first = diff_definitions(FOUR_PART, new)[0]
    assert first == {"change": "definition", "part": None, "old": FOUR_PART, "new": new}


def test_gloss_changed():
    new = _edit("在高位卖出离场", "在高位悄悄卖出离场")
    assert _ch(diff_definitions(FOUR_PART, new)) == [("definition", None), ("gloss", "释义")]
    assert diff_definitions(FOUR_PART, new)[1]["new"] == "机构把股价拉上去赚了钱，在高位悄悄卖出离场"


def test_item_added_and_removed():
    added = _edit("反证：\n1. 当天有稳住的迹象：收阳，或收盘高于前一日\n",
                  "反证：\n1. 当天有稳住的迹象：收阳，或收盘高于前一日\n2. 放量大阳线\n")
    out = diff_definitions(FOUR_PART, added)
    assert _ch(out) == [("definition", None), ("item_added", "反证 2")]
    assert out[1]["old"] is None and out[1]["new"] == "放量大阳线"
    removed = _edit("辅证：\n1. 拉升涨幅过大\n", "辅证：\n")
    assert _ch(diff_definitions(FOUR_PART, removed)) == [("definition", None), ("item_removed", "辅证 1")]


def test_item_reworded_in_place():
    """单条原地改字:同一编号的措辞变了,报 item_reworded(改前改后),不报增删。"""
    new = _edit("吃掉拉升涨幅的大半", "吃掉拉升涨幅的一半以上")
    out = diff_definitions(FOUR_PART, new)
    assert _ch(out) == [("definition", None), ("item_reworded", "有一种就算 1")]
    assert out[1]["old"].endswith("的大半") and out[1]["new"].endswith("的一半以上")


def test_measure_changes():
    new = _edit("取阶跃内最高的实体顶", "取阶跃内最高的收盘")
    assert _ch(diff_definitions(FOUR_PART, new)) == [("definition", None), ("item_reworded", "有一种就算 1 / 口径 1")]
    added = _edit("2. 拉升后持续阴跌、回吐得多，没有支撑\n", "2. 拉升后持续阴跌、回吐得多，没有支撑\n口径 1：看收盘\n")
    assert _ch(diff_definitions(FOUR_PART, added)) == [("definition", None), ("item_added", "有一种就算 2 / 口径 1")]


def test_source_change_is_not_rewording():
    """只改出处或「会话加」(用户确认了会话加的成分,删掉标记)报 source,不报改字。"""
    new = _edit("  会话加：大半\n", "")
    out = diff_definitions(FOUR_PART, new)
    assert _ch(out) == [("definition", None), ("source", "有一种就算 1")]
    assert out[1]["old"] == "出处：f-pc-107「跌回去了」\n会话加：几天之内\n会话加：大半"
    assert out[1]["new"] == "出处：f-pc-107「跌回去了」\n会话加：几天之内"


def test_item_moved_to_another_role_is_remove_plus_add():
    new = _edit("辅证：\n1. 拉升涨幅过大\n反证：\n", "辅证：\n反证：\n2. 拉升涨幅过大\n")
    assert _ch(diff_definitions(FOUR_PART, new)) == [("definition", None), ("item_removed", "辅证 1"),
                                                ("item_added", "反证 2")]


def test_rewording_the_second_line_of_an_item_is_rewording():
    old = FOUR_PART.replace("1. 拉升涨幅过大", "1. 拉升涨幅过大\n远超平常")
    new = old.replace("远超平常", "远超以往")
    out = diff_definitions(old, new)
    assert _ch(out) == [("definition", None), ("item_reworded", "辅证 1")]
    assert (out[1]["old"], out[1]["new"]) == ("拉升涨幅过大\n远超平常", "拉升涨幅过大\n远超以往")


def test_example_note_change_is_source_not_add_remove():
    new = _edit("IZM 2024-04-16：还没发生", "IZM 2024-04-16：当天还没发生")
    out = diff_definitions(FOUR_PART, new)
    assert _ch(out) == [("definition", None), ("source", "例图（不算） IZM 2024-04-16")]
    assert out[1]["old"] == "IZM 2024-04-16：还没发生\n出处：f-pc-90「还没有发生」"
    assert out[1]["new"] == "IZM 2024-04-16：当天还没发生\n出处：f-pc-90「还没有发生」"


def test_examples_added_and_removed():
    new = _edit("CAPR 2025-12-05～12-09\n", "IXHL 2025-07-25\n").replace("GOVX 2022-08-01～\n", "")
    out = diff_definitions(FOUR_PART, new)
    assert _ch(out) == [("definition", None), ("example_removed", "例图（算）"),
                        ("example_removed", "例图（不算）"), ("example_added", "例图（不算）")]
    assert [(e["old"], e["new"]) for e in out[1:]] == [("GOVX 2022-08-01～", None), ("CAPR 2025-12-05～12-09", None),
                                                       (None, "IXHL 2025-07-25")]


def test_unchanged_parts_not_reported_when_several_change():
    new = _edit("吃掉拉升涨幅的大半", "吃掉拉升涨幅的一半以上").replace("1. 拉升涨幅过大", "1. 拉升涨幅很大")
    assert _ch(diff_definitions(FOUR_PART, new)) == [("definition", None), ("item_reworded", "有一种就算 1"),
                                                ("item_reworded", "辅证 1")]


def test_old_free_text_changed_reports_before_and_after_only():
    old = "股价呈现明显的两段台阶走势\n稳定到一个比之前稳定价位更高的价位"
    new = old + "\n上影线不算"
    assert diff_definitions(old, new) == [{"change": "definition", "part": None, "old": old, "new": new}]


def test_switching_between_old_and_four_section_writing():
    """旧写法改成四段写法、四段写法改回旧写法:都只报改前改后全文(两边不是同一种写法,逐条比没有意义)。"""
    old = "阶跃发生时，伴随放量"
    assert _ch(diff_definitions(old, FOUR_PART)) == [("definition", None)]
    assert _ch(diff_definitions(FOUR_PART, old)) == [("definition", None)]


def test_definition_written_or_cleared():
    assert diff_definitions(None, FOUR_PART) == [{"change": "definition", "part": None, "old": None, "new": FOUR_PART}]
    assert diff_definitions(FOUR_PART, "") == [{"change": "definition", "part": None, "old": FOUR_PART, "new": None}]
