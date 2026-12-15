"""轮次检查(path2_web/annotation/round_checks.py),连同它的命令行外壳(skill 脚本 check.py、round_state.py 的结论)
和摘要新加的两节。

只用合成数据:标注、mapping 写在临时目录,假 app 的买点同 test_annotation_revision 的 env;各轮 round 文件、定格前的
mapping 原样、报告、处理清单都在测试里现造。不读真实标注,不读行情。

钉住的要求:
- 开头判断:SKILL 第 0 步的十一条、续跑表的每一行,各一个最小场景,结论对得上;
- 遗留题:新格式(一节)、旧格式(段首一段)都认,逐条编号,子项并进上一条;写着「没有」为空,没有这一节为 None;
- 升级:新格式数在买、还没评、常色或基准 node 对不上却挂着标签的;旧格式只数范围里在买的;redefined 不算;两份都有
  才升级;豁免句「接受」之后有新标的处就作废,「换个译法」从答题那一轮重新数;旧写法对一行里各条反馈的 issue 都
  算数、新写法只管写明的那个;同一天几轮时按清单里的回答认答题那一轮,认不出时宁可多升级;缺定格前的 mapping
  原样时数不了;
- 摘要多「遗留题」「升级」两节;
- 出局清单:三种撑法各一个通过、一个不通过;撑不住的进了第二段就算通过;
- 清单漏项:每类编号各一个通过、一个不通过;该在第二段的不在第二段、第二段既没答也没延,都不通过;
- 旧反馈按句核(票 05):多行 note 只覆盖了几行不过、指出缺哪一行,各行都有去处(可分在几条、几段)过,单行 note 由
  反馈编号本身覆盖;line: 指向不存在的反馈或行不过;同一个 issue 共用的一段 note 每行一个去处就够;
  走完照样逐行核;摘要给多行 note 标行号,反馈和样本上记的读法所指的那一行改了字时点出「读法过时」;
- K1(票 21,单位改成句和引用见票 06):GOVX「【持续阴跌】、【回吐比例过大】，坐实派发」只覆盖两处引用不过、再覆盖引用
  之外的字过;有了「派发」这个特征,自动匹配上的那一处同样要去处;只覆盖整行不放行引用;feature-group 一次覆盖一轮里
  一个特征的全部各处;没接上的主动引用逐处给;退出的、自动匹配关着的、pattern 定义 / 特征定义 / 框的 note 里的不要去处;
  清单写了认出的引用里没有的 mention: 或没被引用的 feature-group: 拦、「我觉得……但没算成引用它」配 text: 放(R9);
  共享的一行引用之外的字一处就够;正样本 note、盲看理由同样核,负样本不核;
  每份切法记录(含不挂反馈的否认、补认)与现象时段要有去处,前缀要对上种类;现象时段放在第一段就过(不当切法);
- K2:相接的两头重叠、空着,父子同一头两个日子,同一 node 两份记录对同一头两个日子,要进第二段同一条;相接对得上、父子
  正常重叠、隔着一段的空档、只拨一边都放;判不了只写说明;正样本冲突候选要同一条覆盖样本与那份记录或现象时段;
- K3:f-pc-92 那种(挂 step、声明读 new_plat)拦、进第二段放;where 自带读哪一段(W.child)按它核,挂父 node 也算在里面;
  读复合事件字段的、对不上 app 的要声明;只核这一轮写的行;按账本改名换名;没写「出自」的两种退路;
- 升级按组(票 06:特征组,组名是特征编号):同一特征组两份都有没改好的处升级,一处在几组里几组都算,清单要
  escalate:<组名>;只有没接上的主动引用的行按行成组;豁免比这一组所在行的原话与行首,改名一起换的字不算改过;
  旧反馈照旧按 issue;
- K4、K5:改版报告的切法记录、现象时段、会话读出三节,切法记录这一版的归类和重算一致、每份一行、每段现象时段一行,
  这一轮当考题的写了现在对上没有;只有旧写法的标注不要求这几节;
- 自查:测试、注册与 mapping、看图、特征对应,各一个通过、一个不通过;
- 走完:每一项各一个通过、一个不通过;全过时报告存下、草稿删掉,报告已存在就拒绝;
- 命令行:不通过以 1 退出、逐条打印;读不出打印一句话;末行固定「规则:重读……」。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import path2_apps.bo_only.dag_spec as bo_only
import path2_apps.new_step.dag_spec as new_step
from path2_web import mapping as mapping_mod
from path2_web.annotation import before_asking, plan_marks, revision, round_step, store
from path2_web.annotation import round_checks as rc
from path2_web.annotation import ledger_legacy as L
from path2_web.annotation.ledger import before_path, snapshot_problem
from tests.path2_web.test_annotation_revision import (  # noqa: F401  env 是 fixture
    D, _buys, _cut, _digest, _edit_sample, _fb, _line, _lines_fb, _ref, _rev, _sample, _save, _section, _start,
    _with_nodes, env)

TODAY = dt.date.today().isoformat()
NEW = "# p 改版报告\n\n## ① 反馈的状态\n\n现在 1 条反馈：朱红 1 条、还没评 0 条、基准 node 对不上 0 条、`unmatched` 0 条。\n"
OLD = "# p 改版报告\n\n## ① 反馈的状态\n\n现在 1 条反馈：朱红 1 条、起点认不出 0 条、`unmatched` 0 条。\n"


def _pat(definition="横盘后放量突破\n冲高回落吃掉大半就算失败", name="p"):
    return {"kind": "pattern", "id": name, "base": None, "value": {"name": name, "definition": definition}}


def _op(kind, oid, value):
    return {"kind": kind, "id": oid, "base": None, "value": value}


def _mp() -> Path:
    return mapping_mod.mapping_path(bo_only)       # env 把它指到临时目录


OLD_FORMAT = "path2_web.revision_round/1"


def _round(env, name, *, report=None, at=None, old=False) -> Path:
    """定格一轮:先存定格前的 mapping 原样,再 start_round;report 给了就随后写 .report.md(这一轮走完)。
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
    if report is not None:
        rc.report_path(R).write_text(report, encoding="utf-8")
    return R


def _plan(sec1="", sec2="", sec3="", out="") -> str:
    return (f"# 清单\n\n## 一、我这一版直接改\n{sec1}\n## 二、要你定\n{sec2}\n## 三、这一轮不改\n{sec3}\n"
            f"## 出局清单\n<!-- @outbound -->\n{out}\n<!-- @end -->\n")


def _write_plan(R: Path, text: str, *, sidecars: bool = True) -> None:
    """写 .plan.md;sidecars(缺省)时连同出题前那两份产物一起写好(合格的事实核对、问了的逐天题各一块判读),
    好让不测这两样的用例照旧只看自己那一项。标记读不出的清单不写产物。"""
    plan_marks.plan_path(R).write_text(text, encoding="utf-8")
    if not sidecars:
        return
    try:
        marks = plan_marks.parse_plan(text)
    except plan_marks.PlanMarkError:
        return
    _factcheck_ok(R)
    asked = before_asking.asked_unjudged(marks)
    if asked:
        before_asking.unjudged_path(R).write_text(
            "".join(f"## {fid}\n" for fid in sorted(asked)) + "<!-- @done 00000000 -->\n", encoding="utf-8")


def _factcheck_ok(R: Path, name: str = "factcheck") -> None:
    """照现在的 .plan.md 写一份合格的事实核对结果:要核的每条一节,摘要值对得上,只有「核过、对的」。"""
    text = plan_marks.plan_path(R).read_text(encoding="utf-8")
    marks = plan_marks.parse_plan(text)
    body = "\n".join(f"## 第 {n} 条\n{plan_marks.stamp_mark(n, plan_marks.item_stamp(plan_marks.item_text(text, marks, n)))}"
                     "\n- 核过、对的：都对\n" for n in before_asking.factcheck_items(marks))
    R.with_name(f"{R.stem}.{name}.md").write_text(body, encoding="utf-8")


# ───────────────────────── 遗留题 ─────────────────────────

def test_legacy_new_format_section():
    text = ("# r\n\n## 这一版按清单做了什么\n1. 改了\n\n## 下一轮要问你的\n\n下面几题留到下一轮：\n"
            "1. 往前找起点要不要加限定\n   - KULR 2024-11（链接）\n2. 「波动小」要不要去掉\n\n## 附\n- 不算\n")
    assert rc.legacy_questions(text) == ["往前找起点要不要加限定 - KULR 2024-11（链接）", "「波动小」要不要去掉"]


def test_legacy_section_skips_subheadings():
    """子标题跳过、不算条目;同级或更高一级的标题才结束这一节。"""
    text = "## 下一轮要问你的\n\n### 方向题\n\n- 甲\n- 乙\n\n### 图上标\n\n- 丙\n\n## 附\n\n- 不算\n"
    assert rc.legacy_questions(text) == ["甲", "乙", "丙"]


def test_legacy_old_format_paragraph():
    text = ("## 这一版按清单做了什么\n\n9. 特征：没对。\n\n下一轮要问你的（方向上的选择）：\n- 第一题\n- 第二题\n"
            "  接着写的\n- 第三题\n- 第四题\n\n## 这一版的 invalidation\n\n- 阶跃后最多看 40 天\n")
    assert rc.legacy_questions(text) == ["第一题", "第二题 接着写的", "第三题", "第四题"]


def test_legacy_none_and_missing():
    assert rc.legacy_questions("## 下一轮要问你的\n\n没有。\n") == []
    assert rc.legacy_questions("正文\n\n下一轮要问你的：没有。\n") == []
    assert rc.legacy_questions("## ① 反馈的状态\n\n状态都没变。\n") is None
    assert rc.legacy_questions("## 下一轮要问你的\n\n这一题是一段话，\n没有列表记号。\n\n第二段。\n") == [
        "这一题是一段话， 没有列表记号。", "第二段。"]


def test_previous_report_and_digest_legacy(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _round(env, "2026-11-16-1.json", report=OLD + "\n下一轮要问你的：\n- 甲\n- 乙\n")
    _round(env, "2026-11-16-2.json", report=NEW + "\n## 下一轮要问你的\n\n1. 丙\n")
    r3 = _round(env, "2026-11-17-1.json")
    assert rc.previous_report(r3, "p").name == "2026-11-16-2.report.md"
    sec = _section(_digest(env, name="p/2026-11-17-1.json"), "遗留题")
    assert "上一份报告（2026-11-16-2.report.md）「下一轮要问你的」共 1 条" in sec and "\n1. 丙" in sec
    first = _section(_digest(env, name="p/2026-11-16-1.json"), "遗留题")
    assert "没有上一份改版报告。" in first


# ───────────────────────── 升级计数 ─────────────────────────

def _two_reports(env, buys2, buys3, *, old=False, session2=None, session3=None, fbs=None):
    """三轮:第 1、2 轮出过报告,第 3 轮是这一轮。第 1 轮那份报告改完的样子 = 第 2 轮定格时(buys2、session2);
    第 2 轮那份 = 第 3 轮定格时(buys3、session3)。fbs 缺省一条 i-pc-1 的 point 反馈 AAA D[20]。old:第 1、2 轮是
    第 1 版的 round 文件(报告按旧格式数)。"""
    report = OLD if old else NEW
    _save(env, _pat(), *(fbs or [_fb("f-pc-1", "AAA", D[20], issue="i-pc-1")]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    _round(env, "2026-11-16-1.json", report=report, old=old)
    env.write_mapping(session=session2)
    env.app.buys = buys2
    _round(env, "2026-11-16-2.json", report=report, old=old)
    env.write_mapping(session=session3)
    env.app.buys = buys3
    return _round(env, "2026-11-17-1.json")


BUYING = {"AAA": _buys({D[19]: [D[20]]})}
NOT_BUYING = {"AAA": _buys({D[30]: [D[31]]})}


def test_escalation_matched_in_both_reports(env):
    r3 = _two_reports(env, BUYING, BUYING)
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert [e.issue for e in c.issues] == ["i-pc-1"] and c.reports == (("2026-11-16-1", False), ("2026-11-16-2", False))
    assert c.issues[0].places[0].reasons == (("2026-11-16-1", "还在买（范围里 1 天）"), ("2026-11-16-2", "还在买（范围里 1 天）"))
    lines = "\n".join(rc.escalation_lines(c))
    assert "- `i-pc-1`「不该买」：" in lines and "  - f-pc-1 AAA " in lines and "2026-11-16-2 改完还在买（范围里 1 天）" in lines


def test_escalation_needs_both_reports(env):
    r3 = _two_reports(env, BUYING, NOT_BUYING)
    assert rc.escalations("p", r3, cfg=env.cfg, session={}).issues == []


def test_escalation_counts_tagged_unmatched_new_format_only(env):
    """不买了却还挂着标签:新格式算没走到改好了,旧格式只数范围里在买的、不算。"""
    tags = {"tags": {"f-pc-1": "unhandled"}}
    r3 = _two_reports(env, BUYING, NOT_BUYING, session3=tags)
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert c.issues[0].places[0].reasons[1] == ("2026-11-16-2", "不买了，却还挂着 `unhandled`")


def test_escalation_old_format_counts_only_in_range(env, tmp_path):
    tags = {"tags": {"f-pc-1": "unhandled"}}
    r3 = _two_reports(env, BUYING, NOT_BUYING, session3=tags, old=True)
    assert rc.escalations("p", r3, cfg=env.cfg, session={}).issues == []


def _family(fid="f-pc-1", issue="i-pc-1"):
    """整族反馈:范围 D[20]～D[21],存下的基准 event 起止是 D[10]。"""
    return _fb(fid, "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10]), issue=issue)


def test_escalation_unjudged_and_lost_with_tag(env):
    """同一次形状上还没评(新格式数,旧格式不数);基准 node 对不上又挂着标签(新格式数)。"""
    unjudged = {"AAA": _buys({D[10]: [D[15]]})}          # 同一次形状,范围外买 D[15]
    lost = {"AAA": _buys({D[30]: [D[31]]})}              # 没有和 D[10] 共用 K 线的基准 event
    r3 = _two_reports(env, unjudged, lost, session3={"tags": {"f-pc-1": "unhandled"}}, fbs=[_family()])
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert c.issues[0].places[0].reasons == (("2026-11-16-1", "同一次形状上还没评 1 天"),
                                             ("2026-11-16-2", "基准 node 对不上，挂着 `unhandled`"))


def test_escalation_old_format_ignores_unjudged(env):
    unjudged = {"AAA": _buys({D[10]: [D[15]]})}
    r3 = _two_reports(env, unjudged, unjudged, fbs=[_family()], old=True)
    assert rc.escalations("p", r3, cfg=env.cfg, session={}).issues == []


def test_escalation_skips_redefined(env):
    red = {"tags": {"f-pc-1": "redefined"}}
    r3 = _two_reports(env, BUYING, BUYING, session2=red, session3=red)
    assert rc.escalations("p", r3, cfg=env.cfg, session={}).issues == []


def _row(state, fids=("f-pc-1",)):
    return {"conditions": [{"where": "bo", "from": list(fids), "state": state}]}


def test_escalation_accept_exempts_until_new_place(env):
    r3 = _two_reports(env, BUYING, BUYING)
    s = _row(f"declined {TODAY} 升级题（i-pc-1）：用户定为接受")
    c = rc.escalations("p", r3, cfg=env.cfg, session=s)
    assert c.issues == [] and "用户定为接受" in c.exempt[0] and "不升级" in c.exempt[0]
    # 答题之后这个 issue 又标了一处:作废,照常升级
    _save(env, _fb("f-pc-2", "AAA", D[40], issue="i-pc-1"))
    env.app.buys = BUYING
    rc.report_path(r3).write_text(NEW, encoding="utf-8")
    r4 = _round(env, "2026-11-17-2.json")
    c = rc.escalations("p", r4, cfg=env.cfg, session=s)
    assert [e.issue for e in c.issues] == ["i-pc-1"] and "新标的 f-pc-2" in c.exempt[0] and "照常升级" in c.exempt[0]


def _edit_fb(env, fid, **changes):
    st = revision.read_annotations(env.cfg)
    cur = {f["id"]: {**f, "symbol": c["symbol"]} for c in st["state"]["charts"] for f in c.get("feedback", [])}[fid]
    return {"kind": "feedback", "id": fid, "base": st["revs"]["feedback"][fid], "value": {**cur, **changes}}


ATOM_FEATURES = [_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "持续阴跌"}),
                 _op("feature", "w-pc-2", {"id": "w-pc-2", "name": "回吐过大"}),
                 _op("feature", "w-pc-3", {"id": "w-pc-3", "name": "放量"})]


def _atom_fbs():
    """按组升级用的两条一行一行写的反馈(连同三个特征 w-pc-1 持续阴跌、w-pc-2 回吐过大、w-pc-3 放量):f-pc-1(AAA D[20],
    在买)一行里主动引用了【持续阴跌】、【回吐过大】,第 2 行【放量】;f-pc-2(AAA D[40],不买)也引用了【持续阴跌】。"""
    return [*ATOM_FEATURES,
            _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line({"atom": "持续阴跌"}, "、", {"atom": "回吐过大"}),
                                                     _line({"atom": "放量"})], target="point"),
            _lines_fb("f-pc-2", "AAA", D[40], D[40], [_line({"atom": "持续阴跌"})], target="point")]


def test_escalation_counts_by_feature_group(env):
    """按组升级(票 06:组键是特征编号):同一特征组两份报告都有没改好的处就列进升级;一处同时在几组里(一行引用了两个
    特征、另一行再一个)就在几组里都算;「没改好」照旧按处判(f-pc-2 不买,不算)。清单要 escalate:<特征编号>;
    feature-group: 一次覆盖一个特征的全部各处。"""
    r3 = _two_reports(env, BUYING, BUYING, fbs=_atom_fbs())
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert [e.issue for e in c.issues] == ["w-pc-1", "w-pc-2", "w-pc-3"]
    assert all([p.fid for p in e.places] == ["f-pc-1"] for e in c.issues)
    assert c.issues[0].content == "「持续阴跌、回吐过大」"
    lines = "\n".join(rc.escalation_lines(c))
    assert "两份里都有没走到改好了的处的组" in lines and "- `w-pc-1`「持续阴跌、回吐过大」：" in lines
    groups = "w-pc-3 feature-group:w-pc-1 feature-group:w-pc-2 feature-group:w-pc-3"   # 放量在 pattern 定义里:还没对到 node
    _write_plan(r3, _plan(sec1=f"1. 全部\n<!-- @covers 1: f-pc-1 f-pc-2 {groups} -->"))
    out = rc.check_plan("p", r3, cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 3 and all("连续两份报告都没走到改好了的组 w-pc-" in p for p in out.problems), out.problems
    _write_plan(r3, _plan(sec1=f"1. 全部\n<!-- @covers 1: f-pc-1 f-pc-2 {groups} -->",
                          sec2="2. 升级\n<!-- @covers 2: escalate:w-pc-1 escalate:w-pc-2 escalate:w-pc-3 -->"
                               "\n<!-- @answer 2: escalate:w-pc-1 => 接受 -->"))
    assert rc.check_plan("p", r3, cfg=env.cfg, registry=env.registry).ok


def test_escalation_lines_with_only_unlinked_mentions_group_by_line(env):
    """没有特征记录的主动引用不进任何特征组:那一行按行成组(组名 <反馈编号>/<行号>),照样升级,不会因为没有组而永远
    不升级;摘要「按行成组的行」与升级同一个分法。"""
    fbs = [x for x in _atom_fbs() if x["kind"] != "feature"]
    r3 = _two_reports(env, BUYING, BUYING, fbs=fbs)
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert [e.issue for e in c.issues] == ["f-pc-1/1", "f-pc-1/2"]


def test_escalation_group_exemption_reads_the_group_lines(env):
    """豁免在新写法上读作「这一组所在行的原话或行首改过」:答过「接受」的 w-pc-1 组(持续阴跌),改了 f-pc-1 另一行
    (第 2 行【放量】)不作废;改了它所在的那一行(挂上 node)就照常升级。别的组不受这句豁免。特征改名一起换的主动引用
    不算改过(票 06)。"""
    r3 = _two_reports(env, BUYING, BUYING, fbs=_atom_fbs())
    s = _row(f"declined {TODAY} 升级题（w-pc-1）：用户定为接受")
    c = rc.escalations("p", r3, cfg=env.cfg, session=s)
    assert [e.issue for e in c.issues] == ["w-pc-2", "w-pc-3"] and "`w-pc-1`" in c.exempt[0]
    cur = {f["id"]: f for ch in revision.read_annotations(env.cfg)["state"]["charts"] for f in ch.get("feedback", [])}
    lines = cur["f-pc-1"]["lines"]
    _save(env, _edit_fb(env, "f-pc-1", lines=[lines[0], _line({"atom": "放量"}, "很大")], note="持续阴跌、回吐过大\n放量很大"))
    env.app.buys = BUYING
    rc.report_path(r3).write_text(NEW, encoding="utf-8")
    r4 = _round(env, "2026-11-17-2.json")
    c = rc.escalations("p", r4, cfg=env.cfg, session=s)
    assert "w-pc-1" not in [e.issue for e in c.issues] and "不升级" in c.exempt[0]
    # 改名:特征记录与两条反馈原话里的主动引用一起换成「阴跌不止」,豁免照旧
    cur = {f["id"]: f for ch in revision.read_annotations(env.cfg)["state"]["charts"] for f in ch.get("feedback", [])}
    renamed = [{**line, "body": [{"atom": "阴跌不止"} if e == {"atom": "持续阴跌"} else e for e in line["body"]]}
               for line in cur["f-pc-1"]["lines"]]
    _save(env, {**_op("feature", "w-pc-1", {"id": "w-pc-1", "name": "阴跌不止"}), "base": _rev(env, "feature", "w-pc-1")},
          _edit_fb(env, "f-pc-1", lines=renamed, note=store.lines_note(renamed)),
          _edit_fb(env, "f-pc-2", lines=[_line({"atom": "阴跌不止"})], note="阴跌不止"))
    rc.report_path(r4).write_text(NEW, encoding="utf-8")
    r5 = _round(env, "2026-11-17-3.json")
    c = rc.escalations("p", r5, cfg=env.cfg, session=s)
    assert "w-pc-1" not in [e.issue for e in c.issues] and "不升级" in c.exempt[0], c.exempt
    step = ("step", [(D[19], D[20])])
    _save(env, _edit_fb(env, "f-pc-1", lines=[_line({"atom": "阴跌不止"}, "、", {"atom": "回吐过大"}, nodes=[step]),
                                              _line({"atom": "放量"}, "很大")], nodes=["step"]))
    rc.report_path(r5).write_text(NEW, encoding="utf-8")
    r6 = _round(env, "2026-11-18-1.json")
    c = rc.escalations("p", r6, cfg=env.cfg, session=s)
    assert "w-pc-1" in [e.issue for e in c.issues] and "改过的 f-pc-1" in c.exempt[0], c.exempt


def test_escalation_names_issues_by_this_round(env):
    """f-pc-1 两份报告都还在买;第 1 份时没 issue,这一轮定格前用户把它归进 i-pc-1:两份都按这一轮的 i-pc-1 认。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20]))
    env.write_mapping()
    env.app.buys = BUYING
    _round(env, "2026-11-16-1.json", report=NEW)
    _round(env, "2026-11-16-2.json", report=NEW)
    _save(env, _edit_fb(env, "f-pc-1", issue="i-pc-1"))
    r3 = _round(env, "2026-11-17-1.json")
    assert [e.issue for e in rc.escalations("p", r3, cfg=env.cfg, session={}).issues] == ["i-pc-1"]


def test_escalation_first_version_report_is_new_format(env):
    """第 1 轮定格时还没有 app(第一版报告),用的是新版 round 文件:那份报告按新格式数,还没评的处算没走到改好了。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    r1 = env.round("p/2026-11-16-1.json")
    revision.start_round("p", r1, no_app=True, cfg=env.cfg, registry=_registry({}))
    rc.report_path(r1).write_text("# p 改版报告（第一版）\n", encoding="utf-8")
    env.write_mapping()
    _save(env, _family())
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}        # 同一次形状上范围外买 D[15]:还没评
    _round(env, "2026-11-17-1.json", report=NEW)
    r3 = _round(env, "2026-11-18-1.json")
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert c.reports == (("2026-11-16-1", False), ("2026-11-17-1", False)) and [e.issue for e in c.issues] == ["i-pc-1"]


