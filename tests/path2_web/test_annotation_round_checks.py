"""轮次检查(path2_web/annotation/round_checks.py),连同它的命令行外壳(skill 脚本 check.py、round_state.py 的结论)
和摘要里旧反馈多行 note 的那几处。

只用合成数据:标注、mapping 写在临时目录,假 app 的买点同 test_annotation_revision 的 env;各轮 round 文件、定格前的
mapping 原样在测试里现造。不读真实标注,不读行情。

钉住的要求:
- 开头判断:SKILL 第 0 步的十一条、续跑表的每一行,各一个最小场景,结论对得上;旧流程留下的清单、报告草稿写坏了
  不影响结论;
- 摘要给旧反馈的多行 note 标行号,反馈和样本上记的读法所指的那一行改了字时点出「读法过时」(改名换的字不算);
- 自查:测试、注册与 mapping、看图各一个通过、一个不通过;还没对到 node 的特征、声明里写错不报错的两样照列、不拦;
- 命令行:不通过以 1 退出、逐条打印;读不出打印一句话;末行固定「规则:重读……」。
- round_state 的会话段概况两种格式都数得对(新格式不能按旧键数成 0)。
"""
from __future__ import annotations

import json
import importlib.util
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
import path2_apps.new_step.dag_spec as new_step
from path2_web import mapping as mapping_mod
from path2_web.annotation import note_lines, revision, round_step, store, tool_bugs
from path2_web.annotation import round_checks as rc
from path2_web.annotation.ledger import before_path, say, snapshot_problem
from tests.path2_web.draft_helpers import chat_answer
from tests.path2_web.factcheck_helpers import placed
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _digest, _fb, _line, _lines_fb, _rev, _sample, _save, _section, _start, env)


def _pat(definition="横盘后放量突破\n冲高回落吃掉大半就算失败", name="p"):
    return {"kind": "pattern", "id": name, "base": None, "value": {"name": name, "definition": definition}}


def _op(kind, oid, value):
    return {"kind": kind, "id": oid, "base": None, "value": value}


def _mp() -> Path:
    return mapping_mod.mapping_path(bo_only)       # env 把它指到临时目录


OLD_FORMAT = "path2_web.revision_round/1"
# 新开一轮的结论里最前面那段(pattern 名 p):只打了命令、没说开轮的不开
OPEN_FIRST = ("他说了开轮才往下做；只打了命令、没说要做什么的，不开：告诉他现在到哪、还有几道题没答(questions.py open p)，"
              "想开就说「新一轮」。开的话先记开轮(round_step.py opened p)")


def _round(env, name, *, done=False, at=None, old=False) -> Path:
    """定格一轮:先存定格前的 mapping 原样,再 start_round;done=True 随后写交还记录(这一轮交还了)。
    at 给了就改写 round 文件里快照的定格日期(造同一天、不同天的几轮);old=True 改成第 1 版的 round 文件(那一轮
    的报告按旧格式数)。"""
    R = env.round(f"p/{name}")                     # 各轮目录 = <scratch>/p(round_state 的 --rounds-dir 是 <scratch>)
    R.parent.mkdir(parents=True, exist_ok=True)
    before_path(R).write_bytes(_mp().read_bytes())
    _start(env, name=f"p/{name}")
    if at is not None or old:
        rnd = json.loads(R.read_text(encoding="utf-8"))
        rnd["snapshot"]["at"] = at or rnd["snapshot"]["at"]
        rnd["format"] = OLD_FORMAT if old else rnd["format"]
        R.write_text(json.dumps(rnd, ensure_ascii=False), encoding="utf-8")
    if done:
        R.with_name(R.stem + round_step.HANDBACK_SUFFIX).write_text("改了 1 处。\n", encoding="utf-8")
    return R


# ───────────────────────── 自查 ─────────────────────────


@pytest.fixture
def one(env):
    """一轮(之前没有报告):反馈 f-pc-1(在买)、和 app 相反的正样本 s-pc-2(没买到)、用到了没对到 node 的特征
    w-pc-5 的样本 s-pc-3(一致)、定格前账本里一行 pending、这一版抽看答「不是」的 BBB。"""
    _save(env, _pat(),
          _op("feature", "w-pc-5", {"id": "w-pc-5", "name": "底部平稳"}),
          _op("box", "b-pc-4", {"id": "b-pc-4", "symbol": "AAA", "feature": "w-pc-5", "start": D[5], "end": D[10]}),
          _fb("f-pc-1", "AAA", D[20]), _sample("s-pc-2", "AAA", D[100]),
          {**_sample("s-pc-3", "AAA", D[10]), "value": {**_sample("s-pc-3", "AAA", D[10])["value"], "members": ["b-pc-4"]}})
    env.write_mapping(session={"conditions": [
        {"where": "bo.todo", "from": [], "state": "pending 2026-11-17 两轮之间用户定：「以后这种别买」；待下一轮实施"}]})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[19]: [D[20]]})}
    R = _round(env, "2026-11-18-1.json")
    rnd = json.loads(R.read_text(encoding="utf-8"))
    pool = R.parent / "pool"
    pool.mkdir()
    (pool / f"2026-11-18-{rnd['app_ver']}.yaml").write_text(
        f"app_ver: {rnd['app_ver']}\nsamples:\n  - {{symbol: BBB, date: '2025-02-03', answer: no}}\n"
        "  - {symbol: CCC, date: '2025-02-04', answer: yes}\n", encoding="utf-8")
    (pool / "2026-11-01-old.yaml").write_text(
        "app_ver: old\nsamples:\n  - {symbol: DDD, date: '2025-01-01', answer: no}\n", encoding="utf-8")
    return SimpleNamespace(R=R, env=env)


