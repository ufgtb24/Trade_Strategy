"""重放的空档(spec §5.8):path2_web/annotation/record_kinds.py 照格式定义数各种记录,replay.py 把各轮各边的条数并起来、
列出一条都没有的。

新格式那条验收(一处的值里有「不算」没有「还算」、有「还作数」没有「不再作数」)在这里用构造的账本与标注副本核,
不走整轮重放;旧格式那条(旧 4 轮)由票的实跑核。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger as L
from path2_web.annotation import ledger_legacy as LL
from path2_web.annotation import record_kinds as rk
from path2_web.annotation import store

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "annotation_replay_kinds", ROOT / ".claude/skills/annotation-round/scripts/replay.py")
replay = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = replay
_spec.loader.exec_module(replay)

AT = "2026-12-01T08:00:00Z"
NEW_LEDGER = f"""name: t
session:
  format: 2
  by_session:
    tags: {{f-pc-1: unhandled}}
  user:
    places:
      days f-pc-1 2025-05-08: {{value: cleared, quote: 这天不算, at: '{AT}'}}
      counts f-pc-2: {{value: 'yes', quote: 那条还作数, at: '{AT}'}}
"""


def _annotations(tmp_path: Path) -> dict:
    """标注副本:一条页面上的回答(答「不问了」)。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "reply", "id": "r-pc-1", "base": None,
                              "value": {"id": "r-pc-1", "pattern": "p", "question": "q-pc-1", "value": "drop"}}])
    return cfg


def _section(per_round_a, per_round_b, changed=()) -> str:
    return "\n".join(line for line, _cap in replay.gap_section(per_round_a, per_round_b, list(changed)))


def _payload(c: rk.Counted) -> dict:
    """_COUNT 片段打印的那份。"""
    return {**c.to_json(), "names": rk.names(), "uncheckable": list(rk.UNCHECKABLE)}


def test_new_format_gaps_list_upheld_and_no_but_not_their_opposites(tmp_path):
    """新格式验收:有「不算」没有「还算」、有「还作数」没有「不再作数」→ 空档列「还算」「不再作数」各一条,「不算」
    「还作数」不列;node 改名列为重放核不了;没有旧格式的账本,旧格式的种类并成一行。"""
    cfg = _annotations(tmp_path)
    led = tmp_path / "mapping.yaml"
    led.write_text(NEW_LEDGER, encoding="utf-8")
    assert L.load(led).session["format"] == L.FORMAT          # 构造的账本本身读得出
    c = rk.count_dir(cfg, [led])
    assert c.formats == [2] and c.problems == []
    assert c.counts["账本 places.days=cleared"] == 1 and c.counts["账本 places.counts=yes"] == 1
    assert c.counts["标注 reply.value=drop"] == 1
    gaps, _differ, _only = replay.gap_names(replay.tally_side([_payload(c)]), replay.tally_side([_payload(c)]))
    assert "账本 places.days=upheld" in gaps and "账本 places.counts=no" in gaps
    assert "账本 places.days=cleared" not in gaps and "账本 places.counts=yes" not in gaps
    text = _section([_payload(c)], [_payload(c)])
    lines = text.splitlines()
    assert "- 账本 places.days=upheld" in lines and "- 账本 places.counts=no" in lines
    assert "- 账本 places.days=cleared" not in lines and "- 账本 places.counts=yes" not in lines
    assert any(ln.startswith("- 账本 node 改名:") and "重放核不了" in ln for ln in lines)
    assert not any(ln.startswith("- 旧账本 ") for ln in lines)
    assert any(ln.startswith("- 旧账本:") and "全是空档" in ln for ln in lines)


def test_legacy_ledger_counts_by_fixed_sentence_and_merges_with_new_names(tmp_path):
    """旧格式按固定句与取值数;逐天、同意不再作数、升级题、原因标签、读法并进新格式的名字(convert_legacy 怎么转就
    怎么并),其余带「旧账本」前缀;node 改名数那句固定句。"""
    q = "「原话」"
    rows = [
        {"where": "a", "from": ["f-pc-1"], "state": f"from_choice 2026-11-01 理由；2026-11-02 出局核对：用户定为 setback"},
        {"where": "b", "from": ["f-pc-1"], "state": f"noted 2026-11-01 理由；2026-11-03 用户同意不再作数（f-pc-1、f-pc-2）：{q}"},
        {"where": "c", "from": ["f-pc-2"], "state": f"pending 2026-11-01 理由；2026-11-04 两轮之间用户定：{q}；按 setback 理解"},
        {"where": "none", "from": ["f-pc-2"], "state": "noted 2026-11-01 理由；2026-11-05 node 改名：old_a → new_a"},
        {"where": "d", "from": ["f-pc-3"], "state": "by_session 2026-11-01 理由；2026-11-06 升级题（f-pc-3）：用户定为接受"},
    ]
    session = {"conditions": rows, "tags": {"f-pc-1": "redefined"},
               "verdicts": {"f-pc-1": {"upheld": ["2025-05-08"], "cleared": ["2025-05-09", "2025-05-10"]}}}
    led = tmp_path / "mapping.yaml"
    import yaml
    led.write_text(yaml.safe_dump({"name": "t", "session": session}, allow_unicode=True), encoding="utf-8")
    c = rk.count(None, [led, led])                       # 同一个文件给两次只数一次
    assert c.formats == ["legacy"]
    got = {k: v for k, v in c.counts.items() if v}
    assert got["账本 places.days=upheld"] == 1 and got["账本 places.days=cleared"] == 2
    assert got["账本 places.counts=no"] == 2 and got["账本 places.escalation=accept"] == 1
    assert got["账本 by_session.tags=redefined"] == 1
    assert got["旧账本 outbound=setback"] == 1 and got["旧账本 between.setback"] == 1
    assert got["旧账本 node 改名"] == 1 and got["旧账本 head=pending"] == 1
    assert got["账本 by_session.conditions"] == 2 and got["账本 todos"] == 1     # 条件在 app 里的两行、pending 一行
    assert c.by_source["账本 places.days=upheld"] == {"旧账本": 1}
    assert "旧账本 outbound=invalidation" in c.counts and c.counts["旧账本 outbound=invalidation"] == 0


