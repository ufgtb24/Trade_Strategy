"""摆题、贴说明之前的事实核对(spec §3.3、§6.3):题和说明先写成稿,不上页面;独立的核对员照图逐句核稿里写给他看的
事实;核过、没报问题的那一份才上页面,报了问题的改了再核。

为什么要有它
------------
题里写给他看的事实(日期、段的起止、读数、app 现在怎么切、引的原话)和每个例子撑不撑得起它要说明的话,他照着做选择;
事实错了,他的选择就建在错的前提上而他看不出来(19 类错的 D 类)。会话自查用的是自己写题时的同一套错前提,查不出,
所以交给不带会话笔记的核对员(annotation-round skill 的 references/agents.md「事实核对」)。光有规矩会被跳过,所以闸
接在写的那一处:摆题(questions.place)、贴说明(remarks.write)没有对得上这一份的核对结果就拒,核对报了问题的拒。
它证明不了结果是不是核对员写的、核对员有没有漏报,只保证这一步没被跳过、核完没被悄悄改。

这道闸管「交给他的事实对不对」,是「判成什么」那一种检查(spec §5.7):改它拦什么要问用户;没有放行开关。
核对员报的会话不同意,不写反驳放行:认为是核对员错了,照 SKILL 红线 10 把那一处挪出这一轮(记毛病),其余照常走。

哪些要核、哪些不核
------------------
- 要核(questions.FACTCHECKED、remarks.FACTCHECKED):会话写的题——该不该买的题(buy)与各种选择题(questions.CHOICE_TYPES);
  会话写的说明——「读成 X」说明(read_as)与其余说明(remark)。
- 不核(写的人不是会话,或里面的事实由脚本算出、照脚本):逐天题(day,材料由 skill_days 照标注备齐)、起草题(draft,出处原话
  写之前由 draft.py 的规则二逐字核)、挪出去的旁注(deferred,固定的一格)。

稿
--
一份稿是一个 JSON 文件 {schema, kind, pattern, content}:kind 是 question / remark;content 是要写的那一份——题是
questions.place 收的那个字典(不含编号、摆题时刻、机器名),说明是 remarks.write 收的 draft。稿只是交给核对员看的那一份,
放哪由会话定(skill 写放在轮次目录 `<pattern>/factcheck/` 里,和核对结果一起留作这一轮的记录)。
指纹(stamp)= {kind, pattern, content 去掉 rank、round} 按键排序的 JSON 的 sha1 前 10 位:题排在第几(rank)、哪一轮摆的
(round)不是事实,改了不用重核;别的字改一个,指纹就变,之前的核对不再算数。

核对结果
--------
核对员写的 Markdown,放在轮次目录 `<pattern>/factcheck/` 里(完整记录要落盘:重放要读;放别处闸拒)。
每份稿一节,节首一行 `<!-- @factcheck <指纹> -->`(show 打印的那一行,原样抄)。节里每处一行,顶格以六种之一起头:
`- 错：`、`- 撑不住：`、`- 口径没写清：`、`- 核不了：`、`- 要猜的：`、`- 核过、对的：`(冒号全角半角都认),补充说明另起缩进行。
「要猜的」是写给他看的字哪里会让他读错(核对员核事实之前先当用户读一遍):措辞不拦题,改不改由会话定。
闸(gate)对一份要写的东西:
- 没给核对结果 → 拒(还没核);
- 给的结果里没有一节的指纹对得上 → 拒(核的不是现在这一份:改过之后要重核);
- 对得上的节里有前三种 → 拒,逐处列出(核对报了问题,改了再核;几份结果里同一份稿有一节报了问题就拒,不挑说对的那一节);
  这个目录里没交上来的结果,对得上这一份的节里有前三种的同样拒(不能只交说对的那份);它们写走了样的不管(重派的路);
- 对得上的节一行认得出的结论都没有、或有顶格的列表行认不出 → 拒(核对员写走了样,重派);
- 其余放行(「核不了」「要猜的」「核过、对的」不拦)。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

import yaml

SCHEMA = 1
KINDS = ("question", "remark")
DIR_NAME = "factcheck"
FINDINGS = ("错", "撑不住", "口径没写清", "核不了", "要猜的", "核过、对的")
BLOCKING = ("错", "撑不住", "口径没写清")
_UNSTAMPED = ("rank", "round")      # 不是事实:排第几、哪一轮摆的,改了不用重核
_MARK = re.compile(r"^<!--\s*@factcheck\s+([0-9a-f]{10})\s*-->$")
_FINDING = re.compile(r"^[-*]\s*(" + "|".join(FINDINGS) + r")\s*[：:]\s*(.*)$")
_LIST = re.compile(r"^[-*]\s")


class Refused(Exception):
    """稿写不成、读不出:reasons 是每一条原因。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass(frozen=True)
class Hold:
    """一份稿:kind 是 question / remark,content 是要写的那一份,stamp 是它的指纹。"""
    kind: str
    pattern: str
    content: dict
    stamp: str


@dataclass
class Section:
    """核对结果里的一节:stamp 是节首的指纹;findings 是认得出的结论 [(种类, 行号, 那一行)];unknown 是顶格却认不出的
    列表行的行号。"""
    stamp: str
    file: str
    line: int
    findings: list = field(default_factory=list)
    unknown: list = field(default_factory=list)


def folder(rounds_dir: Path, pattern: str) -> Path:
    """一个 pattern 的核对结果(与稿)放的目录。"""
    return Path(rounds_dir) / pattern / DIR_NAME