# ───────────────────────── 摘要:旧反馈的多行 note ─────────────────────────


JZ_NOTE = ("1. old_plat 是一个持续下降的趋势，没有经历底部平稳，机构吸筹不足。\n"
           "2. 2023-01-05→2023-01-13 阶跃上涨耗时较久，且经历持续放量，疑似机构盈利过程本身。\n"
           "3. 2023-01-13 后持续阴跌")


def test_digest_numbers_old_note_lines_and_flags_stale_readings(env):
    """摘要:旧反馈的多行 note 逐行标出行号(单行照旧引原文);账本里记的读法,所指的那一行记下之后改了字的进「要重译」
    一节,字没改的不进。"""
    good = note_lines.line_mark("3. 2023-01-13 后持续阴跌")
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], note=JZ_NOTE), _fb("f-pc-2", "AAA", D[30], note="阶跃后回撤太多"))
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["f-pc-1"],
         "state": f"noted 2026-11-20 读法（会话读出）：f-pc-1/3 #{good} 读作：照派发第 2 种读"
                  "；2026-11-20 读法（会话读出）：f-pc-1/1 #abcdef 读作：「机构吸筹不足」是理由，不译成条件"}]})
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    sec = _section(_digest(env, name="p/2026-11-22-1.json"), "issue")
    assert "- note（3 行，逐行标出行号）：" in sec
    assert "  - 第 2 行 > 2. 2023-01-05→2023-01-13 阶跃上涨耗时较久" in sec
    assert "- note：\n  > 阶跃后回撤太多" in sec
    stale = _section(_digest(env, name="p/2026-11-22-1.json"), "要重译")
    assert "- 读法 `f-pc-1/1`:" in stale and "那一行的字改过了" in stale and "f-pc-1/3" not in stale


def test_digest_flags_stale_readings_on_samples(env):
    """样本 note 上记的读法同样比对指纹:那一行改过字的进摘要「要重译」一节;没改的不进。"""
    smp = _sample("s-pc-3", "AAA", D[30])
    smp["value"]["note"] = "放量突破\n站稳三天"
    good = note_lines.line_mark("放量突破")
    _save(env, _pat(), smp)
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["s-pc-3"],
         "state": f"noted 2026-11-20 读法（会话读出）：s-pc-3/1 #{good} 读作：放量按量比读"
                  "；2026-11-20 读法（会话读出）：s-pc-3/2 #abcdef 读作：「站稳」按收盘读"}]})
    env.app.buys = {"AAA": _buys({D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    stale = _section(_digest(env, name="p/2026-11-22-1.json"), "要重译")
    assert "- 读法 `s-pc-3/2`:" in stale and "s-pc-3/1" not in stale


def test_digest_reading_survives_renamed_mentions(env):
    """R19(票 07):特征「企稳」改名「稳住」、原话里那处主动引用跟着换成现名之后,照改名前那一行记的读法不算过时(只差改过
    名的引用);同一条记录上另一行真改了字的照旧点出;反馈(issue 一节)和样本(样本一节)都这样。"""
    def fb(word, base=None):
        op = _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line("阶跃后", {"atom": word}, "才买"), _line("回撤太多")],
                       target="point")
        return {**op, "base": base}

    def smp(word, base=None):
        op = _sample("s-pc-3", "AAA", D[30], base=base)
        lines = [_line({"atom": word}, "后放量")]
        op["value"].update(lines=lines, note=store.lines_note(lines))
        return op

    _save(env, _pat(), _op("feature", "w-pc-5", {"id": "w-pc-5", "name": "企稳"}), fb("企稳"), smp("企稳"))
    _save(env, {**_op("feature", "w-pc-5", {"id": "w-pc-5", "name": "稳住"}), "base": _rev(env, "feature", "w-pc-5")},
          fb("稳住", _rev(env, "feedback", "f-pc-1")), smp("稳住", _rev(env, "sample", "s-pc-3")))
    m1, m2 = note_lines.line_mark("阶跃后企稳才买"), note_lines.line_mark("回撤太大")
    m3 = note_lines.line_mark("企稳后放量")
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["f-pc-1", "s-pc-3"],
         "state": f"noted 2026-11-20 读法（会话读出）：f-pc-1/1 #{m1} 读作：企稳按收盘读"
                  f"；2026-11-20 读法（会话读出）：f-pc-1/2 #{m2} 读作：回撤按收盘读"
                  f"；2026-11-20 读法（会话读出）：s-pc-3/1 #{m3} 读作：放量按量比读"}]})
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    digest = _digest(env, name="p/2026-11-22-1.json")
    stale = _section(digest, "要重译")
    assert "- 读法 `f-pc-1/2`:" in stale and "f-pc-1/1" not in stale and "s-pc-3/1" not in stale


def _passing(*_):
    return True, "1 passed"


