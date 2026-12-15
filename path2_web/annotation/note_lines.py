"""记录 note 的行:一条反馈或样本的原话按行编号,账本里的读法、摘要里的行号、特征条目的指纹共用这一套。

note 的行
---------
note 按换行拆开,第 K 行就是第 K 段(从 1 起;只有空白的行也占一个号,但不算一行话)。不认用户自己写的「1.」
「2.」:有的 note 没写编号。行号与一行一行的写法(lines)的下标一致:旧 note 只在已有的换行处拆。
- note_lines:有字的各行 [(行号, 字)];
- old_note_lines:旧写法(不带 lines)里有字的行不止一行时的各行(摘要逐行标出行号的就是它们),否则为 [];
- line_problem:记录有没有有字的第 K 行(记读法、记条件的 lines 前核);
- line_mark:一行字的短指纹(去掉首尾空白后的 sha1 前 6 位)。账本里的读法连同它记下,那一行的字后来改了,指纹对不上,
  看得出这条读法指的已不是原来那句;特征条目的指纹(retranslate.item_mark)也用它。账本里已存的指纹按这个算法算出,
  算法不能改,改了旧指纹全部对不上。
"""
from __future__ import annotations

import hashlib
from typing import Mapping, Optional


def note_lines(note: Optional[str]) -> list[tuple[int, str]]:
    """note 里有字的各行:[(行号, 这一行的字)],行号从 1 起、按换行数(只有空白的行占号、不列出)。没写 note 为 []。"""
    return [(k, line) for k, line in enumerate((note or "").split("\n"), 1) if line.strip()]


def old_note_lines(record: Mapping) -> list[tuple[int, str]]:
    """旧写法(不带 lines)的 note 里有字的行不止一行时就是它们(同 note_lines),否则为 []。"""
    rows = note_lines(record.get("note"))
    return rows if "lines" not in record and len(rows) > 1 else []


# check: verdict
def line_problem(rid: str, note: Optional[str], k: int) -> Optional[str]:
    """记录 rid 的 note 有没有有字的第 k 行:有返回 None,没有返回一句说明(列出有字的是哪几行)。"""
    have = [x for x, _ in note_lines(note)]
    if k in have:
        return None
    return f"{rid} 的 note 没有第 {k} 行(有字的行是第 {'、'.join(map(str, have)) or '没有'} 行;按换行数,只有一行的是 1)"


def line_mark(text: str) -> str:
    """一行字的短指纹:去掉首尾空白后的 sha1 前 6 位(见模块说明「note 的行」)。"""
    return hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:6]
