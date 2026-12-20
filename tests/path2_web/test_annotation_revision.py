"""会话侧的定格、这一轮的输入摘要(path2_web/annotation/revision.py)与这一版变了什么(path2_web/annotation/
version_diff.py;由 _report 出全文)。

不读行情:跑 app 的两步(run_app、app_buys)和版本指纹 app_ver 换成合成结果,标注写在临时目录,mapping 改从
临时目录读(<tmp>/mappings/<app>.yaml),不往 path2_apps/ 里写。

钉住的要求:
- start_round:上一轮定格抄成 prev;新快照记 {机器: 连续到齐的序号}、这个 pattern 的样本编号;股票 = 上一轮
  ∪ 这一轮里这个 pattern 有样本或反馈的股票;全历史区间、label_horizon 20 跑 app;打印的 YAML 写进 mapping 后
  会话段形状合格;round 文件已存在时拒绝覆盖;
- 第一轮(没有上一轮定格)且 app 没改:这一版变了什么写「无变化」;mapping 没写新快照时开头提醒;
- 反馈状态的新旧对照(含上一轮之后新加、删掉的反馈),lost(基准 node 对不上)逐条列出、不留格待填,反馈范围里砍掉的
  买点只给个数;跑 app 时把 mapping 声明的基准 node 交给取数、存进 round 文件;mapping 没声明基准 node 时
  start_round 照常定格并提醒,这一版变了什么拒绝出;摘要里存了基准 event 起止的反馈写出起止(三种反馈都写,整族另写
  起点),各处的买点日照判法 feedback_check 拆成五组(范围里在买、说过还算、同一次形状上还没评、说过不算、
  同一次形状上是用户正样本日的);
  会话段写坏时开头说明、原因标签当作没有,不误报「定格没写」;
- 逐天判断(mapping 会话段 verdicts)新旧两版都按它判;「还没评的日子」:日子与 feedback_check 的 unjudged 是同一批
  (合成数据与判法例子文件逐例核),按有没有这种日子挑反馈、不按状态,离范围几根按交易日带正负号,译出的条件只算
  在 app 里的行,点在基准 node 上的写明,条件两格与事实由脚本算(合成数据里没有事件字段,写「没跑出」;算法见
  test_annotation_day_cells.py),按字面读写「问到这几天的那一轮再判」,没有待填;只跑有还没评日子的那几只股票;摘要出这一段;带逐天判断、上一轮之后
  note / node / issue 改过的反馈,摘要那一处注明判断照旧保留;
- 用户自己的正样本日(这一轮定格时标注里的正样本,新旧两版都按它判):判法归进正样本日一组的日子不出逐天题、
  照列并写明按正样本算「不算」,只剩这种日子的反馈不算还没评;段首说明正样本日的半句只在列了正样本日时才有,
  没有时段首和原来逐字一样;说过「还算」、那天在范围外又是正样本日的,摘要列出请用户过目,注明这一版
  买不买,范围里的不列(照旧算范围里的正样本);
- 一条反馈写成「（落在 node）「理由」（编号，issue 值）」,不写 answer、dag;「各组现在」(旧反馈按 issue 成组)列出有一处还在买、
  有一处 lost、或这一版变了的 issue(只有一处的用反馈编号当名字),其余给个数;带 answer 和不带 answer 的反馈
  混在一起时这一版变了什么与摘要照常出;
- 还没有 app 时 start_round 照常定格(不跑买点);对这种 round 文件 round_digest 照出,version_diff.first_version 在
  建好 app 之后出「第一版」(各样本的结论),还没有 app 时报错;
- round_digest:定义、mapping、账本、上一轮以来的变化、按 issue 分组的反馈(状态用改之前的买点;写反馈时存下的段
  并排写改之前那一版同一次形状的段,挪了标「已挪动」、认不出写明)、全部样本及其成员框,相反的样本排前;
- 范围外砍掉的、新长出来的按族折叠(整族新长、同一族多买几天两种写法),两节合起来细看 12 族,按变化天数从大到小,
  其余给个数;链接格式;
- 样本结论的翻转只数两边都有结论的,按原因拆:app 改的(变坏、变好)、标注改的(改判);新放、挪进的另起一行计数;
  点名经用户改动、样本日落在买点日上的正样本,注明旧版 / 新版 / 两版;
- 删掉、挪走的正样本单列,点名旧版 app 原来就认不出的;
- as_of 缺口:缺号之后已到的批次这一轮不报,下一轮报。
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Optional
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
from path2_web import mapping
from path2_web.annotation import match, revision, store
from path2_web.annotation import version_diff as VD
from path2_web.app_run import AppBuys, HitBuys, NoSymbol, app_buys
from tests.path2_web.test_annotation_match import REF, _ref_run

TRAIN_END = "2025-12-31"
D = pd.bdate_range("2024-01-01", "2025-12-31").strftime("%Y-%m-%d").tolist()   # 合成的交易日


def _buys(families: dict, refs=()) -> AppBuys:
    """合成的买点:{族起点: [买点日]}。每族一个 hit,它的基准 event 是族起点那一根;全部基准 event = 各族的
    加上 refs(没进 hit 的那几天,每天一段)。基准 node 由假 app_buys 照接口交来的填上。"""
    fams = {k: tuple(sorted(v)) for k, v in sorted(families.items())}
    return AppBuys(families=fams, dates=tuple(D),
                   hits=tuple(HitBuys(spans=((k, k),), buy_days=v) for k, v in fams.items()),
                   ref_spans=tuple(sorted({(k, k) for k in (*fams, *refs)})))


def _with_nodes(b: AppBuys, per_hit: list, extra: Optional[dict] = None, names=("bo", "step", "plat")) -> AppBuys:
    """给合成的买点加上各 node 的事件(同 app_buys(nodes=True)):per_hit 是各 hit 绑的 {node: [[起, 止]]}(按 b.hits
    的先后),extra 是不在任何 hit 里的事件;全部事件 = 两者之并;names 是 app 的 node 名。"""
    hits = tuple(replace(h, nodes={k: tuple(tuple(x) for x in v) for k, v in n.items()}) for h, n in zip(b.hits, per_hit))
    spans: dict = {}
    for n in [*per_hit, extra or {}]:
        for k, v in n.items():
            spans.setdefault(k, set()).update(tuple(x) for x in v)
    return replace(b, hits=hits, node_spans={k: tuple(sorted(v)) for k, v in spans.items()}, node_names=tuple(names))


def _cut(oid, symbol, seen, node="step", pattern="p", **extra):
    """一份切法记录;extra 是 start、end、deny、add、ref、note。"""
    v = {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only", "app_ver": "0123456789abcdef",
         "node": node, "seen": [list(x) for x in seen], **extra}
    return {"kind": "annotated_cut", "id": oid, "base": None, "value": v}


def _line(*body, nodes=(), stretch=None, issue=None, src=None):
    """一行:body 是字串与 {atom: 字} 交替;nodes 是行首挂的 node [(node 名, 见到的段, 可选键)]。"""
    line = {"body": list(body)}
    if nodes:
        line["nodes"] = [{"node": n, "seen": [list(x) for x in seen], "ver": "0123456789abcdef", **more}
                         for n, seen, *rest in nodes for more in [rest[0] if rest else {}]]
    if stretch is not None:
        line["stretch"] = stretch
    if issue is not None:
        line["issue"] = issue
    if src is not None:
        line["from"] = src
    return line


def _lines_fb(oid, symbol, start, end=None, lines=(), target="range", **extra):
    """带 lines 的反馈(note、nodes 照存储的派生规则写)。"""
    lines = list(lines)
    op = _fb(oid, symbol, start, end, target=target, note=store.lines_note(lines), lines=lines, **extra)
    nodes = store.lines_nodes(lines)
    if nodes:
        op["value"]["nodes"] = nodes
    return op


def _ref(*days):
    """整族反馈存下的基准 event 起止(基准 node bo,每天一段)。"""
    return {"node": "bo", "spans": [[d, d] for d in days]}


@pytest.fixture
def env(tmp_path, monkeypatch):
    """临时标注目录 + 临时 mapping 目录 + 假 app。

    返回 SimpleNamespace:cfg、registry、app(buys: {股票: AppBuys},改它就是「改 app」;ver;calls 记每次跑 app
    的参数;nodes_for 记哪些股票是要了各 node 的事件跑的——没要的,假 app_buys 同真的一样不带它们)、
    write_mapping(session=None)、round(名字) → scratch 里的 round 文件路径。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    mdir = tmp_path / "mappings"
    mdir.mkdir()
    monkeypatch.setattr(mapping, "mapping_path", lambda mod: mdir / f"{mod.__name__.split('.')[-2]}.yaml")
    app = SimpleNamespace(buys={}, ver="aaaaaaaaaaaaaaaa", calls=[], nodes_for=set())

    def run_app(mod, cfg, symbol, start, end, params, label_horizon=20):
        app.calls.append((symbol, start, end, label_horizon))
        if symbol not in app.buys:
            raise NoSymbol(f"pkl not found: {symbol}")
        return symbol, None, {"end_node": "bo"}

    monkeypatch.setattr(revision, "run_app", run_app)
    def fake_app_buys(res, win, end_node, reference=None, nodes=False):
        b = replace(app.buys[res], reference=reference)
        if not nodes:      # 同真的 app_buys:没要各 node 的事件就不带
            b = replace(b, node_spans={}, node_names=(), hits=tuple(replace(h, nodes={}) for h in b.hits))
        if nodes:
            app.nodes_for.add(res)
        return b

    monkeypatch.setattr(revision, "app_buys", fake_app_buys)
    monkeypatch.setattr(revision, "app_ver", lambda mod: app.ver)
    # 逐天材料的条件格与事实要事件上的字段:合成数据里没有,缺省一只都不给(格子写「没跑出」);要测时往
    # app.day_runs 里放 day_cells.DayRun,app.day_run_calls 记每次要了哪几只
    app.day_runs, app.day_run_calls = {}, []

    def fake_day_runs(mod, cfg, symbols, reference):
        app.day_run_calls.append(sorted(symbols))
        return {s: app.day_runs[s] for s in symbols if s in app.day_runs}

    monkeypatch.setattr(revision, "_day_runs", fake_day_runs)
    # 这里的一天、一段反馈照补存之前的旧记录写(不带基准 event 起止,只按范围判):保存时不查「新建必带」等
    # reference 的保存规则(它们的测试在 test_annotation_store.py),带了的照常查形状
    monkeypatch.setattr(store, "_reference_save_rules", lambda r, ops: [])

    def write_mapping(pattern="p", session=None, notes=None, reference="bo"):
        doc = {"pattern": pattern, "features": {"w-pc-1": "bo"}}
        if reference is not None:
            doc["reference"] = reference
        if session is not None:
            doc["session"] = session
        if notes is not None:
            doc["notes"] = notes
        (mdir / "bo_only.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")

    return SimpleNamespace(
        cfg={"annotation_dir": str(adir), "machine": "pc", "frontend_port": 5171}, adir=adir,
        registry=SimpleNamespace(ids=lambda: ["bo_only"], get=lambda a: bo_only if a == "bo_only" else None),
        app=app, write_mapping=write_mapping, round=lambda name="round.json": tmp_path / "scratch" / name)


def _start(env, pattern="p", name="round.json", **kw):
    return revision.start_round(pattern, env.round(name), cfg=env.cfg, registry=env.registry, **kw)


def _finish(env, name="round.json"):
    """会话交还后存下同名的交还记录:这一轮才算走完,才能再开下一轮。"""
    env.round(name).with_name(env.round(name).stem + ".handback.md").write_text("改了 1 处。\n", encoding="utf-8")


def _report(env, pattern="p", name="round.json", **kw):
    """这一版变了什么(version_diff 的全文);round 文件定格时还没有 app 的改出第一版。"""
    R = env.round(name)
    if json.loads(R.read_text(encoding="utf-8"))["app_id"] is None:
        return VD.first_version(pattern, R, cfg=env.cfg, registry=env.registry, **kw)
    return VD.render(VD.compare(pattern, R, cfg=env.cfg, registry=env.registry, **kw))


def _printed_session(out: str) -> dict:
    """start_round 打印的 YAML(去掉 # 开头的说明行)→ {snapshot: ...}。"""
    return yaml.safe_load("\n".join(l for l in out.splitlines() if not l.startswith("#")))["session"]


def _sample(oid, symbol, date, judgment="pos", pattern="p", base=None):
    return {"kind": "sample", "id": oid, "base": base,
            "value": {"id": oid, "symbol": symbol, "date": date, "pattern": pattern, "judgment": judgment,
                      "members": []}}


def _fb(oid, symbol, start, end=None, target="point", pattern="p", answer=None, **extra):
    """一条反馈;缺省是 point / 写了理由 / 不带 answer。answer 给了就是带 answer 的那种形状;note=None 表示不带理由。"""
    v = {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only", "app_ver": "0123456789abcdef",
         "start": start, "end": end or start, "target": target, "source": "picked", "note": "不该买", **extra}
    if answer is not None:
        v["answer"] = answer
    if v["note"] is None:
        del v["note"]
    return {"kind": "feedback", "id": oid, "base": None, "value": v}


def _save(env, *ops):
    store.append_batch(env.cfg, list(ops))


def _rev(env, kind, oid):
    return store.read_annotations(env.cfg)["revs"][kind][oid]


def _edit_sample(env, oid, **changes):
    """改一个样本的字段(值为 None 即删掉这个样本)。"""
    cur = {s["id"]: {**s, "symbol": c["symbol"]} for c in store.read_annotations(env.cfg)["state"]["charts"]
           for s in c["samples"]}[oid]
    value = None if changes.get("delete") else {**cur, **changes}
    return {"kind": "sample", "id": oid, "base": _rev(env, "sample", oid), "value": value}