def test_self_check_all_pass_and_each_failure(one):
    env, R = one.env, one.R
    looked = []

    def look(app, sym, day):
        looked.append((app, sym, day))
        return True, "ok"
    out = rc.self_check("p", R, run_tests=_passing, run_look=look, cfg=env.cfg, registry=env.registry)
    assert out.ok, out.problems
    assert any("还没对到 node 的特征(不拦" in x and "w-pc-5(底部平稳)" in x for x in out.info)   # 照列、不拦
    assert looked == [("bo_only", "AAA", D[10])]                 # 挑一张 app 买到了的正样本
    out = rc.self_check("p", R, run_tests=lambda d: (False, "E   assert 1 == 2\n1 failed"), run_look=look,
                        cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "app 的测试没过(tests/path2_apps/bo_only)" in out.problems[0] and "1 failed" in out.problems[0]
    out = rc.self_check("p", R, run_tests=_passing, run_look=lambda *a: (False, "KeyError: 'x'"),
                        cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "看图脚本在 AAA" in out.problems[0]
    out = rc.self_check("p", R, run_tests=_passing, run_look=None, cfg=env.cfg, registry=env.registry)
    assert out.ok and not any("看图" in x for x in out.info)       # 交还前的检查带上自查时不跑看图脚本


def test_self_check_says_the_snapshot_is_not_written(one):
    """账本里没有这一轮的快照(还没有 app 的一轮建好第一版之后)→ 给一句怎么写、不拦;写了就不提。"""
    env, R = one.env, one.R
    check = lambda: rc.self_check("p", R, run_tests=_passing, run_look=None, cfg=env.cfg, registry=env.registry)  # noqa: E731
    out = check()
    assert out.ok and any("快照还没写进账本" in x and "ledger.py p snapshot" in x for x in out.info)
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"]})
    assert not any("快照" in x for x in check().info)


def test_self_check_tells_declarations_that_fail_silently(one, monkeypatch):
    """参数默认值和 yaml 不一样、目录名和 pattern_id 不同:照实打印是哪几个、各是多少,不拦;都一样时一句不说。"""
    env, R = one.env, one.R

    def notes():
        out = rc.self_check("p", R, run_tests=_passing, run_look=_passing, cfg=env.cfg, registry=env.registry)
        assert out.ok, out.problems
        return [x for x in out.info if "默认值" in x or "pattern_id" in x]
    monkeypatch.setattr(bo_only, "load_params", lambda *_: bo_only.Params.default())
    assert notes() == []
    other = replace(bo_only.Params.default(), bo=replace(bo_only.Params.default().bo, total_window=99))
    monkeypatch.setattr(bo_only, "load_params", lambda *_: other)
    was = bo_only.Params.default().bo.total_window
    assert len(notes()) == 1 and f"bo.total_window({was} / 99)" in notes()[0] and "exceed_threshold" not in notes()[0]
    monkeypatch.setattr(bo_only, "load_params", lambda *_: bo_only.Params.default())
    monkeypatch.setattr(bo_only, "PATTERN_DAG", replace(bo_only.PATTERN_DAG, pattern_id="bo_other"))
    assert len(notes()) == 1 and "目录名 bo_only 和 pattern_id bo_other" in notes()[0]


def test_self_check_mapping_and_registration(one):
    env, R = one.env, one.R
    _mp().write_text(_mp().read_text(encoding="utf-8").replace("reference: bo", "reference: nope"), encoding="utf-8")
    out = rc.self_check("p", R, run_tests=_passing, run_look=_passing, cfg=env.cfg, registry=env.registry)
    assert any("mapping.yaml 有问题" in p for p in out.problems)
    env.write_mapping(pattern="q")
    out = rc.self_check("p", R, run_tests=_passing, run_look=_passing, cfg=env.cfg, registry=env.registry)
    assert out.problems == ["没有已注册的 app 写 pattern p(app 没注册上,或 mapping.yaml 读不出):跑 round_state.py 看总览"]


# ───────────────────────── 开头判断与续跑 ─────────────────────────


def _registry(apps: dict, errors=None):
    """鸭子类型的注册表:{app 名: 模块};errors 是没注册上的目录 → 原因。"""
    return SimpleNamespace(ids=lambda: sorted(apps), get=apps.get, errors=lambda: dict(errors or {}))


def _open(env, pattern=None, registry=None, disk=None):
    return rc.opening(pattern, cfg=env.cfg, registry=registry or _registry({"bo_only": bo_only}),
                      rounds_dir=env.round("x").parent, disk=disk or {}, today="2026-11-18")


def test_opening_rule1_which_pattern(env):
    _save(env, _pat(name="p"), _pat(name="q"))
    assert _open(env).conclusion == "问用户：标注里有 2 个 pattern(p、q),这次要处理哪个"
    assert _open(env, "zz").conclusion.startswith("问用户：标注里没有叫 zz 的 pattern")


def test_opening_rule2_unfinished_rounds(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = _round(env, "2026-11-18-1.json")
    op = _open(env)
    assert op.conclusion.startswith("续跑 ") and "2026-11-18-1.json——先补写快照" in op.conclusion
    extra = env.round("p/2026-11-18-2.json")
    extra.write_text(R.read_text(encoding="utf-8"), encoding="utf-8")
    assert _open(env).conclusion.startswith("停下告诉用户：pattern p 有 2 轮都没走完")


def test_opening_stops_on_unreadable_round_file(env):
    _save(env, _pat())
    env.write_mapping()
    bad = env.round("p/2026-11-18-1.json")
    bad.parent.mkdir(parents=True)
    bad.write_text("{坏", encoding="utf-8")
    op = _open(env)
    assert op.conclusion.startswith("停下告诉用户：这个 pattern 的各轮目录") and "2026-11-18-1.json" in op.conclusion
    with pytest.raises(rc.CheckError, match="读不出、或不是定格写的"):
        rc.round_files(bad.parent, "p")


def test_opening_rule3_unreadable_mapping(env):
    _save(env, _pat())
    _mp().write_text("pattern: [坏\n", encoding="utf-8")
    assert _open(env).conclusion.startswith("先修 ") and "读不出它对哪个 pattern" in _open(env).conclusion


def test_opening_rule4_unregistered_app(env, tmp_path):
    _save(env, _pat())
    ghost = tmp_path / "ghost" / "mapping.yaml"
    ghost.parent.mkdir()
    ghost.write_text("pattern: p\n", encoding="utf-8")
    reg = _registry({}, errors={"ghost": "ImportError: boom"})
    op = _open(env, registry=reg, disk={"ghost": (ghost, "p")})
    assert op.conclusion.startswith("停下告诉用户：目录 ghost 的 app 没注册上(原因:ImportError: boom)")
    assert "末尾写明回「好」你就修" in op.conclusion                       # 叫他回的,就是认的那个字
    op = _open(env, registry=_registry({}), disk={"ghost": (ghost, None)})
    assert "注册表没给原因" in op.conclusion and "读不出,可能写的就是它" in op.conclusion


def test_opening_rule5_several_apps(env):
    _save(env, _pat())
    env.write_mapping()
    mapping_mod.mapping_path(new_step).write_text("pattern: p\nreference: step\nfeatures: {}\n", encoding="utf-8")
    op = _open(env, registry=_registry({"bo_only": bo_only, "new_step": new_step}))
    assert op.conclusion == "停下告诉用户：pattern p 被几个 app 的 mapping 写了(bo_only、new_step),由他定留哪个"


def test_opening_rule6_session_broken(env):
    _save(env, _pat())
    env.write_mapping(session={"tags": {"f-pc-1": "nope"}})
    assert _open(env).conclusion.startswith("先修 ") and "的会话段(只动 session 段)" in _open(env).conclusion


def test_opening_rule7_snapshot_without_rounds(env):
    _save(env, _pat())
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": []}})
    assert _open(env).conclusion.startswith("问用户：上一次那一轮我有没有交还给你")
    old = env.round("oldname/2026-11-16-1.json")         # pattern 改名前的各轮:定格时的 app 正是 bo_only、没走完
    old.parent.mkdir(parents=True)
    rnd = {"format": "path2_web.revision_round/1", "pattern": "oldname", "app_id": "bo_only", "snapshot": {"seen": {}}}
    old.write_text(json.dumps({**rnd, "app_id": "other"}), encoding="utf-8")
    assert _open(env).conclusion.startswith("问用户")     # 别的 app 的旧目录不算
    old.write_text(json.dumps(rnd), encoding="utf-8")
    assert _open(env).conclusion.startswith("新开一轮，按「上一次没交过」办")


def test_opening_rule8_renamed(env):
    _save(env, _pat(name="p2"), _fb("f-pc-1", "AAA", D[20], pattern="p2"))
    env.write_mapping(pattern="p_old")
    op = _open(env)
    assert op.conclusion.startswith("问用户：这个 pattern 是不是改过名字,原来叫 p_old")
    assert "不是 → 停下告诉用户：找不到 p2 的 app" in op.conclusion


def test_opening_rule9_feedback_without_app(env):
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20]))
    op = _open(env, registry=_registry({}))
    assert op.conclusion.startswith("停下告诉用户：找不到 p 的 app(它有 1 条反馈")


