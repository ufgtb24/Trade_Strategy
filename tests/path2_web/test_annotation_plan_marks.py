"""处理清单 .plan.md 的标记解析(path2_web/annotation/plan_marks.py)。

钉住的要求:
- 正常的清单:三段段名、每条覆盖的编号(各种写法都认,含旧反馈 note 的第几行 line:)、各种回答(选项 / 原话、逐天、同意不再作数)、延到下一轮、
  撤掉的遗留题、出局清单三种撑法,解析成结构化结果;标记属于它上面最近的段名,隔着别的 Markdown 标题就不属于任何段;
  普通的 HTML 注释和清单正文不读;
- 缺段名、段名重复或次序错、缺出局清单块、块没收尾、标记没在一行里收尾、认不出的标记或编号、序号重复、回答指向
  不在第二段的条、同一天既还算又不算等,都报错,并写明是第几行;几处错一次报全;
- note 的行号按换行数、空白行占号不列出,和 line: 编号、账本里的读法共用;
- 原话里的引用与切法记录的编号(mention:、feature-group:、text:、stretch:、cut:、deny:、add:)认得出、写错的报错;
  组名用「」括起来时里面不切开;按原子写的旧编号(atom:、atom-group:、escalate:atom:)不再收,报错写明换成哪种(票 06,
  .scratch/feature-unification/spec.md D27:清单里没有这种存量)。
"""
from __future__ import annotations

import pytest

from path2_web.annotation.plan_marks import (PlanMarkError, cut_token, escalate_token, feature_group_token, has_words,
                                             line_address, line_mark, line_problem, line_token, mention_token,
                                             note_lines, old_note_lines, parse_plan, plan_path, read_plan, stretch_token,
                                             text_token, token_problem)

PLAN = """# new_step 2026-11-18-1 处理清单

这一轮：你标了 2 个 issue。<!-- 普通注释,不读 -->

## 一、我这一版直接改（2 条）
1. 「一路阴跌」——3 处
   - 我打算：……
   <!-- @covers 1: f-pc-1, f-pc-2、s-pc-3 pending:plateau.no_overhead -->
2. 新特征「底部平稳」
   <!-- @covers 2: w-pc-8 -->

**二、要你定（3 条，下面逐个问）**
3. 「放量不够」——连续两轮没改好
   <!-- @covers 3: f-pc-92 escalate:i-pc-1 legacy:1 pool:QBTS/2025-03-11 -->
   <!-- @answer 3: escalate:i-pc-1 => 接受 -->
   <!-- @days 3: f-pc-92 不算 2025-05-09 2025-05-08 -->
   <!-- @days 3: f-pc-92 还算 2025-05-12 -->
4. 波动小（会话定的上限）
   <!-- @covers 4: out:plateau.max_wait f-pc-3 -->
   <!-- @redefined 4: f-pc-3 => 「定义放宽了，这条不算了」 -->
5. 超出题数的那道
   <!-- @covers 5: legacy:2 -->
   <!-- @defer 5: 一轮最多 5 题，留到下一轮 -->

三、这一轮不改（1 条）
6. 「只是后来跌了」：当天看不出
<!-- @covers 6: f-pc-5 -->
<!-- @withdraw legacy:3: 那几张图已经不买了，这道题不成立 -->

## invalidation 一节（第 7 步照写）
<!-- @outbound -->
<!-- @out plateau.no_dump: definition 「冲高后几天之内把阶跃涨幅吃掉大半」 -->
<!-- @out plateau.new_hold: ledger plateau.new_hold -->
<!-- @out plateau.max_wait: none 会话定的 40 天 -->
<!-- @end -->
"""