def _link(date, symbol="AAA", pattern="p") -> str:
    return f"http://localhost:5171/#symbol={symbol}&date={date}&pattern={pattern}&mode=compare"


def _digest(env, pattern="p", name="round.json", **kw):
    return revision.round_digest(pattern, env.round(name), cfg=env.cfg, registry=env.registry, **kw)


_FB_PART_HEADS = (("各组现在", "issues"), ("基准 node 对不上的反馈", "lost"), ("还没评的日子", "unjudged"),
                  ("还算与正样本冲突的日子", "conflict"), ("改写过的反馈", "rewritten"))


def _fb_all_parts(sec: str) -> dict:
    """① 一节(或摘要 issue 一节)按段拆开:{rows, issues, lost, unjudged, conflict, rewritten}。unjudged 收这一段的
    全部「- 」行(含缩进的逐天行),其余段只收顶格的「- 」行。"""
    parts, cur = {"rows": [], "issues": [], "lost": [], "unjudged": [], "conflict": [], "rewritten": []}, "rows"
    for line in sec.splitlines():
        head = next((key for text, key in _FB_PART_HEADS if line.startswith(text)), None)
        if head is not None:
            cur = head
        elif line.startswith("- ") or (cur == "unjudged" and line.startswith("  - ")):
            parts[cur].append(line)
    return parts


def _fb_parts(sec: str) -> tuple[list[str], list[str], list[str]]:
    """① 一节里的前三段「- 」行:(逐条的状态变化, 各组现在, lost 待交代)。"""
    parts = _fb_all_parts(sec)
    return parts["rows"], parts["issues"], parts["lost"]


def _section(report: str, title_start: str) -> str:
    """全文里以「## <title_start>」开头的那一节(到下一个 ## 为止)。"""
    parts = report.split("\n## ")
    hits = [p for p in parts if p.startswith(title_start)]
    assert len(hits) == 1, f"找不到节 {title_start}:\n{report}"
    return hits[0]


# ───────────────────────── 开头定格 ─────────────────────────

def test_start_round_snapshot_symbols_and_yaml(env, capsys):
    """prev 抄自 mapping;新快照按连续序号记;股票 = 上一轮 ∪ 这一轮有样本或反馈的(别的 pattern 不算);
    全历史区间跑 app;读不到行情的记下来、不整体失败;打印的 YAML 写进 mapping 后形状合格;不覆盖已有 round 文件。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]), _sample("s-pc-2", "CCC", D[20]),
          _sample("s-pc-3", "ZZZ", D[30], pattern="q"))
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": ["s-pc-1", "s-pc-2"]},
                               "tags": {"f-pc-4": "for_tuning"}})
    _save(env, _edit_sample(env, "s-pc-2", delete=True), _fb("f-pc-4", "BBB", D[40]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]}), "BBB": _buys({})}

    rnd = _start(env)
    assert rnd["prev"] == {"seen": {"pc": 1}, "samples": ["s-pc-1", "s-pc-2"]}
    assert rnd["snapshot"]["seen"] == {"pc": 2} and rnd["snapshot"]["samples"] == ["s-pc-1"]
    assert sorted(env.app.calls) == [(s, "1900-01-01", TRAIN_END, 20) for s in ("AAA", "BBB", "CCC")]
    assert set(rnd["buys"]) == {"AAA", "BBB"} and set(rnd["unavailable"]) == {"CCC"}
    assert json.loads(env.round().read_text(encoding="utf-8")) == rnd
    assert AppBuys.from_dict(rnd["buys"]["AAA"]) == replace(env.app.buys["AAA"], reference="bo")   # 带基准 event

    session = _printed_session(capsys.readouterr().out)
    assert session == {"snapshot": rnd["snapshot"]}
    env.write_mapping(session={**session, "tags": {"f-pc-4": "for_tuning"}})   # 会话照打印的写进 mapping
    (m,) = mapping.read_mappings(env.registry)
    assert m["session_problem"] is None and m["session"]["snapshot"] == rnd["snapshot"]

    with pytest.raises(FileExistsError):
        _start(env)


def test_start_round_runs_cut_only_stocks_and_stores_node_events_where_heads_are(env):
    """有切法记录的股票算标过(spec 第 3 节):只有切法记录、没有样本也不买的股票,定格和这一版变了什么重跑时也跑;有行首
    (一行挂了 node 或现象时段)或切法记录的股票另存各 node 的全部事件与每个 hit 绑的事件(第 5 节「round 文件」),
    范围按股票收窄;别的股票照旧逐键不变。别的 pattern 的切法记录不算。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]),
          _lines_fb("f-pc-2", "BBB", D[20], D[22], [_line("放量", nodes=[("step", [(D[18], D[20])])])]),
          _cut("c-pc-3", "CCC", [(D[30], D[33])], end=D[34]),
          _lines_fb("f-pc-4", "DDD", D[40], D[41], [_line("只写字，不挂行首")]),
          _lines_fb("f-pc-5", "FFF", D[50], D[51], [_line("跌", stretch={"start": D[49], "end": D[51]})]),
          _cut("c-pc-6", "EEE", [(D[60], D[61])], end=D[62], pattern="q"))
    env.write_mapping()
    with_n = {sym: _with_nodes(_buys({D[k]: [D[k + 2]]}), [{"step": [[D[k], D[k + 1]]], "bo": [[D[k], D[k]]]}],
                               {"plat": [[D[k + 5], D[k + 9]]]})
              for sym, k in (("AAA", 9), ("BBB", 19), ("CCC", 29), ("DDD", 39), ("FFF", 48))}
    env.app.buys = dict(with_n)

    rnd = _start(env)
    assert sorted(c[0] for c in env.app.calls) == ["AAA", "BBB", "CCC", "DDD", "FFF"]
    assert env.app.nodes_for == {"BBB", "CCC", "FFF"}
    for sym in ("BBB", "CCC", "FFF"):
        assert AppBuys.from_dict(rnd["buys"][sym]) == replace(with_n[sym], reference="bo")
    for sym in ("AAA", "DDD"):     # 没有行首、没有切法记录:和以前一样不存各 node 的事件
        assert set(rnd["buys"][sym]) == {"families", "dates", "reference", "hits", "ref_spans"}
        assert all(set(h) == {"spans", "buy_days"} for h in rnd["buys"][sym]["hits"])

    env.app.calls.clear()
    env.app.nodes_for.clear()
    _report(env)
    assert sorted(c[0] for c in env.app.calls) == ["AAA", "BBB", "CCC", "DDD", "FFF"]
    assert env.app.nodes_for == {"BBB", "CCC", "FFF"}


def test_first_round_unchanged_app_reports_no_change(env, capsys):
    """第一轮(mapping 没有会话段):prev 为空,两边用同一份标注;app 不改 → 「无变化」。mapping 没写这一轮的
    新快照时开头提醒,写上之后不再提醒;读不到行情的股票列在开头。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]), _fb("f-pc-2", "AAA", D[10], D[12], target="range", answer="off_pattern",
                                                  note=None, nodes=["bo"]),
          _sample("s-pc-3", "NOPE", D[30]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11]]})}
    rnd = _start(env)
    assert rnd["prev"] is None

    report = _report(env)
    assert "**无变化**" in report and "第一轮" in report
    assert "朱红 1 条" in report and "读不到行情、没比的股票：NOPE" in report
    assert "注意" in report

    env.write_mapping(session=_printed_session(capsys.readouterr().out))
    report = _report(env)
    assert "**无变化**" in report and "注意" not in report
    assert "状态都没变。" in _section(report, "① ")      # 无变化时各节照出,各写没变


def test_round_file_records_code_version_and_files_without_it_still_read(env):
    """round 文件的 code_version 键原样记下定格脚本给的代码版本;没有这个键的 round 文件(旧 4 轮那样),读 round
    文件、出这一版变了什么照旧(格式标记不管这个键,两台机器上的旧代码也读得了带它的文件)。"""
    from path2_web.annotation import round_checks as rc
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    code = {"skill": {"repo": "/r", "dir": ".claude/skills/annotation-round", "commit": "a" * 40, "dirty": []},
            "session": {"repo": "/r", "dir": "path2_web", "commit": "a" * 40, "dirty": ["path2_web/x.py"]}}
    rnd = _start(env, code_version=code)
    assert rnd["code_version"] == code and rnd["format"] == revision.ROUND_FORMAT
    assert json.loads(env.round().read_text(encoding="utf-8"))["code_version"] == code

    old = {k: v for k, v in rnd.items() if k != "code_version"}
    env.round().write_text(json.dumps(old, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    assert rc.load_round(env.round(), "p") == old
    assert "**无变化**" in _report(env)


# ───────────────────────── 反馈的状态 ─────────────────────────

def _consent(*fids) -> dict:
    """旧账本里他同意这几条反馈「不再作数」的那一行(redefined 只在他现在还说着不再作数时作数,ledger.tags_now)。"""
    from path2_web.annotation import ledger_legacy as LL
    return {"where": "none", "from": list(fids), "state": "noted 2026-11-17 " + LL.consent_sentence(fids, "这条不算了")}


def test_feedback_status_changes_lost_and_in_range_count(env):
    """反馈状态新旧对照只列变了的;lost 留一行待会话交代;朱红按原因标签判;反馈范围里砍掉的买点只给个数。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[10]),                                                    # matched → unmatched
          _fb("f-pc-2", "AAA", D[35], D[36], target="family", family_start=D[30],
              reference=_ref(D[30])),                                                     # matched → lost
          _fb("f-pc-3", "AAA", D[60], D[62], target="range"),                              # unmatched,没变
          _fb("f-pc-4", "AAA", D[70]),                                                    # matched,定义改过
          _fb("f-pc-5", "AAA", D[72]))                                                    # matched,朱红
    env.write_mapping(session={"tags": {"f-pc-4": "redefined", "f-pc-2": "unhandled"}, "conditions": [_consent("f-pc-4")]})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[30]: [D[35], D[36]], D[68]: [D[70], D[72]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[68]: [D[70], D[72]]})}   # 改 app:前两族没了,基准 event 也对不上

    sec = _section(_report(env), "① ")
    rows, issues, lost = _fb_parts(sec)
    assert len(rows) == 2 and len(lost) == 1   # 两条变了的 + 一条基准 node 对不上
    assert "「不该买」（f-pc-1）：`matched` → `unmatched`" in rows[0]
    assert "（f-pc-2）：`matched` → 基准 node 对不上" in rows[1]
    assert "（f-pc-2）" in lost[0] and "待填" not in lost[0]       # 不留格给会话填(交还时要说的照 SKILL 说)
    assert issues == ["- `f-pc-4`「不该买」：1 处，还在买 1 处",                      # 还在买的在前
                      "- `f-pc-5`「不该买」：1 处，还在买 1 处",
                      "- `f-pc-2`「不该买」：1 处，还在买 0 处，基准 node 对不上 1 处，这一版变了 1 处",   # lost 其次
                      "- `f-pc-1`「不该买」：1 处，还在买 0 处，这一版变了 1 处"]
    assert "另有 1 组各处都不买了、这一版没变。" in sec        # f-pc-3
    assert "其余 3 条没变" in sec
    assert "现在 5 条反馈：朱红 1 条、还没评 0 条、基准 node 对不上 1 条、`unmatched` 2 条。" in sec
    assert "共 3 天。" in _section(_report(env), "② ")
    assert "没有。" in _section(_report(env), "③ ")


def test_verdicts_decide_status_in_report_and_digest(env):
    """逐天判断从 mapping 会话段 verdicts 读,新旧两版都按它判(它不随版本变):同一次形状上范围外在买的日子,没评过的
    记还没评(unjudged),记了还算的朱红;这一版变了什么 ① 的总数与「各组现在」、摘要的 issue 一节都数到还没评的。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-2", "AAA", D[22], D[23], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping(session={"verdicts": {"f-pc-2": {"upheld": [D[15], D[16]]}}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16], D[17]]})}   # 改 app:同一次形状多买一天,状态都不变

    sec = _section(_report(env), "① ")
    rows, issues, lost = _fb_parts(sec)
    assert rows == [] and lost == []
    assert "现在 2 条反馈：朱红 1 条、还没评 1 条、基准 node 对不上 0 条、`unmatched` 0 条。" in sec
    assert issues == ["- `f-pc-2`「不该买」：1 处，还在买 1 处",
                      "- `f-pc-1`「不该买」：1 处，还在买 0 处，还没评 1 处"]
    digest = _section(_digest(env), "issue")
    assert "还在买 1 处、还没评 1 处、基准 node 对不上 0 处。" in digest
    assert "### `f-pc-1`（1 处，还在买 0 处，还没评 1 处）" in digest
    assert "还没评（`unjudged`）" not in digest      # 摘要里状态照写取值
    assert "`unjudged`" in digest


def test_report_and_digest_join_reference_cuts(env):
    """报告和摘要的状态与页面同一份判法:认同一次形状时并上用户对基准 node 的切法记录。f-pc-1 存下的基准 event 在
    D[10],改版前后那一族都在 D[12] 起、在 D[15] 买,和存下的不共用 K 线(不并上新旧两版都是基准 node 对不上);
    用户对 bo 的切法记录把那段拨到 D[10]～D[12],并上后同一次形状认得出,D[15] 用户没评过 → 这一版变了什么的 ① 和
    摘要(按改之前的买点)都数成还没评,摘要「还没评的日子」里列出 D[15]。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          {"kind": "annotated_cut", "id": "c-pc-2", "base": None,
           "value": {"id": "c-pc-2", "symbol": "AAA", "pattern": "p", "app_id": "bo_only",
                     "app_ver": "0123456789abcdef", "node": "bo", "seen": [[D[10], D[10]]], "end": D[12],
                     "ref": [D[10], D[10]]}})
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[12]: [D[15]]})}
    _start(env)
    report = _report(env)                                   # 改版前后买点一样:「无变化」
    assert "**无变化**" in report
    assert "现在 1 条反馈：朱红 0 条、还没评 1 条、基准 node 对不上 0 条、`unmatched` 0 条。" in report
    digest = _section(_digest(env), "issue")
    assert D[15] in "\n".join(_fb_all_parts(digest)["unjudged"])
    assert "还在买 0 处、还没评 1 处、基准 node 对不上 0 处。" in digest


