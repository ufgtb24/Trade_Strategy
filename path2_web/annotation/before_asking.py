"""出题之前要有的两份产物,由出题前的检查(round_checks.check_plan 的 before_answers 模式,命令 check.py plan <R>
--before-answers)核对:事实核对的结果,和这一轮要问的逐天题的「按字面读」判读。

为什么要有它
------------
处理清单里写给用户看的日期、段的起止、读数、引的原话,用户照着做选择;事实错了,他的选择就建在错的前提上而他
看不出来。会话自查用的是自己写题时的同一套错前提,查不出;这件事交给不带会话笔记的独立核对员做(annotation-round
skill 的 references/agents.md)。光有规矩会被跳过,所以出题前的检查查产物在不在、核后有没有改过、每处问题有没有处理。
它证明不了产物是不是独立核对员写的、核对员有没有漏报,只保证这一步没被跳过、核完没被悄悄改。

事实核对的结果
--------------
文件:round 文件旁、名字 `<R 去掉 .json>.factcheck*.md` 的全部(分组并行时一组一份,如 `….factcheck.1-2-3.md`;
重核写新的一份,如 `….factcheck.4.re.md`,不覆盖第一遍那份:认重核靠它;结果写走了样、删掉那一节重派的写
`….factcheck.4.redo.md`,不算重核,和 `.re.md` 分开免得撞名)。每条一节,节首一行 `<!-- @factcheck N <摘要值> -->`(N 是清单序号,摘要值由
plan_marks.item_stamp 对第 N 条正文算,命令 check.py factcheck-stamp <R> N… 打印这一行)。节里每处问题一行,以
`- 错：`、`- 撑不住：`、`- 口径没写清：`、`- 核不了：`、`- 核过、对的：` 起头;前三种下面要有一行缩进的
`处理：…`(会话写:改了正文,或不改及引出的反驳它的工具输出);核不了、核过的不要求。会话只改了措辞、事实没动的,
在那一节写一行 `处理：只改措辞，事实没动 <新摘要值>`,这个值也算这一节核过的正文。重核那一节又核出错、会话照它给的
事实改了正文的(停止线不许核第三遍),在重核那一节写一行 `处理：照这一节「错：『原句』」那一处的事实改了正文，不再重核
<新摘要值>`(只认这一种写法:要写明照的是哪一处「错」,复盘时看得出改的依据;没点名的报出来),同样算这一节核过的
正文;之后再改正文照常算核后改过;这一行只在重核的节里认:这一条在别的核对文件里没有旧节(第一遍核对)的,报出来,
照旧改正文后重核一次。一节里有几行带新摘要值的处理行时,以最后一行为准。

要核的条:第一段每一条,第二段没写 @defer 的每一条(这一轮要问的;不问的在写清单时就写 @defer)。第三段不核。
结论行的冒号全角半角都认;一节里至少要有一行认得出的结论,顶格的列表行认不出的报出来(核对员写走了样,检查要看得见,
不悄悄放行);处理行缩进在那一处下面,顶格写的也挂到上一处。

每条要有恰好一节的摘要值(或那一节最后一行带新摘要值的处理行的值)等于第 N 条现在的正文,那一节里前三种问题都要有处理行;对得上的
节不止一份(重派了却没删旧的)时报出来,请删掉旧文件里这一条的那一节(按组写的文件里别的条的节留着),不替会话挑。
认节按摘要值,不按条号:挪段、插题后重排了序号,核过的不算改过。摘要值对不上的节当作核的是改之前的正文,不算数。
摘要值只在出题前核。答题之后(完整检查、走完、续跑判断)改查 presence_problems:每条有核对、处理过,不核摘要值——
答题后补的标记、交还后追加的「更正见报告第 N 条」不该让核对作废,但跳过了出题前那次核对的照样拦得住。

逐天题的判读
------------
文件:`<R 去掉 .json>.unjudged.md`。按反馈分块,块头 `## <反馈编号>`;每天一行 `- <日期>：读不出 | …`、
`- <日期>：不带着 | …`、`- <日期>：带着 | …`;最后一个非空行 `<!-- @done <app 版本指纹> -->`。
要判的:第二段没写 @defer 的条里写了 `unjudged:<反馈编号>` 的(那一条就是这条反馈的逐天题;清单把逐天题写成这个
编号,别的题覆盖同一条反馈不算逐天题)。
每条要有一块,和这条现算的还没评日子(判法 match.feedback_check,他的正样本日、已逐天表过态的不算)逐天对上——缺的、
多的都报,每行写的是三种之一;@done 的指纹要等于现在的 app(app 改过,看图看到的就不是题里那一版,要重判)。这一项也只在
出题前查;答题之后只查问了的逐天题有那一块(presence_problems),不核日子和指纹:题答完、app 一改指纹必然对不上。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping, Optional

from path2_web.annotation import plan_marks

FINDINGS = ("错", "撑不住", "口径没写清", "核不了", "核过、对的")
MUST_HANDLE = ("错", "撑不住", "口径没写清")
LITERAL = ("读不出", "不带着", "带着")

_FC_MARK = re.compile(r"^<!--\s*@factcheck\s+(\d+)\s+([0-9a-f]{8})\s*-->$")
_FINDING = re.compile(r"^[-*]\s*(" + "|".join(FINDINGS) + r")\s*[：:]")
_HANDLED = re.compile(r"^\s*(?:[-*]\s*)?处理\s*[：:]")
_REWORD = re.compile(r"处理\s*[：:]\s*只改措辞[，,]\s*事实没动\s*([0-9a-f]{8})")
_APPLIED = re.compile(r"处理\s*[：:]\s*照这一节「.+?」那一处的事实改了正文[，,]\s*不再重核\s*([0-9a-f]{8})")
_APPLIED_LOOSE = re.compile(r"处理\s*[：:]\s*照这一节.*?改了正文[，,]\s*不再重核")   # 没点名是哪一处的写法:拒收
_LIST = re.compile(r"^[-*]\s")
_DONE = re.compile(r"^<!--\s*@done\s+(\S+)\s*-->$")
_DAY_LINE = re.compile(r"^[-*]\s*(\d{4}-\d{2}-\d{2})\s*[：:]\s*(" + "|".join(LITERAL) + r")\b")


@dataclass
class FactSection:
    """事实核对结果里的一节。"""
    item: int
    stamps: set
    file: str
    line: int
    unhandled: list = field(default_factory=list)     # [(种类, 行号)]:前三种问题下面没有处理行的
    findings: int = 0                                 # 认得出的结论行(五种之一)有几行
    unknown: list = field(default_factory=list)       # 顶格的列表行里认不出的:[行号]
    extra: Optional[tuple] = None                     # 最后一行带新摘要值的处理行:(摘要值, 是不是「照这一节改了正文」, 行号)
    loose: list = field(default_factory=list)         # 「照这一节改了正文，不再重核」没点名是哪一处的:[行号]


def factcheck_files(round_path) -> list[Path]:
    """round 文件旁的全部事实核对结果文件(按名字排)。"""
    r = Path(round_path)
    return sorted(r.parent.glob(f"{r.stem}.factcheck*.md"))


def parse_factcheck(text: str, name: str = "") -> list[FactSection]:
    """一份事实核对结果解析成各节(格式见模块说明);节首标记之前的字不属于任何一节。"""
    out: list[FactSection] = []
    cur: Optional[FactSection] = None
    pending: Optional[tuple] = None          # 上一处要处理、还没见到处理行的问题
    for ln, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        m = _FC_MARK.match(line)
        if m:
            if cur is not None and pending is not None:
                cur.unhandled.append(pending)
            cur, pending = FactSection(item=int(m.group(1)), stamps={m.group(2)}, file=name, line=ln), None
            out.append(cur)
            continue
        if cur is None:
            continue
        for x in _REWORD.finditer(raw):
            cur.extra = (x.group(1), False, ln)
        for x in _APPLIED.finditer(raw):
            cur.extra = (x.group(1), True, ln)
        if _APPLIED_LOOSE.search(raw) and not _APPLIED.search(raw):
            cur.loose.append(ln)
        top = not raw.startswith((" ", "\t"))
        f = _FINDING.match(line) if top else None
        if f:
            if pending is not None:
                cur.unhandled.append(pending)
            cur.findings += 1
            pending = (f.group(1), ln) if f.group(1) in MUST_HANDLE else None
        elif _HANDLED.match(raw):          # 处理行:缩进在那一处下面;顶格写的也挂到上一处
            pending = None
        elif top and _LIST.match(line):
            cur.unknown.append(ln)
    if cur is not None and pending is not None:
        cur.unhandled.append(pending)
    for sec in out:                      # 带新摘要值的处理行以最后一行为准
        if sec.extra is not None:
            sec.stamps.add(sec.extra[0])
    return out


def factcheck_items(marks: plan_marks.PlanMarks, after_answers: bool = False) -> list[int]:
    """要核的条(按序号):第一段每一条,加上第二段这一轮要问的——出题前是没写 @defer 的每一条;答题之后是有回答
    (@answer / @days / @redefined)的每一条(问过的题不因 @defer 写晚、写错而漏查)。"""
    def asked(n: int) -> bool:
        return marks.answered(n) if after_answers else n not in marks.deferred
    return [n for n, it in sorted(marks.items.items()) if it.section == 1 or (it.section == 2 and asked(n))]


def factcheck_problems(round_path, plan_text: str, marks: plan_marks.PlanMarks) -> list[str]:
    """事实核对这一项的问题(每项一句;核法见模块说明)。没有要核的条时为空。"""
    need = factcheck_items(marks)
    if not need:
        return []
    files = factcheck_files(round_path)
    stem = Path(round_path).stem
    if not files:
        return [f"还没有事实核对结果({stem}.factcheck*.md):清单第 {'、'.join(map(str, need))} 条要先核对再出题"]
    sections = _sections_of(round_path)
    probs = []
    stamps = {n: plan_marks.item_stamp(plan_marks.item_text(plan_text, marks, n) or "") for n in marks.items}
    for n in need:
        now = stamps[n]
        others = {v for k, v in stamps.items() if k != n}
        # 同号的节里,对得上别的条现在正文的(重排序号前核的是那一条)不算这一条的
        mine = [s for s in sections if s.item == n and not (s.stamps & others)]
        live = _by_stamp(n, now, sections)
        loose = [f"{s.file} 第 {ln} 行" for s in mine + [x for x in live if x not in mine] for ln in s.loose]
        if loose:
            probs.append(f"清单第 {n} 条的「照这一节改了正文，不再重核」没写明照的是哪一处({'、'.join(loose)}):"
                         "写成「处理：照这一节「错：『原句』」那一处的事实改了正文，不再重核 <新摘要值>」")
            continue
        if len(live) > 1:
            probs.append(f"清单第 {n} 条在几份核对结果里都对得上现在的正文({'、'.join(f'{s.file} 第 {s.line} 行' for s in live)}):"
                         "删掉旧文件里这一条的那一节(同一份文件里别的条的节留着),只留一节")
            continue
        if not live:
            if mine or any(s.item == n for s in sections):     # 同号的节都是重排序号前别的条的:不列它们的摘要值
                was = f"核对结果里是 {'、'.join(sorted(x for s in mine for x in s.stamps))}," if mine else ""
                probs.append(f"清单第 {n} 条核过之后改过({was}现在的正文是 {now}):改了事实的只为这几条重核;只改措辞的在那一节写一行"
                             f"「处理：只改措辞，事实没动 {now}」;重核的那一节核出错、照它改了正文的,在重核那一节写一行"
                             f"「处理：照这一节「错：『原句』」那一处的事实改了正文，不再重核 {now}」")
            else:
                probs.append(f"清单第 {n} 条没有核对结果(要有一节以 {plan_marks.stamp_mark(n, now)} 起头)")
            continue
        sec = live[0]
        if sec.extra is not None and sec.extra[1] and sec.extra[0] == now \
                and not any(o.file != sec.file and o.item == sec.item for o in sections):
            stem = Path(round_path).stem
            probs.append(f"清单第 {n} 条第一遍核对的节({sec.file} 第 {sec.extra[2]} 行)写了「照这一节…改了正文，不再重核」:"
                         "这一行只在重核的节里认(这一条在别的核对文件里要有第一遍那一节);第一遍核出的错改了正文,"
                         "照旧为这一条重核一次。第一遍的核对结果被覆盖了的同样要重核,重核写新文件名"
                         f"(如 {stem}.factcheck.{n}.re.md),不覆盖第一遍那份")
            continue
        probs += _section_problems(n, sec)
    return probs


def _by_stamp(n: int, stamp: str, sections: list) -> list:
    """摘要值等于第 n 条现在正文的节:认节按摘要值,不按条号——挪段、插题后重排了序号,核过的不算改过。同号的
    优先(两条正文一字不差时不串);同号的没有,才取别的号上对得上的。"""
    hit = [s for s in sections if stamp in s.stamps]
    return [s for s in hit if s.item == n] or hit


def _section_problems(n: int, sec: FactSection) -> list[str]:
    """一节核对结果自身的问题:一行认得出的结论都没有、有认不出的列表行、前三种问题没有处理行。"""
    probs = []
    redo = f"删掉这一节,为这一条重派,写进 {sec.file.split('.factcheck')[0]}.factcheck.{n}.redo.md(不算重核)"
    if not sec.findings:
        probs.append(f"清单第 {n} 条的核对结果({sec.file} 第 {sec.line} 行那一节)一行认得出的结论都没有:每处问题一行,"
                     f"以「- {'：」「- '.join(FINDINGS)}：」之一开头,没有问题的也写「- 核过、对的：…」;{redo}")
    for ln in sec.unknown:
        probs.append(f"清单第 {n} 条的核对结果里 {sec.file} 第 {ln} 行认不出:结论行以「- 错：」等五种之一开头,"
                     f"处理行写「处理：…」缩进在那一处下面;核对员写走了样的,{redo}")
    for kind, ln in sec.unhandled:
        probs.append(f"清单第 {n} 条的核对结果里「{kind}」那一处({sec.file} 第 {ln} 行)下面没有「处理：」行"
                     "(改了正文就重核那几条;不改,写明为什么并引出反驳它的工具输出)")
    return probs


def _sections_of(round_path) -> list[FactSection]:
    out: list[FactSection] = []
    for f in factcheck_files(round_path):
        out += parse_factcheck(f.read_text(encoding="utf-8"), f.name)
    return out


def asked_unjudged(marks: plan_marks.PlanMarks, after_answers: bool = False) -> dict:
    """这一轮要问的逐天题:{反馈编号: 清单序号}——第二段要问的条(同 factcheck_items 的口径)里写的
    unjudged:<反馈编号>。"""
    out = {}
    asked = set(factcheck_items(marks, after_answers))
    for n, it in sorted(marks.items.items()):
        if it.section == 2 and n in asked:
            for t in it.tokens:
                kind, _, fid = t.partition(":")
                if kind == plan_marks.UNJUDGED:
                    out.setdefault(fid, n)
    return out


def presence_problems(round_path, marks: plan_marks.PlanMarks, plan_text: Optional[str] = None,
                      app_changed: bool = False) -> list[str]:
    """答题之后(完整检查、走完、续跑判断)只查两份产物在不在、处理过没有,不查摘要值和指纹:答后补的标记、交还后追加的
    「更正见报告第 N 条」会改正文,app 也改过。范围是第一段每条、第二段有回答的每条(factcheck_items 答题后的口径)。
    按条判:这一条至少有一节合格的核对结果就放行——认得出至少一行结论、没有认不出的列表行、每处「错 / 撑不住 /
    口径没写清」都有处理行。同一条的旧节(改了正文、重核过的)不用补处理行:合格的新节在就够;空节、写走了样的节
    不算有。问了的逐天题在判读文件里有那一块。认节:给了 plan_text 时先按摘要值认(同 factcheck_problems,重排序号
    不串),对不上(答后改过正文)再按条号认。

    写了 @unchecked 的条(app 改过之后才发现缺核对,核对员核不了清单里那一版):app_changed(现在的 app 版本指纹和
    定格时不同)时这一条不要核对结果、它问的逐天题不要判读那一块;app 没改过时这个标记不认,报出来——照常补派核对、
    跑出题前的检查(口子只在核不了的时候开)。"""
    probs = []
    need = factcheck_items(marks, after_answers=True)
    sections = _sections_of(round_path) if need else []
    skip = set()
    for n in sorted(marks.unchecked):
        if app_changed:
            skip.add(n)
        else:
            probs.append(f"清单第 {n} 条写了 @unchecked,可 app 没改过(版本指纹和定格时一样):核对还核得了,照常补派核对、"
                         "跑出题前的检查,再去掉这一行")
    for n in need:
        if n in skip:
            continue
        text = plan_marks.item_text(plan_text, marks, n) if plan_text is not None else None
        mine = (_by_stamp(n, plan_marks.item_stamp(text), sections) if text is not None else []) \
            or [sec for sec in sections if sec.item == n]
        if not mine:
            probs.append(f"清单第 {n} 条没有事实核对结果:出题前那次核对没做(第一段的条、第二段问了的条都要核)")
        elif not any(not _section_problems(n, sec) for sec in mine):    # 一节合格的都没有:各节的毛病都报
            for sec in mine:
                probs += _section_problems(n, sec)
    asked = asked_unjudged(marks, after_answers=True)
    if asked:
        path = unjudged_path(round_path)
        blocks = parse_unjudged(path.read_text(encoding="utf-8"))[0] if path.is_file() else {}
        for fid, n in sorted(asked.items()):
            if fid not in blocks and n not in skip:
                probs.append(f"清单第 {n} 条问了 {fid} 的逐天题,{path.name} 里没有它那一块:出题前那次判读没做")
    return probs


def unjudged_path(round_path) -> Path:
    r = Path(round_path)
    return r.with_name(f"{r.stem}.unjudged.md")


def parse_unjudged(text: str) -> tuple[dict, Optional[str]]:
    """逐天判读文件 → ({反馈编号: {日期: 三种之一}}, @done 的指纹或 None:只认最后一个非空行)。"""
    blocks: dict = {}
    cur = None
    for raw in text.split("\n"):
        line = raw.strip()
        h = re.match(r"^##\s+(f-\S+)\s*$", line)
        if h:
            cur = blocks.setdefault(h.group(1), {})
            continue
        d = _DAY_LINE.match(line)
        if d and cur is not None:
            cur[d.group(1)] = d.group(2)
    last = next((x.strip() for x in reversed(text.split("\n")) if x.strip()), "")
    done = _DONE.match(last)
    return blocks, (done.group(1) if done else None)


def unjudged_problems(round_path, marks: plan_marks.PlanMarks, open_days: Mapping[str, list],
                      app_ver: Optional[str], said: Optional[Mapping[str, Iterable[str]]] = None) -> list[str]:
    """逐天判读这一项的问题(出题前)。要判的是 asked_unjudged 认出的逐天题;open_days 是 {反馈编号: 还没评的日子}
    (按定格时的账本,挂 redefined 的已除外);app_ver 是现在的 app 版本指纹(没有 app 为 None:不核指纹);said 是
    {反馈编号: 现在账本里已有逐天判断的日子}。缺哪几天按扣掉 said 之后的日子比(答过的那几天摘要里已经不列,补派的
    判读判不到它们);多判了哪几天仍按定格时的全部日子比(出题前写好的判读,答一道记一道之后不该变成多判)。"""
    said = said or {}
    asked = {fid: (n, list(open_days.get(fid) or ())) for fid, n in asked_unjudged(marks).items()}
    if not asked:
        return []
    path = unjudged_path(round_path)
    if not path.is_file():
        return [f"还没有逐天题的判读({path.name}):清单第 {'、'.join(sorted({str(n) for n, _ in asked.values()}, key=int))} "
                "条要出逐天题,先判读再出题"]
    blocks, done = parse_unjudged(path.read_text(encoding="utf-8"))
    probs = []
    if done is None:
        probs.append(f"{path.name} 末行没有 <!-- @done <app 版本指纹> -->:判读没写完,重派")
    elif app_ver is not None and done != app_ver:
        probs.append(f"{path.name} 是按另一版 app({done})判的,现在是 {app_ver}:重派")
    for fid, (n, days) in sorted(asked.items()):
        got = blocks.get(fid)
        if got is None:
            probs.append(f"{path.name} 里没有 {fid}(清单第 {n} 条的逐天题)那一块")
            continue
        done_days = set(said.get(fid) or ())
        lack = [d for d in days if d not in got and d not in done_days]
        if lack:
            probs.append(f"{path.name} 里 {fid} 缺这几天的判读:{'、'.join(lack)}")
        extra = sorted(set(got) - set(days))
        if extra:
            probs.append(f"{path.name} 里 {fid} 多判了不是还没评的日子:{'、'.join(extra)}(他的正样本日、已逐天表过态的"
                         "不判;照摘要里这条那一块的日子重派)")
    return probs