def test_full_plan_parsed():
    m = parse_plan(PLAN)
    assert m.sections == {1: 5, 2: 12, 3: 25}
    assert {n: (it.section, it.tokens) for n, it in m.items.items()} == {
        1: (1, ("f-pc-1", "f-pc-2", "s-pc-3", "pending:plateau.no_overhead")),
        2: (1, ("w-pc-8",)),
        3: (2, ("f-pc-92", "escalate:i-pc-1", "legacy:1", "pool:QBTS/2025-03-11")),
        4: (2, ("out:plateau.max_wait", "f-pc-3")),
        5: (2, ("legacy:2",)),
        6: (3, ("f-pc-5",))}
    assert m.items[1].line == 8
    assert [(a.item, a.tokens, a.choice) for a in m.answers] == [(3, ("escalate:i-pc-1",), "接受")]
    assert [(d.item, d.feedback, d.verdict, d.days) for d in m.days] == [
        (3, "f-pc-92", "cleared", ("2025-05-08", "2025-05-09")), (3, "f-pc-92", "upheld", ("2025-05-12",))]
    assert [(r.item, r.feedback, r.said) for r in m.redefined] == [(4, ("f-pc-3",), "「定义放宽了，这条不算了」")]
    assert {n: d.reason for n, d in m.deferred.items()} == {5: "一轮最多 5 题，留到下一轮"}
    assert {k: w.reason for k, w in m.withdrawn.items()} == {3: "那几张图已经不买了，这道题不成立"}
    assert [(o.name, o.kind, o.quote, o.where, o.note) for o in m.outbound] == [
        ("plateau.no_dump", "definition", "冲高后几天之内把阶跃涨幅吃掉大半", None, None),
        ("plateau.new_hold", "ledger", None, "plateau.new_hold", None),
        ("plateau.max_wait", "none", None, None, "会话定的 40 天")]
    assert [it.number for it in m.covering("legacy:1")] == [3] and m.covering("f-pc-99") == []
    assert m.answered(3) and m.answered(4) and not m.answered(5)


def test_read_plan_and_plan_path(tmp_path):
    r = tmp_path / "2026-11-18-1.json"
    assert plan_path(r) == tmp_path / "2026-11-18-1.plan.md"
    plan_path(r).write_text(PLAN, encoding="utf-8")
    assert set(read_plan(plan_path(r)).items) == {1, 2, 3, 4, 5, 6}


def test_empty_outbound_block_is_fine():
    text = "## 一、我这一版直接改\n没有\n## 二、要你定\n没有\n## 三、这一轮不改\n没有\n<!-- @outbound -->\n<!-- @end -->\n"
    m = parse_plan(text)
    assert m.items == {} and m.outbound == []


def _line_of(text: str, needle: str) -> int:
    return next(i for i, l in enumerate(text.split("\n"), 1) if needle in l)


