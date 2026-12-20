"""会话代写特征定义:核对(path2_web/annotation/feature_write.py)与命令行(annotation-round 的
scripts/write_feature_definition.py)。全部在临时标注目录上写。

钉住的要求:
- 默认只预览、一个文件都不写;带 --write 与他点了「好」的起草题 --question 才写,写成一批、只有一条特征操作、带会话
  代写的标记与题号,别的对象一样不变(起草题的规则二另见 test_annotation_draft.py);
- 只接受两种写入:改一个已有特征的定义、新建一个只带名字和定义的特征。写框、样本、反馈、属性、改特征名、合并、
  删特征都拒;命令行里名字找不到不回退成新建;
- 新挂的出处引文在所指处(反馈 note、账本固定句里的用户原话、旧定义的正文)逐字找不到就拒:改一个字、引了会话
  自己写的字、引了旧定义的「会话加」都算找不到;上一版已有的出处不重核;
- 引文和反馈 note 只差改过名的引用(note 里那几处主动引用是现在的名字,引文里是改名前的)算找得到;另外还差一个字、
  差的那处是没标的字或没改过名的特征的引用、差的是被并掉的特征叫过的名字,照旧找不到(R19,票 07);命令行从同一次
  读标注取名字历史;
- 存储冲突不写、先报:这个特征有冲突的修改;起草之后定义又被改过;
- K7:释义、条目、口径有一条没挂出处就拒,都挂了放行;「会话加」的字不在措辞里也拒;
- 定义的锁:同一编号改字、新条目用了不大于现有最大号的号、留下的条目丢了出处,都拒;释义改字只提示;
- .scratch/feedback-atom-concept/spec.md 第 13 节「会话代写特征定义」表里由脚本判的几行各一例(见各测试的说明)。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from path2_web.annotation import feature_write as FW
from path2_web.annotation import store
from tests.path2_web import draft_helpers as H

@pytest.fixture(autouse=True)
def _no_session(monkeypatch):
    """不读跑测试那个 Claude Code 会话的对话记录(写定义脚本缺省会带上它)。"""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)


_SCRIPT = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/write_feature_definition.py"
_spec = importlib.util.spec_from_file_location("annotation_round_write_feature_definition", _SCRIPT)
script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(script)

OLD_FREE = "- 股票跌倒长期相对低位\n- 波动率相对于前期明显变小"
NOTE = "底部平稳里一根大阳线不算，这里不该算底部平稳"

# 一份合格的四段写法(引旧定义与反馈 f-pc-3 的 note)
FOUR = """股价跌到长期相对低位后基本走平
  出处：旧定义「股票跌倒长期相对低位」
都要有：
1. 波动率相对于前期明显变小
  出处：旧定义「波动率相对于前期明显变小」
反证：
1. 一根大阳线
  出处：f-pc-3「底部平稳里一根大阳线不算」
例图（不算）：
AAPL 2024-03-04
"""

# 同一份,释义里他旧定义没有的字标了会话加:命令行预览与写会核规则二(他没说过的字都标了会话加)
FOUR_MARKED = FOUR.replace("  出处：旧定义「股票跌倒长期相对低位」\n",
                           "  出处：旧定义「股票跌倒长期相对低位」\n  会话加：股价跌到\n  会话加：后基本走平\n")


def _with_item(wording: str, source: str) -> str:
    """FOUR_MARKED 的反证 1 换成 wording,挂 source 这条出处。"""
    return FOUR_MARKED.replace("1. 一根大阳线\n  出处：f-pc-3「底部平稳里一根大阳线不算」\n", f"1. {wording}\n  出处：{source}\n")


LEDGER_YAML = """pattern: new_step
session:
  conditions:
    - {where: none, from: [f-pc-3], state: "noted 2026-11-22 两轮之间用户定：「派发必须伴随下跌迹象」；图：AAPL 2024-03-04"}
    - {where: plateau.x, from: [f-pc-3], state: "by_session 2026-11-16 会话觉得拉升后几天之内跌回就算"}
