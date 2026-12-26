"""compare 用的 mapping 文件(path2_web/mapping.py):path2_apps/<app>/mapping.yaml 写明标注里的 pattern
用这个 app、哪个特征编号由哪个 node 认;GET /mappings 把全部 app 的 mapping 连同查出来的问题给前端。

- 读得懂的照原样给出(没写 notes 时 notes 为空字典);没有文件的 app 不出现;
- 读不懂、pattern 或 features 形状不对、node 不在 app 的 dag 里、notes 形状不对或键指向 dag 里没有的 node / where、
  两个 app 写了同一个 pattern:problem 写明原因;
- reference(基准 node)必有:缺了、不是非空字符串、指向 dag 里没有的 node、或指向子结构 node 的子 node 都进 problem;
  可以指不参与求解的子结构 node;别的检查提前结束时,合格的 reference 照样带出;
- 真 app new_step 的 mapping 文件本身读得懂(reference 是 step),plateau 上每条 where 都有 notes;
- 路由每次请求都重读文件(会话在后端开着时写 mapping,前端再要一次就拿到)。
测试不往 path2_apps/ 里写文件:mapping_path 换成临时目录里的文件。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import path2_apps.bo_only.dag_spec as bo_only
import path2_apps.new_step.dag_spec as new_step
from path2_web import mapping as mapping_mod
from path2_web.app import create_app
from tests.path2_web.conftest import data_cfg


class _Registry:
    def __init__(self, mods: dict):
        self._mods = mods

    def ids(self):
        return sorted(self._mods)

    def get(self, app):
        return self._mods.get(app)


@pytest.fixture
def files(tmp_path, monkeypatch):
    """每个 app 的 mapping 文件放在 tmp_path/<app>/mapping.yaml;返回写文件的函数。"""
    monkeypatch.setattr(mapping_mod, "mapping_path",
                        lambda mod: tmp_path / mod.__name__.split(".")[-2] / mapping_mod.MAPPING_FILE)

    def write(app: str, text: str):
        d = tmp_path / app
        d.mkdir(exist_ok=True)
        (d / mapping_mod.MAPPING_FILE).write_text(text, encoding="utf-8")
    return write


def _fake(app: str, nodes=("a", "b"), wheres: dict | None = None, produced_by: dict | None = None):
    """只有 build_pattern 的假 app 模块:dag 里的 node 是 nodes,wheres 给每个 node 上 where 的名字,
    produced_by 给子结构 node 的物化来源父 node(没给的是独立 node)。"""
    topo = SimpleNamespace(nodes=[SimpleNamespace(node_id=n) for n in nodes])
    specs = [SimpleNamespace(node_id=n, where=tuple((w, None) for w in (wheres or {}).get(n, ())),
                             produced_by=(produced_by or {}).get(n)) for n in nodes]
    return SimpleNamespace(__name__=f"path2_apps.{app}.dag_spec", load_params=lambda: None,
                           build_pattern=lambda p: SimpleNamespace(to_topology=lambda: topo, nodes=specs))


def test_mapping_file_sits_next_to_dag_spec():
    p = mapping_mod.mapping_path(bo_only)
    assert p.name == "mapping.yaml" and p.parent.name == "bo_only"
    assert (p.parent / "dag_spec.py").is_file()


def test_reads_valid_mapping_and_skips_apps_without_file(files):
    files("x", "pattern: 放量突破\nreference: a\nfeatures:\n  w-pc-3: a\n  w-pc-7: b\n")
    reg = _Registry({"x": _fake("x"), "y": _fake("y")})
    assert mapping_mod.read_mappings(reg) == [
        {"app": "x", "pattern": "放量突破", "reference": "a", "features": {"w-pc-3": "a", "w-pc-7": "b"},
         "feature_wheres": {}, "notes": {}, "problem": None, "problem_bi": None, "session": None, "session_problem": None, "session_problem_bi": None}]


def test_real_app_nodes_checked(files):
    files("bo_only", "pattern: p\nreference: bo\nfeatures:\n  w-pc-1: bo\n  w-pc-2: nope\n")
    [m] = mapping_mod.read_mappings(_Registry({"bo_only": bo_only}))
    assert m["problem"] == "node not in app bo_only: nope"
    files("bo_only", "pattern: p\nreference: bo\nfeatures:\n  w-pc-1: bo\n")
    [m] = mapping_mod.read_mappings(_Registry({"bo_only": bo_only}))
    assert m["problem"] is None and m["features"] == {"w-pc-1": "bo"}


@pytest.mark.parametrize("text, problem", [
    ("pattern: [unclosed\n", "mapping.yaml cannot be read: "),
    ("- a\n- b\n", "pattern must be a non-empty string"),
    ("pattern: '  '\nfeatures: {w-pc-1: a}\n", "pattern must be a non-empty string"),
    ("pattern: p\nreference: a\n", "features must map 特征 ids to node ids"),
    ("pattern: p\nreference: a\nfeatures: [a]\n", "features must map 特征 ids to node ids"),
    ("pattern: p\nreference: a\nfeatures: {w-pc-1: 3}\n", "features must map 特征 ids to node ids"),
    ("pattern: p\nfeatures: {w-pc-1: a}\n", "reference must name the reference node of the app"),
    ("pattern: p\nreference: ''\nfeatures: {w-pc-1: a}\n", "reference must name the reference node of the app"),
    ("pattern: p\nreference: [a]\nfeatures: {w-pc-1: a}\n", "reference must name the reference node of the app"),
    ("pattern: p\nreference: nope\nfeatures: {w-pc-1: a}\n", "reference node not in app x (or nested too deep): nope"),
])
def test_bad_files_report_problem(files, text, problem):
    files("x", text)
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["app"] == "x" and m["problem"].startswith(problem)


def test_same_pattern_in_two_apps_blocks_both(files):
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n")
    files("y", "pattern: p\nreference: a\nfeatures: {w-pc-1: b}\n")
    files("z", "pattern: q\nreference: a\nfeatures: {w-pc-1: b}\n")
    ms = mapping_mod.read_mappings(_Registry({a: _fake(a) for a in "xyz"}))
    assert [(m["app"], m["problem"]) for m in ms] == [
        ("x", "pattern also mapped by app y"), ("y", "pattern also mapped by app x"), ("z", None)]


def test_route_rereads_files_each_request(tmp_path, files):
    c = TestClient(create_app(config_override=data_cfg(tmp_path), outputs_root=str(tmp_path / "outputs")))
    assert c.get("/mappings").json() == []
    files("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\n")
    assert c.get("/mappings").json() == [
        {"app": "bo_only", "pattern": "p", "reference": "bo", "features": {"w-pc-1": "bo"}, "feature_wheres": {},
         "notes": {}, "problem": None, "problem_bi": None, "session": None, "session_problem": None, "session_problem_bi": None,
         "verdicts": {}, "said_samples": []}]
    # 用户说的逐天判断按账本现在的值带出(旧格式、新格式一样);会话段原样带出
    files("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\nsession:\n"
                     "  verdicts:\n    f-pc-1: {cleared: [2025-05-08]}\n")
    assert c.get("/mappings").json()[0]["verdicts"] == {"f-pc-1": {"upheld": [], "cleared": ["2025-05-08"]}}
    files("bo_only", "pattern: p\nreference: bo\nfeatures: {w-pc-1: bo}\nsession:\n  format: 2\n  user:\n    places:\n"
                     "      days f-pc-1 2025-05-08: {value: upheld, quote: 还算, at: '2026-12-14T10:00:00Z'}\n")
    m = c.get("/mappings").json()[0]
    assert m["session_problem"] is None and m["session"]["format"] == 2
    assert m["verdicts"] == {"f-pc-1": {"upheld": ["2025-05-08"], "cleared": []}}


def test_feature_wheres_say_which_where_recognizes_a_feature(files):
    """说某一段的性质的特征:features 写那一段,feature_wheres 写认它的那条 where;where 可以挂在别的 node 上。"""
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a, w-pc-2: a, w-pc-3: b}\n"
               "feature_wheres: {w-pc-2: a.flat, w-pc-3: a.calm}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x", wheres={"a": ["flat", "calm"]})}))
    assert m["problem"] is None
    assert m["feature_wheres"] == {"w-pc-2": "a.flat", "w-pc-3": "a.calm"}


@pytest.mark.parametrize("wheres, problem", [
    ("[a.flat]", "feature_wheres must map 特征 ids to node.where names"),
    ("{w-pc-1: 3}", "feature_wheres must map 特征 ids to node.where names"),
    ("{w-pc-9: a.flat}", "feature_wheres has 特征 that features does not: w-pc-9"),
    ("{w-pc-1: a.nope}", "where not in app x: a.nope"),
    ("{w-pc-1: a}", "where not in app x: a"),
])
def test_bad_feature_wheres_report_problem(files, wheres, problem):
    files("x", f"pattern: p\nreference: a\nfeatures: {{w-pc-1: a}}\nfeature_wheres: {wheres}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x", wheres={"a": ["flat"]})}))
    assert m["problem"] == problem


def test_notes_for_nodes_and_wheres(files):
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nnotes:\n  a: 旧平台\n  a.flat: 旧平台平\n  b.flat: 另一条\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x", wheres={"a": ["flat"], "b": ["flat"]})}))
    assert m["problem"] is None
    assert m["notes"] == {"a": "旧平台", "a.flat": "旧平台平", "b.flat": "另一条"}


@pytest.mark.parametrize("notes, problem", [
    ("[a]", "notes must map node ids or node.where names to non-empty text"),
    ("{a: ''}", "notes must map node ids or node.where names to non-empty text"),
    ("{a: 3}", "notes must map node ids or node.where names to non-empty text"),
    ("{c: 说明}", "notes refer to nothing in app x: c"),
    ("{a.nope: 说明, b: 说明}", "notes refer to nothing in app x: a.nope"),
    ("{b.flat: 说明}", "notes refer to nothing in app x: b.flat"),
])
def test_bad_notes_report_problem(files, notes, problem):
    files("x", f"pattern: p\nreference: a\nfeatures: {{w-pc-1: a}}\nnotes: {notes}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x", wheres={"a": ["flat"]})}))
    assert m["problem"] == problem


def test_new_step_mapping_file_is_readable_and_explains_every_where():
    """真文件(path2_apps/new_step/mapping.yaml):读得懂;plateau 上每条 where 都有一句 notes,界面上不会只剩英文名。"""
    [m] = mapping_mod.read_mappings(_Registry({"new_step": new_step}))
    assert m["problem"] is None and m["pattern"] == "new_step" and m["reference"] == "step"
    spec = new_step.build_pattern(new_step.load_params())
    plateau = next(n for n in spec.nodes if n.node_id == "plateau")
    assert {f"plateau.{cid}" for cid, _ in plateau.where} <= set(m["notes"])


# ───────────────────────── 会话段(session)─────────────────────────
_SESSION = """session:
  snapshot: {seen: {pc: 171, upc: 0}, samples: [s-pc-3, s-pc-9], at: "2026-11-10"}
  conditions:
    - {where: plateau.no_chase, from: [f-pc-1], state: unmeasured}
  tags: {f-pc-1: for_tuning, f-pc-2: redefined}