def _unjudged_shown(block_lines: list[str], pos: bool = False) -> dict:
    """「还没评的日子」一段里每条反馈列出的日子:{反馈编号: [(日期, 离范围几根)]}(从逐天那几行读回)。pos 为 False
    只读要出题的那几行,为 True 只读写明「这天是你的正样本」的那几行;列出过任一种日子的反馈都有键。"""
    out, cur = {}, None
    for line in block_lines:
        if line.startswith("- "):
            cur = re.search(r"（(f-[a-z]+-\d+)", line).group(1)
            out[cur] = []
        else:
            day = re.match(r"  - \[(\d{4}-\d{2}-\d{2})\]\([^)]*\)：离你标的范围 ([+-]\d+) 根；", line)
            if day and ("这天是你的正样本" in line) == pos:
                out[cur].append((day.group(1), int(day.group(2))))
    return out


def test_unjudged_material_same_days_as_the_judge(env):
    """摘要 issue 一节的「还没评的日子」:日子与判法 match.feedback_check 拆出的 unjudged 是同一批(按反馈挑的是有没评日子
    的,不按状态:范围里还红着、又有没评日子的那条也列);离范围几根带正负号;有译出、在 app 里的条件就写出 where、
    留两格待填,没有就写没有(用户说不加的、两轮之间定下还没实施的行不算:它们不在 app 里);点在基准 node 上的
    写明一句;用户的正样本日是判法的正样本日一组,照列、不出题,只剩这种日子的反馈不写条件那几行;下一轮的摘要
    同一种写法。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10]),
              nodes=["bo"]),                                            # 点在基准 node 上,没有逐天判断
          _fb("f-pc-2", "AAA", D[22], D[23], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-3", "AAA", D[40], D[41], target="family", family_start=D[38], reference=_ref(D[38])),
          _fb("f-pc-4", "AAA", D[60]),                                  # 一天的反馈,范围里在买
          _sample("s-pc-9", "AAA", D[50]))                              # 正样本落在 f-pc-3 还没评的那天
    verdicts = {"f-pc-2": {"upheld": [D[15]], "cleared": [D[16]]}, "f-pc-3": {"cleared": [D[45]]}}
    env.write_mapping(session={"verdicts": verdicts,
                               "conditions": [{"where": "bo.quiet", "from": ["f-pc-2", "f-pc-9"],
                                               "state": "for_tuning 2026-11-17 只差门槛"},
                                              {"where": "bo.calm", "from": ["f-pc-2"],
                                               "state": "unmeasured 2026-11-17 用户同意新加"},
                                              {"where": "bo", "from": ["f-pc-3"],
                                               "state": "declined 2026-11-17 两轮之间用户说这几天不算"},
                                              {"where": "bo.late", "from": ["f-pc-1"],
                                               "state": "pending 2026-11-17 两轮之间用户定，待下一轮实施"}]})
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16], D[17]], D[38]: [D[41], D[45], D[50]], D[59]: [D[60]]})}
    _start(env)                                                          # 不改 app:「无变化」

    assert "**无变化**" in _report(env)
    parts = _fb_all_parts(_section(_digest(env), "issue"))
    shown = _unjudged_shown(parts["unjudged"])
    shown_pos = _unjudged_shown(parts["unjudged"], pos=True)
    buys = replace(env.app.buys["AAA"], reference="bo")                  # 跑 app 时交的基准 node(同假 app_buys)
    fbs = {f["id"]: f for f in revision._pattern_objects(store.read_annotations(env.cfg)["state"], "p")[1].values()}
    judged = {fid: match.feedback_check(fb, buys, verdicts.get(fid), pos_days=[D[50]])[1] for fid, fb in fbs.items()}
    listed = {k for k, v in judged.items() if v["unjudged"] or v[match.POS_SAMPLE]}
    assert {fid: [d for d, _ in days] for fid, days in shown.items()} == {k: judged[k]["unjudged"] for k in listed}
    assert {fid: [d for d, _ in days] for fid, days in shown_pos.items()} == \
        {k: judged[k][match.POS_SAMPLE] for k in listed}
    assert shown == {"f-pc-1": [(D[15], -5), (D[16], -4), (D[17], -3)],   # 范围前:负
                     "f-pc-2": [(D[17], -5)],                              # 还算的 15 朱红、不算的 16 不计;状态 matched 也列
                     "f-pc-3": []}                                         # 范围里 41 在买、45 记了不算、50 是正样本日
    assert shown_pos == {"f-pc-1": [], "f-pc-2": [], "f-pc-3": [(D[50], 9)]}
    block = "\n".join(parts["unjudged"])
    assert "（f-pc-1）：还没评 3 天" in block
    assert "（f-pc-3）：还没评 0 天，另有 1 天是你的正样本、按「不算」算" in block
    assert "  - 这条点在基准 node `bo` 上（这一次形状以它为准）" in block
    assert block.count("按字面读：问到这几天的那一轮再判") == 4     # f-pc-1 三天 + f-pc-2 一天:摘要不判,问到那一轮再判
    assert (f"  - [{D[50]}]({_link(D[50])})：离你标的范围 +9 根；这天是你的正样本（s-pc-9）："
            "按你的正样本算「不算」，不出题") in block                    # 正样本日不出题
    assert "待填" not in block                                           # 答案唯一的格由脚本算,没有一格留给会话
    assert "  - 译出的条件：`bo.calm`、`bo.quiet`；在你标的那几天：（这只股票没跑出逐天读数）" in block    # f-pc-2(按 where 排)
    assert block.count("译出的条件这天：（这只股票没跑出逐天读数）") == 1
    assert block.count("  - 译出的条件：app 里还没有从这条译出的条件") == 1          # f-pc-1(pending);f-pc-3 不出题、不写
    assert (f"  - [{D[17]}]({_link(D[17])})：离你标的范围 -5 根；译出的条件这天：（这只股票没跑出逐天读数）；"
            "按字面读：问到这几天的那一轮再判") in block
    assert env.app.day_run_calls[-1] == ["AAA"]                          # 只跑有还没评日子的反馈所在的股票

    _finish(env)
    _start(env, name="r2.json")
    digest = _digest(env, name="r2.json")
    assert _unjudged_shown(_fb_all_parts(_section(digest, "issue"))["unjudged"]) == shown
    assert _unjudged_shown(_fb_all_parts(_section(digest, "issue"))["unjudged"], pos=True) == shown_pos
    issue = _section(digest, "issue")
    assert (f"`matched`；范围里在买 0 天；你说过还算、还在买 1 天：{D[15]}；同一次形状上还没评 1 天：{D[17]}；"
            f"你说过不算、不计 1 天：{D[16]}（f-pc-2") in issue
    assert (f"范围里在买 1 天：{D[41]}；你说过不算、不计 1 天：{D[45]}；是你的正样本、按不算算 1 天：{D[50]}"
            "（f-pc-3") in issue


def test_pos_days_in_report_and_digest_status_and_conflicts(env):
    """用户自己的正样本日:正样本取这一轮定格时的标注,新旧两版都按它判(同 verdicts 的口径),所以上一轮之后新放的
    正样本不在 ① 里显示成「状态变了」;只剩正样本日的(和说过不算的)反馈记 unmatched、不算还没评;说过「还算」、
    那天又是正样本日的,照旧朱红,摘要列出请用户过目,注明这一版买不买;负样本不算。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-2", "AAA", D[22], D[23], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-3", "AAA", D[24], D[25], target="family", family_start=D[10], reference=_ref(D[10])))
    verdicts = {"f-pc-2": {"upheld": [D[15], D[30]]}, "f-pc-3": {"cleared": [D[16]]}}
    env.write_mapping(session={"verdicts": verdicts})
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16]]})}
    _start(env)
    _finish(env)
    _save(env, _sample("s-pc-5", "AAA", D[15]), _sample("s-pc-6", "AAA", D[30]),     # 上一轮之后新放的正样本
          _sample("s-pc-7", "AAA", D[16], judgment="neg"))                          # 负样本不算
    _start(env, name="r2.json")                                                    # 不改 app

    report = _report(env, name="r2.json")
    assert "**无变化**" in report                    # 新放的正样本同时作用于新旧两版,不显示成状态变了
    assert "现在 3 条反馈：朱红 1 条、还没评 1 条、基准 node 对不上 0 条、`unmatched` 1 条。" in report
    parts = _fb_all_parts(_section(_digest(env, name="r2.json"), "issue"))
    assert _unjudged_shown(parts["unjudged"]) == {"f-pc-1": [(D[16], -4)], "f-pc-2": [(D[16], -6)], "f-pc-3": []}
    assert _unjudged_shown(parts["unjudged"], pos=True) == {"f-pc-1": [(D[15], -5)], "f-pc-2": [],
                                                            "f-pc-3": [(D[15], -9)]}
    label = f"- [AAA {D[22]}～{D[23]}]({_link(D[22])}) 「不该买」（f-pc-2）"
    assert parts["conflict"] == [
        f"{label}：[{D[15]}]({_link(D[15])}) 是你的正样本（s-pc-5）；这一版在买这天，按你说的「还算」算",
        f"{label}：[{D[30]}]({_link(D[30])}) 是你的正样本（s-pc-6）；这一版不买这天"]

    digest = _digest(env, name="r2.json")
    issue = _section(digest, "issue")
    assert "还在买 1 处、还没评 1 处、基准 node 对不上 0 处。" in issue
    assert (f"`unmatched`；范围里在买 0 天；你说过不算、不计 1 天：{D[16]}；是你的正样本、按不算算 1 天：{D[15]}"
            "（f-pc-3") in issue
    assert "还算与正样本冲突的日子" in issue and issue.count("是你的正样本（s-pc-") == 4   # f-pc-1、f-pc-3 各一天 + 冲突两天



def test_dialog_whole_day_samples_count_like_page_samples(env):
    """他在对话里对整天说的判断(账本里的对话样本,ledger.merge_samples)和页面样本一样算:定格时跑它所在的股票(页面上
    没标过的 BBB 也跑);摘要与这一版变了什么里,反馈状态把它当正样本日(同一次形状上只剩这天的,记 unmatched、不算
    还没评)。"""
    said = {"value": "pos", "quote": "这天就该买", "at": "2026-01-05T09:00:00Z"}
    _save(env, _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping(session={"format": 2, "user": {"places": {f"sample AAA {D[15]}": said,
                                                                f"sample BBB {D[30]}": said}}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]}), "BBB": _buys({D[29]: [D[30]]})}
    rnd = _start(env)
    assert set(rnd["buys"]) == {"AAA", "BBB"}
    assert "还在买 0 处、还没评 0 处、基准 node 对不上 0 处。" in _section(_digest(env), "issue")
    assert "现在 1 条反馈：朱红 0 条、还没评 0 条、基准 node 对不上 0 条、`unmatched` 1 条。" in _report(env)
    env.write_mapping(session={"format": 2})                         # 对照:没有对话样本时这天还没评
    assert "还在买 0 处、还没评 1 处、基准 node 对不上 0 处。" in _section(_digest(env), "issue")

def test_digest_samples_and_conflicts_take_dialog_samples(env):
    """摘要「样本」「正样本冲突候选」两节也并进他在对话里对整天说的判断(ledger.merge_samples):对话里说的那张写原话、
    时刻和它盖掉的页面样本,被更晚的对话值盖掉的页面样本不再单列;对话里的正判断落进现象时段的照样列成候选。"""
    later = {"value": "pos", "quote": "这天就该买", "at": "2030-01-05T09:00:00Z"}
    _save(env, _sample("s-pc-5", "AAA", D[15], judgment="neg"),
          _lines_fb("f-pc-1", "AAA", D[20], D[21], lines=[_line("阴跌", stretch={"start": D[28], "end": D[31]})]))
    env.write_mapping(session={"format": 2, "user": {"places": {f"sample AAA {D[15]}": later,
                                                                f"sample AAA {D[30]}": later}}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]], D[29]: [D[30]]})}
    _start(env)
    digest = _digest(env)
    samples = _section(digest, "样本")
    assert "（s-pc-5）" not in samples                                       # 被更晚的对话值盖掉,不再单列
    assert f"（sample AAA {D[15]}）" in samples and f"（sample AAA {D[30]}）" in samples
    assert "  - 对话里说的（2030-01-05T09:00:00Z）：「这天就该买」；盖掉页面上的 `s-pc-5`" in samples
    pos = _section(digest, "正样本冲突候选")
    assert f"sample AAA {D[30]} 落进 f-pc-1 第 1 行的现象时段" in pos and f"sample AAA {D[15]}" not in pos


_UNJUDGED_HEAD = ("还没评的日子：同一次形状上、你没标的这些日子还在买，等你逐天说「还算」还是「不算」这条的错"
                  "（每天三格：离你标的范围几根；这条译出的条件在你标的那几天挡没挡、这天过没过；按你原话的字面读，"
                  "这天带不带着这个毛病——这一格问到这几天的那一轮再判；每天下面附几样事实）")


