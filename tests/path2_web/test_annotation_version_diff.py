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
    D, _buys, _fb, _ref, _sample, _save, _section, _start, env)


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