def test_escalation_accept_voided_when_content_edited(env):
    """「接受」之后,这个 issue 某处的理由改了:豁免作废,照常升级。"""
    r3 = _two_reports(env, BUYING, BUYING)
    s = _row(f"declined {TODAY} 升级题（i-pc-1）：用户定为接受")
    _save(env, _edit_fb(env, "f-pc-1", note="改写过的理由"))
    rc.report_path(r3).write_text(NEW, encoding="utf-8")
    env.app.buys = BUYING
    r4 = _round(env, "2026-11-17-2.json")
    c = rc.escalations("p", r4, cfg=env.cfg, session=s)
    assert [e.issue for e in c.issues] == ["i-pc-1"] and "改过的 f-pc-1" in c.exempt[0]


def test_escalation_mark_recounts_unlike_accept(env):
    """第 1 轮答的、之后没有新标的处:「接受」不再升级;「去图上标」从第 1 轮起重新数,第 1、2 两份都算,照常升级。"""
    r3 = _two_reports(env, BUYING, BUYING)
    _write_plan(env.round("p/2026-11-16-1.json"), _plan(
        sec2="1. 升级题\n<!-- @covers 1: escalate:i-pc-1 -->\n<!-- @answer 1: escalate:i-pc-1 => 选了 -->"))
    accept = _row(f"declined {TODAY} 升级题（i-pc-1）：用户定为接受")
    assert rc.escalations("p", r3, cfg=env.cfg, session=accept).issues == []
    mark = _row(f"noted {TODAY} 升级题（i-pc-1）：用户选去图上标（AAA {D[20]}）")
    c = rc.escalations("p", r3, cfg=env.cfg, session=mark)
    assert [e.issue for e in c.issues] == ["i-pc-1"] and c.exempt == []


def test_escalation_retranslate_recounts_from_the_answer_round(env):
    """「换个译法」在第 2 轮答的:从第 2 轮重新数,第 1、2 份报告里第 1 份不算,不升级;在第 1 轮答的:两份都算。"""
    r3 = _two_reports(env, BUYING, BUYING)
    s = _row(f"unmeasured {TODAY} 新译法；{TODAY} 升级题（i-pc-1）：用户定为换个译法")
    ask = _plan(sec2="1. 升级题\n<!-- @covers 1: escalate:i-pc-1 f-pc-1 -->\n<!-- @answer 1: escalate:i-pc-1 => 换个译法 -->")
    r1, r2 = env.round("p/2026-11-16-1.json"), env.round("p/2026-11-16-2.json")
    _write_plan(r2, ask)
    c = rc.escalations("p", r3, cfg=env.cfg, session=s)
    assert c.issues == [] and "从 2026-11-16-2 起重新数" in c.exempt[0]
    plan_marks.plan_path(r2).unlink()
    _write_plan(r1, ask)
    assert [e.issue for e in rc.escalations("p", r3, cfg=env.cfg, session=s).issues] == ["i-pc-1"]


def test_escalation_skips_the_only_round(env):
    """只做一件事的一轮(清单写了 @only)按设计不碰别的反馈,它的报告不算进「连续两份」:往前再取一份。第 2 轮答了
    「换个译法」、第 3 轮只改切法:第 4 轮数的是第 1、2 份,第 1 份在答题那一轮之前,不升级;第 3 轮没写 @only 时数第
    2、3 份,照常升级。"""
    r3 = _two_reports(env, BUYING, BUYING)
    s = _row(f"unmeasured {TODAY} 新译法；{TODAY} 升级题（i-pc-1）：用户定为换个译法")
    _write_plan(env.round("p/2026-11-16-2.json"), _plan(
        sec2="1. 升级题\n<!-- @covers 1: escalate:i-pc-1 f-pc-1 -->\n<!-- @answer 1: escalate:i-pc-1 => 换个译法 -->"))
    rc.report_path(r3).write_text(NEW, encoding="utf-8")
    env.app.buys = BUYING
    r4 = _round(env, "2026-11-18-1.json")
    assert [e.issue for e in rc.escalations("p", r4, cfg=env.cfg, session=s).issues] == ["i-pc-1"]
    _write_plan(r3, "<!-- @only cut -->\n" + _plan())
    c = rc.escalations("p", r4, cfg=env.cfg, session=s)
    assert c.issues == [] and "从 2026-11-16-2 起重新数" in c.exempt[0]
    assert c.reports == (("2026-11-16-1", False), ("2026-11-16-2", False))


def test_escalation_old_sentence_covers_every_issue_of_the_row(env):
    fbs = [_fb("f-pc-1", "AAA", D[20], issue="i-pc-1"), _fb("f-pc-2", "AAA", D[20], note="别的", issue="i-pc-2")]
    r3 = _two_reports(env, BUYING, BUYING, fbs=fbs)
    assert [e.issue for e in rc.escalations("p", r3, cfg=env.cfg, session={}).issues] == ["i-pc-1", "i-pc-2"]
    old = _row(f"declined {TODAY} 升级题：用户定为这一类当天看不出", fids=("f-pc-1", "f-pc-2"))
    assert rc.escalations("p", r3, cfg=env.cfg, session=old).issues == []
    new = _row(f"declined {TODAY} 升级题（i-pc-1）：用户定为接受", fids=("f-pc-1", "f-pc-2"))
    assert [e.issue for e in rc.escalations("p", r3, cfg=env.cfg, session=new).issues] == ["i-pc-2"]


