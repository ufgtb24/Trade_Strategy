"""逐字找原话(path2_web/annotation/verbatim.py):找得到 / 找不到 / 转述走样,以及哪些字不算他的原话。

夹具是真对话记录的节选(tests/path2_web/fixtures/):
- transcript_excerpt.jsonl:一次标注会话里挑出的 11 行,逐行原样——
  1 skill 注入的 system-reminder(isMeta);2～5 他发的消息「现在需要我干啥」「我说的「新一轮」中的「轮」……」「加」
  「「还没评的日子」是啥意思？前面并没有说明」;6 会话回他的话(复述了「还没评的日子」);7 上下文压缩后的摘要(逐字
  复述了他好几句话,其中「给我介绍一下流程……」的原消息不在节选里);8 队友发来的消息;9 一次报错的工具输出;
  10 一道选择题的作答(他点的都是选项标签);11「[Request interrupted by user]」。
  第 8、10 行里提到的一个临时研究目录的路径换成了「docs/[略]」(那个目录用完会删),其余原样。
- transcript_excerpt_other.jsonl:另两次会话里各一行——
  1 一道选择题的作答,其中一题他没点选项、自己打了字(原行里随作答附的截图 base64 已删去,其余原样);
  2 会话正忙时他打的一句话(排队消息,之后没有另记成消息)。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from path2_web.annotation import verbatim as V

FIX = Path(__file__).parent / "fixtures"
MAIN = FIX / "transcript_excerpt.jsonl"
OTHER = FIX / "transcript_excerpt_other.jsonl"

UNJUDGED = "「还没评的日子」是啥意思？前面并没有说明"


def _check(quote, scope=V.WORDS, files=(MAIN,)):
    return V.check_quote(list(files), quote, scope)


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, (dict, list)):
        for v in (o.values() if isinstance(o, dict) else o):
            yield from _strings(v)


def _anywhere(quote: str, path: Path = MAIN) -> bool:
    """quote 在节选的任何一处字里(不分是谁写的):被拒的诱饵要先确认确实在,拒才有意义。"""
    lines = path.read_text(encoding="utf-8").splitlines()
    return any(V.squeeze(quote) in V.squeeze(s) for line in lines for s in _strings(json.loads(line)))


def test_found_reports_where():
    c = _check(UNJUDGED)
    assert c.found and c.problem is None
    [loc] = c.locations
    assert (loc.line, loc.part, loc.transcript) == (5, "message", str(MAIN.resolve()))
    assert loc.session == "918b8520-df5d-4a7d-b645-1dc708260842" and loc.uuid and loc.timestamp


def test_part_of_a_message_and_whitespace_do_not_matter():
    assert _check("前面并没有说明").found                      # 一句里的一段
    assert _check("「还没评的日子」是啥意思？\n  前面并没有 说明").found   # 换行、空格不算字


@pytest.mark.parametrize("quote", [
    "「还没评的日子」是什么意思？前面并没有说明",     # 改了一个字
    "「还没评的日子」是啥意思?前面并没有说明",        # 全角问号换成半角
    "还没评的日子是什么意思，前面没解释",              # 转述
    "报告可以写得更简洁",                                # 对话记录里没有
])
def test_changed_or_paraphrased_or_absent_is_rejected(quote):
    c = _check(quote)
    assert not c.found and c.locations == ()
    assert c.problem == "在对话记录的他的原话里逐字找不到这段引文"


@pytest.mark.parametrize("quote", [
    "「还没评的日子」说的是：你写一条反馈时",            # 会话复述他的词
    "给我介绍一下流程，从我上一次说「新一轮」开始，都经历了什么",   # 只在压缩摘要里(原消息不在节选里)
    "The user named this session",                       # 注入的 system-reminder
    "考题 2 归因反了",                                    # 队友消息
    "对话里问，延期的只摆事实",                          # 选择题里他点的选项标签(会话写的字)
    "「还没评的日子」指 app 在同一次形状上还在买",       # 选择题的题面(会话写的字)
    "Request interrupted by user",
    "cannot access '.claude/agents'",                    # 工具输出不是原话
])
def test_text_that_is_not_his_words_is_rejected(quote):
    assert _anywhere(quote)
    assert not _check(quote).found


def test_summary_echo_does_not_count_but_original_does():
    """摘要里也复述了「现在需要我干啥」:只报他发消息的那一行,不报摘要那一行。"""
    c = _check("现在需要我干啥")
    assert [loc.line for loc in c.locations] == [2]


def test_typed_answer_counts_but_picked_label_does_not():
    c = _check("这不就是当前 to text 按钮和侧栏中 atom 的 delete 的区别么，为啥要重新问？", files=(MAIN, OTHER))
    [loc] = c.locations
    assert (loc.line, loc.part, loc.transcript) == (1, "answer", str(OTHER.resolve()))
    assert _anywhere("不选类型，看事实 (推荐)", OTHER) and not _check("不选类型，看事实 (推荐)", files=(OTHER,)).found


def test_message_typed_while_the_session_was_busy_counts():
    c = _check("它的内容大多数是尚不存在的设想", files=(OTHER,))
    assert [(loc.line, loc.part) for loc in c.locations] == [(2, "queued")]
    wrapper = "The user sent a new message while you were working"                 # 包装它的提醒字不是他的话
    assert _anywhere(wrapper, OTHER) and not _check(wrapper, files=(OTHER,)).found


def test_short_quote_only_as_a_whole_message():
    assert [loc.line for loc in _check("加").locations] == [4]     # 一整条消息就是这一个字
    c = _check("干啥")                                              # 一句里的两个字:到处都有,指不出在哪
    assert not c.found and c.problem.startswith("引文太短")


def test_error_scope_reads_tool_output_only():
    c = _check("ls: cannot access '.claude/agents': No such file or directory", V.ERROR)
    assert [(loc.line, loc.part) for loc in c.locations] == [(9, "tool_output")]
    assert not _check(UNJUDGED, V.ERROR).found


def test_missing_transcript_and_empty_quote():
    assert _check(UNJUDGED, files=(FIX / "nope.jsonl",)).problem.startswith("对话记录读不到")
    assert _check("  \n ").problem == "引文是空的"
    assert _check(UNJUDGED, files=()).problem == "没给对话记录"
    with pytest.raises(ValueError):
        list(V.texts(MAIN, "assistant"))


def test_half_written_last_line_is_skipped(tmp_path):
    f = tmp_path / "t.jsonl"
    f.write_text(MAIN.read_text(encoding="utf-8") + '{"type": "user", "origin": {"kind": "hu', encoding="utf-8")
    assert [loc.line for loc in _check(UNJUDGED, files=(f,)).locations] == [5]


def test_squeeze_drops_only_whitespace():
    assert V.squeeze(" 前面并没有\n说明\t?") == "前面并没有说明?"
