"""发给用户的字查内部词(path2_web/annotation/internal_words.py)。

钉住的要求(spec §4.3、D29,票 10 验收第 3 条):
- D29 的每类各一例被拦:反馈编号、特征编号(及别的记录编号)、脚本名(及文件名、命令)、内部字段名(下划线、点连、
  驼峰)、步骤号(四步之外的步数、步里的第几条、文档节号、红线编号);
- 放过:词表里的词(带下划线的也算,如 off_pattern、pos_sample)、给的 node 名、他看得见的四步(「第 2 步，共 4 步」
  「step 2/4」)、股票代码、日期、小数、普通英文词;
- 同一个词只报一次,按出现先后;词表按词头读,_Avoid_ 行里的说法不算放过;
- 摆题的命令遇到内部词拒摆(05、06 的题;起草题不查,出处里本来就带记录编号)。
"""
from __future__ import annotations

import pytest

from path2_web.annotation import internal_words as iw


@pytest.mark.parametrize("text, word, kind", [
    ("你在 f-pc-92 里说的", "f-pc-92", "反馈编号"),
    ("f-pc-92/1 那一行", "f-pc-92/1", "反馈编号"),
    ("派发（w-pc-115）的定义", "w-pc-115", "特征编号"),
    ("样本s-upc-33", "s-upc-33", "样本编号"),
    ("切法 c-pc-3 对上了", "c-pc-3", "切法记录编号"),
    ("待办 t-4 到期", "t-4", "待办编号"),
    ("批次 pc-20261117T092851.171Z-301 写的", "pc-20261117T092851.171Z-301", "标注批次编号"),
    ("毛病 upc-20261214T030405.678Z 修好了", "upc-20261214T030405.678Z", "毛病或说明编号"),
    ("用 ledger.py 记了", "ledger.py", "脚本名或文件名"),
    ("见 mapping.yaml", "mapping.yaml", "脚本名或文件名"),
    ("加了 --round", "--round", "命令"),
    ("账本 by_session 里", "by_session", "内部字段名"),
    ("改了 plateau.no_dump 的门槛", "plateau.no_dump", "内部字段名"),
    ("isOwnFeedback 判的", "isOwnFeedback", "内部字段名"),
    ("这是第 5 步", "第 5 步", "步骤号"),
    ("照第 4 步第 4 条", "第 4 步第 4 条", "步骤号"),
    ("见 §4.4", "§4.4", "步骤号"),
    ("ledger.md 第 3 节", "第 3 节", "步骤号"),
    ("按红线 10", "红线 10", "步骤号"),
    ("step 7 of the round", "step 7", "步骤号"),
])
def test_each_internal_kind_is_caught(text, word, kind):
    assert iw.Hit(word, kind) in iw.find(text), iw.find(text)


@pytest.mark.parametrize("text", [
    "（第 2 步，共 4 步：我在出题，你可以照常看图）",
    "页头 step 2/4",
    "off_pattern 的那几天",
    "那天是 pos_sample",
    "bo_only 那一版",
    "只看 new_plat 这一段",
    "INDO 2024-10-21 该买，涨了 11.8%，比 1.5 倍还多",
    "页面上的 matched、unjudged 两格",
    "e.g. 这样",
    "q-pc-5（CAPR 那三天算不算派发）还没答",        # 题号写在页面的题头上
])
def test_plain_text_glossary_words_and_node_names_pass(text):
    assert iw.find(text, {"new_plat"}) == []


def test_node_name_only_passes_when_given():
    assert iw.find("只看 new_plat 这一段") == [iw.Hit("new_plat", "内部字段名")]


def test_allowed_is_the_pattern_name_and_its_node_names():
    """pattern 名是他起的、node 名他在页面上看得到:都放过;还没有 app 的 pattern 只放过它自己的名字。"""
    assert iw.allowed("new_step") == ("new_step", "plateau", "old_plat", "step", "new_plat", "today")
    assert iw.find("new_step 里只看 new_plat 这一段", iw.allowed("new_step")) == []
    assert iw.allowed("没有_app") == ("没有_app",)


def test_each_word_reported_once_in_order():
    hits = iw.find("f-pc-2 和 by_session，又是 f-pc-2，跑 freeze.py")
    assert [h.word for h in hits] == ["f-pc-2", "by_session", "freeze.py"]
    assert "「f-pc-2」（反馈编号）" in iw.describe(hits)


def test_glossary_heads_only(tmp_path):
    """词头里 / 与顿号分开的说法都放过;_Avoid_ 行里的不算。"""
    (tmp_path / "path2").mkdir()
    (tmp_path / "path2" / "GLOSSARY.md").write_text(
        "**pos_sample / 正样本日**：\n说明\n_Avoid_: old_name —— 退役了\n\n**in_hit、off_pattern**：\n", encoding="utf-8")
    iw.glossary_words.cache_clear()
    try:
        assert iw.glossary_words(tmp_path) == {"pos_sample", "正样本日", "in_hit", "off_pattern"}
        assert [h.word for h in iw.find("pos_sample 与 old_name、in_hit", root=tmp_path)] == ["old_name"]
    finally:
        iw.glossary_words.cache_clear()


def test_without_records_drops_only_the_ids():
    """去编号:毛病编号换成「另一条」,批次、反馈(带行号)、待办的编号去掉;题号、文件名、步骤号、股票与日期照留。"""
    text = "先前记在 upc-20261218T154328.431Z；反馈 f-pc-92/2 与题 q-upc-7 在 pc-20261214T070809.123Z-5 里，待办 t-3，见 a.py"
    assert iw.without_records(text) == "先前记在另一条；反馈与题 q-upc-7 在里，待办，见 a.py"
    assert iw.without_records("GOVX 2025-08-01 第 3 步") == "GOVX 2025-08-01 第 3 步"