def test_escalation_same_day_rounds_use_the_plan_answer(env):
    """三轮同一天。f-pc-2 在第 2 轮定格前新标、用户在第 2 轮答了「接受」:清单里有回答时认第 2 轮,f-pc-2 不算新标的,
    不升级;清单里没有回答时认不出是哪一轮,取那天最早的第 1 轮,f-pc-2 算新标的,照常升级(宁可多升级)。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], issue="i-pc-1"))
    env.write_mapping()
    env.app.buys = BUYING
    r1 = _round(env, "2026-11-16-1.json", report=NEW, at="2026-11-16")
    _save(env, _fb("f-pc-2", "AAA", D[40], issue="i-pc-1"))
    r2 = _round(env, "2026-11-16-2.json", report=NEW, at="2026-11-16")
    r3 = _round(env, "2026-11-16-3.json", at="2026-11-16")
    s = _row("declined 2026-11-16 升级题（i-pc-1）：用户定为接受")
    assert [e.issue for e in rc.escalations("p", r3, cfg=env.cfg, session=s).issues] == ["i-pc-1"]
    _write_plan(r2, _plan(sec2="1. 升级\n<!-- @covers 1: escalate:i-pc-1 -->\n<!-- @answer 1: escalate:i-pc-1 => 接受 -->"))
    assert rc.escalations("p", r3, cfg=env.cfg, session=s).issues == []
    assert r1.is_file()


def test_escalation_cannot_count_without_mapping_before(env):
    r3 = _two_reports(env, BUYING, BUYING)
    before_path(r3).unlink()
    c = rc.escalations("p", r3, cfg=env.cfg, session={})
    assert c.issues == [] and "2026-11-17-1.mapping-before.yaml" in c.problems[0]
    assert "数不了" in "\n".join(rc.escalation_lines(c))


def test_escalation_fewer_than_two_reports(env):
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], issue="i-pc-1"))
    env.write_mapping()
    env.app.buys = BUYING
    _round(env, "2026-11-16-1.json", report=NEW)
    r2 = _round(env, "2026-11-16-2.json")
    c = rc.escalations("p", r2, cfg=env.cfg, session={})
    assert c.issues == [] and "只有 1 份改版报告" in c.note


def test_digest_has_escalation_section(env):
    _two_reports(env, BUYING, BUYING)
    sec = _section(_digest(env, name="p/2026-11-17-1.json"), "升级")
    assert "- `i-pc-1`「不该买」：" in sec and "escalate:<组名>" in sec


def test_digest_reads_an_explicit_mapping_file(env, tmp_path):
    """摘要可以显式给一份 mapping 文件(试跑用):账本一节和升级的豁免句都照它,app 仍由注册表找。"""
    _two_reports(env, BUYING, BUYING)
    copy = tmp_path / "copy.yaml"
    copy.write_text(_mp().read_text(encoding="utf-8") + "session:\n  conditions:\n    - {where: bo, from: [f-pc-1], "
                    f"state: \"declined {TODAY} 升级题（i-pc-1）：用户定为接受\"}}\n", encoding="utf-8")
    plain = _digest(env, name="p/2026-11-17-1.json")
    assert "- `i-pc-1`「不该买」：" in _section(plain, "升级")
    digest = _digest(env, name="p/2026-11-17-1.json", mapping_file=copy)
    assert "conditions（1 行）" in _section(digest, "账本") and "用户定为接受" in _section(digest, "升级")
    assert "- `i-pc-1`「不该买」：" not in _section(digest, "升级")


# ───────────────────────── 出局清单 ─────────────────────────

OUT_PLAN = _plan(sec2="{sec2}", out="<!-- @out a.def: definition 「冲高回落吃掉大半就算失败」 -->\n"
                                    "<!-- @out a.led: ledger bo.led -->\n<!-- @out a.cap: none 会话定的 40 天 -->")


def _supports(plan_text, definition, conds):
    marks = plan_marks.parse_plan(plan_text)
    return marks, {s.entry.name: s for s in rc.outbound_support(marks, definition, conds)}


def test_outbound_definition_quote():
    marks, s = _supports(OUT_PLAN.format(sec2=""), "横盘后放量突破\n冲高回落吃掉\n大半就算失败", [])
    assert s["a.def"].supported                      # 去掉空白再比:定义折行也认
    marks, s = _supports(OUT_PLAN.format(sec2=""), "横盘后放量突破", [])
    assert not s["a.def"].supported
    assert any("a.def" in p and "定义里找不到" in p for p in rc.check_outbound(marks, list(s.values())))


@pytest.mark.parametrize("marked", [False, True])
def test_outbound_definition_with_mentions_compares_plain_text(env, marked):
    """pattern 定义带引用(主动引用、退出)时,出局核对照纯文字比(R18、D23):引的原话里有一处主动引用,照样找得到;
    改了一个字的照样找不到——结论和不带引用时一样。"""
    text = "横盘后放量突破\n冲高回落吃掉大半就算失败"
    value = {"name": "p", "definition": text}
    if marked:
        value["definition_lines"] = [{"body": ["横盘后", {"exit": "放量"}, "突破"]},
                                     {"body": [{"atom": "冲高回落"}, "吃掉大半就算失败"]}]
    _save(env, {"kind": "pattern", "id": "p", "base": None, "value": value})
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    R = _round(env, "2026-11-30-1.json")
    _write_plan(R, _plan(out="<!-- @out a.def: definition 「冲高回落吃掉大半就算失败」 -->\n"
                             "<!-- @out a.bad: definition 「冲高回落吃掉一半就算失败」 -->"))
    out = rc.outbound("p", R, cfg=env.cfg, registry=env.registry)
    assert out.info == ["「a.def」:定义原话「冲高回落吃掉大半就算失败」"], out.info
    assert len(out.problems) == 1 and "「冲高回落吃掉一半就算失败」在现在的 pattern 定义里找不到" in out.problems[0]


def test_outbound_ledger_row_needs_a_fixed_sentence():
    ok = [{"where": "bo.led", "from": [], "state": "from_choice 2026-11-18 出局核对：用户定为 invalidation，原话「跌回去就算」"}]
    _, s = _supports(OUT_PLAN.format(sec2=""), "", ok)
    assert s["a.led"].supported
    between = [{"where": "bo.led", "from": [], "state": "pending 2026-11-17 两轮之间用户定：「这次就算失败」；"
                                                       "用户明说这样就算这次失败；待下一轮实施"}]
    assert _supports(OUT_PLAN.format(sec2=""), "", between)[1]["a.led"].supported
    plain = [{"where": "bo.led", "from": [], "state": "from_definition 2026-11-16 用户定为 invalidation"}]
    assert "没有出局核对或两轮之间的固定句" in _supports(OUT_PLAN.format(sec2=""), "", plain)[1]["a.led"].why
    later_setback = [{"where": "bo.led", "from": [], "state": "from_choice 2026-11-16 出局核对：用户定为 invalidation；"
                                                             "2026-11-18 出局核对：用户定为 setback"}]
    s = _supports(OUT_PLAN.format(sec2=""), "", later_setback)[1]["a.led"]
    assert s.supported is False and "最晚定的是 setback" in s.why
    assert "没有 where 为 bo.led" in _supports(OUT_PLAN.format(sec2=""), "", [])[1]["a.led"].why


def test_outbound_setback_flag_does_not_support():
    """账本那一行最晚那句两轮之间的话带着「按 setback 理解」(用户只说了以后别买):撑不住,同最晚一句是 setback。"""
    flagged = "pending 2026-11-17 两轮之间用户定：「这种以后别买」；按 setback 理解；待下一轮实施"
    s = _supports(OUT_PLAN.format(sec2=""), "", [{"where": "bo.led", "from": [], "state": flagged}])[1]["a.led"]
    assert s.supported is False and "按 setback 理解" in s.why
    said = ("from_choice 2026-11-16 出局核对：用户定为 invalidation；2026-11-17 两轮之间用户说：「以后别买」；"
            "AAA 2025-05-08 记不算；按 setback 理解")                      # 最晚那句是带标志的逐天的话
    assert _supports(OUT_PLAN.format(sec2=""), "", [{"where": "bo.led", "from": [], "state": said}])[1]["a.led"].supported is False
    later = flagged + "；2026-11-18 出局核对：用户定为 invalidation"         # 之后他在题里定了 invalidation
    assert _supports(OUT_PLAN.format(sec2=""), "", [{"where": "bo.led", "from": [], "state": later}])[1]["a.led"].supported


def _led(state):
    return _supports(OUT_PLAN.format(sec2=""), "", [{"where": "bo.led", "from": [], "state": state}])[1]["a.led"]


def test_outbound_ledger_none_never_supports():
    marks, s = _supports(_plan(out="<!-- @out a.n: ledger none -->"), "", [
        {"where": "none", "from": [], "state": "from_choice 2026-11-18 出局核对：用户定为 invalidation"}])
    assert s["a.n"].supported is False and "ledger none" in s["a.n"].why


def test_outbound_between_needs_invalidation_flag():
    """两轮之间的话只有带「用户明说这样就算这次失败」(between --invalidation)才撑得住回不来的写法;没带标志的
    (哪怕原话听着像)不算,且作为最晚一句时盖过更早的 invalidation;原话里写着标志、固定句的不算。"""
    flagged = "pending 2026-11-17 两轮之间用户定：「跌回去就算这次失败」；用户明说这样就算这次失败；待下一轮实施"
    assert _led(flagged).supported
    plain = "pending 2026-11-17 两轮之间用户定：「这次就算失败」；待下一轮实施"
    s = _led(plain)
    assert s.supported is False and "没带「用户明说这样就算这次失败」" in s.why
    later_plain = ("from_choice 2026-11-16 出局核对：用户定为 invalidation；2026-11-17 两轮之间用户定：「门槛松一点」"
                   "；待下一轮实施")
    assert _led(later_plain).supported is False
    in_quote = "pending 2026-11-17 两轮之间用户定：「用户明说这样就算这次失败」；待下一轮实施"
    assert _led(in_quote).supported is False                 # 标志写在原话里不算
    quoted_sentence = ("pending 2026-11-17 两轮之间用户定：「上次 2026-11-16 出局核对：用户定为 invalidation 不对」"
                       "；待下一轮实施")
    s = _led(quoted_sentence)                                # 原话里的固定句不算:最晚(也是唯一)一句是没带标志的话
    assert s.supported is False and "2026-11-17" in s.why


def test_outbound_none_must_be_in_second_section():
    marks, s = _supports(OUT_PLAN.format(sec2=""), "冲高回落吃掉大半就算失败", [
        {"where": "bo.led", "from": [], "state": "from_choice 2026-11-18 出局核对：用户定为 invalidation"}])
    probs = rc.check_outbound(marks, list(s.values()))
    assert len(probs) == 1 and "a.cap" in probs[0] and "第二段里没有哪一条写了 out:a.cap" in probs[0]
    sec2 = "1. 上限题\n<!-- @covers 1: out:a.cap -->\n<!-- @defer 1: 题数满了 -->"
    marks, s = _supports(OUT_PLAN.format(sec2=sec2), "冲高回落吃掉大半就算失败", [
        {"where": "bo.led", "from": [], "state": "from_choice 2026-11-18 出局核对：用户定为 invalidation"}])
    assert rc.check_outbound(marks, list(s.values())) == []


# ───────────────────────── 处理清单漏项 ─────────────────────────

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


ALL = "f-pc-1 s-pc-2 w-pc-5 pending:bo.todo pool:BBB/2025-02-03"


def _check_plan(one, text):
    _write_plan(one.R, text)
    return rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry)


def test_plan_everything_covered_passes(one):
    out = _check_plan(one, _plan(sec1=f"1. 全部\n<!-- @covers 1: {ALL} -->"))
    assert out.ok, out.problems


@pytest.mark.parametrize("token, words", [
    ("f-pc-1", "反馈 f-pc-1"), ("s-pc-2", "和 app 相反的样本 s-pc-2"), ("w-pc-5", "还没对到 node 的特征 w-pc-5(底部平稳)"),
    ("pending:bo.todo", "账本里的待办行 bo.todo"), ("pool:BBB/2025-02-03", "抽看时用户答「不是」的 BBB 2025-02-03")])
def test_plan_each_kind_of_token_must_be_covered(one, token, words):
    rest = " ".join(t for t in ALL.split() if t != token)
    out = _check_plan(one, _plan(sec1=f"1. 其余\n<!-- @covers 1: {rest} -->"))
    assert len(out.problems) == 1 and words in out.problems[0] and f"@covers 写了 {token}" in out.problems[0]


def test_plan_unmapped_features_follow_where_they_are_used(env):
    """「还没对到 node 的特征」照摘要同一个口径(feature-unification spec 第 10 节):框上记了属性的、正样本原话、pattern
    定义里引用了的都要有去处;只在 feedback 原话里引用的不要(它由原话的每一句都有去处管)。摘要「定义」一节列的
    那几个和检查要的逐个相同。"""
    _save(env, _pat(definition="横盘后突破，派发的不买"),
          *[_op("feature", w, {"id": w, "name": n}) for w, n in
            (("w-pc-5", "底部平稳"), ("w-pc-6", "稳定"), ("w-pc-7", "放量"), ("w-pc-8", "派发"), ("w-pc-9", "长下影"))],
          _op("box", "b-pc-4", {"id": "b-pc-4", "symbol": "AAA", "feature": None, "start": D[5], "end": D[10],
                                "attrs": {"w-pc-9": False}}),
          _fb("f-pc-1", "AAA", D[20], note="放量不够"),
          {**_sample("s-pc-3", "AAA", D[10]),
           "value": {**_sample("s-pc-3", "AAA", D[10])["value"], "members": ["b-pc-4"], "note": "这里稳定了"}})
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]], D[19]: [D[20]]})}
    R = _round(env, "2026-12-06-1.json")
    defs = _section(_digest(env, name="p/2026-12-06-1.json"), "定义")
    listed = defs[defs.index("还没对到 node 的特征："):defs.index("只在 feedback 原话")]
    assert [x.split("`")[1] for x in listed.splitlines() if x.startswith("- `")] == ["w-pc-6", "w-pc-8", "w-pc-9"]
    assert "- `w-pc-7` 放量（用在：feedback 原话 1 处）" in defs[defs.index("只在 feedback 原话"):]
    # 原话里自动匹配上的「放量」「稳定」各要一个引用的去处(票 06);还没对到 node 的特征编号 w-pc-6 顶替不了它
    _write_plan(R, _plan(sec1="1. 全部\n<!-- @covers 1: f-pc-1 s-pc-3 w-pc-6 w-pc-8 w-pc-9 -->"))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert [p.split(":没有去处")[0] for p in out.problems] == [
        "正样本 s-pc-3(AAA 2024-01-15)第 1 行「这里稳定了」的第 1 处引用「稳定」(自动匹配,w-pc-6)",
        "反馈 f-pc-1(AAA 2024-01-29)第 1 行「放量不够」的第 1 处引用「放量」(自动匹配,w-pc-7)"], out.problems
    groups = "feature-group:w-pc-6 mention:f-pc-1/1/1"
    _write_plan(R, _plan(sec1=f"1. 全部\n<!-- @covers 1: f-pc-1 s-pc-3 w-pc-6 w-pc-8 w-pc-9 {groups} -->"))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert out.ok, out.problems
    _write_plan(R, _plan(sec1=f"1. 其余\n<!-- @covers 1: f-pc-1 s-pc-3 w-pc-8 w-pc-9 {groups} -->"))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "还没对到 node 的特征 w-pc-6(稳定)" in out.problems[0]


def test_plan_missing_or_broken(one):
    out = rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry)
    assert out.problems[0].startswith("还没有处理清单 2026-11-18-1.plan.md:每轮都要写")
    out = _check_plan(one, "# 清单\n")
    assert out.problems and all(p.startswith("处理清单的标记有错") for p in out.problems)


def test_plan_second_section_needs_answer_or_defer(one):
    sec2 = "2. 一题\n<!-- @covers 2: f-pc-1 -->"
    out = _check_plan(one, _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->", sec2=sec2))
    assert out.problems == ["清单第 2 条在第二段,既没有回答标记(@answer / @days / @redefined),也没写延到下一轮(@defer)"]
    out = _check_plan(one, _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->",
                                 sec2=sec2 + "\n<!-- @answer 2: f-pc-1 => 加上这条 -->"))
    assert out.ok, out.problems


def test_plan_before_answers_skips_only_the_answer_requirement(one):
    """出题前的模式:第二段的条还没回答不算问题;漏项、该在第二段却不在,照样报。"""
    sec2 = "2. 一题\n<!-- @covers 2: f-pc-1 -->"
    text = _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->", sec2=sec2)
    _write_plan(one.R, text)
    _factcheck_ok(one.R)
    before = rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry, before_answers=True)
    assert before.ok, before.problems
    assert any("出题前的检查" in x for x in before.info)
    assert not rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry).ok
    _write_plan(one.R, _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '').replace('s-pc-2 ', '')} -->",
                             sec2=sec2))
    _factcheck_ok(one.R)
    before = rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry, before_answers=True)
    assert len(before.problems) == 1 and "@covers 写了 s-pc-2" in before.problems[0]


# ───────────────────────── 出题前另查的两份产物(before_asking) ─────────────────────────
def test_item_text_and_stamp_ignore_renumbering_but_not_words():
    """第 N 条的正文是上一条的 @covers 之后到这一条的 @covers 之前、去掉标记行;摘要值不认序号、「第 M 条」和空白。"""
    text = _plan(sec1="1. 甲（见第 2 条）\n   - 我打算：加\n<!-- @covers 1: f-pc-1 -->",
                 sec2="2. 乙\n<!-- @covers 2: f-pc-2 -->\n<!-- @answer 2: f-pc-2 => 加上这条 -->")
    marks = plan_marks.parse_plan(text)
    assert plan_marks.item_text(text, marks, 1) == "1. 甲（见第 2 条）\n   - 我打算：加"
    assert plan_marks.item_text(text, marks, 2) == "2. 乙"            # 题答完补的标记不算正文
    assert plan_marks.item_text(text, marks, 9) is None
    stamp = plan_marks.item_stamp(plan_marks.item_text(text, marks, 1))
    assert plan_marks.item_stamp("7. 甲（见第 5 条）\n - 我打算：  加") == stamp      # 重排编号、折行不算改
    assert plan_marks.item_stamp("7. 甲（见第 5 题）\n - 我打算：  加") == stamp      # 「第 N 题」同样不算
    assert plan_marks.item_stamp("1. 甲（见第 2 条）\n   - 我打算：不加") != stamp   # 改了字就改了


def test_parse_factcheck_handled_lines_and_reword():
    text = ("# 事实核对\n## 第 1 条\n<!-- @factcheck 1 aaaaaaaa -->\n- 错：「07-21」——是 07-24\n  - 处理：改了正文\n"
            "- 撑不住：例子不是那种\n- 核不了：没数据\n- 口径没写清：按收盘还是最高价\n"
            "## 第 2 条\n<!-- @factcheck 2 bbbbbbbb -->\n- 核过、对的：都对\n处理：只改措辞，事实没动 cccccccc\n")
    a, b = before_asking.parse_factcheck(text, "f.md")
    assert (a.item, a.stamps) == (1, {"aaaaaaaa"})
    assert [k for k, _ in a.unhandled] == ["撑不住", "口径没写清"]      # 核不了不要求处理
    assert (b.item, b.stamps, b.unhandled) == (2, {"bbbbbbbb", "cccccccc"}, [])


def _plan3(one, sec2="2. 一题\n<!-- @covers 2: f-pc-1 -->", sec3=""):
    return _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->", sec2=sec2, sec3=sec3)


def _before(one):
    return rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry, before_answers=True)


def test_before_answers_needs_factcheck_of_section_one_and_asked_section_two(one):
    """第一段每条、第二段没写 @defer 的每条要有核对结果;第三段、延到下一轮的不要求。第二段全部延期时第一段照样要核,
    完整检查(答题后、走完)也拦没核过的。"""
    _write_plan(one.R, _plan3(one), sidecars=False)
    out = _before(one)
    assert out.problems == ["还没有事实核对结果(2026-11-18-1.factcheck*.md):清单第 1、2 条要先核对再出题"]
    _write_plan(one.R, _plan3(one, sec2="2. 一题\n<!-- @covers 2: f-pc-1 -->\n<!-- @defer 2: 一轮最多 5 题 -->"),
                sidecars=False)
    out = _before(one)
    assert out.problems == ["还没有事实核对结果(2026-11-18-1.factcheck*.md):清单第 1 条要先核对再出题"]
    full = lambda: rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry).problems  # noqa: E731
    assert full() == ["清单第 1 条没有事实核对结果:出题前那次核对没做(第一段的条、第二段问了的条都要核)"]
    _factcheck_ok(one.R)
    assert _before(one).ok
    assert full() == []


def test_before_answers_factcheck_must_be_of_current_text_and_every_finding_handled(one):
    _write_plan(one.R, _plan3(one))
    _factcheck_ok(one.R)
    text = plan_marks.plan_path(one.R).read_text(encoding="utf-8")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，改了例子"), sidecars=False)       # 核过之后改了正文
    out = _before(one)
    assert len(out.problems) == 1 and out.problems[0].startswith("清单第 2 条核过之后改过")
    new = plan_marks.item_stamp("2. 一题，改了例子")
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    plain = fc.read_text(encoding="utf-8")
    fc.write_text(plain + f"处理：只改措辞，事实没动 {new}\n", encoding="utf-8")
    assert _before(one).ok                                                   # 只改措辞:认新摘要值,不重核
    re_fc = one.R.with_name(f"{one.R.stem}.factcheck.2.md")
    re_fc.write_text(f"{plan_marks.stamp_mark(2, new)}\n- 核过、对的：都对\n", encoding="utf-8")
    out = _before(one)                                                       # 两份都对得上:不替会话挑,请删旧的
    assert len(out.problems) == 1 and "在几份核对结果里都对得上现在的正文" in out.problems[0]
    fc.write_text(plain, encoding="utf-8")
    # 重核另写一份(分组、重核各一份文件),其中一处「错」没有处理行 → 拦;补上缩进的处理行 → 过
    re_fc.write_text(f"{plan_marks.stamp_mark(2, new)}\n- 错：「D20」——是 D21\n- 核不了：没数据\n", encoding="utf-8")
    out = _before(one)
    assert len(out.problems) == 1 and "「错」那一处(2026-11-18-1.factcheck.2.md 第 2 行)下面没有「处理：」行" in out.problems[0]
    re_fc.write_text(f"{plan_marks.stamp_mark(2, new)}\n- 错：「D20」——是 D21\n  - 处理：不改，因为 look.py 那一行写的是 D20\n",
                     encoding="utf-8")
    assert _before(one).ok


def test_after_answers_checks_factcheck_by_item_without_stamps(one):
    """答题之后(完整检查、走完)的核对检查:范围是第一段每条、第二段有回答的条;按条判,这一条至少一节合格(认得出
    结论、每处问题都有处理行)就放行,不核摘要值。① 核对文件挪走 → 拦;② 交还后在已核的条后面追加更正说明 → 不拦;
    ③ 改了事实、重核过,旧节里的「错」没写处理行 → 不拦;空节、写走了样的节不算有。"""
    sec2 = "2. 一题\n<!-- @covers 2: f-pc-1 -->"
    _write_plan(one.R, _plan3(one, sec2=sec2), sidecars=False)
    _factcheck_ok(one.R)
    answered = _plan3(one, sec2=sec2 + "\n<!-- @answer 2: f-pc-1 => 选了 -->")
    _write_plan(one.R, answered, sidecars=False)
    full = lambda: rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry).problems  # noqa: E731
    assert full() == []
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    plain = fc.read_text(encoding="utf-8")
    fc.unlink()                                                                       # ①
    assert full() == ["清单第 1 条没有事实核对结果:出题前那次核对没做(第一段的条、第二段问了的条都要核)",
                      "清单第 2 条没有事实核对结果:出题前那次核对没做(第一段的条、第二段问了的条都要核)"]
    fc.write_text(plain, encoding="utf-8")
    _write_plan(one.R, answered.replace("2. 一题", "2. 一题（更正见报告第 3 条）"), sidecars=False)   # ②
    assert full() == []
    old = plain.replace(plain[plain.index("## 第 2 条"):], plain[plain.index("## 第 2 条"):]
                        .replace("- 核过、对的：都对", "- 错：「D20」——是 D21"))
    fc.write_text(old, encoding="utf-8")                                             # 旧节里的错靠改正文解决
    assert any("「错」那一处" in x for x in full())                                    # 只有旧节:照样要处理
    re_fc = one.R.with_name(f"{one.R.stem}.factcheck.2.md")
    re_fc.write_text(f"{plan_marks.stamp_mark(2, 'cccccccc')}\n", encoding="utf-8")   # 空节不算有
    assert any("一行认得出的结论都没有" in x for x in full())
    re_fc.write_text(f"{plan_marks.stamp_mark(2, 'cccccccc')}\n- 核过、对的：都对\n", encoding="utf-8")   # ③
    assert full() == []
    _write_plan(one.R, _plan3(one, sec2=sec2 + "\n<!-- @defer 2: 题数满了 -->"), sidecars=False)
    re_fc.unlink()
    assert full() == []                                       # 延到下一轮的不在答题后的范围里(旧节怎样都不管)


def test_unchecked_only_after_the_app_changed(one):
    """app 改过之后才发现缺核对(核对员核不了清单里那一版):写 <!-- @unchecked N: 理由 --> 的条不再要核对结果;
    app 没改过时这个标记不认,要照常补派核对。只认第一段与第二段答了的条。"""
    sec2 = "2. 一题\n<!-- @covers 2: f-pc-1 -->\n<!-- @answer 2: f-pc-1 => 选了 -->"
    plan = _plan3(one, sec2=sec2 + "\n<!-- @unchecked 2: 文件丢了，app 已改 -->")
    _write_plan(one.R, plan, sidecars=False)
    _factcheck_ok(one.R)
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    text = fc.read_text(encoding="utf-8")
    fc.write_text(text[:text.index("## 第 2 条")], encoding="utf-8")                 # 第 2 条的核对没了
    full = lambda: rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry).problems  # noqa: E731
    assert full() == ["清单第 2 条写了 @unchecked,可 app 没改过(版本指纹和定格时一样):核对还核得了,照常补派核对、"
                      "跑出题前的检查,再去掉这一行",
                      "清单第 2 条没有事实核对结果:出题前那次核对没做(第一段的条、第二段问了的条都要核)"]
    one.env.app.ver = "bbbbbbbbbbbbbbbb"                                            # app 改过了
    assert full() == []
    with pytest.raises(plan_marks.PlanMarkError, match="@unchecked 只写在第一段的条、第二段答了的条上"):
        plan_marks.parse_plan(_plan3(one, sec2="2. 一题\n<!-- @covers 2: f-pc-1 -->\n<!-- @unchecked 2: 没问 -->"))


def test_finish_unchecked_item_must_say_so_in_the_report(fin):
    """写了 @unchecked 的条,「这一版按清单做了什么」那一条要写明「这一条出题前没核过」。"""
    for f in before_asking.factcheck_files(fin.R):
        f.unlink()
    _write_plan(fin.R, FIN_PLAN.replace("<!-- @covers 1: f-pc-1 -->",
                                        "<!-- @covers 1: f-pc-1 -->\n<!-- @unchecked 1: 核对文件丢了，app 已改 -->"),
                sidecars=False)
    fin.env.app.ver = "bbbbbbbbbbbbbbbb"
    _fails(fin, "清单第 1 条写了 @unchecked(出题前没核过),「这一版按清单做了什么」那一条要写明「这一条出题前没核过」")
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace(
        "1. 改了。", "1. 改了。这一条出题前没核过：你这道题的选择可能建在没核过的事实上，觉得受影响可以撤回。"), encoding="utf-8")
    out = _finish(fin)
    assert out.ok, out.problems


def test_finish_needs_factcheck_too(fin):
    for f in before_asking.factcheck_files(fin.R):
        f.unlink()
    _fails(fin, "没有事实核对结果")


def test_recheck_found_error_fixed_closes_without_a_third_check(one):
    """重核又核出错、照它改了正文:在重核那一节写「照这一节「错：『原句』」那一处的事实改了正文，不再重核 <新摘要值>」
    收尾(停止线不许核第三遍);没点名是哪一处的写法拒收;这一行只在重核的节里认(这一条在别的核对文件里有旧节),第一遍
    的节里写了拦下;之后再改正文照常算核后改过;几行带新值的以最后一行为准。"""
    _write_plan(one.R, _plan3(one), sidecars=False)
    _factcheck_ok(one.R)                                        # 第一遍:factcheck.md
    text = plan_marks.plan_path(one.R).read_text(encoding="utf-8")
    v2 = plan_marks.item_stamp("2. 一题，改了例子")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，改了例子"), sidecars=False)
    re_fc = one.R.with_name(f"{one.R.stem}.factcheck.2.re.md")    # 重核:对的是改过一次的正文,又核出一处错
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，又改了例子"), sidecars=False)
    v3 = plan_marks.item_stamp("2. 一题，又改了例子")
    fixed = f"  - 处理：照这一节「错：『例子』」那一处的事实改了正文，不再重核 {v3}\n"
    re_fc.write_text(f"{plan_marks.stamp_mark(2, v2)}\n- 错：「例子」——是另一天\n{fixed}", encoding="utf-8")
    assert _before(one).ok
    re_fc.write_text(f"{plan_marks.stamp_mark(2, v2)}\n- 错：「例子」——是另一天\n"
                     f"  - 处理：照这一节改了正文，不再重核 {v3}\n", encoding="utf-8")   # 没点名是哪一处:拒收
    probs = _before(one).problems
    assert len(probs) == 1 and "没写明照的是哪一处(2026-11-18-1.factcheck.2.re.md 第 3 行)" in probs[0]
    re_fc.write_text(f"{plan_marks.stamp_mark(2, v2)}\n- 错：「例子」——是另一天\n{fixed}", encoding="utf-8")
    assert _before(one).ok
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，第三次改了例子"), sidecars=False)  # 之后再改正文:照常算核后改过
    assert _before(one).problems[0].startswith("清单第 2 条核过之后改过")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，又改了例子"), sidecars=False)
    re_fc.write_text(f"{plan_marks.stamp_mark(2, v2)}\n- 错：「例子」——是另一天\n{fixed}"
                     f"处理：只改措辞，事实没动 {v2}\n", encoding="utf-8")           # 以最后一行为准:v2 不是现在的正文
    assert _before(one).problems[0].startswith("清单第 2 条核过之后改过")
    re_fc.unlink()                                              # 第一遍的节里写这一行:拦
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    first = fc.read_text(encoding="utf-8")
    fc.write_text(first.replace("- 核过、对的：都对\n", "- 错：「例子」——是另一天\n" + fixed)
                  if first.count("- 核过、对的：都对\n") == 1 else
                  first[:first.index("## 第 2 条")] + first[first.index("## 第 2 条"):]
                  .replace("- 核过、对的：都对\n", "- 错：「例子」——是另一天\n" + fixed, 1), encoding="utf-8")
    probs = _before(one).problems
    assert len(probs) == 1 and "第一遍核对的节" in probs[0] and "照旧为这一条重核一次" in probs[0]


def test_recheck_of_a_single_item_group_goes_to_a_new_file(one):
    """第二段单条一组的第一遍写 `….factcheck.2.md`;重核写 `….factcheck.2.re.md`、第一遍那份留着 → 收尾那一行认;重核
    覆盖了第一遍那份(只剩一节)→ 当第一遍,要求再重核一次,报错点明「被覆盖了,重核写新文件名」。"""
    _write_plan(one.R, _plan3(one), sidecars=False)
    text = plan_marks.plan_path(one.R).read_text(encoding="utf-8")
    marks = plan_marks.read_plan(plan_marks.plan_path(one.R))
    v1 = plan_marks.item_stamp(plan_marks.item_text(text, marks, 1))
    v2 = plan_marks.item_stamp(plan_marks.item_text(text, marks, 2))
    one.R.with_name(f"{one.R.stem}.factcheck.1.md").write_text(f"{plan_marks.stamp_mark(1, v1)}\n- 核过、对的：都对\n",
                                                               encoding="utf-8")
    first = one.R.with_name(f"{one.R.stem}.factcheck.2.md")
    first.write_text(f"{plan_marks.stamp_mark(2, v2)}\n- 错：「一题」——是另一天\n  - 处理：改了正文\n", encoding="utf-8")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，改了例子"), sidecars=False)
    v_mid = plan_marks.item_stamp("2. 一题，改了例子")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，又改了例子"), sidecars=False)
    v_now = plan_marks.item_stamp("2. 一题，又改了例子")
    recheck = (f"{plan_marks.stamp_mark(2, v_mid)}\n- 错：「例子」——是另一天\n"
               f"  - 处理：照这一节「错：『例子』」那一处的事实改了正文，不再重核 {v_now}\n")
    one.R.with_name(f"{one.R.stem}.factcheck.2.re.md").write_text(recheck, encoding="utf-8")
    assert _before(one).ok
    one.R.with_name(f"{one.R.stem}.factcheck.2.re.md").unlink()
    first.write_text(recheck, encoding="utf-8")                   # 重核写回了同名文件,第一遍那份没了
    probs = _before(one).problems
    assert len(probs) == 1 and "第一遍核对的节(2026-11-18-1.factcheck.2.md 第 3 行)" in probs[0]
    assert "第一遍的核对结果被覆盖了的同样要重核,重核写新文件名(如 2026-11-18-1.factcheck.2.re.md)" in probs[0]


def test_renumbering_after_factcheck_is_not_a_change(one):
    """核对全部通过后挪段、重排序号(第 2 条挪进第三段,第 3 条顺移成第 2 条):认节按摘要值,不按条号,出题前的检查照样
    通过;答题之后的检查也认得出它的核对。"""
    sec2 = "2. 一题\n<!-- @covers 2: f-pc-1 -->\n3. 另一题，问例子\n<!-- @covers 3: f-pc-1 -->"
    _write_plan(one.R, _plan3(one, sec2=sec2), sidecars=False)
    _factcheck_ok(one.R)
    assert _before(one).ok
    moved = _plan3(one, sec2="2. 另一题，问例子\n<!-- @covers 2: f-pc-1 -->", sec3="3. 一题\n<!-- @covers 3: f-pc-1 -->")
    _write_plan(one.R, moved, sidecars=False)
    assert _before(one).ok
    _write_plan(one.R, moved.replace("<!-- @covers 2: f-pc-1 -->", "<!-- @covers 2: f-pc-1 -->\n<!-- @answer 2: f-pc-1 => 选了 -->"),
                sidecars=False)
    assert rc.check_plan("p", one.R, cfg=one.env.cfg, registry=one.env.registry).problems == []
    _write_plan(one.R, moved.replace("2. 另一题，问例子", "2. 另一题，问例子了"), sidecars=False)   # 重排后再改一个字
    out = _before(one).problems
    assert len(out) == 1 and out[0].startswith("清单第 2 条核过之后改过(现在的正文是 ")   # 不列重排前别的条的摘要值


def test_garbled_result_redispatched_to_redo_does_not_clash_with_a_recheck(one):
    """核对结果写走了样:报错点明删掉那一节、重派写 `.redo.md`(不算重核);重派核出错、照它改了正文后,真正的重核写
    `.re.md`,两份不撞名,收尾那一行照认。"""
    _write_plan(one.R, _plan3(one), sidecars=False)
    _factcheck_ok(one.R)
    text = plan_marks.plan_path(one.R).read_text(encoding="utf-8")
    v1 = plan_marks.item_stamp(plan_marks.item_text(text, plan_marks.parse_plan(text), 2))
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    good = fc.read_text(encoding="utf-8")
    fc.write_text(good[:good.index("## 第 2 条")] + f"## 第 2 条\n{plan_marks.stamp_mark(2, v1)}\n- **错**：例子\n",
                  encoding="utf-8")
    probs = _before(one).problems
    assert any("删掉这一节,为这一条重派,写进 2026-11-18-1.factcheck.2.redo.md(不算重核)" in x for x in probs)
    fc.write_text(good[:good.index("## 第 2 条")], encoding="utf-8")                  # 删掉走样的那一节
    redo = one.R.with_name(f"{one.R.stem}.factcheck.2.redo.md")
    redo.write_text(f"{plan_marks.stamp_mark(2, v1)}\n- 错：「一题」——是另一天\n  - 处理：改了正文\n", encoding="utf-8")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，改了例子"), sidecars=False)
    v2 = plan_marks.item_stamp("2. 一题，改了例子")
    _write_plan(one.R, text.replace("2. 一题", "2. 一题，又改了例子"), sidecars=False)
    v3 = plan_marks.item_stamp("2. 一题，又改了例子")
    one.R.with_name(f"{one.R.stem}.factcheck.2.re.md").write_text(
        f"{plan_marks.stamp_mark(2, v2)}\n- 错：「例子」——是另一天\n"
        f"  - 处理：照这一节「错：『例子』」那一处的事实改了正文，不再重核 {v3}\n", encoding="utf-8")
    assert redo.exists() and _before(one).ok


def test_factcheck_parsing_is_lenient_on_colons_but_reports_lines_it_cannot_read(one):
    """结论行的冒号半角也认,顶格写的处理行挂到上一处;一节里一行认得出的结论都没有、或有认不出的顶格列表行,报出来。"""
    _write_plan(one.R, _plan3(one), sidecars=False)
    _factcheck_ok(one.R)
    fc = one.R.with_name(f"{one.R.stem}.factcheck.md")
    good = fc.read_text(encoding="utf-8")
    stamp2 = plan_marks.item_stamp(plan_marks.item_text(plan_marks.plan_path(one.R).read_text(encoding="utf-8"),
                                                        plan_marks.read_plan(plan_marks.plan_path(one.R)), 2))
    head2 = plan_marks.stamp_mark(2, stamp2)
    sec2 = good[good.index("## 第 2 条"):]
    fc.write_text(good.replace(sec2, f"## 第 2 条\n{head2}\n- 错: 「D20」——是 D21\n- 处理: 改了正文\n"), encoding="utf-8")
    assert _before(one).ok
    bad = good.replace(sec2, f"## 第 2 条\n{head2}\n- 看了，挺好\n")
    fc.write_text(bad, encoding="utf-8")
    ln = bad.split("\n").index("- 看了，挺好") + 1
    probs = _before(one).problems
    assert any("一行认得出的结论都没有" in x for x in probs)
    assert any(f"2026-11-18-1.factcheck.md 第 {ln} 行认不出" in x for x in probs)

def test_before_answers_needs_literal_reading_for_asked_day_questions(env):
    """要出逐天题的反馈(第二段、没写 @defer):<R>.unjudged.md 里要有它那一块、每个还没评的日子一行、末行 @done 指纹
    是现在的 app;延到下一轮的不要求。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}          # 同一次形状上范围外买 D[15]:还没评
    R = _round(env, "2026-11-18-1.json")
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 -->"), sidecars=False)
    _factcheck_ok(R)
    check = lambda: rc.check_plan("p", R, cfg=env.cfg, registry=env.registry, before_answers=True)  # noqa: E731
    out = check()
    assert out.problems == ["还没有逐天题的判读(2026-11-18-1.unjudged.md):清单第 1 条要出逐天题,先判读再出题"]
    side = R.with_name("2026-11-18-1.unjudged.md")
    side.write_text(f"## f-pc-1\n- {D[15]}：读不出 | 落在新平台\n<!-- @done bbbbbbbbbbbbbbbb -->\n", encoding="utf-8")
    out = check()
    assert len(out.problems) == 1 and "按另一版 app(bbbbbbbbbbbbbbbb)判的" in out.problems[0]
    side.write_text(f"## f-pc-1\n- {D[14]}：带着 | 「原话」 | 对上\n<!-- @done {env.app.ver} -->\n", encoding="utf-8")
    assert check().problems[0] == f"2026-11-18-1.unjudged.md 里 f-pc-1 缺这几天的判读:{D[15]}"
    side.write_text(f"## f-pc-1\n- {D[15]}：不带着 | 「原话」 | 对上\n- {D[16]}：读不出 | 事实\n"
                    f"<!-- @done {env.app.ver} -->\n", encoding="utf-8")
    assert check().problems == [f"2026-11-18-1.unjudged.md 里 f-pc-1 多判了不是还没评的日子:{D[16]}(他的正样本日、"
                                "已逐天表过态的不判;照摘要里这条那一块的日子重派)"]
    side.write_text(f"## f-pc-1\n- {D[15]}：不带着 | 「原话」 | 对上\n<!-- @done {env.app.ver} -->\n", encoding="utf-8")
    assert check().ok
    full = lambda: rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).problems  # noqa: E731
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 -->\n"
                              f"<!-- @days 1: f-pc-1 不算 {D[15]} -->"), sidecars=False)          # 题答完了
    _factcheck_ok(R)
    side.write_text(f"## f-pc-1\n- {D[15]}：不带着 | 「原话」 | 对上\n<!-- @done bbbbbbbbbbbbbbbb -->\n", encoding="utf-8")
    assert full() == []                                       # 答题后只查那一块在不在,不核日子和指纹
    side.unlink()
    assert full() == ["清单第 1 条问了 f-pc-1 的逐天题,2026-11-18-1.unjudged.md 里没有它那一块:出题前那次判读没做"]
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 -->\n<!-- @defer 1: 一轮最多 5 题 -->"),
                sidecars=False)
    _factcheck_ok(R)
    assert check().ok                                         # 延到下一轮:不判读(用户 2026-12-12 定)
    # 第二段别的题也覆盖这条反馈(问它的认法),逐天题延期:不算问了逐天题,不要求判读
    _write_plan(R, _plan(sec2="1. 认法题\n<!-- @covers 1: f-pc-1 -->\n"
                              "2. 逐天题\n<!-- @covers 2: unjudged:f-pc-1 -->\n<!-- @defer 2: 一轮最多 5 题 -->"),
                sidecars=False)
    _factcheck_ok(R)
    assert check().ok


