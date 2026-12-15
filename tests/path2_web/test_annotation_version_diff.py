"""这一版变了什么(path2_web/annotation/version_diff.py)的命令与对外几样:改了几处的条数、只出几节、命令行外壳。
各节的内容(①～⑥ 与切法)在 test_annotation_revision.py 里经 _report 钉住;这里只钉新流程直接用到的入口。

只用合成数据(test_annotation_revision 的 env:假 app、临时标注与 mapping),不读行情。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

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
