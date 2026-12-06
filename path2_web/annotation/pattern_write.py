"""会话代写 pattern 定义:新定义的纯文字换进去时,原样带上没动到的标记(主动引用、行里的退出)。annotation-round 的
scripts/write_definition.py 是它的命令行外壳。

为什么要有它
------------
pattern 定义带引用时存成两份:纯文字 definition 和带标记的各行 definition_lines(store 模块说明「退出、自动匹配开关、
pattern 定义里的引用」),两份对不上整批拒收。会话代写只给出新的纯文字:只换 definition、留着旧的 definition_lines
会被存储拒收;把 definition_lines 整个丢掉,又会悄悄丢掉用户标过的引用和退出(丢掉一处退出,那几个字又被自动匹配
认回去,而用户看改前改后全文时看不出来)。规格见 .scratch/feature-unification/spec.md 第 11 节 R18、agent 默认 D23。

怎么带
------
旧定义里每处标记(主动引用 {atom}、行里的退出 {exit, prior?})按位置对到新文字上:
- 先按行对齐(difflib 对行的序列,重复的行按次序配,不按字查表):一字未改的行原样搬过去,标记跟着走;
- 改了的那几行(连同增删的行)再按字对齐:一处标记的字整个落在没改的那一段里,照新位置带过去;落在改了的字上的
  (改了其中一个字、在它中间插了字、整句删掉),不带——它在会话改掉的那句话里,改后的字照认引用的规则现认。
标记一处都不剩时不带 definition_lines(存储拒收「一处标记都没有的带引用行」)。新文字里有回车符时带不了标记(行里的
字串不收 \\r),全部列为丢掉的。只搬标记,不认名字、不判哪一处算哪个特征:带过去的还是原来那几个字、原来的种类。

比两版定义只比纯文字(definition):标记的增删不是定义的字改了(changes.py 另报 pattern 定义里引用的增删)。

纯计算:pattern 的值由调用方读好传进来。
"""
from __future__ import annotations

import bisect
import difflib
from dataclasses import dataclass
from typing import Mapping

from path2_web.annotation.store import definition_lines, lines_note


@dataclass(frozen=True, eq=False)
class Mark:
    """旧定义里的一处标记:line 是第几行(从 1 起),at 是它在那一行里的起点(按字数),text 是那几个字,element 是存储里
    的那个元素({atom} 或 {exit, prior?})。按对象认(两处同样的字是两处)。"""
    line: int
    at: int
    text: str
    element: dict

    @property
    def kind(self) -> str:
        """主动引用 atom,退出 exit。"""
        return "atom" if "atom" in self.element else "exit"


@dataclass(frozen=True)
class Rewrite:
    """换上新定义的结果:value 是要写的 pattern 的值;kept 是带过去的标记,dropped 是没带的(都按旧定义里的位置)。"""
    value: dict
    kept: tuple
    dropped: tuple


def _marks(lines: list) -> list:
    """各行里的标记(Mark),按行、按位置。"""
    out = []
    for i, line in enumerate(lines, 1):
        at = 0
        for e in line["body"]:
            if isinstance(e, str):
                at += len(e)
                continue
            word = e.get("atom", e.get("exit"))
            out.append(Mark(i, at, word, dict(e)))
            at += len(word)
    return out


def _starts(texts: list) -> list:
    """几行字用换行连起来之后,每一行的起点。"""
    out, at = [], 0
    for t in texts:
        out.append(at)
        at += len(t) + 1
    return out


def _carry(old_texts: list, new_texts: list, marks: list) -> dict:
    """标记对到新文字上:{Mark: (新的第几行(从 0 起), 起点)};没对上的不在内(见模块说明「怎么带」)。"""
    by_line: dict = {}
    for mk in marks:
        by_line.setdefault(mk.line - 1, []).append(mk)
    out = {}
    lines = difflib.SequenceMatcher(None, old_texts, new_texts, autojunk=False)
    for tag, i1, i2, j1, j2 in lines.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                for mk in by_line.get(i1 + k, ()):
                    out[mk] = (j1 + k, mk.at)
            continue
        if i1 == i2 or j1 == j2:
            continue
        old_starts, new_starts = _starts(old_texts[i1:i2]), _starts(new_texts[j1:j2])
        chars = difflib.SequenceMatcher(None, "\n".join(old_texts[i1:i2]), "\n".join(new_texts[j1:j2]), autojunk=False)
        blocks = chars.get_matching_blocks()
        for k in range(i2 - i1):
            for mk in by_line.get(i1 + k, ()):
                s = old_starts[k] + mk.at
                hit = next((b + s - a for a, b, size in blocks if a <= s and s + len(mk.text) <= a + size), None)
                if hit is None:
                    continue
                j = bisect.bisect_right(new_starts, hit) - 1
                out[mk] = (j1 + j, hit - new_starts[j])
    return out


def _lines(new_texts: list, placed: dict) -> list:
    """新文字的各行 [{body}],带过去的标记按新位置放进去。"""
    per: dict = {}
    for mk, (j, at) in placed.items():
        per.setdefault(j, []).append((at, mk))
    out = []
    for j, text in enumerate(new_texts):
        body, at = [], 0
        for s, mk in sorted(per.get(j, ()), key=lambda x: x[0]):
            if s > at:
                body.append(text[at:s])
            body.append(dict(mk.element))
            at = s + len(mk.text)
        if at < len(text):
            body.append(text[at:])
        out.append({"body": body})
    return out


def rewrite(value: Mapping, text: str) -> Rewrite:
    """pattern 的值换上新定义的纯文字 text,没动到的标记原样带上(见模块说明)。value 是 pattern 现在的值(别的键原样
    留着)。"""
    marks = _marks(definition_lines(value)) if "definition_lines" in value else []
    rest = {k: v for k, v in value.items() if k != "definition_lines"}
    if not marks:
        return Rewrite({**rest, "definition": text}, (), ())
    old_texts = value["definition"].split("\n")
    new_texts = text.split("\n")
    placed = {} if "\r" in text else _carry(old_texts, new_texts, marks)
    kept = tuple(mk for mk in marks if mk in placed)
    dropped = tuple(mk for mk in marks if mk not in placed)
    if not kept:
        return Rewrite({**rest, "definition": text}, (), dropped)
    lines = _lines(new_texts, placed)
    assert lines_note(lines) == text, "带过去的标记和新文字对不上"
    return Rewrite({**rest, "definition": text, "definition_lines": lines}, kept, dropped)


def mark_lines(marks) -> list[str]:
    """几处标记写成给人看的几行:「第 L 行「字」(主动引用 / 退出)」。"""
    return [f"第 {mk.line} 行「{mk.text}」（{'主动引用' if mk.kind == 'atom' else '退出'}）" for mk in marks]