def test_pos_half_sentence_and_conflicts_only_where_they_apply(env):
    """摘要「还没评的日子」段首:没列正样本日时和原来逐字一样,列了才多那半句。冲突段只列范围外的日子:说过还算、
    落在反馈范围里的正样本日照旧算「范围里你的正样本」(摘要那一处写出),不在冲突段再列一次。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-2", "AAA", D[15], D[15], target="range", reference=_ref(D[10])),     # 范围里就是 15
          _fb("f-pc-3", "AAA", D[24], D[25], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping(session={"verdicts": {"f-pc-2": {"upheld": [D[15]]}, "f-pc-3": {"upheld": [D[15]]}}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16]]})}
    _start(env)
    lines = _section(_digest(env), "issue").splitlines()
    assert _UNJUDGED_HEAD + "：" in lines                                  # 没有正样本:逐字同原来
    assert not any("还算与正样本冲突的日子" in l for l in lines)
    _finish(env)

    _save(env, _sample("s-pc-5", "AAA", D[15]))
    _start(env, name="r2.json")
    report = _section(_digest(env, name="r2.json"), "issue")
    assert _UNJUDGED_HEAD + "；正好是你正样本的那几天照列，按你的正样本算「不算」，不出题：" in report.splitlines()
    parts = _fb_all_parts(report)
    assert _unjudged_shown(parts["unjudged"], pos=True)["f-pc-1"] == [(D[15], -5)]
    assert [re.search(r"（(f-[a-z]+-\d+)", l).group(1) for l in parts["conflict"]] == ["f-pc-3"]   # f-pc-2 在范围里,不列
    issue = _section(_digest(env, name="r2.json"), "issue")
    assert f"范围里你的正样本：{D[15]}（s-pc-5）（f-pc-2" in issue
    conflict = issue.split("还算与正样本冲突的日子")[1]
    assert "（f-pc-3）" in conflict and "（f-pc-2）" not in conflict


@pytest.mark.parametrize("case", REF["cases"], ids=[c["name"] for c in REF["cases"]])
def test_unjudged_days_follow_the_judge_on_reference_examples(case):
    """判法例子文件逐例:逐天材料的日子 = feedback_check 的 unjudged 与正样本日一组(判法扩到哪种反馈,这里就跟到哪种;
    并上切法记录的那几例同样把切法记录交给判法)。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference=case["declared"])
    fb = {"id": "f-pc-1", **case["feedback"]}
    want = match.feedback_check(fb, buys, case.get("verdict"), pos_days=case.get("pos_days"), cuts=case.get("cuts"))[1]
    days, on_pos = revision._unjudged_days(fb, buys, case.get("verdict"), case.get("pos_days"), case.get("cuts"))
    assert [d for d, _ in days] == want["unjudged"] and [d for d, _ in on_pos] == want[match.POS_SAMPLE]


def test_bars_from_range_counts_trading_days_with_sign():
    """离范围几根按交易日算:范围后离 end、范围前离 start,范围里为 0;两端不是交易日按范围里的最后 / 最早一根。"""
    days = ("2025-01-02", "2025-01-03", "2025-01-06", "2025-01-07", "2025-01-08", "2025-01-09")
    f = revision._bars_from_range
    assert f("2025-01-09", "2025-01-03", "2025-01-06", days) == 3
    assert f("2025-01-02", "2025-01-06", "2025-01-07", days) == -2
    assert f("2025-01-06", "2025-01-03", "2025-01-07", days) == 0
    assert f("2025-01-08", "2025-01-03", "2025-01-05", days) == 3     # 01-05 是周日:按 01-03 算
    assert f("2025-01-02", "2025-01-04", "2025-01-07", days) == -2    # 01-04 是周六:按 01-06 算


def test_target_text_writes_stored_reference_for_any_target():
    """摘要里一处的 target:存了基准 event 起止的三种反馈都写出来(不只整族);整族另写起点、没存的注明。"""
    ref = {"node": "step", "spans": [[D[1], D[2]], [D[5], D[5]]]}
    f = revision._target_text
    assert f({"target": "family", "family_start": D[0], "reference": ref}) == \
        f"`family`（起点 {D[0]}，写反馈时存下的基准 step：{D[1]}～{D[2]}、{D[5]}（那天页面上的段，不是这一版的切法））"
    assert f({"target": "family", "family_start": D[0]}) == f"`family`（起点 {D[0]}，没存基准 event 起止）"
    assert f({"target": "point", "reference": ref}) == f"`point`（写反馈时存下的基准 step：{D[1]}～{D[2]}、{D[5]}（那天页面上的段，不是这一版的切法））"
    assert f({"target": "range"}) == "`range`"


def test_rewritten_feedback_keeps_verdicts_and_asks_to_check(env):
    """带着逐天判断的反馈,上一轮之后 note / 点出的 node / issue 改过:判断照旧保留(状态照旧按它判),摘要那一处写
    「内容改过，以前的逐天判断照旧保留」;没带逐天判断的只写「内容改过」。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-2", "AAA", D[30]),
          _fb("f-pc-3", "AAA", D[40]))
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": []},
                               "verdicts": {"f-pc-1": {"upheld": [D[15]], "cleared": [D[16]]},
                                            "f-pc-3": {"upheld": [D[41]]}}})
    rev = _rev(env, "feedback", "f-pc-1")
    old = store.read_annotations(env.cfg)["state"]
    f1 = next(f for c in old["charts"] for f in c["feedback"] if f["id"] == "f-pc-1")
    f2 = next(f for c in old["charts"] for f in c["feedback"] if f["id"] == "f-pc-2")
    _save(env, {"kind": "feedback", "id": "f-pc-1", "base": rev,
                "value": {**{k: v for k, v in f1.items() if k != "symbol"}, "symbol": "AAA", "note": "阶跃放量不够",
                          "issue": "i-pc-1"}},
          {"kind": "feedback", "id": "f-pc-2", "base": _rev(env, "feedback", "f-pc-2"),
           "value": {**f2, "symbol": "AAA", "note": "改了理由"}})
    env.app.buys = {"AAA": _buys({D[10]: [D[15], D[16]], D[40]: [D[41]]})}
    _start(env)

    issue = _section(_digest(env), "issue")
    assert "（f-pc-1，内容改过，以前的逐天判断照旧保留）" in issue
    assert "（f-pc-2，内容改过）" in issue


def test_shared_issue_grouped_with_still_bought_count(env):
    """共享同一个 issue 的几处挨着列、编号后带 issue 值;「各组现在」每个 issue 一组一行,写标了几处、还在买几处、
    这一版变了几处,共享的用 issue 值当名字、只有一处的用反馈编号;点出的 node 写成「落在」。"""
    _save(env,
          _fb("f-pc-1", "BBB", D[10], issue="i-pc-1", nodes=["bo"]),                      # matched → unmatched
          _fb("f-pc-2", "AAA", D[40]),                                                    # 各写各的,matched → unmatched
          _fb("f-pc-3", "AAA", D[70], issue="i-pc-1", nodes=["bo"]))                      # matched,没变
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[38]: [D[40]], D[68]: [D[70]]}), "BBB": _buys({D[9]: [D[10]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[68]: [D[70]]}), "BBB": _buys({})}

    sec = _section(_report(env), "① ")
    rows, issues, _ = _fb_parts(sec)
    assert len(rows) == 2
    assert "「不该买」（f-pc-2）：`matched` → `unmatched`" in rows[0]          # 各写各的排前
    assert "（落在 bo）「不该买」（f-pc-1，issue i-pc-1）：`matched` → `unmatched`" in rows[1]
    assert issues == ["- `i-pc-1`（落在 bo）「不该买」：2 处，还在买 1 处，这一版变了 1 处",
                      "- `f-pc-2`「不该买」：1 处，还在买 0 处，这一版变了 1 处"]
    assert "另有" not in sec


def test_feedback_added_and_deleted_and_family_grows(env):
    """上一轮之后删掉的反馈、新加的反馈都列进 ①(另一边写「没有这条」);同一族在新版多买了几天,
    ④ 写「X 天变 Y 天」。"""
    _save(env, _fb("f-pc-1", "AAA", D[101]), _fb("f-pc-2", "AAA", D[150]))
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": []}})
    _save(env, {"kind": "feedback", "id": "f-pc-1", "base": _rev(env, "feedback", "f-pc-1"), "value": None},
          _fb("f-pc-3", "AAA", D[103], D[105], target="range"))
    env.app.buys = {"AAA": _buys({D[100]: [D[101], D[102]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[100]: D[101:106]})}

    report = _report(env)
    sec = _section(report, "① ")
    rows, issues, _ = _fb_parts(sec)
    assert [l.split(") ", 1)[1] for l in rows] == ["「不该买」（f-pc-1）：`matched` → （没有这条）",
                                                  "「不该买」（f-pc-3）：（没有这条） → `matched`"]
    assert issues == ["- `f-pc-3`「不该买」：1 处，还在买 1 处，这一版变了 1 处"]   # 新标的算变了;删掉的不进这里
    assert "另有 1 组各处都不买了、这一版没变。" in sec                     # f-pc-2
    assert "其余 1 条没变。" in sec and "现在 2 条反馈：朱红 1 条、还没评 0 条、基准 node 对不上 0 条、`unmatched` 1 条。" in sec
    up = _section(report, "④ ")
    assert "共 3 天、1 族。" in up
    assert f"- [AAA {D[100]} 起的一族]({_link(D[103])})：2 天变 5 天" in up


def test_broken_session_reported_and_tags_ignored(env):
    """改版途中会话段写坏了:这一版变了什么开头说会话段读不到、原因标签当作没有(挂了「定义改过」的那条照样算朱红),
    不再误报「定格没写」。"""
    _save(env, _fb("f-pc-1", "AAA", D[10]))
    env.write_mapping(session={"tags": {"f-pc-1": "redefined"}, "conditions": [_consent("f-pc-1")]})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _start(env)
    assert "朱红 0 条" in _report(env)
    env.write_mapping(session={"tags": {"f-pc-1": "redefined", "f-pc-2": "bogus"}, "conditions": [_consent("f-pc-1")]})

    report = _report(env)
    assert "- 会话段读不到（原因：session.tags has unknown tags: bogus），原因标签没读到，朱红按没有标签算" in report
    assert "注意" not in report
    assert "朱红 1 条" in report


# ───────────────────────── 按族折叠、上限、链接 ─────────────────────────

def test_folds_limit_order_and_links(env):
    """③ 范围外砍掉的 10 族、④ 新长出来的 5 族,合起来只细看 12 族(按变化天数从大到小),其余给个数;
    砍在反馈范围里的天数不进③、只在那一族后面带一句;链接落在 compare 那天,pattern 名照查询串编码。"""
    pattern = "阶跃 v2"
    old = {D[i * 40]: D[i * 40 + 5: i * 40 + 25 - i] for i in range(10)}          # 第 i 族 20 - i 天
    grown = {D[420 + j * 10]: D[421 + j * 10: 422 + j * 10 + j] for j in range(5)}  # 第 j 族 j + 1 天
    keep = {D[300]: [D[301]]}
    _save(env, _sample("s-pc-1", "AAA", D[301], pattern=pattern),
          _fb("f-pc-2", "AAA", D[5], D[8], target="range", pattern=pattern))       # 盖住第 0 族头 4 天
    env.write_mapping(pattern=pattern)
    env.app.buys = {"AAA": _buys({**old, **keep})}
    _start(env, pattern)
    env.app.buys = {"AAA": _buys({**keep, **grown})}

    report = _report(env, pattern)
    assert "共 4 天。" in _section(report, "② ")

    cut = _section(report, "③ ")
    assert "共 151 天、10 族。" in cut     # 范围外:155 - 4
    rows = [l for l in cut.splitlines() if l.startswith("- [")]
    want = [(1, 19), (2, 18), (3, 17), (0, 16), (4, 16), (5, 15), (6, 14), (7, 13), (8, 12), (9, 11)]
    assert [l.split("](")[0] for l in rows] == [f"- [AAA {D[i * 40]} 起的一族" for i, _ in want]
    assert rows[3].endswith("20 天剩 0 天，另有 4 天砍在反馈范围里")
    assert rows[0].endswith("19 天剩 0 天")
    assert "另有" not in "\n".join(rows[:3])

    up = _section(report, "④ ")
    assert "共 15 天、5 族。" in up
    rows = [l for l in up.splitlines() if l.startswith("- [")]
    assert [l.split("](")[0] for l in rows] == [f"- [AAA {D[420 + j * 10]} 起的一族" for j in (4, 3)]
    assert rows[0].endswith("新长出的一族，5 天")
    assert "- 另有 3 族（共 6 天）没列出。" in up

    link = cut.split("](")[4].split(")")[0]          # 第 0 族:链接落在第一个范围外砍掉的日子
    parts = urlsplit(link)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == "http://localhost:5171/"
    assert parse_qs(parts.fragment) == {"symbol": ["AAA"], "date": [D[9]], "pattern": [pattern], "mode": ["compare"]}
    assert link.split("#")[1] == f"symbol=AAA&date={D[9]}&pattern=%E9%98%B6%E8%B7%83%20v2&mode=compare"

    other = _report(env, pattern, link_base="http://example.test:9000/")
    assert f"(http://example.test:9000/#symbol=AAA&date={D[9]}&" in other


# ───────────────────────── 样本结论的翻转 ─────────────────────────

def test_flips_split_by_cause_new_samples_and_named(env):
    """翻转只数两边都有结论的:app 改的(正样本买点没了、负样本上新长了买点 → 变坏;正样本附近新长了买点 → 变好)、
    标注改的(正样本改判成负样本)。新放、挪进的没有旧结论,不算翻转,另起一行计数。点名经用户改动的正样本里
    样本日落在买点日上的,注明旧版 / 新版 / 两版。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]),                 # 旧 ✓,app 砍掉买点 → ✗(app)
          _sample("s-pc-2", "AAA", D[50]),                      # 旧 ✓,改判成负样本 → ✗(标注)
          _sample("s-pc-3", "AAA", D[80], judgment="neg"),      # 旧 ✓,app 在这天新长买点 → ✗(app)
          _sample("s-pc-4", "AAA", D[120]),                     # 旧 ✗,app 在后一天新长买点 → ✓(app)
          _sample("s-pc-8", "AAA", D[400], pattern="q"))        # 别的 pattern 的,下一批挪进来
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": ["s-pc-1", "s-pc-2", "s-pc-3", "s-pc-4"]}})
    _save(env, _edit_sample(env, "s-pc-2", judgment="neg"),
          _sample("s-pc-5", "AAA", D[200]),                     # 新放,落在新版买点日上 → ✓
          _sample("s-pc-6", "AAA", D[11]),                      # 新放,落在旧版买点日上(新版砍了)→ ✗
          _sample("s-pc-7", "AAA", D[50]),                      # 新放,两版都在这天买 → ✓
          _edit_sample(env, "s-pc-8", pattern="p"))             # 挪进,附近没有买点 → ✗
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11]], D[49]: [D[50]]})}
    _start(env)
    env.app.buys = {"AAA": _buys({D[49]: [D[50]], D[79]: [D[80]], D[119]: [D[121]], D[199]: [D[200]]})}

    sec = _section(_report(env), "⑤ ")
    assert "翻了 4 张：app 改的 3、你改标注的 1。" in sec
    app_part, rest = sec.split("你改标注造成的：")
    you_part, rest = rest.split("新放 / 挪进 4 张：✓ 2、✗ 2（没有旧结论，不算翻转）。")
    fresh, named = rest.split("样本日正好是 app 买点日的")
    worse, better = app_part.split("变坏（✓ → ✗）：")[1].split("变好（✗ → ✓）：")
    assert "（s-pc-1）：✓ → ✗（`matched` → `unmatched`）" in worse
    assert "负样本（s-pc-3）：✓ → ✗（`unmatched` → `matched`）" in worse
    assert "（s-pc-4）：✗ → ✓（`unmatched` → `matched`）" in better
    assert [l for l in you_part.splitlines() if l.startswith("- ")] == [
        f"- [AAA {D[50]}]({_link(D[50])}) 负样本（s-pc-2）（改判：正样本 → 负样本）：✓ → ✗（`matched` → `matched`）"]
    fresh_rows = [l for l in fresh.splitlines() if l.startswith("- ")]
    assert [r.split(") ", 1)[1] for r in fresh_rows] == [
        "正样本（s-pc-6）（新放）：✗（`unmatched`）", "正样本（s-pc-7）（新放）：✓（`matched`）",
        "正样本（s-pc-5）（新放）：✓（`matched`）", "正样本（s-pc-8）（挪进这个 pattern）：✗（`unmatched`）"]
    named_rows = [l.split(") ", 1)[1] for l in named.splitlines() if l.startswith("- ")]
    assert named_rows == ["正样本（s-pc-6）（新放）：落在旧版的买点日上", "正样本（s-pc-7）（新放）：落在两版的买点日上",
                          "正样本（s-pc-5）（新放）：落在新版的买点日上"]