def test_opening_rule10_no_app_yet(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    op = _open(env, registry=_registry({}))
    assert op.conclusion.startswith("新开一轮（还没有 app）") and "--no-app" in op.conclusion
    assert "想开就说「p 做 app」" in op.conclusion           # 和页面流程面板写的说法一致
    assert "2026-11-18-1.json" in op.conclusion


def test_opening_rule11_new_round(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = _round(env, "2026-11-18-1.json", done=True)
    op = _open(env)
    assert op.conclusion == (f"新开一轮：{OPEN_FIRST},记下对话里还没记的话,再定格"
                             f"(freeze.py p {env.round('p/2026-11-18-2.json')});定格后挑图时看你没标过的股票"
                             "(pool_sample.py p;这一版还没抽)") and R.is_file()
    ver = json.loads(R.read_text(encoding="utf-8"))["app_ver"]          # 抽过的:旧抽样文件里他答过几个照报
    pool = R.parent / "pool"
    pool.mkdir()
    for answers, said in (((", answer: 'no'", ", answer: 'yes'", ", answer: null"), "这一版已经抽过 3 个、答了 2 个"),
                          (("", ""), "这一版已经抽过 2 个")):
        (pool / f"2026-11-18-{ver}.yaml").write_text(
            f"app_ver: {ver}\nsamples:\n" + "".join(f"- {{symbol: S{i}{a}}}\n" for i, a in enumerate(answers)),
            encoding="utf-8")
        assert _open(env).conclusion.endswith(f"(pool_sample.py p;{said})")


def test_opening_pending_cut_change_opens_a_cut_only_round(env):
    """账本里有开头词 pending 的 <node>.cut 行(用户选了改切法、还没实施):新开的这一轮只改切法,不看没标过的股票;
    别的 pending 行、已实施的 .cut 行不算。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    env.write_mapping(session={"conditions": [
        {"where": "bo.todo", "from": ["s-pc-1"], "state": "pending 2026-11-18 待办"},
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "from_choice 2026-11-18 切法题：用户定为改切法；2026-11-19 第 4 轮实施"}]})
    _round(env, "2026-11-18-1.json", done=True)
    assert _open(env).conclusion.startswith(f"新开一轮：{OPEN_FIRST}")
    env.write_mapping(session={"conditions": [
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "pending 2026-11-18 切法题：用户定为改切法，下一轮只改切法"}]})
    noted = {"where": "bo.cut", "from": ["s-pc-1"], "state": "noted 2026-11-18 两轮之间用户定：「这一段算到 01-13」"}
    env.write_mapping(session={"conditions": [noted]})                    # 口头给某一处的切法记 noted:不锁
    assert _open(env).conclusion.startswith(f"新开一轮：{OPEN_FIRST}")
    env.write_mapping(session={"conditions": [
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "pending 2026-11-18 切法题：用户定为改切法，下一轮只改切法"}]})
    op = _open(env)
    assert op.conclusion == (f"新开一轮（只改切法）：{OPEN_FIRST},记下对话里还没记的话,"
                             f"再定格(freeze.py p {env.round('p/2026-11-18-2.json')} --single-task cut),不挑图,"
                             "照 references/other-rounds.md「只做一件事的一轮」只改切法")
    assert "账本里有待实施的改切法：待办 t-1" in op.basis


BAD_LAYOUT = "session:\n  tags: {}\npattern: p\nreference: bo\nfeatures:\n  w-pc-1: bo\n"   # 会话段不在末尾


def test_opening_stops_when_snapshot_cannot_be_written(env):
    """mapping 写不进快照(会话段不是最后一个顶层键):开头判断不给「新开一轮」(定格会被拦下、来回打转),给先修。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    _mp().write_text(BAD_LAYOUT, encoding="utf-8")
    op = _open(env)
    assert op.conclusion == (f"先修 {_mp()}：会话段不是 mapping.yaml 最后一个顶层键:先把整个 session 段原样挪到"
                             "文件末尾,再写；修完重跑本命令")
    assert snapshot_problem(_mp()) is not None
    env.write_mapping(session={"tags": {}})
    assert _open(env).conclusion.startswith("新开一轮")


def test_snapshot_block_comment_does_not_block(env):
    """快照那一块带注释不拦(定格整块换掉它,不能停在半截):开头判断照常放行。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    text = _mp().read_text(encoding="utf-8") + "session:\n  snapshot:   # 定格写的\n    seen: {pc: 1}\n    samples: []\n"
    _mp().write_text(text, encoding="utf-8")
    assert snapshot_problem(_mp()) is None
    assert _open(env).conclusion.startswith("问用户：上一次那一轮我有没有交还给你")


def test_resume_stops_when_layout_broken_even_if_snapshot_written(frozen, tmp_path):
    """快照已经写好,会话段却不在末尾:续跑照样先修(之后记账要它),开头判断走没走完那一轮的分支也一样。"""
    rest = "pattern: p\nreference: bo\nfeatures:\n  w-pc-1: bo\n"
    _mp().write_text(yaml.safe_dump({"session": {"snapshot": frozen.snap}}, allow_unicode=True) + rest, encoding="utf-8")
    c = _resume(frozen.env, frozen.R).conclusion
    assert c.startswith(f"先修 {_mp()}：会话段不是 mapping.yaml 最后一个顶层键") and c.endswith("；修完重跑本命令")
    op = _open(frozen.env)
    assert op.conclusion.startswith("续跑 ") and f"——先修 {_mp()}：会话段不是 mapping.yaml 最后一个顶层键" in op.conclusion


def test_resume_stops_when_snapshot_cannot_be_written(frozen):
    _mp().write_text(BAD_LAYOUT, encoding="utf-8")       # 快照没写进去,且写不进去
    c = _resume(frozen.env, frozen.R).conclusion
    assert c.startswith(f"先修 {_mp()}：会话段不是 mapping.yaml 最后一个顶层键") and c.endswith("；修完重跑本命令")


def _resume(env, R, registry=None, disk=None):
    return rc.resume(R, cfg=env.cfg, registry=registry or _registry({"bo_only": bo_only}), disk=disk or {})


@pytest.fixture
def frozen(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = _round(env, "2026-11-18-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap})
    return SimpleNamespace(env=env, R=R, snap=snap)


def test_resume_done(frozen):
    """交还了(新流程的交还记录,或旧流程的改版报告)就不续跑;只看在不在,不读内容。"""
    old = frozen.R.with_name("2026-11-18-1.report.md")
    old.write_text("坏的报告", encoding="utf-8")
    assert _resume(frozen.env, frozen.R).conclusion.startswith("这一轮已经交还（2026-11-18-1.report.md 已存下）")
    old.unlink()
    frozen.R.with_name("2026-11-18-1.handback.md").write_text("改了 1 处。\n", encoding="utf-8")
    assert _resume(frozen.env, frozen.R).conclusion.startswith("这一轮已经交还（2026-11-18-1.handback.md 已存下）")


def test_resume_row1_unreadable_mapping(frozen):
    _mp().write_text("pattern: [坏\n", encoding="utf-8")
    assert "读不出它对哪个 pattern" in _resume(frozen.env, frozen.R).conclusion


def test_resume_row2_unregistered(frozen, tmp_path):
    """app 没注册上:还没到改版(app 没动过)停下告诉用户、不是这一轮改坏的;改版中是这一轮改到一半,修到能导入。"""
    reg = _registry({}, errors={"bo_only": "SyntaxError: x"})
    disk = {"bo_only": (_mp(), "p")}
    assert _resume(frozen.env, frozen.R, reg, disk).conclusion.startswith("停下告诉用户：目录 bo_only 的 app 没注册上")
    round_step.record(frozen.R, round_step.ASKED, machine="pc")
    assert _resume(frozen.env, frozen.R, reg, disk).conclusion.startswith("停下告诉用户：目录 bo_only 的 app 没注册上")
    round_step.record(frozen.R, round_step.ANSWERED, machine="pc")
    assert _resume(frozen.env, frozen.R, reg, disk).conclusion.startswith("续跑第 4 步（改版中）：app 是这一轮改到一半")


def test_resume_row3_pattern_line(frozen):
    frozen.env.write_mapping(pattern="q", session={"snapshot": frozen.snap})
    assert "pattern 那一行写的是 'q',改回这一轮的 'p'" in _resume(frozen.env, frozen.R).conclusion
    assert _resume(frozen.env, frozen.R, _registry({})).conclusion.startswith("停下告诉用户：定格时的 app bo_only 现在找不到了")


NO_APP = ";定格时还没有 app,第一版 app 还没建:照 references/other-rounds.md「还没有 app 的新 pattern」"


def test_resume_row4_no_app_yet(env):
    """定格时还没有 app 的一轮:照记的步续跑,末尾说 app 建了没有;改版之前就建出来了点出来。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    R = env.round("p/2026-11-18-1.json")
    revision.start_round("p", R, no_app=True, cfg=env.cfg, registry=_registry({}))
    c = _resume(env, R, _registry({})).conclusion
    assert c.startswith("续跑第 2 步（出题中）：已定格") and c.endswith(NO_APP)
    assert "不挑图,只问方向题" in c and "接着挑图" not in c      # 没有买点可挑
    round_step.record(R, round_step.ASKED, machine="pc")
    c = _resume(env, R, _registry({})).conclusion
    assert c.startswith("停在第 3 步（答题）：没有要他先答的题,不用等他") and c.endswith(NO_APP)
    placed(R.parent.parent, "p", {"symbol": "AAA", "date": D[10], "unannotated": False, "round": R.stem}, machine="pc")
    assert "等他说「答完了」「先改吧」" in _resume(env, R, _registry({})).conclusion
    env.write_mapping()                                   # 第一版 app 建好了,快照还没写
    c = _resume(env, R).conclusion                        # 没有「写之前的原样」可存:账本是这一轮才有的
    assert c.startswith("先补写快照：ledger.py p snapshot ") and "--save-before" not in c
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"]})
    assert _resume(env, R).conclusion.endswith(";注意:还没到改版,第一版 app 却已经建出来了,先弄清是谁建的")
    round_step.record(R, round_step.ANSWERED, machine="pc")
    c = _resume(env, R).conclusion
    assert c.startswith("续跑第 4 步（改版中）：照他的样本、定义和答了的题接着建第一版 app") and \
        c.endswith(";第一版 app 已经建出来,对照答了的题、他放的样本和说的定义看建得对不对")


def test_freeze_clears_the_opening_mark(env):
    """记了开轮、还没定格:开头判断照旧给新开的做法,依据多一行;定格写下 round 文件后开轮记号去掉、仍是第 2 步。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    rounds = env.round("x").parent
    round_step.mark_opened(rounds, "p", machine="pc")
    op = _open(env)
    assert op.conclusion.startswith("新开一轮：先记开轮(round_step.py opened p)")      # 开过了:不再写「他说了开轮才往下」
    assert any(b.startswith("开轮已记(") and b.endswith("记过的话不重做") for b in op.basis)
    _round(env, "2026-11-18-1.json")
    assert not (rounds / "p" / round_step.OPENED_FILE).exists()
    assert round_step.status(rounds, "p") == round_step.Status(step=2, round="2026-11-18-1")


def test_resume_session_and_snapshot(frozen):
    frozen.env.write_mapping(session={"tags": {"f-pc-1": "nope"}})
    assert "的会话段(只动 session 段)" in _resume(frozen.env, frozen.R).conclusion
    frozen.env.write_mapping()
    op = _resume(frozen.env, frozen.R)
    assert op.conclusion.startswith("先补写快照") and "--save-before" not in op.conclusion   # 原样已存
    before_path(frozen.R).unlink()
    assert _resume(frozen.env, frozen.R).conclusion.endswith("--save-before,再重跑本命令")
    round_step.record(frozen.R, round_step.ANSWERED, machine="pc")       # 改版中:mapping 可能已动过,不存原样
    assert _resume(frozen.env, frozen.R).conclusion.endswith(f"snapshot {frozen.R},再重跑本命令")


def _junk_plan(R: Path) -> None:
    """旧流程留下的处理清单与报告草稿写成读不出的样子:开头判断与续跑不读它们,结论不该变。"""
    R.with_name(R.stem + ".plan.md").write_text("# 清单\n<!-- @covers 1: 坏 -->\n<!-- @defer x -->\n", encoding="utf-8")
    R.with_name(R.stem + ".report.draft.md").write_text("{坏", encoding="utf-8")


def test_resume_follows_recorded_step(frozen):
    """照记的步续跑:定格了没记过 → 第 2 步出题中(带这一轮已摆几道);asked → 停在第 3 步答题(带还有几道没答);
    answered → 第 4 步改版中(带 app 改没改过);revised → 第 4 步末尾,跑交还前的检查;还没到改版 app 却改过了点出来。
    处理清单、报告草稿写坏了也不影响。"""
    env, R = frozen.env, frozen.R
    _junk_plan(R)
    op = _resume(env, R)
    assert op.conclusion == (f"续跑第 2 步（出题中）：已定格,从读齐输入接着挑图、出题(这一轮已摆 0 道,摆过的不重摆;还没摆的"
                             f"摆之前先过事实核对);题摆好先记 round_step.py asked {R},再照它打印的写开轮那条消息")
    assert "这一轮的记号:还没记过(第 2 步,共 4 步)" in op.basis
    rounds = R.parent.parent
    placed(rounds, "p", {"symbol": "AAA", "date": D[10], "unannotated": False, "round": R.stem}, machine="pc")
    placed(rounds, "p", {"symbol": "AAA", "date": D[11], "unannotated": False}, machine="pc")     # 两轮之间摆的
    assert "(这一轮已摆 1 道," in _resume(env, R).conclusion
    env.app.ver = "bbbbbbbbbbbbbbbb"
    assert _resume(env, R).conclusion.endswith(";注意:还没到改版,app 却已经改过(指纹变了),先弄清是谁改的")
    env.app.ver = json.loads(R.read_text(encoding="utf-8"))["app_ver"]
    round_step.record(R, round_step.ASKED, machine="pc")
    op = _resume(env, R)
    assert op.conclusion == ("停在第 3 步（答题）：题已摆好,这个 pattern 还有 2 道没答;开轮那条消息还没发的,重跑 "
                             f"round_step.py asked {R}、照它打印的补发;发过了就没有要你做的,等他说「答完了」「先改吧」,"
                             f"再记 round_step.py answered {R}")
    assert "答题那一块:这个 pattern 还摆着 2 道没答;这一轮摆过 1 道" in op.basis
    round_step.record(R, round_step.ANSWERED, machine="pc")
    c = _resume(env, R).conclusion
    assert c.startswith("续跑第 4 步（改版中）：从读回回答接着改") and c.endswith(";app 还没改过(指纹没变)")
    env.app.ver = "bbbbbbbbbbbbbbbb"
    assert _resume(env, R).conclusion.endswith(";app 已经改过(指纹变了)")
    e = tool_bugs.record_said(rounds, rnd=f"p/{R.stem}", step="第 3 步", quotes=["存不成"], machine="pc", held="AAA 要的是 01-30,现在存的是 01-31")
    assert _resume(env, R).conclusion.startswith(      # 因工具毛病没存成的事没了结:改到一半续跑,也先核再改
        f"续跑第 4 步（改版中）：先重跑 round_step.py answered {R},照它打印的核他没存成要的那几处;再从读回回答接着改")
    tool_bugs.update(rounds, e["id"], machine="pc", held_done="弄好了")
    assert _resume(env, R).conclusion.startswith("续跑第 4 步（改版中）：从读回回答接着改")
    round_step.record(R, round_step.REVISED, machine="pc")
    assert _resume(env, R).conclusion.startswith(f"续跑第 4 步末尾（改版中）：app 已改完、账已记、说明已贴,跑交还前的检查(check.py handback {R})")


def test_resume_says_the_round_does_only_one_thing(frozen):
    """只改切法、只调参的一轮中途续跑:每一步的结论都写明这一轮只做什么;出题那一步说不挑图、不加新题,改版那一步说答了的题
    留到下一轮,不像平常的一轮那样叫会话接着挑图、照答了的题改 app。停在答题那一步:页面上没有没答的题,不叫等他;有的
    (两轮之间摆的、没记轮次的也算)列出来,问这件事本身的先等他答。平常的一轮不写。"""
    env, R = frozen.env, frozen.R
    plain = json.loads(R.read_text(encoding="utf-8"))
    for task, word in (("cut", "只改切法"), ("tuning", "只调参")):
        R.write_text(json.dumps({**plain, "backlog": {**(plain.get("backlog") or {}), "single_task": task}},
                                ensure_ascii=False), encoding="utf-8")
        c = _resume(env, R).conclusion
        assert c.startswith(f"续跑第 2 步（出题中）：这是{word}的一轮,照 ") and "不挑图、不加新题" in c and "接着挑图" not in c
        assert f"——续跑第 2 步（出题中）：这是{word}的一轮" in _open(env).conclusion
    for mark in (round_step.ASKED, round_step.ANSWERED, round_step.REVISED):
        round_step.record(R, mark, machine="pc")
        c = _resume(env, R).conclusion
        assert "这是只调参的一轮,照 " in c, mark
        if mark == round_step.ASKED:
            assert "没有要他先答的题,不用等他" in c and "等他说" not in c
            q = placed(R.parent.parent, "p", {"type": "reading", "topic": "阶跃切到哪天", "text": "收在哪天?",
                                              "options": ["最高价那天", "后一天"], "recommendation": "a"}, machine="pc")
            c = _resume(env, R).conclusion
            assert f"页面上还有 1 道没答:{q['id']}（「阶跃切到哪天」）" in c and "先等他答" in c and "不用等他" not in c
            env.write_mapping(session={"format": 2, "snapshot": frozen.snap})
            chat_answer(_mp(), q["id"], "later", "先放着")          # 账本里记着他的回答的不再列
            assert "没有要他先答的题,不用等他" in _resume(env, R).conclusion
        if mark == round_step.ANSWERED:
            assert "留到下一轮" in c and "从读回回答接着改" not in c
    R.write_text(json.dumps(plain, ensure_ascii=False), encoding="utf-8")
    assert "的一轮,照 " not in _resume(env, R).conclusion


def test_opening_follows_recorded_step(frozen):
    """开头判断(验收):没有开着的轮 → 新开;定格了、题没摆完 → 续跑出题;题摆好等他答 → 停在答题;改版做到一半 →
    续跑改版;交还过 → 新开。处理清单、报告草稿写坏了也不影响(不读它们)。"""
    env, R = frozen.env, frozen.R
    _junk_plan(R)
    assert _open(env).conclusion.startswith(f"续跑 {R}——续跑第 2 步（出题中）")
    round_step.record(R, round_step.ASKED, machine="pc")
    assert _open(env).conclusion.startswith(f"续跑 {R}——停在第 3 步（答题）")
    round_step.record(R, round_step.ANSWERED, machine="pc")
    assert _open(env).conclusion.startswith(f"续跑 {R}——续跑第 4 步（改版中）")
    R.with_name(R.stem + round_step.HANDBACK_SUFFIX).write_text("改了 1 处。\n", encoding="utf-8")
    op = _open(env)
    assert op.conclusion.startswith("新开一轮：") and f"freeze.py p {env.round('p/2026-11-18-2.json')})" in op.conclusion
    assert "各轮:2026-11-18-1" in op.basis


def test_opening_without_rounds_opens(env):
    """没有开着的轮 → 新开。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    assert _open(env).conclusion.startswith("新开一轮：")


# ───────────────────────── 命令行外壳 ─────────────────────────


def _script(name: str):
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_cli_exit_codes(frozen, monkeypatch, capsys):
    """check.py:不通过以 1 退出、逐条打印、末尾一句怎么办;读不出打印一句话;末行都是重读提示。"""
    cli = _script("check")
    import path2_web.config as config
    import path2_web.discovery as discovery
    monkeypatch.setattr(config, "load_config", lambda: frozen.env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: frozen.env.registry)
    monkeypatch.setattr(rc, "self_check", lambda *a, **k: rc.Outcome(problems=["app 的测试没过"], info=["还没对到 node 的特征"]))
    assert cli.main(["selfcheck", str(frozen.R)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("自查：没通过，1 项\n- app 的测试没过\n另外：\n- 还没对到 node 的特征") and cli.STOP in out
    assert out.rstrip().endswith(cli.REREAD)
    monkeypatch.setattr(rc, "self_check", lambda *a, **k: rc.Outcome(problems=[], info=[]))
    assert cli.main(["selfcheck", str(frozen.R)]) == 0
    assert capsys.readouterr().out.startswith("自查：通过")
    # 交还前的检查带上自查:自查没过就拦,交还那几句不存(存下就是交还)
    from path2_web.annotation import backlog
    given = []
    monkeypatch.setattr(backlog, "check", lambda *a, handback=None, **k: given.append(handback) or backlog.Outcome())
    text = frozen.R.with_name("said.md")
    text.write_text("改了 1 处。\n", encoding="utf-8")
    assert cli.main(["handback", str(frozen.R), "--text", str(text)]) == 0
    monkeypatch.setattr(rc, "self_check", lambda *a, **k: rc.Outcome(problems=["app 的测试没过"], info=[]))
    capsys.readouterr()
    assert cli.main(["handback", str(frozen.R), "--text", str(text)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("交还前的检查：没通过，1 项\n- app 的测试没过") and cli.STOP_HANDBACK in out
    assert given == ["改了 1 处。\n", None]
    assert cli.main(["selfcheck", str(frozen.R.with_name("nope.json"))]) == 1
    out = capsys.readouterr().out
    assert out.startswith("读不出：round 文件不存在") and out.rstrip().endswith(cli.REREAD)


def test_round_state_session_line_counts_both_formats():
    cli = _script("round_state")
    new = {"format": 2, "snapshot": {"seen": [], "samples": [], "at": "2026-12-15T00:00:00Z"},
           "by_session": {"conditions": {"a.x": {}, "a.y": {}}, "readings": {}, "days": {"f-pc-1": {}},
                          "tags": {"f-pc-1": "x", "f-pc-2": "y"}},
           "user": {"places": {"cut a": {}}, "todos": []}}
    line = cli._session_line({"session_problem": None, "session": new})
    assert line == "快照 有、conditions 2 条、readings 0 条、days 1 条、tags 2 条、places 1 条、todos 0 条"
    old = {"conditions": [{}, {}, {}], "tags": {"f-pc-1": "x"}}
    assert cli._session_line({"session_problem": None, "session": old}) == \
        "快照 没有、conditions 3 行、tags 1 条、verdicts 0 条"
    assert cli._session_line({"session_problem": "坏了", "session": None}) == "会话段读不出"


def test_round_state_cli_prints_conclusion(env, monkeypatch, capsys):
    cli = _script("round_state")
    import path2_web.config as config
    import path2_web.discovery as discovery
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    reg = SimpleNamespace(ids=env.registry.ids, get=env.registry.get, errors=lambda: {}, apps_pkg=None)
    monkeypatch.setattr(config, "load_config", lambda: env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: reg)
    monkeypatch.setattr(cli, "overview", lambda *a, **k: "总览\n")
    assert cli.main(["--rounds-dir", str(env.round("x").parent)]) == 0
    out = capsys.readouterr().out
    assert "\n判断依据：\n- 标注里只有一个 pattern:p\n" in out and "\n结论：新开一轮：" in out
    assert out.rstrip().endswith(cli.REREAD)
    assert cli.main([str(env.round("nope.json"))]) == 1
    assert capsys.readouterr().out.startswith("读不出：round 文件不存在")
