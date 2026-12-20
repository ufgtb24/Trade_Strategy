"""会话账本(mapping.yaml 的会话段)的命令行:annotation-round 的会话读写账本只经它。形状、校验、取晚的全在
path2_web/annotation/ledger.py(模块说明写了每一块存什么),这里只是外壳。

    uv run python .claude/skills/annotation-round/scripts/ledger.py <P> <子命令> ...

<P> 是标注里的 pattern 名,mapping 文件由它找(写了这个 pattern 的那个 app 的 mapping.yaml)。子命令:

  读
    show                                     账本现在的值:skill 的条件、读法、判的逐天、原因标签;他说的每一处(和页面上
                                             的作答取晚的,标出取的是哪边)、待办。旧格式的账本打印转成新形状之后的样子,
                                             另列「待迁移」那一组(他的话,多半属于定义)的条数
    convert [--json]                         旧格式账本逐句的去处(去了哪、为什么不搬)与待迁移那一组;新格式的账本没有

  他说的(user:只管一处的值、待办;都要带他的原话)
    say <种类> <对象…> --value V --quote Q [--at T] [--charts C] [--scope S] [--other] [--feature 特征]…
        [--transcript 对话记录…] [--question 题号]
                                             记一处的值。days、sample 要给依据(规则一,path2_web/annotation/ledger.py 模块
                                             说明):--transcript 他说这句话的对话记录(.jsonl,可给几个:在他自己打的字里
                                             逐字找含原话的那条消息,要点到这几天);他是在会话里答一道题的,再加 --question
                                             那道题(days:问的就是这一天的逐天题;sample:贴着这只股票这一天的该不该买题
                                             或粒度题;消息就不必写日子);对不上就拒写(days 只能记成 skill 判的 judge)。--feature:你判的这句话挂在哪个特征下(名字或编号,可给
                                             几次;只在他的话里没有特征名、你判了挂哪时给,references/
                                             sentence-landing.md「挂哪个特征」;不给就沿用这一处原来挂的)。种类:days <反馈编号> <日期>…(几天同一个值,一次记)/ cut <股票>
                                             <node> <日期> / segment <反馈编号>[/<行号>] / counts <反馈编号> / escalation
                                             <反馈编号>…(每条反馈一个答法,几条一起答一次记) / answer <题号> / sample <股票> <日期>…(他对
                                             整天下的判断:--value pos 这天就该买 / neg 这天整个不该买,几天同一个值一次
                                             记;页面上这天已有一样的样本的不另记,不一样的这句更晚就盖掉它)。--at 是他说这句话的时刻(UTC 到秒,缺省现在;开轮补记
                                             以前说的,给他说的时刻)。打印盖掉了什么:账本里原来的值,页面上同一处的作答
                                             (或页面上的更晚、仍以页面为准)
    unsay <种类> <对象…>                      拿掉一处的值(他说记错了、改回去)
    todo add --what W --quote Q --when next|"round <R>"|"after <等哪件事>" [--at T] [--question 题号]
             [--feedback 反馈编号…] [--single-task cut]
                                             --question:它从哪道题来(他点了「先放着」);--feedback:它管哪几条反馈;
                                             --single-task:这件事要单独一轮做(切法题他选了改切法 → cut),开头判断照它
    todo rm <编号>                           做完了,或他改了主意

  skill 自己的
    cond <where> [--from ID…] [--reads-pattern 原句]… [--reads-feature 特征 --item 条目 --use block|require]…
         [--segment NODE…] [--lines RID/K…] [--sources 特征…] [--cuts CID…] [--threshold V [--by SID…]]
         [--why 理由] [--replace] [--round R]
                                             记或改一条条件现在的值:给了的项换掉那一项,没给的照旧(--replace 从空的起)。
                                             --reads-feature 可以几次,和 --item、--use 按次序配对;特征、条目、切法记录、
                                             行都对着标注核(给 --round 按这一轮定格时的标注)
    cond <where> --remove                    拿掉这条条件
    reading <记录编号>/<行号> --text T [--round R]   skill 对他这一行话取的读法(每行一个,换掉旧的;只记指纹不抄原话)
    reading <记录编号>/<行号> --remove
    judge <反馈编号> <日期>… --value upheld|cleared [--why 理由]   skill 判的逐天(他说过的那天不判)
    unjudge <反馈编号> <日期>…
    tag <反馈编号> <标签>                      挂或换原因标签(redefined 要他现在说着这条不再作数)
    untag <反馈编号>
    rename <旧名> <新名>                      node 改名:账本里引旧名的地方一并换成新名

  定格
    snapshot <R> [--save-before]             把 round 文件里的快照写进去(续跑补写、还没有 app 那一轮建好 app 后)

全局参数(写在子命令前):--mapping(直接给 mapping 文件,试跑用:不查注册表,也不做 mapping 整体那一项校验)、
--apps-pkg(app 所在的包,试跑用)、--annotation-dir、--rounds-dir(标注目录、轮次目录,试跑用;缺省是配置里的)。
旧格式的账本只读:写的子命令拒写(迁移在上线那一步做)。写成功打印写了什么、盖掉了什么;拒写打印「没写：<原因>」
并以 1 退出,原文件一个字没动。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/ledger.md"
TELL = ("当场一句话告诉他：这句记成了什么、挂在哪个特征下、盖掉了哪句（或页面上的更晚、仍以页面为准）；"
        "他说不对就改回（unsay）")
TELL_TODO = "当场一句话告诉他：记下了要做什么、什么时候做；他说不对就拿掉（todo rm）"
WRITES = ("say", "unsay", "todo", "cond", "reading", "judge", "unjudge", "tag", "untag", "rename", "snapshot")


def _parser() -> argparse.ArgumentParser:
    from path2_web.mapping import TAG_USE
    ap = argparse.ArgumentParser(description="读写会话账本(mapping.yaml 的会话段)")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    ap.add_argument("--annotation-dir", help="标注目录(试跑用;缺省是配置里的)")
    ap.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是配置里的)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("show", help="账本现在的值")
    p = sub.add_parser("convert", help="旧格式账本逐句的去处与待迁移那一组")
    p.add_argument("--json", action="store_true", help="打印成 JSON")

    p = sub.add_parser("say", help="记他说的一处的值")
    p.add_argument("kind", help="days / cut / segment / counts / escalation / answer / sample")
    p.add_argument("target", nargs="+", help="对象;days 写 <反馈编号> <日期>…;escalation 写 <反馈编号>…;"
                                             "sample 写 <股票> <日期>…")
    p.add_argument("--value", required=True)
    p.add_argument("--quote", required=True, help="他的原话")
    p.add_argument("--at", help="他说这句话的时刻,UTC 到秒 YYYY-MM-DDTHH:MM:SSZ(缺省现在)")
    p.add_argument("--charts", help="escalation 答 mark(去图上标)时:他说的是哪几张图")
    p.add_argument("--scope", help="answer 答 no 时:point / family / range")
    p.add_argument("--other", action="store_true", help="answer 答 no 时:不是题里说的毛病、是别的")
    p.add_argument("--feature", action="append", default=[], help="你判的这句话挂在哪个特征下(名字或编号,可给几次)")
    p.add_argument("--transcript", action="append", default=[],
                   help="days、sample 的依据:他说这句话的对话记录(.jsonl,可给几次;在他打的字里找含原话的消息,没给 --question 时要点到这几天)")
    p.add_argument("--question", help="days、sample 的依据:他在会话里答的那道题(题号 q-…;days 是问这一天的逐天题,sample 是"
                                      "贴着这只股票这一天的该不该买题或粒度题;另给 --transcript)")
    p = sub.add_parser("unsay", help="拿掉一处的值")
    p.add_argument("kind")
    p.add_argument("target", nargs="+")

    p = sub.add_parser("todo", help="待办")
    tsub = p.add_subparsers(dest="todo_cmd", required=True)
    q = tsub.add_parser("add", help="加一条待办")
    q.add_argument("--what", required=True, help="做什么(你的话)")
    q.add_argument("--quote", required=True, help="他的原话")
    q.add_argument("--when", required=True, help='next / "round <YYYY-MM-DD-n>" / "after <等哪件事做完>"')
    q.add_argument("--at", help="他说这句话的时刻(缺省现在)")
    q.add_argument("--question", help="它从哪道题来:他在那道题上点了「先放着」(题号 q-…)")
    q.add_argument("--feedback", nargs="+", help="它管哪几条反馈(编号 f-…)")
    q.add_argument("--single-task", choices=("cut",),
                   help="这件事要单独一轮做(只做一件事的一轮):cut 改切法(切法题他选了改切法)")
    q = tsub.add_parser("rm", help="拿掉一条待办")
    q.add_argument("tid", help="待办编号 t-<n>")

    p = sub.add_parser("cond", help="记或改一条条件现在的值")
    p.add_argument("where")
    p.add_argument("--from", dest="from_ids", nargs="*", help="由哪些反馈、样本推出")
    p.add_argument("--reads-pattern", action="append", default=[], help="读 pattern 定义的哪一句(原句)")
    p.add_argument("--reads-feature", action="append", default=[], help="读哪个特征(编号或名字)的一条")
    p.add_argument("--item", action="append", default=[], help="和 --reads-feature 配对:「有一种就算 1」这样的条目")
    p.add_argument("--use", action="append", default=[], help="和 --reads-feature 配对:block / require")
    p.add_argument("--segment", nargs="*", help="读哪一段(node)")
    p.add_argument("--lines", nargs="*", help="从哪几行推出(<记录编号>/<行号>)")
    p.add_argument("--sources", nargs="*", help="出自哪几个特征(编号或名字)")
    p.add_argument("--cuts", nargs="*", help="对着哪几份切法记录")
    p.add_argument("--threshold", help="门槛")
    p.add_argument("--by", nargs="*", help="门槛由哪几个样本定")
    p.add_argument("--why", help="一句理由")
    p.add_argument("--replace", action="store_true", help="从空的起(不保留没给的项)")
    p.add_argument("--remove", action="store_true", help="拿掉这条条件")
    p.add_argument("--round", help="按这一轮定格时的标注核(round 文件)")

    p = sub.add_parser("reading", help="skill 对他某一行话取的读法")
    p.add_argument("addr", help="<记录编号>/<行号>")
    p.add_argument("--text")
    p.add_argument("--remove", action="store_true")
    p.add_argument("--round", help="按这一轮定格时的标注取那一行(round 文件)")

    p = sub.add_parser("judge", help="skill 判的逐天")
    p.add_argument("fid")
    p.add_argument("days", nargs="+")
    p.add_argument("--value", required=True, help="upheld(还带毛病)/ cleared(不带)")
    p.add_argument("--why")
    p = sub.add_parser("unjudge", help="拿掉 skill 判的逐天")
    p.add_argument("fid")
    p.add_argument("days", nargs="+")

    p = sub.add_parser("tag", help="挂或换原因标签")
    p.add_argument("fid")
    p.add_argument("tag", help=";".join(f"{t} {use}" for t, use in TAG_USE.items()))
    p = sub.add_parser("untag", help="去掉原因标签")
    p.add_argument("fid")
    p = sub.add_parser("rename", help="node 改名")
    p.add_argument("old")
    p.add_argument("new_name")

    p = sub.add_parser("snapshot", help="把 round 文件里的快照写进会话段")
    p.add_argument("round")
    p.add_argument("--save-before", action="store_true", help="先把写之前的原样存成 <R>.mapping-before.yaml")
    return ap


def _mapping(a):
    """(mapping 文件, app 模块或 None)。"""
    if a.mapping:
        return Path(a.mapping), None
    from path2_web.annotation.revision import _find_mapping
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import mapping_path
    found = _find_mapping(a.pattern, PatternRegistry(a.apps_pkg))
    if found is None:
        raise ValueError(f"没有哪个已注册 app 的 mapping.yaml 写了 pattern {a.pattern!r}(还没有 app,或没注册上):"
                         "跑 round_state.py 看总览")
    return mapping_path(found[1]), found[1]


def _cfg(a, cfg):
    from path2_web.config import load_config, with_annotation_dir
    cfg = cfg if cfg is not None else load_config()
    return with_annotation_dir(cfg, a.annotation_dir) if a.annotation_dir else cfg


def _round(a, round_file: str) -> dict:
    """读 round 文件,核对它是这个 pattern 的。"""
    rnd = json.loads(Path(round_file).read_text(encoding="utf-8"))
    if rnd.get("pattern") != a.pattern:
        raise ValueError(f"round 文件 {round_file} 是 pattern {rnd.get('pattern')!r} 的,不是 {a.pattern!r}")
    return rnd


def _read(cfg, a, round_file=None) -> dict:
    """标注的读结果(只经 read_annotations;给了 round 文件按它定格时的标注)。"""
    from path2_web.annotation.store import read_annotations
    seen = _round(a, round_file)["snapshot"]["seen"] if round_file else None
    return read_annotations(cfg, as_of=seen)


def _records(state, pattern) -> dict:
    """标注里这个 pattern 的样本与反馈 {编号: 记录}(核读法、条件的行用)。"""
    from path2_web.annotation.revision import _pattern_objects
    samples, feedback = _pattern_objects(state, pattern)
    return {**samples, **feedback}


def _cut_records(state, pattern) -> dict:
    """标注里这个 pattern 的切法记录 {编号: 记录}(核条件对着的切法记录用)。"""
    return {x["id"]: {**x, "symbol": c["symbol"]} for c in state["charts"]
            for x in c.get("annotated_cuts", ()) if x["pattern"] == pattern}


def _question_types(cfg, a) -> dict:
    """这个 pattern 的题 {题号: 题型}(轮次目录里的题,只读)。"""
    from path2_web.annotation import questions
    from path2_web.config import rounds_dir
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
    return {q["id"]: q["type"] for q in questions.read(rounds, a.pattern).questions}


def _day_evidence(cfg, a):
    """say days、sample 的依据(规则一):--transcript 里他自己打的全部消息(原话要逐字落在其中一条里;库函数核),加上
    --question 给的那道题(他在会话里答的题,轮次目录里还摆着的);没给 --transcript 时消息为空(库函数拒写并说明)。"""
    from path2_web.annotation import ledger as L
    from path2_web.annotation import verbatim
    msgs = tuple(text for t in (a.transcript or ()) for _loc, text in verbatim.texts(Path(t), verbatim.WORDS))
    question = None
    if a.question:
        from path2_web.annotation import questions
        from path2_web.config import rounds_dir
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
        try:
            question = questions.find(rounds, a.question)
        except questions.Refused as e:
            raise ValueError(f"找不到题 {a.question}:{e}") from None
    return L.DayEvidence(question=question, messages=msgs)


def _show(L, led, page, said=None) -> str:
    """show 的打印:账本现在的每一样,一行一样;他说的每一处和页面上的作答取晚的(L 是账本模块,led 是读出的账本,
    page 是页面上各处的值;said 是现在作数的对话样本 {一处的键: 那一条}(L.said_samples),对整天的判断照它注明
    盖掉了页面上哪几张、或页面上的不比它早、现在以页面为准)。"""
    out = []
    if led.legacy:
        conv = led.conversion
        out.append(f"账本是旧格式(只读;下面是转成新形状之后的样子)。待迁移那一组 {len(conv.to_migrate)} 句,"
                   "逐句去处见 convert")
    sk, us = led.by_session, led.user
    for w, c in (sk.get("conditions") or {}).items():
        out.append(f"条件 {w}: " + json.dumps(c, ensure_ascii=False))
    for k, v in (sk.get("readings") or {}).items():
        out.append(f"读法 {k} #{v['mark']}: {v['text']}")
    for f, ds in (sk.get("days") or {}).items():
        for d, v in ds.items():
            out.append(f"skill 判的 {f} {d}: {v['value']}")
    values = L.now(led.session, page)
    shown = L.tags_now(led.session, values)
    for f, t in (sk.get("tags") or {}).items():
        out.append(f"原因标签 {f}: {t}" + ("" if f in shown else "(他现在没说着不再作数,读的时候不作数)"))
    for key, v in values.items():
        extra = "".join(f" {k}={x}" for k, x in v.extra)
        note = ""
        if key.startswith("sample ") and said is not None:
            s = said.get(key)
            note = ("(页面上同一天有不比它早的样本,现在以页面为准)" if s is None else
                    f"(盖掉了页面上同一天的样本 {'、'.join(s['covers'])})" if s["covers"] else "")
        out.append(f"他说的 {key} = {v.value}{extra}({'页面上' if v.source == 'page' else '对话里'} {v.at})"
                   + (f"「{v.quote}」" if v.quote else "") + note)
    for t in us.get("todos") or []:
        links = "".join(f" {k}={'、'.join(t[k]) if k == 'feedback' else t[k]}"
                        for k in ("question", "feedback", "single_task") if t.get(k))
        out.append(f"待办 {t['id']}({t['when']}{links}):{t['what']}" + (f"「{t['quote']}」" if t.get("quote") else ""))
    return "\n".join(out) or "账本是空的"


def _convert(led, as_json: bool) -> str:
    """convert 的打印:旧格式账本逐句去了哪、待迁移那一组有几句(as_json 打印成 JSON,连同转出的新形状)。"""
    if not led.legacy:
        return "账本是新格式:没有要转的"
    conv = led.conversion
    if as_json:
        import dataclasses
        return json.dumps({"sentences": [dataclasses.asdict(s) for s in conv.sentences], "to_migrate": conv.to_migrate,
                           "notes": conv.notes, "session": conv.session}, ensure_ascii=False, indent=1)
    out = [f"第 {s.row} 行 {s.where}({s.head})第 {s.k} 句 {s.date or ''} → {'、'.join(s.to)}"
           + (f" [{s.place}]" if s.place else "") + f":{s.why}" for s in conv.sentences]
    out.append(f"待迁移 {len(conv.to_migrate)} 句;别的说明:{';'.join(conv.notes) or '无'}")
    return "\n".join(out)


def run(a, cfg: dict | None = None) -> str:
    """照子命令读或写账本,返回要打印的说明;拒写抛 ValueError(LedgerError)。cfg 给要读标注的子命令用。"""
    from path2_web.annotation import ledger as L
    path, mod = _mapping(a)
    kw = {"mod": mod}
    if a.cmd in ("show", "convert"):
        led = L.load(path)
        if a.cmd == "convert":
            return _convert(led, a.json)
        try:
            read = _read(_cfg(a, cfg), a)
            page = L.page_values(read, a.pattern)
        except (OSError, ValueError) as e:
            read, page = None, {}
            print(f"(标注读不出,只按账本:{e})")
        said = {s["id"]: s for s in L.said_samples(led.session, read, a.pattern)}
        return _show(L, led, page, said)
    if a.cmd == "snapshot":
        _round(a, a.round)
        return L.write_round_snapshot(a.round, path, save_before=a.save_before, **kw)
    if a.cmd in ("say", "unsay"):
        if a.kind in ("days", "sample") and len(a.target) > 2:
            places = [L.place_key(a.kind, a.target[0], d) for d in a.target[1:]]
        elif a.kind == "escalation" and len(a.target) > 1:
            places = [L.place_key("escalation", f) for f in a.target]
        else:
            places = [L.place_key(a.kind, *a.target)]
        if a.cmd == "unsay":
            return L.unsay(path, places, **kw)
        c = _cfg(a, cfg)
        qt = _question_types(c, a) if a.kind == "answer" else None
        extra = {"charts": a.charts, "scope": a.scope, "other": a.other or None}
        read = _read(c, a)
        fids = None
        if a.feature:
            from path2_web.annotation.ledger_legacy import find_feature
            fids = list(dict.fromkeys(find_feature(x, read["state"]["features"])["id"] for x in a.feature))
        evidence = _day_evidence(c, a) if a.kind in ("days", "sample") else None
        page = {**L.page_values(read, a.pattern), **(L.page_sample_values(read, a.pattern) if a.kind == "sample" else {})}
        said = L.say(path, places, a.value, a.quote, at=a.at, extra={k: v for k, v in extra.items() if v is not None},
                     page=page, question_types=qt, features=fids, evidence=evidence, **kw)
        return said + "\n" + TELL
    if a.cmd == "todo":
        if a.todo_cmd == "add":
            return L.add_todo(path, a.what, a.quote, a.when, at=a.at, question=a.question, feedback=a.feedback,
                              single_task=a.single_task, **kw) + "\n" + TELL_TODO
        return L.remove_todo(path, a.tid, **kw)
    if a.cmd == "cond":
        if a.remove:
            return L.remove_condition(path, a.where, **kw)
        if not (len(a.reads_feature) == len(a.item) == len(a.use)):
            raise ValueError("--reads-feature、--item、--use 要一样多次,按次序配对")
        need = a.reads_feature or a.sources or a.cuts or a.lines
        state = _read(_cfg(a, cfg), a, a.round)["state"] if need else None
        reads = None
        if a.reads_pattern or a.reads_feature:
            reads = [{"pattern": x} for x in a.reads_pattern] + [
                {"feature": f, "item": i, "use": u} for f, i, u in zip(a.reads_feature, a.item, a.use)]
        threshold = {"value": a.threshold, "by": a.by or []} if a.threshold is not None else None
        return L.set_condition(path, a.where, from_ids=a.from_ids, reads=reads, segment=a.segment, lines=a.lines,
                               sources=a.sources, cuts=a.cuts, threshold=threshold, why=a.why, replace=a.replace,
                               features=state["features"] if state else None,
                               cut_records=_cut_records(state, a.pattern) if state and a.cuts else None,
                               records=_records(state, a.pattern) if state and a.lines else None, **kw)
    if a.cmd == "reading":
        if a.remove:
            return L.remove_reading(path, a.addr, **kw)
        rid, _, k = a.addr.rpartition("/")
        if not rid or not k.isdigit():
            raise ValueError(f"要写成 <记录编号>/<行号>: {a.addr!r}")
        if a.text is None:
            raise ValueError("要给 --text(你取的读法),或 --remove")
        state = _read(_cfg(a, cfg), a, a.round)["state"]
        return L.set_reading(path, rid, int(k), a.text, records=_records(state, a.pattern), **kw)
    if a.cmd == "judge":
        return L.judge(path, a.fid, a.days, a.value, why=a.why, page=L.page_values(_read(_cfg(a, cfg), a), a.pattern),
                       **kw)
    if a.cmd == "unjudge":
        return L.unjudge(path, a.fid, a.days, **kw)
    if a.cmd == "tag":
        page = L.page_values(_read(_cfg(a, cfg), a), a.pattern) if a.tag == "redefined" else None
        return L.set_tag(path, a.fid, a.tag, page=page, **kw)
    if a.cmd == "untag":
        return L.remove_tag(path, a.fid, **kw)
    if a.cmd == "rename":
        return L.rename_node(path, a.old, a.new_name, **kw)
    raise ValueError(f"认不出的子命令 {a.cmd}")


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 只给要读标注的子命令用,缺省读网页那份配置(测试传临时标注目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    try:
        print(run(a, cfg))
        code = 0
    except (ValueError, OSError, yaml.YAMLError) as e:   # LedgerError 是 ValueError
        print(f"{'没写' if a.cmd in WRITES else '读不了'}：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