def test_before_answers_days_already_answered_need_no_reading(env):
    """逐天题答一道记一道之后,出题前的检查不再要那几天的判读(摘要里已不列,补派判不到);出题前写好的判读也不因此
    变成多判;判读漏了、题全答完后补派的,块里没有日子也通过。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[14], D[15]]})}          # 同一次形状上范围外买 D[14]、D[15]:还没评
    R = _round(env, "2026-11-18-1.json")
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 -->"), sidecars=False)
    _factcheck_ok(R)
    check = lambda: rc.check_plan("p", R, cfg=env.cfg, registry=env.registry, before_answers=True)  # noqa: E731
    side = R.with_name("2026-11-18-1.unjudged.md")
    side.write_text(f"## f-pc-1\n- {D[14]}：读不出 | 事实\n- {D[15]}：读不出 | 事实\n<!-- @done {env.app.ver} -->\n",
                    encoding="utf-8")
    assert check().ok
    L.record_verdict(_mp(), "f-pc-1", "cleared", [D[14]])                       # 答了一道,当场记账
    assert check().ok                                                            # 写好的判读不算多判
    side.write_text(f"## f-pc-1\n- {D[15]}：读不出 | 事实\n<!-- @done {env.app.ver} -->\n", encoding="utf-8")
    assert check().ok                                                            # 答过的那天不再要判读
    L.record_verdict(_mp(), "f-pc-1", "upheld", [D[15]])
    side.write_text(f"## f-pc-1\n<!-- @done {env.app.ver} -->\n", encoding="utf-8")   # 全答完后补派:空块
    assert check().ok


def test_plan_unjudged_feedback_must_be_in_second_section(env):
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}          # 同一次形状上范围外买 D[15]:还没评
    R = _round(env, "2026-11-18-1.json")
    check = lambda: rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).problems  # noqa: E731
    _write_plan(R, _plan(sec3="1. 不改\n<!-- @covers 1: f-pc-1 -->"))
    out = check()
    assert len(out) == 1 and out[0].endswith("同一次形状上还有 1 天没评(逐天题写 unjudged:f-pc-1):"
                                             "没有去处——清单里没有哪一条的 @covers 写了 unjudged:f-pc-1")
    _write_plan(R, _plan(sec3="1. 不改\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 -->"))
    out = check()
    assert len(out) == 1 and "同一次形状上还有 1 天没评" in out[0] and "第 1 条(第三段)" in out[0]
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: unjudged:f-pc-1 -->\n<!-- @days 1: f-pc-1 不算 " + D[15] + " -->",
                         sec3="2. 不改\n<!-- @covers 2: f-pc-1 -->"))
    assert check() == []                                      # 反馈本身可以在别的段,逐天题在第二段
    _write_plan(R, _plan(sec2="1. 逐天题\n<!-- @covers 1: f-pc-1 unjudged:f-pc-1 unjudged:f-pc-9 -->\n"
                              "<!-- @days 1: f-pc-1 不算 " + D[15] + " -->"))
    assert check() == ["清单第 1 条的 unjudged:f-pc-9 对不上:这一轮标注里这个 pattern 没有 f-pc-9(反馈、盲看标记或样本)"]


def _three_rounds_with_legacy(env, legacy):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _round(env, "2026-11-16-1.json", report=NEW)
    _round(env, "2026-11-16-2.json", report=NEW + legacy)
    return _round(env, "2026-11-17-1.json")


def test_plan_legacy_questions(env):
    R = _three_rounds_with_legacy(env, "\n## 下一轮要问你的\n\n1. 甲\n2. 乙\n")
    check = lambda text: (_write_plan(R, text), rc.check_plan("p", R, cfg=env.cfg, registry=env.registry))[1]  # noqa: E731
    out = check(_plan(sec2="1. 甲\n<!-- @covers 1: legacy:1 -->\n<!-- @answer 1: legacy:1 => 选了 -->"))
    assert len(out.problems) == 1 and "第 2 条「乙」" in out.problems[0] and "legacy:2" in out.problems[0]
    out = check(_plan(sec2="1. 甲\n<!-- @covers 1: legacy:1 -->\n<!-- @answer 1: legacy:1 => 选了 -->",
                      sec3="2. 乙\n<!-- @covers 2: legacy:2 -->"))
    assert len(out.problems) == 1 and "要放进第二段" in out.problems[0] and "@withdraw" in out.problems[0]
    out = check(_plan(sec2="1. 甲\n<!-- @covers 1: legacy:1 -->\n<!-- @answer 1: legacy:1 => 选了 -->",
                      sec3="2. 乙\n<!-- @covers 2: legacy:2 -->\n<!-- @withdraw legacy:2: 那几张图已经不买了 -->"))
    assert out.ok, out.problems
    out = check(_plan(sec2="1. 甲乙\n<!-- @covers 1: legacy:1 legacy:2 -->\n<!-- @defer 1: 题数满了 -->",
                      sec3="2. x\n<!-- @covers 2: s-pc-1 -->\n<!-- @withdraw legacy:3: 多写了 -->"))
    assert out.problems == ["撤掉的遗留题第 3 条(.plan.md 第 12 行)不存在:上一份报告只有 2 条"]


def test_plan_escalation_and_outbound_tokens(env):
    _two_reports(env, BUYING, BUYING)
    R = env.round("p/2026-11-17-1.json")
    out_block = "<!-- @out bo.cap: none 会话定的上限 -->"
    _write_plan(R, _plan(sec3="1. x\n<!-- @covers 1: f-pc-1 -->", out=out_block))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert any("escalate:i-pc-1" in p for p in out.problems) and any("out:bo.cap" in p for p in out.problems)
    _write_plan(R, _plan(sec2="1. 升级与上限\n<!-- @covers 1: f-pc-1 escalate:i-pc-1 out:bo.cap -->\n"
                              "<!-- @answer 1: escalate:i-pc-1 => 接受 -->", out=out_block))
    assert rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).ok


def test_plan_reports_escalation_it_cannot_count(env):
    _two_reports(env, BUYING, BUYING)
    R = env.round("p/2026-11-17-1.json")
    before_path(R).unlink()
    _write_plan(R, _plan(sec3="1. x\n<!-- @covers 1: f-pc-1 -->"))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert any(p.startswith("升级算不出") for p in out.problems)


def test_plan_needed_even_when_nothing_to_place(env):
    """三段都为空也要写清单(空的三段和出局清单块):没有就不过,写了就过。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = _round(env, "2026-11-18-1.json")
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and out.problems[0].startswith("还没有处理清单")
    _write_plan(R, _plan(sec1="没有", sec2="没有", sec3="没有"))
    assert rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).ok


def test_plan_redefined_feedback_need_not_be_asked(env):
    """同一次形状上有没评日子的反馈挂着 redefined(用户说过它不再作数):不再要求进第二段。"""
    _save(env, _pat(), _family())
    env.write_mapping(session={"tags": {"f-pc-1": "redefined"}, "conditions": [
        {"where": "none", "from": ["f-pc-1"], "state": "noted 2026-11-17 用户同意不再作数（f-pc-1）：「不算了」"}]})
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}
    R = _round(env, "2026-11-18-1.json")
    _write_plan(R, _plan(sec3="1. 不再作数\n<!-- @covers 1: f-pc-1 -->"))
    assert rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).ok


def test_plan_unreadable_session_at_freeze(one):
    before_path(one.R).write_text("session: [坏\n", encoding="utf-8")
    out = _check_plan(one, _plan(sec1=f"1. 全部\n<!-- @covers 1: {ALL} -->"))
    assert any("定格前存下的 mapping 原样" in p and "会话段读不出" in p for p in out.problems)


# ───────────── 旧反馈按句核(票 05:多行 note 每一行都要有去处) ─────────────

JZ_NOTE = ("1. old_plat 是一个持续下降的趋势，没有经历底部平稳，机构吸筹不足。\n"
           "2. 2023-01-05→2023-01-13 阶跃上涨耗时较久，且经历持续放量，疑似机构盈利过程本身。\n"
           "3. 2023-01-13 后持续阴跌")