"""


def test_session_passes_through_as_written(files):
    """会话段形状对时原样带出;where 不对着 dag 查(推出的条件可能还没写进 app);problem 不受影响。"""
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n" + _SESSION)
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"] is None and m["session_problem"] is None
    assert m["session"] == {
        "snapshot": {"seen": {"pc": 171, "upc": 0}, "samples": ["s-pc-3", "s-pc-9"], "at": "2026-11-10"},
        "conditions": [{"where": "plateau.no_chase", "from": ["f-pc-1"], "state": "unmeasured"}],
        "tags": {"f-pc-1": "for_tuning", "f-pc-2": "redefined"}}
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nsession: {tags: {f-pc-1: accepted}}\n")   # 子键都可省
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["session"] == {"tags": {"f-pc-1": "accepted"}} and m["session_problem"] is None


@pytest.mark.parametrize("session, problem", [
    ("[a]", "session must be a mapping"),
    ("{notes: {}}", "session must be a mapping"),
    ("{snapshot: {seen: {pc: 1}}}", "session.snapshot must have seen and samples"),
    ("{snapshot: {seen: {pc: 1}, samples: [], when: x}}", "session.snapshot must have seen and samples"),
    ("{snapshot: {seen: {pc: -1}, samples: []}}", "session.snapshot.seen must map"),
    ("{snapshot: {seen: {pc: true}, samples: []}}", "session.snapshot.seen must map"),
    ("{snapshot: {seen: {pc: 1.5}, samples: []}}", "session.snapshot.seen must map"),
    ("{snapshot: {seen: [pc], samples: []}}", "session.snapshot.seen must map"),
    ("{snapshot: {seen: {pc: 1}, samples: [s-pc-1, 3]}}", "session.snapshot.samples must be"),
    ("{snapshot: {seen: {pc: 1}, samples: [], at: 20261110}}", "session.snapshot.at must be"),
    ("{conditions: {where: a}}", "session.conditions must be"),
    ("{conditions: [{where: '', from: [], state: x}]}", "session.conditions must be"),
    ("{conditions: [{where: a.b, form: [], state: x}]}", "session.conditions must be"),
    ("{conditions: [{where: a.b, from: f-pc-1, state: x}]}", "session.conditions must be"),
    ("{conditions: [{where: a.b, from: [], state: 3}]}", "session.conditions must be"),
    ("{tags: [f-pc-1]}", "session.tags must map"),
    ("{tags: {f-pc-1: later, f-pc-2: unhandled}}", "session.tags has unknown tags: later"),
    ("{verdicts: [f-pc-1]}", "session.verdicts must map"),
    ("{verdicts: {'': {upheld: []}}}", "session.verdicts must map"),
    ("{verdicts: {f-pc-1: [2025-05-08]}}", "session.verdicts.f-pc-1 must be a mapping"),
    ("{verdicts: {f-pc-1: {still: [2025-05-08]}}}", "session.verdicts.f-pc-1 must be a mapping"),
    ("{verdicts: {f-pc-1: {upheld: 2025-05-08}}}", "session.verdicts.f-pc-1.upheld must be a list of dates"),
    ("{verdicts: {f-pc-1: {upheld: ['2025-05-32']}}}", "session.verdicts.f-pc-1.upheld must be a list of dates"),
    ("{verdicts: {f-pc-1: {cleared: [20250508]}}}", "session.verdicts.f-pc-1.cleared must be a list of dates"),
    ("{verdicts: {f-pc-1: {cleared: [2025-05-08 10:00:00]}}}", "session.verdicts.f-pc-1.cleared must be a list of dates"),
    ("{verdicts: {f-pc-1: {upheld: [2025-05-08, 2025-05-09], cleared: ['2025-05-09']}}}",
     "session.verdicts.f-pc-1 has days both upheld and cleared: 2025-05-09"),
])
def test_bad_session_only_goes_to_session_problem(files, session, problem):
    """会话段写坏了:原因只进 session_problem,session 为 None;problem 仍为 None,compare 照常能用这个 mapping。"""
    files("x", f"pattern: p\nreference: a\nfeatures: {{w-pc-1: a}}\nnotes: {{a: 旧平台}}\nsession: {session}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["session_problem"].startswith(problem) and m["session"] is None
    assert m["problem"] is None and m["features"] == {"w-pc-1": "a"} and m["notes"] == {"a": "旧平台"}


def test_session_read_before_any_other_check(files):
    """pattern、features 写坏了(提前结束检查)也照样带出会话段;整个文件读不懂时两个新键都是 None。"""
    files("x", "features: [a]\nsession: {tags: {f-pc-1: unhandled}}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"] == "pattern must be a non-empty string"
    assert m["session"] == {"tags": {"f-pc-1": "unhandled"}} and m["session_problem"] is None
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: nope}\nsession: {tags: {f-pc-1: x}}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"].startswith("node not in app") and m["session_problem"].startswith("session.tags")
    files("x", "pattern: [unclosed\nsession: {tags: {}}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"].startswith("mapping.yaml cannot be read") and m["session"] is None \
        and m["session_problem"] is None


def test_empty_session_key_counts_as_absent(files):
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\nsession:\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["session"] is None and m["session_problem"] is None and m["problem"] is None


def test_session_tags_are_one_vocabulary():
    """六个原因标签只在 mapping.py 写一处;反馈朱红判法读的「定义改过」就是其中那一个常量。"""
    from path2_web.annotation import match

    assert mapping_mod.SESSION_TAGS == ("unhandled", "for_tuning", "not_worth", "hindsight", "accepted", "redefined")
    assert match.TAG_REDEFINED is mapping_mod.TAG_REDEFINED and mapping_mod.TAG_REDEFINED in mapping_mod.SESSION_TAGS


def test_verdicts_pass_through_with_dates_as_text(files):
    """逐天判断(verdicts)形状对时带出,日期不加引号(YAML 读成日期)、加引号都认,一律转成 YYYY-MM-DD 字符串;
    upheld、cleared 都可省;只写 verdicts 的会话段也对。判法读的两个键名只在 mapping.py 写一处。"""
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n"
               "session:\n  tags: {f-pc-92: unhandled}\n  verdicts:\n"
               "    f-pc-92: {upheld: [2025-05-08, '2025-05-09'], cleared: []}\n"
               "    f-pc-74: {cleared: [2025-01-21]}\n    f-pc-1: {}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"] is None and m["session_problem"] is None
    assert m["session"] == {"tags": {"f-pc-92": "unhandled"},
                            "verdicts": {"f-pc-92": {"upheld": ["2025-05-08", "2025-05-09"], "cleared": []},
                                         "f-pc-74": {"cleared": ["2025-01-21"]}, "f-pc-1": {}}}
    from path2_web.annotation import match
    assert (match.VERDICT_UPHELD, match.VERDICT_CLEARED) == (mapping_mod.VERDICT_UPHELD, mapping_mod.VERDICT_CLEARED) \
        == ("upheld", "cleared")


def test_unquoted_snapshot_at_is_read_as_text(files):
    """at 不加引号时 YAML 读成日期:照样算形状对,带出时转成 YYYY-MM-DD 字符串,tags 不跟着丢。"""
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: a}\n"
               "session: {snapshot: {seen: {pc: 3}, samples: [], at: 2026-11-10}, tags: {f-pc-1: unhandled}}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["session_problem"] is None
    assert m["session"] == {"snapshot": {"seen": {"pc": 3}, "samples": [], "at": "2026-11-10"},
                            "tags": {"f-pc-1": "unhandled"}}


# ───────────────────────── 基准 node(reference)─────────────────────────
def test_reference_may_be_a_direct_sub_structure_node_but_not_deeper(files):
    """reference 可以指独立 node 的直接子结构 node(不参与求解);子结构 node 的子 node 页面看不到,进 problem。"""
    mod = _fake("x", nodes=("a", "b", "c"), produced_by={"b": "a", "c": "b"})
    files("x", "pattern: p\nreference: b\nfeatures: {w-pc-1: a}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": mod}))
    assert m["problem"] is None and m["reference"] == "b"
    files("x", "pattern: p\nreference: c\nfeatures: {w-pc-1: a}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": mod}))
    assert m["problem"] == "reference node not in app x (or nested too deep): c" and m["reference"] is None


def test_reference_read_before_other_checks(files):
    """features 写坏了(提前结束检查)也照样带出合格的 reference:会话的 version_diff 不拦 problem,要靠它判整族反馈。"""
    files("x", "pattern: p\nreference: a\nfeatures: [a]\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"] == "features must map 特征 ids to node ids" and m["reference"] == "a"
    files("x", "pattern: p\nreference: a\nfeatures: {w-pc-1: nope}\n")
    [m] = mapping_mod.read_mappings(_Registry({"x": _fake("x")}))
    assert m["problem"] == "node not in app x: nope" and m["reference"] == "a"


def test_real_sub_structure_node_is_accepted():
    """真 app new_step:step 是 plateau 的子结构 node(不参与求解),能当基准 node;不存在的 node 不行。"""
    spec = new_step.build_pattern(new_step.load_params())
    assert mapping_mod._reference("new_step", {"reference": "step"}, spec) == ("step", None)
    assert mapping_mod._reference("new_step", {"reference": "plateau"}, spec) == ("plateau", None)
    assert mapping_mod._reference("new_step", {}, spec)[1]["en"] == \
        "reference must name the reference node of the app (a node_id)"