@pytest.mark.parametrize("edit, needle, expect", [
    # (改法, 出错那一行里的一段字(全文级的错为 None), 报错里应有的话;{L} 换成出错那一行的行号)
    (lambda t: t.replace("**二、要你定（3 条，下面逐个问）**", "二、要你选"), "@answer 3:",
     ["缺段名「二、要你定」", "第 {L} 行:@answer 指的第 3 条在第一段"]),
    (lambda t: t.replace("三、这一轮不改（1 条）", "一、我这一版直接改（又一次）"), "又一次", ["第 {L} 行", "出现了不止一次"]),
    (lambda t: t.replace("<!-- @outbound -->\n", "").replace("<!-- @end -->\n", "")
     .replace("<!-- @out plateau.no_dump", "<!-- @x plateau.no_dump"), "@x plateau", ["没有出局清单块", "第 {L} 行"]),
    (lambda t: t.replace("<!-- @end -->\n", ""), None, ["出局清单块没有 @end"]),
    (lambda t: t.replace("<!-- @end -->", "<!-- @covers 7: f-pc-7 -->\n<!-- @end -->"), "@covers 7",
     ["第 {L} 行", "出局清单块里只能有 @out"]),
    (lambda t: t.replace("<!-- @covers 6: f-pc-5 -->", "## 别的标题\n<!-- @covers 6: f-pc-5 -->"), "@covers 6",
     ["第 {L} 行", "不在三段的任何一段里"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: w-pc-8"), "@covers 2", ["第 {L} 行", "--> 结尾"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @cover 2: w-pc-8 -->"), "@cover 2",
     ["第 {L} 行", "认不出的标记 @cover"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: i-pc-1 -->"), "@covers 2",
     ["第 {L} 行", "认不出的编号 'i-pc-1'"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: pool:QBTS/2025-3-11 -->"), "@covers 2",
     ["第 {L} 行", "认不出的编号"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 1: w-pc-8 -->"), "@covers 1: w-pc-8",
     ["第 {L} 行", "写了两次"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: -->"), "@covers 2", ["第 {L} 行", "没写覆盖哪些编号"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers w-pc-8 -->"), "@covers w-pc-8",
     ["第 {L} 行", "先写序号和冒号"]),
    (lambda t: t.replace("<!-- @answer 3: escalate:i-pc-1 => 接受 -->", "<!-- @answer 1: f-pc-1 => 接受 -->"),
     "@answer 1", ["第 {L} 行", "在第一段"]),
    (lambda t: t.replace("<!-- @answer 3: escalate:i-pc-1 => 接受 -->", "<!-- @answer 9: f-pc-1 => 接受 -->"),
     "@answer 9", ["第 {L} 行", "没有 @covers"]),
    (lambda t: t.replace("<!-- @answer 3: escalate:i-pc-1 => 接受 -->", "<!-- @answer 3: escalate:i-pc-1 -->"),
     "@answer 3", ["第 {L} 行", "编号和回答都不能空"]),
    (lambda t: t.replace("还算 2025-05-12", "还算 2025-05-08"), None, ["f-pc-92 的 2025-05-08 既答了还算又答了不算"]),
    (lambda t: t.replace("还算 2025-05-12", "还算 2025-02-30"), "还算 2025-02-30", ["第 {L} 行", "真实日期"]),
    (lambda t: t.replace("@days 3: f-pc-92 还算", "@days 3: f-pc-92 算"), "f-pc-92 算", ["第 {L} 行", "还算|不算"]),
    (lambda t: t.replace("@redefined 4: f-pc-3 =>", "@redefined 4: s-pc-3 =>"), "@redefined 4",
     ["第 {L} 行", "只能点名反馈编号"]),
    (lambda t: t.replace("<!-- @defer 5: 一轮最多 5 题，留到下一轮 -->", "<!-- @defer 5: -->"), "@defer 5",
     ["第 {L} 行", "要写理由"]),
    (lambda t: t.replace("<!-- @withdraw legacy:3: 那几张图已经不买了，这道题不成立 -->", "<!-- @withdraw legacy:3: -->"),
     "@withdraw", ["第 {L} 行", "理由不能空"]),
    (lambda t: t.replace("definition 「冲高后几天之内把阶跃涨幅吃掉大半」", "definition 冲高后"), "definition 冲高后",
     ["第 {L} 行", "「」括起来"]),
    (lambda t: t.replace("ledger plateau.new_hold -->", "ledger -->"), "ledger -->", ["第 {L} 行", "写账本那一行的 where"]),
    (lambda t: t.replace("none 会话定的 40 天", "maybe"), "maybe", ["第 {L} 行", "definition / ledger / none"]),
    (lambda t: t.replace("<!-- @out plateau.new_hold: ledger plateau.new_hold -->",
                         "<!-- @out plateau.no_dump: ledger plateau.new_hold -->"), "@out plateau.no_dump: ledger",
     ["第 {L} 行", "写了两次"]),
    (lambda t: t.replace("<!-- @end -->", "<!-- @end -->\n<!-- @outbound -->\n<!-- @end -->"), "@outbound -->\n",
     ["只能有一个"]),
    (lambda t: t.replace("2. 新特征「底部平稳」\n   <!-- @covers 2: w-pc-8 -->", "2. 新特征「底部平稳」 <!-- @covers 2: w-pc-8 -->"),
     "2. 新特征", ["第 {L} 行", "单独占一行"]),
    (lambda t: t.replace("=> 「定义放宽了，这条不算了」", "=> 定义放宽了，这条不算了"), "@redefined 4",
     ["第 {L} 行", "要用「」括起来"]),
    (lambda t: t.replace("@redefined 4: f-pc-3", "@redefined 4: f-pc-7"), "@redefined 4",
     ["第 {L} 行", "f-pc-7 不在第 4 条的 @covers 里"]),
    (lambda t: t.replace("@days 3: f-pc-92 还算", "@days 3: f-pc-93 还算"), "f-pc-93 还算",
     ["第 {L} 行", "f-pc-93 不在第 3 条的 @covers 里"]),
    (lambda t: t.replace("<!-- @defer 5: 一轮最多 5 题，留到下一轮 -->",
                         "<!-- @defer 5: 一轮最多 5 题，留到下一轮 -->\n<!-- @answer 5: legacy:2 => 选了 -->"), "@defer 5",
     ["第 {L} 行", "第 5 条既写了 @defer 又有回答"]),
    (lambda t: t.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: unjudged:s-pc-3 -->"), "@covers 2",
     ["第 {L} 行", "认不出的编号"]),
])

def test_errors_name_the_line(edit, needle, expect):
    text = edit(PLAN)
    with pytest.raises(PlanMarkError) as e:
        parse_plan(text)
    msg = str(e.value)
    line = _line_of(text, needle) if needle and "\n" not in needle else None
    for want in expect:
        assert want.replace("{L}", str(line)) in msg, msg


def test_unjudged_token_counts_as_covering_for_days():
    """逐天题写 unjudged:<反馈编号>;@days 点名的反馈只出现在 unjudged: 里也算在这一条的 @covers 里。"""
    marks = parse_plan(PLAN.replace("<!-- @covers 3: f-pc-92 escalate", "<!-- @covers 3: unjudged:f-pc-92 escalate"))
    assert "unjudged:f-pc-92" in marks.items[3].tokens and marks.days


def test_several_errors_reported_at_once():
    text = PLAN.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @cover 2: w-pc-8 -->").replace("<!-- @end -->\n", "")
    with pytest.raises(PlanMarkError) as e:
        parse_plan(text)
    assert len(e.value.problems) == 2
    assert f"第 {_line_of(text, '@cover 2')} 行" in e.value.problems[0]


def test_markers_inside_code_fences_are_not_parsed():
    """代码块里的标记(例如清单里引的一段示例)不解析,里面的段名也不认。"""
    text = PLAN.replace("## invalidation 一节（第 7 步照写）", "```\n二、要你定\n<!-- @covers 1: f-pc-99 -->\n"
                        "<!-- @bogus -->\n```\n## invalidation 一节（第 7 步照写）")
    m = parse_plan(text)
    assert m.items[1].tokens == ("f-pc-1", "f-pc-2", "s-pc-3", "pending:plateau.no_overhead")
    assert m.sections == {1: 5, 2: 12, 3: 25}


def test_line_token_and_note_lines():
    """note 的第几行:line:<记录编号>/<行号>(记录是反馈或样本,行号是正整数);note 按换行数行号,空白行占号、不列出,
    不认用户自己写的「1.」;只有旧写法的多行 note 要逐行给去处。"""
    assert token_problem("line:f-pc-108/2") is None and line_address("line:f-pc-108/2") == ("f-pc-108", 2)
    assert line_address("line:s-pc-1/1") == ("s-pc-1", 1) and line_token("f-pc-1", 3) == "line:f-pc-1/3"
    for bad in ("line:f-pc-108/0", "line:f-pc-108", "line:w-pc-1/1", "line:f-pc-108/x"):
        assert token_problem(bad) is not None and line_address(bad) is None
    assert parse_plan(PLAN.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: w-pc-8 line:f-pc-1/3 -->")
                      ).items[2].tokens == ("w-pc-8", "line:f-pc-1/3")
    assert note_lines("阶跃后回撤太多\n  \n才经历漫长阴跌") == [(1, "阶跃后回撤太多"), (3, "才经历漫长阴跌")]
    assert note_lines("2. 先写的第二句\n1. 后写的第一句")[0] == (1, "2. 先写的第二句")
    assert note_lines(None) == [] and note_lines("") == []
    assert line_mark(" 持续阴跌 ") == line_mark("持续阴跌") != line_mark("持续阴跌。") and len(line_mark("x")) == 6
    assert old_note_lines({"note": "a\nb"}) == [(1, "a"), (2, "b")]
    assert old_note_lines({"note": "a"}) == [] and old_note_lines({"note": "a\nb", "lines": [{"body": ["a"]}]}) == []
    assert line_problem("f-pc-1", "a\n\nb", 3) is None
    assert line_problem("f-pc-1", "a\n\nb", 2) == "f-pc-1 的 note 没有第 2 行(有字的行是第 1、3 行;按换行数,只有一行的是 1)"


def test_new_shape_tokens():
    """原话里的引用与切法记录的编号:mention:<记录>/<行>/<第几处>、feature-group:<特征编号>、text:<记录>/<行>、
    stretch:<记录>/<行>、cut: / deny: / add:<切法记录编号>;写法不对的认不出。组名里有空格、逗号、顿号时用「」括起来,
    解析时「」里面不切、随后去掉这对「」。"""
    for ok in ("mention:f-pc-1/2/1", "mention:s-pc-3/1/2", "feature-group:w-pc-4", "text:f-pc-1/2", "stretch:f-pc-1/1",
               "cut:c-pc-3", "deny:c-pc-5", "add:c-upc-7", "escalate:w-pc-4", "escalate:f-pc-1/2"):
        assert token_problem(ok) is None, ok
    for bad in ("mention:f-pc-1/2", "mention:f-pc-1/0/1", "mention:w-pc-1/1/1", "text:f-pc-1", "text:w-pc-1/1",
                "stretch:f-pc-1/x", "cut:f-pc-1", "deny:c-pc", "feature-group:", "feature-group:持续阴跌",
                "feature-group:f-pc-1", "claim:f-pc-1/1"):
        assert token_problem(bad) is not None, bad
    assert line_address("mention:f-pc-1/2/3", "mention") == ("f-pc-1", 2, 3)
    assert line_address("text:f-pc-1/2", "text") == ("f-pc-1", 2) and line_address("text:f-pc-1/2") is None
    assert (mention_token("f-pc-1", 2, 1), text_token("f-pc-1", 2), stretch_token("s-pc-1", 1)) == (
        "mention:f-pc-1/2/1", "text:f-pc-1/2", "stretch:s-pc-1/1")
    assert cut_token({"id": "c-pc-1"}) == "cut:c-pc-1" and cut_token({"id": "c-pc-2", "deny": True}) == "deny:c-pc-2"
    assert cut_token({"id": "c-pc-3", "add": True}) == "add:c-pc-3"
    assert feature_group_token("w-pc-4") == "feature-group:w-pc-4"
    assert escalate_token("a b") == "escalate:「a b」" and escalate_token("i-pc-1") == "escalate:i-pc-1"
    plan = PLAN.replace("<!-- @covers 2: w-pc-8 -->",
                        "<!-- @covers 2: w-pc-8 feature-group:w-pc-8、escalate:「a b」,text:f-pc-1/1 -->")
    assert parse_plan(plan).items[2].tokens == ("w-pc-8", "feature-group:w-pc-8", "escalate:a b", "text:f-pc-1/1")


def test_atom_tokens_no_longer_accepted():
    """按原子写的旧编号不再收(D27:清单里没有这种存量):atom:、atom-group:、escalate:atom: 都报认不出,并写明一处引用、
    一个特征的全部各处、升级的组现在各怎么写。"""
    for old in ("atom:f-pc-1/2/1", "atom-group:持续阴跌", "escalate:atom:持续阴跌"):
        why = token_problem(old)
        assert why is not None and "按原子写的旧写法不再收" in why and "mention:" in why and "feature-group:" in why, old
    with pytest.raises(PlanMarkError) as e:
        parse_plan(PLAN.replace("<!-- @covers 2: w-pc-8 -->", "<!-- @covers 2: w-pc-8 atom-group:持续阴跌 -->"))
    assert any("atom-group:持续阴跌" in p and "旧写法" in p for p in e.value.problems)


def test_has_words():
    assert has_words("，坐实派发") and has_words("→") and not has_words("，、。 ") and not has_words(None)