@pytest.fixture
def jz(env):
    """一轮:三行 note 的旧反馈 f-pc-1(JZ 那种),单行 note 的 f-pc-2,都在买;app 买到了的正样本 s-pc-3(一致;note 一行,
    这一句的去处是样本编号本身被覆盖,原子反馈 spec 第 8 节末条)。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], note=JZ_NOTE), _fb("f-pc-2", "AAA", D[30], note="阶跃后回撤太多"),
          {**_sample("s-pc-3", "AAA", D[30]), "value": {**_sample("s-pc-3", "AAA", D[30])["value"], "note": "放量"}})
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    return SimpleNamespace(R=_round(env, "2026-11-22-1.json"), env=env)


def test_plan_three_line_note_missing_one_line(jz):
    """第 13 节「会话读原话」第 1 行里脚本判得了的那一半:一句完全没有去处时拦——三行只覆盖了两行不过,指出缺的是
    第 1 行、写出那一行的字。挂了 line: 却只写「会被第 2 条挡掉」的那一半脚本查不出,归 skill 的四条要求。"""
    out = _check_plan(jz, _plan(sec1="1. 阶跃耗时、阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 s-pc-3 line:f-pc-1/2 line:f-pc-1/3 -->"))
    assert len(out.problems) == 1, out.problems
    p = out.problems[0]
    assert "反馈 f-pc-1" in p and "note 第 1 行「1. old_plat 是一个" in p and "@covers 写了 line:f-pc-1/1" in p


def test_plan_three_line_note_all_lines_placed(jz):
    """第 13 节「会话读原话」第 2 行的覆盖那一半:三行各有去处(可以落在不同的条、不同的段)就过;单行 note 的
    f-pc-2 只由反馈编号覆盖,照旧过。"""
    out = _check_plan(jz, _plan(
        sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 s-pc-3 line:f-pc-1/2 -->",
        sec3=("2. 旧平台斜率量过分不开，不改；「机构吸筹不足」是理由，不译成条件\n<!-- @covers 2: line:f-pc-1/1 -->\n"
              "3. 阴跌当天看不出\n<!-- @covers 3: f-pc-2 line:f-pc-1/3 -->")))
    assert out.ok, out.problems
    assert any("原话的 3 句" in x for x in out.info)


def test_plan_line_is_on_top_of_the_feedback_itself(jz):
    """按句核是加上去的:各行都有去处,反馈编号本身照样要被覆盖。"""
    out = _check_plan(jz, _plan(sec1="1. 三句\n<!-- @covers 1: f-pc-2 s-pc-3 line:f-pc-1/1 line:f-pc-1/2 line:f-pc-1/3 -->"))
    assert len(out.problems) == 1 and "@covers 写了 f-pc-1" in out.problems[0]


@pytest.mark.parametrize("token, words", [
    ("line:f-pc-1/4", "f-pc-1 的 note 没有第 4 行(有字的行是第 1、2、3 行;按换行数,只有一行的是 1)"),
    ("line:f-pc-9/1", "这一轮标注里这个 pattern 没有 f-pc-9(反馈、盲看标记或样本)"),
    ("line:s-pc-3/2", "s-pc-3 的 note 没有第 2 行(有字的行是第 1 行;按换行数,只有一行的是 1)"),
])
def test_plan_line_token_must_point_at_a_real_line(jz, token, words):
    out = _check_plan(jz, _plan(sec1=f"1. 全部\n<!-- @covers 1: f-pc-1 f-pc-2 s-pc-3 line:f-pc-1/1 line:f-pc-1/2 "
                                     f"line:f-pc-1/3 {token} -->"))
    assert out.problems == [f"清单第 1 条的 {token} 对不上:{words}"]


def test_plan_shared_note_lines_need_one_place(env):
    """同一个 issue 共用一段两行 note 的两处:每一行有一个去处就够,写哪一处的编号都算;空白行不要求去处。"""
    note = "阶跃后回撤太多\n   \n才经历漫长阴跌"
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], note=note, issue="i-pc-1"),
          _fb("f-pc-2", "AAA", D[30], note=note, issue="i-pc-1"))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    R = _round(env, "2026-11-22-1.json")
    _write_plan(R, _plan(sec1="1. 回撤\n<!-- @covers 1: f-pc-1 f-pc-2 line:f-pc-2/1 -->"))
    out = rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1, out.problems
    assert "note 第 3 行「才经历漫长阴跌」" in out.problems[0] and "还有 f-pc-2" in out.problems[0]
    _write_plan(R, _plan(sec1="1. 回撤\n<!-- @covers 1: f-pc-1 f-pc-2 line:f-pc-2/1 line:f-pc-1/3 -->"))
    assert rc.check_plan("p", R, cfg=env.cfg, registry=env.registry).ok


def test_digest_numbers_old_note_lines_and_flags_stale_readings(env):
    """摘要:旧反馈的多行 note 逐行标出行号(单行照旧引原文);账本里记的读法,所指的那一行记下之后改了字的点出「读法过时」,
    字没改的不点。"""
    good = plan_marks.line_mark("3. 2023-01-13 后持续阴跌")
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], note=JZ_NOTE), _fb("f-pc-2", "AAA", D[30], note="阶跃后回撤太多"))
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["f-pc-1"],
         "state": f"noted 2026-11-20 读法（会话读出）：f-pc-1/3 #{good} 读作：照派发第 2 种读"
                  "；2026-11-20 读法（会话读出）：f-pc-1/1 #abcdef 读作：「机构吸筹不足」是理由，不译成条件"}]})
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    sec = _section(_digest(env, name="p/2026-11-22-1.json"), "issue")
    assert "- note（3 行，每一行在处理清单里都要有去处，写 `line:f-pc-1/<行号>`）：" in sec
    assert "  - 第 2 行 > 2. 2023-01-05→2023-01-13 阶跃上涨耗时较久" in sec
    assert "- note：\n  > 阶跃后回撤太多" in sec
    stale = sec.split("读法过时")[1]
    assert "2026-11-20 记的 f-pc-1 第 1 行读法：这一行现在是「1. old_plat" in stale and "第 3 行读法" not in stale


def test_digest_flags_stale_readings_on_samples(env):
    """样本 note 上记的读法同样比对指纹:那一行改过字的,摘要「样本」一节在那张样本下点出「读法过时」;没改的不点。"""
    smp = _sample("s-pc-3", "AAA", D[30])
    smp["value"]["note"] = "放量突破\n站稳三天"
    good = plan_marks.line_mark("放量突破")
    _save(env, _pat(), smp)
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["s-pc-3"],
         "state": f"noted 2026-11-20 读法（会话读出）：s-pc-3/1 #{good} 读作：放量按量比读"
                  "；2026-11-20 读法（会话读出）：s-pc-3/2 #abcdef 读作：「站稳」按收盘读"}]})
    env.app.buys = {"AAA": _buys({D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    sec = _section(_digest(env, name="p/2026-11-22-1.json"), "样本")
    assert "  - 读法过时" in sec and "s-pc-3 第 2 行读法：这一行现在是「站稳三天」" in sec and "第 1 行读法" not in sec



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
    m1, m2 = plan_marks.line_mark("阶跃后企稳才买"), plan_marks.line_mark("回撤太大")
    m3 = plan_marks.line_mark("企稳后放量")
    env.write_mapping(session={"conditions": [
        {"where": "none", "from": ["f-pc-1", "s-pc-3"],
         "state": f"noted 2026-11-20 读法（会话读出）：f-pc-1/1 #{m1} 读作：企稳按收盘读"
                  f"；2026-11-20 读法（会话读出）：f-pc-1/2 #{m2} 读作：回撤按收盘读"
                  f"；2026-11-20 读法（会话读出）：s-pc-3/1 #{m3} 读作：放量按量比读"}]})
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}
    _round(env, "2026-11-22-1.json")
    digest = _digest(env, name="p/2026-11-22-1.json")
    stale = _section(digest, "issue").split("读法过时")[1]
    assert "f-pc-1 第 2 行读法：这一行现在是「回撤太多」" in stale and "第 1 行读法" not in stale
    assert "读法过时" not in _section(digest, "样本")


# ───────────────────────── K1:一行一行写的记录与切法记录(票 21) ─────────────────────────

GOVX = [{"atom": "持续阴跌"}, "、", {"atom": "回吐比例过大"}, "，坐实派发"]


def _k1(env, *ops, buys=None, definition=None):
    """一轮:p 的定义(缺省 _pat 的,给了 definition 就用它)加上 ops;买点缺省 AAA 买 D[20]。返回 round 文件。"""
    _save(env, _pat() if definition is None else _pat(definition=definition), *ops)
    env.write_mapping()
    env.app.buys = buys or {"AAA": _buys({D[19]: [D[20]]})}
    return _round(env, "2026-11-30-1.json")


def _plan_ok(env, R, text):
    _write_plan(R, text)
    return rc.check_plan("p", R, cfg=env.cfg, registry=env.registry)


def _feat(fid, name, **extra):
    return _op("feature", fid, {"id": fid, "name": name, **extra})


K1_FEATURES = [_feat("w-pc-11", "持续阴跌"), _feat("w-pc-12", "回吐比例过大"), _feat("w-pc-14", "耗时较久")]


def test_k1_govx_mentions_and_the_words_outside_them(env):
    """K1 的单位是句和引用(feature-unification spec 第 11 节 R6;原子反馈 spec 第 13 节 GOVX 那一行):「【持续阴跌】、
    【回吐比例过大】，坐实派发」这一行,清单只覆盖两处引用时不过、指出引用之外的「坐实派发」没有去处;再覆盖这一行引用之外
    的字(text:)后通过。有了「派发」这个特征,「坐实派发」里的派发是自动匹配上的一处引用,同样要有去处,引用之外的字只剩
    「坐实」。"""
    R = _k1(env, *K1_FEATURES, _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line(*GOVX)]))
    two = "mention:f-pc-1/1/1 mention:f-pc-1/1/2"
    out = _plan_ok(env, R, _plan(sec1=f"1. 两处引用\n<!-- @covers 1: f-pc-1 {two} -->"))
    assert len(out.problems) == 1, out.problems
    assert "第 1 行「持续阴跌、回吐比例过大，坐实派发」里引用之外的字「、，坐实派发」" in out.problems[0]
    assert "@covers 写了 text:f-pc-1/1" in out.problems[0]
    out = _plan_ok(env, R, _plan(sec1=f"1. 两处引用\n<!-- @covers 1: f-pc-1 {two} -->",
                                 sec2="2. 坐实派发\n<!-- @covers 2: text:f-pc-1/1 -->\n<!-- @defer 2: 下一轮 -->"))
    assert out.ok, out.problems


def test_k1_auto_matched_mention_needs_a_place_too(env):
    """有了「派发」这个特征,GOVX 那一行「坐实派发」里的派发是自动匹配上的第 3 处引用:同样要有去处(逐处 mention:,或
    派发的 feature-group:),引用之外的字只剩「、，坐实」(R6:自动匹配也要去处)。"""
    two = "mention:f-pc-1/1/1 mention:f-pc-1/1/2"
    R = _k1(env, *K1_FEATURES, _feat("w-pc-13", "派发"), _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line(*GOVX)]))
    out = _plan_ok(env, R, _plan(sec1=f"1. 两处引用\n<!-- @covers 1: f-pc-1 {two} text:f-pc-1/1 -->"))
    assert [p.split(":没有去处")[0] for p in out.problems] == [
        "反馈 f-pc-1(AAA 2024-01-25～2024-01-31)第 1 行「持续阴跌、回吐比例过大，坐实派发」的第 3 处引用「派发」"
        "(自动匹配,w-pc-13)"], out.problems
    assert _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: f-pc-1 {two} feature-group:w-pc-13 "
                                       "text:f-pc-1/1 -->")).ok
    lines = _section(_digest(env, name="p/2026-11-30-1.json"), "逐行的行首")
    assert ("  - 引用：1「持续阴跌」（主动引用，`w-pc-11`）、2「回吐比例过大」（主动引用，`w-pc-12`）、"
            "3「派发」（自动匹配，`w-pc-13`）；引用之外的字：「、，坐实」") in lines
    out = _plan_ok(env, R, _plan(sec1="1. 全部\n<!-- @covers 1: f-pc-1 mention:f-pc-1/1/1 mention:f-pc-1/1/2 "
                                      "mention:f-pc-1/1/3 text:f-pc-1/1 -->"))
    assert out.ok, out.problems


def test_k1_whole_line_covered_is_not_enough_for_mentions(env):
    """「这一行被覆盖」不放行引用:只写 text: 时两处引用各报一句,说明可以用 feature-group: 一次覆盖。只剩标点的引用之外
    的字不要去处;一行一行写的记录写 line: 报对不上。"""
    R = _k1(env, *K1_FEATURES,
            _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line(*GOVX), _line({"atom": "耗时较久"}, "。")]))
    out = _plan_ok(env, R, _plan(sec1="1. 一句\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 line:f-pc-1/2 -->"))
    assert any("第 1 处引用「持续阴跌」(主动引用,w-pc-11)" in p
               and "mention:f-pc-1/1/1(或一次覆盖这个特征全部各处的 feature-group:w-pc-11)" in p
               for p in out.problems), out.problems
    assert any("第 2 处引用「回吐比例过大」" in p for p in out.problems)
    assert any("第 2 行「耗时较久。」的第 1 处引用「耗时较久」" in p for p in out.problems)
    assert not any("text:f-pc-1/2" in p and "没有去处" in p for p in out.problems)
    assert any(p.startswith("清单第 1 条的 line:f-pc-1/2 对不上:f-pc-1 是一行一行写的") for p in out.problems)
    assert len(out.problems) == 4


def test_k1_feature_group_covers_every_place_in_the_round(env):
    """feature-group:<特征编号> 一次覆盖这一轮里这个特征被引用的全部各处(两条反馈、正样本里的,主动引用和自动匹配都算);
    各处各算,没写组就每处一个 mention:。清单里写的 mention: 指的那一处认出的引用里没有、feature-group: 指的特征这一轮
    没被引用或没有这个特征,报对不上(会话不自己加引用,R9)。"""
    smp = _sample("s-pc-3", "AAA", D[30])
    smp["value"].update(note="持续阴跌", lines=[_line({"atom": "持续阴跌"})])
    R = _k1(env, *K1_FEATURES, _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line({"atom": "持续阴跌"})]),
            _lines_fb("f-pc-2", "AAA", D[40], D[41], [_line("持续阴跌")]), smp,
            buys={"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})})
    # w-pc-11:正样本原话里引用了持续阴跌,它进「还没对到 node 的特征」——那是另一项去处,顶替不了各处引用
    out = _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 w-pc-11 mention:f-pc-1/1/1 -->"))
    assert sorted(p.split("第 1 行")[0] for p in out.problems) == ["反馈 f-pc-2(AAA 2024-02-26～2024-02-27)",
                                                                  "正样本 s-pc-3(AAA 2024-02-12)"], out.problems
    assert "(自动匹配,w-pc-11)" in next(p for p in out.problems if "f-pc-2" in p)
    assert _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 w-pc-11 feature-group:w-pc-11 -->")).ok
    out = _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 w-pc-11 feature-group:w-pc-11 "
                                      "feature-group:w-pc-12 feature-group:w-pc-99 mention:f-pc-1/1/2 "
                                      "mention:f-pc-1/2/1 -->"))
    assert [p.split(";会话不自己加引用")[0] for p in out.problems] == [
        "清单第 1 条的 feature-group:w-pc-12 对不上:这一轮 feedback、盲看标记、positive sample 的原话里没有哪一处"
        "引用了特征 w-pc-12(认法和页面画线同一条)",
        "清单第 1 条的 feature-group:w-pc-99 对不上:这一轮 feedback、盲看标记、positive sample 的原话里没有哪一处"
        "引用了特征 w-pc-99(认法和页面画线同一条)",
        "清单第 1 条的 mention:f-pc-1/1/2 对不上:f-pc-1 第 1 行没有第 2 处引用(认出的是:第 1 处「持续阴跌」"
        "(主动引用,w-pc-11))",
        "清单第 1 条的 mention:f-pc-1/2/1 对不上:f-pc-1 没有第 2 行(它有 1 行)"], out.problems


def test_k1_session_does_not_add_mentions(env):
    """会话不自己加引用(R9):「企稳了才买」里没有认出的引用(特征叫「稳定」),清单写这一处是一处引用(mention:)、或拿
    「稳定」的特征组去覆盖它(稳定这一轮哪儿都没被引用),都拦;正文写「我觉得这句说的是稳定，但没算成引用它」、这一句用
    text: 给去处,放行。"""
    R = _k1(env, _feat("w-pc-21", "稳定"), _lines_fb("f-pc-5", "AAA", D[18], D[22], [_line("企稳了才买")]))
    out = _plan_ok(env, R, _plan(sec1="1. 企稳就是稳定\n<!-- @covers 1: f-pc-5 mention:f-pc-5/1/1 -->"))
    assert any(p.startswith("清单第 1 条的 mention:f-pc-5/1/1 对不上:f-pc-5 第 1 行没有第 1 处引用(认出的是:一处都没有)")
               and "我觉得这句说的是 X,但没算成引用它" in p for p in out.problems), out.problems
    out = _plan_ok(env, R, _plan(sec1="1. 企稳就是稳定\n<!-- @covers 1: f-pc-5 feature-group:w-pc-21 text:f-pc-5/1 -->"))
    assert len(out.problems) == 1 and "feature-group:w-pc-21 对不上" in out.problems[0], out.problems
    ok = _plan_ok(env, R, _plan(sec1="1. 企稳了才买：我觉得这句说的是稳定，但没算成引用它\n"
                                     "<!-- @covers 1: f-pc-5 text:f-pc-5/1 -->"))
    assert ok.ok, ok.problems


def test_k1_unlinked_mentions_need_places_one_by_one(env):
    """没接上的主动引用(还没有特征记录的)没有特征编号:照样要有去处,只能逐处写 mention:,不走特征组;漏了就拦。"""
    R = _k1(env, _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line({"atom": "持续阴跌"}, "之后")]))
    out = _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 -->"))
    assert len(out.problems) == 1, out.problems
    assert "第 1 处引用「持续阴跌」(主动引用,没接上特征)" in out.problems[0]
    assert "mention:f-pc-1/1/1(没接上的主动引用没有特征编号,只能逐处写)" in out.problems[0]
    assert _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 mention:f-pc-1/1/1 -->")).ok


def test_k1_exits_and_other_records_need_no_mention_places(env):
    """退出的一处不要去处(退出的字算引用之外的字,照常要 text:);自动匹配关着的特征没标的字不是引用;pattern 定义、
    特征定义、框的 note 里的引用不要去处(R6、D28)。"""
    box = _op("box", "b-pc-4", {"id": "b-pc-4", "symbol": "AAA", "feature": None, "start": D[5], "end": D[10],
                                "note": "持续阴跌不够"})
    smp = _sample("s-pc-3", "AAA", D[30])
    smp["value"].update(members=["b-pc-4"])
    R = _k1(env, *K1_FEATURES, _feat("w-pc-15", "放量", auto_match=False),
            _feat("w-pc-16", "企稳", definition="持续阴跌之后走平"), box, smp,
            _lines_fb("f-pc-1", "AAA", D[18], D[22], [_line({"exit": "持续阴跌", "prior": "atom"}, "之后放量")]),
            buys={"AAA": _buys({D[19]: [D[20]], D[29]: [D[30]]})}, definition="持续阴跌之后企稳")
    out = _plan_ok(env, R, _plan(sec1="1. 全部\n<!-- @covers 1: f-pc-1 s-pc-3 w-pc-11 w-pc-16 text:f-pc-1/1 -->"))
    assert out.ok, out.problems
    out = _plan_ok(env, R, _plan(sec1="1. 全部\n<!-- @covers 1: f-pc-1 s-pc-3 w-pc-11 w-pc-16 mention:f-pc-1/1/1 -->"))
    assert any("mention:f-pc-1/1/1 对不上" in p for p in out.problems) and any("text:f-pc-1/1" in p for p in out.problems)


def test_k1_shared_line_words_need_one_place(env):
    """共享的一行(行上同一个共享标识)原话相同:引用之外的字写其中任一处的 text: 就算;引用各处各算。"""
    shared = _line({"atom": "持续阴跌"}, "之后才买", issue="i-pc-9")
    R = _k1(env, *K1_FEATURES, _lines_fb("f-pc-1", "AAA", D[18], D[22], [shared]),
            _lines_fb("f-pc-2", "AAA", D[40], D[40], [shared], target="point"))
    out = _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 feature-group:w-pc-11 -->"))
    assert len(out.problems) == 1 and "共享的一行,还有 f-pc-2/1" in out.problems[0], out.problems
    assert _plan_ok(env, R, _plan(sec1="1. 阴跌\n<!-- @covers 1: f-pc-1 f-pc-2 feature-group:w-pc-11 "
                                       "text:f-pc-2/1 -->")).ok


def test_k1_positive_and_blind_notes_need_places_negative_do_not(env):
    """正样本 note、盲看理由同样按句核(spec 第 8 节末条):单行旧 note 由记录编号覆盖、多行逐行 line:、一行一行写的按
    引用与引用之外的字;负样本的 note 不要求。"""
    pos1, pos2, neg = _sample("s-pc-3", "AAA", D[30]), _sample("s-pc-4", "AAA", D[31]), _sample("s-pc-5", "AAA", D[32], "neg")
    pos1["value"]["note"] = "放量突破"
    pos2["value"].update(note="站稳三天", lines=[_line("站稳三天")])
    neg["value"]["note"] = "回撤太深\n量缩"
    blind = _fb("f-pc-6", "AAA", D[40], source="random", answer="neg", note="跌回来了\n没放量")
    R = _k1(env, pos1, pos2, neg, blind, buys={"AAA": _buys({D[29]: [D[30], D[31]]})})
    out = _plan_ok(env, R, _plan(sec1="1. 空\n<!-- @covers 1: s-pc-5 -->"))
    whys = sorted(p.split(":没有去处")[0] for p in out.problems)
    assert whys == ["正样本 s-pc-3(AAA 2024-02-12)note「放量突破」",
                    "正样本 s-pc-4(AAA 2024-02-13)第 1 行「站稳三天」里引用之外的字「站稳三天」",
                    "盲看标记 f-pc-6(AAA 2024-02-26)note 第 1 行「跌回来了」",
                    "盲看标记 f-pc-6(AAA 2024-02-26)note 第 2 行「没放量」"], out.problems
    assert _plan_ok(env, R, _plan(sec1="1. 全部\n<!-- @covers 1: s-pc-5 s-pc-3 text:s-pc-4/1 line:f-pc-6/1 "
                                       "line:f-pc-6/2 -->")).ok


def _jz_cut(env, *, stretch=None):
    """JZ 那种(spec 第 13 节「会话照结构读」):f-pc-1 的一行挂阶跃,行首把阶跃拨成 D[11]～D[19](app 切成 D[10]～D[17]),
    存成切法记录 c-pc-2;另有不挂反馈、不挂样本的否认 c-pc-3(BBB)与补认 c-pc-4。stretch 给了就在这一行挂上现象时段。"""
    step = ("step", [(D[10], D[17])], {"ref": [D[10], D[10]], "seen_from": "hit"})
    return _k1(env, _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line("阶跃上涨耗时较久", nodes=[step], stretch=stretch)],
                              target="point", reference=_ref(D[10])),
               _cut("c-pc-2", "AAA", [(D[10], D[17])], start=D[11], end=D[19], ref=[D[10], D[10]]),
               _cut("c-pc-3", "BBB", [(D[50], D[53])], deny=True),
               _cut("c-pc-4", "BBB", [], add=True, start=D[60], end=D[62]),
               buys={"AAA": _buys({D[10]: [D[20]]}), "BBB": _buys({})})


def test_k1_every_cut_record_needs_a_place(env):
    """JZ 那种:行首拨过的阶跃是一份切法记录,它没有去处就拦(按 app 切法量、不提他的切法,首先是这份记录没落到任何
    一条);不挂反馈、不挂样本的否认、补认同样要有。前缀要和记录的种类对上。"""
    R = _jz_cut(env)
    out = _plan_ok(env, R, _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 -->"))
    assert sorted(p.split(":没有去处")[0] for p in out.problems) == [
        f"切法记录 c-pc-2(AAA `step` 你的段 {D[11]}～{D[19]})", f"切法记录 c-pc-3(BBB `step` 否认 {D[50]}～{D[53]})",
        f"切法记录 c-pc-4(BBB `step` 补认 {D[60]}～{D[62]})"], out.problems
    out = _plan_ok(env, R, _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 cut:c-pc-2 cut:c-pc-3 -->",
                                 sec3="2. 否认补认\n<!-- @covers 2: deny:c-pc-3 add:c-pc-4 -->"))
    assert out.problems == ["清单第 1 条的 cut:c-pc-3 对不上:c-pc-3 是否认,写 deny:c-pc-3"]
    assert _plan_ok(env, R, _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 cut:c-pc-2 -->",
                                  sec3="2. 否认补认\n<!-- @covers 2: deny:c-pc-3 add:c-pc-4 -->")).ok


def test_k1_stretch_needs_a_place_and_is_not_a_cut(env):
    """现象时段(07-28→08-10 那种盖住阶跃大半、两头和 app 不同)要有去处,但不当切法:放在第一段就过,不要求进第二段。"""
    R = _jz_cut(env, stretch={"start": D[12], "end": D[22]})
    base = "f-pc-1 text:f-pc-1/1 cut:c-pc-2 deny:c-pc-3 add:c-pc-4"
    out = _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: {base} -->"))
    assert len(out.problems) == 1 and f"第 1 行的现象时段 {D[12]}～{D[22]}" in out.problems[0], out.problems
    assert "@covers 写了 stretch:f-pc-1/1" in out.problems[0]
    assert _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: {base} stretch:f-pc-1/1 -->")).ok
    out = _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: {base} stretch:f-pc-1/1 stretch:f-pc-1/2 -->"))
    assert out.problems == ["清单第 1 条的 stretch:f-pc-1/2 对不上:f-pc-1 没有第 2 行(它有 1 行)"]


# ───────────────────────── 自查 ─────────────────────────

def _passing(*_):
    return True, "1 passed"


def test_self_check_all_pass_and_each_failure(one):
    env, R = one.env, one.R
    looked = []

    def look(app, sym, day):
        looked.append((app, sym, day))
        return True, "ok"
    _write_plan(R, _plan(sec3="1. 特征不对\n<!-- @covers 1: w-pc-5 -->"))
    out = rc.self_check("p", R, run_tests=_passing, run_look=look, cfg=env.cfg, registry=env.registry)
    assert out.ok, out.problems
    assert looked == [("bo_only", "AAA", D[10])]                 # 挑一张 app 买到了的正样本
    out = rc.self_check("p", R, run_tests=lambda d: (False, "E   assert 1 == 2\n1 failed"), run_look=look,
                        cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "app 的测试没过(tests/path2_apps/bo_only)" in out.problems[0] and "1 failed" in out.problems[0]
    out = rc.self_check("p", R, run_tests=_passing, run_look=lambda *a: (False, "KeyError: 'x'"),
                        cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "看图脚本在 AAA" in out.problems[0]
    _write_plan(R, _plan(sec1="1. 特征打算对到 bo\n<!-- @covers 1: w-pc-5 -->"))
    out = rc.self_check("p", R, run_tests=_passing, run_look=look, cfg=env.cfg, registry=env.registry)
    assert len(out.problems) == 1 and "特征 w-pc-5(底部平稳)还没对到 node" in out.problems[0]


def test_self_check_mapping_and_registration(one):
    env, R = one.env, one.R
    _mp().write_text(_mp().read_text(encoding="utf-8").replace("reference: bo", "reference: nope"), encoding="utf-8")
    out = rc.self_check("p", R, run_tests=_passing, run_look=_passing, cfg=env.cfg, registry=env.registry)
    assert any("mapping.yaml 有问题" in p for p in out.problems)
    env.write_mapping(pattern="q")
    out = rc.self_check("p", R, run_tests=_passing, run_look=_passing, cfg=env.cfg, registry=env.registry)
    assert out.problems == ["没有已注册的 app 写 pattern p(app 没注册上,或 mapping.yaml 读不出):跑 round_state.py 看总览"]


# ───────────────────────── 走完 ─────────────────────────

GOOD_TAIL = "\n## 这一版按清单做了什么\n\n1. 改了。\n2. 你选了先放着。\n\n## 这一版的 invalidation\n\n- 没有。\n\n" \
            "## 下一轮要问你的\n\n- 清单第 2 条：再问一次。\n"
FIN_PLAN = _plan(sec1="1. 改\n<!-- @covers 1: f-pc-1 -->",
                 sec2="2. 逐天\n<!-- @covers 2: f-pc-2 -->\n<!-- @defer 2: 题数满了 -->")


@pytest.fixture
def fin(env):
    """一轮,改完之后:f-pc-1 还在买(挂 unhandled),f-pc-2 不买了(没标签)。快照已写进会话段,清单、草稿都齐。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20]), _fb("f-pc-2", "AAA", D[40]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]], D[39]: [D[40]]})}
    R = _round(env, "2026-11-18-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    session = {"snapshot": snap, "tags": {"f-pc-1": "unhandled"}}
    env.write_mapping(session=session)
    _write_plan(R, FIN_PLAN)
    rc.draft_path(R).write_text(NEW + GOOD_TAIL, encoding="utf-8")
    return SimpleNamespace(R=R, env=env, session=session, snap=snap)


def _finish(fin, **kw):
    return rc.finish("p", fin.R, cfg=fin.env.cfg, registry=fin.env.registry, **kw)


def test_finish_passes_saves_report_and_removes_draft(fin):
    out = _finish(fin)
    assert out.ok, out.problems
    assert out.saved == rc.report_path(fin.R) and out.saved.read_text(encoding="utf-8") == NEW + GOOD_TAIL
    assert not rc.draft_path(fin.R).exists()
    rc.draft_path(fin.R).write_text("另一份草稿", encoding="utf-8")
    again = _finish(fin)                       # 报告已经存在:这一轮已经走完,什么都不查、不改
    assert again.already == rc.report_path(fin.R) and again.ok and again.saved is None
    assert rc.report_path(fin.R).read_text(encoding="utf-8") == NEW + GOOD_TAIL
    assert rc.draft_path(fin.R).read_text(encoding="utf-8") == "另一份草稿"


def test_amend_checks_the_saved_report_and_needs_a_correction(fin):
    """封存之后的更正:核的是已存下的报告,只核更正可能弄坏的几项(有「更正：」、写了「更正：」的行没有内部编号、
    mention: 对得上);不跑清单检查、不跑 app、不比快照;下一轮定格之后不改旧报告;不存档、不改文件。"""
    with pytest.raises(rc.CheckError, match="还没有存下的报告"):
        rc.finish("p", fin.R, cfg=fin.env.cfg, registry=fin.env.registry, amend=True)
    assert _finish(fin).ok
    amend = lambda: rc.finish("p", fin.R, cfg=fin.env.cfg, registry=fin.env.registry, amend=True)  # noqa: E731
    out = amend()
    assert out.problems == ["报告里没有「更正：」:改了哪里就在那里写「更正：…」,不悄悄覆盖"]
    report = rc.report_path(fin.R)
    report.write_text(NEW + GOOD_TAIL.replace("1. 改了。", "1. 改了。更正：上一版写成了 07-21，实为 07-24。"),
                      encoding="utf-8")
    out = amend()
    assert out.ok and out.saved is None and out.already is None
    good = report.read_text(encoding="utf-8")
    report.write_text(good.replace("更正：上一版写成了 07-21", "更正：f-pc-1 上一版写成了 07-21"), encoding="utf-8")
    assert any("内部编号" in x and "f-pc-1" in x for x in amend().problems)        # 更正写进了内部编号:拦
    report.write_text(good.replace("2. 延到下一轮。", "2. 延到下一轮（f-pc-2）。"), encoding="utf-8")
    assert amend().ok                                       # 别处正文里的编号不倒查:只查写了「更正：」的行
    report.write_text(good, encoding="utf-8")
    for f in before_asking.factcheck_files(fin.R):                                   # 封存之后才加的规矩不倒查
        f.unlink()
    fin.env.write_mapping(session={**fin.session, "snapshot": {"seen": {"pc": 0}, "samples": []}})   # 账本已往前走
    fin.env.app.buys = {}                                                            # app 也改过
    assert amend().ok
    nxt = _round(fin.env, "2026-11-19-1.json")                                       # 下一轮定格了:不改旧报告
    out = amend()
    assert out.problems == [f"这一轮之后已经定格了新的一轮({nxt.name}):不改旧报告;更正写进新一轮报告「这一版按清单做了什么」"
                            "里单列的一条「上一份报告的更正」,账本照样接着写一句"]


def test_session_sections_carry_no_inner_ids_outside_comments():
    text = ("# r\n## ① 反馈的状态\n- AAA（f-pc-1）脚本写的节不管\n## 这一版按清单做了什么\n"
            "1. 「追高了」：改了 plateau.no_dump，见 AF-V1（f-pc-2）\n## 引用读成了什么\n"
            "- 「没有放量」（AAA 2025-01-02）<!-- mention:f-pc-9/1/1 -->\n## 下一轮要问你的\n- 清单第 2 条：再问\n")
    probs = rc.session_text_problems(text, wheres=["plateau.no_dump", "plateau.no"])
    assert probs == ["「这一版按清单做了什么」正文里有内部编号或条件名:AF-V1、f-pc-2、plateau.no_dump"
                     "(用原话、股票 + 日期和用户的词指代;给检查核的 mention: 编号写进 <!-- … -->)"]


def test_cut_only_round_plan_passes_plan_and_finish(env):
    """只改切法的一轮(SKILL「转给别的 skill」改切法那一行):清单照写——第一段是那行改切法的 pending,其余摘要条目进
    第三段写「这一轮只改切法」,检查要求进第二段的(遗留题、逐天题)进第二段写 @defer。出题前的检查只要第一段那一条的
    核对(延到下一轮的逐天题不判读),完整检查和走完都过得去。账本里那一行是在 <node>.cut 上接着写成 pending 的;清单
    要写 <!-- @only cut -->;走完前那一行要接着写「第 N 轮实施」、开头词换掉,下一轮开头才回到普通的一轮。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-2", "AAA", D[40]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[15]], D[39]: [D[40]]})}
    _round(env, "2026-12-11-1.json", report=NEW + "\n## 下一轮要问你的\n\n1. 甲\n")
    cond = {"where": "bo.cut", "from": ["f-pc-1"], "state": "from_choice 2026-12-11 切法题：用户定为改切法"}
    env.write_mapping(session={"conditions": [cond]})
    L.append_condition(_mp(), "这一轮不改认法，下一轮开头改切法", where="bo.cut", head="pending", date="2026-12-11")
    R = _round(env, "2026-12-12-1.json")
    _write_plan(R, "<!-- @only cut -->\n" + _plan(sec1="1. 改切法（你上一轮选的）\n<!-- @covers 1: pending:bo.cut -->",
                         sec2="2. 甲\n<!-- @covers 2: legacy:1 -->\n<!-- @defer 2: 这一轮只改切法 -->\n"
                              "3. 逐天\n<!-- @covers 3: f-pc-1 unjudged:f-pc-1 -->\n<!-- @defer 3: 这一轮只改切法 -->",
                         sec3="4. 其余：这一轮只改切法，下一轮照新切法处理\n<!-- @covers 4: f-pc-2 -->"), sidecars=False)
    kw = {"cfg": env.cfg, "registry": env.registry}
    before = rc.check_plan("p", R, before_answers=True, **kw)
    assert before.problems == ["还没有事实核对结果(2026-12-12-1.factcheck*.md):清单第 1 条要先核对再出题"]
    _factcheck_ok(R)
    assert rc.check_plan("p", R, before_answers=True, **kw).ok
    assert rc.check_plan("p", R, **kw).ok
    text = plan_marks.plan_path(R).read_text(encoding="utf-8")
    _write_plan(R, text.replace("<!-- @covers 1: pending:bo.cut -->", "<!-- @covers 1: f-pc-2 -->"))
    assert any("pending:bo.cut" in x for x in rc.check_plan("p", R, **kw).problems)    # 那行 pending 要有去处
    _write_plan(R, text.replace("<!-- @only cut -->\n", ""))
    assert any("清单开头写 <!-- @only cut -->" in x for x in rc.check_plan("p", R, **kw).problems)   # 漏写 @only
    _write_plan(R, text)
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    session = yaml.safe_load(_mp().read_text(encoding="utf-8"))["session"]
    env.write_mapping(session={**session, "snapshot": snap, "tags": {"f-pc-2": "unhandled"}})
    rc.draft_path(R).write_text(NEW + "\n## 这一版按清单做了什么\n\n1. 改了切法。\n2. 延到下一轮。\n3. 延到下一轮。\n"
                                "4. 这一轮不改。\n\n## 这一版的 invalidation\n\n- 没有。\n\n## 下一轮要问你的\n\n"
                                "- 清单第 2 条：甲。\n- 清单第 3 条：逐天。\n", encoding="utf-8")
    assert any("开头词还是 pending" in x for x in rc.finish("p", R, save=False, **kw).problems)   # 还没记实施
    L.append_condition(_mp(), "第 2 轮实施", where="bo.cut", head="from_choice", date="2026-12-12")
    out = rc.finish("p", R, **kw)
    assert out.ok, out.problems
    assert _open(env).conclusion.startswith("新开一轮：先记开轮")       # 实施了:下一轮是普通的一轮


def test_finish_refuses_without_draft(fin):
    rc.draft_path(fin.R).unlink()
    with pytest.raises(rc.CheckError, match="还没有报告草稿 2026-11-18-1.report.draft.md"):
        _finish(fin)


def _fails(fin, *words):
    out = _finish(fin)
    assert not out.ok and out.saved is None and rc.draft_path(fin.R).exists() and not rc.report_path(fin.R).exists()
    for w in words:
        assert any(w in p for p in out.problems), (w, out.problems)
    return out


def test_finish_snapshot_must_be_written(fin):
    fin.env.write_mapping(session={**fin.session, "snapshot": {"seen": {"pc": 0}, "samples": []}})
    _fails(fin, "会话段里的快照不是这一轮定格那份")


def test_finish_matched_needs_a_tag(fin):
    fin.env.write_mapping(session={"snapshot": fin.snap})
    _fails(fin, "反馈 f-pc-1(AAA ", "还在买(1 天),没挂原因标签")


def test_finish_unmatched_must_not_keep_a_tag(fin):
    fin.env.write_mapping(session={**fin.session, "tags": {"f-pc-1": "unhandled", "f-pc-2": "hindsight"}})
    _fails(fin, "反馈 f-pc-2", "已经不买了,却还挂着 `hindsight`:要去掉")
    fin.env.write_mapping(session={**fin.session, "tags": {"f-pc-1": "unhandled", "f-pc-2": "redefined"},
                                   "conditions": [{"where": "none", "from": ["f-pc-2"],
                                                   "state": "noted 2026-11-18 用户同意不再作数（f-pc-2）：「不算了」"}]})
    assert _finish(fin).ok


def test_finish_unjudged_must_not_keep_a_tag(env):
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[15]]})}
    R = _round(env, "2026-11-18-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap, "tags": {"f-pc-1": "unhandled"}})
    rc.draft_path(R).write_text(NEW + GOOD_TAIL.replace("2. 你选了先放着。\n", "").replace("- 清单第 2 条：再问一次。", "没有。"),
                                encoding="utf-8")
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert any("同一次形状上还有没评的日子,却还挂着 `unhandled`" in p for p in out.problems), out.problems


def test_finish_lost_needs_tag_or_explanation(env):
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], D[21], target="family", family_start=D[10], reference=_ref(D[10])),
          _fb("f-pc-11", "AAA", D[60]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[30]: [D[31]]})}            # 基准 event 和存下的 D[10] 不共用 K 线:lost
    R = _round(env, "2026-11-18-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap})
    _write_plan(R, _plan(sec3="1. 照旧\n<!-- @covers 1: f-pc-1 f-pc-11 -->"))
    head = "基准 node 对不上的反馈（页面上显示成 `unmatched`），每条请交代一句是改好了、还是认法变了：\n"
    tail = GOOD_TAIL.replace("1. 改了。\n2. 你选了先放着。\n", "1. 照旧。\n").replace("- 清单第 2 条：再问一次。", "没有。")
    rc.draft_path(R).write_text(NEW + head + "- [AAA](x)（f-pc-11）：改好了\n\n" + tail, encoding="utf-8")
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry, save=False)
    assert any("反馈 f-pc-1(" in p and "它那一行还没交代" in p for p in out.problems)   # f-pc-11 那行不算点到 f-pc-1
    rc.draft_path(R).write_text(NEW + head + "- [AAA](x)（f-pc-1）：改好了——这一族不再买\n\n" + tail, encoding="utf-8")
    assert rc.finish("p", R, cfg=env.cfg, registry=env.registry, save=False).ok
    # 段里空了一行、后面还有一条:照样认得出(那一段到下一段的段首或下一个标题为止)
    rc.draft_path(R).write_text(NEW + head + "- [AAA](x)（f-pc-11）：改好了\n  - 05-08：离范围 3 根\n\n"
                                "- [AAA](x)（f-pc-1）：改好了\n\n还没评的日子：……\n- （f-pc-1）（待定）\n\n" + tail,
                                encoding="utf-8")
    assert rc.finish("p", R, cfg=env.cfg, registry=env.registry, save=False).ok
    rc.draft_path(R).write_text(NEW + head + "- [AAA](x)（f-pc-1）：（待填：改好了 / 认法变了）\n\n" + tail, encoding="utf-8")
    env.write_mapping(session={"snapshot": snap, "tags": {"f-pc-1": "unhandled"}})
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry, save=False)
    assert [p for p in out.problems if "f-pc-1" in p] == [] and any("还有「待填」" in p for p in out.problems)


def test_finish_mapping_and_session_must_be_readable(fin):
    _mp().write_text(_mp().read_text(encoding="utf-8").replace("reference: bo", "reference: nope"), encoding="utf-8")
    _fails(fin, "mapping.yaml 有问题(compare 用不了)", "没写基准 node")
    fin.env.write_mapping(session={**fin.session, "tags": {"f-pc-1": "bogus"}})
    _fails(fin, "mapping.yaml 的会话段读不出", "会话段里的快照不是这一轮定格那份")


def test_finish_needs_a_plan(fin):
    """每轮都要有处理清单:没有就不过,报告不存。"""
    plan_marks.plan_path(fin.R).unlink()
    _fails(fin, "还没有处理清单 2026-11-18-1.plan.md")


def test_finish_includes_plan_check(env):
    """清单漏了上一份报告留下的遗留题:漏项检查不过,走完也不过。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20]))
    env.write_mapping()
    env.app.buys = BUYING
    _round(env, "2026-11-16-1.json", report=NEW + "\n## 下一轮要问你的\n\n1. 甲\n2. 乙\n")
    R = _round(env, "2026-11-17-1.json")
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"],
                               "tags": {"f-pc-1": "unhandled"}})
    _write_plan(R, _plan(sec3="1. 照旧\n<!-- @covers 1: f-pc-1 -->"))
    rc.draft_path(R).write_text(NEW + "\n## 这一版按清单做了什么\n\n1. 照旧。\n\n## 这一版的 invalidation\n\n- 没有。\n\n"
                                "## 下一轮要问你的\n\n没有。\n", encoding="utf-8")
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert not out.ok and out.saved is None and any("legacy:1" in p for p in out.problems)