"""


# ── 搭场景 ──

def _cfg(adir: Path) -> dict:
    return {"annotation_dir": str(adir), "machine": "pc"}


def _op(kind, oid, value, base=None):
    return {"kind": kind, "id": oid, "base": base, "value": value}


def _feedback(oid, note, symbol="AAPL", day="2024-03-04"):
    return _op("feedback", oid, {"id": oid, "symbol": symbol, "pattern": "new_step", "app_id": "new_step",
                                 "app_ver": "0123456789abcdef", "start": day, "end": day, "target": "point",
                                 "source": "picked", "note": note,
                                 "reference": {"node": "step", "spans": [[day, day]]}})


@pytest.fixture
def ann(tmp_path):
    """临时标注目录:特征 w-pc-1 底部平稳(旧写法定义)、框 b-pc-2 用它、反馈 f-pc-3、样本 s-pc-4。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = _cfg(adir)
    store.append_batch(cfg, [
        _op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": OLD_FREE}),
        _op("box", "b-pc-2", {"id": "b-pc-2", "symbol": "AAPL", "feature": "w-pc-1", "start": "2024-02-01",
                              "end": "2024-02-20"}),
        _feedback("f-pc-3", NOTE),
        _op("sample", "s-pc-4", {"id": "s-pc-4", "symbol": "AAPL", "date": "2024-02-21", "pattern": "new_step",
                                 "judgment": "pos", "members": ["b-pc-2"]}),
    ])
    return cfg


def _files(cfg) -> dict:
    adir = Path(cfg["annotation_dir"])
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in adir.iterdir()}


def _text(tmp_path, body: str, name: str = "def.txt") -> str:
    p = tmp_path / name
    p.write_text(body, encoding="utf-8")
    return str(p)


def _run(cfg, *argv) -> tuple[int, str]:
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = script.main(list(argv), cfg=cfg)
    return code, buf.getvalue()


def _approved(cfg, tmp_path, feature: str, text: str, *, new: bool = False) -> list[str]:
    """这一处起草成题、他点了「好」:返回写的时候要带的参数(--question、--rounds-dir、--write)。"""
    rounds = tmp_path / "rounds"
    qid = H.approved(cfg, rounds, "feature", feature, text, new=new)
    return ["--question", qid, "--rounds-dir", str(rounds), "--write"]


def _feature(cfg, fid):
    return next(f for f in store.read_annotations(cfg)["state"]["features"] if f["id"] == fid)


def _no_ledger(pattern):
    return None


def _check(new, old=OLD_FREE, state=None, ledger=_no_ledger):
    state = state if state is not None else {"features": [], "charts": [
        {"symbol": "AAPL", "boxes": [], "samples": [], "feedback": [{"id": "f-pc-3", "note": NOTE}]}]}
    return FW.check_definition(new, old, state, ledger)


# ── 命令行:预览、写、冲突 ──

def test_preview_writes_nothing(ann, tmp_path):
    before = _files(ann)
    code, out = _run(ann, "底部平稳", _text(tmp_path, FOUR_MARKED))
    assert code == 0 and _files(ann) == before
    assert "== 要写成 ==" in out and "他没说过的字都标了会话加：通过" in out and "只是预览" in out
    code, out = _run(ann, "底部平稳", _text(tmp_path, FOUR))           # 释义里他没说过的字没标会话加
    assert code == 1 and "「股价跌到」不在这一条的出处原话里，也没标会话加" in out and _files(ann) == before


def test_write_with_an_approved_draft_writes_one_marked_batch_and_changes_only_the_definition(ann, tmp_path):
    """第 13 节:用户说「底部平稳里一根大阳线不算」,会话加一条挂这句原话,摆成起草题,他点了「好」后写——放;写的那一批
    带会话代写的标记和题号。"""
    path = _text(tmp_path, FOUR_MARKED)
    args = _approved(ann, tmp_path, "底部平稳", FOUR_MARKED)
    before_state = store.read_annotations(ann)["state"]
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 0, out
    added = sorted(set(_files(ann)) - set(before))
    assert len(added) == 1 and all(_files(ann)[k] == v for k, v in before.items())     # 旧文件一个字没动
    doc = json.loads((Path(ann["annotation_dir"]) / added[0]).read_text(encoding="utf-8"))
    assert [(o["kind"], o["id"]) for o in doc["ops"]] == [("feature", "w-pc-1")]
    assert doc["drafted"] == {"question": args[1]}
    after = store.read_annotations(ann)["state"]
    assert _feature(ann, "w-pc-1") == {"id": "w-pc-1", "name": "底部平稳", "definition": FOUR_MARKED.rstrip("\n")}
    assert after["charts"] == before_state["charts"]                    # 框、样本、反馈一样不变
    assert "增删条目" not in out                     # 旧写法第一次改成四段写法:逐条比不了,不数增删
    code, out = _run(ann, "底部平稳", *args)                              # 再写一次:已经是那一版,不重写
    assert code == 0 and "写过了" in out and len(_files(ann)) == len(before) + 1


