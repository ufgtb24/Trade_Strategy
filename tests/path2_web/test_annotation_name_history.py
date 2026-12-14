"""名字历史:重放后列得出每个特征以前叫过什么、被并掉的并进了谁(path2_web/annotation/store.py 模块说明
「改名、合并与名字历史」)。

钉住的要求:
- 改名:还在的特征列出以前叫过的名字(不含现名),by_name 里旧名指向它;一个名字先后被两个特征叫过,两个都列;
- 合并按引用也认得出(删掉被并的特征的那一批里,写着它名字的原子换成留下那个的名字),没有框也认;
  建一个特征、标 3 处、改名、再并进另一个,列出的和实际做的一致;按框认的旧合并照旧认得出;
- 连着并两次跟到最后那一个;拆回之后不再列成并进了谁;拆回后再删一次,那次旧合并不认回来(merges 也不再列);
- 认不出去向的不带 survivor:那一批只有一条删除(被并的特征只在盲看标记里被引用;合并的那台机器当时一处引用都
  看不到),对到的名字有重名,两台机器互相并成环;
- 正常的放过:只删、退成普通的字再删、同一批里给别的特征改名,都不算合并;
- 已删的特征叫过的名字不进 by_name(残留引用显示成没接上、不代认),哪怕还在的特征也叫过它;
- 按引用认出的合并也进 merges(还能拆回),带上那一批里换掉被并名字的原话改前改后的值(texts);按框认出的同一批也
  换了字时同样带;没换字的不带 texts;拆回之后不再列;
- 两台机器重放出同一份名字历史;
- by_name 原样当认引用规则(path2_web/annotation/mentions.py)的 history 用:写着旧名的主动引用认成改名后的那个。
例子标注的 golden 重放见 test_annotation_store.py;真标注拷贝上除 name_history 外逐键不变见票 03 的 FU-V2 证据脚本
(要取开工前那个提交的代码)。
"""
from __future__ import annotations

from path2_web.annotation import mentions, store
from tests.path2_web.test_annotation_store import (
    FIXTURE, _adir, _at, _box, _cfg, _delete, _feature, _lblind, _lfb, _line, _rev, _sync)

_DAYS = ("2024-03-08", "2024-03-11", "2024-03-12")      # 三处反馈的日子


def _history(cfg) -> dict:
    return store.read_annotations(cfg)["name_history"]


def _mentions(cfg, name, fids=("f-pc-3", "f-pc-4", "f-pc-5"), *, new=False, exit_=False) -> list[dict]:
    """三处反馈,每处原话里一个写着 name 的原子(exit_ 为真时是退成普通的字的那一处)。new 为真是新建,否则改写。"""
    elem = {"exit": name, "prior": "atom"} if exit_ else {"atom": name}
    return [_lfb(fid, day, [_line("回踩之后", elem)], base=None if new else _rev(cfg, "feedback", fid))
            for fid, day in zip(fids, _DAYS)]


def _merge_by_mentions(cfg, fid, into_name, *, now) -> None:
    """照和票 16 约定的那一批并掉 fid:删掉它,三处原话里的原子换成留下那个的名字。"""
    store.append_batch(cfg, [_delete("feature", fid, _rev(cfg, "feature", fid)), *_mentions(cfg, into_name)], now=now)


# ---------------------------------------------------------------- 改名

def test_golden_v1_lists_rename_and_box_merge():
    """例子文件里 pc 把「回调」改名「回踩」、upc 把「缩量」按框并进「回踩」:按框认的旧合并照旧认得出。"""
    assert _history(_cfg(FIXTURE / "batches", "pc")) == {
        "features": [{"id": "w-pc-2", "former_names": ["回调"]},
                     {"id": "w-upc-1", "former_names": ["缩量"], "deleted": True, "survivor": "w-pc-2"}],
        "by_name": {"回调": ["w-pc-2"]}}