def test_finish_needs_every_line_of_an_old_note(env):
    """走完照样逐行核旧反馈的多行 note:缺一行不过、什么都不存;补齐那一行通过,报告存下。"""
    _save(env, _pat(), _fb("f-pc-1", "AAA", D[20], note=JZ_NOTE))
    env.write_mapping()
    env.app.buys = BUYING
    R = _round(env, "2026-11-22-1.json")
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"],
                               "tags": {"f-pc-1": "unhandled"}})
    rc.draft_path(R).write_text(NEW + "\n## 这一版按清单做了什么\n\n1. 照旧。\n\n## 这一版的 invalidation\n\n- 没有。\n\n"
                                "## 下一轮要问你的\n\n没有。\n", encoding="utf-8")
    _write_plan(R, _plan(sec3="1. 照旧\n<!-- @covers 1: f-pc-1 line:f-pc-1/1 line:f-pc-1/3 -->"))
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert not out.ok and out.saved is None and any("line:f-pc-1/2" in p for p in out.problems)
    _write_plan(R, _plan(sec3="1. 照旧\n<!-- @covers 1: f-pc-1 line:f-pc-1/1 line:f-pc-1/2 line:f-pc-1/3 -->"))
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert out.ok, out.problems
    assert out.saved == rc.report_path(R)