def test_preview_counts_item_changes_from_marked_batches(ann, tmp_path):
    """between-rounds.md 第 5 节「第三次增删条目」:数这个特征会话代写(带标记)、增删过条目的批次,不另记账;他自己在
    页面上改的不数。前面两批会话代写各加了一条,预览再加一条报「第 3 次」并提醒回头看释义。"""
    def item(n: int, wording: str) -> str:
        return f"{n}. {wording}\n  出处：f-pc-3「{NOTE}」\n"
    base = FOUR_MARKED
    texts = [base.replace("例图（不算）", item(2, "一根大阳线不算") + "例图（不算）"),
             base.replace("例图（不算）", item(2, "一根大阳线不算") + item(3, "底部平稳里一根大阳线") + "例图（不算）")]
    for text, drafted in ((base, None), (texts[0], "q-pc-91"), (texts[1], "q-pc-92")):
        r = store.read_annotations(ann)
        store.append_batch(ann, [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": text},
                                     r["revs"]["feature"]["w-pc-1"])], drafted=drafted)
    third = texts[1].replace("例图（不算）", item(4, "这里不该算底部平稳") + "例图（不算）")
    code, out = _run(ann, "底部平稳", _text(tmp_path, third))
    assert code == 0, out
    assert "加 反证 4；连这一次是这个特征会话代写里第 3 次增删条目：第三次起照 between-rounds.md 第 5 节回头看释义" in out


def test_annotation_dir_reads_and_writes_only_there(ann, tmp_path):
    """--annotation-dir(重放与修的运行用):预览与写都走给的那份(特征只在那份里),配置里那份一个文件不动;base、
    核对照旧;给的目录不存在就不写。"""
    decoy_dir = tmp_path / "decoy"
    decoy_dir.mkdir()
    decoy = _cfg(decoy_dir)
    store.append_batch(decoy, [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "别的特征"})])
    before = _files(decoy)
    copy = ann["annotation_dir"]
    path = _text(tmp_path, FOUR_MARKED)
    code, out = _run(decoy, "底部平稳", path, "--annotation-dir", copy)
    assert code == 0, out
    args = _approved(ann, tmp_path, "底部平稳", FOUR_MARKED)
    code, out = _run(decoy, "底部平稳", path, "--annotation-dir", copy, *args)
    assert code == 0, out
    assert _feature(ann, "w-pc-1")["definition"] == FOUR_MARKED.rstrip("\n") and _files(decoy) == before
    code, out = _run(decoy, "底部平稳", path, "--annotation-dir", str(tmp_path / "nope"))
    assert code == 1 and "没写：改指的标注目录不存在" in out and _files(decoy) == before


def test_fix_run_marker_refuses_writing_the_real_annotations(ann, tmp_path, monkeypatch):
    """带着修的运行的标记(store.FIX_RUN_ENV)、要写的又是真标注(这里把 ann 那份当真标注):拒,打印「没写：」、以 1 退出,
    一个文件都不写(path2_web/annotation/fix_run.py 第 ③ 道)。"""
    path = _text(tmp_path, FOUR_MARKED)
    args = _approved(ann, tmp_path, "底部平稳", FOUR_MARKED)
    before = _files(ann)
    monkeypatch.setenv(store.FIX_RUN_ENV, ann["annotation_dir"])
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 1 and "没写：修的运行不写他的真标注" in out and _files(ann) == before


def test_write_needs_a_draft_he_approved(ann, tmp_path):
    """写只认他点了「好」的起草题:不带题号、他还没答、点了不好 / 先放着、题里没有改这个特征的一处、文本和题里那一版
    不一样,都不写。"""
    path = _text(tmp_path, FOUR_MARKED)
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, "--write")
    assert code == 1 and "写要带起草题的题号" in out and _files(ann) == before
    rounds = tmp_path / "rounds"
    q = H.place(rounds, [H.part(ann, "feature", "底部平稳", FOUR_MARKED)])
    args = ["--question", q["id"], "--rounds-dir", str(rounds), "--write"]
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 1 and "他还没答" in out
    H.answer(ann, q, "reject", note="释义别改")
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 1 and "他点的是「不好」，附话「释义别改」" in out and _files(ann) == before
    store.append_batch(ann, [_op("feature", "w-pc-9", {"id": "w-pc-9", "name": "放量"})])
    code, out = _run(ann, "放量", path, *args)
    assert code == 1 and "里没有改这个定义的一处" in out
    other = _text(tmp_path, FOUR_MARKED.replace("例图（不算）：\nAAPL 2024-03-04\n", ""), "other.txt")
    approved = _approved(ann, tmp_path, "底部平稳", FOUR_MARKED)
    code, out = _run(ann, "底部平稳", other, *approved)
    assert code == 1 and "和起草题里他看过的那一版不一样" in out