def test_removed_and_moved_positive_samples_listed_separately(env):
    """删掉、挪走的正样本单列(不进翻转),点名旧版 app 原来就认不出的;删掉的负样本只给个数。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]),                 # 旧 ✓,删掉
          _sample("s-pc-2", "AAA", D[30]),                      # 旧 ✗(认不出),挪到别的 pattern
          _sample("s-pc-3", "AAA", D[40], judgment="neg"),      # 负样本,删掉
          _sample("s-pc-4", "AAA", D[60]))                      # 挪回 unsorted
    env.write_mapping(session={"snapshot": {"seen": {"pc": 1}, "samples": []}})
    _save(env, _edit_sample(env, "s-pc-1", delete=True), _edit_sample(env, "s-pc-2", pattern="q"),
          _edit_sample(env, "s-pc-3", delete=True), _edit_sample(env, "s-pc-4", pattern=None))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[59]: [D[60]]})}
    _start(env)

    report = _report(env)
    assert "**无变化**" not in report
    assert "没有翻转。" in _section(report, "⑤ ")
    sec = _section(report, "⑥ ")
    rows = [l for l in sec.splitlines() if l.startswith("- [")]
    assert len(rows) == 3
    assert "（s-pc-1）：删掉了；旧版 ✓" in rows[0]
    assert "（s-pc-2）：挪到 q；**旧版 app 原来就认不出**（`unmatched`）" in rows[1]
    assert "（s-pc-4）：挪回 unsorted；旧版 ✓" in rows[2]
    assert "另有删掉、挪走的负样本 1 张。" in sec


# ───────────────────────── as_of 缺口 ─────────────────────────

def _write_raw(adir, seq: int, ops: list[dict]) -> None:
    """绕过保存直接写一个 pc 的批次文件(模拟同步来的、序号有缺口的文件)。"""
    ts = f"20261103T10{seq:02d}00.000Z"
    doc = {"schema": store.SCHEMA, "data_fingerprint": None,
           "ops": [{"ts": ts, "machine": "pc", **op} for op in ops]}
    (adir / f"pc-{ts}-{seq}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_as_of_gap_late_batch_reported_next_round(env, capsys):
    """pc 的 3 号还没到、4 号先到:这一轮定格停在 2 号,4 号里新放的样本这一轮不报(那只股票也不跑);
    3 号到了以后下一轮定格到 4 号,新放的样本这时报出来。"""
    _write_raw(env.adir, 1, [_sample("s-pc-1", "AAA", D[10])])
    _write_raw(env.adir, 2, [_fb("f-pc-2", "AAA", D[10])])
    _write_raw(env.adir, 4, [_sample("s-pc-4", "BBB", D[20])])
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]}), "BBB": _buys({D[19]: [D[20]]})}

    rnd = _start(env, name="r1.json")
    assert rnd["snapshot"] == {**rnd["snapshot"], "seen": {"pc": 2}, "samples": ["s-pc-1"]}
    assert {c[0] for c in env.app.calls} == {"AAA"}
    report = _report(env, name="r1.json")
    assert "**无变化**" in report and "s-pc-4" not in report

    env.write_mapping(session=_printed_session(capsys.readouterr().out))
    _write_raw(env.adir, 3, [_fb("f-pc-3", "AAA", D[40])])
    with pytest.raises(ValueError, match="还有没走完的一轮.*r1.json"):      # 上一轮没交还:换个文件名也不让定格
        _start(env, name="r2.json")
    assert not env.round("r2.json").exists()
    _finish(env, "r1.json")
    rnd = _start(env, name="r2.json")
    assert rnd["prev"]["seen"] == {"pc": 2} and rnd["snapshot"]["seen"] == {"pc": 4}
    sec = _section(_report(env, name="r2.json"), "⑤ ")
    assert "没有翻转。" in sec and "新放 / 挪进 1 张：✓ 1、✗ 0" in sec
    assert "（s-pc-4）（新放）：✓（`matched`）" in sec


# ───────────────────────── 两种形状的反馈、还没有 app、这一轮的输入摘要 ─────────────────────────

def test_report_and_digest_take_feedback_with_and_without_answer(env):
    """标注里带 answer 的各种写法(neg + 理由、off_pattern 只点 node、off_pattern + dag)和不带 answer 的混在一起,
    还共享同一个 issue:这一版变了什么与摘要照常出,输出里没有 answer、dag 的任何痕迹。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[10], answer="neg"),
          _fb("f-pc-2", "AAA", D[40], answer="off_pattern", note=None, nodes=["bo"]),          # 只点 node、没写理由
          _fb("f-pc-3", "AAA", D[70], answer="off_pattern", note="整体不像", dag=True, issue="i-pc-1"),
          _fb("f-pc-4", "BBB", D[10], note="整体不像", issue="i-pc-1"),                        # 不带 answer,同一个 issue
          _fb("f-pc-5", "BBB", D[40], nodes=["bo"]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[38]: [D[40]], D[68]: [D[70]]}),
                    "BBB": _buys({D[9]: [D[10]], D[38]: [D[40]]})}
    _start(env)
    digest = _digest(env)
    env.app.buys = {"AAA": _buys({}), "BBB": _buys({})}
    report = _report(env)

    for text in (report, digest):
        assert "off_pattern" not in text and "`neg`" not in text and "dag" not in text and "answer" not in text
    rows, issues, _ = _fb_parts(_section(report, "① "))
    assert len(rows) == 5
    assert "（落在 bo）（f-pc-2）：`matched` → `unmatched`" in "\n".join(rows)             # 没写理由就没有「」
    assert "「整体不像」（f-pc-3，issue i-pc-1）：`matched` → `unmatched`" in "\n".join(rows)
    assert "- `i-pc-1`「整体不像」：2 处，还在买 0 处，这一版变了 2 处" in issues
    sec = _section(digest, "issue")
    assert "共 4 个 issue、5 处；还在买 5 处、还没评 0 处、基准 node 对不上 0 处。" in sec
    assert "### `i-pc-1`（2 处，还在买 2 处）" in sec and "### `f-pc-2`（1 处，还在买 1 处）" in sec
    assert "- 落在：bo" in sec and "- 落在：没点 node" in sec and "  > （没写）" in sec


def test_start_round_refuses_when_it_cannot_tell_there_is_no_app(env, tmp_path, monkeypatch):
    """分不清这个 pattern 有没有 app 时不定格、不留 round 文件:已注册 app 的 mapping 读不出 pattern;
    没注册上的 app 在磁盘上的 mapping 写的正是这个 pattern,或读不出。别的 pattern 的、读得出的不拦。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    mfile = tmp_path / "mappings" / "bo_only.yaml"

    mfile.write_text("pattern: [p\n", encoding="utf-8")                    # YAML 写坏
    with pytest.raises(ValueError, match="读不出 pattern"):
        _start(env)
    mfile.write_text("features: {w-pc-1: bo}\n", encoding="utf-8")         # pattern 行丢了
    with pytest.raises(ValueError, match="读不出 pattern"):
        _start(env)
    assert not env.round().exists()
    mfile.unlink()

    broken = tmp_path / "broken.yaml"
    monkeypatch.setattr(revision, "_unregistered_mapping_files", lambda registry: [("broken_app", broken)])
    broken.write_text("pattern: p\nfeatures: {}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="broken_app.*没注册上.*写的正是"):
        _start(env, no_app=True)
    broken.write_text("pattern: [p\n", encoding="utf-8")
    with pytest.raises(ValueError, match="broken_app.*没注册上.*读不出"):
        _start(env, no_app=True)
    assert not env.round().exists()

    broken.write_text("pattern: other\nfeatures: {}\n", encoding="utf-8")   # 写的是别的 pattern:兜底不拦
    with pytest.raises(ValueError, match="不一定是还没有 app.*no_app=True"):    # 但没有 app 必须显式确认
        _start(env)
    with pytest.raises(ValueError, match="名字敲错了"):                          # 标注里没有这个名字的任何东西
        _start(env, pattern="typo", no_app=True)
    assert not env.round().exists()
    assert _start(env, no_app=True)["app_id"] is None

    _finish(env)
    env.write_mapping()                                                         # 有 app 的 pattern 传 no_app:拒绝
    with pytest.raises(ValueError, match="已有 app bo_only"):
        _start(env, name="again.json", no_app=True)


def test_start_round_without_app_freezes_then_first_report(env, capsys):
    """这个 pattern 还没有 app(没有哪个 mapping 写它):照常定格、不跑买点,提示建好 app 后再写快照;
    round_digest 照出定义与样本、结论写「没比」;version_diff.first_version 在还没有 app 时报错,建好 app 和 mapping
    之后出第一版:没有旧版可比,用现在的 app 逐张给样本的结论(相反的排前、带链接),定格之后新放的样本不算。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]), _sample("s-pc-2", "ZZZ", D[30], pattern="q"),
          _sample("s-pc-3", "AAA", D[100]), _sample("s-pc-4", "AAA", D[40], judgment="neg"),
          _sample("s-pc-5", "NOPE", D[30]),
          {"kind": "pattern", "id": "p", "base": None, "value": {"name": "p", "definition": "横盘后放量突破"}})
    with pytest.raises(ValueError, match="no_app=True"):                       # 没有 app 必须显式确认
        _start(env)
    rnd = _start(env, no_app=True)
    assert (rnd["app_id"], rnd["app_ver"], rnd["prev"], rnd["buys"], rnd["unavailable"]) == (None, None, None, {}, {})
    assert rnd["snapshot"]["seen"] == {"pc": 1}
    assert rnd["snapshot"]["samples"] == ["s-pc-1", "s-pc-3", "s-pc-4", "s-pc-5"]
    assert env.app.calls == []
    out = capsys.readouterr().out
    assert "还没有 app" in out and _printed_session(out) == {"snapshot": rnd["snapshot"]}
    with pytest.raises(FileExistsError):
        _start(env)

    with pytest.raises(ValueError, match="没有 app 可跑"):
        _report(env)
    digest = _digest(env)
    assert "- app：定格时还没有 app" in digest and "- 上一轮：没有（第一轮）" in digest
    assert "> 横盘后放量突破" in _section(digest, "定义")
    assert "还没有 app，也没有 mapping。" in _section(digest, "mapping")
    assert "没有上一轮的定格（第一轮），不比。" in _section(digest, "上一轮以来的变化")
    sec = _section(digest, "样本")
    assert "共 4 张：一致 0、相反 0、没比 4（还没有 app）。" in sec
    assert f"- 没比 [AAA {D[10]}]({_link(D[10])}) 正样本（s-pc-1）" in sec and "s-pc-2" not in digest
    assert "还没有 app，全部没比。" in _section(digest, "没比的")

    env.write_mapping(session=_printed_session(out))                 # 建好 app 和 mapping,写上开头的快照
    _save(env, _sample("s-pc-6", "AAA", D[200]))                     # 定格之后新放的:归下一轮
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[38]: [D[40]]})}
    report = _report(env)
    assert report.startswith("# p 这一版变了什么（第一版）") and "没有上一版可比" in report and "注意" not in report
    assert "- 读不到行情、没比的股票：NOPE" in report and "共 2 只股票" in report
    sec = _section(report, "样本结论")
    assert "样本 4 张：一致（✓）1、相反（✗）2、没比 1。" in sec
    assert sec.index("和 app 相反的：") < sec.index("没比的：") < sec.index("一致的：")
    assert f"- [AAA {D[40]}]({_link(D[40])}) 负样本（s-pc-4）：✗（`matched`）" in sec
    assert f"- [AAA {D[100]}]({_link(D[100])}) 正样本（s-pc-3）：✗（`unmatched`）" in sec
    assert f"- [NOPE {D[30]}]({_link(D[30], 'NOPE')}) 正样本（s-pc-5）：读不到行情" in sec
    assert f"- [AAA {D[10]}]({_link(D[10])}) 正样本（s-pc-1）：✓（`matched`）" in sec
    assert "s-pc-6" not in report and "① " not in report