def stamp(kind: str, pattern: str, content: Mapping) -> str:
    """一份要写的东西的指纹(模块说明「稿」)。"""
    body = {k: v for k, v in content.items() if k not in _UNSTAMPED}
    raw = json.dumps({"kind": kind, "pattern": pattern, "content": body}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def mark(s: str) -> str:
    """节首那一行。"""
    return f"<!-- @factcheck {s} -->"


# ---------------------------------------------------------------- 稿

# check: verdict
def write_hold(path: Path, kind: str, pattern: str, content: Mapping) -> Hold:
    """把要写的那一份存成稿(已有同名的稿就换掉:改过的稿指纹跟着变)。返回稿。"""
    if kind not in KINDS:
        raise Refused([f"稿的种类只认 {' / '.join(KINDS)}:{kind!r}"])
    body = json.loads(json.dumps(dict(content), ensure_ascii=False))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": SCHEMA, "kind": kind, "pattern": pattern, "content": body},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return Hold(kind, pattern, body, stamp(kind, pattern, body))


# check: verdict
def read_hold(path: Path) -> Hold:
    """读一份稿;不存在、读不出、字段不对 → Refused。"""
    path = Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Refused([f"稿不存在:{path}"]) from None
    except (OSError, ValueError) as e:
        raise Refused([f"稿读不出:{path}({type(e).__name__})"]) from None
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or doc.get("kind") not in KINDS \
            or not isinstance(doc.get("pattern"), str) or not isinstance(doc.get("content"), dict):
        raise Refused([f"不是一份稿:{path}"])
    return Hold(doc["kind"], doc["pattern"], doc["content"], stamp(doc["kind"], doc["pattern"], doc["content"]))


def show(hold: Hold, name: str) -> str:
    """给核对员看的一份稿:节标题、节首那一行、要写的那一份(YAML)。核对员把前两行原样抄进结果。"""
    what = "题" if hold.kind == "question" else "说明"
    content = dict(hold.content)
    if "items" in content:                 # was 是脚本从标注抄的底样,不上页面
        from path2_web.annotation.question_refs import filled      # 推迟导入:questions 引到这里
        content |= {k: filled(content, key=k) for k in ("app", "text") if k in content}     # 照他看到的样子给:记号换成股票名
        content["items"] = [{k: v for k, v in x.items() if k != "was"} for x in content["items"]]
    if "items" in content or "words" in content:      # 页面照两边写「前后说法不一致」「该买的和不该买的，app 分不开」
        what += "；role 是哪一边：asked 要他判的，compare 拿来比的（他标的相反），against 他另一处对不上的说法。放错边也算错"
    body = yaml.safe_dump(content, allow_unicode=True, sort_keys=False, width=1000).rstrip()
    return "\n".join([f"## {name}", mark(hold.stamp), "", f"（一份{what}，pattern {hold.pattern}）", "```yaml", body, "```", ""])


# ---------------------------------------------------------------- 核对结果

def parse(text: str, name: str = "") -> list[Section]:
    """一份核对结果解析成各节(格式见模块说明);节首标记之前的字不属于任何一节。"""
    out: list[Section] = []
    cur: Optional[Section] = None
    for ln, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        m = _MARK.match(line)
        if m:
            cur = Section(m.group(1), name, ln)
            out.append(cur)
            continue
        if cur is None or raw.startswith((" ", "\t")):
            continue
        f = _FINDING.match(line)
        if f:
            cur.findings.append((f.group(1), ln, line))
        elif _LIST.match(line):
            cur.unknown.append(ln)
    return out


def gate(kind: str, pattern: str, content: Mapping, results: Optional[Sequence], *, where: Path) -> list[str]:
    """这一份能不能写:能为 [];不能,每条原因一句(判法见模块说明「核对结果」)。results 是核对结果文件;where 是它们该
    在的目录(folder 的结果)。"""
    s = stamp(kind, pattern, content)
    if not results:
        return [f"还没有事实核对结果:先把它写成稿、派核对员核,核过再写(这一份的指纹 {s})"]
    out, mine = [], []
    where = Path(where).resolve()
    for r in results:
        p = Path(r)
        if p.resolve().parent != where:
            out.append(f"核对结果 {p} 不在 {where} 里:完整记录要落盘,核对结果放那里")
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except OSError as e:
            out.append(f"核对结果读不出:{p}({type(e).__name__})")
            continue
        mine += [x for x in parse(text, p.name) if x.stamp == s]
    if out:
        return out
    if not mine:
        return [f"核对结果里没有这一份(指纹 {s}):核的不是现在这一份,改过之后要重核"]
    given = {Path(r).resolve() for r in results}
    for other in sorted(where.glob("*.md")):          # 没交的那几份里对这一份报了问题的同样拦:不能只交说对的那份
        if other.resolve() in given:
            continue
        try:
            text = other.read_text(encoding="utf-8")
        except OSError:
            continue
        for x in parse(text, other.name):
            if x.stamp == s:
                out += [f"另一份核对结果 {x.file} 第 {ln} 行对这一份报了问题「{line}」:照它改了再核,不能只交说对的那份"
                        for kind_, ln, line in x.findings if kind_ in BLOCKING]
    for x in mine:
        at = f"{x.file} 第 {x.line} 行那一节"
        if not x.findings:
            out.append(f"{at}一行认得出的结论都没有:核对员写走了样,重派")
        if x.unknown:
            out.append(f"{at}有认不出的行(第 {'、'.join(map(str, x.unknown))} 行):核对员写走了样,重派")
        out += [f"{at}报了问题(第 {ln} 行)「{line}」:照它改了再核" for kind_, ln, line in x.findings
                if kind_ in BLOCKING]
    return out
