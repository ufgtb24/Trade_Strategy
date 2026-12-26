"""特征定义的几样核对:让 app 的量和用户的判定分家、定义一改用它的条件就找不到这两种错露出来(规矩见
.scratch/feedback-atom-concept/spec.md 第 12 节「读市场行为的规矩」「让尺子量偏露出来的三件」;词条见
path2/GLOSSARY.md「定义 / 特征定义」「都要有、有一种就算、辅证、反证」「例图」)。

五样,对所有特征一样(不认哪个特征是市场行为、不认任何走势):
- 按特征分组 by_feature:这个 pattern 用户写的五种文字里认出的每一处引用(见下「找名字」),按被引用的特征成组,
  每处带记录种类;三种次数各算各的;两种对不上;没接上的主动引用单列(口径见下「按特征分组的口径」)。没画过框、
  没对到 node 的特征(如只在原话里引用的市场行为)靠它和下面的「用到」被会话看见;
- 用到 used_features / unmapped_features:这个 pattern 此刻用到哪些特征、各用在哪几处,以及其中哪些进「还没对到
  node 的特征」(口径见下「用到」);
- K6 unlinked_mentions:mapping 说明与账本条件行里提到了某个特征的名字,却没引它任何一条(账本条件的 reads,
  见 ledger.set_condition)。只看定义是四段写法、有条目可引的特征;
- 四项核对 four_checks:增删条目之前(或用户在页面上改了之后),列出 ① 用到它的 pattern 定义、别的特征的定义、
  mapping、账本条件行,② 提到它的用户原话,③ 用到它的 pattern 的正样本与旧反馈,④ 框与属性按作用的宽窄会不会
  翻转。能列的这里列,判断留会话;
- 例图考题 exam:拿 app 现在的字段判定义里的每张例图,算的该认出、不算的不该认出,对不上就列出来。

找名字
------
一律照认引用的规则(path2_web/annotation/mentions.py,页面画线和提示的处数是同一条):原子(主动引用)的字是哪个特征
现在的名字就算引用了它,它里面套着的短名字不另算;原子之外的字从左往右,每处取能对上的最长名字(「平台交界放量」里
不再另算一个「放量」);退出的不算。用户写的原话经 store.text_marks / body_marks 取只带原子的写法和退出的各处(行里的
与文字之外的)再认;mapping 说明、账本行这些会话写的字没有记录种类,照同一条规则认。只认字面:名字的同义说法、近似
样子认不出,那一层由会话判。

按特征分组的口径
----------------
- 读哪些文字(五种,记录种类同 mentions.KINDS):这个 pattern 的 pattern 定义;全部特征的定义(特征是跨 pattern 共用
  的,定义里写到它自己的不认);这个 pattern 的样本收的框的 note;这个 pattern 的反馈原话(用户自己挑的、题带出的作答、
  盲看标记);
  这个 pattern 的样本原话(正样本、负样本)。只认现在的名字;主动引用写着旧名的照名字历史(read_annotations 的
  name_history.by_name,原样当 history 传给规则)认成现在那个特征并标出。退出的各处、自动匹配关着的特征没标的字
  规则本身就不认,这里不出现。
- 一处带:记录种类和来源(反馈分用户自己挑的 picked / 题带出的作答 asked / 盲看标记 blind,feedback_source;样本分
  pos / neg)、第几行(整段文字按换行
  数,从 1 起)、是这一行第几处引用(主动引用、自动匹配一起按位置数,没接上的主动引用也占号,退出的不占号;摘要里
  「第几行第几处」就是它)、主动引用还是自动匹配、写的是现名还是旧名。
- 重名的几条特征(存储不为重名收紧,万一出现)并成一组,组里列出各自的编号,另列在 duplicates 里。
- 三种次数各算各的、互不相加,单位不同:
  · 样本上有它:这个 pattern 的正样本收的框里,直接框它或属性标「是」的框(按框数)。属性标「否」的另列成没有,
    没看过的不列;只在负样本收的框里有它的另列,不进次数;
  · 因它失败:用户自己挑的反馈的原话引用了它(按反馈条数);
  · sample 原话里说到:正样本的原话引用了它(按样本数)。
  pattern 定义、特征定义、框的 note 里的引用只列出,不进任何次数;负样本原话、盲看标记原话里的引用单列,也不进次数。
  题带出的作答(store 模块说明「题带出的作答」,答「是」「不是」都算)自成一格 asked:单列、不进次数。答「不是」的
  虽是他的反馈(store.own_feedback,反馈状态、交还时「每条还在买的反馈都有去处」都算它),但那天是 skill 挑来问的,
  不和他自己挑的混进「因它失败」(spec D14 的防:skill 问得多的那个毛病,次数会跟着涨)。
- 没接上的主动引用(规则给的 link = unlinked:字不是哪个特征现在的名字,名字历史里也认不出唯一一个)不进任何特征的组,
  按字成组单列;名字历史里这个字指向不止一个特征时写出是哪几个。
- 两种对不上(只看算进次数的两种原话:用户自己挑的反馈、正样本):
  · 正样本的原话说到某个特征,它收的框里却没有直接框它、属性也没标「是」;
  · 原话引用了 X(反馈按 start～end,正样本按样本日),而 X 的定义「例图（不算）」里有同一只股票、日子碰上的一张。
    例图的日子照 example_days(只给了起点的从起点起 OPEN_DAYS 个交易日);交易日由调用方给。例图只给了起点、记录又
    不在起点之前就完了,而给的交易日里取不出这张例图的日子(没给这只股票,或给的那段够不着起点)时,列成核不了。

用到
----
- 特征 F 在 pattern P 里用到 = 此刻在下面五个来源之一出现过,按出现的地方现算,不存在特征上(特征跨 pattern 共用,
  存下的作用域会过期):P 的 mapping 的 features 写了它(mapping);P 的样本(正负都算)收的框直接框它、或框上记了
  它这个属性,标是、否都算(box,按框数);P 的 pattern 定义里引用了它(pattern_definition);P 的样本原话里引用了它
  (pos / neg,按处数);P 的反馈原话里引用了它(用户自己挑的 picked、题带出的作答 asked、盲看标记 blind,按处数)。
  原话里的引用照
  mention_places 认(主动引用和自动匹配都算,退出的不算;写着旧名的主动引用照名字历史认)。特征定义、框的 note
  里的引用不算用到。
- 「还没对到 node 的特征」那张清单(node_list、unmapped_of、unmapped_features):用到、并且来源里有 mapping、框与属性、pattern
  定义、正样本原话之一的,再去掉 mapping 已对到 node 的。只在反馈原话(含盲看标记)、负样本原话里用到的不进:
  反馈原话里的是抱怨里提到的东西,不当成 app 必须认出来的一段(他的反馈由交还前的检查管去处)。哪天它被画成框、
  加成属性、写进正样本原话或 pattern 定义,它当场就进。
- 依据只有此刻用在哪,不看特征是什么样的说法(没有「偏差」「市场行为」这类身份)。

K6 的口径
--------
- 账本里的条件(现在的值,ledger.read_session:两种格式都行;账本只记 app 里现在有的条件):会话写的字(理由 why、
  读的 pattern 定义原句)提到了特征 F、而这条条件没引 F 的任何一条(reads 里没有 F),就列出;
- mapping 说明(notes,键是 node 或 node.where):提到 F、同一个 where 的账本条件没引 F 的任何一条,就列出;键是
  node、mapping 的 features 又把 F 对到了这个 node 的不列(四项核对 ① 照 features 找得到它)。

四项核对的口径
--------------
- 一次改动 Change:add(加一条,给段)、remove(删一条,给段与编号)、measure(加、删或改了某一条下的口径)。一条
  原地改字(定义的锁不许,用户在页面上改的会出现)当删一条、加一条;一条换了段同样是删一条、加一条;
- ① pattern 定义里提到它的那几行;别的特征的定义里写到它的那几行(它自己的定义不认,四段写法的写明那一行在哪一段
  第几条:定义写到它,它的意思一变,那个特征读起来的意思跟着变);mapping 的 features 把它对到哪个 node、账本里引了
  它的条件(写明引的是哪几条、拿来挡还是拿来要求,引的正是这次删、改口径的那一条的标出来),以及 K6 那种提到它却没引
  的条件与说明;
- ② 反馈 note(用户自己挑的反馈和题带出的作答;盲看标记不列)、样本 note 里提到它的,账本里他说的话现在的值里挂在
  它下面的(只管一处的值、待办;attach.entries 列出、attach.in_scope 取这个特征的:只看三个住处现在的话,被换掉的
  旧话不列,spec §2.7;旧格式账本另列待迁移那一组里他提到它的原话,ledger.to_migrate_words);
- ①② 读用户写的字照「找名字」认,history 给了就照名字历史认写着旧名的主动引用(同按特征分组);别的特征的定义
  只列在 ①,不在 ② 重列;
- ③ 用到它的每个 pattern(① 里出现的):这次改动让它变宽、条件拿来挡,或变窄、拿来要求时,列正样本(这种样子
  出现在哪些正样本附近,会话去看);变宽、拿来要求,或变窄、拿来挡时,列旧反馈(用户自己挑的和答「不是」的作答);
  口径改了、或没有引用说明怎么用的,两样都列;
- ④ 加「有一种就算」、删「都要有」变宽,列属性标成「否」的框;加「都要有」、删「有一种就算」变窄,列属性标成「是」
  的框和直接框这个特征的框;辅证、反证不变,前提是没有在 app 里的条件引它(引了的列出来,前提不成立);口径改了,
  在例图上跑一次考题。

例图考题的口径
--------------
- 用哪些条件判:引了这个特征「都要有」「有一种就算」条目(含其下口径)的账本条件。只引辅证、反证的不参与(它们说的
  不是「是不是这个特征」),列出来写明。where 要写成 node.where 名、在 app 里找得到,否则这一条判不了;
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

import bisect
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Sequence

from path2_web.annotation import store
from path2_web.annotation.feature_definition import Definition, Example, parse_definition
from path2_web.annotation.ledger_legacy import CITE_USES, parse_part
from path2_web.annotation.mentions import EXITED, mentions

OPEN_DAYS = 20                                    # 只给了起点的例图查几个交易日(待验证)
WIDER, NARROWER, SAME, MEASURE = "wider", "narrower", "same", "measure"


# ───────────────────────── 找名字 ─────────────────────────
def _marks(kind: str, value: Mapping) -> list:
    """一条记录上那段用户写的文字,写成 _mentioned 要的 [(只带原子的 body, 退出的各处)](store.text_marks;
    kind 是它的记录种类 feedback / sample / pattern)。"""
    m = store.text_marks(kind, value)
    return [(m["body"], m["exits"])]


def _plain(text: Optional[str]) -> list:
    """一段没有标记的文字(会话写的字),写成 _mentioned 要的样子。"""
    return [(text or "", ())]


def _mentioned(texts: Sequence, kind: Optional[str], features: Sequence[Mapping], *, owner: Optional[str] = None,
               history: Optional[Mapping] = None) -> dict:
    """几段文字(每段是 (body, 退出的各处))引用了的特征:{编号: [对上的字…]},按出现次序。认法见模块说明
    「找名字」;kind 是记录种类(会话写的字为 None);owner、history 同 mentions.mentions。"""
    out: dict = {}
    for body, exits in texts:
        for m in mentions(body, kind, features, owner=owner, history=history, exits=exits):
            if not m.counted:
                continue
            for fid in m.fids:
                if m.text not in out.setdefault(fid, []):
                    out[fid].append(m.text)
    return out


def _with_items(features: Sequence[Mapping]) -> dict:
    """定义是四段写法、有条目可引的特征:{编号: 拆开的定义}。"""
    out = {}
    for f in features:
        d = parse_definition(f.get("definition"))
        if d.structured and d.items:
            out[f["id"]] = d
    return out


# ───────────────────────── 按特征分组 ─────────────────────────
PICKED, ASKED, BLIND, POS, NEG = "picked", "asked", "blind", "pos", "neg"
FAILED, SAID = "failed", "said"            # 进哪种次数:因它失败、sample 原话里说到


def feedback_source(v: Mapping) -> str:
    """一条反馈这种记录按谁挑的那天分来源:用户自己挑的 picked、题带出的作答 asked(答「是」「不是」都算)、盲看标记
    blind(store.blind_mark)。页面上「找特征」的来源(path2_web_ui/src/annotate/hints.ts 的 recordsOf)同一个分法。"""
    if store.blind_mark(v):
        return BLIND
    return PICKED if v.get("source") == "picked" else ASKED


@dataclass(frozen=True)
class Record:
    """一段用户写的文字所在的那条记录:kind 是记录种类(mentions.KINDS 之一);rid 是记录编号(pattern 定义是 pattern
    名,特征定义是特征编号,框的 note 是框编号);source 是来源(反馈 picked / asked / blind,见 feedback_source;样本
    pos / neg;别的为 None);
    symbol、start、end 是所在股票和日子(样本的 start = end = 样本日;框是框的起止;pattern 定义、特征定义都为
    None);name 是特征定义的主人现在的名字(别的为 None)。"""
    kind: str
    rid: str
    source: Optional[str] = None
    symbol: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    name: Optional[str] = None


@dataclass(frozen=True)
class Place:
    """一处引用:record 是它写在哪条记录;line 是第几行(从 1 起),line_text 是那一行的字;n 是这一行第几处引用(从 1
    起,主动引用、自动匹配一起按位置数,退出的不占号;摘要里写「第 line 行第 n 处」);at 是它在
    这一行里的起点(按字数);text 是那几个字;fids、state、link 同 mentions.Mention(state 只有 marked /
    auto_matched,退出的不出现)。"""
    record: Record
    line: int
    line_text: str
    n: int
    at: int
    text: str
    fids: tuple
    state: str
    link: str

    @property
    def counted_as(self) -> Optional[str]:
        """这一处进哪种次数:failed(因它失败)/ said(sample 原话里说到)/ None(不进次数)。"""
        if self.record.kind == "feedback" and self.record.source == PICKED:
            return FAILED
        if self.record.kind == "sample" and self.record.source == POS:
            return SAID
        return None

    @property
    def aside(self) -> bool:
        """单列的一处:负样本原话、盲看标记原话、题带出的作答里的(不进任何次数)。"""
        return self.record.source in (BLIND, NEG, ASKED)


@dataclass(frozen=True)
class FeatureGroup:
    """一个被引用的特征:name 是现在的名字;fids 是叫这个名字的几条特征记录(重名时不止一个,按特征清单的次序);
    definitions 是 [(编号, 定义原文或 None)];places 是引到它的各处,按记录先后;boxes 是这个 pattern 的正样本收的
    框里直接框它或属性标「是」的框编号,boxes_no 是属性标「否」的,neg_boxes 是只在负样本收的框里有它的。"""
    name: str
    fids: tuple
    definitions: tuple
    places: tuple
    boxes: tuple
    boxes_no: tuple
    neg_boxes: tuple

    @property
    def failed(self) -> tuple:
        """因它失败:原话引用了它的用户自己挑的反馈编号(不重复,按先后)。"""
        return tuple(dict.fromkeys(p.record.rid for p in self.places if p.counted_as == FAILED))

    @property
    def said(self) -> tuple:
        """sample 原话里说到:原话引用了它的正样本编号(不重复,按先后)。"""
        return tuple(dict.fromkeys(p.record.rid for p in self.places if p.counted_as == SAID))


@dataclass(frozen=True)
class Unboxed:
    """第一种对不上:正样本 sample 的原话说到了 group 那个特征,它收的框里却没有直接框它、属性也没标「是」;
    boxes_no 是属性标「否」的那几个框。"""
    sample: Record
    group: FeatureGroup
    boxes_no: tuple


@dataclass(frozen=True)
class ExcludedDay:
    """第二种对不上:place 那一处引用了特征 fid,而它的定义「例图（不算）」里 example 那一张和这条记录的日子碰上;
    checked 为 False 是核不了(例图只给了起点、又拿不到这只股票的交易日)。"""
    place: Place
    fid: str
    example: Example
    checked: bool = True


@dataclass(frozen=True)
class ByFeature:
    """按特征分组的结果(口径见模块说明「按特征分组的口径」)。unlinked 是 [(字, 名字历史里它指向的编号, 各处)],
    按字第一次出现的先后;duplicates 是 [(名字, 编号…)],全部特征里重名的。"""
    groups: tuple
    unlinked: tuple
    unboxed: tuple
    excluded_days: tuple
    duplicates: tuple


def user_texts(state: Mapping, pattern: str) -> list:
    """这个 pattern 会话要读的五种用户文字:[(Record, store.text_marks 的结果, owner)]。次序:pattern 定义、全部特征的
    定义,再按股票逐只:样本收的框的 note、反馈、样本。"""
    out = []
    pat = next((p for p in state.get("patterns", []) if p["name"] == pattern), None)
    if pat is not None and pat.get("definition"):
        out.append((Record("pattern_definition", pattern), store.text_marks("pattern", pat), None))
    for f in state.get("features", []):
        if f.get("definition"):
            out.append((Record("feature_definition", f["id"], name=f.get("name")), store.text_marks("feature", f),
                        f["id"]))
    for c in state.get("charts", []):
        sym = c["symbol"]
        samples = [s for s in c.get("samples", []) if s.get("pattern") == pattern]
        members = {bid for s in samples for bid in s.get("members") or ()}
        for b in c.get("boxes", []):
            if b["id"] in members and b.get("note"):
                out.append((Record("box_note", b["id"], symbol=sym, start=b.get("start"), end=b.get("end")),
                            store.text_marks("box", b), None))
        for fb in c.get("feedback", []) or []:
            if fb.get("pattern") == pattern and fb.get("note"):
                src = feedback_source(fb)
                out.append((Record("feedback", fb["id"], src, sym, fb["start"], fb["end"]),
                            store.text_marks("feedback", fb), None))
        for s in samples:
            if s.get("note"):
                src = POS if s.get("judgment") == "pos" else NEG
                out.append((Record("sample", s["id"], src, sym, s["date"], s["date"]), store.text_marks("sample", s),
                            None))
    return out


def _places(rec: Record, m: Mapping, features: Sequence[Mapping], owner: Optional[str],
            history: Optional[Mapping]) -> list:
    """一条记录(m 是它的 store.text_marks)里认出的各处引用,退出的不在内;第几行、第几处见 Place。"""
    text = m["text"]
    starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
    out, seen = [], {}
    for x in mentions(m["body"], rec.kind, features, owner=owner, history=history, exits=m["exits"]):
        if x.state == EXITED:
            continue
        k = bisect.bisect_right(starts, x.s)
        lo = starts[k - 1]
        hi = starts[k] - 1 if k < len(starts) else len(text)
        seen[k] = seen.get(k, 0) + 1
        out.append(Place(rec, k, text[lo:hi], seen[k], x.s - lo, x.text, x.fids, x.state, x.link))
    return out


def mention_places(state: Mapping, pattern: str, history: Optional[Mapping] = None) -> list:
    """这个 pattern 的五种用户文字里认出的各处引用(Place;退出的不在内),按记录先后、记录里按位置。认法照
    mentions.mentions;history 是名字历史(read_annotations 的 name_history.by_name),不给就只认现在的名字。"""
    features = state.get("features", [])
    return [p for rec, m, owner in user_texts(state, pattern) for p in _places(rec, m, features, owner, history)]


def record_places(kind: str, rid: str, value: Mapping, features: Sequence[Mapping],
                  history: Optional[Mapping] = None) -> list:
    """编号为 rid 的一条反馈(kind feedback)或样本(kind sample)的原话里认出的各处引用(同 mention_places 里这一条
    记录的那几处;features 是特征清单,history 是名字历史 by_name)。没有原话的为 []。"""
    if not value.get("note") and not value.get("lines"):
        return []
    if kind == "feedback":
        rec = Record("feedback", rid, feedback_source(value), value.get("symbol"),
                     value.get("start"), value.get("end"))
    else:
        rec = Record("sample", rid, POS if value.get("judgment") == "pos" else NEG, value.get("symbol"),
                     value.get("date"), value.get("date"))
    return _places(rec, store.text_marks(kind, value), features, None, history)


def outside_text(line_text: str, places: Sequence) -> str:
    """一行字里引用之外的字:去掉这一行各处引用(places 是这一行的 Place:主动引用含没接上的、自动匹配)的那几个字,
    其余照原样连起来(退出的字退回普通的字,算在内;不去标点)。"""
    out, at = [], 0
    for p in sorted(places, key=lambda p: p.at):
        out.append(line_text[at:p.at])
        at = p.at + len(p.text)
    return "".join(out) + line_text[at:]


def _box_index(state: Mapping, pattern: str) -> tuple:
    """这个 pattern 的样本收的框:({框编号: 框}, 正样本收的框编号, 负样本收的框编号)。"""
    boxes, pos, neg = {}, set(), set()
    for c in state.get("charts", []):
        for b in c.get("boxes", []):
            boxes[b["id"]] = b
        for s in c.get("samples", []):
            if s.get("pattern") == pattern:
                (pos if s.get("judgment") == "pos" else neg).update(s.get("members") or ())
    return boxes, pos, neg


def _has(box: Mapping, fids) -> Optional[bool]:
    """框有没有这个特征(fids 是同名的几条):直接框它或属性标「是」→ True;属性标「否」→ False;别的 → None。"""
    attrs = box.get("attrs") or {}
    if box.get("feature") in fids or any(attrs.get(f) is True for f in fids):
        return True
    if any(attrs.get(f) is False for f in fids):
        return False
    return None


def by_feature(state: Mapping, pattern: str, *, history: Optional[Mapping] = None,
               dates: Optional[Mapping] = None) -> ByFeature:
    """这个 pattern 的按特征分组(口径见模块说明「按特征分组的口径」)。state 是 read_annotations 的 state;history 是
    它的 name_history.by_name;dates 是 {股票: 这只股票每根 K 线的日期},核第二种对不上里只给了起点的例图用(缺了的
    股票列成核不了)。"""
    features = state.get("features", [])
    by_name: dict = {}
    for f in features:
        by_name.setdefault(f.get("name"), []).append(f)
    name_of = {f["id"]: f.get("name") for f in features}
    places = mention_places(state, pattern, history)
    boxes, pos, neg = _box_index(state, pattern)

    grouped: dict = {}
    unlinked: dict = {}
    for p in places:
        if p.fids:
            grouped.setdefault(name_of[p.fids[0]], []).append(p)
        else:
            unlinked.setdefault(p.text, []).append(p)

    groups = []
    for name, fs in by_name.items():
        if name not in grouped:
            continue
        fids = tuple(f["id"] for f in fs)
        has = {bid: _has(boxes[bid], fids) for bid in pos | neg if bid in boxes}
        groups.append(FeatureGroup(
            name, fids, tuple((f["id"], f.get("definition")) for f in fs), tuple(grouped[name]),
            tuple(sorted(b for b in pos if has.get(b) is True)), tuple(sorted(b for b in pos if has.get(b) is False)),
            tuple(sorted(b for b in neg - pos if has.get(b) is True))))

    unboxed = []
    samples = {s["id"]: s for c in state.get("charts", []) for s in c.get("samples", [])}
    for g in groups:
        for p in g.places:
            if p.counted_as != SAID or any(u.sample == p.record and u.group is g for u in unboxed):
                continue
            mine = [boxes[b] for b in samples[p.record.rid].get("members") or () if b in boxes]
            if not any(_has(b, g.fids) is True for b in mine):
                unboxed.append(Unboxed(p.record, g, tuple(b["id"] for b in mine if _has(b, g.fids) is False)))

    defs = {f["id"]: parse_definition(f.get("definition")) for f in features}
    excluded = []
    for g in groups:
        for p in g.places:
            if p.counted_as is None:
                continue
            for fid in g.fids:
                for ex in defs[fid].examples:
                    if ex.counts or ex.symbol != p.record.symbol:
                        continue
                    if ex.end is not None:
                        days = [ex.start, ex.end]
                    elif p.record.end < ex.start:            # 记录在例图起点之前就完了,碰不上
                        continue
                    else:
                        days = example_days(ex, (dates or {}).get(p.record.symbol, ()))
                        if not days:                         # 拿不到这只股票那几天的交易日
                            excluded.append(ExcludedDay(p, fid, ex, checked=False))
                            continue
                    if days[0] <= p.record.end and p.record.start <= days[-1]:
                        excluded.append(ExcludedDay(p, fid, ex))

    unl = tuple((text, tuple((history or {}).get(text, ())), tuple(ps)) for text, ps in unlinked.items())
    dups = tuple((name, tuple(f["id"] for f in fs)) for name, fs in by_name.items() if len(fs) > 1)
    return ByFeature(tuple(groups), unl, tuple(unboxed), tuple(excluded), dups)


# ───────────────────────── 这个 pattern 用到的特征 ─────────────────────────
MAPPING, BOX, PATTERN_DEFINITION = "mapping", "box", "pattern_definition"
USE_SOURCES = (MAPPING, BOX, PATTERN_DEFINITION, POS, NEG, PICKED, ASKED, BLIND)   # 「用到」的来源,也是输出里的次序
NODE_LIST_SOURCES = (MAPPING, BOX, PATTERN_DEFINITION, POS)    # 让特征进「还没对到 node 的特征」那张清单的来源


def used_features(state: Mapping, pattern: str, m: Optional[Mapping] = None, *,
                  history: Optional[Mapping] = None) -> dict:
    """这个 pattern 此刻用到的特征(口径见模块说明「用到」):{特征编号: {来源: 几处}},来源取 USE_SOURCES、按它排;
    特征按特征清单的次序,清单里没有的编号(框或 mapping 写着、词表里已没有)排最后。m 是这个 pattern 的 app 的
    mapping(path2_web.mapping 读出的样子,只用 features;None = 还没有 app);history 是名字历史 by_name。"""
    out: dict = {}

    def add(fid, source) -> None:
        counts = out.setdefault(fid, {})
        counts[source] = counts.get(source, 0) + 1

    for fid in (m or {}).get("features") or {}:
        add(fid, MAPPING)
    boxes, pos, neg = _box_index(state, pattern)
    for bid in sorted(pos | neg):
        box = boxes.get(bid)
        if box is not None:
            for fid in dict.fromkeys([box.get("feature"), *(box.get("attrs") or {})]):
                if fid is not None:
                    add(fid, BOX)
    for p in mention_places(state, pattern, history):
        source = PATTERN_DEFINITION if p.record.kind == "pattern_definition" else p.record.source
        if p.record.kind in ("pattern_definition", "feedback", "sample"):
            for fid in p.fids:
                add(fid, source)
    known = [f["id"] for f in state.get("features", [])]
    order = [fid for fid in known if fid in out] + sorted(set(out) - set(known))
    return {fid: {s: out[fid][s] for s in USE_SOURCES if s in out[fid]} for fid in order}


def node_list(uses: Mapping) -> list:
    """used_features 的结果里,够格进「还没对到 node 的特征」那张清单的(来源里有 NODE_LIST_SOURCES 之一的;对没对到
    node 由 unmapped_of 再按 mapping 筛)。只在 feedback 原话、盲看标记原话、negative sample 原话里用到的不在内。"""
    return [fid for fid, counts in uses.items() if any(s in counts for s in NODE_LIST_SOURCES)]


def unmapped_of(uses: Mapping, m: Optional[Mapping]) -> list:
    """「还没对到 node 的特征」:node_list 里 mapping(m,None = 还没有 app)没把它对到 node 的编号,按 uses 的次序。"""
    mapped = set((m or {}).get("features") or {})
    return [fid for fid in node_list(uses) if fid not in mapped]


def unmapped_features(state: Mapping, pattern: str, m: Optional[Mapping] = None, *,
                      history: Optional[Mapping] = None) -> dict:
    """「还没对到 node 的特征」:{特征编号: 名字}(词表里没有的编号写「词表里没有」),按 used_features 的次序。
    摘要「定义」一节(同经 unmapped_of)与自查都照它,两边同一个口径。"""
    names = {f["id"]: f.get("name") for f in state.get("features", [])}
    return {fid: names.get(fid, "词表里没有")
            for fid in unmapped_of(used_features(state, pattern, m, history=history), m)}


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


@dataclass(frozen=True)
class _Cite:
    """账本里一条条件引的特征定义的一条(条件 reads 里的 {feature, item, use}):part 是「<段> <n>[ / 口径 <m>]」。"""
    fid: str
    role: str
    number: int
    measure: Optional[int]
    use: str

    @property
    def part(self) -> str:
        return f"{self.role} {self.number}" + (f" / 口径 {self.measure}" if self.measure is not None else "")


def _ledger(m: Optional[Mapping]):
    """mapping 的账本读成现在的值(ledger.read_session:两种格式都行,旧格式在内存里转好);读不出为 None。"""
    from path2_web.annotation import ledger as L
    try:
        return L.read_session((m or {}).get("session"))
    except L.LedgerError:
        return None


def _conditions(m: Optional[Mapping]) -> list:
    """mapping 的账本里现在的条件 [(where, 条件现在的值)],按 where 排(读不出为空)。"""
    led = _ledger(m)
    return sorted(((led.by_session.get("conditions") or {}) if led is not None else {}).items())


def _cites(cond: Mapping) -> list:
    """一条条件引的特征条目 [_Cite](reads 里的 {feature, item, use},按次序;条目写法读不出的跳过)。"""
    out = []
    for r in cond.get("reads") or ():
        if "feature" not in r:
            continue
        try:
            role, number, measure = parse_part(r["item"])
        except ValueError:
            continue
        out.append(_Cite(r["feature"], role, number, measure, r["use"]))
    return out


def _cond_words(cond: Mapping) -> str:
    """一条条件里会话写的字:理由与读的 pattern 定义原句(K6 在它里面找特征名)。"""
    return "\n".join([cond.get("why") or "", *(r["pattern"] for r in cond.get("reads") or () if "pattern" in r)])


def unlinked_mentions(features: Sequence[Mapping], m: Optional[Mapping]) -> list:
    """一个 app 的 mapping 里 K6 列出的各处(口径见模块说明「K6 的口径」),按 where、特征编号排。m 是
    path2_web.mapping 读出的那个 app 的 mapping(用 notes、features、session:账本读成现在的值);None → []。"""
    if m is None:
        return []
    citable = _with_items(features)
    names = {f["id"]: f["name"] for f in features}
    conds = _conditions(m)
    cited_at = {where: {c.fid for c in _cites(cond)} for where, cond in conds}
    found: dict = {}

    def add(key, fid, source):
        found.setdefault((key, fid), []).append(source)

    for where, cond in conds:
        words = _cond_words(cond)
        for fid in _mentioned(_plain(words), None, features):
            if fid in citable and fid not in cited_at[where]:
                add((where, None), fid, (f"账本条件 `{where}`", words))
    mapped = dict(m.get("features") or {})
    for key, text in (m.get("notes") or {}).items():
        for fid in _mentioned(_plain(text), None, features):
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
        out.append(f"- `{h.label}` 提到「{h.name}」（{h.fid}），没引它任何一条：")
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


# 四节的标题,和看每一节时要问自己的:脚本只列,判断归会话
FOUR = (
    ("① 用到它的 pattern 定义、别的特征的定义、mapping 与账本条件行",
     "这一种在这里也照样成立吗；新加的一种，它单独就够、还是只算辅证；别的特征的定义写到它的，那一条照样成立吗。"
     "各 pattern 在自己的下一轮处理，不在这一次改定义里一起改"),
    ("② 提到它的用户原话", "他以前对同一种或相近样子定过什么后果（相近样子要你自己找）；两句原话并排给他看"),
    ("③ 用到它的 pattern 的正样本与旧反馈",
     "拿来挡的条件，定义变宽了，这种样子出现在哪些正样本附近，先报；拿来要求的，旧反馈里有没有会因此放出来的"),
    ("④ 框与属性按作用的宽窄翻转", "列出的这几处会不会翻；辅证、反证不变，口径改了的跑一次例图考题"),
)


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
        for (title, ask), body in zip(FOUR, (self.uses, self.words, self.samples, self.flips)):
            out += [f"## {title}", "", f"问自己：{ask}", "", *(body or ["没有。"]), ""]
        return out


def _one_line(text: Optional[str]) -> str:
    """原文压成一行(换行、连续空白并成一个空格)。"""
    return " ".join((text or "").split())


def _span(a: str, b: str) -> str:
    """起止日期,同一天只写一个。"""
    return a if a == b else f"{a}～{b}"


def _part_at(d: Definition, line: int) -> Optional[str]:
    """四段写法的定义里第 line 行(从 1 起)落在哪一条下:「释义」「有一种就算 2」「有一种就算 2 / 口径 1」「例图（不算）」
    (一条的续行、出处、会话加行都算它的);旧写法,或落在第一条之前的为 None。"""
    if not d.structured:
        return None
    marks = [(d.gloss.line, "释义")] if d.gloss is not None else []
    for it in d.items:
        marks.append((it.line, it.part))
        marks += [(x.line, f"{it.part} / 口径 {x.number}") for x in it.measures]
    marks += [(e.line, f"例图（{e.side}）") for e in d.examples]
    before = [x for x in marks if 0 < x[0] <= line]
    return max(before)[1] if before else None


def _definition_uses(features: Sequence[Mapping], fid: str, history: Optional[Mapping]) -> list:
    """① 里别的特征的定义写到 fid 的各行(它自己的定义不认,照「找名字」认,退出的不算),写成给会话读的 Markdown 行。"""
    out = []
    for f in features:
        if f["id"] == fid or not f.get("definition"):
            continue
        m = store.text_marks("feature", f)
        hits = sorted({m["text"].count("\n", 0, x.s) + 1
                       for x in mentions(m["body"], "feature_definition", features, owner=f["id"], history=history,
                                         exits=m["exits"]) if x.counted and fid in x.fids})
        if not hits:
            continue
        rows, d = m["text"].split("\n"), parse_definition(f.get("definition"))
        out.append(f"- 特征「{f.get('name')}」（{f['id']}）的定义：")
        for k in hits:
            part = _part_at(d, k)
            out.append(f"  - 第 {k} 行" + (f"（{part}）" if part else "") + f"：{_one_line(rows[k - 1])}")
    return out


def four_checks(state: Mapping, feature: Mapping, changes: Sequence[Change], mappings: Sequence[Mapping], *,
                history: Optional[Mapping] = None) -> FourChecks:
    """一个特征的一组改动跑四项核对(口径见模块说明「四项核对的口径」)。state 是标注现在的状态;feature 是这个特征
    ({id, name, definition});mappings 是全部 app 的 mapping(path2_web.mapping 读出的样子,用 pattern、app、notes、
    features、feature_wheres、session);history 是名字历史 by_name(read_annotations 的 name_history.by_name),不给就只认现在的
    名字。"""
    fid, name = feature["id"], feature["name"]
    features = state.get("features", [])
    rep = FourChecks(f"「{name}」（{fid}）", list(changes))
    touched = {c.part for c in changes if c.kind in ("remove", "measure") and c.part}
    using: dict = {}                                  # pattern → 用法集合(block / require;没写怎么用的记 None)

    for p in state.get("patterns", []):
        marks = [store.body_marks(x["body"]) for x in store.definition_lines(p)]
        lines = [m["text"] for m in marks
                 if fid in _mentioned([(m["body"], m["exits"])], "pattern_definition", features, history=history)]
        if lines:
            using.setdefault(p["name"], set()).add(None)
            rep.uses.append(f"- pattern `{p['name']}` 的定义：")
            rep.uses += [f"  - {_one_line(x)}" for x in lines]
    rep.uses += _definition_uses(features, fid, history)
    for m in mappings:
        pattern, app = m.get("pattern"), m.get("app")
        node = (m.get("features") or {}).get(fid)
        if node:
            using.setdefault(pattern, set()).add(None)
            where = (m.get("feature_wheres") or {}).get(fid)
            rep.uses.append(f"- app `{app}`（pattern `{pattern}`）的 mapping 把它对到 node `{node}`"
                            + (f"，由条件 `{where}` 认" if where else ""))
        for where, cond in _conditions(m):
            mine = [c for c in _cites(cond) if c.fid == fid]
            if not mine:
                continue
            using.setdefault(pattern, set()).update(c.use for c in mine)
            parts = "、".join(f"{c.part}（拿来{CITE_USES[c.use]}"
                             + ("，正是这次删、改口径的那一条" if f"{c.role} {c.number}" in touched else "") + "）"
                             for c in mine)
            rep.uses.append(f"- app `{app}` 账本里的条件 `{where}` 引了：{parts}")
        hits = [h for h in unlinked_mentions(state.get("features", []), m) if h.fid == fid]
        if hits:
            using.setdefault(pattern, set()).add(None)
            rep.uses.append(f"- app `{app}` 里提到它、没引它任何一条的：")
            rep.uses += ["  " + x for x in unlinked_lines(hits)]

    for c in state.get("charts", []):
        for fb in c.get("feedback", []) or []:
            if not store.blind_mark(fb) and fid in _mentioned(_marks("feedback", fb), "feedback", features,
                                                                  history=history):
                kind = "反馈" if store.own_feedback(fb) else "答「是」的作答"     # 后者:题带出的作答里答「是」的
                rep.words.append(f"- {kind} {fb['id']}（{fb.get('pattern')}，{c['symbol']} {_span(fb['start'], fb['end'])}）："
                                 f"{_one_line(fb.get('note'))}")
        for s in c.get("samples", []):
            if fid in _mentioned(_marks("sample", s), "sample", features, history=history):
                rep.words.append(f"- 样本 {s['id']}（{s.get('pattern')}，{c['symbol']} {s['date']}）：{_one_line(s.get('note'))}")
    rep.words += _ledger_words(state, fid, mappings, history)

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


def _ledger_words(state: Mapping, fid: str, mappings: Sequence[Mapping], history: Optional[Mapping]) -> list:
    """② 里账本那一半:各 app 账本里他说的话现在的值(只管一处的值、待办)挂在这个特征下的,一处一行。挂法照
    attach.entries(话里带特征名的照名字配,会话判过挂哪的照它记的 features),取这个特征的照 attach.in_scope;
    被换掉的旧话不在账本里,不列(spec §2.7「在三个住处现在的话里找」)。定义、页面上写的另在 ①、② 的前半列。"""
    from path2_web.annotation import attach
    from path2_web.annotation import ledger as L
    out = []
    for m in mappings:
        led = _ledger(m)
        if led is None or not m.get("pattern"):
            continue
        items = attach.entries(state, m["pattern"], session=led.session, values=L.now(led.session), history=history)
        for e in attach.in_scope(items, [fid]):
            if e.home in (attach.SAID, attach.TODO):
                what = "他说的" if e.home == attach.SAID else "待办"
                out.append(f"- app `{m.get('app')}` 账本里{what} {e.ref}" + (f"（{e.note}）" if e.note else "")
                           + f"：「{e.text}」")
        for date, where, quote in L.to_migrate_words(led):
            if fid in _mentioned(_plain(quote), None, state.get("features", [])):
                out.append(f"- app `{m.get('app')}` 账本里待迁移的他的话(旧账本 `{where}` 那一行,{date or '日期不明'})："
                           f"「{quote}」")
    return out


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
                if f.get("pattern") == pattern and store.own_feedback(f)]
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
            using = [f"  - app `{m.get('app')}` 账本里的条件 `{where}` 引了 {c.part}"
                     for m in mappings for where, cond in _conditions(m)
                     for c in _cites(cond) if c.fid == fid and c.role == ch.role]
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
    """参与判「是不是这个特征」的一条账本条件:where、node / clause(where 拆开;不是 node.where 写法时为 None)、use、
    parts 是这一条引的、参与判定的那几条(口径并到它所在的那一条,如「有一种就算 1」)。"""
    where: str
    node: Optional[str]
    clause: Optional[str]
    use: str
    parts: tuple

    @property
    def text(self) -> str:
        """「账本里的条件 `where` 引 …，拿来挡」。"""
        return f"账本里的条件 `{self.where}` 引 {'、'.join(self.parts)}，拿来{CITE_USES[self.use]}"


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
    """一个 app 的账本里参与例图考题的条件、不参与的条件(只引辅证、反证的):(参与的 [Decider], 不参与的 [说明])。
    口径见模块说明「例图考题的口径」。"""
    used, skipped = [], []
    for where, cond in _conditions(m):
        mine = [c for c in _cites(cond) if c.fid == fid]
        if not mine:
            continue
        good = [c for c in mine if c.role in DECIDING_ROLES]
        if not good:
            skipped.append(f"账本里的条件 `{where}` 只引了 {'、'.join(c.part for c in mine)}，不参与判是不是这个特征")
            continue
        node, dot, clause = where.partition(".")
        for use in sorted({c.use for c in good}):
            used.append(Decider(where, node if dot else None, clause if dot else None, use,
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


# check: verdict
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
                msg = f"账本里的条件 `{dec.where}` 在 app 里找不到这条 where（要写成 node.where 名）"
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