def test_start_round_refuses_pattern_mapped_by_several_apps(env):
    """两个 app 的 mapping 写了同一个 pattern:分不清是哪个 app,定格、摘要、这一版变了什么都报错(不当成「还没有 app」)。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.registry.ids = lambda: ["bo_only", "bo_only_copy"]
    env.registry.get = lambda a: bo_only
    with pytest.raises(ValueError, match="被几个 app 的 mapping 写了"):
        _start(env)
    assert not env.round().exists()


def test_round_digest_reads_everything_for_the_round(env, capsys):
    """摘要的各节:定义(pattern 定义、对到 node 与没对到的特征)、mapping notes、账本、上一轮以来的变化、issue
    (分组、次序、各处的状态与标签、范围里在买的日子、范围里的正样本、相对上一轮)、样本(相反的排前、带成员框)、
    读不到行情的股票。状态用定格时存下的买点:之后改 app、再改标注,摘要都不变。"""
    op = lambda kind, oid, value: {"kind": kind, "id": oid, "base": None, "value": value}   # noqa: E731
    _save(env,
          op("pattern", "p", {"name": "p", "definition": "横盘后放量突破\n不追高"}),
          op("feature", "w-pc-1", {"id": "w-pc-1", "name": "突破", "definition": "收盘站上平台上沿"}),
          op("feature", "w-pc-2", {"id": "w-pc-2", "name": "放量"}),
          op("feature", "w-pc-3", {"id": "w-pc-3", "name": "没用到的词"}),
          op("box", "b-pc-4", {"id": "b-pc-4", "symbol": "AAA", "feature": "w-pc-1", "start": D[5], "end": D[10],
                               "attrs": {"w-pc-2": True}, "note": "这根很标准"}),
          {**_sample("s-pc-5", "AAA", D[10]), "value": {**_sample("s-pc-5", "AAA", D[10])["value"],
                                                        "members": ["b-pc-4"]}},
          _sample("s-pc-6", "AAA", D[100]),                                              # 正样本没买到:相反
          _sample("s-pc-7", "NOPE", D[30]),                                              # 读不到行情:没比
          _fb("f-pc-8", "AAA", D[40], note="前一天长阴"))
    env.write_mapping(notes={"bo": "放量突破那一根"})
    env.app.buys = {"AAA": _buys({D[9]: [D[10], D[11]], D[38]: [D[40]]})}
    _start(env, name="r1.json")
    env.write_mapping(notes={"bo": "放量突破那一根"},
                      session={**_printed_session(capsys.readouterr().out),
                               "conditions": [{"where": "bo.no_long_black", "from": ["f-pc-8"], "state": "unmeasured"}],
                               "tags": {"f-pc-8": "for_tuning"}})

    _save(env,
          {**_fb("f-pc-8", "AAA", D[40], note="前一天放量长阴"), "base": _rev(env, "feedback", "f-pc-8")},
          _fb("f-pc-9", "AAA", D[9], D[12], target="family", family_start=D[9], note="追高了", nodes=["bo"],
              issue="i-pc-1", reference=_ref(D[9])),
          _fb("f-pc-10", "BBB", D[20], D[22], target="range", note="追高了", nodes=["bo"], issue="i-pc-1"),
          _edit_sample(env, "s-pc-6", judgment="neg"))
    env.app.buys["BBB"] = _buys({})
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    digest = _digest(env, name="r2.json")

    assert "- app：`bo_only`" in digest and "- 上一轮：有定格" in digest
    assert "- 读不到行情、没比的股票：NOPE" in digest and "- 注意：bo_only 的 mapping.yaml 里的定格不是这一轮开头那份" in digest
    sec = _section(digest, "定义")
    assert "> 横盘后放量突破\n> 不追高" in sec
    assert "对到 node 的特征：\n- `w-pc-1` 突破 → node `bo`（用在：mapping、框 1 个、pattern 定义 1 处）\n  > 收盘站上平台上沿" in sec
    assert ("还没对到 node 的特征：\n- `w-pc-2` 放量（用在：框 1 个、pattern 定义 1 处、feedback 原话 1 处）\n  > （没写）"
            in sec and "w-pc-3" not in digest)
    assert "- notes：\n  - `bo`：放量突破那一根" in _section(digest, "mapping")
    sec = _section(digest, "账本")
    assert "- `bo.no_long_black` ← f-pc-8：（没写）" in sec and "- f-pc-8 `for_tuning`" in sec   # 只出现在的值:旧账本的自由文字不算
    assert "- sample `s-pc-6`（AAA " + D[100] + "）：`judgment`" in _section(digest, "上一轮以来的变化")

    sec = _section(digest, "issue")
    assert "共 2 个 issue、3 处；还在买 2 处、还没评 0 处、基准 node 对不上 0 处。" in sec
    assert sec.index("### `f-pc-8`") < sec.index("### `i-pc-1`")       # 同是还在买的,按名字
    assert "### `i-pc-1`（2 处，还在买 1 处）\n- 落在：bo\n- note：\n  > 追高了\n- 账本：还没有条件" in sec
    assert (f"  - [AAA {D[9]}～{D[12]}]({_link(D[9])}) `family`（起点 {D[9]}，写反馈时存下的基准 bo：{D[9]}（那天页面上的段，不是这一版的切法），"
            f"改之前那一版同一次形状的 bo：{D[9]}） `matched`；"
            f"范围里在买 2 天：{D[10]}、{D[11]}；"
            f"范围里你的正样本：{D[10]}（s-pc-5）（f-pc-9，上一轮之后新标的）") in sec
    assert (f"  - [BBB {D[20]}～{D[22]}]({_link(D[20], 'BBB')}) `range` `unmatched`；范围里在买 0 天"
            "（f-pc-10，上一轮之后新标的）") in sec
    assert "- note：\n  > 前一天放量长阴\n- 账本：`bo.no_long_black`（没写）" in sec
    assert (f"  - [AAA {D[40]}]({_link(D[40])}) `point` `matched`，标签 `for_tuning`；范围里在买 1 天：{D[40]}"
            "（f-pc-8，内容改过）") in sec

    sec = _section(digest, "样本")
    assert "共 3 张：一致 2、相反 0、没比 1。" in sec          # s-pc-6 改判成负样本后和 app 一致
    rows = [l for l in sec.splitlines() if l.startswith("- ")]
    assert [r.split("（")[-1] for r in rows] == ["s-pc-7）", "s-pc-5）", "s-pc-6）"]   # 没比的排在一致的前面
    assert f"- 一致 [AAA {D[10]}]({_link(D[10])}) 正样本，`matched`（s-pc-5）" in sec
    assert f"  - 框 `b-pc-4` 突破 {D[5]}～{D[10]}；属性：放量 是；note：这根很标准" in sec
    assert "  - （没收框）" in sec
    assert "- NOPE：" in _section(digest, "没比的")

    env.app.buys = {"AAA": _buys({}), "BBB": _buys({})}                                # 改 app、再改标注
    _save(env, _sample("s-pc-11", "AAA", D[200]))
    assert _digest(env, name="r2.json") == digest


def _new_shape_round(env):
    """带新写法的一轮(原子反馈 spec 第 12 节「摘要多出的」):
    - GOV 一个 hit(基准 event D[10]),买 D[20]、D[22];绑 step D[10]～D[14]、plat D[15]～D[25]、bo D[10];另有一次
      step D[40]～D[42] 不在 hit 里;
    - f-pc-1(GOV D[18]～D[22]):第 1 行【持续阴跌】，坐实派发,挂 step、现象时段 D[16]～D[24];第 2 行写着
      「D[10]→D[16] 阶跃上涨耗时较久」,挂 step,共享标识 i-pc-9;f-pc-2(BBB)共享这一行;
    - 切法记录:c-pc-3 GOV step 终点拨到 D[16];c-pc-4 GOV plat 起点拨到 D[17](同一次形状,和 step 相接);
      c-pc-5 CCC step 否认(不挂反馈、不挂样本,CCC 没有样本也没有反馈);
    - 正样本 s-pc-6 GOV D[20](落进现象时段和 plat 你的段);正样本 s-pc-7 GOV D[5] 的 note 写了原子【持续阴跌】;
    - 账本有一行 step.cut。"""
    step = ("step", [(D[10], D[14])], {"ref": [D[10], D[10]], "seen_from": "hit"})
    shared = f"{D[10]}→{D[16]} 阶跃上涨耗时较久"
    s7 = {"kind": "sample", "id": "s-pc-7", "base": None,
          "value": {"id": "s-pc-7", "symbol": "GOV", "date": D[5], "pattern": "p", "judgment": "pos", "members": [],
                    "note": "持续阴跌", "lines": [_line({"atom": "持续阴跌"})]}}
    _save(env,
          _lines_fb("f-pc-1", "GOV", D[18], D[22], [_line({"atom": "持续阴跌"}, "，坐实派发", nodes=[step],
                                                          stretch={"start": D[16], "end": D[24]}),
                                                    _line(shared, nodes=[step], issue="i-pc-9")],
                    reference=_ref(D[10])),
          _lines_fb("f-pc-2", "BBB", D[31], D[31], [_line(shared, issue="i-pc-9")], target="point"),
          _cut("c-pc-3", "GOV", [(D[10], D[14])], end=D[16], ref=[D[10], D[10]]),
          _cut("c-pc-4", "GOV", [(D[15], D[25])], node="plat", start=D[17], ref=[D[10], D[10]]),
          _cut("c-pc-5", "CCC", [(D[50], D[53])], deny=True),
          _sample("s-pc-6", "GOV", D[20]), s7)
    env.write_mapping(session={"conditions": [{"where": "step.cut", "from": ["f-pc-1"],
                                               "state": "from_choice 2026-11-19 切法题：用户定为改切法；涉及 GOV"}]})
    env.app.buys = {
        "GOV": _with_nodes(_buys({D[10]: [D[20], D[22]]}),
                           [{"step": [[D[10], D[14]]], "plat": [[D[15], D[25]]], "bo": [[D[10], D[10]]]}],
                           {"step": [[D[40], D[42]]]}),
        "BBB": _with_nodes(_buys({D[30]: [D[31]]}), [{"step": [[D[30], D[30]]], "bo": [[D[30], D[30]]]}]),
        "CCC": _with_nodes(_buys({}), [], {"step": [[D[50], D[55]]]})}
    _start(env)
    return _digest(env)


def test_round_digest_lists_line_heads_cuts_feature_groups_and_candidates(env):
    """摘要多出的各节(spec 第 12 节「摘要（每轮读齐输入）多出的」;都用 round 文件里改之前那一版的事件,不重跑 app):
    逐行的行首(引用与引用之外的字,引用标第几处;挂的 node 对着的切法记录、现象时段、共享标识)、原话日期与行首的逐头对照、
    现象时段逐买点日的落点(截到当天、按你的切法再算一遍)、切法记录一节(含不挂反馈也不挂样本的,写下时的段、
    挂着它的行、改之前那一版的状态、账本里这个 node 的切法行)、每次形状的切法汇总与两两之间的关系、正样本冲突候选;
    按特征分组里没有特征记录的主动引用按字成组(反馈与正样本两处),各处标第几行第几处;按行成组的行:没有引用的共享行
    按共享标识成组,只有没接上的主动引用的行也按行成组。"""
    digest = _new_shape_round(env)
    lines_sec = _section(digest, "逐行的行首")
    assert "### f-pc-1（[GOV" in lines_sec and "### s-pc-7（[GOV" in lines_sec and "### f-pc-2（[BBB" in lines_sec
    assert "- 第 1 行：「持续阴跌，坐实派发」" in lines_sec
    assert "  - 引用：1「持续阴跌」（主动引用，没接上特征）；引用之外的字：「，坐实派发」" in lines_sec
    assert (f"`step` 见到的段 {D[10]}～{D[14]}（来自这一处的 hit，属于基准 event 起止 {D[10]}，取于 app 版本 0123456789abcdef）"
            f" → 切法记录 c-pc-3：你的段 {D[10]}～{D[16]}：起点没动；终点拨到 {D[16]}（见到的段这一头：{D[14]}）") in lines_sec
    assert f"  - 现象时段：{D[16]}～{D[24]}" in lines_sec and "  - 共享标识 `i-pc-9`" in lines_sec
    assert (f"「{D[10]}→{D[16]}」= {D[10]}～{D[16]}：对 `step` 你的段 {D[10]}～{D[16]}：起点差 0 根、终点差 0 根"
            "（原话减行首，原话晚为正），盖住行首这一段 7/7 根") in lines_sec
    assert (f"    - 买点日 {D[20]}：截到当天 {D[16]}～{D[20]}，之后 4 根当天看不到；落在 `plat` 5 根（{D[16]}～{D[20]}）；"
            "这一次各段之外 0 根") in lines_sec
    assert (f"      - 按你的切法：截到当天 {D[16]}～{D[20]}，之后 4 根当天看不到；落在 `step` 1 根（{D[16]}） + "
            f"`plat` 4 根（{D[17]}～{D[20]}）；这一次各段之外 0 根") in lines_sec
    assert f"    - 买点日 {D[22]}：截到当天 {D[16]}～{D[22]}，之后 2 根当天看不到" in lines_sec

    cuts_sec = _section(digest, "切法记录")
    assert cuts_sec.index("### CCC") < cuts_sec.index("### GOV")
    assert "  - 来源与挂着它的行（记录里不存它从哪起，只能按挂着它的行推）：从这几行的行首拨的：f-pc-1 第 1 行、f-pc-1 第 2 行" in cuts_sec
    assert ("- `step` c-pc-5：否认（这里根本不该有）：见到的段 " + f"{D[50]}～{D[53]}") in cuts_sec
    assert ("  - 来源与挂着它的行（记录里不存它从哪起，只能按挂着它的行推）：不挂反馈、不挂样本：从副图 band 上起的，"
            "或挂它的反馈已删") in cuts_sec
    assert (f"  - 改之前那一版：`off`；按存下的基准 event 起止认出同一次形状（1 个 hit）；终点：你 {D[16]}，app {D[14]}"
            "（差 -2 根，1 个 hit）；和你那段共用 K 线的事件组 1 组") in cuts_sec
    assert (f"  - 改之前那一版：`merged`；认不出同一次形状（0 个 hit）；这一版和否认那段共用 K 线的事件：{D[50]}～{D[55]}，"
            "有越出那段的") in cuts_sec
    assert "  - 账本里 `step.cut` 的切法条件：「没写」（全文见「账本」一节）" in cuts_sec   # 切法题的作答是他的话,不进条件
    assert "  - 账本里 `plat.cut` 的切法条件：没有" in cuts_sec
    assert (f"- GOV 基准 event 起止 {D[10]} 那次形状：c-pc-4 `plat` 切法 {D[17]}～{D[25]}、c-pc-3 `step` 切法 {D[10]}～{D[16]}"
            in cuts_sec)
    assert "  - `step` 与 `plat`：相接（后一段起点是前一段终点的下一根）；起点差 7 根、终点差 9 根" in cuts_sec

    groups = _section(digest, "按特征分组")
    assert ("#### 「持续阴跌」：还没有特征记录，或叫过这个名字的特征已删；2 处（feedback 原话 1 处、positive sample 原话 1 处）；"
            "feedback 1 条，还在买 1 条") in groups
    assert (f"f-pc-1 第 1 行第 1 处「持续阴跌」：「持续阴跌，坐实派发」；行首：`step`（你的段 {D[10]}～{D[16]}）、"
            f"现象时段 {D[16]}～{D[24]}；`matched`") in groups
    assert (f"- positive sample 原话 [GOV {D[5]}]({_link(D[5], 'GOV')}) s-pc-7 第 1 行第 1 处"
            "「持续阴跌」：「持续阴跌」") in groups
    by_line = groups[groups.index("### 按行成组的行"):]
    assert "#### `i-pc-9`（2 处，还在买 2 处）" in by_line and "f-pc-2 第 1 行：" in by_line
    assert "#### `f-pc-1/1`（1 处，还在买 1 处）" in by_line          # 只有没接上的主动引用:按行成组

    pos = _section(digest, "正样本冲突候选")
    assert f"s-pc-6 落进 c-pc-4 `plat` 你的段 {D[17]}～{D[25]}" in pos
    assert f"s-pc-6 落进 f-pc-1 第 1 行的现象时段 {D[16]}～{D[24]}" in pos
    assert "s-pc-7" not in pos


def test_round_digest_line_heads_list_both_the_dialed_cut_and_the_add(env):
    """一块同时对着一份拨过的和一份补认(补认按形状认,ref 同块的)时,「逐行的行首」两份都列;补认先存也照样拨过的在前。
    带日期的补认不算进「按你的切法」(它说的是这次形状上还该有另一个,不是这一次 plat 该怎么切;c-pc-9 碰上这个 hit
    里 plat 的事件、又先存,算进去就会顶掉 c-pc-4)。"""
    _save(env, _cut("c-pc-8", "GOV", [], add=True, ref=[D[10], D[10]]),
          _cut("c-pc-9", "GOV", [], node="plat", add=True, start=D[15], end=D[16], ref=[D[10], D[10]]))
    lines_sec = _section(_new_shape_round(env), "逐行的行首")
    assert (f" → 切法记录 c-pc-3：你的段 {D[10]}～{D[16]}：起点没动；终点拨到 {D[16]}（见到的段这一头：{D[14]}）"
            "；切法记录 c-pc-8：补认 （没带日期）") in lines_sec
    assert (f"      - 按你的切法：截到当天 {D[16]}～{D[20]}，之后 4 根当天看不到；落在 `step` 1 根（{D[16]}） + "
            f"`plat` 4 根（{D[17]}～{D[20]}）；这一次各段之外 0 根") in lines_sec


def test_round_digest_reads_which_sample_said_each_add(env):
    """同一只股票上两个 app 什么都没认出的正样本(GOV D[30]、D[33],step 块不带基准 event 起止)各补了一份补认(记下
    各自的样本日):「逐行的行首」每个样本的那一行只列自己那份;「切法记录」一节写出是哪个样本日的正样本补的、挂在
    哪个样本的哪一行。"""
    none_step = ("step", [], {})

    def pos(oid, day):
        return {"kind": "sample", "id": oid, "base": None,
                "value": {"id": oid, "symbol": "GOV", "date": day, "pattern": "p", "judgment": "pos", "members": [],
                          "note": "没买到", "lines": [_line("没买到", nodes=[none_step])]}}

    _save(env, pos("s-pc-11", D[30]), pos("s-pc-12", D[33]),
          _cut("c-pc-13", "GOV", [], add=True, start=D[27], end=D[28], sample_date=D[30]),
          _cut("c-pc-14", "GOV", [], add=True, start=D[31], end=D[32], sample_date=D[33]))
    digest = _new_shape_round(env)
    lines_sec = _section(digest, "逐行的行首")
    first = lines_sec[lines_sec.index("### s-pc-11"):lines_sec.index("### s-pc-12")]
    second = lines_sec[lines_sec.index("### s-pc-12"):]
    second = second[:second.index("\n### ")] if "\n### " in second else second
    assert f"切法记录 c-pc-13：补认 {D[27]}～{D[28]}（样本日 {D[30]} 的正样本说的）" in first and "c-pc-14" not in first
    assert f"切法记录 c-pc-14：补认 {D[31]}～{D[32]}（样本日 {D[33]} 的正样本说的）" in second and "c-pc-13" not in second
    cuts_sec = _section(digest, "切法记录")
    assert f"  - 来源与挂着它的行：样本日 {D[30]} 的正样本上补的（记录里存着）；挂着它的行：s-pc-11 第 1 行" in cuts_sec
    assert f"  - 来源与挂着它的行：样本日 {D[33]} 的正样本上补的（记录里存着）；挂着它的行：s-pc-12 第 1 行" in cuts_sec


def test_round_digest_old_shape_add_without_sample_date_or_ref(env):
    """旧形状的补认(没记样本日、也不带基准 event 起止)哪一行都认不回:「切法记录」一节照列,来源写明认不回,不说成
    从副图 band 上起的。"""
    _save(env, _cut("c-pc-13", "GOV", [], add=True, start=D[27], end=D[28]))
    cuts_sec = _section(_new_shape_round(env), "切法记录")
    assert f"- `step` c-pc-13：补认 {D[27]}～{D[28]}" in cuts_sec
    assert ("  - 来源与挂着它的行（这份补认没记样本日，只能按挂着它的行推）：没有：挂它的那一行已删或不再挂这个 node，"
            "或它连基准 event 起止也没带，哪一行都认不回") in cuts_sec


def test_round_digest_without_new_shapes_has_no_new_sections(env):
    """旧标注(没有 lines、没有切法记录):摘要里不出新的几节,其余各节照旧(新内容只在有新写法时出现)。账本里有
    node.cut 的切法行也不出切法记录一节。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]), _fb("f-pc-2", "AAA", D[12]))
    env.write_mapping(session={"conditions": [{"where": "step.cut", "from": ["f-pc-2"], "state": "unmeasured"}]})
    env.app.buys = {"AAA": _buys({D[9]: [D[12]]})}
    _start(env)
    heads_ = [l for l in _digest(env).splitlines() if l.startswith("## ")]
    assert heads_ == ["## 定义", "## 按特征分组", "## mapping", "## 账本", "## 提到特征名、没引它任何一条的条件",
                      "## 上一轮以来的变化", "## issue", "## 样本", "## 没比的"]


