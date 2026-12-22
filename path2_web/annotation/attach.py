"""一句话挂在哪个特征下、该和哪些句子比(spec §2.4「按特征挂好、只和同特征的比」)。会话怎么用它见 annotation-round
的 references/sentence-landing.md;命令行外壳是 .claude/skills/annotation-round/scripts/attach.py。纯计算,不读文件:
标注的状态、账本、题由调用方读好传进来。

为什么按特征挂
--------------
他说一句新话,要判它和旧话是改口、补充、例外、重复,还是纠正 skill。只拿它和同一个特征下当下有效的句子比,不和
全部定义、整本账本比:范围小,会话每整合一句不用读全部旧话;挂到哪能由脚本照名字定的,不让会话判(多花 token,也会
挂错)。pattern 当最粗的特征。

一句新话挂在哪(named)
---------------------
- 话里写到特征名的,照认引用的规则(path2_web/annotation/mentions.py;页面画线、特征定义认引用都是这一条)认出它点名
  的特征,挂在这几个下,会话不判。对话里的话是纯文字、没有主动引用,只认现在的名字:改过名的照现在的名字配,写旧名
  的不认(规则里自动匹配只认现名)。页面上的一条记录(反馈、样本、回答的附话)带主动引用,写着旧名的照名字历史认。
  对话里的话照「会话写的字」认(kind 为 None,自动匹配开关不管它),和账本里抄下的他的原话同一个认法。
- 同名的几条特征(两台机器各建了一条,或他把两个特征改成同一个名字)当一个:点名它就挂在这几条下,比的时候几条的
  句子并在一处(spec §2.4「合并」)。
- 点名的特征有两处可挂:讲它是什么 → 它的定义;讲它在这个 pattern 里起什么作用 → pattern 定义、点名它。挂哪处由会话
  判;比的时候两处都比(范围里既有它的定义,也有 pattern 定义里点名它的句子)。
- 一个特征名都没有的,挂哪由会话判(挂哪个特征,或挂 pattern)。

存着的句子各挂在哪(entries;照同一条规则现算,只有账本的一处的值另存会话判的挂哪)
--------------------------------------------------------------------------------
每样当下有效的句子是一条 Entry,fids 是它挂在哪几个特征下(空 = 只挂 pattern):
- 特征定义:四段写法拆成释义、每一条条目、条目下的每条口径、每张例图(feature_definition.parse_definition),各是一条,
  带出处与会话加;旧写法逐行一条。挂在定义的主人下,另加这一条的字里写到的别的特征(主人自己的名字不认)。不分
  pattern:特征跨 pattern 共用;
- pattern 定义:逐行一条,挂在这一行点名的特征下;每一行都在 pattern 的范围里(pattern_scope);
- 他在页面上写的:这个 pattern 的反馈、样本、框的 note 逐行一条(feature_checks.user_texts),挂在这一行点名的特征下;
- 账本里他说的一处的值(ledger.now:账本与页面上的作答取晚的,只有现在的值):挂在会话记下的挂哪(账本 user.places
  的 features,ledger.say 的 features)、原话点名的特征,以及这一处的对象说到的特征——对象是反馈的(days / segment /
  counts / escalation <反馈编号>)取那条反馈原话点名的,escalation <特征编号> 取那个特征,answer <题号> 取那道题点名
  的。会话判的挂哪要另存:没带特征名的话,原话和对象里都认不出它说的是哪个特征。答题的那一处附上题问的哪件事与
  他选的选项原文;
- 待办:挂在原话、做什么点名的特征,与它管的那几条反馈点名的。待办盖不盖不按特征判(spec §2.4「不挂特征的」),
  列出来只为会话看得见;
- 还摆着、没答的题:挂在题面(questions.written_words,与不带股票的几句原话)点名的特征,与它问到的那几条反馈(backlog.covers 同一个认法)
  点名的。题被他后来的话盖掉,会话要先找到它问的是哪一句;
- skill 自己的(账本 by_session,不是他的话):条件挂在出自哪些特征(sources)、读哪个特征的条目(reads)、理由与读的
  pattern 定义原句点名的,以及由哪几条反馈推出(from)、那几条原话点名的;
  读法挂在它读的那一行点名的与读法的字点名的;skill 判的逐天挂在那条反馈点名的。「纠正 skill」要比的就是它们。
已删的特征(并进了别的特征)照名字历史的 survivor 换成留下的那一个。

公开的东西
----------
- named(body, features, ...):一句话点名的特征(Named,同名的并成一个);same_name(features, fid):会话判了挂在某个
  特征下时,和它同名的几条;
- entries(state, pattern, ...):这个 pattern 当下有效的全部句子(Entry);
- in_scope(entries, fids):挂在这几个特征下的句子(两处都在内);pattern_scope(entries):pattern 定义全部各行加没挂
  特征的那些;
- survivors(name_history):已删的特征 → 留下的那一个;
- MISJUDGED:误盖记成毛病时的类(category)。记过一条(不是毛病的不算),会话就不再自己判改口还是补充,凡新话碰到
  已有的话一律出题问他(spec SL-V3「不过」的退路;命令行外壳见到它就在开头提醒)。
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from path2_web.annotation.backlog import covers
from path2_web.annotation.questions import written_words
from path2_web.annotation.feature_checks import user_texts
from path2_web.annotation.feature_definition import parse_definition
from path2_web.annotation.ledger import PLACE_FEATURES, parse_place
from path2_web.annotation.mentions import Body, mentions

# 句子的住处(Entry.home)
FEATURE_DEF = "feature_definition"     # 特征定义的一条
PATTERN_DEF = "pattern_definition"     # pattern 定义的一行
PAGE = "page"                          # 他在页面上写的一行(反馈、样本、框的 note)
SAID = "said"                          # 账本里他说的一处的值(和页面上的作答取晚的)
TODO = "todo"                          # 待办
QUESTION = "question"                  # 还摆着的题
SKILL = "skill"                        # skill 自己的(条件、读法、判的逐天)
HOMES = (FEATURE_DEF, PATTERN_DEF, PAGE, SAID, TODO, QUESTION, SKILL)
MISJUDGED = "误盖"                     # 毛病记录的 category:他说过会话把不是改口的判成了改口(SL-V3 的退路认它)


@dataclass(frozen=True)
class Named:
    """一句话点名的一个特征:fids 是叫这个名字的几条(同名的不止一条,按特征清单的次序);name 是现在的名字;words 是
    话里对上的字(写旧名的主动引用是那个旧名),不重复、按出现先后。"""
    fids: tuple
    name: str
    words: tuple


@dataclass(frozen=True)
class Entry:
    """一句当下有效的句子。home 是住处(HOMES);ref 是它在哪(给会话认的位置,如「派发」有一种就算 2、反馈 f-pc-104
    第 1 行、days f-pc-92 2025-05-08、t-1、q-pc-3);text 是那句话;note 是附注(出处、会话加、值与时刻);fids 是它挂在
    哪几个特征下,空的只挂 pattern;owner 是特征定义的主人(别的住处为 None)。"""
    home: str
    ref: str
    text: str
    fids: tuple
    note: str = ""
    owner: Optional[str] = None


# ───────────────────────── 一句话点名了谁 ─────────────────────────
def _counted(body: Body, features: Sequence[Mapping], *, kind: Optional[str] = None, owner: Optional[str] = None,
           history: Optional[Mapping] = None, exits: Sequence = ()) -> list:
    """body 里算数的各处引用(mentions;退出的、没接上的不算),按位置。"""
    return [m for m in mentions(body, kind, features, owner=owner, history=history, exits=exits) if m.counted]


def named(body: Body, features: Sequence[Mapping], *, kind: Optional[str] = None,
          history: Optional[Mapping] = None, exits: Sequence = ()) -> list:
    """一句话点名的特征 [Named],按第一次出现的先后。body 是纯文字(对话里的话),或带主动引用的只带原子的写法
    (store.text_marks 的 body);kind 是记录种类(对话里的话为 None);history 是名字历史 by_name,exits 是退出的各处,
    同 mentions.mentions。"""
    by_name = {f["id"]: (f.get("name") or "").strip() for f in features}
    out: dict = {}
    for m in _counted(body, features, kind=kind, history=history, exits=exits):
        got = out.setdefault(m.fids, [])
        if m.text not in got:
            got.append(m.text)
    return [Named(fids, by_name.get(fids[0], ""), tuple(words)) for fids, words in out.items()]


def same_name(features: Sequence[Mapping], fid: str) -> tuple:
    """和 fid 同名的几条特征(含它自己,按特征清单的次序):会话判了挂在它下,比的时候同名的几条并在一处。"""
    name = next(((f.get("name") or "").strip() for f in features if f["id"] == fid), None)
    return tuple(f["id"] for f in features if (f.get("name") or "").strip() == name) or (fid,)


def survivors(name_history: Optional[Mapping]) -> dict:
    """已删、认得出并进了谁的特征 {编号: 留下的编号}(read_annotations 的 name_history.features 里带 survivor 的)。"""
    return {f["id"]: f["survivor"] for f in (name_history or {}).get("features", ()) if f.get("survivor")}


# ───────────────────────── 存着的句子 ─────────────────────────
class _Ctx:
    """entries 一次计算里共用的:特征清单、名字历史、已删特征的去向(gone:编号 → 并进了谁,survivors 的结果),和
    每条用户记录原话点名的特征。"""

    def __init__(self, features: Sequence[Mapping], history: Optional[Mapping], gone: Mapping):
        self.features, self.history, self.gone = features, history, gone
        self.known = {f["id"] for f in features}
        self.record_fids: dict = {}          # 记录编号 → 它原话点名的特征(各行并起来)
        self.line_fids: dict = {}            # <记录编号>/<行号> → 那一行点名的特征
        self.ranges: dict = {}               # 反馈编号 → {symbol, start, end}(backlog.covers 要的样子)

    def resolve(self, fids) -> tuple:
        """换掉已删的(并进了谁就换成谁;认不出去向的丢掉),去重、保持先后。"""
        out = []
        for fid in fids:
            fid = self.gone.get(fid, fid)
            if fid in self.known and fid not in out:
                out.append(fid)
        return tuple(out)

    def text_fids(self, *texts: Optional[str]) -> tuple:
        """几段会话写的字或抄下的他的原话(纯文字)点名的特征。"""
        return tuple(fid for t in texts if t for m in _counted(t, self.features) for fid in m.fids)


def _one_line(text: Optional[str]) -> str:
    return " ".join((text or "").split())


def _attrs(sources: Sequence[str], added: Sequence[str]) -> str:
    """出处、会话加写成附注。"""
    return "；".join([*(f"出处：{s}" for s in sources), *(f"会话加：{a}" for a in added)])


def _feature_entries(ctx: _Ctx, f: Mapping) -> list:
    """一个特征的定义拆成的各条:四段写法逐条(释义、条目、口径、例图),旧写法逐行。"""
    fid, name, text = f["id"], f.get("name") or "", f.get("definition")
    if not text:
        return []
    d = parse_definition(text)

    def entry(part: str, words: str, sources=(), added=()) -> Entry:
        others = tuple(x for m in _counted(words, ctx.features, kind="feature_definition", owner=fid)
                       for x in m.fids)
        return Entry(FEATURE_DEF, f"「{name}」{part}", words, ctx.resolve((fid, *others)), _attrs(sources, added), fid)

    if not d.structured:
        return [entry(f"第 {k} 行", s) for k, s in enumerate(text.split("\n"), 1) if s.strip()]
    out = []
    if d.gloss is not None:
        out.append(entry("释义", d.gloss.text, d.gloss.sources, d.gloss.session_added))
    for it in d.items:
        out.append(entry(it.part, it.text, it.sources, it.session_added))
        out += [entry(f"{it.part} / 口径 {x.number}", x.text, x.sources, x.session_added) for x in it.measures]
    out += [entry(f"例图（{e.side}）", e.raw, e.sources, e.session_added) for e in d.examples]
    return out


def _line_entries(ctx: _Ctx, rec, m: Mapping, owner: Optional[str]) -> list:
    """一条用户写的记录(feature_checks.user_texts 的一项)逐行一条:挂在这一行点名的特征下。"""
    text = m["text"]
    starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
    per_line: dict = {}
    for x in _counted(m["body"], ctx.features, kind=rec.kind, owner=owner, history=ctx.history, exits=m["exits"]):
        per_line.setdefault(bisect.bisect_right(starts, x.s), []).extend(x.fids)
    out = []
    rows = text.split("\n")
    for k, row in enumerate(rows, 1):
        if not row.strip():
            continue
        fids = ctx.resolve(per_line.get(k, ()))
        if rec.kind == "pattern_definition":
            out.append(Entry(PATTERN_DEF, f"pattern 定义第 {k} 行", row, fids))
            continue
        what = {"feedback": "反馈", "sample": "样本", "box_note": "框的 note"}[rec.kind]
        where = f"{rec.symbol} {rec.start}" + (f"～{rec.end}" if rec.end and rec.end != rec.start else "")
        out.append(Entry(PAGE, f"{what} {rec.rid}（{where}）第 {k} 行", row, fids))
        ctx.line_fids[f"{rec.rid}/{k}"] = fids
        ctx.record_fids[rec.rid] = ctx.resolve((*ctx.record_fids.get(rec.rid, ()), *fids))
    if rec.kind == "feedback":
        ctx.ranges[rec.rid] = {"symbol": rec.symbol, "start": rec.start, "end": rec.end}
    return out


def _object_fids(ctx: _Ctx, key: str, questions: Mapping) -> tuple:
    """一处的值的对象说到的特征:反馈 → 那条反馈原话点名的;escalation <特征编号> → 那个特征;answer <题号> → 那道题
    点名的。"""
    kind, target = parse_place(key)
    obj = target[0].split("/")[0]
    if kind in ("days", "segment", "counts") or (kind == "escalation" and obj in ctx.record_fids):
        return ctx.record_fids.get(obj, ())
    if kind == "escalation":
        return (obj,)                     # 组名是特征编号的(对一个特征的升级题);别的组名 resolve 时丢掉
    if kind == "answer" and obj in questions:
        return _question_fids(ctx, questions[obj])
    return ()


def _question_fids(ctx: _Ctx, q: Mapping) -> tuple:
    """一道题挂在哪:题面点名的,与它问到的那几条反馈(backlog.covers)点名的。"""
    fids = ctx.text_fids(*written_words(q), *(w["quote"] for w in q.get("words") or () if "quote" in w))
    covered = tuple(fid for rid, fb in ctx.ranges.items() if covers(rid, fb, q) for fid in ctx.record_fids.get(rid, ()))
    return ctx.resolve((*fids, *covered))


def _said_entries(ctx: _Ctx, values: Mapping, places: Mapping, questions: Mapping) -> list:
    """账本里他说的一处的值(和页面上的作答取晚的)。答题的那几处,附注里带上题问的是哪件事、他选的选项原文:选项是
    会话写的字,不当他的原话,但盖不盖要拿它比。"""
    from path2_web.annotation.questions import option_text
    out = []
    for key, v in sorted(values.items()):
        recorded = (places.get(key) or {}).get(PLACE_FEATURES, ()) if v.source == "ledger" else ()
        fids = ctx.resolve((*recorded, *ctx.text_fids(v.quote), *_object_fids(ctx, key, questions)))
        where = "页面上" if v.source == "page" else "对话里"
        note = f"= {v.value}（{where} {v.at or '时刻不明'}）"
        kind, target = parse_place(key)
        q = questions.get(target[0]) if kind == "answer" else None
        if q is not None:
            picked = option_text(q, v.value)
            note += (f"；选了「{picked}」" if picked else "") + f"；题：{_one_line(q.get('topic') or q.get('about'))}"
        out.append(Entry(SAID, key, v.quote or "", fids, note))
    return out


def _todo_entries(ctx: _Ctx, todos: Sequence[Mapping]) -> list:
    """待办各一条:原话是它的字,做什么、什么时候做进附注;挂在原话、做什么点名的与它管的那几条反馈点名的特征下。"""
    out = []
    for t in todos:
        linked = tuple(x for rid in t.get("feedback") or () for x in ctx.record_fids.get(rid, ()))
        fids = ctx.resolve((*ctx.text_fids(t.get("quote"), t.get("what")), *linked))
        out.append(Entry(TODO, t["id"], t.get("quote") or "", fids, f"做：{t['what']}；什么时候：{t['when']}"))
    return out


def _skill_entries(ctx: _Ctx, by_session: Mapping) -> list:
    """skill 自己的(账本 by_session):条件、读法、判的逐天各一条,挂法见模块说明「存着的句子各挂在哪」最后一项。
    条件的字是理由,读哪一句、由哪几条推出进附注。"""
    out = []
    for where, c in sorted((by_session.get("conditions") or {}).items()):
        reads = [r for r in c.get("reads") or () if "feature" in r]
        fids = ctx.resolve((*(c.get("sources") or ()), *(r["feature"] for r in reads),
                        *ctx.text_fids(c.get("why"), *(r.get("pattern") for r in c.get("reads") or ())),
                        *(x for rid in c.get("from") or () for x in ctx.record_fids.get(rid, ()))))
        said = "；".join([*(f"读 pattern 定义「{r['pattern']}」" for r in c.get("reads") or () if "pattern" in r),
                          *(f"读 {r['feature']} 的 {r['item']}（{r['use']}）" for r in reads),
                          *([f"由 {'、'.join(c['from'])} 推出"] if c.get("from") else [])])
        out.append(Entry(SKILL, f"条件 {where}", c.get("why") or "", fids, said))
    for addr, r in sorted((by_session.get("readings") or {}).items()):
        fids = ctx.resolve((*ctx.line_fids.get(addr, ()), *ctx.text_fids(r.get("text"))))
        out.append(Entry(SKILL, f"读法 {addr}", r.get("text") or "", fids))
    for rid, days in sorted((by_session.get("days") or {}).items()):
        for day, v in sorted(days.items()):
            out.append(Entry(SKILL, f"skill 判的 {rid} {day}", v.get("why") or "", ctx.record_fids.get(rid, ()),
                             f"= {v.get('value')}"))
    return out


def entries(state: Mapping, pattern: str, *, session: Optional[Mapping] = None, values: Optional[Mapping] = None,
            questions: Sequence[Mapping] = (), history: Optional[Mapping] = None,
            gone: Optional[Mapping] = None) -> list:
    """这个 pattern 当下有效的全部句子 [Entry](挂法见模块说明「存着的句子各挂在哪」),按住处的先后(HOMES)。

    state 是 read_annotations 的 state;session 是账本的新形状(ledger.read_session(...).session;旧格式已在内存里
    转好),不给就没有账本那几样;values 是每处现在的值(ledger.now 的结果,账本与页面取晚的),不给就只用账本里的;
    questions 是还摆着的题(questions.read 读出的,答了的也在内:答了的从这里取题面与选项原文,没答的另列成一条);
    history 是名字历史 by_name;gone 是已删特征的去向(survivors 的结果)。"""
    features = state.get("features", [])
    ctx = _Ctx(features, history, gone or {})
    out = [e for f in features for e in _feature_entries(ctx, f)]
    out += [e for rec, m, owner in user_texts(state, pattern) if rec.kind != "feature_definition"
            for e in _line_entries(ctx, rec, m, owner)]
    session = session or {}
    user, skill_side = session.get("user") or {}, session.get("by_session") or {}
    if values is None:
        from path2_web.annotation.ledger import now
        values = now(session)
    by_id = {q["id"]: q for q in questions}
    out += _said_entries(ctx, values, user.get("places") or {}, by_id)
    out += _todo_entries(ctx, user.get("todos") or ())
    out += [Entry(QUESTION, q["id"], _one_line(" ".join(x for x in written_words(q) if x not in (q.get("options") or ()))),
                  _question_fids(ctx, q), "选项：" + " / ".join(q.get("options") or ()) if q.get("options") else "")
            for q in questions if f"answer {q['id']}" not in values]
    out += _skill_entries(ctx, skill_side)
    return sorted(out, key=lambda e: HOMES.index(e.home))


def in_scope(items: Sequence[Entry], fids: Sequence[str]) -> list:
    """挂在 fids 里任一个特征下的句子(它的定义、pattern 定义里点名它的、别处点名它的都在内),保持先后。"""
    want = set(fids)
    return [e for e in items if want & set(e.fids)]


def pattern_scope(items: Sequence[Entry]) -> list:
    """挂 pattern 时要比的:pattern 定义的全部各行,加别处没挂任何特征的句子(特征定义的各条总挂在主人下,不在内)。"""
    return [e for e in items if e.home == PATTERN_DEF or (not e.fids and e.home != FEATURE_DEF)]
