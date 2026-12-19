"""发给用户的字查内部词:annotation-round 写给他看的题面、「读成 X」说明、交还那几句、下一轮开头的说明,发之前过一遍。

为什么查
--------
他只懂业务,不懂工具内部。记录编号、脚本名、字段名、skill 内部的步骤号漏到他面前,他要么读不懂,要么被拉去追问
机制(spec §4.3「发给他的文字先查内部词」,防 §6.1 表的 N 类:12-11 那份报告里一节就叫「定格后的核对(两份规格的
验证契约)」)。查到的不发,改写成他的话(股票 + 日期、他的原话、特征现在的名字)再发。

这是管「给他看的东西长什么样」的检查(spec §5.7 的分类):拦错了(把正当的词当成内部词)可以放宽,放宽之后要证明
过去拦下的真内部词照样拦下。

算内部词的(spec D29;按种类报)
------------------------------
- 记录编号:反馈 `f-<机器名>-<n>`、样本 `s-…`、特征 `w-…`、切法记录 `c-…`、框 `b-…`、回答记录 `r-…`、
  「读成 X」说明 `x-…`,带不带「/<行号>」都算;待办 `t-<n>`;标注批次 `<机器名>-<时刻>-<序号>`;工具的毛病与开头说明
  `<机器名>-<时刻>`(path2_web/annotation/tool_bugs.py、tool_fixes.py);
- 脚本名、文件名:以 .py / .yaml / .yml / .json / .jsonl / .md / .ts / .vue / .txt / .csv / .pkl / .sh 结尾的词;
  命令:`uv run`、`python`、`--参数`;
- 内部字段名:带下划线的标识符(by_session、option_text)、点连起来的标识符(plateau.no_dump,node 上的 where)、
  驼峰写法(isOwnFeedback);
- 步骤号:四步之外的步数(「第 5 步」「step 7」;「第 2 步，共 4 步」「step 2/4」是记录里的四步编号,放过)、步里的
  第几条(「第 4 步第 4 条」)、文档的节号(「§4.4」「第 3 节」)、红线编号(「红线 10」)。

不算的
------
- 题号 `q-<机器名>-<n>`:页面的题头上写着,他和会话用它指同一道题;
- 词表里的词:path2/GLOSSARY.md、path2_web/GLOSSARY.md 的词头(` / ` 与顿号分开的每个说法都算;_Avoid_ 行里的不算),
  如 off_pattern、pos_sample、bo_only、in_hit;
- 这个 pattern 的 app 的 node 名(如 new_plat):他在页面上看得到,也在原话里用;
- pattern 名(如 new_step):他自己起的名字;
- 普通英文词、股票代码、日期、数字:不带下划线、点、驼峰的词一律不管(页面上的 matched、unjudged 等照说)。

公开的东西
----------
- find(text, allowed=frozenset()) → [Hit(word, kind)]:text 里的内部词,按出现先后、同一个词只报一次;
  allowed 是额外放过的词(node 名等),词表里的词总是放过;
- glossary_words(仓库根) → frozenset:两份词表的全部词头说法;
- describe(hits) → 一句给会话看的「查到内部词：…」;
- without_records(text) → 去掉记录编号(题号留着)的 text(原本写给会话看的句子要显示在页面上时用;只去编号,别的内部词照留);
- node_names(pattern) → 这个 pattern 的 app 的 node 名(还没有 app 为空);
- allowed(pattern) → pattern 名加 node 名(给 find 的 allowed)。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional

from path2_web.config import MACHINE_PATTERN, repo_path

GLOSSARIES = ("path2/GLOSSARY.md", "path2_web/GLOSSARY.md")

# 种类(报给会话看,中文)
RECORD = "记录编号"
FILE = "脚本名或文件名"
COMMAND = "命令"
FIELD = "内部字段名"
STEP = "步骤号"

_RECORD_KINDS = {"f": "反馈编号", "s": "样本编号", "w": "特征编号", "c": "切法记录编号", "b": "框编号",
                 "r": "回答记录编号", "x": "说明编号"}
_M = MACHINE_PATTERN
_A = re.ASCII
_BUG = "毛病或说明编号"
_RECORD_PATTERNS: tuple = (
    # (正则, 种类;种类为 None 时按记录前缀定,见 _RECORD_KINDS)
    (re.compile(rf"(?<![\w-]){_M}-\d{{8}}T\d{{6}}(?:\.\d{{3}})?Z-\d+(?:#\d+)?", _A), "标注批次编号"),
    (re.compile(rf"(?<![\w-]){_M}-\d{{8}}T\d{{6}}\.\d{{3}}Z(?![\w-])", _A), _BUG),
    (re.compile(rf"(?<![\w-])[fswcbrx]-{_M}-\d+(?:/\d+)?(?![\w-])", _A), None),
    (re.compile(r"(?<![\w-])t-\d+(?![\w-])", _A), "待办编号"),
)
_PATTERNS: tuple = (
    *_RECORD_PATTERNS,
    (re.compile(r"(?<![\w.-])[\w.\-/]*\w\.(?:py|ya?ml|jsonl?|md|ts|vue|txt|csv|pkl|sh)(?![\w])", _A), FILE),
    (re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*", _A), COMMAND),
    (re.compile(r"\buv run\b|\bpython3?\b", _A), COMMAND),
    (re.compile(r"§\s*\d+(?:\.\d+)*"), STEP),
    (re.compile(r"第\s*\d+\s*步\s*第\s*\d+\s*[条项]"), STEP),
    (re.compile(r"第\s*\d+\s*节"), STEP),
    (re.compile(r"红线\s*\d+"), STEP),
)
_STEP_ZH_RE = re.compile(r"第\s*(\d+)\s*步")
_STEP_EN_RE = re.compile(r"(?<![A-Za-z])step\s*(\d+)(?!\s*/\s*4)(?![\d])", re.IGNORECASE)
_IDENT_RE = re.compile(r"(?<![\w.-])[A-Za-z][A-Za-z0-9]*(?:[._][A-Za-z0-9]+)+(?![\w-])|(?<![\w.-])[a-z]+[A-Z]\w*", _A)
_HEAD_RE = re.compile(r"^\*\*(.+?)\*\*\s*[：:]")
STEPS = 4                       # 记录里的四步编号(SKILL.md「一轮四步」):第 1～4 步放过


@dataclass(frozen=True)
class Hit:
    """一个内部词:word 原样,kind 是种类(记录编号细分到反馈编号、特征编号等)。"""
    word: str
    kind: str


# check: form
def find(text: str, allowed: Iterable[str] = frozenset(), *, root: Optional[Path] = None) -> list[Hit]:
    """text 里的内部词(模块说明「算内部词的」),按出现先后、同一个词只报一次;词表里的词与 allowed 放过。"""
    ok = glossary_words(Path(root) if root is not None else repo_path(".")) | set(allowed)
    found: list[tuple[int, Hit]] = []
    taken: list[tuple[int, int]] = []

    def add(m: re.Match, kind: str) -> None:
        s, e = m.span()
        if any(s < te and ts < e for ts, te in taken):
            return
        taken.append((s, e))
        found.append((s, Hit(m.group(0), kind)))

    for rx, kind in _PATTERNS:
        for m in rx.finditer(text):
            add(m, kind or _RECORD_KINDS[m.group(0)[0]])
    for m in _STEP_ZH_RE.finditer(text):
        if not 1 <= int(m.group(1)) <= STEPS:
            add(m, STEP)
    for m in _STEP_EN_RE.finditer(text):
        if not 1 <= int(m.group(1)) <= STEPS:
            add(m, STEP)
    for m in _IDENT_RE.finditer(text):
        word = m.group(0)
        if word in ok or _decimal(word) or _abbrev(word):
            continue
        add(m, FIELD)
    out, seen = [], set()
    for _, h in sorted(found, key=lambda x: x[0]):
        if h.word not in seen:
            seen.add(h.word)
            out.append(h)
    return out


def describe(hits: list[Hit]) -> str:
    """给会话看的一句:查到哪些内部词、各是什么,怎么办。"""
    words = "、".join(f"「{h.word}」（{h.kind}）" for h in hits)
    return (f"查到内部词：{words}。他看不懂这些，改写成他的话再发：用「股票 + 日期」、他的原话、特征现在的名字指代，"
            "词表里的词与 node 名可以照用")


def without_records(text: str) -> str:
    """去掉 text 里的记录编号:毛病编号换成「另一条」(「先前记在 <编号>；」去掉就不成句),其余编号连同两边的空格直接
    去掉。"""
    for rx, kind in _RECORD_PATTERNS:
        text = re.sub(rf"[ \t]*(?:{rx.pattern})[ \t]*", "另一条" if kind == _BUG else "", text, flags=rx.flags)
    return text.strip()


@lru_cache(maxsize=4)
def glossary_words(root: Path) -> frozenset:
    """两份词表的全部词头说法(` / ` 与顿号分开的每一个;_Avoid_ 行不算)。词表文件不在就是空集。"""
    out: set = set()
    for rel in GLOSSARIES:
        path = Path(root) / rel
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            m = _HEAD_RE.match(line)
            if m is None:
                continue
            for part in re.split(r"\s+/\s+|、", m.group(1)):
                word = part.strip().strip("`").strip()
                if word:
                    out.add(word)
    return frozenset(out)


def node_names(pattern: str, apps_pkg: str = "path2_apps") -> tuple:
    """这个 pattern 的 app 的 node 名;还没有 app、或分不清是哪个 app 时为空(只放过词表里的词)。"""
    from path2_web.annotation.revision import _find_mapping
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import node_ids
    try:
        found = _find_mapping(pattern, PatternRegistry(apps_pkg))
    except ValueError:
        return ()
    return node_ids(found[1]) if found is not None else ()


def allowed(pattern: str, apps_pkg: str = "path2_apps") -> tuple:
    """查这个 pattern 的字时额外放过的词:pattern 名(他起的)与它的 app 的 node 名。"""
    return (pattern, *node_names(pattern, apps_pkg))


def _decimal(word: str) -> bool:
    """小数、版本号这类(1.5、v2.0)不是字段名。"""
    return bool(re.fullmatch(r"v?\d+(?:\.\d+)+", word))


def _abbrev(word: str) -> bool:
    """e.g、i.e 这类每段只有一个字母的缩写不是字段名。"""
    return "." in word and "_" not in word and all(len(p) <= 1 for p in word.split("."))