def test_round_digest_cut_check_degrades_without_node_events(env):
    """round 文件里这只股票没存各 node 的事件(这项改动之前定的):切法记录照列,改之前那一版写「核不了」,不报错。"""
    _save(env, _cut("c-pc-1", "AAA", [(D[10], D[12])], end=D[13]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[14]]})}
    _start(env)
    rnd = json.loads(env.round().read_text(encoding="utf-8"))
    for key in ("node_spans", "node_names"):         # 当成旧 round 文件:去掉各 node 的事件
        rnd["buys"]["AAA"].pop(key, None)
    for h in rnd["buys"]["AAA"]["hits"]:
        h.pop("nodes", None)
    env.round().write_text(json.dumps(rnd), encoding="utf-8")
    assert "  - 改之前那一版：核不了：round 文件里这只股票没存各 node 的事件" in _section(_digest(env), "切法记录")


def test_round_digest_reports_feature_definition_changes(env, capsys):
    """上一轮以来的变化:特征定义改了,写出特征名、改前改后全文、改了哪一段第几条(单条原地改字);
    这个特征没有框用到、不在「定义」一节里,也照样报。"""
    op = lambda kind, oid, value, base=None: {"kind": kind, "id": oid, "base": base, "value": value}   # noqa: E731
    old = "在高位卖出离场\n有一种就算：\n1. 几天之内跌回大半"
    _save(env, op("feature", "w-pc-7", {"id": "w-pc-7", "name": "派发", "definition": old}),
          _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _start(env, name="r1.json")
    env.write_mapping(session=_printed_session(capsys.readouterr().out))
    new = old.replace("跌回大半", "跌回一半以上")
    _save(env, op("feature", "w-pc-7", {"id": "w-pc-7", "name": "派发", "definition": new},
                  base=_rev(env, "feature", "w-pc-7")))
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    digest = _digest(env, name="r2.json")

    assert "w-pc-7" not in _section(digest, "定义")
    sec = _section(digest, "上一轮以来的变化")
    assert "- feature `w-pc-7`（派发）：`definition`、`item_reworded`" in sec
    assert ("  - 改前：\n    > 在高位卖出离场\n    > 有一种就算：\n    > 1. 几天之内跌回大半\n"
            "  - 改后：\n    > 在高位卖出离场\n    > 有一种就算：\n    > 1. 几天之内跌回一半以上\n") in sec
    assert "  - `item_reworded` 有一种就算 1：「几天之内跌回大半」 → 「几天之内跌回一半以上」" in sec


def test_round_digest_reports_rename_new_features_exit_and_switch(env, capsys):
    """上一轮以来的变化(feature-unification spec D29):一次改名(特征记录的名字 + feedback 原话、pattern 定义里的主动
    引用一起换)写成一项:从什么改成什么、这个 pattern 里换了几处;那条 feedback 不逐行报原话改过、pattern 定义不报
    改了,issue 一节也不标内容改过。补建的两条只有名字的特征并成一行;关掉自动匹配、一处退出各写得出。"""
    op = lambda kind, oid, value, base=None: {"kind": kind, "id": oid, "base": base, "value": value}   # noqa: E731

    def pat(atom):
        lines = [{"body": ["横盘", {"atom": atom}, "后突破"]}]
        return {"name": "p", "definition": store.lines_note(lines), "definition_lines": lines}

    _save(env, op("feature", "w-pc-7", {"id": "w-pc-7", "name": "稳定"}), op("pattern", "p", pat("稳定")),
          _lines_fb("f-pc-2", "AAA", D[20], lines=[_line("底部", {"atom": "稳定"}), _line("放量不够")]),
          _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[19]: [D[20]]})}
    _start(env, name="r1.json")
    env.write_mapping(session=_printed_session(capsys.readouterr().out))
    _save(env, op("feature", "w-pc-7", {"id": "w-pc-7", "name": "企稳", "auto_match": False},
                  base=_rev(env, "feature", "w-pc-7")),
          op("pattern", "p", pat("企稳"), base=_rev(env, "pattern", "p")),
          {**_lines_fb("f-pc-2", "AAA", D[20], lines=[_line("底部", {"atom": "企稳"}), _line({"exit": "放量"}, "不够")]),
           "base": _rev(env, "feedback", "f-pc-2")},
          op("feature", "w-pc-8", {"id": "w-pc-8", "name": "放量"}), op("feature", "w-pc-9", {"id": "w-pc-9", "name": "派发"}))
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    digest = _digest(env, name="r2.json")

    sec = _section(digest, "上一轮以来的变化")
    assert "- 新建了 2 个只有名字的特征（没写定义，别的也没改）：`w-pc-8` 放量、`w-pc-9` 派发" in sec
    assert ("- feature `w-pc-7`（企稳）：`name`、`auto_match`\n"
            "  - 改名：「稳定」→「企稳」；这个 pattern 里一起换了 2 处主动引用的字（feedback 原话 1、pattern 定义 1），"
            "这几处不再逐条报原话改过\n"
            "  - 自动匹配：开着 → 关着（没标的字不再算引用它，亲手标的照算）") in sec
    assert (f"- feedback `f-pc-2`（AAA {D[20]}）：逐行的改动见下\n"
            "  - 第 2 行 `exit_added`：退出一处「放量」（原来是自动匹配或普通的字，从此当普通的字）\n") in sec + "\n"
    assert "`text`" not in sec and "pattern `p`" not in sec and "`atom_" not in sec
    assert "内容改过" not in _section(digest, "issue")


