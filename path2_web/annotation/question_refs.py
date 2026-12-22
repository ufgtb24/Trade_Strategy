"""题引的标注:题面分条(items)、哪条过时了、题还摆不摆(他 2026-12-22 定)。纯计算,不读文件:标注的历次修改(history)由
调用方经 store.record_history 读好传进来。

一条(item)
-----------
{role, symbol, start, end, ref?, quote?, said?, text?, was?}:
- role 是它在哪边:asked 是这道题要他判的,compare 是拿来比的例子(如他的正样本),against 是他另一处和 asked 对不上的说法;
- ref:引的那条标注的编号(反馈 f-…、样本 s-…);没有标注可指的(只是某只股票某天)不带,这种永远不过时;
- symbol、start、end:股票与日子(样本、只一天的,起止同一天);quote:他的原话(整条,或其中一截);said:他写下它的日子
  (本机日期:标注里最早一版带着这截原话的;没有原话的取第一版);
- text:会话写的一句事实;
- was:写稿那一刻这条标注的样子(side),之后拿它和现在的比。存在题里而不按时刻去历史里取:题的稿先写、后摆,摆题的
  机器也可能还没同步到另一台的修改。
不带股票的一句(word):{role, quote, source, said} 是他在对话里说的、账本记着的原话(source 是出处,写稿时照
feature_write.source_problems 逐字核过),{role, text} 是会话写的一句事实。它们没有标注可比,永远不过时。

题上的几条从哪来(items_of)
---------------------------
- 新样子的选择题:题文件里的 items(写稿时 build 照标注备齐,会话只写 ref、role、text 和要引的一截原话);
- 逐天题:它的 feedback 就是唯一的一条 asked,was 是题里存的 marked、lines;
- 旧样子的题(题干是一整段字)、该不该买的题:照题面认出他的反馈(_recognised),不一定认得全,所以只标过时、不拿来
  决定摆不摆;起草题不认(出处在写进定义时另核)。
_recognised:题面里写着这条反馈的股票(或题就贴在这只股票上),并且用「」『』照抄了它的一截原话(about 整句也算一截);
比的时候不看空白和标点,省略号两边各算一截,不到 MIN_CHARS 个字的要等于它的一整行。同一只股票上有几条都写着这句的,取
题面写着起点、或题贴着的那天落在起止里的那条;分不出就都算。取摆题那一刻的那版;照抄的话那一刻哪条里都找不到,才往前
找带着它的最晚一版。

过时(look)
-----------
和 was 比,这几样有一样变了就算过时,不判意思变没变:起止(样本日)、每一行的字(不看空白)、每一行挂的 node、现象时段、
拨过的那一头(只认可、没拨动的不算)、样本的正负、反馈的这一天 / 这一族与该买 / 不该买;删掉的、挪到别的 pattern 的也算。不算的:样本增减框;给特征改名、合并
特征时页面把引用它的原话一起换了字(特征叫过的几个名字当同一个字比);特征定义(多半是会话起草、他点头后写的)。
是比出来的、不另存:他改回原样,就又有效。was 那一版在这台机器读到的历次修改里一次都没出现过的(题先同步到、标注还没
到),不判,当没过时。

题还摆不摆:问的事不在了(gone)就收走——要他判的那边全过时,或和它对不上的那边(against)全过时(两处已经不打架了);一边
有一条没过时(没有标注可比的原话、图也算,会话写的事实不算)就照摆。compare 的不算在内,旧样子的题不收。页面随时照现在的标注算;下一轮定格时由脚本给还收着的写结束记录(backlog.close_outdated),此后会话那一侧也不再当它摆着。
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Callable, Mapping, Optional, Sequence

from path2_web.annotation import store
from path2_web.annotation import feature_write as FW
from path2_web.annotation.heads import agrees, block_cut, cut_form, record_day
from path2_web.annotation.questions import ASKED, DAY, DRAFT, ITEM_ROLES, JUDGED, PLACES, Refused
from path2_web.annotation.skill_days import lines_of
from path2_web.annotation.verbatim import squeeze

MIN_CHARS = 4            # 题面里照抄的一截原话,至少几个字才拿来认反馈
_QUOTED = re.compile(r"「([^「」]+)」|『([^『』]+)』")
_ELLIPSIS = re.compile(r"…+|\.{3,}")
_NOT_WORDS = re.compile(r"[\s，。、；：！？,.;:!?（）()“”\"'·]+")
_CHART = re.compile(r"(\S+)\s+(\d{4}-\d{2}-\d{2})(?:\s*[～~]\s*(\d{4}-\d{2}-\d{2}))?")


# ---------------------------------------------------------------- 标注在某一刻的样子

def stamp(at: str) -> str:
    """UTC 时刻 YYYY-MM-DDTHH:MM:SSZ(旧账本里只到天)写成批次时间戳的样子,取这一秒、这一天的末尾,按字串比先后。"""
    s = at.replace("-", "").replace(":", "").rstrip("Z")
    return (s if "T" in s else s + "T235959") + ".999Z"


def _value(versions: Sequence[tuple], by: Optional[str]) -> Optional[dict]:
    """到批次时间戳 by 为止(None 是现在)的最后一版;还没有、删了为 None。"""
    seen = [v for ts, v in versions if by is None or ts <= by]
    return seen[-1] if seen else None


def _cuts(history: Mapping, symbol: str, pattern: str, by: Optional[str]) -> list:
    """那一刻这只股票、这个 pattern 的切法记录。"""
    now = (_value(vs, by) for vs in history["cuts"].values())
    return [c for c in now if c is not None and c["symbol"] == symbol and c["pattern"] == pattern]


def _dialed(record: Mapping, line: Mapping, cuts: Sequence[Mapping]) -> list:
    """这一行挂的 node 上他拨过、否认、补认的:[[node, 哪一种, 起, 止]],没拨动的那一头为 None。只认可的不列。"""
    out = []
    for block in line.get("nodes") or ():
        c = block_cut(block, cuts, record_day(record))
        ends = [] if c is None else [None if c.get(k) is None or (c["seen"] and agrees(c, k)) else c[k] for k in ("start", "end")]
        if c is not None and (c.get("deny") or c.get("add") or any(ends)):
            out.append([block["node"], cut_form(c), *ends])
    return out


_MARKS = ("judgment", "target", "answer", "other")      # 一整条标注上的几样:样本的正负;反馈的范围、该不该买、别的毛病


def _written(rows: Sequence[Mapping]) -> list[dict]:
    """去掉什么都没写的行(没有字,也没挂 node、没标现象时段)。"""
    return [dict(r) for r in rows if r["body"].strip() or set(r) - {"body"}]


def side(record: Mapping, cuts: Sequence[Mapping] = ()) -> dict:
    """一条标注(反馈、样本)给人看、拿来比的几样:{start, end, _MARKS 里有的, lines: [{body, nodes?, stretch?, cuts?}]}。"""
    rows = lines_of(record)
    for row, line in zip(rows, record.get("lines") or ()):
        if dialed := _dialed(record, line, cuts):
            row["cuts"] = dialed
    days = {"start": record["start"], "end": record["end"]} if "start" in record else {"start": record["date"], "end": record["date"]}
    return {**days, **{k: record[k] for k in _MARKS if k in record}, "lines": _written(rows)}


def _side_at(ref: str, pattern: str, history: Mapping, by: Optional[str]) -> Optional[dict]:
    """标注 ref 在那一刻的样子;没有、删了、挪到别的 pattern 的为 None。"""
    v = _value(history["records"].get(ref, ()), by)
    return None if v is None or v["pattern"] != pattern else side(v, _cuts(history, v["symbol"], pattern, by))


def _same_names(renames: Sequence[tuple]) -> list[tuple[str, str]]:
    """改过名、合并过的特征:[(名字, 同一个特征的几个名字共用的记号)],长的名字在前(短的可能是长的一截)。"""
    group: dict = {}
    for _ts, old, new in renames:
        both = group.get(old, {old}) | group.get(new, {new})
        group.update({n: both for n in both})
    return [(n, f"\x00{sorted(group).index(min(group[n]))}\x00") for n in sorted(group, key=len, reverse=True)]


def _one_name(body: str, names: Sequence[tuple[str, str]]) -> str:
    """一个特征叫过的几个名字换成同一个记号(names 是 _same_names 的结果)。"""
    for name, mark in names:
        body = body.replace(name, mark)
    return body


def differs(was: Mapping, now: Optional[Mapping], renames: Sequence[tuple] = ()) -> bool:
    """这条标注从 was 到 now 改没改过(模块说明「过时」);now 为 None 是删了、挪走了。"""
    if now is None:
        return True
    names = _same_names(renames)

    def words(body: str) -> str:
        return "".join(_one_name(body, names).split())

    def content(s: Mapping) -> tuple:                    # 旧写法几行话在一个 body 里:拆开比
        return s["start"], s["end"], [s.get(k) for k in _MARKS], [
            (words(part), sorted(ln.get("nodes") or ()), ln.get("stretch"), sorted(ln.get("cuts") or (), key=str))
            for ln in s["lines"] for part in ([x for x in ln["body"].split("\n") if x.strip()] or [""])]
    return content(was) != content(now)


# ---------------------------------------------------------------- 题上的几条

def _item(role: str, symbol: str, was: Optional[Mapping], **extra) -> dict:
    return {"role": role, "symbol": symbol, **({"start": was["start"], "end": was["end"], "was": dict(was)} if was else {}), **extra}


def is_split(q: Mapping) -> bool:
    """这道题的几条是题里存着的(分了条的选择题、逐天题):认得全,过时了可以据此收走、对到反馈。"""
    return "items" in q or q["type"] == DAY


def items_of(q: Mapping, history: Mapping) -> list[dict]:
    """题 q 引的几条(模块说明「题上的几条从哪来」),按题里的先后。"""
    if "items" in q:
        return [dict(x) for x in q["items"]]
    by = stamp(q["created"]) if "created" in q else None
    if q["type"] == DAY:                       # 题里只存了日子和原话,别的几样照摆题那一刻补上
        then = _side_at(q["feedback"], q["pattern"], history, by) or {"lines": []}
        was = {**then, "start": q["marked"][0], "end": q["marked"][1], "lines": _written(q["lines"])}
        for ln, old in zip(was["lines"], then["lines"]):
            if "cuts" in old:
                ln["cuts"] = old["cuts"]
        return [_item(ASKED, q["symbol"], was, ref=q["feedback"])]
    return [_item(ASKED, v["symbol"], side(v, _cuts(history, v["symbol"], v["pattern"], by)), ref=fid)
            for fid, v in _recognised(q, history, by)]


def look(q: Mapping, history: Mapping, until: Optional[str] = None) -> dict:
    """题 q 引的几条现在怎样:{items: [{…一条, outdated, now?}], gone}。outdated 是过时了,过时的带 now(现在的样子,删了、
    挪走了为 None);gone 是问的事不在了、这道题该收走。until 给了 UTC 时刻就照那一刻的标注算(他答题时看到的)。"""
    by = None if until is None else stamp(until)
    out = []
    for it in items_of(q, history):
        now = _side_at(it["ref"], q["pattern"], history, by) if "ref" in it else None
        old = "ref" in it and differs(it["was"], now, history["renames"]) and _was_here(it, q["pattern"], history)
        out.append({**it, "outdated": old, **({"now": now} if old else {})})
    lasting = {w["role"] for w in q.get("words") or () if "quote" in w} | {it["role"] for it in out if not it["outdated"]}
    return {"items": out, "gone": is_split(q) and any(it["role"] in JUDGED and it["role"] not in lasting for it in out)}


def _was_here(it: Mapping, pattern: str, history: Mapping) -> bool:
    """这一条的 was 那一版在这些历次修改里出现过没有:没出现过的是还没同步到这台,判不了改没改。"""
    times = {ts for vs in (history["records"].get(it["ref"], ()), *history["cuts"].values()) for ts, _v in vs}
    return any(not differs(it["was"], s, history["renames"]) for ts in times
               if (s := _side_at(it["ref"], pattern, history, ts)) is not None)


def waiting(questions: Sequence[Mapping], history: Mapping) -> tuple[list, list]:
    """没答的题分成 (页面上还摆着的, 收走的)(先后照给的)。questions 是 questions.unanswered 的结果。"""
    gone = [q for q in questions if look(q, history)["gone"]]
    return [q for q in questions if q not in gone], gone


def filled(q: Mapping, items: Optional[Sequence[Mapping]] = None, key: str = "text") -> str:
    """问话(key 为 app 时是 app 那一格)给人看的样子:PLACES 的记号换成那一边的股票名(同一只股票有几条的带日子)。items
    是 look 的 items:过时的不列,全过时的照列;不给就当都有效。没分条的题照原样。"""
    if "items" not in q:
        return q.get(key) or ""
    rows = [{"outdated": False, **x} for x in (q["items"] if items is None else items)]

    def names(role: str) -> str:
        mine = [x for x in rows if x["role"] == role]
        left = [x for x in mine if not x["outdated"]] or mine
        return "、".join(dict.fromkeys(where(x) if sum(y["symbol"] == x["symbol"] for y in rows) > 1 else x["symbol"] for x in left))
    text = q.get(key) or ""
    for role, mark in PLACES.items():
        text = text.replace(mark, names(role))
    return text


def where(it: Mapping) -> str:
    """一条写成「股票 日期」。"""
    return f"{it['symbol']} {it['start']}" + ("" if it["start"] == it["end"] else f"～{it['end']}")


def _hangs(line: Mapping) -> str:
    """一行原话以外的几样写成一句:挂的 node、拨过的头尾、现象时段。"""
    out = list(line.get("nodes") or ())
    for node, form, start, end in line.get("cuts") or ():
        out.append(f"{node} " + ("、".join(f"{k}拨到 {d}" for k, d in (("起", start), ("止", end)) if d) or form))
    st = line.get("stretch")
    return "，".join(out + ([f"现象时段 {st['start']}～{st.get('end', '买点当天')}"] if st else []))


def describe(it: Mapping) -> str:
    """过时的一条(look 的一项)写成给会话看的一句:改前 → 改后;原话以外的几样只在变了时写。"""
    was, now = it["was"], it["now"]
    hangs = now is not None and [_hangs(ln) for ln in was["lines"]] != [_hangs(ln) for ln in now["lines"]]

    def said(s: Optional[Mapping]) -> str:
        if s is None:
            return "（删掉或挪走了）"
        days = s["start"] if s["start"] == s["end"] else f"{s['start']}～{s['end']}"
        rows = [ln["body"] + (f"（{h}）" if hangs and (h := _hangs(ln)) else "") for ln in s["lines"]]
        marks = "".join(f" {k} {s.get(k, '无')}" for k in _MARKS if now is not None and was.get(k) != now.get(k))
        return f"{days}{marks}「{' / '.join(rows)}」"
    return f"{it['ref']} {it['symbol']} {said(was)} → {said(now)}"


# ---------------------------------------------------------------- 写稿时备齐

def _said(ref: str, quote: str, history: Mapping) -> str:
    """他写下标注 ref 上这截原话的日子(本机日期):最早一版带着它的(给特征改名时页面换的字当同一个字);没有原话的取第一版。"""
    words = lambda s: squeeze(_one_name(s, _same_names(history["renames"])))   # noqa: E731
    ts = next(ts for ts, v in history["records"][ref] if v is not None
              and words(quote) in words("\n".join(ln["body"] for ln in side(v)["lines"])))
    return dt.datetime.strptime(ts[:15], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc).astimezone().date().isoformat()


# check: verdict
def build(rows, pattern: str, history: Mapping, check: Callable[[str], Sequence[str]] = lambda _source: ()) -> tuple[list, list]:
    """会话写的几条照现在的标注备齐,返回题里存的 (items, words)。每条写四种之一:ref(标注编号)、chart(「股票 日期」或
    「股票 起～止」,只给没有标注可指的)、source(他在对话里说的、账本记着的,写成出处「对话 <日期>「原话」」「账本 <pattern>
    <日期>「原话」」)、只有 text(会话写的一句事实);另可带 role,ref 的可带 quote(要引的一截原话,不写就引整条),ref、chart 的
    可带 text。check 核一条出处,返回问题清单(feature_write.source_problems)。写法不对、编号找不到、引的不是原话 →
    questions.Refused(全部原因一起报)。"""
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise Refused(["items 应为非空列表,每条是 {ref / chart / source 之一, role?, quote?, text?} 或 {text, role?}"])
    out, words, bad = [], [], []
    for i, r in enumerate(rows, 1):
        kinds, extra = [k for k in ("ref", "chart", "source") if k in r], sorted(set(r) - {"ref", "chart", "source", "role", "quote", "text"})
        if len(kinds) > 1 or not (kinds or r.get("text")) or extra or r.get("role", ASKED) not in ITEM_ROLES \
                or (kinds == ["source"] and "text" in r) or ("quote" in r and kinds != ["ref"]):
            bad.append(f"第 {i} 条要写 ref(标注编号)、chart(「股票 日期」)、source(对话、账本的出处)之一,或只写 text;role 是 "
                       f"{' / '.join(ITEM_ROLES)};quote 只跟 ref(多出 {extra})")
            continue
        role, text = r.get("role", ASKED), {"text": str(r["text"]).strip()} if r.get("text") else {}
        if not kinds:
            words.append({"role": role, **text})
            continue
        if "source" in r:
            raw = str(r["source"]).strip()
            src = FW.parse_source(raw)
            if src is None or src.kind not in (FW.CONVERSATION, FW.LEDGER):
                bad.append(f"第 {i} 条的 source 写成「对话 <他说的日期>「原话」」或「账本 <pattern> <日期>「原话」」;标注里的话用 ref 引")
            elif problems := list(check(raw)):
                bad += [f"第 {i} 条:{p}" for p in problems]
            else:
                words.append({"role": role, "quote": "\n".join(src.quotes), "source": raw, "said": src.date})
            continue
        if "chart" in r:
            m = _CHART.fullmatch(str(r["chart"]).strip())
            if m is None:
                bad.append(f"第 {i} 条的 chart 写成「股票 YYYY-MM-DD」或「股票 起～止」")
                continue
            out.append({"role": role, "symbol": m[1], "start": m[2], "end": m[3] or m[2], **text})
            continue
        v = _value(history["records"].get(r["ref"], ()), None)
        if v is None or v["pattern"] != pattern or ("start" in v and not store.own_feedback(v)):
            bad.append(f"第 {i} 条的 {r['ref']}:这个 pattern 里没有这条反馈或样本")
            continue
        now = side(v, _cuts(history, v["symbol"], pattern, None))
        said = "\n".join(ln["body"] for ln in now["lines"])
        quote = str(r.get("quote") or said).strip()
        if squeeze(quote) not in squeeze(said):
            bad.append(f"第 {i} 条引的「{quote}」不是 {r['ref']} 的原话(逐字找不到)")
            continue
        out.append(_item(role, v["symbol"], now, ref=r["ref"], said=_said(r["ref"], quote, history),
                         **({"quote": quote} if quote else {}), **text))
    if bad:
        raise Refused(bad)
    return out, words


# ---------------------------------------------------------------- 旧样子的题:照题面认

def _squeeze(s: str) -> str:
    """去掉空白和标点,只留字。"""
    return _NOT_WORDS.sub("", s)


def _text(q: Mapping) -> str:
    return "\n".join(q.get(k) or "" for k in ("topic", "text", "about"))


def _fragments(q: Mapping) -> list[str]:
    """题面里照抄他原话的几截(也会有不是他的话的,对不上任何反馈就没用)。"""
    quoted = [a or b for a, b in _QUOTED.findall(_text(q))] + ([q["about"]] if q.get("about") else [])
    return [w for x in quoted for part in _ELLIPSIS.split(x) if (w := _squeeze(part))]


def _names(q: Mapping, symbol: str) -> bool:
    """题面里写没写这只股票,或题就贴在它上面。"""
    return q.get("symbol") == symbol or \
        re.search(rf"(?<![A-Za-z0-9.^-]){re.escape(symbol)}(?![A-Za-z0-9])", _text(q)) is not None


def _quoted_in(fb: Mapping, fragments: Sequence[str]) -> set:
    """这几截里,哪几截是从这一版反馈里抄的。"""
    lines = [_squeeze(ln["body"]) for ln in lines_of(fb)]
    whole = "".join(lines)
    return {x for x in fragments if x in lines or (len(x) >= MIN_CHARS and x in whole)}


def _dated(q: Mapping, fb: Mapping) -> bool:
    """题面写着这条反馈的起点(写全的,或省了年份的月日),或题贴着的那天落在它的起止里。"""
    return re.search(rf"(?<!\d)(?:{fb['start'][:5]})?{fb['start'][5:]}(?!\d)", _text(q)) is not None or \
        (q.get("symbol") == fb["symbol"] and "date" in q and fb["start"] <= q["date"] <= fb["end"])


def _recognised(q: Mapping, history: Mapping, by: Optional[str]) -> list[tuple[str, dict]]:
    """照题面认出它问的几条反馈与那一版的值(模块说明 _recognised),按编号第一次出现的先后。"""
    if q["type"] == DRAFT:
        return []
    past = {fid: seen for fid, all_ in history["records"].items() if fid.startswith("f-")     # 摆题那一刻还在的,各版从早到晚
            if (seen := [v for ts, v in all_ if by is None or ts <= by]) and seen[-1] is not None}

    def quoted(v: Optional[Mapping], fragments) -> set:
        """题面从这一版里抄了哪几截;别的 pattern 的、不是他的反馈的、题面没提这只股票的为空。"""
        if v is None or not store.own_feedback(v) or v["pattern"] != q.get("pattern", v["pattern"]) or not _names(q, v["symbol"]):
            return set()
        return _quoted_in(v, fragments)
    fragments = _fragments(q)
    hits = {fid: (seen[-1], x) for fid, seen in past.items() if (x := quoted(seen[-1], fragments))}
    left = set(fragments).difference(*(x for _v, x in hits.values()))
    for fid, seen in past.items():                                       # 那一刻哪条里都找不到的几截,往前找
        old = next(((v, x) for v in reversed(seen[:-1]) if (x := quoted(v, left))), None)
        if fid not in hits and old is not None:
            hits[fid] = old
    said: dict = {}                                                      # 题面点了日子的那几条,各股票抄自它们的几截
    for v, x in hits.values():
        if _dated(q, v):
            said.setdefault(v["symbol"], set()).update(x)
    return [(fid, hits[fid][0]) for fid in past if fid in hits
            and (_dated(q, hits[fid][0]) or not hits[fid][1] <= said.get(hits[fid][0]["symbol"], set()))]