def test_names_come_from_the_format_definitions():
    """名字照格式定义取:标注的每种对象、新格式一处的值的每种与每个固定取值、旧格式的每个开头词都在。"""
    names = set(rk.names())
    assert {f"标注 {k}" for k in store.KINDS} <= names
    assert {f"标注 reply.value={v}" for v in store.REPLY_VALUES} <= names
    assert {f"账本 places.{k}" for k in L.PLACE_KINDS} <= names
    assert {f"账本 places.{k}={v}" for k, vs in L.PLACE_VALUES.items() for v in vs} <= names
    assert {f"账本 by_session.tags={v}" for v in mapping_mod.SESSION_TAGS} <= names
    assert {f"旧账本 head={h}" for h in LL.HEADS} <= names
    # PLACE_VALUES 就是一处的值校验用的那几组:每个取值都过得了 _check_value,组外的过不了
    for kind, values in L.PLACE_VALUES.items():
        for v in values:
            L._check_value(kind, v, {"charts": "AAA 2025-01-02"} if v == "mark" else {})
        with pytest.raises(L.LedgerError):
            L._check_value(kind, "not-a-value", {})


def test_gap_section_one_side_without_counter_and_disagreement():
    """一边的代码没有 record_kinds:只用另一边、写明;两边都数了但条数对不上:另列一行;两边都数不了:写明没有清单。"""
    base = {"counts": {"标注 reply": 0, "账本 places.days=upheld": 0, "账本 places.days=cleared": 2},
            "by_source": {}, "formats": [2], "problems": [], "names": ["标注 reply", "账本 places.days=upheld",
                                                                     "账本 places.days=cleared"],
            "uncheckable": ["账本 node 改名", "重放核不了"]}
    text = _section([{"missing": "No module named record_kinds"}], [base])
    assert "- 账本 places.days=upheld" in text.splitlines() and "A 边数不了" in text
    other = {**base, "counts": {**base["counts"], "账本 places.days=cleared": 0, "标注 reply": 1}}
    text = _section([other], [base])
    assert "- 账本 places.days=cleared" in text.splitlines()        # 一边是 0 就列
    assert "两边条数对不上" in text and "账本 places.days=cleared A 0 / B 2" in text
    text = _section([None], [{"missing": "x"}])
    assert "两边都数不了空档" in text


def test_gap_hint_marks_changed_lines_with_the_value():
    """名字提示:改动的行里出现了空档的取值,在那一条后面标出(只作提示)。"""
    base = {"counts": {"账本 places.days=upheld": 0, "账本 places.counts=no": 0}, "by_source": {}, "formats": [2],
            "problems": [], "names": ["账本 places.days=upheld", "账本 places.counts=no"], "uncheckable": []}
    text = _section([base], [base], ["    n = len(days['in_range']) + len(days['upheld'])"])
    assert "- 账本 places.days=upheld(改动的行里出现了「upheld」,只作提示)" in text.splitlines()
    assert "- 账本 places.counts=no" in text.splitlines()          # 取值不到 3 个字,不提示


def test_changed_tool_lines_skips_caches_and_mapping(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for root, body in ((a, "x = 1\n"), (b, "x = 2\n")):
        (root / "path2_web" / "__pycache__").mkdir(parents=True)
        (root / "path2_web" / "m.py").write_text(body, encoding="utf-8")
        (root / "path2_web" / "__pycache__" / "m.txt").write_text(body, encoding="utf-8")
        (root / "path2_apps" / "x").mkdir(parents=True)
        (root / "path2_apps" / "x" / "mapping.yaml").write_text(body, encoding="utf-8")
    (b / "path2_web" / "new.py").write_text("y = 'upheld'\n", encoding="utf-8")
    assert sorted(replay.changed_tool_lines(a, b)) == sorted(["x = 1", "x = 2", "y = 'upheld'"])