def test_finish_first_version_after_no_app_round(env):
    """定格时还没有 app 的一轮:建好 app、写好快照之后,走完照常核对、存下报告。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    R = env.round("p/2026-11-18-1.json")
    revision.start_round("p", R, no_app=True, cfg=env.cfg, registry=_registry({}))
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"]})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _write_plan(R, _plan(sec1="1. 照标注做第一版\n<!-- @covers 1: s-pc-1 -->"))
    rc.draft_path(R).write_text("# p 改版报告（第一版）\n" + GOOD_TAIL.replace("2. 你选了先放着。\n", "")
                                .replace("- 清单第 2 条：再问一次。", "没有。"), encoding="utf-8")
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert out.ok and out.saved == rc.report_path(R), out.problems


def test_finish_first_version_with_new_shapes_needs_no_heads_sections(env):
    """定格时还没有 app、正样本 note 是一行一行写的:第一版报告只有样本结论、不出行首与切法那几节(没有上一版可比),
    走完也不要求它们。"""
    smp = _sample("s-pc-1", "AAA", D[10])
    smp["value"].update(note="站稳三天", lines=[_line("站稳三天")])
    _save(env, _pat(), smp)
    R = env.round("p/2026-11-18-1.json")
    revision.start_round("p", R, no_app=True, cfg=env.cfg, registry=_registry({}))
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"]})
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    _write_plan(R, _plan(sec1="1. 照标注做第一版\n<!-- @covers 1: s-pc-1 text:s-pc-1/1 -->"))
    report = revision.revision_report("p", R, cfg=env.cfg, registry=env.registry)
    assert revision.CUTS_TITLE not in report
    rc.draft_path(R).write_text("# p 改版报告（第一版）\n" + GOOD_TAIL.replace("2. 你选了先放着。\n", "")
                                .replace("- 清单第 2 条：再问一次。", "没有。"), encoding="utf-8")
    out = rc.finish("p", R, cfg=env.cfg, registry=env.registry)
    assert out.ok and out.saved == rc.report_path(R), out.problems


def test_finish_no_todo_left(fin):
    rc.draft_path(fin.R).write_text(NEW + "- 译出的条件：（待填：挡没挡）\n" + GOOD_TAIL, encoding="utf-8")
    _fails(fin, "报告草稿里还有「待填」:第 6 行")


@pytest.mark.parametrize("title", rc.REPORT_TITLES)
def test_finish_three_sections(fin, title):
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace(f"## {title}", title), encoding="utf-8")
    _fails(fin, f"没有「{title}」这一节")


def test_finish_every_plan_item_reported(fin):
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("2. 你选了先放着。", "另：你选了先放着。"), encoding="utf-8")
    _fails(fin, "清单第 2 条在「这一版按清单做了什么」里没有交代")


def test_finish_indented_number_is_not_a_plan_item(fin):
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("2. 你选了先放着。", "   2. 子项里的第二点"), encoding="utf-8")
    _fails(fin, "清单第 2 条在「这一版按清单做了什么」里没有交代")


def test_finish_deferred_read_like_next_round(fin):
    """「下一轮要问你的」里有子标题:走完和下一轮读遗留题是同一套读法,条目都认得出。"""
    text = NEW + GOOD_TAIL.replace("## 下一轮要问你的\n\n- 清单第 2 条：再问一次。\n",
                                   "## 下一轮要问你的\n\n### 方向题\n\n- 清单第 2 条：再问一次。\n- 甲要不要去掉\n")
    rc.draft_path(fin.R).write_text(text, encoding="utf-8")
    assert _finish(fin, save=False).ok and rc.legacy_questions(text) == ["清单第 2 条：再问一次。", "甲要不要去掉"]
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("- 清单第 2 条：再问一次。", "- 再问一次。")
                                    + "\n## 附\n\n清单第 2 条写在这一节外面\n", encoding="utf-8")
    _fails(fin, "清单第 2 条延到了下一轮")


def test_finish_deferred_in_next_round_section(fin):
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("清单第 2 条", "清单第 12 条"), encoding="utf-8")
    _fails(fin, "清单第 2 条延到了下一轮")


def test_finish_day_answers_recorded(fin):
    _write_plan(fin.R, FIN_PLAN.replace("<!-- @defer 2: 题数满了 -->", f"<!-- @days 2: f-pc-2 不算 {D[41]} -->"))
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("- 清单第 2 条：再问一次。", "没有。"), encoding="utf-8")
    _fails(fin, f"清单第 2 题 f-pc-2 的 {D[41]} 用户答了「不算」,逐天判断里还没记")
    fin.env.write_mapping(session={**fin.session, "verdicts": {"f-pc-2": {"cleared": [D[41]]}}})
    assert _finish(fin).ok


def test_finish_redefined_needs_consent_in_the_ledger(fin):
    """redefined 只认账本里的同意记录:清单里有 @redefined 回答而账本里没有,走完不过;经 set_tag 挂标签时那句回答
    随同记进账本,之后(包括下一轮)都认得出。"""
    _write_plan(fin.R, FIN_PLAN.replace("<!-- @defer 2: 题数满了 -->",
                                        "<!-- @defer 2: 题数满了 -->\n3. 定义放宽\n<!-- @covers 3: f-pc-1 -->\n"
                                        "<!-- @redefined 3: f-pc-1 => 「这种不算了」 -->"))
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("2. 你选了先放着。", "2. 你选了先放着。\n3. 你同意不再作数。"),
                                    encoding="utf-8")
    fin.env.write_mapping(session={**fin.session, "tags": {"f-pc-1": "redefined"}})
    _fails(fin, "f-pc-1 挂了 `redefined`", "账本里找不到用户同意的记录")
    fin.env.write_mapping(session=fin.session)
    L.set_tag(_mp(), "f-pc-1", "redefined", plan=plan_marks.plan_path(fin.R), date="2026-11-18")
    (row,) = yaml.safe_load(_mp().read_text(encoding="utf-8"))["session"]["conditions"]
    assert row == {"where": "none", "from": ["f-pc-1"], "state": "noted 2026-11-18 用户同意不再作数（f-pc-1）：「这种不算了」"}
    _write_plan(fin.R, FIN_PLAN)       # 清单里没有那道题了也认:记录在账本
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL, encoding="utf-8")
    assert _finish(fin).ok


# ───────────────────────── K2:两头的边界与正样本冲突候选(票 21) ─────────────────────────

K2_NODES = ("bo", "step", "plat", "plateau", "far", "old")


def _k2(env, *ops, raw=None):
    """AAA 一个 hit(基准 event D[10]),买 D[30];这个 hit 里 step D[10]～D[14] 与 plat D[15]～D[25] 相接,父 node plateau
    D[10]～D[25] 与 step 同一个起点,far D[20]～D[22] 和 step 隔着几根;old 只在 hit 之外出现(D[3]～D[8])。raw 给了就在
    存完 ops 之后、定格之前另写一个 upc 的批次文件(绕过保存校验:模拟另一台机器同步来的)。"""
    nodes = {"bo": [[D[10], D[10]]], "step": [[D[10], D[14]]], "plat": [[D[15], D[25]]],
             "plateau": [[D[10], D[25]]], "far": [[D[20], D[22]]]}
    _save(env, _pat(), *ops)
    if raw is not None:
        ts = "20991103T100000.000Z"
        doc = {"schema": store.SCHEMA, "data_fingerprint": None, "ops": [{"ts": ts, "machine": "upc", **op} for op in raw]}
        (env.adir / f"upc-{ts}-1.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    env.write_mapping()
    env.app.buys = {"AAA": _with_nodes(_buys({D[10]: [D[30]]}), [nodes], {"old": [[D[3], D[8]]]}, names=K2_NODES)}
    return _round(env, "2026-11-30-1.json")


def _c(oid, node, seen, **ends):
    return _cut(oid, "AAA", [seen], node=node, ref=[D[10], D[10]], **ends)


STEP, PLAT, PLATEAU, FAR, OLD_SPAN = (D[10], D[14]), (D[15], D[25]), (D[10], D[25]), (D[20], D[22]), (D[3], D[8])


@pytest.mark.parametrize("ops, words", [
    ((_c("c-pc-1", "step", STEP, end=D[17]), _c("c-pc-2", "plat", PLAT, start=D[16])),
     f"app 里 `step` 终点的下一根就是 `plat` 的起点,你拨的 `step` 终点 {D[17]}、`plat` 起点 {D[16]}重叠 2 根"),
    ((_c("c-pc-1", "step", STEP, end=D[12]), _c("c-pc-2", "plat", PLAT, start=D[16])),
     f"你拨的 `step` 终点 {D[12]}、`plat` 起点 {D[16]}中间空着 3 根"),
    ((_c("c-pc-1", "plateau", PLATEAU, start=D[11]), _c("c-pc-2", "step", STEP, start=D[12])),
     f"app 里两段的起点是同一天,你拨的起点一个 {D[11]}、一个 {D[12]}(差 1 根)"),
])
def test_k2_boundary_conflicts_go_to_the_second_section(env, ops, words):
    """K2 前一半(只做日期运算):app 把两个 node 的两头切成同一条边界(相接,或父子同一头),你把相对的两头都拨了、日子
    对不上(重叠、空档、同一头两个日子),这一对要由第二段的同一条覆盖:在第一段不过,分在两条不过,第二段同一条就过。"""
    R = _k2(env, *ops)
    out = _plan_ok(env, R, _plan(sec1="1. 两份\n<!-- @covers 1: cut:c-pc-1 cut:c-pc-2 -->"))
    assert len(out.problems) == 1 and words in out.problems[0] and "要放进第二段" in out.problems[0], out.problems
    out = _plan_ok(env, R, _plan(sec1="1. 一份\n<!-- @covers 1: cut:c-pc-1 -->", sec2="2. 另一份\n<!-- @covers 2: cut:c-pc-2 -->"
                                                                                 "\n<!-- @defer 2: 下一轮 -->"))
    assert len(out.problems) == 1 and "同时写了 cut:c-pc-1 和 cut:c-pc-2" in out.problems[0], out.problems
    out = _plan_ok(env, R, _plan(sec2="1. 这几根算哪一段\n<!-- @covers 1: cut:c-pc-1 cut:c-pc-2 -->\n<!-- @defer 1: 下一轮 -->"))
    assert out.ok, out.problems


@pytest.mark.parametrize("ops", [
    (_c("c-pc-1", "step", STEP, end=D[16]), _c("c-pc-2", "plat", PLAT, start=D[17])),      # 相接,对得上
    (_c("c-pc-1", "plateau", PLATEAU, end=D[26]), _c("c-pc-2", "step", STEP, end=D[15])),   # 父子正常重叠、各拨终点
    (_c("c-pc-1", "step", STEP, end=D[15]), _c("c-pc-2", "far", FAR, start=D[19])),         # 隔着一段的空档
    (_c("c-pc-1", "step", STEP, end=D[17]), _c("c-pc-2", "plat", PLAT, end=D[26])),         # 只拨了一边那条边界
])
def test_k2_lets_normal_relations_pass(env, ops):
    """放过的几种:相接的两头对得上;父子两段本来就重叠(同一头没都拨);不相接的两段之间本来就有空档;相接的那条边界只拨了
    一边(没拨的跟着 app 走)。放在第一段就过。"""
    R = _k2(env, *ops)
    assert _plan_ok(env, R, _plan(sec1="1. 两份\n<!-- @covers 1: cut:c-pc-1 cut:c-pc-2 -->")).ok


def test_k2_cannot_tell_without_a_shared_hit(env):
    """这只股票上没有同时绑着两个 node 的 hit:哪两头是同一条边界判不了,不拦,只在说明里写一句交会话按拓扑判。"""
    R = _k2(env, _c("c-pc-1", "step", STEP, start=D[9]), _c("c-pc-2", "old", OLD_SPAN, end=D[9]))
    out = _plan_ok(env, R, _plan(sec1="1. 两份\n<!-- @covers 1: cut:c-pc-1 cut:c-pc-2 -->"))
    assert out.ok and any("判不了,由会话按拓扑判" in x for x in out.info), out.info


def test_k2_without_node_events_says_so(env):
    """round 文件里没存这只股票各 node 的事件(没有 app、读不到行情):两头的边界核不了,不拦,说明里写一句交会话判。"""
    _save(env, _pat(), _c("c-pc-1", "step", STEP, end=D[17]), _c("c-pc-2", "plat", PLAT, start=D[16]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[10]: [D[30]]})}
    R = _round(env, "2026-11-30-1.json")
    out = _plan_ok(env, R, _plan(sec1="1. 两份\n<!-- @covers 1: cut:c-pc-1 cut:c-pc-2 -->"))
    assert out.ok and any("没存这只股票各 node 的事件" in x and "两头的边界核不了" in x for x in out.info), out.info


def test_k2_same_node_two_records_disagree(env):
    """同一个 node 上两份记录(两台机器各建、同步后才相交,存储列在 violations 里)对同一头给了两个日子:要进第二段。"""
    R = _k2(env, _c("c-pc-1", "step", STEP, end=D[17]), raw=[_c("c-upc-9", "step", STEP, end=D[19])])
    out = _plan_ok(env, R, _plan(sec1="1. 两份\n<!-- @covers 1: cut:c-pc-1 cut:c-upc-9 -->"))
    assert len(out.problems) == 1 and f"同一个 node 的终点你给了两个日子({D[17]}、{D[19]})" in out.problems[0], out.problems


def test_k2_positive_sample_conflict_candidates_need_a_place(env):
    """K2 后一半:正样本日落进你给的段(切法记录的段、现象时段)的候选,每个都要有去处——同一条同时写这张样本和那份记录或
    那段现象时段;放在哪一段由会话按拓扑判(这里第三段也过)。"""
    step = ("step", [STEP], {"ref": [D[10], D[10]]})
    R = _k2(env, _c("c-pc-1", "step", STEP, end=D[17]), _sample("s-pc-5", "AAA", D[16]),
            _lines_fb("f-pc-2", "AAA", D[30], D[30], [_line("阶跃之后", nodes=[step], stretch={"start": D[15], "end": D[20]})],
                      target="point", reference=_ref(D[10])))
    base = "f-pc-2 text:f-pc-2/1 stretch:f-pc-2/1 cut:c-pc-1"
    out = _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: {base} -->", sec3="2. 正样本\n<!-- @covers 2: s-pc-5 -->"))
    assert sorted(p.split(":没有去处")[0] for p in out.problems) == [
        f"正样本冲突候选:s-pc-5(AAA {D[16]})落进f-pc-2 第 1 行的现象时段 {D[15]}～{D[20]}",
        f"正样本冲突候选:s-pc-5(AAA {D[16]})落进切法记录 c-pc-1(AAA `step` 你的段 {D[10]}～{D[17]})"], out.problems
    out = _plan_ok(env, R, _plan(sec1=f"1. 全部\n<!-- @covers 1: {base} -->",
                                 sec3="2. 正样本那天\n<!-- @covers 2: s-pc-5 cut:c-pc-1 stretch:f-pc-2/1 -->"))
    assert out.ok, out.problems


# ───────────────────────── K3:条件读的段在推出它的那一行挂的 node 里(票 21) ─────────────────────────

@pytest.fixture
def k3(env, monkeypatch):
    """app 的类型级声明换成 new_step 的(plateau 是复合事件,子槽 old / step / new / today;where 有 W.child 委托给 step 的
    step_big,也有读整个 plateau 字段的 new_hold)。返回 build(挂的 node, 账本这一轮写的条件行 → round 文件)。"""
    monkeypatch.setattr(rc, "_app_spec", lambda mod: new_step.PATTERN_DAG)

    def build(node, *rows, old_rows=()):
        fb = _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line("新平台阶段盖过阶跃放量不够", nodes=[(node, [STEP])])],
                       target="point")
        _save(env, _pat(), fb)
        env.write_mapping(session={"conditions": list(old_rows)} if old_rows else None)
        env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
        R = _round(env, "2026-11-30-1.json")
        snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
        env.write_mapping(session={"snapshot": snap, "conditions": [*old_rows, *rows]})
        return R
    return build


def _cond(where, extra="", fids=("f-pc-1",)):
    return {"where": where, "from": list(fids), "state": f"by_session 2026-11-30 会话拟的门槛{extra}"}


READS_NEW = "；2026-11-30 读哪一段：new_plat（出自 f-pc-1/1）"
K3_BASE = "f-pc-1 text:f-pc-1/1"


def test_k3_wrong_node_blocked_until_asked(env, k3):
    """第 13 节 f-pc-92 那种:这一行挂的是阶跃(step),会话拟的条件声明读新平台(new_plat):拦;覆盖这一行的那一条放进
    第二段(问过用户)才放。"""
    R = k3("step", _cond("plateau.new_hold", READS_NEW))
    out = _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->"))
    assert out.problems == ["账本 `plateau.new_hold` 这一行读的是 `new_plat`,不在推出它的 f-pc-1 第 1 行挂的 node(`step`)里:"
                            "要放进第二段问用户——第二段要有一条覆盖这几行(写这几行的 mention:…、feature-group:… 或 text:…)"]
    out = _plan_ok(env, R, _plan(sec2=f"1. 判新平台行不行\n<!-- @covers 1: {K3_BASE} -->\n<!-- @answer 1: f-pc-1 => 判新平台 -->"))
    assert out.ok, out.problems


def test_k3_where_tells_which_node(env, k3):
    """条件自带读哪一段的由脚本核:plateau.step_big 经 W.child 委托给 step——这一行挂 new_plat 时拦;挂 step、或挂它的父
    node plateau(step 是它的子段)都放。"""
    R = k3("new_plat", _cond("plateau.step_big"))
    out = _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->"))
    assert len(out.problems) == 1 and "读的是 `step`,不在推出它的 f-pc-1 第 1 行挂的 node(`new_plat`)里" in out.problems[0]


@pytest.mark.parametrize("node", ["step", "plateau"])
def test_k3_where_inside_the_hung_node_passes(env, k3, node):
    R = k3(node, _cond("plateau.step_big"))
    assert _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->")).ok


@pytest.mark.parametrize("where, why", [
    ("plateau.new_hold", "这条 where 读的是复合事件 `plateau` 上的字段"),
    ("plateau.step_strong", "这条 where 读的是复合事件 `plateau` 上的字段"),     # 子段与复合事件的字段混在一起
    ("plateau.max_wait", "app 里 `plateau` 没有叫 `max_wait` 的 where"),
])
def test_k3_composite_field_needs_a_declaration(env, k3, where, why):
    """读整个复合事件上字段的(或对不上 app 里哪条 where 的),读哪一段只有账本声明说得出:没写「读哪一段」拦,写了照声明核。"""
    R = k3("step", _cond(where))
    out = _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->"))
    assert out.problems == [f"账本 `{where}` 这一行(这一轮写的,出自 f-pc-1 第 1 行)读哪一段看不出({why}):"
                            "用 ledger.py reads 写明读哪一段"]


def test_k3_only_rows_written_this_round(env, k3):
    """只核定格之后新写、接着写过的行:定格时账本里已有的那一行(上一轮问过、用户同意了)不每轮重拦;不在 app 里的开头词、
    切法题那一行也不核。"""
    R = k3("step", {"where": "step.cut", "from": ["f-pc-1"], "state": "from_choice 2026-11-30 切法题：用户定为改切法"},
           {"where": "plateau.calm", "from": ["f-pc-1"], "state": f"noted 2026-11-30 只记了一句{READS_NEW}"},
           old_rows=[_cond("plateau.new_hold", READS_NEW)])
    assert _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->")).ok


def test_k3_follows_renames(env, k3):
    """行首里存的是改名前的 node 名(stepX),账本记了 node 改名 stepX → step:照现在的名字核,放。"""
    R = k3("stepX", _cond("plateau.step_big", "；2026-11-30 node 改名：stepX → step"))
    assert _plan_ok(env, R, _plan(sec1=f"1. 放量不够\n<!-- @covers 1: {K3_BASE} -->")).ok


QN = _op("feature", "w-pc-7", {"id": "w-pc-7", "name": "量能"})    # K3 退路用的特征:只在反馈原话里引用


@pytest.mark.parametrize("extra, words", [
    ("；2026-11-30 出自特征 w-pc-7「量能」；2026-11-30 读哪一段：new_plat",
     "不在推出它的 f-pc-1 第 1 行挂的 node(`step`)里"),
    ("；2026-11-30 读哪一段：new_plat", "看不出是从哪一行推出的:用 ledger.py reads 写明「出自」哪一行"),
    ("；2026-11-30 读哪一段：new_plat（出自 f-pc-1/2）", None),
])
def test_k3_without_declared_lines(env, k3, extra, words):
    """「读哪一段」没写「出自」时的两种退路,逐行核:有「出自特征」就取 from 的记录里引用那个特征的行(第 1 行【量能】挂
    step,读 new_plat 拦,要进第二段);什么都没写就取这条记录挂了 node 的全部行——第 1 行挂 step、第 2 行挂 new_plat,读
    new_plat 时有的行对得上、有的对不上,看不出出自哪一行,要写「出自」;写了「出自」第 2 行就放。"""
    lines = [_line({"atom": "量能"}, "不够", nodes=[("step", [STEP])]),
                         _line("新平台站稳", nodes=[("new_plat", [PLAT])])]
    _save(env, _pat(), QN, _lines_fb("f-pc-1", "AAA", D[20], D[20], lines, target="point"))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    R = _round(env, "2026-11-30-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap, "conditions": [_cond("plateau.new_hold", extra)]})
    out = _plan_ok(env, R, _plan(sec1="1. 两行\n<!-- @covers 1: f-pc-1 feature-group:w-pc-7 text:f-pc-1/1 text:f-pc-1/2 -->"))
    if words is None:
        assert out.ok, out.problems
    else:
        assert len(out.problems) == 1 and words in out.problems[0], out.problems


@pytest.mark.parametrize("extra", ["；2026-11-30 读哪一段：new_plat（出自 f-pc-1/2）",
                                   "；2026-11-30 出自特征 w-pc-7「量能」；2026-11-30 读哪一段：new_plat"])
def test_k3_unhung_source_lines_not_checked(env, k3, extra):
    """推出这一行的那几行没挂 node 时谈不上读错 node:第 1 行挂 step、第 2 行【量能】没挂;声明「出自」第 2 行,或「出自特征」
    量能(只在第 2 行被引用)的,读 new_plat 都放——不退回去拿第 1 行核,也不要求再写「出自」。"""
    lines = [_line("阶跃放量", nodes=[("step", [STEP])]), _line({"atom": "量能"}, "后面不够")]
    _save(env, _pat(), QN, _lines_fb("f-pc-1", "AAA", D[20], D[20], lines, target="point"))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    R = _round(env, "2026-11-30-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap, "conditions": [_cond("plateau.new_hold", extra)]})
    out = _plan_ok(env, R, _plan(sec1="1. 两行\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 feature-group:w-pc-7 text:f-pc-1/2 -->"))
    assert out.ok, out.problems


@pytest.mark.parametrize("marked", [True, False])
def test_k3_feature_source_found_by_id_after_rename(env, k3, marked):
    """「出自特征」按编号找行:记下的是改名前的名字(量能),定格前特征改名成成交量——第 1 行写着旧名的主动引用照名字
    历史认成它,第 1 行(挂 step)照样被找出来,读 new_plat 拦。marked=False:第 1 行没标、写的是现在的名字,自动匹配
    认上,同样找得出;两种都是一处引用,用 feature-group: 给去处(票 06)。"""
    first = _line({"atom": "量能"}, "不够", nodes=[("step", [STEP])]) if marked else \
        _line("成交量不够", nodes=[("step", [STEP])])
    lines = [first, _line("新平台站稳", nodes=[("new_plat", [PLAT])])]
    _save(env, _pat(), QN, _lines_fb("f-pc-1", "AAA", D[20], D[20], lines, target="point"))
    _save(env, {**_op("feature", "w-pc-7", {"id": "w-pc-7", "name": "成交量"}), "base": _rev(env, "feature", "w-pc-7")})
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[19]: [D[20]]})}
    R = _round(env, "2026-11-30-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    extra = "；2026-11-30 出自特征 w-pc-7「量能」；2026-11-30 读哪一段：new_plat"
    env.write_mapping(session={"snapshot": snap, "conditions": [_cond("plateau.new_hold", extra)]})
    out = _plan_ok(env, R, _plan(sec1="1. 两行\n<!-- @covers 1: f-pc-1 feature-group:w-pc-7 text:f-pc-1/1 text:f-pc-1/2 -->"))
    assert len(out.problems) == 1 and "不在推出它的 f-pc-1 第 1 行挂的 node(`step`)里" in out.problems[0], out.problems


# ───────────────────────── K4、K5:改版报告里行首与切法记录的几节(票 21) ─────────────────────────

HEADS_PLAN = _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 stretch:f-pc-1/1 cut:c-pc-2 -->",
                   sec3="2. 否认\n<!-- @covers 2: deny:c-pc-3 -->")
HEADS_TAIL = "\n## 这一版按清单做了什么\n\n1. 改了。\n2. 没改。\n\n## 这一版的 invalidation\n\n- 没有。\n\n" \
             "## 下一轮要问你的\n\n没有。\n"


def _filled(text: str) -> str:
    """会话把报告里的待填都填上(测试里用一句固定的话代替)。"""
    return re.sub(r"（待填：[^）]*(?:（[^）]*）[^）]*)*）", "（已写）", text)


def _heads_buys(step):
    """AAA 一个 hit(基准 event D[10]),买 D[20],绑 step 那一段;BBB 没有 hit,另有一段 step D[50]～D[55]。"""
    return {"AAA": _with_nodes(_buys({D[10]: [D[20]]}), [{"step": [list(step)], "bo": [[D[10], D[10]]]}]),
            "BBB": _with_nodes(_buys({}), [], {"step": [[D[50], D[55]]]})}


def _fin_heads(env, *extra, plan=HEADS_PLAN):
    """一轮,标注里有一行一行写的反馈和切法记录:f-pc-1(AAA D[20])第 1 行挂 step、现象时段 D[12]～D[22];切法记录
    c-pc-2 把 AAA 的 step 拨成 D[11]～D[19](清单第一段,这一轮当考题),c-pc-3 是 BBB 上不挂反馈的否认(第三段);
    extra 是另加的标注。改 app 前后 step 都切成 D[10]～D[17];草稿是 revision_report 出的整份报告、待填都填上,再补三节。"""
    step = ("step", [(D[10], D[17])], {"ref": [D[10], D[10]], "seen_from": "hit"})
    _save(env, _pat(), _lines_fb("f-pc-1", "AAA", D[20], D[20], [_line("阶跃上涨耗时较久", nodes=[step],
                                                                        stretch={"start": D[12], "end": D[22]})],
                                 target="point", reference=_ref(D[10])),
          _cut("c-pc-2", "AAA", [(D[10], D[17])], start=D[11], end=D[19], ref=[D[10], D[10]]),
          _cut("c-pc-3", "BBB", [(D[50], D[53])], deny=True), *extra)
    env.write_mapping()
    env.app.buys = _heads_buys((D[10], D[17]))
    R = _round(env, "2026-11-30-1.json")
    snap = json.loads(R.read_text(encoding="utf-8"))["snapshot"]
    env.write_mapping(session={"snapshot": snap, "tags": {"f-pc-1": "unhandled"}})
    _write_plan(R, plan)
    report = revision.revision_report("p", R, cfg=env.cfg, registry=env.registry)
    rc.draft_path(R).write_text(_filled(report) + HEADS_TAIL, encoding="utf-8")
    return SimpleNamespace(R=R, env=env, report=report)


@pytest.fixture
def fin_heads(env):
    return _fin_heads(env)


def test_report_heads_sections_generated(fin_heads):
    """改版报告多出的几节(原子反馈 spec 第 12 节「改版报告多出的」):切法记录每份一行(你的 / 上一版 / 这一版 / 状态,
    末尾总数;被并进更大同名事件的否认单列),这一轮当考题的留一句待填,第一次给切法留一句代价的待填;现象时段每段一行、
    逐个买点日的落点;会话读出的一节(原子按哪段读、其余几类待填)。"""
    r = fin_heads.report
    cuts = _section(r, "切法记录现在怎样")
    assert f"- AAA `step` c-pc-2（来自 f-pc-1 第 1 行 的行首）：这一版 `off`（偏了）；上一版 `off`（偏了）" in cuts
    assert "- BBB `step` c-pc-3（不挂反馈、不挂样本）：这一版 `merged`（被并进更大的同名事件）" in cuts
    assert "  - 这一轮当考题（清单第 1 条）：（待填：现在算不算对上" in cuts and cuts.count("这一轮当考题") == 1
    assert "你给了 2 处，这一版对上 0 处，上一版 0 处（对上 = 每版核对归为跟上" in cuts
    assert "；被并进更大同名事件的否认 1 处单列" in cuts
    assert "这是你第一次给切法" in cuts
    st = _section(r, "你标的现象时段这一版落在哪")
    assert f"- f-pc-1 第 1 行的现象时段 {D[12]}～{D[22]}" in st and f"    - 买点日 {D[20]}：截到当天 {D[12]}～{D[20]}" in st
    assert "（这一版，会话读出）" in st
    ses = _section(r, "会话读出、没记成你的")
    assert "- 没有挂了行首的引用。" in ses and "其余几类：" in ses and "待填" in ses


def test_finish_heads_report_passes(fin_heads):
    out = _finish(fin_heads)
    assert out.ok, out.problems


def test_finish_heads_report_needs_the_three_sections(fin_heads):
    """K4:有一行一行写的记录或切法记录时,三节缺一节就不过。"""
    d = rc.draft_path(fin_heads.R)
    text = d.read_text(encoding="utf-8")
    d.write_text(text.replace("## 会话读出、没记成你的", "## 别的"), encoding="utf-8")
    _fails(fin_heads, "没有「会话读出、没记成你的」这一节")


def test_finish_heads_report_cut_state_must_match_the_app(fin_heads):
    """K4:「切法记录现在怎样」里写的这一版归类,要和用现在的 app 重算的一致:报告之后 app 又改了(step 改切成
    D[11]～D[19],跟上了),照旧的报告不过;重出报告就过。每份记录都要有一行。"""
    fin_heads.env.app.buys = _heads_buys((D[11], D[19]))
    _fails(fin_heads, "切法记录 c-pc-2(AAA `step` 你的段", "写的这一版是 off,用现在的 app 重算是 follows")
    report = revision.revision_report("p", fin_heads.R, cfg=fin_heads.env.cfg, registry=fin_heads.env.registry)
    rc.draft_path(fin_heads.R).write_text(_filled(report) + HEADS_TAIL, encoding="utf-8")
    assert _finish(fin_heads, save=False).ok


def test_finish_heads_report_every_cut_and_stretch_listed(fin_heads):
    """K4:少了一份切法记录那一行、少了一段现象时段那一行,都不过。"""
    d = rc.draft_path(fin_heads.R)
    lines = [l for l in d.read_text(encoding="utf-8").split("\n")
             if "c-pc-3（" not in l and "第 1 行的现象时段" not in l]
    d.write_text("\n".join(lines), encoding="utf-8")
    _fails(fin_heads, "里没有切法记录 c-pc-3(BBB `step` 否认", "里没有 f-pc-1 第 1 行的现象时段那一行")


def test_finish_exam_cut_needs_its_sentence(fin_heads):
    """K5:这一轮当考题用的切法记录(清单第一段覆盖的 c-pc-2),它那一行下面要有「这一轮当考题」那一句;只在第三段的
    (c-pc-3,攒着)不要求。"""
    d = rc.draft_path(fin_heads.R)
    d.write_text("\n".join(l for l in d.read_text(encoding="utf-8").split("\n") if "这一轮当考题" not in l),
                 encoding="utf-8")
    _fails(fin_heads, "c-pc-2", "这一轮当考题用(清单第 1 条)")


def test_finish_report_mentions_must_be_recognized(env):
    """R9 报告一侧(feature-unification spec 第 11 节 R9):报告草稿里写的 mention: / feature-group: 编号和处理清单同一个
    核法——对不上定格时认出的引用就不过,`mention:<…>`、`mention:…` 这种说明写法不算编号,编号后面紧跟的汉字不算进编号。有了特征「耗时较久」,f-pc-1 第 1 行
    「阶跃上涨耗时较久」里自动匹配出第 1 处引用。"""
    plan = _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 stretch:f-pc-1/1 cut:c-pc-2 "
                      "feature-group:w-pc-14 -->",
                 sec3="2. 否认\n<!-- @covers 2: deny:c-pc-3 -->")
    fin = _fin_heads(env, _feat("w-pc-14", "耗时较久"), plan=plan)
    assert _finish(fin, save=False).ok
    d = rc.draft_path(fin.R)
    text = d.read_text(encoding="utf-8")
    head = "\n## 这一版按清单做了什么"

    def with_line(extra):
        d.write_text(text.replace(head, f"\n{extra}\n{head}", 1), encoding="utf-8")

    with_line("- f-pc-1 的「耗时较久」（`mention:f-pc-1/1/1`、`feature-group:w-pc-14`；写法 "
              "`mention:<记录编号>/<行号>/<第几处>`）；feature-group:w-pc-14的各处、mention:f-pc-1/1/1那一处；"
              "写 mention:… 或 feature-group:…")
    out = _finish(fin, save=False)
    assert out.ok, out.problems
    with_line("- 我把「阶跃上涨」也算成引用（`mention:f-pc-1/1/2`、feature-group:w-pc-99；mention:f-pc-1/1。）")
    out = _fails(fin, "的 mention:f-pc-1/1/2 对不上:f-pc-1 第 1 行没有第 2 处引用(认出的是:第 1 处「耗时较久」"
                      "(自动匹配,w-pc-14));会话不自己加引用",
                 "的 feature-group:w-pc-99 对不上:这一轮 feedback、盲看标记、positive sample 的原话里没有哪一处引用了"
                 "特征 w-pc-99", "的 mention:f-pc-1/1 对不上:认不出的编号")
    assert sum(p.startswith("报告草稿第 ") for p in out.problems) == 3, out.problems


def test_report_and_finish_blind_stretch(env):
    """盲看标记一行一行写、挂了现象时段的,同样在「你标的现象时段这一版落在哪」里列一行;走完时少了它那一行不过。"""
    blind = _lines_fb("f-pc-7", "AAA", D[40], D[40], [_line("没放量", stretch={"start": D[35], "end": D[42]})],
                      target="point", source="random", answer="neg")
    plan = _plan(sec1="1. 阶跃耗时\n<!-- @covers 1: f-pc-1 text:f-pc-1/1 stretch:f-pc-1/1 cut:c-pc-2 "
                      "text:f-pc-7/1 stretch:f-pc-7/1 -->", sec3="2. 否认\n<!-- @covers 2: deny:c-pc-3 -->")
    fin = _fin_heads(env, blind, plan=plan)
    assert f"- f-pc-7 第 1 行的现象时段 {D[35]}～{D[42]}" in _section(fin.report, revision.STRETCH_TITLE)
    assert _finish(fin, save=False).ok
    d = rc.draft_path(fin.R)
    d.write_text("\n".join(l for l in d.read_text(encoding="utf-8").split("\n") if "f-pc-7 第 1 行的现象时段" not in l),
                 encoding="utf-8")
    _fails(fin, "里没有 f-pc-7 第 1 行的现象时段那一行")


def test_report_seen_section_for_places_no_longer_bought(fin_heads):
    """这一版已不买的那几处(f-pc-1 那一处 app 不再买),行首挂的 node 见到的段从哪来照存下的写一行;还在买时不出这一节。"""
    assert revision.SEEN_TITLE not in fin_heads.report
    env = fin_heads.env
    env.app.buys = {**_heads_buys((D[10], D[17])),
                    "AAA": _with_nodes(_buys({}), [], {"step": [[D[10], D[17]]], "bo": [[D[10], D[10]]]})}
    report = revision.revision_report("p", fin_heads.R, cfg=env.cfg, registry=env.registry)
    seen = _section(report, revision.SEEN_TITLE)
    assert f"- f-pc-1 第 1 行 `step` 见到的段 {D[10]}～{D[17]}：来自这一处的 hit" in seen, seen


def test_finish_old_shapes_need_no_heads_sections(fin):
    """只有旧写法的标注(没有 lines、没有切法记录):报告里没有这几节也照过(现有轮次走完不受影响)。"""
    assert _finish(fin, save=False).ok


# ───────────────────────── 开头判断 ─────────────────────────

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
    assert _open(env).conclusion.startswith("问用户：上一次我有没有把改版报告交给你")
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
    assert "2026-11-18-1.json" in op.conclusion


def test_opening_rule11_new_round(env):
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    R = _round(env, "2026-11-18-1.json", report=NEW)
    op = _open(env)
    assert op.conclusion == ("新开一轮：先记开轮(round_step.py opened p),办待合的工具修改、记下对话里还没记的话,再定格"
                             f"(freeze.py p {env.round('p/2026-11-18-2.json')});定格后挑图时看你没标过的股票"
                             "(pool_sample.py p;这一版还没抽)") and R.is_file()


def test_opening_pending_cut_change_opens_a_cut_only_round(env):
    """账本里有开头词 pending 的 <node>.cut 行(用户选了改切法、还没实施):新开的这一轮只改切法,不看没标过的股票;
    别的 pending 行、已实施的 .cut 行不算。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.app.buys = {"AAA": _buys({D[9]: [D[10]]})}
    env.write_mapping(session={"conditions": [
        {"where": "bo.todo", "from": ["s-pc-1"], "state": "pending 2026-11-18 待办"},
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "from_choice 2026-11-18 切法题：用户定为改切法；2026-11-19 第 4 轮实施"}]})
    _round(env, "2026-11-18-1.json", report=NEW)
    assert _open(env).conclusion.startswith("新开一轮：先记开轮")
    env.write_mapping(session={"conditions": [
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "pending 2026-11-18 切法题：用户定为改切法，下一轮只改切法"}]})
    noted = {"where": "bo.cut", "from": ["s-pc-1"], "state": "noted 2026-11-18 两轮之间用户定：「这一段算到 01-13」"}
    env.write_mapping(session={"conditions": [noted]})                    # 口头给某一处的切法记 noted:不锁
    assert _open(env).conclusion.startswith("新开一轮：先记开轮")
    env.write_mapping(session={"conditions": [
        {"where": "bo.cut", "from": ["s-pc-1"], "state": "pending 2026-11-18 切法题：用户定为改切法，下一轮只改切法"}]})
    op = _open(env)
    assert op.conclusion == ("新开一轮（只改切法）：先记开轮(round_step.py opened p),办待合的工具修改、记下对话里还没记的话,"
                             f"再定格(freeze.py p {env.round('p/2026-11-18-2.json')} --single-task cut),不挑图,"
                             "照 SKILL.md「只做一件事的一轮」只改切法(清单开头写 <!-- @only cut -->)")
    assert "账本里有待实施的改切法：bo.cut" in op.basis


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
    assert _open(env).conclusion.startswith("问用户：上一次我有没有把改版报告交给你")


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


