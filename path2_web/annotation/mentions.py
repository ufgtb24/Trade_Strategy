"""认引用:用户写的一段文字里,哪几处写到了哪个特征、各是三种状态里的哪一种。页面画线、提示列表的处数、会话读原话都
照这一条规则(规格见 .scratch/feature-unification/spec.md 第 2 节「认的规则」、第 6 节「没标的字只认现在的名字」
「写着旧名的残留主动引用照改名记录认」)。纯函数,不读存储:输入由调用方读好传进来。另有 renamed_back:会话核存下的
引文时用的「改名前可能的样子」,不是认法(见它的说明)。

前端 path2_web_ui/src/annotate/mentions.ts 是同一条规则的另一份实现;两份都要逐例通过共用例句表
tests/path2_web/fixtures/mention_examples.json(唯一的事实来源,不另抄答案)。改这里的认法,两边和例句表一起改。

输入(mentions 的参数;下面几样的形状是和存储、改名记录两边的接口,改形状要和那两边一起改)
------------------------------------------------------------------------------------------
- body:一段文字连同里面的主动引用,只带原子的写法:字串与 {atom: 字} 交替的数组;没有主动引用的文字给一个字串
  即可。存储里的原话还带着行里的退出 {exit: 字}、记录上还有文字之外的退出清单,先经 store.text_marks(一条记录
  的整段文字)或 store.body_marks(一行)摊成只带原子的 body 和退出的各处,再把两样传进来。
- kind:这段文字是哪一种(记录种类),五种之一——feedback(feedback 原话,含盲看标记)、sample(sample 原话)、
  pattern_definition(pattern 定义)、feature_definition(特征定义)、box_note(框的 note)。会话自己写的字
  (mapping 说明、账本行、账本里抄下的用户原话)不是这五种,后端给 None:照同一条规则认,但自动匹配开关不管它
  (开关只管用户写的五种文字),输出的记录种类也是 None。
- features:特征清单,每条 {id, name, auto_match?}。auto_match 为 false 是这个特征的自动匹配关着,缺这个键或为
  true 都是开着。名字去掉首尾空白(BLANK 里的字)后比;空名字不参与。
- owner:kind 是 feature_definition 时,这段定义属于哪个特征(编号);别的种类为 None。
- history:名字历史,{旧名: [这个旧名现在指向的特征编号…]}。缺省为空。
- exits:这段文字上退出的各处,[[起, 止), …],位置按字数(Unicode 字符,即 Python 的 str 下标;前端按同一单位,
  不按 UTF-16)。缺省为空。
会话摘要的按特征分组(feature_checks.by_feature)给 read_annotations 的 name_history.by_name;别的调用方今天不给。

规则
----
- 主动引用(state = marked):body 里的每个 {atom: 字}。字和某个特征现在的名字一字不差,就是那个特征
  (link = current);现在没有特征叫这个名字时查名字历史,恰好指向特征清单里的一个特征就认成它
  (link = former),指向不止一个或查不到(含指向清单里没有的编号)就是没接上(link = unlinked,fids 为空)。
  现在的名字优先于旧名。自动匹配开关不管主动引用。
- 自动匹配(state = auto_matched):主动引用之外、退出之外的字里,从左往右,每处取能对上的最长名字(全部特征
  现在的名字都参与比长短),对上了就跳过这几个字。只认现在的名字,旧名不认、也不盖住别的名字。同名的几条当
  一个特征:其中有一条是 feature_definition 里定义的主人自己、或有一条自动匹配关着,这个名字就不算——但它照样
  盖住它里面的短名字(「持续放量」关着时,里面的「放量」也不认)。
- 主动引用是边界:名字不跨着它的边认(「持续{放量}」里不认「持续放量」),它里面套着的短名字也不另算——
  没接上的主动引用同样如此。
- 退出(state = exited):exits 先把重叠的区间并起来;碰到主动引用的,那个主动引用整处退出(特征照主动引用认);
  落在主动引用之外的那一截字自成一处退出,它当普通的字,不再往里认名字,也是边界(特征按现在的名字认,对不上
  为 unlinked)。退出的各处照样输出;算数的地方只数 marked、auto_matched。
- 同名的几个特征(两台机器各建了一条)一起列在 fids 里,按特征清单的次序。
- 输出按起点排序。
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Union

KINDS = ("feedback", "sample", "pattern_definition", "feature_definition", "box_note")
MARKED, AUTO_MATCHED, EXITED = "marked", "auto_matched", "exited"
CURRENT, FORMER, UNLINKED = "current", "former", "unlinked"
BLANK = " \t\n\r\f\v\u00a0\u3000\ufeff"     # 名字首尾去掉的字(前端 mentions.ts 的 BLANK 同一组)

Body = Union[str, Sequence[Union[str, Mapping]]]


@dataclass(frozen=True)
class Mention:
    """一处引用:[s, e) 是它在这段文字里的位置(按字数),text 是那几个字,fids 是它指的特征编号(没接上为空;同名的
    几个一起列),state 是 marked / auto_matched / exited,link 是 current / former / unlinked,kind 是记录种类。"""
    s: int
    e: int
    text: str
    fids: tuple
    state: str
    link: str
    kind: Optional[str]

    @property
    def counted(self) -> bool:
        """这一处算引用了 fids 里的特征:没退出、接上了特征。"""
        return self.state != EXITED and bool(self.fids)

    def as_dict(self) -> dict:
        """写成和共用例句表里一样的形状。"""
        return {"s": self.s, "e": self.e, "text": self.text, "fids": list(self.fids), "state": self.state,
                "link": self.link, "kind": self.kind}


def _split(body: Body) -> tuple:
    """body → (全文, 主动引用的 [起, 止) 列表)。"""
    if isinstance(body, str):
        return body, []
    text, marks = "", []
    for part in body:
        if isinstance(part, str):
            text += part
        else:
            word = part["atom"]
            marks.append((len(text), len(text) + len(word)))
            text += word
    return text, marks


def _merged(exits: Sequence, n: int) -> list:
    """退出的各处截到 [0, n) 里、重叠的并起来(只挨着的不并),按起点排。"""
    spans = sorted((max(0, int(a)), min(n, int(b))) for a, b in exits)
    out: list = []
    for a, b in spans:
        if a >= b:
            continue
        if out and a < out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def mentions(body: Body, kind: Optional[str], features: Sequence[Mapping], *, owner: Optional[str] = None,
             history: Optional[Mapping] = None, exits: Sequence = ()) -> list:
    """一段文字里的各处引用(规则与各参数见模块说明),按起点排。"""
    if kind is not None and kind not in KINDS:
        raise ValueError(f"记录种类只能是 {KINDS} 之一或 None,实为 {kind!r}")
    text, marks = _split(body)
    cuts = _merged(exits, len(text))
    by_name: dict = {}
    for f in features:
        name = (f.get("name") or "").strip(BLANK)
        if name:
            by_name.setdefault(name, []).append(f)
    names = sorted(by_name, key=len, reverse=True)
    known = {f["id"] for f in features}

    def current(word: str) -> tuple:
        return tuple(f["id"] for f in by_name.get(word, ()))

    def place(s, e, fids, state, link) -> Mention:
        return Mention(s, e, text[s:e], fids, state, link, kind)

    out = []
    for s, e in marks:
        word = text[s:e]
        fids, link = current(word), CURRENT
        if not fids:
            old = tuple(dict.fromkeys(fid for fid in (history or {}).get(word, ()) if fid in known))
            fids, link = (old, FORMER) if len(old) == 1 else ((), UNLINKED)
        out.append(place(s, e, fids, EXITED if any(a < e and s < b for a, b in cuts) else MARKED, link))

    def scan(s: int, e: int) -> None:
        i = s
        while i < e:
            hit = next((n for n in names if i + len(n) <= e and text.startswith(n, i)), None)
            if hit is None:
                i += 1
                continue
            same = by_name[hit]
            off = any(f["id"] == owner for f in same) or (
                kind is not None and any(f.get("auto_match", True) is False for f in same))
            if not off:
                out.append(place(i, i + len(hit), tuple(f["id"] for f in same), AUTO_MATCHED, CURRENT))
            i += len(hit)

    edges = [0, *(x for m in marks for x in m), len(text)]
    for s, e in zip(edges[::2], edges[1::2]):           # 主动引用之间的各段普通字
        at = s
        for a, b in cuts:
            a, b = max(a, s), min(b, e)
            if a >= b:
                continue
            scan(at, a)
            fids = current(text[a:b])
            out.append(place(a, b, fids, EXITED, CURRENT if fids else UNLINKED))
            at = b
        scan(at, e)
    return sorted(out, key=lambda m: m.s)


def renamed_back(text: str, atoms: Sequence, features: Sequence[Mapping],
                 history: Optional[Mapping] = None) -> list:
    """text 改名之前可能的样子,会话拿存下的引文(特征定义的出处、账本里读法所指的那一行)对现在的原话时用:差的地方
    都是改过名的引用就算对上,别的差异照旧报(规格 .scratch/feature-unification/spec.md 第 11 节 R19、agent 默认
    D21)。这不是认法,前端没有对应,也不进共用例句表。

    改名把主动引用里的字换成新名字(规格第 6 节),所以只看主动引用:atoms 是 text 里各处主动引用的 [起, 止)
    (store.text_marks / body_marks 的 atoms)。一处的字正是某个特征现在的名字(features 同 mentions,名字去掉首尾
    BLANK 后比),而名字历史 history({旧名: [特征编号…]},同 mentions)里这个特征以前还叫过别的名字,这一处就可以
    换回其中一个旧名。返回这几处各取现名或一个旧名的全部组合(不含一处都没换的 text 本身);没有这样的主动引用为 []。
    没标的字、没改过名的特征的引用不换;被删掉的特征叫过的名字不在名字历史里(store 模块说明「改名、合并与名字
    历史」),所以只差一个被并掉的名字的照旧对不上。"""
    current: dict = {}
    for f in features:
        name = (f.get("name") or "").strip(BLANK)
        if name:
            current.setdefault(name, []).append(f["id"])
    former: dict = {}
    for old, fids in (history or {}).items():
        for fid in fids:
            former.setdefault(fid, []).append(old)
    slots = []
    for s, e in sorted(atoms):
        word = text[s:e]
        olds = list(dict.fromkeys(o for fid in current.get(word, ()) for o in former.get(fid, ()) if o != word))
        if olds:
            slots.append((s, e, [word, *olds]))
    out = []
    for pick in itertools.product(*(words for _, _, words in slots)):
        if all(w == text[s:e] for w, (s, e, _) in zip(pick, slots)):
            continue
        parts, at = [], 0
        for w, (s, e, _) in zip(pick, slots):
            parts += [text[at:s], w]
            at = e
        out.append("".join(parts) + text[at:])
    return out
