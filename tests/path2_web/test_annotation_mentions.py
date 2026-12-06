"""认引用的规则(path2_web/annotation/mentions.py;规格 .scratch/feature-unification/spec.md 第 2 节「认的规则」、
第 12 节第 1 条)。

钉住的要求:
- 共用例句表 fixtures/mention_examples.json 逐例、逐处给出写好的答案(位置、字、特征、状态、旧名或没接上、记录种类);
  前端 annotate/mentions.ts 过同一份文件(path2_web_ui/tests/annotate.mention-examples.spec.ts),两边逐处相同;
- 例句表覆盖要求的各类(三种状态、长名字盖短名字、特征定义写到自己、旧名、自动匹配关着、主动引用作边界、规格
  第 13 节「这句算不算引用」表的每一行),少了哪一类这里就失败;
- 记录种类只收五种(会话自己写的字给 None),给错了报错。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from path2_web.annotation.mentions import KINDS, mentions

FIXTURES = Path(__file__).parent / "fixtures"
DOC = json.loads((FIXTURES / "mention_examples.json").read_text(encoding="utf-8"))
CASES = DOC["cases"]

# 规格第 13 节「这句算不算引用、读成什么」表的 16 行(「大涨幅,放量」那一行的两种情形拆成两例);这里只写每行的开头,
# 例句表的 row 以它起头
TABLE_ROWS = (
    "RGTI s-pc-47", "CBUS f-pc-114", "CAPR f-pc-104", "IXHL f-pc-94", "CRNC f-pc-74", "JZ f-pc-108",
    "pattern 定义:右侧在企稳后站上新平台", "pattern 定义:大涨幅,放量(算引用放量)",
    "pattern 定义:大涨幅,放量(用户对这一处 to text 后不算)", "站上新平台的定义", "派发的定义里出现的「派发」",
    "(设想)用户新建「不稳定」", "(设想)只有「稳定」这个特征", "(设想)「稳定」改名「企稳」后",
    "(设想)反馈里写「企稳」", "(设想)对「持续阴跌」点 all to text 后", "(设想)框的 note 里写「放量不够」",
)
# 票要求例句表逐类覆盖的各类
CATEGORIES = ("三种状态", "主动引用", "自动匹配", "退出", "长名字盖住短名字", "特征定义写到自己", "没标的旧名不算",
              "主动引用写着旧名", "没接上", "自动匹配关着", "主动引用是边界", "同名的两条", "位置单位", "表")


@pytest.mark.parametrize("case", CASES, ids=[f"{c['no']}-{c['name']}" for c in CASES])
def test_mention_examples(case):
    got = mentions(case["body"], case["kind"], case["features"], owner=case["owner"], history=case["history"],
                   exits=case["exits"])
    assert [m.as_dict() for m in got] == case["expect"], case["name"]


def test_examples_cover_every_required_kind_of_case():
    covered = {k for c in CASES for k in c["covers"]}
    assert set(CATEGORIES) <= covered, set(CATEGORIES) - covered
    rows = [c["row"] for c in CASES if c["row"]]
    for head in TABLE_ROWS:
        assert any(r.startswith(head) for r in rows), head
    assert {c["kind"] for c in CASES} == set(KINDS)
    assert {m["state"] for c in CASES for m in c["expect"]} == {"marked", "auto_matched", "exited"}
    assert {m["link"] for c in CASES for m in c["expect"]} == {"current", "former", "unlinked"}


def test_case_numbers_are_unique():
    assert len({c["no"] for c in CASES}) == len(CASES)


def test_session_text_has_no_kind_and_ignores_the_auto_match_switch():
    """会话自己写的字(mapping 说明、账本行)给 None:照同一条规则认,自动匹配开关不管它(开关只管用户写的五种文字);
    给错了种类报错。"""
    feats = [{"id": "w-1", "name": "放量", "auto_match": False}]
    (m,) = mentions("放量不够", None, feats)
    assert (m.kind, m.state, m.fids) == (None, "auto_matched", ("w-1",))
    assert mentions("放量不够", "feedback", feats) == []
    with pytest.raises(ValueError):
        mentions("放量", "note", feats)