def test_edit_on_page_after_drafting_is_not_overwritten(ann, tmp_path):
    """第 13 节:起草之后他在页面上又改了同一个定义——不写、先报,重新起草。"""
    path = _text(tmp_path, FOUR_MARKED)
    args = _approved(ann, tmp_path, "底部平稳", FOUR_MARKED)
    page = OLD_FREE + "\n- 页面上刚补的一句"
    store.append_batch(ann, [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": page},
                                 store.read_annotations(ann)["revs"]["feature"]["w-pc-1"])])
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 1 and "又改过" in out and "照现在的定义重新起草" in out and _files(ann) == before
    assert _feature(ann, "w-pc-1")["definition"] == page


def test_store_conflict_is_reported_not_written(tmp_path):
    """两台机器同步前各改了一次这个特征(存储记成冲突):不写、先报。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = _cfg(adir)

    def raw(machine, ts, seq, op):
        name = f"{machine}-{ts}-{seq}.json"
        doc = {"schema": store.SCHEMA, "data_fingerprint": None, "ops": [{"ts": ts, "machine": machine, **op}]}
        (adir / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return name[:-5] + "#0"

    first = raw("pc", "20261103T100000.000Z", 1,
                _op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": OLD_FREE}))
    raw("upc", "20261103T110000.000Z", 1,
        _op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": OLD_FREE + "\n- upc 改"}, first))
    raw("pc", "20261103T120000.000Z", 2,
        _op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": OLD_FREE + "\n- pc 改"}, first))
    assert store.read_annotations(cfg)["conflicts"]
    text = _with_item("pc 改", "旧定义「pc 改」")
    path = _text(tmp_path, text)
    args = _approved(cfg, tmp_path, "底部平稳", text)
    before = {p.name for p in adir.iterdir()}
    code, out = _run(cfg, "底部平稳", path, *args)
    assert code == 1 and "冲突" in out and {p.name for p in adir.iterdir()} == before


def test_quote_not_found_is_not_written(ann, tmp_path):
    """第 13 节:一条挂的「原话」在它指的反馈 note 里逐字找不到——拦、不写(改了一个字)。"""
    text = FOUR_MARKED.replace("一根大阳线不算」", "一根大阴线不算」")
    path = _text(tmp_path, text)
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path)
    assert code == 1 and "逐字找不到" in out
    args = _approved(ann, tmp_path, "底部平稳", text)                      # 题照样摆了、他也点了「好」:写时再核,照拦
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, *args)
    assert code == 1 and "逐字找不到" in out and _files(ann) == before


def test_new_feature_has_only_name_and_definition(ann, tmp_path):
    body = "不该算底部平稳\n  出处：f-pc-3「这里不该算底部平稳」\n"
    path = _text(tmp_path, body)
    code, out = _run(ann, "派发", path, "--new")
    assert code == 0 and "（新建）" in out
    code, out = _run(ann, "派发", path, "--new", *_approved(ann, tmp_path, "派发", body, new=True))
    assert code == 0, out
    new = [f for f in store.read_annotations(ann)["state"]["features"] if f["name"] == "派发"]
    assert new == [{"id": new[0]["id"], "name": "派发", "definition": body.rstrip("\n")}]
    assert new[0]["id"].startswith("w-pc-")


def test_new_needs_a_name_nobody_has_and_missing_names_are_not_created(ann, tmp_path):
    path = _text(tmp_path, FOUR)
    before = _files(ann)
    code, out = _run(ann, "底部平稳", path, "--new")              # 已有:改它,不另建
    assert code == 1 and "已经有叫「底部平稳」的特征" in out
    code, out = _run(ann, "底部平稳二", path)                     # 名字打错:不回退成新建
    assert code == 1 and "没有叫「底部平稳二」的特征" in out
    code, out = _run(ann, "b-pc-2", path)                         # 拿框编号当特征:没有这个特征
    assert code == 1 and _files(ann) == before


def test_ledger_source_through_mapping_file(ann, tmp_path):
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text(LEDGER_YAML, encoding="utf-8")
    ok = _with_item("必须伴随下跌迹象", "账本 new_step 2026-11-22「派发必须伴随下跌迹象」")
    code, out = _run(ann, "底部平稳", _text(tmp_path, ok), "--mapping", f"new_step={mapping}")
    assert code == 0, out
    bad = ok.replace("2026-11-22「派发必须伴随下跌迹象」", "2026-11-16「拉升后几天之内跌回」")
    code, out = _run(ann, "底部平稳", _text(tmp_path, bad, "bad.txt"), "--mapping", f"new_step={mapping}")
    assert code == 1 and "没有 2026-11-16 这一天记下的用户原话" in out


# ── 出处的写法与引文 ──

def test_parse_source_three_kinds():
    assert FW.parse_source("f-pc-107「跌回去了」") == FW.Source(FW.FEEDBACK, ("跌回去了",), fid="f-pc-107")
    assert FW.parse_source("账本 new_step 2026-11-22「甲」「「乙」丙」") == FW.Source(
        FW.LEDGER, ("甲", "「乙」丙"), pattern="new_step", date="2026-11-22")
    assert FW.parse_source("旧定义 「股票跌倒长期相对低位」") == FW.Source(FW.OLD_DEFINITION, ("股票跌倒长期相对低位",))
    for bad in ("用户说的「跌回去了」", "f-pc-107 跌回去了", "f-pc-107「跌回去了」（GOVX）", "账本 2026-11-22「甲」",
                "旧定义「没收尾"):
        assert FW.parse_source(bad) is None, bad


def test_quotes_must_be_found_verbatim_where_they_point():
    rows = [{"where": "none", "from": [], "state": "noted 2026-11-22 两轮之间用户定：「派发必须伴随下跌迹象」"},
            {"where": "x", "from": [], "state": "by_session 2026-11-16 会话觉得拉升后几天之内跌回"}]

    def ledger(p):          # pattern → 写了它的 app 的会话段原样(这里是旧格式:读成现在的值,他的话在待迁移那一组)
        return {"conditions": rows} if p == "new_step" else None

    def one(src, old=OLD_FREE):
        text = f"一句话\n  出处：{src}\n"
        return _check(text, old=old, ledger=ledger)

    assert one("f-pc-3「一根大阳线不算」").ok
    assert one("账本 new_step 2026-11-22「必须伴随下跌」").ok
    assert one("旧定义「波动率相对于前期明显变小」").ok
    cases = {
        "f-pc-3「一根大阴线不算」": "逐字找不到",                          # 改了一个字
        "f-pc-9「一根大阳线不算」": "没有反馈 f-pc-9",
        "账本 new_step 2026-11-16「拉升后几天之内跌回」": "没有 2026-11-16 这一天记下的用户原话",   # 会话自己写的字
        "账本 new_step 2026-11-22「拉升后几天之内跌回」": "逐字找不到",
        "账本 other 2026-11-22「派发」": "没有哪个 app 的账本写了 pattern other",
        "f-pc-3「 」": "原话是空的",
        "同意": "认不出所指处",
    }
    for src, why in cases.items():
        rep = one(src)
        assert not rep.ok and len(rep.quotes) == 1 and why in rep.quotes[0], (src, rep.quotes)
    old4 = "一句话\n  出处：f-pc-3「一根大阳线不算」\n辅证：\n1. 几天之内跌回\n  出处：f-pc-3「这里不该算」\n  会话加：几天之内\n"
    rep = _check("一句话\n  出处：f-pc-3「一根大阳线不算」\n  出处：旧定义「几天之内」\n", old=old4)
    assert len(rep.quotes) == 1 and "旧定义" in rep.quotes[0]            # 旧定义里「会话加」那行的字不算
    assert _check("一句话\n  出处：f-pc-3「一根大阳线不算」\n  出处：旧定义「跌回」\n", old=old4).quotes == []
    rep = _check("一句话\n  出处：f-pc-3「一根大阳线不算」\n  出处：旧定义「这里不该算」\n", old=old4)
    assert len(rep.quotes) == 1                                           # 出处那一行的字也不算


def test_quote_differs_only_by_renamed_mentions():
    """R19:特征「企稳」改名成「稳住」之后,note 里主动引用的字换成了现名;引文还写着旧名,差的只是这样的引用就算
    找得到(同一句里两处都改过名的也算)。"""
    feats = [{"id": "w-pc-5", "name": "稳住"}, {"id": "w-pc-6", "name": "平台"}]
    history = {"企稳": ["w-pc-5"]}
    lines = {"f-pc-7": [["阶跃后", {"atom": "稳住"}, "才买"]],                    # 主动引用,改过名
             "f-pc-8": [["阶跃后稳住才买"]],                                    # 没标的字
             "f-pc-9": [["站上", {"atom": "平台"}, "才买"]],                     # 主动引用,特征没改过名
             "f-pc-10": [[{"atom": "稳住"}, "后再", {"atom": "稳住"}]]}           # 两处都改过名
    fbs = [{"id": fid, "note": "\n".join("".join(e if isinstance(e, str) else e["atom"] for e in b) for b in body),
            "lines": [{"body": b} for b in body]} for fid, body in lines.items()]
    state = {"features": feats, "charts": [{"symbol": "AAPL", "boxes": [], "samples": [], "feedback": fbs}]}

    def one(src, hist=history):
        return FW.check_definition(f"一句话\n  出处：{src}\n", OLD_FREE, state, _no_ledger, history=hist)

    assert one("f-pc-7「阶跃后企稳才买」").ok
    assert one("f-pc-7「阶跃后稳住才买」").ok                                        # 现名照旧对得上
    for src, hist in (("f-pc-7「阶跃后企稳才买」", None),                           # 不给名字历史:不认改过名
                      ("f-pc-7「阶跃后企稳再买」", history),                         # 另外还差一个字
                      ("f-pc-8「阶跃后企稳才买」", history),                         # 差的那处是没标的字
                      ("f-pc-9「站上企稳才买」", history),                            # 那处引用的特征没叫过企稳
                      ("f-pc-10「企稳后又企稳」", history)):                          # 换回旧名之外还差一个字
        rep = one(src, hist)
        assert not rep.ok and len(rep.quotes) == 1 and "逐字找不到" in rep.quotes[0], (src, rep.quotes)
    assert one("f-pc-10「企稳后再企稳」").ok and one("f-pc-10「企稳后再稳住」").ok   # 两处都改过名


def test_cli_takes_name_history_from_the_same_read(ann, tmp_path):
    """命令行:特征「企稳」改名「稳住」、反馈原话里那处主动引用跟着换成现名之后,新挂的出处还写着旧名也写得进
    (名字历史取自同一次 read_annotations)。"""
    from tests.path2_web.test_annotation_revision import _lines_fb

    def fb7(word):
        return _lines_fb("f-pc-7", "AAPL", "2024-03-04", lines=[{"body": ["阶跃后", {"atom": word}, "才买"]}],
                         target="point", reference={"node": "step", "spans": [["2024-03-04", "2024-03-04"]]})

    store.append_batch(ann, [_op("feature", "w-pc-5", {"id": "w-pc-5", "name": "企稳"}), fb7("企稳")])
    read = store.read_annotations(ann)
    fb = next(f for c in read["state"]["charts"] for f in c.get("feedback", []) if f["id"] == "f-pc-7")
    moved = fb7("稳住")
    store.append_batch(ann, [_op("feature", "w-pc-5", {"id": "w-pc-5", "name": "稳住"},
                                 base=read["revs"]["feature"]["w-pc-5"]),
                             {**moved, "base": read["revs"]["feedback"]["f-pc-7"]}])
    assert fb["note"] == "阶跃后企稳才买"
    ok = _with_item("阶跃后企稳才买", "f-pc-7「阶跃后企稳才买」")
    code, out = _run(ann, "底部平稳", _text(tmp_path, ok))
    assert code == 0, out
    bad = ok.replace("阶跃后企稳才买", "阶跃后企稳再买")
    code, out = _run(ann, "底部平稳", _text(tmp_path, bad, "bad.txt"))
    assert code == 1 and "逐字找不到" in out


def test_quote_with_a_merged_away_name_is_still_reported(ann, tmp_path):
    """Q01:被并掉的特征叫过的名字不进旧名索引。「企稳」并进「稳住」(同一批删掉企稳、原话里那处主动引用换成稳住)之后,
    引文还写着「企稳」的照旧找不到;稳住自己改名前的名字照样算(对照)。"""
    from tests.path2_web.test_annotation_revision import _lines_fb

    def fb7(word):
        return _lines_fb("f-pc-7", "AAPL", "2024-03-04", lines=[{"body": ["阶跃后", {"atom": word}, "才买"]}],
                         target="point", reference={"node": "step", "spans": [["2024-03-04", "2024-03-04"]]})

    store.append_batch(ann, [_op("feature", "w-pc-5", {"id": "w-pc-5", "name": "企稳"}),
                             _op("feature", "w-pc-6", {"id": "w-pc-6", "name": "站稳"}), fb7("企稳")])
    read = store.read_annotations(ann)
    store.append_batch(ann, [_op("feature", "w-pc-6", {"id": "w-pc-6", "name": "稳住"},
                                 base=read["revs"]["feature"]["w-pc-6"])])
    read = store.read_annotations(ann)
    store.append_batch(ann, [_op("feature", "w-pc-5", None, base=read["revs"]["feature"]["w-pc-5"]),
                             {**fb7("稳住"), "base": read["revs"]["feedback"]["f-pc-7"]}])
    assert "企稳" not in store.read_annotations(ann)["name_history"]["by_name"]
    bad = _with_item("阶跃后企稳才买", "f-pc-7「阶跃后企稳才买」")
    code, out = _run(ann, "底部平稳", _text(tmp_path, bad))
    assert code == 1 and "逐字找不到" in out
    ok = bad.replace("阶跃后企稳才买", "阶跃后站稳才买")
    code, out = _run(ann, "底部平稳", _text(tmp_path, ok, "ok.txt"))
    assert code == 0, out


def test_sources_already_in_the_old_definition_are_not_rechecked():
    """出处常挂:上一版已有的出处,所指的反馈 note 后来改了也照样留着,不重核。"""
    old = "一句话\n  出处：f-pc-3「后来被改掉的那句」\n"
    new = old + "辅证：\n1. 一根大阳线\n  出处：f-pc-3「一根大阳线不算」\n"
    rep = _check(new, old=old)
    assert rep.ok and rep.checked == 1


# ── K7 与格式 ──

def test_k7_every_item_needs_a_source():
    rep = _check(FOUR.replace("  出处：旧定义「波动率相对于前期明显变小」\n", ""))
    assert not rep.ok and rep.attached == ["都要有 1 没挂出处"]
    assert _check(FOUR).ok and _check(FOUR).attached == []
    measure = FOUR.replace("「底部平稳里一根大阳线不算」\n", "「底部平稳里一根大阳线不算」\n  口径 1：实体占振幅一半以上\n")
    assert _check(measure).attached == ["反证 1 / 口径 1 没挂出处"]
    gloss = FOUR.replace("  出处：旧定义「股票跌倒长期相对低位」\n", "")
    assert _check(gloss).attached == ["释义 没挂出处"]


def test_k7_session_added_marks_words_in_the_wording():
    marked = FOUR.replace("  出处：f-pc-3「底部平稳里一根大阳线不算」\n",
                          "  出处：f-pc-3「底部平稳里一根大阳线不算」\n  会话加：一根\n")
    assert _check(marked).ok
    wrong = marked.replace("会话加：一根", "会话加：几天之内")
    rep = _check(wrong)
    assert not rep.ok and "在这一条的措辞里找不到" in rep.attached[0]


def test_format_must_be_four_part_and_fully_readable():
    assert "不是四段写法" in _check(OLD_FREE + "\n- 再加一句").format[0]
    rep = _check(FOUR + "随手一行\n")
    assert not rep.ok and "认不出" in rep.format[0]
    rep = _check("都要有：\n1. 甲\n  出处：f-pc-3「一根大阳线不算」\n", old=None)
    assert any("没有释义" in p for p in rep.format)


# ── 定义的锁 ──

def test_lock_no_rewording_no_reused_numbers_sources_stay():
    old = FOUR.replace("反证：\n", "反证：\n3. 一根大阴线\n  出处：f-pc-3「这里不该算」\n")
    reworded = old.replace("1. 波动率相对于前期明显变小", "1. 波动率比前期明显变小")
    assert any("原地改了字" in p for p in _check(reworded, old=old).lock)
    reused = old.replace("例图（不算）：", "2. 放量下跌\n  出处：f-pc-3「这里不该算」\n例图（不算）：")
    assert any("最大号 3 之后" in p for p in _check(reused, old=old).lock)
    fresh = reused.replace("2. 放量下跌", "4. 放量下跌")
    assert _check(fresh, old=old).lock == []
    dropped = old.replace("  出处：旧定义「波动率相对于前期明显变小」\n",
                          "  出处：f-pc-3「这里不该算」\n")
    assert any("少了原来挂的出处" in p for p in _check(dropped, old=old).lock)
    deleted = old.replace("3. 一根大阴线\n  出处：f-pc-3「这里不该算」\n", "")     # 删一条:放行
    assert _check(deleted, old=old).ok


def test_gloss_rewording_is_only_a_notice():
    new = FOUR.replace("股价跌到长期相对低位后基本走平", "股价跌到长期低位后走平")
    rep = _check(new, old=FOUR)
    assert rep.ok and any("释义改了字" in n for n in rep.notices)


# ── 白名单:只接受两种写入 ──

STATE = {"features": [{"id": "w-pc-1", "name": "底部平稳", "definition": OLD_FREE},
                      {"id": "w-pc-5", "name": "放量"}],
         "charts": []}


def test_check_ops_accepts_only_the_two_writes():
    assert FW.check_ops(STATE, [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": FOUR},
                                    "x#0")]) == []
    assert FW.check_ops(STATE, [_op("feature", "w-pc-9", {"id": "w-pc-9", "name": "派发", "definition": FOUR})]) == []
    box = {"id": "b-pc-2", "symbol": "AAPL", "feature": "w-pc-1", "start": "2024-02-01", "end": "2024-02-20"}
    rejected = {
        "框": [_op("box", "b-pc-2", box, "x#0")],
        "属性": [_op("box", "b-pc-2", {**box, "attrs": {"w-pc-5": True}}, "x#0")],
        "样本": [_op("sample", "s-pc-4", {"id": "s-pc-4"}, "x#0")],
        "反馈": [_feedback("f-pc-3", "改一下")],
        "改特征名": [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部企稳", "definition": FOUR}, "x#0")],
        "合并": [_op("feature", "w-pc-5", None, "x#0"), _op("box", "b-pc-2", {**box, "feature": "w-pc-1"}, "x#0")],
        "删特征": [_op("feature", "w-pc-5", None, "x#0")],
        "顺手带别的键": [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": FOUR,
                                                 "attrs": {}}, "x#0")],
        "新建同名": [_op("feature", "w-pc-9", {"id": "w-pc-9", "name": "放量", "definition": FOUR})],
        "新建占用编号": [_op("feature", "w-pc-5", {"id": "w-pc-5", "name": "派发", "definition": FOUR})],
        "空定义": [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "底部平稳", "definition": " "}, "x#0")],
    }
    for what, ops in rejected.items():
        assert FW.check_ops(STATE, ops), what


def test_check_ops_carries_page_set_keys_unchanged():
    """改定义时,特征上用户在页面上定的自动匹配开关、定义里的退出原样带着放行;改了、丢了都拒(不能悄悄把开关
    翻回开着);新建的特征不能带它们。"""
    ex = [{"line": "- 股票跌倒长期相对低位", "line_nth": 0, "text": "低位", "nth": 0}]
    state = {"features": [{**STATE["features"][0], "auto_match": False, "definition_exits": ex},
                          STATE["features"][1]], "charts": []}
    cur = state["features"][0]
    assert FW.check_ops(state, [_op("feature", "w-pc-1", {**cur, "definition": FOUR}, "x#0")]) == []
    for value in ({"id": "w-pc-1", "name": "底部平稳", "definition": FOUR},
                  {**cur, "definition": FOUR, "auto_match": True},
                  {**cur, "definition": FOUR, "definition_exits": ex + ex}):
        assert any("原样带着" in p for p in FW.check_ops(state, [_op("feature", "w-pc-1", value, "x#0")])), value
    assert FW.check_ops(state, [_op("feature", "w-pc-9", {"id": "w-pc-9", "name": "派发", "definition": FOUR,
                                                         "auto_match": False})])


def test_write_keeps_auto_match_and_definition_exits(ann, tmp_path):
    """特征上关着自动匹配、定义里有退出时,会话代写定义(旧写法改成四段写法):新定义写进去,开关与退出原样留着;
    退出那一行在新定义里还在,仍对得上。"""
    ex = [{"line": "1. 波动率相对于前期明显变小", "line_nth": 0, "text": "波动率", "nth": 0}]
    cur = _feature(ann, "w-pc-1")
    store.append_batch(ann, [_op("feature", "w-pc-1", {**cur, "auto_match": False, "definition_exits": ex},
                                 store.read_annotations(ann)["revs"]["feature"]["w-pc-1"])])
    new = FOUR_MARKED.rstrip("\n")
    path = _text(tmp_path, FOUR_MARKED)
    code, out = _run(ann, "底部平稳", path, *_approved(ann, tmp_path, "底部平稳", FOUR_MARKED))
    assert code == 0, out
    f = _feature(ann, "w-pc-1")
    assert f == {"id": "w-pc-1", "name": "底部平稳", "definition": new, "auto_match": False, "definition_exits": ex}
    m = store.text_marks("feature", f)
    assert [m["text"][s:e] for s, e in m["exits"]] == ["波动率"]