def test_round_digest_reports_line_head_and_cut_changes(env, capsys):
    """上一轮以来的变化里的行首、原话与原子、切法记录(changes.py 的新几项)逐项写出:行号、改前改后;切法记录写
    改前改后与认可没有,转成现象时段的删掉那份指回那一行。"""
    step, plat = ("step", [(D[10], D[14])]), ("plat", [(D[15], D[25])])
    _save(env, _lines_fb("f-pc-1", "GOV", D[18], D[22], [_line("持续阴跌，坐实派发", nodes=[step]),
                                                        _line("耗时较久", nodes=[plat])], reference=_ref(D[10])),
          _cut("c-pc-2", "GOV", [(D[10], D[14])], end=D[16]), _cut("c-pc-3", "GOV", [(D[15], D[25])], node="plat",
                                                                   start=D[17]))
    env.write_mapping()
    env.app.buys = {"GOV": _buys({D[10]: [D[20]]})}
    _start(env, name="r1.json")
    env.write_mapping(session=_printed_session(capsys.readouterr().out))
    cur = {f["id"]: f for c in store.read_annotations(env.cfg)["state"]["charts"] for f in c.get("feedback", ())}["f-pc-1"]
    lines = [_line({"atom": "持续阴跌"}, "，坐实派发", nodes=[step]),
             _line("耗时较久", nodes=[plat], stretch={"start": D[17], "end": D[25]})]
    fb = _lines_fb("f-pc-1", "GOV", D[18], D[22], lines, reference=_ref(D[10]))
    fb["base"] = _rev(env, "feedback", "f-pc-1")
    assert cur["note"] == fb["value"]["note"]
    c2 = _cut("c-pc-2", "GOV", [(D[10], D[14])], end=D[14])          # 终点改成认可
    c2["base"] = _rev(env, "annotated_cut", "c-pc-2")
    _save(env, fb, c2, {"kind": "annotated_cut", "id": "c-pc-3", "base": _rev(env, "annotated_cut", "c-pc-3"),
                        "value": None})
    _finish(env, "r1.json")
    _start(env, name="r2.json")
    sec = _section(_digest(env, name="r2.json"), "上一轮以来的变化")
    assert "- feedback `f-pc-1`（GOV " in sec and "：逐行的改动见下" in sec
    assert "  - 第 1 行 `atom_added`：「持续阴跌」" in sec
    assert f"  - 第 2 行 `to_stretch`（`plat`）：切法记录 c-pc-3 的段转成了这一行的现象时段 {D[17]}～{D[25]}" in sec
    assert "- annotated_cut `c-pc-2`（GOV `step`）：`end`" in sec
    assert f"  - `end`：{D[16]} → {D[14]}（认可：等于见到的段这一头）" in sec
    assert "- annotated_cut `c-pc-3`（GOV `plat`）：`removed`" in sec
    assert "  - 切法，`plat`（转成了 f-pc-1/2 的现象时段）" in sec


def test_round_digest_puts_samples_against_the_app_first(env):
    """和 app 相反的样本(正样本没买到、负样本买了)排在最前并加粗;三个张数对得上。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]), _sample("s-pc-2", "AAA", D[100]),
          _sample("s-pc-3", "AAA", D[40], judgment="neg"))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[38]: [D[40]]})}
    _start(env)
    sec = _section(_digest(env), "样本")
    assert "共 3 张：一致 1、相反 2、没比 0。" in sec
    rows = [l for l in sec.splitlines() if l.startswith("- ")]
    assert rows[0].startswith(f"- **相反** [AAA {D[40]}]") and "负样本，`matched`（s-pc-3）" in rows[0]
    assert rows[1].startswith(f"- **相反** [AAA {D[100]}]") and "正样本，`unmatched`（s-pc-2）" in rows[1]
    assert rows[2].startswith(f"- 一致 [AAA {D[10]}]")
    assert "这个 pattern 还没有反馈。" in _section(_digest(env), "issue")


# ───────────────────────── 基准 node ─────────────────────────

def test_family_judged_by_reference_and_shape_bought_outside_range(env):
    """整族反馈按基准 event 认同一次形状:改 app 后族起点挪了(D[30] → D[29]),基准 event 还与存下的共用 K 线、
    范围里另一族还在买,仍是 matched;摘要写存下的基准 event 起止和同一次形状上还没评的日子(只算同一次形状上的
    hit:另一族在范围里也买、范围外也买的那几天不算进去)。两条存下的基准 event 一条对得上、
    一条对不上:对不上的那条记「基准 node 对不上」。"""
    _save(env,
          _fb("f-pc-1", "AAA", D[31], D[32], target="family", family_start=D[29], reference=_ref(D[30])),
          _fb("f-pc-2", "AAA", D[61], D[62], target="family", family_start=D[59], reference=_ref(D[60])))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[30]: [D[31], D[32]], D[60]: [D[61]]})}
    _start(env)
    #  改 app:第一族的基准 event 变成 D[29]～D[31],买点挪到 D[40];第二族的变成 D[63],挪开了;另长出一族
    #  (基准 event D[33]),在 f-pc-1 的范围里买 D[32]、范围外买 D[50]
    env.app.buys = {"AAA": replace(_buys({D[29]: [D[40]], D[63]: [D[64]], D[33]: [D[32], D[50]]}),
                                   hits=(HitBuys(spans=((D[29], D[31]),), buy_days=(D[40],)),
                                         HitBuys(spans=((D[63], D[63]),), buy_days=(D[64],)),
                                         HitBuys(spans=((D[33], D[33]),), buy_days=(D[32], D[50]))),
                                   ref_spans=((D[29], D[31]), (D[33], D[33]), (D[63], D[63])))}
    sec = _section(_report(env), "① ")
    rows, _, lost = _fb_parts(sec)
    assert rows == [f"- [AAA {D[61]}～{D[62]}]({_link(D[61])}) 「不该买」（f-pc-2）：`matched` → 基准 node 对不上"]
    assert len(lost) == 1 and "（f-pc-2）" in lost[0]
    assert "其余 1 条没变" in sec                                  # f-pc-1 仍是 matched

    _finish(env)
    _start(env, name="r2.json")
    sec = _section(_digest(env, name="r2.json"), "issue")
    # 写反馈时存下的段和改之前那一版的切法并排写:挪了几根的标「已挪动」,认不出的写明(H1:别拿存下的段当这一版的段)
    assert (f"`family`（起点 {D[29]}，写反馈时存下的基准 bo：{D[30]}（那天页面上的段，不是这一版的切法），改之前那一版同一次形状的 bo：{D[29]}～{D[31]}，"
            f"已挪动） `matched`；范围里在买 1 天：{D[32]}；"
            f"同一次形状上还没评 1 天：{D[40]}（f-pc-1") in sec
    assert (f"`family`（起点 {D[59]}，写反馈时存下的基准 bo：{D[60]}（那天页面上的段，不是这一版的切法），改之前那一版认不出同一次形状的 bo） `lost`；"
            "范围里在买 0 天（f-pc-2") in sec


def test_missing_reference_round_starts_but_report_refused(env, capsys):
    """mapping 没写基准 node:start_round 照常定格并提醒(这时整族反馈都判不了),这一版变了什么拒绝出;补上之后照出。"""
    _save(env, _fb("f-pc-1", "AAA", D[10]))
    env.write_mapping(reference=None)
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    rnd = _start(env)
    assert "没写基准 node" in capsys.readouterr().out
    assert rnd["buys"]["AAA"]["reference"] is None                 # 取数时没交基准 node(没声明时取不到基准 event)
    with pytest.raises(ValueError, match="没写基准 node"):
        _report(env)
    env.write_mapping()
    assert "**无变化**" in _report(env)


# ───────────────────────── 旧反馈标准化那一批(D40) ─────────────────────────

def _std_fixture(env):
    """上一轮定格({pc: 1})时三条旧写法的反馈:f-pc-1、f-pc-2 共享旧 issue i-pc-1,f-pc-3 两行、不点 node;f-pc-1 带
    逐天判断。之后写一批旧反馈标准化(第 2 批:三条换成新写法,原话不变),标准化之后用户又在页面上把 f-pc-3 第 2 行
    改了字(第 3 批)。返回那一批的批次名与账本里记它的那一行。"""
    from path2_web.annotation import ledger_legacy as L
    _save(env, _fb("f-pc-1", "AAA", D[20], note="放量太久", nodes=["bo"], issue="i-pc-1"),
          _fb("f-pc-2", "AAA", D[30], note="放量太久", nodes=["bo"], issue="i-pc-1"),
          _fb("f-pc-3", "AAA", D[40], note="阴跌\n回吐太多"))
    cur = {f["id"]: {**f, "symbol": "AAA"} for c in store.read_annotations(env.cfg)["state"]["charts"]
           for f in c.get("feedback", ())}

    def std(fid, lines):
        v = {k: x for k, x in cur[fid].items() if k != "issue"}
        v["lines"] = lines
        return {"kind": "feedback", "id": fid, "base": _rev(env, "feedback", fid), "value": v}
    shared = lambda day: [_line({"atom": "放量太久"}, nodes=[("bo", [(day, day)])], issue="i-pc-1")]
    batch = store.append_batch(env.cfg, [std("f-pc-1", shared(D[20])), std("f-pc-2", shared(D[30])),
                                         std("f-pc-3", [_line("阴跌"), _line("回吐太多")])])[:-len(".json")]
    f3 = store.read_annotations(env.cfg)["state"]["charts"][0]["feedback"][2]
    _save(env, {"kind": "feedback", "id": "f-pc-3", "base": _rev(env, "feedback", "f-pc-3"),
                "value": {**f3, "symbol": "AAA", "note": "阴跌\n回吐太多了", "lines": [_line("阴跌"), _line("回吐太多了")]}})
    row = {"where": "none", "from": ["f-pc-1", "f-pc-2", "f-pc-3"],
           "state": "noted 2026-12-01 " + L.standardize_sentence(batch, "t.json", "没有题")}
    return batch, row


def test_standardize_batch_is_one_change_and_not_a_rewrite(env):
    """两轮之间写进的旧反馈标准化那一批(配置 standardized_batches 点名):「上一轮以来的变化」归成一项(哪一批、哪天认的
    表、换了哪几条),那一批的结构改动(原子、行首、共享标识)不逐条报;标准化之后用户又改的字照常报;摘要 issue 一节
    不把它当改过。配置没点名这一批时照常逐条报(对照):账本里记的那句不再算数。"""
    batch, row = _std_fixture(env)
    session = {"snapshot": {"seen": {"pc": 1}, "samples": []}, "verdicts": {"f-pc-1": {"upheld": [D[20]]}}}
    env.cfg["standardized_batches"] = [{"batch": batch, "table": "t.json", "date": "2026-12-01"}]
    env.write_mapping(session=session)
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]], D[39]: [D[40]]})}
    _start(env)
    sec = _section(_digest(env), "上一轮以来的变化")
    assert (f"- 旧反馈换成新写法，你 2026-12-01 认的表（批次 `{batch}`，表 `t.json`）：换了 3 条（f-pc-1、f-pc-2、f-pc-3）"
            in sec)
    assert "`f-pc-1`" not in sec and "`f-pc-2`" not in sec and "atom_added" not in sec and "node_added" not in sec
    assert "- feedback `f-pc-3`（AAA " in sec and "  - 第 2 行 `text`：「回吐太多」→「回吐太多了」" in sec
    issue = _section(_digest(env), "issue")          # 摘要 issue 一节:标准化不算「内容改过」,记它的那一行不列成哪一处的条件
    assert "（f-pc-1）" in issue and "（f-pc-1，内容改过" not in issue and "（f-pc-3，内容改过）" in issue
    assert "旧反馈换成新写法" not in issue

    env.cfg.pop("standardized_batches")           # 对照:配置没点名这一批,账本里记着那句也不认
    env.write_mapping(session={**session, "conditions": [row]})
    sec = _section(_digest(env), "上一轮以来的变化")
    assert "旧反馈换成新写法" not in sec and "- feedback `f-pc-1`（AAA " in sec and "`atom_added`" in sec
    assert "（f-pc-1，内容改过" in _section(_digest(env), "issue")
