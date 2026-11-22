"""特征定义的几样核对:让 app 的量和用户的判定分家、定义一改用它的条件就找不到这两种错露出来(规矩见
.scratch/feedback-atom-concept/spec.md 第 12 节「读市场行为的规矩」「让尺子量偏露出来的三件」;词条见
path2/GLOSSARY.md「定义 / 特征定义」「都要有、有一种就算、辅证、反证」「例图」)。

四样,对所有特征一样(不认哪个特征是市场行为、不认任何走势):
- 被点名的特征 named_features:名字出现在 pattern 定义、这个 pattern 的反馈 note、正样本 note 里的特征,连同它的
  定义原文。没画过框、没对到 node 的特征(如市场行为)只能靠它被会话看见。以前各轮定格时叫别的名字的(改过名),
  按改名前后的名字都找;
- K6 unlinked_mentions:mapping 说明与账本条件行里提到了某个特征的名字,却没引它任何一条(账本「引特征条目」,
  见 ledger.cite_sentence)。只看定义是四段写法、有条目可引的特征;
- 四项核对 four_checks:增删条目之前(或用户在页面上改了之后),列出 ① 用到它的 pattern 定义、mapping、账本条件行,
  ② 提到它的用户原话,③ 用到它的 pattern 的正样本与旧反馈,④ 框与属性按作用的宽窄会不会翻转。能列的这里列,
  判断留会话;
- 例图考题 exam:拿 app 现在的字段判定义里的每张例图,算的该认出、不算的不该认出,对不上就列出来。

找名字
------
在一段文字里从左往右找特征名,每处取能对上的最长的那个名字(「平台交界放量」里不再另算一个「放量」)。只认字面:
名字的同义说法、近似样子认不出,那一层由会话判。

K6 的口径
--------
- 账本条件行:开头词表示条件在 app 里或待下一轮实施的行(ledger.IN_APP_HEADS 与 pending);noted、declined、
  not_worth 那几种行不是 app 的条件,不算。这一行提到了特征 F、而同一个 where 的各行(where 为 none 的只看这一行
  自己)都没引 F 的任何一条,就列出;
- mapping 说明(notes,键是 node 或 node.where):提到 F、同一个 where 的账本行都没引 F 的任何一条,就列出;键是
  node、mapping 的 features 又把 F 对到了这个 node 的不列(四项核对 ① 照 features 找得到它)。
- 每一处在处理清单里的编号是 `cite:<where>/<特征编号>`(where 为 none 的几行合成一个 `cite:none/<特征编号>`)。

四项核对的口径
--------------
- 一次改动 Change:add(加一条,给段)、remove(删一条,给段与编号)、measure(加、删或改了某一条下的口径)。一条
  原地改字(定义的锁不许,用户在页面上改的会出现)当删一条、加一条;一条换了段同样是删一条、加一条;
- ① pattern 定义里提到它的那几行、mapping 的 features 把它对到哪个 node、账本里引了它的行(写明引的是哪几条、
  拿来挡还是拿来要求,引的正是这次删、改口径的那一条的标出来),以及 K6 那种提到它却没引的行与说明;
- ② 反馈 note、样本 note 里提到它的,账本固定句里用户原话(ledger.decisions 认出的 quote)提到它的;
- ③ 用到它的每个 pattern(① 里出现的):这次改动让它变宽、条件拿来挡,或变窄、拿来要求时,列正样本(这种样子
  出现在哪些正样本附近,会话去看);变宽、拿来要求,或变窄、拿来挡时,列旧反馈;口径改了、或没有引用说明怎么用的,
  两样都列;
- ④ 加「有一种就算」、删「都要有」变宽,列属性标成「否」的框;加「都要有」、删「有一种就算」变窄,列属性标成「是」
  的框和直接框这个特征的框;辅证、反证不变,前提是没有在 app 里的条件引它(引了的列出来,前提不成立);口径改了,
  在例图上跑一次考题。

例图考题的口径
--------------
- 用哪些条件判:引了这个特征「都要有」「有一种就算」条目(含其下口径)的账本行。只引辅证、反证的行不参与(它们说的
  不是「是不是这个特征」),列出来写明。where 要写成 node.where 名、在 app 里找得到,否则这一行判不了;
- 一行认没认出:拿来挡的,where 不过 = 认出;拿来要求的,where 过 = 认出。一天里这个 node 只要有一个终点落在这天
  的事件被它认出,这一行这天就算认出了它引的那几条(写明是哪个事件);
- 这天认没认出这个特征,照定义的组合:引到的每一条「都要有」这天都有行认出,并且引到了「有一种就算」时至少一条有
  行认出。app 没引的条目不管(考的是 app 现在量的那几条);
- 例图的日子:起止之间的交易日;只给了起点的,从起点起 open_days 个交易日(缺省 OPEN_DAYS,待验证);
- 判法:算的有一天认出就对上,一天都没认出就是「该认没认」;不算的一天都没认出就对上,有一天认出就是「不该认却
  认了」;这些天里这个 node 一个事件都没有(或读不到行情、where 判不了)的,单列「判不了」,不当成对上。
- 跑 app 由调用方给(run):对一只股票返回 (spec, 全部事件, 每根 K 线的日期);命令行外壳用 path2_web/app_run.py
  的 run_app(只读训练段副本,截到训练段末日)。

纯计算:状态(read_annotations 的 state)、mapping(path2_web.mapping 读出的样子)由调用方读好传进来。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Sequence

from path2_web.annotation.feature_definition import Definition, parse_definition
from path2_web.annotation.ledger import CITE_USES, IN_APP_HEADS, cites, decisions, head_of, parse_part

NONE_WHERE = "none"
CONDITION_HEADS = (*IN_APP_HEADS, "pending")     # K6 看的条件行:在 app 里的,和待下一轮实施的
OPEN_DAYS = 20                                    # 只给了起点的例图查几个交易日(待验证)
WIDER, NARROWER, SAME, MEASURE = "wider", "narrower", "same", "measure"


# ───────────────────────── 找名字 ─────────────────────────
def name_index(features: Sequence[Mapping], prev_features: Optional[Sequence[Mapping]] = None) -> dict:
    """名字 → 用这个名字的特征编号集合。prev_features 给了(上一轮定格时的特征),同一编号改名前的名字也收进来。"""
    out: dict = {}
    for f in list(prev_features or ()) + list(features):
        name = (f.get("name") or "").strip()
        if name:
            out.setdefault(name, set()).add(f["id"])
    return out


def find_names(text: Optional[str], index: Mapping) -> list:
    """text 里出现的特征名:[(名字, 编号集合)],按出现次序、可重复。每处取能对上的最长名字(见模块说明「找名字」)。"""
    text = text or ""
    names = sorted(index, key=len, reverse=True)
    out, i = [], 0
    while i < len(text):
        hit = next((n for n in names if text.startswith(n, i)), None)
        if hit is None:
            i += 1
            continue
        out.append((hit, index[hit]))
        i += len(hit)
    return out


def _mentioned(text: Optional[str], index: Mapping) -> dict:
    """text 里提到的特征:{编号: [对上的名字…]}。"""
    out: dict = {}
    for name, fids in find_names(text, index):
        for fid in fids:
            if name not in out.setdefault(fid, []):
                out[fid].append(name)
    return out


def _with_items(features: Sequence[Mapping]) -> dict:
    """定义是四段写法、有条目可引的特征:{编号: 拆开的定义}。"""
    out = {}
    for f in features:
        d = parse_definition(f.get("definition"))
        if d.structured and d.items:
            out[f["id"]] = d
    return out


# ───────────────────────── 被点名的特征 ─────────────────────────
@dataclass(frozen=True)
class Named:
    """一个被点名的特征:fid、现在的名字 name、以前各轮定格时用过的别的名字 old_names(没改过名为空)、definition
    原文,places 是 [(在哪, 对上的名字)]:在哪 = 「pattern 定义」或反馈、样本编号。"""
    fid: str
    name: str
    old_names: tuple
    definition: Optional[str]
    places: tuple


def _pattern_texts(state: Mapping, pattern: str) -> list:
    """这个 pattern 里会话要读的用户原话:[(在哪, 文字)]——pattern 定义、用户自己挑的反馈的 note、正样本的 note。"""
    out = []
    pat = next((p for p in state.get("patterns", []) if p["name"] == pattern), None)
    if pat is not None and pat.get("definition"):
        out.append(("pattern 定义", pat["definition"]))
    for c in state.get("charts", []):
        for fb in c.get("feedback", []) or []:
            if fb.get("pattern") == pattern and fb.get("source") == "picked" and fb.get("note"):
                out.append((fb["id"], fb["note"]))
        for s in c.get("samples", []):
            if s.get("pattern") == pattern and s.get("judgment") == "pos" and s.get("note"):
                out.append((s["id"], s["note"]))
    return out


def named_features(state: Mapping, pattern: str, prev_states: Sequence[Mapping] = ()) -> list:
    """名字(含改名前的名字)出现在这个 pattern 的 pattern 定义、反馈 note、正样本 note 里的特征,按标注里特征的
    次序。prev_states 是以前各轮定格时的状态(从早到晚;没有为空):同一编号在那时叫的别的名字也找。"""
    features = state.get("features", [])
    earlier = [f for st in prev_states for f in st.get("features", [])]
    index = name_index(features, earlier)
    places: dict = {}
    for where, text in _pattern_texts(state, pattern):
        for fid, names in _mentioned(text, index).items():
            places.setdefault(fid, []).extend((where, n) for n in names)
    out = []
    for f in features:
        if f["id"] in places:
            old = tuple(dict.fromkeys(g["name"] for g in earlier if g["id"] == f["id"] and g.get("name")
                                      and g["name"] != f["name"]))
            out.append(Named(f["id"], f["name"], old, f.get("definition"), tuple(places[f["id"]])))
    return out


# ───────────────────────── K6 ─────────────────────────
@dataclass(frozen=True)
class Unlinked:
    """K6 的一处:where(mapping 说明的键或账本行的 where;为 none 的账本行各算一处,row 是它的行号,从 1 起)、
    特征 fid / name,sources 是 [(哪里, 原文)]:哪里 = 「mapping 说明」或「账本第 N 行」。"""
    where: str
    fid: str
    name: str
    sources: tuple
    row: Optional[int] = None

    @property
    def label(self) -> str:
        return self.where if self.row is None else f"{self.where}（账本第 {self.row} 行）"

    @property
    def token(self) -> str:
        """处理清单里覆盖这一处的编号。"""
        return f"cite:{self.where}/{self.fid}"


def _rows(m: Optional[Mapping]) -> list:
    """mapping 会话段里的条件行(没有为空)。"""
    return list(((m or {}).get("session") or {}).get("conditions") or [])


def unlinked_mentions(features: Sequence[Mapping], m: Optional[Mapping]) -> list:
    """一个 app 的 mapping 里 K6 列出的各处(口径见模块说明「K6 的口径」),按 where、特征编号排。m 是
    path2_web.mapping 读出的那个 app 的 mapping(用 notes、features、session.conditions);None → []。"""
    if m is None:
        return []
    citable = _with_items(features)
    names = {f["id"]: f["name"] for f in features}
    index = name_index(features)
    rows = _rows(m)
    cited_at: dict = {}
    for r in rows:
        if r.get("where") != NONE_WHERE:
            cited_at.setdefault(r.get("where"), set()).update(c.fid for c in cites(r.get("state")))
    found: dict = {}

    def add(key, fid, source):
        found.setdefault((key, fid), []).append(source)

    for i, r in enumerate(rows, 1):
        state = r.get("state")
        if head_of(state) not in CONDITION_HEADS:
            continue
        mine = {c.fid for c in cites(state)}
        where = r.get("where")
        key = (where, i if where == NONE_WHERE else None)
        for fid in _mentioned(state, index):
            if fid in citable and fid not in mine and (where == NONE_WHERE or fid not in cited_at.get(where, set())):
                add(key, fid, (f"账本第 {i} 行", state))
    mapped = dict(m.get("features") or {})
    for key, text in (m.get("notes") or {}).items():
        for fid in _mentioned(text, index):
            if fid not in citable or fid in cited_at.get(key, set()):
                continue
            if "." not in key and mapped.get(fid) == key:
                continue
            add((key, None), fid, ("mapping 说明", text))
    return [Unlinked(w, fid, names[fid], tuple(src), row)
            for ((w, row), fid), src in sorted(found.items(), key=lambda x: (x[0][0][0], x[0][0][1] or 0, x[0][1]))]


def unlinked_lines(hits: Sequence[Unlinked]) -> list:
    """K6 的各处写成给会话读的 Markdown 行(摘要的那一节、四项核对 ① 都用它)。"""
    out = []
    for h in hits:
        out.append(f"- `{h.label}` 提到「{h.name}」（{h.fid}），没引它任何一条（清单里写 `{h.token}`）：")
        out += [f"  - {where}：{' '.join((text or '').split())}" for where, text in h.sources]
    return out


# ───────────────────────── 四项核对 ─────────────────────────
@dataclass(frozen=True)
class Change:
    """一次改动:kind 是 add / remove / measure;role 是段(ROLES 之一);number 是删的那一条、口径所在那一条的编号
    (加一条时可为 None)。"""
    kind: str
    role: str
    number: Optional[int] = None

    @property
    def text(self) -> str:
        """给人看的一句:加一条「段」/ 删「段 n」/ 改「段 n」的口径。"""
        if self.kind == "add":
            return f"加一条「{self.role}」" + (f"（{self.role} {self.number}）" if self.number is not None else "")
        if self.kind == "remove":
            return f"删「{self.role} {self.number}」"
        return f"改「{self.role} {self.number}」的口径"

    @property
    def part(self) -> Optional[str]:
        """这次改动碰到的那一条(「有一种就算 1」);加一条又没给编号时为 None。"""
        return None if self.number is None else f"{self.role} {self.number}"


def changes_from_definitions(old: Optional[str], new: Optional[str]) -> list:
    """新旧两版定义之间的条目改动(diff_definitions 的 item_added / item_removed / item_reworded),换成 Change:
    原地改字当删一条、加一条;口径的增删改是 measure。两版不都是四段写法时只看得出加的(旧版没有条目)。"""
    from path2_web.annotation.feature_definition import diff_definitions
    a, b = parse_definition(old), parse_definition(new)
    if not b.structured:
        return [Change("remove", i.role, i.number) for i in a.items]
    if not a.structured:
        return [Change("add", i.role, i.number) for i in b.items]
    out = []
    for e in diff_definitions(old, new):
        if e["change"] not in ("item_added", "item_removed", "item_reworded"):
            continue
        role, number, measure = parse_part(e["part"])
        if measure is not None:
            out.append(Change("measure", role, number))
        elif e["change"] == "item_added":
            out.append(Change("add", role, number))
        elif e["change"] == "item_removed":
            out.append(Change("remove", role, number))
        else:
            out += [Change("remove", role, number), Change("add", role, number)]
    return list(dict.fromkeys(out))


def width(change: Change) -> str:
    """④ 的宽窄:加有一种就算、删都要有变宽;加都要有、删有一种就算变窄;辅证、反证不变;口径改了要在例图上跑。"""
    if change.kind == "measure":
        return MEASURE
    if change.role in ("辅证", "反证"):
        return SAME
    wider = (change.role == "有一种就算") == (change.kind == "add")
    return WIDER if wider else NARROWER


@dataclass
class FourChecks:
    """四项核对的结果:各节是给会话读的 Markdown 行。"""
    feature: str
    changes: list
    uses: list = field(default_factory=list)          # ①
    words: list = field(default_factory=list)         # ②
    samples: list = field(default_factory=list)       # ③
    flips: list = field(default_factory=list)         # ④

    def lines(self) -> list:
        """四节写成给会话读的 Markdown 行;某一节没东西写「没有。」。"""
        out = [f"# 四项核对：{self.feature}", "", "改动：" + "；".join(c.text for c in self.changes), ""]
        for title, body in (("① 用到它的 pattern 定义、mapping 与账本条件行", self.uses),
                            ("② 提到它的用户原话", self.words),
                            ("③ 用到它的 pattern 的正样本与旧反馈", self.samples),
                            ("④ 框与属性按作用的宽窄翻转", self.flips)):
            out += [f"## {title}", "", *(body or ["没有。"]), ""]
        return out


def _one_line(text: Optional[str]) -> str:
    """原文压成一行(换行、连续空白并成一个空格)。"""
    return " ".join((text or "").split())


def _span(a: str, b: str) -> str:
    """起止日期,同一天只写一个。"""
    return a if a == b else f"{a}～{b}"


def four_checks(state: Mapping, feature: Mapping, changes: Sequence[Change], mappings: Sequence[Mapping]) -> FourChecks:
    """一个特征的一组改动跑四项核对(口径见模块说明「四项核对的口径」)。state 是标注现在的状态;feature 是这个特征
    ({id, name, definition});mappings 是全部 app 的 mapping(path2_web.mapping 读出的样子,用 pattern、app、notes、
    features、session)。"""
    fid, name = feature["id"], feature["name"]
    index = name_index(state.get("features", []))
    rep = FourChecks(f"「{name}」（{fid}）", list(changes))
    touched = {c.part for c in changes if c.kind in ("remove", "measure") and c.part}
    using: dict = {}                                  # pattern → 用法集合(block / require;没写怎么用的记 None)

    for p in state.get("patterns", []):
        lines = [x for x in (p.get("definition") or "").splitlines() if fid in _mentioned(x, index)]
        if lines:
            using.setdefault(p["name"], set()).add(None)
            rep.uses.append(f"- pattern `{p['name']}` 的定义：")
            rep.uses += [f"  - {_one_line(x)}" for x in lines]
    for m in mappings:
        pattern, app = m.get("pattern"), m.get("app")
        node = (m.get("features") or {}).get(fid)
        if node:
            using.setdefault(pattern, set()).add(None)
            rep.uses.append(f"- app `{app}`（pattern `{pattern}`）的 mapping 把它对到 node `{node}`")
        for i, r in enumerate(_rows(m), 1):
            mine = [c for c in cites(r.get("state")) if c.fid == fid]
            if not mine:
                continue
            using.setdefault(pattern, set()).update(c.use for c in mine)
            parts = "、".join(f"{c.part}（拿来{CITE_USES[c.use]}"
                             + ("，正是这次删、改口径的那一条" if f"{c.role} {c.number}" in touched else "") + "）"
                             for c in mine)
            rep.uses.append(f"- app `{app}` 账本第 {i} 行 `{r.get('where')}`（{head_of(r.get('state'))}）引了：{parts}")
        hits = [h for h in unlinked_mentions(state.get("features", []), m) if h.fid == fid]
        if hits:
            using.setdefault(pattern, set()).add(None)
            rep.uses.append(f"- app `{app}` 里提到它、没引它任何一条的：")
            rep.uses += ["  " + x for x in unlinked_lines(hits)]

    for c in state.get("charts", []):
        for fb in c.get("feedback", []) or []:
            if fb.get("source") == "picked" and fid in _mentioned(fb.get("note"), index):
                rep.words.append(f"- 反馈 {fb['id']}（{fb.get('pattern')}，{c['symbol']} {_span(fb['start'], fb['end'])}）："
                                 f"{_one_line(fb.get('note'))}")
        for s in c.get("samples", []):
            if fid in _mentioned(s.get("note"), index):
                rep.words.append(f"- 样本 {s['id']}（{s.get('pattern')}，{c['symbol']} {s['date']}）：{_one_line(s.get('note'))}")
    for m in mappings:
        for i, r in enumerate(_rows(m), 1):
            for d in decisions(r.get("state")):
                if d.quote and fid in _mentioned(d.quote, index):
                    rep.words.append(f"- app `{m.get('app')}` 账本第 {i} 行 `{r.get('where')}` {d.date} 用户原话：「{d.quote}」")

    widths = {width(c) for c in changes}
    for pattern in sorted(p for p in using if p):
        uses = using[pattern]
        want_pos = want_fb = False
        for w in widths:
            for u in uses:
                if w == MEASURE or u is None:
                    want_pos = want_fb = True
                elif w == WIDER:
                    want_pos |= u == "block"
                    want_fb |= u == "require"
                elif w == NARROWER:
                    want_pos |= u == "require"
                    want_fb |= u == "block"
        rep.samples += _pattern_examples(state, pattern, want_pos, want_fb)

    rep.flips = _flips(state, feature, changes, mappings)
    return rep


def _pattern_examples(state: Mapping, pattern: str, pos: bool, fb: bool) -> list:
    """③ 一个 pattern 要看的正样本、旧反馈。"""
    if not (pos or fb):
        return []
    out = [f"- pattern `{pattern}`：" + "、".join(x for x, on in (("正样本", pos), ("旧反馈", fb)) if on)]
    charts = state.get("charts", [])
    if pos:
        out += [f"  - 正样本 {s['id']} {c['symbol']} {s['date']}" for c in charts for s in c.get("samples", [])
                if s.get("pattern") == pattern and s.get("judgment") == "pos"]
    if fb:
        out += [f"  - 反馈 {f['id']} {c['symbol']} {_span(f['start'], f['end'])}：{_one_line(f.get('note'))[:40]}"
                for c in charts for f in c.get("feedback", []) or []
                if f.get("pattern") == pattern and f.get("source") == "picked"]
    return out


def _flips(state: Mapping, feature: Mapping, changes: Sequence[Change], mappings: Sequence[Mapping]) -> list:
    """④ 每个改动的宽窄与要看的框。"""
    fid = feature["id"]
    yes, no = [], []
    for c in state.get("charts", []):
        for b in c.get("boxes", []):
            label = f"框 {b['id']} {c['symbol']} {_span(b['start'], b['end'])}"
            if b.get("feature") == fid:
                yes.append(f"  - {label}（框的就是这个特征）")
            attr = (b.get("attrs") or {}).get(fid)
            if attr is True:
                yes.append(f"  - {label}（属性标成「是」）")
            elif attr is False:
                no.append(f"  - {label}（属性标成「否」）")
    out = []
    for ch in changes:
        w = width(ch)
        if w == WIDER:
            out += [f"- {ch.text}：变宽。要看属性标成「否」的框会不会翻成「是」：", *(no or ["  - 没有标成「否」的框"])]
        elif w == NARROWER:
            out += [f"- {ch.text}：变窄。要看标成「是」的框、框这个特征的框会不会翻成「否」：",
                    *(yes or ["  - 没有这样的框"])]
        elif w == SAME:
            using = [f"  - app `{m.get('app')}` 账本第 {i} 行 `{r.get('where')}` 引了 {c.part}"
                     for m in mappings for i, r in enumerate(_rows(m), 1) if head_of(r.get("state")) in IN_APP_HEADS
                     for c in cites(r.get("state")) if c.fid == fid and c.role == ch.role]
            out.append(f"- {ch.text}：不变（前提：没有 pattern 把{ch.role}写进 where）"
                       + ("。前提不成立，这几行在 app 里引了它：" if using else "；没有在 app 里的条件引它的" + ch.role))
            out += using
        else:
            out.append(f"- {ch.text}：在例图上跑一次考题（feature_check.py exam），看算 / 不算的例图翻没翻")
    return out


# ───────────────────────── 例图考题 ─────────────────────────
DECIDING_ROLES = ("都要有", "有一种就算")        # 引了这两种作用的条目的行,才判「是不是这个特征」


@dataclass(frozen=True)
class Decider:
    """参与判「是不是这个特征」的一行账本条件:row 是行号(从 1 起)、where、node / clause(where 拆开;不是 node.where
    写法时为 None)、use、parts 是这一行引的、参与判定的那几条(口径并到它所在的那一条,如「有一种就算 1」)。"""
    row: int
    where: str
    node: Optional[str]
    clause: Optional[str]
    use: str
    parts: tuple

    @property
    def text(self) -> str:
        """「账本第 N 行 `where` 引 …，拿来挡」。"""
        return f"账本第 {self.row} 行 `{self.where}` 引 {'、'.join(self.parts)}，拿来{CITE_USES[self.use]}"


@dataclass(frozen=True)
class ExamLine:
    """一张例图的结果:verdict 是 ok(对上)/ missed(该认没认)/ wrong(不该认却认了)/ unknown(判不了);days 是
    查了哪些交易日;seen 是认出的那几天 [(日期, 说明)];why 是判不了的原因。"""
    example: object
    verdict: str
    days: tuple
    seen: tuple = ()
    why: str = ""


VERDICT_TEXT = {"ok": "对上", "missed": "该认没认", "wrong": "不该认却认了", "unknown": "判不了"}


def deciders(fid: str, m: Optional[Mapping]) -> tuple[list, list]:
    """一个 app 的账本里参与例图考题的行、不参与的行(只引辅证、反证的):(参与的 [Decider], 不参与的 [说明])。
    口径见模块说明「例图考题的口径」。"""
    used, skipped = [], []
    for i, r in enumerate(_rows(m), 1):
        mine = [c for c in cites(r.get("state")) if c.fid == fid]
        if not mine:
            continue
        good = [c for c in mine if c.role in DECIDING_ROLES]
        where = r.get("where") or ""
        if not good:
            skipped.append(f"账本第 {i} 行 `{where}` 只引了 {'、'.join(c.part for c in mine)}，不参与判是不是这个特征")
            continue
        node, dot, clause = where.partition(".")
        for use in sorted({c.use for c in good}):
            used.append(Decider(i, where, node if dot else None, clause if dot else None, use,
                                tuple(dict.fromkeys(f"{c.role} {c.number}" for c in good if c.use == use))))
    return used, skipped


def example_days(example, day: Sequence[str], open_days: int = OPEN_DAYS) -> list:
    """一张例图要查的交易日(day 是这只股票每根 K 线的日期):起止之间的;只给了起点的,从起点起 open_days 根。"""
    if example.end is not None:
        return [d for d in day if example.start <= d <= example.end]
    return [d for d in day if d >= example.start][:open_days]


def recognized_on(hits: Mapping, used: Sequence[Decider]) -> bool:
    """这天认没认出这个特征:hits 是 {条目: [认出它的说明]}(这天各行认出的);照定义的组合判(模块说明「例图考题的
    口径」):引到的每一条「都要有」都认出了,并且引到了「有一种就算」时至少一条认出。"""
    parts = {p for d in used for p in d.parts}
    musts = {p for p in parts if p.startswith("都要有 ")}
    kinds = parts - musts
    return all(p in hits for p in musts) and (not kinds or any(p in hits for p in kinds))


def judge(example, days: Sequence[str], event_days: set, seen: Mapping) -> ExamLine:
    """一张例图的判法:event_days 是这些天里参与判定的 node 上有事件的日子,seen 是 {认出的日子: 说明}。"""
    found = tuple((d, seen[d]) for d in days if d in seen)
    if not days:
        return ExamLine(example, "unknown", (), why="这段日期里没有交易日（或读不到这只股票的行情）")
    if not found and not any(d in event_days for d in days):
        return ExamLine(example, "unknown", tuple(days), why="这几天参与判定的 node 上一个事件都没有")
    if example.counts:
        return ExamLine(example, "ok" if found else "missed", tuple(days), found)
    return ExamLine(example, "wrong" if found else "ok", tuple(days), found)


def _recognized(dec: Decider, fn, ev) -> bool:
    """这一行在事件 ev 上认没认出它引的那几条:拿来挡的 where 不过算认出,拿来要求的 where 过了算认出。"""
    passed = bool(fn(ev))
    return (not passed) if dec.use == "block" else passed


# run(symbol) → (spec, 全部事件, 每根 K 线的日期);读不到行情时抛异常
Runner = Callable[[str], tuple]


@dataclass
class ExamResult:
    """一个 app 上考题的结果:deciders 参与判定的行、skipped 不参与的行的说明、lines 每张例图的 ExamLine(按定义里的
    次序)、problems 判不了的行(where 不在 app 里等)与读不到行情的股票。"""
    deciders: list
    skipped: list
    lines: list = field(default_factory=list)
    problems: list = field(default_factory=list)


def exam(definition: Definition, fid: str, m: Mapping, run: Runner, *, open_days: int = OPEN_DAYS) -> ExamResult:
    """在一个 app 上跑这个特征的例图考题(口径见模块说明「例图考题的口径」)。"""
    used, skipped = deciders(fid, m)
    out = ExamResult(used, skipped)
    if not used:
        return out
    runs: dict = {}
    for ex in definition.examples:
        if ex.symbol not in runs:
            try:
                runs[ex.symbol] = run(ex.symbol)
            except Exception as e:          # 读不到行情等:这只股票的例图都判不了
                runs[ex.symbol] = e
                out.problems.append(f"{ex.symbol}：{type(e).__name__}: {e}")
        got = runs[ex.symbol]
        if isinstance(got, Exception):
            out.lines.append(ExamLine(ex, "unknown", (), why=f"读不到 {ex.symbol} 的行情或 app 跑不了"))
            continue
        spec, events, day = got
        days = example_days(ex, day, open_days)
        wanted = set(days)
        by_node = {n.node_id: dict(n.where) for n in spec.nodes}
        event_days: set = set()
        hits: dict = {}                     # 日期 → {条目: [说明]}
        for dec in used:
            fn = by_node.get(dec.node, {}).get(dec.clause) if dec.node else None
            if fn is None:
                msg = f"账本第 {dec.row} 行 `{dec.where}` 在 app 里找不到这条 where（要写成 node.where 名）"
                if msg not in out.problems:
                    out.problems.append(msg)
                continue
            for ev in events:
                d = day[ev.end_idx] if getattr(ev, "node_id", None) == dec.node else None
                if d not in wanted:
                    continue
                event_days.add(d)
                if _recognized(dec, fn, ev):
                    why = (f"`{dec.where}`（{'、'.join(dec.parts)}，拿来{CITE_USES[dec.use]}）"
                           f"在 {_span(day[ev.start_idx], d)} 那个事件上认出")
                    for p in dec.parts:
                        hits.setdefault(d, {}).setdefault(p, []).append(why)
        seen = {d: "；".join(dict.fromkeys(w for ws in h.values() for w in ws))
                for d, h in hits.items() if recognized_on(h, used)}
        out.lines.append(judge(ex, days, event_days, seen))
    return out


def exam_lines(name: str, fid: str, app: str, result: ExamResult, open_days: int = OPEN_DAYS) -> list:
    """一个 app 上考题的结果写成给会话读的 Markdown 行:对不上的、判不了的排前。"""
    out = [f"## app `{app}`", ""]
    if not result.deciders:
        out.append(f"账本里没有哪一行引「{name}」（{fid}）的「都要有」或「有一种就算」：考题没法跑。")
        out += [f"- {x}" for x in result.skipped]
        return out + [""]
    out.append("参与判定的条件：" + "；".join(d.text for d in result.deciders))
    out += [f"- {x}" for x in result.skipped] + [f"- 判不了：{x}" for x in result.problems] + [""]
    order = {"missed": 0, "wrong": 0, "unknown": 1, "ok": 2}
    bad = [x for x in result.lines if x.verdict in ("missed", "wrong")]
    out.append(f"对不上 {len(bad)} 张（共 {len(result.lines)} 张例图）：")
    for x in sorted(result.lines, key=lambda x: order[x.verdict]):
        ex = x.example
        span = (f"{ex.start} 起（查从起点起 {open_days} 个交易日）" if ex.end is None
                else _span(ex.start, ex.end))
        head = f"- {VERDICT_TEXT[x.verdict]}：例图（{ex.side}）{ex.symbol} {span}"
        if x.verdict == "unknown":
            out.append(f"{head}——{x.why}")
        elif x.seen:
            out.append(f"{head}——认出的日子 {len(x.seen)} 天（查了 {len(x.days)} 天），最早 {x.seen[0][0]}：{x.seen[0][1]}")
        else:
            out.append(f"{head}——查了 {len(x.days)} 天，一天都没认出")
    return out + [""]