# 续跑表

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
    rc.report_path(frozen.R).write_text("坏的报告", encoding="utf-8")
    assert _resume(frozen.env, frozen.R).conclusion.startswith("这一轮已经交还（2026-11-18-1.report.md 已存下）")
    rc.report_path(frozen.R).unlink()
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


NO_APP = ";定格时还没有 app,第一版 app 还没建"


def test_resume_row4_no_app_yet(env):
    """定格时还没有 app 的一轮:照记的步续跑,末尾说 app 建了没有;改版之前就建出来了点出来。"""
    _save(env, _sample("s-pc-1", "AAA", D[10]))
    R = env.round("p/2026-11-18-1.json")
    revision.start_round("p", R, no_app=True, cfg=env.cfg, registry=_registry({}))
    c = _resume(env, R, _registry({})).conclusion
    assert c.startswith("续跑第 2 步（出题中）：已定格") and c.endswith(NO_APP)
    round_step.record(R, round_step.ASKED, machine="pc")
    c = _resume(env, R, _registry({})).conclusion
    assert c.startswith("停在第 3 步（答题）：") and c.endswith(NO_APP)
    env.write_mapping()                                   # 第一版 app 建好了,快照还没写
    assert _resume(env, R).conclusion.startswith("先补写快照：ledger.py p snapshot ")
    env.write_mapping(session={"snapshot": json.loads(R.read_text(encoding="utf-8"))["snapshot"]})
    assert _resume(env, R).conclusion.endswith(";注意:还没到改版,第一版 app 却已经建出来了,先弄清是谁建的")
    round_step.record(R, round_step.ANSWERED, machine="pc")
    c = _resume(env, R).conclusion
    assert c.startswith("续跑第 4 步（改版中）：从读回回答接着改") and \
        c.endswith(";第一版 app 已经建出来,对照答了的题、他放的样本和说的定义看建得对不对")


def test_freeze_clears_the_opening_mark(env):
    """记了开轮、还没定格:开头判断照旧给新开的做法,依据多一行;定格写下 round 文件后开轮记号去掉、仍是第 2 步。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    rounds = env.round("x").parent
    round_step.mark_opened(rounds, "p", machine="pc")
    op = _open(env)
    assert op.conclusion.startswith("新开一轮：先记开轮(round_step.py opened p)")
    assert any(b.startswith("开轮已记(") and b.endswith("合过的修改、记过的话不重做") for b in op.basis)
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
    """处理清单与报告草稿写成读不出的样子:开头判断与续跑不读它们,结论不该变。"""
    plan_marks.plan_path(R).write_text("# 清单\n<!-- @covers 1: 坏 -->\n<!-- @defer x -->\n", encoding="utf-8")
    rc.draft_path(R).write_text("{坏", encoding="utf-8")


def test_resume_follows_recorded_step(frozen):
    """照记的步续跑:定格了没记过 → 第 2 步出题中(带这一轮已摆几道);asked → 停在第 3 步答题(带还有几道没答);
    answered → 第 4 步改版中(带 app 改没改过);revised → 第 4 步末尾,跑交还前的检查;还没到改版 app 却改过了点出来。
    处理清单、报告草稿写坏了也不影响。"""
    from path2_web.annotation import questions as Q
    env, R = frozen.env, frozen.R
    _junk_plan(R)
    op = _resume(env, R)
    assert op.conclusion == (f"续跑第 2 步（出题中）：已定格,从读齐输入接着挑图、出题(这一轮已摆 0 道,摆过的不重摆;还没摆的"
                             f"摆之前先过事实核对);题摆好、开轮那条消息发出后记 round_step.py asked {R}")
    assert "这一轮的记号:还没记过(第 2 步,共 4 步)" in op.basis
    rounds = R.parent.parent
    Q.place(rounds, "p", {"symbol": "AAA", "date": D[10], "unannotated": False, "round": R.stem}, machine="pc")
    Q.place(rounds, "p", {"symbol": "AAA", "date": D[11], "unannotated": False}, machine="pc")     # 两轮之间摆的
    assert "(这一轮已摆 1 道," in _resume(env, R).conclusion
    env.app.ver = "bbbbbbbbbbbbbbbb"
    assert _resume(env, R).conclusion.endswith(";注意:还没到改版,app 却已经改过(指纹变了),先弄清是谁改的")
    env.app.ver = json.loads(R.read_text(encoding="utf-8"))["app_ver"]
    round_step.record(R, round_step.ASKED, machine="pc")
    op = _resume(env, R)
    assert op.conclusion == ("停在第 3 步（答题）：题已摆好,这个 pattern 还有 2 道没答;没有要你做的,等他说「答完了」「先改吧」,"
                             f"再记 round_step.py answered {R}")
    assert "答题那一块:这个 pattern 还摆着 2 道没答;这一轮摆过 1 道" in op.basis
    round_step.record(R, round_step.ANSWERED, machine="pc")
    c = _resume(env, R).conclusion
    assert c.startswith("续跑第 4 步（改版中）：从读回回答接着改") and c.endswith(";app 还没改过(指纹没变)")
    env.app.ver = "bbbbbbbbbbbbbbbb"
    assert _resume(env, R).conclusion.endswith(";app 已经改过(指纹变了)")
    round_step.record(R, round_step.REVISED, machine="pc")
    assert _resume(env, R).conclusion.startswith(f"续跑第 4 步末尾（改版中）：app 已改完、账已记,跑交还前的检查(check.py handback {R})")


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


def test_opening_without_rounds_opens_and_carries_tool_fix_line(env, tmp_path):
    """没有开着的轮 → 新开;给了仓库根时判断依据第一行是两轮之间待合的工具修改(读不出也只写一行原因,不拦)。"""
    _save(env, _pat(), _sample("s-pc-1", "AAA", D[10]))
    env.write_mapping()
    assert _open(env).conclusion.startswith("新开一轮：")
    op = rc.opening(None, cfg=env.cfg, registry=_registry({"bo_only": bo_only}), rounds_dir=env.round("x").parent,
                    disk={}, today="2026-11-18", repo=tmp_path / "not-a-repo")
    assert op.conclusion.startswith("新开一轮：") and op.basis[0].startswith("工具修改:读不出(RuntimeError")
    repo = Path(__file__).resolve().parents[2]
    op = rc.opening(None, cfg=env.cfg, registry=_registry({"bo_only": bo_only}), rounds_dir=env.round("x").parent,
                    disk={}, today="2026-11-18", repo=repo)
    assert op.basis[0] == "工具修改:没有等撤的;没有等他回话的说明;还在修 0 条"


# ───────────────────────── 命令行外壳 ─────────────────────────

def _script(name: str):
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_cli_exit_codes(fin, monkeypatch, capsys):
    cli = _script("check")
    import path2_web.config as config
    import path2_web.discovery as discovery
    monkeypatch.setattr(config, "load_config", lambda: fin.env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: fin.env.registry)
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL.replace("## 这一版的 invalidation", "invalidation"), encoding="utf-8")
    assert cli.main(["finish", str(fin.R)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("走完：没通过，1 项\n- 报告草稿里没有「这一版的 invalidation」") and cli.STOP in out
    assert out.rstrip().endswith(cli.REREAD)
    rc.draft_path(fin.R).write_text(NEW + GOOD_TAIL, encoding="utf-8")
    assert cli.main(["finish", str(fin.R)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("走完：通过") and f"报告存到了 {rc.report_path(fin.R)}(草稿已删)" in out
    assert cli.main(["finish", str(fin.R)]) == 0          # 再跑一次:已经走完,不印「读不出」
    out = capsys.readouterr().out
    assert out.startswith(f"这一轮已经走完（报告已存在 {rc.report_path(fin.R)}）") and "读不出" not in out
    assert out.rstrip().endswith(cli.REREAD)
    assert cli.main(["finish", str(fin.R.with_name("nope.json"))]) == 1
    assert capsys.readouterr().out.startswith("读不出：round 文件不存在")
    assert cli.main(["legacy", str(fin.R)]) == 0
    assert capsys.readouterr().out.startswith("遗留题：没有上一份改版报告")


def test_check_cli_plan_before_answers(one, monkeypatch, capsys):
    """check.py plan --before-answers:出题前的检查用自己的名字报;不带就是完整检查,没通过时印怎么办。"""
    cli = _script("check")
    import path2_web.config as config
    import path2_web.discovery as discovery
    monkeypatch.setattr(config, "load_config", lambda: one.env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: one.env.registry)
    _write_plan(one.R, _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->",
                             sec2="2. 一题\n<!-- @covers 2: f-pc-1 -->"))
    _factcheck_ok(one.R)
    assert cli.main(["plan", str(one.R), "--before-answers"]) == 0
    assert capsys.readouterr().out.startswith("处理清单漏项（出题前）：通过")
    assert cli.main(["plan", str(one.R)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("处理清单漏项：没通过，1 项") and cli.STOP in out and "不自己放行" in cli.STOP


def test_check_cli_factcheck_stamp(one, monkeypatch, capsys):
    """check.py factcheck-stamp:打印清单第 N 条的节首标记(和检查算的同一个摘要值);没有的条号先印有的、再报读不出。"""
    cli = _script("check")
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: one.env.cfg)
    _write_plan(one.R, _plan(sec1=f"1. 其余\n<!-- @covers 1: {ALL.replace('f-pc-1 ', '')} -->",
                             sec2="2. 一题\n<!-- @covers 2: f-pc-1 -->"))
    assert cli.main(["factcheck-stamp", str(one.R), "2"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == plan_marks.stamp_mark(2, plan_marks.item_stamp("2. 一题"))
    assert cli.main(["factcheck-stamp", str(one.R), "2", "5"]) == 1          # 有的先印,再报没有的
    out = capsys.readouterr().out.splitlines()
    assert out[0] == plan_marks.stamp_mark(2, plan_marks.item_stamp("2. 一题")) and out[1].startswith("读不出：清单里没有第 5 条")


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
    assert "\n判断依据：\n- 工具修改:" in out and "\n- 标注里只有一个 pattern:p\n" in out and "\n结论：新开一轮：" in out
    assert out.rstrip().endswith(cli.REREAD)
    assert cli.main([str(env.round("nope.json"))]) == 1
    assert capsys.readouterr().out.startswith("读不出：round 文件不存在")


def test_check_cli_app_crash_and_reread_always(fin, monkeypatch, capsys):
    """app 自己抛错:印「app 跑崩了」和原样的报错,以 1 退出;别的异常照常抛出;参数错;三种情况末行都有重读提示。"""
    cli = _script("check")
    import path2_web.config as config
    import path2_web.discovery as discovery
    monkeypatch.setattr(config, "load_config", lambda: fin.env.cfg)
    monkeypatch.setattr(discovery, "PatternRegistry", lambda pkg: fin.env.registry)

    def boom(*a, **k):
        raise RuntimeError("某只股票上 where 读了没有的字段")
    monkeypatch.setattr(revision, "_run_all", boom)
    assert cli.main(["finish", str(fin.R)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("app 跑崩了：用现在的 app 重跑有反馈的股票时出错:RuntimeError: 某只股票上 where 读了没有的字段")
    assert "Traceback" in out and out.rstrip().endswith(cli.REREAD)

    def bug(*a, **k):
        raise KeyError("不是可预期的错")
    monkeypatch.setattr(rc, "finish", bug)
    with pytest.raises(KeyError):
        cli.main(["finish", str(fin.R)])
    assert capsys.readouterr().out.rstrip().endswith(cli.REREAD)
    with pytest.raises(SystemExit):
        cli.main(["nope"])
    assert capsys.readouterr().out.rstrip().endswith(cli.REREAD)


# ───────────────────────── 升级与旧反馈标准化那一批(D40) ─────────────────────────

def _std_rounds(env, fbs, atoms: dict):
    """第 1、2 轮出过报告(旧写法的反馈,都在买);第 2 轮之后写一批旧反馈标准化(atoms:{反馈编号: 换成的那一行的主动
    引用};原话不变、旧 issue 转成行上的共享标识),再定格第 3 轮。特征 w-pc-9「放量太久」一开始就有:换成新写法后
    那几处进它的特征组。返回 (第 3 轮, 账本里记这一批的那一行)。"""
    _save(env, _pat(), _op("feature", "w-pc-9", {"id": "w-pc-9", "name": "放量太久"}), *fbs)
    env.write_mapping()
    env.app.buys = BUYING
    _round(env, "2026-11-16-1.json", report=NEW)
    _round(env, "2026-11-16-2.json", report=NEW)
    st = revision.read_annotations(env.cfg)
    cur = {f["id"]: {**f, "symbol": c["symbol"]} for c in st["state"]["charts"] for f in c.get("feedback", [])}
    ops = []
    for fid, atom in atoms.items():
        v = {k: x for k, x in cur[fid].items() if k != "issue"}
        v["lines"] = [_line({"atom": atom}, issue=cur[fid]["issue"])]
        ops.append({"kind": "feedback", "id": fid, "base": st["revs"]["feedback"][fid], "value": v})
    batch = store.append_batch(env.cfg, ops)[:-len(".json")]
    row = {"where": "none", "from": sorted(atoms), "state": f"noted {TODAY} " + L.standardize_sentence(batch, "t.json")}
    return _round(env, "2026-11-17-1.json"), row


def test_escalation_answer_on_old_issue_carries_over_to_the_new_group(env):
    """旧 issue i-pc-1 上答过「接受」,之后两处换成了新写法(特征组 w-pc-9 放量太久):两份报告里没改好的处按这一轮的新分组
    认组;那句豁免照账本记的这一批接到新组,标准化不算「改过」,不升级。账本里没记这一批时接不上,照常升级(对照)。"""
    fbs = [_fb("f-pc-1", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-2", "AAA", D[20], note="放量太久", issue="i-pc-1")]
    r3, std = _std_rounds(env, fbs, {"f-pc-1": "放量太久", "f-pc-2": "放量太久"})
    answer = {"where": "bo", "from": ["f-pc-1"], "state": f"declined {TODAY} 升级题（i-pc-1）：用户定为接受"}
    c = rc.escalations("p", r3, cfg=env.cfg, session={"conditions": [answer, std]})
    assert c.issues == [] and "`w-pc-9`" in c.exempt[0] and "不升级" in c.exempt[0], c.exempt
    c = rc.escalations("p", r3, cfg=env.cfg, session={"conditions": [answer]})
    assert [e.issue for e in c.issues] == ["w-pc-9"] and c.exempt == []
    assert sorted(p.fid for p in c.issues[0].places) == ["f-pc-1", "f-pc-2"]


def test_escalation_other_old_issue_merged_into_the_group_counts_as_new(env):
    """另一个旧 issue(i-pc-3,用户没答过)的一处换成新写法后并进同一个特征组:豁免只管原来那个旧 issue 的那几处,
    f-pc-3 算新标的,照常升级;并进来的那处也不靠「改过」认出。"""
    fbs = [_fb("f-pc-1", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-2", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-3", "AAA", D[20], note="放量太久", issue="i-pc-3")]
    r3, std = _std_rounds(env, fbs, {f: "放量太久" for f in ("f-pc-1", "f-pc-2", "f-pc-3")})
    answer = {"where": "bo", "from": ["f-pc-1"], "state": f"declined {TODAY} 升级题（i-pc-1）：用户定为接受"}
    c = rc.escalations("p", r3, cfg=env.cfg, session={"conditions": [answer, std]})
    assert [e.issue for e in c.issues] == ["w-pc-9"]
    assert "新标的 f-pc-3" in c.exempt[0] and "改过的" not in c.exempt[0] and "照常升级" in c.exempt[0], c.exempt


def test_escalation_old_sentence_without_group_name_carries_over_only_its_issue(env):
    """不写组名的旧式升级句(对那一行 from 里每条反馈所在的每一组都算数):from 里的 f-pc-1 在标准化之前属于 i-pc-1,
    豁免只管 i-pc-1 的那几处;i-pc-3 的 f-pc-3 并进同一个特征组,算新标的,照常升级。只有 i-pc-1 的两处时不升级。"""
    fbs = [_fb("f-pc-1", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-2", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-3", "AAA", D[20], note="放量太久", issue="i-pc-3")]
    r3, std = _std_rounds(env, fbs, {f: "放量太久" for f in ("f-pc-1", "f-pc-2", "f-pc-3")})
    answer = {"where": "bo", "from": ["f-pc-1"], "state": f"declined {TODAY} 升级题：用户定为接受"}
    c = rc.escalations("p", r3, cfg=env.cfg, session={"conditions": [answer, std]})
    assert [e.issue for e in c.issues] == ["w-pc-9"] and "新标的 f-pc-3" in c.exempt[0], c.exempt


def test_escalation_old_sentence_without_group_name_exempts_its_own_places(env):
    fbs = [_fb("f-pc-1", "AAA", D[20], note="放量太久", issue="i-pc-1"),
           _fb("f-pc-2", "AAA", D[20], note="放量太久", issue="i-pc-1")]
    r3, std = _std_rounds(env, fbs, {"f-pc-1": "放量太久", "f-pc-2": "放量太久"})
    answer = {"where": "bo", "from": ["f-pc-1"], "state": f"declined {TODAY} 升级题：用户定为接受"}
    c = rc.escalations("p", r3, cfg=env.cfg, session={"conditions": [answer, std]})
    assert c.issues == [] and "不升级" in c.exempt[0], c.exempt