def test_name_used_by_two_features_lists_both(tmp_path):
    """「稳定」先是 A 的名字、A 改名后又给了 B:B 还叫它时旧名只指向 A(现名由规则优先);B 也改名后两个都列;
    A 改回「稳定」后它只算 A 的现名,旧名里只剩 B。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "稳定")], now=_at(9))
    store.append_batch(cfg, [_feature("w-pc-1", "企稳", base=_rev(cfg, "feature", "w-pc-1")),
                             _feature("w-pc-2", "稳定")], now=_at(9, 5))
    assert _history(cfg) == {"features": [{"id": "w-pc-1", "former_names": ["稳定"]}], "by_name": {"稳定": ["w-pc-1"]}}
    store.append_batch(cfg, [_feature("w-pc-2", "平稳", base=_rev(cfg, "feature", "w-pc-2"))], now=_at(9, 10))
    assert _history(cfg)["by_name"] == {"稳定": ["w-pc-1", "w-pc-2"]}
    store.append_batch(cfg, [_feature("w-pc-1", "稳定", base=_rev(cfg, "feature", "w-pc-1"))], now=_at(9, 15))
    assert _history(cfg) == {
        "features": [{"id": "w-pc-1", "former_names": ["企稳"]}, {"id": "w-pc-2", "former_names": ["稳定"]}],
        "by_name": {"企稳": ["w-pc-1"], "稳定": ["w-pc-2"]}}


def test_by_name_is_the_rule_history_input(tmp_path):
    """「企稳」改名「稳住」后,原话里还写着{企稳}的主动引用,把 by_name 原样交给认引用的规则,认成改名后的那个(旧名)。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳")], now=_at(9))
    store.append_batch(cfg, [_feature("w-pc-1", "稳住", base=_rev(cfg, "feature", "w-pc-1"))], now=_at(9, 5))
    r = store.read_annotations(cfg)
    [m] = mentions.mentions(["回踩之后", {"atom": "企稳"}], "feedback", r["state"]["features"],
                            history=r["name_history"]["by_name"])
    assert (m.text, m.fids, m.state, m.link) == ("企稳", ("w-pc-1",), mentions.MARKED, mentions.FORMER)


def test_never_renamed_features_not_listed(tmp_path):
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "缩量", definition="量比前段小")], now=_at(9))
    store.append_batch(cfg, [_feature("w-pc-2", "缩量", definition="量比前段小一半",
                                      base=_rev(cfg, "feature", "w-pc-2"))], now=_at(9, 5))
    assert _history(cfg) == {"features": [], "by_name": {}}


# ---------------------------------------------------------------- 合并(FU-V2 的例子)

