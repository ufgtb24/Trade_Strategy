"""逐字找原话:在 Claude Code 的对话记录(.jsonl)里找用户的一段原话,或工具输出里的一段报错,报出找到的位置。

防什么:会话或代理把自己的转述、凭空想出的话当成用户说的记下来。毛病记录的凭据关(tool_bugs)用它;别处要按同一
尺度核原话时也调 check_quote,或先把两边都过一遍 squeeze 再比。

算哪些字(scope)
- WORDS(原话):用户自己打的字——
  - type=user、origin.kind=human 的消息里的文字(含斜杠命令带的参数);
  - 会话正忙时他打的字:排队消息(type=attachment、attachment.type=queued_command、origin.kind=human、不是 isMeta),
    这种话之后不再另记一条消息;
  - 选择题(AskUserQuestion)作答里他自己打的字:答案不是任何一个选项标签(多选时也不是几个标签用「, 」连起来)
    的那种,以及作答附的 notes。
  不算:skill 展开、system-reminder 这类注入(isMeta)、队友消息、任务通知、上下文压缩后的摘要(它会复述他的话,
  但那是会话写的)、会话自己的话、工具输出,以及选择题里他点选的选项标签(标签是会话写的字)。
- ERROR(报错):工具输出(tool_result)里的文字。

怎么比:两边都去掉全部空白字符(空格、换行、制表)后,引文是某一段文字的连续子串才算找到。标点、全半角、大小写
都不放宽——改一个字、换一个标点都算找不到,转述走样同样找不到。去掉空白后不到 MIN_CHARS 个字、又不等于某一段
整段的引文不认:那么短的字到处都有,指不出他在哪说的。

只在写入当时核:cc 会定期清理旧的对话记录,找到的位置随记录一起存下,读记录时不重核。对话记录里解析不了的行
(会话还开着时最后一行可能写了一半)跳过。
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Iterator

WORDS = "words"
ERROR = "error"
SCOPES = (WORDS, ERROR)
MIN_CHARS = 4

_SPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class Location:
    """找到的一处:对话记录文件、会话编号、第几行(从 1 数)、那一条的 uuid 与时刻,以及是那一条里的哪部分字
    (part:message = 他发的消息、queued = 会话正忙时他打的排队消息、answer = 选择题里他打的字、
    tool_output = 工具输出)。"""
    transcript: str
    session: str | None
    line: int
    uuid: str | None
    timestamp: str | None
    part: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class QuoteCheck:
    """一段引文的核对结果:problem 为 None 即找到了,locations 是全部找到的地方(按对话记录、行号排)。"""
    quote: str
    scope: str
    locations: tuple[Location, ...]
    problem: str | None

    @property
    def found(self) -> bool:
        return self.problem is None


def squeeze(text: str) -> str:
    """去掉全部空白字符;比较两段字是否逐字一样之前,两边都先过它。"""
    return _SPACE.sub("", text)


def texts(transcript: Path, scope: str = WORDS) -> Iterator[tuple[Location, str]]:
    """对话记录里属于 scope 的每一段文字,连同位置。文件读不到 → OSError。"""
    if scope not in SCOPES:
        raise ValueError(f"scope 只能是 {SCOPES} 之一:{scope!r}")
    path = Path(transcript).resolve()
    with path.open(encoding="utf-8") as fh:
        for no, raw in enumerate(fh, 1):
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            for part, text in _entry_texts(entry, scope):
                if text:
                    yield Location(str(path), entry.get("sessionId"), no, entry.get("uuid"),
                                   entry.get("timestamp"), part), text


def check_quote(transcripts: Iterable[Path], quote: str, scope: str = WORDS) -> QuoteCheck:
    """在几份对话记录里逐字找 quote(尺度见模块说明)。找不到、太短、对话记录读不到都写在 problem 里。"""
    q = squeeze(quote)
    files = list(transcripts)
    if not q:
        return QuoteCheck(quote, scope, (), "引文是空的")
    if not files:
        return QuoteCheck(quote, scope, (), "没给对话记录")
    found, too_short = [], False
    for f in files:
        try:
            for loc, text in texts(f, scope):
                t = squeeze(text)
                if q not in t:
                    continue
                if len(q) >= MIN_CHARS or q == t:
                    found.append(loc)
                else:
                    too_short = True
        except OSError as e:
            return QuoteCheck(quote, scope, (), f"对话记录读不到:{f}({type(e).__name__})")
    if found:
        return QuoteCheck(quote, scope, tuple(found), None)
    what = "他的原话" if scope == WORDS else "工具输出"
    if too_short:
        return QuoteCheck(quote, scope, (), f"引文太短(去掉空白不到 {MIN_CHARS} 个字),又不是一整段{what},"
                                            "指不出在哪说的;多引几个字")
    return QuoteCheck(quote, scope, (), f"在对话记录的{what}里逐字找不到这段引文")


def _entry_texts(entry: dict, scope: str) -> Iterator[tuple[str, str]]:
    """一条记录里属于 scope 的文字:(哪部分, 文字)。"""
    if entry.get("type") == "attachment":
        a = entry.get("attachment")
        if (scope == WORDS and isinstance(a, dict) and a.get("type") == "queued_command" and not a.get("isMeta")
                and (a.get("origin") or {}).get("kind") == "human" and isinstance(a.get("prompt"), str)):
            yield "queued", a["prompt"]
        return
    if entry.get("type") != "user":
        return
    content = (entry.get("message") or {}).get("content")
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
    if scope == ERROR:
        for b in blocks:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                yield "tool_output", _result_text(b.get("content"))
        return
    if entry.get("isMeta"):
        return
    if (entry.get("origin") or {}).get("kind") == "human":
        for b in blocks:
            if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str):
                yield "message", b["text"]
    yield from (("answer", t) for t in _typed_answers(entry.get("toolUseResult")))


def _typed_answers(result) -> Iterator[str]:
    """选择题作答里他自己打的字:不是选项标签(或几个标签连起来)的答案,和作答附的 notes。"""
    if not isinstance(result, dict) or not isinstance(result.get("answers"), dict):
        return
    labels = {}
    for q in result.get("questions") or []:
        if isinstance(q, dict):
            labels[q.get("question")] = {o.get("label") for o in q.get("options") or [] if isinstance(o, dict)}
    for question, answer in result["answers"].items():
        if not isinstance(answer, str):
            continue
        known = labels.get(question, set())
        if answer in known or all(part in known for part in answer.split(", ")):
            continue
        yield answer
    for note in (result.get("annotations") or {}).values():
        if isinstance(note, dict) and isinstance(note.get("notes"), str):
            yield note["notes"]


def _result_text(content) -> str:
    """tool_result 的内容(字符串,或若干 {type: text} 块)拼成一段字。"""
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")
