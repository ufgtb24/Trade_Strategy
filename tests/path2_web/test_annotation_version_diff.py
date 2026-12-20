"""这一版变了什么(path2_web/annotation/version_diff.py)的命令与对外几样:改了几处的条数、只出几节、命令行外壳。
各节的内容(①～⑥ 与切法)在 test_annotation_revision.py 里经 _report 钉住;这里只钉新流程直接用到的入口。

只用合成数据(test_annotation_revision 的 env:假 app、临时标注与 mapping),不读行情。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from path2_web.annotation import ledger as L
from path2_web.annotation import version_diff as VD
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _cut, _fb, _line, _lines_fb, _ref, _sample, _save, _section, _start, _with_nodes, env)


def _changed_round(env):
    """一轮:f-pc-1 从 matched 变 unmatched、f-pc-2 变成基准 node 对不上、f-pc-3 一直 unmatched;改 app 前后买点不同。"""
    _save(env, _fb("f-pc-1", "AAA", D[10]),
          _fb("f-pc-2", "AAA", D[35], D[36], target="family", family_start=D[30], reference=_ref(D[30])),
          _fb("f-pc-3", "AAA", D[60], D[62], target="range"), _sample("s-pc-4", "AAA", D[70]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[30]: [D[35], D[36]], D[68]: [D[70]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[68]: [D[70]]})}
    return env.round()


def test_feedback_changes_is_the_changed_rows_of_section_one(env):
    """改了几处 = feedback_changes 的条数 = ① 逐条列出的那几行(其余几条没变)。"""
    R = _changed_round(env)
    d = VD.compare("p", R, cfg=env.cfg, registry=env.registry)
    changes = VD.feedback_changes(d)
    assert [(fid, old, new) for fid, old, new in changes] == [("f-pc-1", "matched", "unmatched"),
                                                              ("f-pc-2", "matched", "lost")]
    sec = _section(VD.render(d, ("feedback",)), "① ")
    assert sum(1 for l in sec.splitlines() if l.startswith("- [") and " → " in l) == len(changes)
    assert "其余 1 条没变。" in sec


def test_render_only_given_parts_in_given_order(env):
    """parts 只出给的几节,按给的先后;不认的节名报错。"""
    d = VD.compare("p", _changed_round(env), cfg=env.cfg, registry=env.registry)
    heads = [l for l in VD.render(d, ("samples", "feedback")).splitlines() if l.startswith("## ")]
    assert heads == ["## ⑤ 样本结论的翻转", "## ⑥ 删掉、挪走的正样本", "## ① 反馈的状态（改了几处）"]
    with pytest.raises(ValueError, match="不认这几节"):
        VD.render(d, ("report",))


def _said(at: str, value: str = "pos") -> dict:
    return {"value": value, "quote": "这天就该买", "at": at}


def _two_rounds_with_dialog_samples(env, *between) -> tuple[Path, Path, Path]:
    """两轮:第 1 轮定格前就说过 D60 是正样本(对话);两轮之间在对话里把页面上的负样本 s-pc-5 那天(D15)改说成正样本、
    新说 D40 是正样本;第 2 轮定格后又在对话里说 D80(一轮中途);改 app 砍掉 D60、新长 D40。between 是两轮之间在页面
    上另存的标注。返回 (R1, R2, mapping 文件)。"""
    mfile = Path(env.round("x").parent.parent / "mappings" / "bo_only.yaml")
    _save(env, _sample("s-pc-5", "AAA", D[15], judgment="neg"))
    env.write_mapping(session={"format": 2, "user": {"places": {f"sample AAA {D[60]}": _said("2026-01-02T09:00:00Z")}}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]], D[59]: [D[60]], D[79]: [D[80]]})}
    R1 = env.round("p/2026-12-14-1.json")
    R1.parent.mkdir(parents=True, exist_ok=True)
    L.freeze_round("p", R1, cfg=env.cfg, registry=env.registry)
    R1.with_name(R1.stem + ".handback.md").write_text("改了 0 处。\n", encoding="utf-8")
    _say(mfile, {f"sample AAA {D[15]}": _said("2030-01-01T00:00:00Z"), f"sample AAA {D[40]}": _said("2030-01-01T00:00:00Z")})
    if between:
        _save(env, *between)
    R2 = env.round("p/2026-12-14-2.json")
    L.freeze_round("p", R2, cfg=env.cfg, registry=env.registry)
    _say(mfile, {f"sample AAA {D[80]}": _said("2030-02-01T00:00:00Z")})      # 一轮中途说的
    env.app.buys = {"AAA": _buys({D[10]: [D[15]], D[39]: [D[40]], D[79]: [D[80]]})}
    return R1, R2, mfile


def _say(mfile: Path, places: dict) -> None:
    """往账本里加对话样本(会话段原样照留,快照不动)。"""
    doc = yaml.safe_load(mfile.read_text(encoding="utf-8"))
    doc["session"].setdefault("user", {}).setdefault("places", {}).update(places)
    mfile.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")


def test_flips_take_dialog_samples_with_freeze_time_ledgers(env):
    """⑤ ⑥ 并进他在对话里对整天说的判断,两边都取定格那一刻的账本(上一轮的、这一轮的定格前原样):
    - 他在对话里把页面上的负样本那天改说成正样本(对话值更晚):同一张改判,算「你改标注造成的」,不进 ⑥;
    - 两轮之前就说过、一直没改的对话样本,app 砍了那天的买点:算 app 改的;
    - 两轮之间新说的:新放(对话里新说的),没有旧结论;
    - 一轮中途说的,和一轮中途放的页面样本一样,这一轮不报(下一轮才算进来,只报一次)。"""
    R1, R2, _mfile = _two_rounds_with_dialog_samples(env)
    d = VD.compare("p", R2, cfg=env.cfg, registry=env.registry)
    sec = _section(VD.render(d, ("samples",)), "⑤ ")
    assert "翻了 2 张：app 改的 1、你改标注的 1。" in sec
    app_part, rest = sec.split("你改标注造成的：")
    assert f"[AAA {D[60]}]" in app_part and "正样本（对话里说的）：✓ → ✗" in app_part
    assert "正样本（对话里说的）（对话里改判：负样本 → 正样本）：✗ → ✓" in rest
    assert "正样本（对话里说的）（对话里新说的）：✓（`matched`）" in rest and "新放 / 挪进 1 张" in rest
    assert f"AAA {D[80]}" not in sec                                           # 一轮中途说的,这一轮不报
    gone = _section(VD.render(d, ("samples",)), "⑥ ")
    assert "s-pc-5" not in gone and "另有删掉" not in gone                   # 被盖掉的页面样本不算删掉
    assert not any("定格前原样找不到" in h for h in d.head)
    VD.render(d)                                                                # 各节都出得来(切法那一节不读对话样本)

    R1.with_name(R1.stem + ".mapping-before.yaml").unlink()                  # 上一轮的原样没了:提醒一句
    d = VD.compare("p", R2, cfg=env.cfg, registry=env.registry)
    assert any("上一轮的定格前原样找不到" in h for h in d.head)

    rnd = json.loads(R1.read_text(encoding="utf-8"))                         # 上一轮定格时还没有 app:那时没有账本,不是找不到
    R1.write_text(json.dumps({**rnd, "app_id": None}, ensure_ascii=False), encoding="utf-8")
    d = VD.compare("p", R2, cfg=env.cfg, registry=env.registry)
    assert not any("定格前原样找不到" in h for h in d.head)


def test_flips_read_a_legacy_previous_ledger(env):
    """上一轮的定格前原样是旧格式(上线后第一轮就是这样):旧格式没有对话样本,这一轮定格前就有的对话样本都算新说的。"""
    R1, R2, _mfile = _two_rounds_with_dialog_samples(env)
    before = R1.with_name(R1.stem + ".mapping-before.yaml")
    doc = yaml.safe_load(before.read_text(encoding="utf-8"))
    doc["session"] = {"conditions": [], "tags": {}, "verdicts": {}}
    before.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    d = VD.compare("p", R2, cfg=env.cfg, registry=env.registry)
    sec = _section(VD.render(d, ("samples",)), "⑤ ")
    assert "翻了 1 张：app 改的 0、你改标注的 1。" in sec and "新放 / 挪进 2 张" in sec
    assert f"[AAA {D[60]}]" in sec.split("新放 / 挪进")[1]


def test_cut_lines_with_dialog_samples(env):
    """有切法记录又有对话样本时,切法那一节照出(对话样本没有 lines,不进逐行的记录)。"""
    _R1, R2, _mfile = _two_rounds_with_dialog_samples(env, _cut("c-pc-1", "AAA", [[D[10], D[12]]], node="bo", end=D[13]))
    d = VD.compare("p", R2, cfg=env.cfg, registry=env.registry)
    text = VD.render(d, ("cuts", "samples"))
    assert "c-pc-1" in _section(text, "切法记录") and "你给了 1 处" in text and "## ⑤ 样本结论的翻转" in text


def _heads_buys(step):
    """AAA 一个 hit(基准 event D[10]),买 D[20],绑 step 那一段;BBB 没有 hit,另有一段 step D[50]～D[55]。"""
    return {"AAA": _with_nodes(_buys({D[10]: [D[20]]}), [{"step": [list(step)], "bo": [[D[10], D[10]]]}]),
            "BBB": _with_nodes(_buys({}), [], {"step": [[D[50], D[55]]]})}


def test_cuts_each_record_and_the_count(env):
    """切法这一版对上了几处(只改切法的一轮交还时说):每份一行(这一版、上一版的归类,挂在哪一行);被并进更大同名事件的
    否认单列、不算对上;末尾「你给了 n 处，这一版对上 m 处，上一版 k 处」。改 app 把 step 切成他拨的那段 → 这一版对上
    1 处、上一版 0 处。"""
    step = ("step", [(D[10], D[17])], {"ref": [D[10], D[10]], "seen_from": "hit"})
    _save(env, _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line("阶跃上涨耗时较久", nodes=[step])], target="point",
                         reference=_ref(D[10])),
          _cut("c-pc-2", "AAA", [(D[10], D[17])], start=D[11], end=D[19], ref=[D[10], D[10]]),
          _cut("c-pc-3", "BBB", [(D[50], D[53])], deny=True))
    env.write_mapping()
    env.app.buys = _heads_buys((D[10], D[17]))
    _start(env)
    sec = _section(VD.render(VD.compare("p", env.round(), cfg=env.cfg, registry=env.registry), ("cuts",)),
                   "切法记录这一版对上了几处")
    assert "- AAA `step` c-pc-2（来自 f-pc-1 第 1 行 的行首）：这一版 `off`（偏了）；上一版 `off`（偏了）" in sec
    assert "- BBB `step` c-pc-3（不挂反馈、不挂样本）：这一版 `merged`（被并进更大的同名事件）" in sec
    assert "你给了 2 处，这一版对上 0 处，上一版 0 处" in sec and "被并进更大同名事件的否认 1 处单列" in sec
    env.app.buys = _heads_buys((D[11], D[19]))                       # 改 app:step 切成他拨的那段
    sec = _section(VD.render(VD.compare("p", env.round(), cfg=env.cfg, registry=env.registry), ("cuts",)),
                   "切法记录这一版对上了几处")
    assert "c-pc-2（来自 f-pc-1 第 1 行 的行首）：这一版 `follows`（跟上）；上一版 `off`（偏了）" in sec
    assert "你给了 2 处，这一版对上 1 处，上一版 0 处" in sec


def _script():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "version_diff.py"
    spec = importlib.util.spec_from_file_location("_ars_version_diff", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_sections_first_version_and_errors(env, monkeypatch, capsys):
    """命令行:--only 只出那几节;定格时还没有 app 的一轮出第一版;mapping 没写基准 node 打印「算不出」以 1 退出。"""
    cli = _script()
    import path2_web.config as config
    import path2_web.discovery as discovery
    monkeypatch.setattr(config, "load_config", lambda: env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: env.registry)
    R = _changed_round(env)
    capsys.readouterr()                                  # 定格打印的那些不算
    assert cli.main([str(R), "--only", "feedback"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# p 这一版变了什么") and "## ① 反馈的状态（改了几处）" in out and "## ②" not in out

    no_app = env.round("first.json")
    rnd = json.loads(R.read_text(encoding="utf-8"))
    no_app.write_text(json.dumps({**rnd, "app_id": None, "app_ver": None, "buys": {}}), encoding="utf-8")
    assert cli.main([str(no_app)]) == 0
    assert capsys.readouterr().out.startswith("# p 这一版变了什么（第一版）")

    env.write_mapping(reference=None)
    assert cli.main([str(R)]) == 1
    assert capsys.readouterr().out.startswith("算不出：")