def test_renamed_then_merged_by_mentions(tmp_path):
    """建「企稳」、在三处反馈的原话里标它、改名「稳住」(三处引用的字一起换)、再并进「平台」(没有框):
    列得出它以前叫过「企稳」「稳住」、并进了「平台」;被并掉的名字不进 by_name;这次合并进 merges,没有框,
    带着三处原话改前({稳住})改后({平台})的值。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台"), *_mentions(cfg, "企稳", new=True)],
                       now=_at(9))
    store.append_batch(cfg, [_feature("w-pc-1", "稳住", base=_rev(cfg, "feature", "w-pc-1")), *_mentions(cfg, "稳住")],
                       now=_at(9, 5))
    assert _history(cfg) == {"features": [{"id": "w-pc-1", "former_names": ["企稳"]}], "by_name": {"企稳": ["w-pc-1"]}}
    _merge_by_mentions(cfg, "w-pc-1", "平台", now=_at(9, 10))
    r = store.read_annotations(cfg)
    assert r["name_history"] == {
        "features": [{"id": "w-pc-1", "former_names": ["企稳", "稳住"], "deleted": True, "survivor": "w-pc-2"}],
        "by_name": {}}
    [m] = r["merges"]
    assert (m["feature"], m["into"], m["boxes"]) == ({"id": "w-pc-1", "name": "稳住"}, "w-pc-2", [])
    assert [(t["kind"], t["id"]) for t in m["texts"]] == [("feedback", f) for f in ("f-pc-3", "f-pc-4", "f-pc-5")]
    assert [t["before"]["lines"][0]["body"][1] for t in m["texts"]] == [{"atom": "稳住"}] * 3
    assert [t["after"]["lines"][0]["body"][1] for t in m["texts"]] == [{"atom": "平台"}] * 3
    assert m["texts"][0]["before"]["symbol"] == "AAPL"


def test_merge_by_boxes_and_mentions_carries_both_and_split_back_drops_it(tmp_path):
    """按框并掉、同一批也把原话里写着它的原子换成留下那个的名字:merges 里那条既有框、也有原话;别处没被换的原话
    (只写着别的特征的)不进 texts。拆回(特征用原编号放回、框和原话改回)之后不再列。只按框并、没换字的不带 texts。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台"), _feature("w-pc-6", "放量"),
                             _box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-1"),
                             *_mentions(cfg, "企稳", new=True),
                             _lfb("f-pc-8", "2024-03-14", [_line("另一处", {"atom": "放量"})], base=None)], now=_at(9))
    a_rev = _rev(cfg, "feature", "w-pc-1")
    store.append_batch(cfg, [_box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-2", base=_rev(cfg, "box", "b-pc-7")),
                             _delete("feature", "w-pc-1", a_rev), *_mentions(cfg, "平台"),
                             _lfb("f-pc-8", "2024-03-14", [_line("另一处", {"atom": "放量"}), _line("补一句")],
                                  base=_rev(cfg, "feedback", "f-pc-8"))], now=_at(9, 5))
    [m] = store.read_annotations(cfg)["merges"]
    assert m["into"] == "w-pc-2"
    assert [b["id"] for b in m["boxes"]] == ["b-pc-7"]
    assert [t["id"] for t in m["texts"]] == ["f-pc-3", "f-pc-4", "f-pc-5"]
    store.append_batch(cfg, [_feature("w-pc-1", "企稳", base=a_rev),
                             _box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-1", base=_rev(cfg, "box", "b-pc-7")),
                             *_mentions(cfg, "企稳")], now=_at(9, 10))
    assert store.read_annotations(cfg)["merges"] == []

    store.append_batch(cfg, [_box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-6", base=_rev(cfg, "box", "b-pc-7")),
                             _delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1"))], now=_at(9, 15))
    [m] = store.read_annotations(cfg)["merges"]
    assert m["into"] == "w-pc-6" and "texts" not in m


def test_merge_chain_followed_to_last_and_split_back_drops_it(tmp_path):
    """A 按引用并进 B,B 再按框并进 C:A、B 都跟到 C。拆回 B 后 A 跟到 B、B 不再是被并掉的;拆回 A 后什么都不列。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "量大"), _feature("w-pc-6", "持续放量"),
                             _box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-2"), *_mentions(cfg, "放量", new=True)],
                       now=_at(9))
    a_rev = _rev(cfg, "feature", "w-pc-1")
    _merge_by_mentions(cfg, "w-pc-1", "量大", now=_at(9, 5))
    b_rev, box_rev = _rev(cfg, "feature", "w-pc-2"), _rev(cfg, "box", "b-pc-7")
    store.append_batch(cfg, [_box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-6", base=box_rev),
                             _delete("feature", "w-pc-2", b_rev), *_mentions(cfg, "持续放量")], now=_at(9, 10))
    assert _history(cfg)["features"] == [
        {"id": "w-pc-1", "former_names": ["放量"], "deleted": True, "survivor": "w-pc-6"},
        {"id": "w-pc-2", "former_names": ["量大"], "deleted": True, "survivor": "w-pc-6"}]

    # 拆回 B:B 用原编号放回,框和原话改回去
    store.append_batch(cfg, [_feature("w-pc-2", "量大", base=b_rev),
                             _box("b-pc-7", "2024-03-01", "2024-03-05", "w-pc-2", base=_rev(cfg, "box", "b-pc-7")),
                             *_mentions(cfg, "量大")], now=_at(9, 15))
    assert _history(cfg) == {"features": [{"id": "w-pc-1", "former_names": ["放量"], "deleted": True, "survivor": "w-pc-2"}],
                             "by_name": {}}
    store.append_batch(cfg, [_feature("w-pc-1", "放量", base=a_rev), *_mentions(cfg, "放量")], now=_at(9, 20))
    assert _history(cfg) == {"features": [], "by_name": {}}


def test_split_back_then_deleted_again_is_not_merged(tmp_path):
    """按框并掉、拆回、之后又单独删掉:那次旧合并不认回来,名字历史不带 survivor,merges 也不再列它。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "量大"),
                             _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-2")], now=_at(9))
    b_rev = _rev(cfg, "feature", "w-pc-2")
    store.append_batch(cfg, [_box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1", base=_rev(cfg, "box", "b-pc-3")),
                             _delete("feature", "w-pc-2", b_rev)], now=_at(9, 5))
    assert [m["into"] for m in store.read_annotations(cfg)["merges"]] == ["w-pc-1"]
    store.append_batch(cfg, [_feature("w-pc-2", "量大", base=b_rev),
                             _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-2", base=_rev(cfg, "box", "b-pc-3"))],
                       now=_at(9, 10))
    store.append_batch(cfg, [_box("b-pc-3", "2024-03-01", "2024-03-05", None, base=_rev(cfg, "box", "b-pc-3")),
                             _delete("feature", "w-pc-2", _rev(cfg, "feature", "w-pc-2"))], now=_at(9, 15))
    r = store.read_annotations(cfg)
    assert r["name_history"]["features"] == [{"id": "w-pc-2", "former_names": ["量大"], "deleted": True}]
    assert r["merges"] == []


def test_name_of_a_deleted_feature_stays_out_of_by_name(tmp_path):
    """A「稳定」被盲看标记引用、按框并进「平台」;之后 B 起名「稳定」又改名「平稳」。写着「稳定」的残留引用可能指 A
    也可能指 B,说不准:「稳定」不进 by_name(不能因为 A 已删就只剩 B、认给 B)。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "稳定"), _feature("w-pc-2", "平台"),
                             _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1"),
                             _lblind("f-pc-4", "2024-03-08", [_line("看着像", {"atom": "稳定"})])], now=_at(9))
    store.append_batch(cfg, [_box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-2", base=_rev(cfg, "box", "b-pc-3")),
                             _delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1"))], now=_at(9, 5))
    store.append_batch(cfg, [_feature("w-pc-5", "稳定")], now=_at(9, 10))
    store.append_batch(cfg, [_feature("w-pc-5", "平稳", base=_rev(cfg, "feature", "w-pc-5"))], now=_at(9, 15))
    assert _history(cfg) == {
        "features": [{"id": "w-pc-1", "former_names": ["稳定"], "deleted": True, "survivor": "w-pc-2"},
                     {"id": "w-pc-5", "former_names": ["稳定"]}],
        "by_name": {}}


# ---------------------------------------------------------------- 认不出去向的

def test_merge_with_only_blind_mentions_is_not_recognized(tmp_path):
    """被并的特征没有框、主动引用只在盲看标记里(改不了,那一批里没有字可换):那一批只有一条删除,认不出并进了谁。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台"),
                             _lblind("f-pc-3", "2024-03-08", [_line("看着像", {"atom": "企稳"})])], now=_at(9))
    store.append_batch(cfg, [_delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1"))], now=_at(9, 5))
    assert _history(cfg) == {"features": [{"id": "w-pc-1", "former_names": ["企稳"], "deleted": True}], "by_name": {}}


def test_merge_by_machine_that_sees_no_mentions_is_not_recognized(tmp_path):
    """upc 在原话里标了三处「企稳」,还没同步到 pc 时 pc 就把它并进「平台」:pc 那一批只有一条删除,认不出。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台")], now=_at(9))
    _sync(pc_dir, upc_dir)
    store.append_batch(upc, _mentions(upc, "企稳", fids=("f-upc-3", "f-upc-4", "f-upc-5"), new=True), now=_at(9, 5))
    store.append_batch(pc, [_delete("feature", "w-pc-1", _rev(pc, "feature", "w-pc-1"))], now=_at(9, 10))
    _sync(pc_dir, upc_dir)
    assert _history(pc) == _history(upc) == {
        "features": [{"id": "w-pc-1", "former_names": ["企稳"], "deleted": True}], "by_name": {}}


def test_ambiguous_target_name_is_not_recognized(tmp_path):
    """两台机器各建了一条「平台」(重名):原话换成「平台」认不出是哪一条,不带 survivor。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台"), *_mentions(pc, "企稳", new=True)],
                       now=_at(9))
    store.append_batch(upc, [_feature("w-upc-1", "平台")], now=_at(9, 1))
    _sync(pc_dir, upc_dir)
    _merge_by_mentions(pc, "w-pc-1", "平台", now=_at(9, 5))
    assert _history(pc)["features"] == [{"id": "w-pc-1", "former_names": ["企稳"], "deleted": True}]


def test_two_machines_merging_into_each_other_is_not_followed(tmp_path):
    """同步前 pc 把 A 按框并进 B、upc 把 B 按框并进 A:同步后两个都删了、互相指,绕成环,都不带 survivor。"""
    pc_dir, upc_dir = _adir(tmp_path, "pc"), _adir(tmp_path, "upc")
    pc, upc = _cfg(pc_dir, "pc"), _cfg(upc_dir, "upc")
    store.append_batch(pc, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "量大"),
                            _box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-1"),
                            _box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-2")], now=_at(9))
    _sync(pc_dir, upc_dir)
    store.append_batch(pc, [_box("b-pc-3", "2024-03-01", "2024-03-05", "w-pc-2", base=_rev(pc, "box", "b-pc-3")),
                            _delete("feature", "w-pc-1", _rev(pc, "feature", "w-pc-1"))], now=_at(9, 5))
    store.append_batch(upc, [_box("b-pc-4", "2024-03-06", "2024-03-08", "w-pc-1", base=_rev(upc, "box", "b-pc-4")),
                             _delete("feature", "w-pc-2", _rev(upc, "feature", "w-pc-2"))], now=_at(9, 6))
    _sync(pc_dir, upc_dir)
    assert _history(pc) == _history(upc) == {
        "features": [{"id": "w-pc-1", "former_names": ["放量"], "deleted": True},
                     {"id": "w-pc-2", "former_names": ["量大"], "deleted": True}],
        "by_name": {}}


# ---------------------------------------------------------------- 正常的放过

def test_plain_delete_and_to_text_then_delete_are_not_merges(tmp_path):
    """只删一个特征;把三处引用退成普通的字、同一批删掉它:都不算合并(没有哪个原子换成别的特征的名字)。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "备用"), _feature("w-pc-6", "平台"),
                             *_mentions(cfg, "企稳", new=True)], now=_at(9))
    store.append_batch(cfg, [_delete("feature", "w-pc-2", _rev(cfg, "feature", "w-pc-2"))], now=_at(9, 5))
    store.append_batch(cfg, [_delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1")),
                             *_mentions(cfg, "企稳", exit_=True)], now=_at(9, 10))
    assert _history(cfg)["features"] == [{"id": "w-pc-1", "former_names": ["企稳"], "deleted": True},
                                         {"id": "w-pc-2", "former_names": ["备用"], "deleted": True}]


def test_rename_in_same_batch_as_deleting_another_is_not_a_merge(tmp_path):
    """同一批里给「放量」改名「量大」(三处引用一起换)、又删掉一个没人用的特征:被删的那个不算并进「量大」。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "放量"), _feature("w-pc-2", "备用"), *_mentions(cfg, "放量", new=True)],
                       now=_at(9))
    store.append_batch(cfg, [_feature("w-pc-1", "量大", base=_rev(cfg, "feature", "w-pc-1")),
                             _delete("feature", "w-pc-2", _rev(cfg, "feature", "w-pc-2")), *_mentions(cfg, "量大")],
                       now=_at(9, 5))
    assert _history(cfg) == {"features": [{"id": "w-pc-1", "former_names": ["放量"]},
                                          {"id": "w-pc-2", "former_names": ["备用"], "deleted": True}],
                             "by_name": {"放量": ["w-pc-1"]}}


def test_mention_added_without_losing_the_deleted_name_is_not_a_merge(tmp_path):
    """删「企稳」的同一批里,别处原话多了一个「平台」,但没有哪处少了「企稳」:不算并进「平台」。"""
    cfg = _cfg(_adir(tmp_path), "pc")
    store.append_batch(cfg, [_feature("w-pc-1", "企稳"), _feature("w-pc-2", "平台"),
                             _lblind("f-pc-6", "2024-03-15", [_line("看着像", {"atom": "企稳"})]),
                             *_mentions(cfg, "放量", new=True)], now=_at(9))
    store.append_batch(cfg, [_delete("feature", "w-pc-1", _rev(cfg, "feature", "w-pc-1")), *_mentions(cfg, "平台")],
                       now=_at(9, 5))
    assert _history(cfg)["features"] == [{"id": "w-pc-1", "former_names": ["企稳"], "deleted": True}]
