"""读对话记录的命令(skill 脚本 transcript.py):找他哪里用得不顺时读的时间线。

要守住的是两件事:标成「他」的字和核原话认的字是同一个尺度(照抄一定核得过,不是他的字不标成他);
同一句话不被当成说了两遍(几份记录里的同一条只列一次,改写重发单独标出)。

夹具:tests/path2_web/fixtures/ 下——
- transcript_excerpt.jsonl、transcript_excerpt_other.jsonl:说明见 test_annotation_verbatim.py;
- transcript_deny_add_{a,b,c}.jsonl:三个会话里他问反馈行首 deny / add 的那几次,每次是他的那一行原样加上之后会话
  第一条有文字的回答原样(他的两行里随消息附的截图已删去,其余原样)。
其余情形(分叉、改写重发、选择题与作答、拒绝工具调用、截头)用测试里现造的几行。毛病记录一律写在临时目录。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from path2_web.annotation import tool_bugs as tb
from path2_web.annotation import verbatim

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude" / "skills" / "annotation-round" / "scripts" / "transcript.py"
FIX = Path(__file__).parent / "fixtures"
MAIN, OTHER = FIX / "transcript_excerpt.jsonl", FIX / "transcript_excerpt_other.jsonl"
DENY_ADD = [FIX / f"transcript_deny_add_{x}.jsonl" for x in "abc"]
UNJUDGED = "「还没评的日子」是啥意思？前面并没有说明"
T0 = dt.datetime(2026, 12, 14, 3, 4, 5, tzinfo=dt.timezone.utc)

_spec = importlib.util.spec_from_file_location("annotation_transcript", SCRIPT)
tr = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = tr        # dataclass 要在 sys.modules 里找到所在模块
_spec.loader.exec_module(tr)


def _lines(paths, **kw):
    return tr.timeline([Path(p) for p in paths], verbatim=verbatim, **kw)


def _his_bodies(lines: list[str]) -> list[str]:
    """时间线里标成「他」(含改写重发、会话正忙时打的、作答里他打的字)的每一段字。"""
    out, cur, indent = [], None, 6
    for line in lines:
        head = line.split(" ", 2)
        if len(head) == 3 and head[1].startswith("[") and head[2].startswith("他") and not head[2].startswith("他·作答") \
                and not head[2].startswith(("他打断", "他拒绝", "他没作答")):
            cur, indent = [head[2].split(": ", 1)[1] if ": " in head[2] else ""], 6
            out.append(cur)
        elif line.endswith(("→ 他自己打的字:", "附的话:")):
            cur, indent = [], 8                                 # 作答里他打的字,缩进两格列在下面
            out.append(cur)
        elif cur is not None and line.startswith(" " * indent) and not line.strip().startswith("(已记"):
            cur.append(line[indent:])
        else:
            cur = None
    return ["\n".join(x) for x in out]


def _entry(uuid, ts, kind="user", parent=None, **kw) -> dict:
    e = {"type": kind, "uuid": uuid, "parentUuid": parent, "timestamp": ts, "sessionId": "s1"}
    e.update(kw)
    return e


def _human(uuid, ts, text, parent=None) -> dict:
    return _entry(uuid, ts, parent=parent, origin={"kind": "human"}, message={"role": "user", "content": text})


def _said_by_session(uuid, ts, text, parent=None, tools=()) -> dict:
    content = [{"type": "text", "text": text}] + [
        {"type": "tool_use", "id": tid, "name": name, "input": inp} for tid, name, inp in tools]
    return _entry(uuid, ts, kind="assistant", parent=parent, message={"role": "assistant", "content": content})


def _result(uuid, ts, tid, text, *, is_error=False, result=None) -> dict:
    e = _entry(uuid, ts, message={"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": text, "is_error": is_error}]})
    if result is not None:
        e["toolUseResult"] = result
    return e


def _write(path: Path, entries: list[dict]) -> Path:
    path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")
    return path


# ---------------------------------------------------------------- 他的字 = 核原话认的字

def test_every_his_line_passes_the_gate_and_nothing_else_is_his():
    """真对话记录节选:标成「他」的每一段照抄去核原话都找得到;他打的字一段不漏。"""
    files = [MAIN, OTHER, *DENY_ADD]
    shown = _his_bodies(_lines(files))
    assert shown, "节选里应当有他的话"
    for text in shown:
        assert verbatim.check_quote(files, text).found, text
    every = {verbatim.squeeze(t) for f in files for _, t in verbatim.texts(f)}
    assert every == {verbatim.squeeze(t) for t in shown}


def test_injected_summary_teammate_and_session_words_are_not_his():
    lines = "\n".join(_lines([MAIN]))
    assert "上下文压缩: (摘要是会话写的,不能当他的原话引)" in lines
    assert "skill 注入" not in lines and "teammate" not in lines.lower()
    assert f"[1:5] 他: {UNJUDGED}" in lines
    assert "[1:6] 会话: 「还没评的日子」说的是" in lines        # 会话复述了这个词,标成会话的话


def test_answers_mark_picked_labels_apart_from_typed_words():
    text = "\n".join(_lines([MAIN, OTHER]))
    assert "问 1 → 点了选项「对话里问，延期的只摆事实 (推荐)」" in text
    assert "问 2 → 他自己打的字:" in text and "为啥要重新问？" in text
    assert "他(会话正忙时打的):" in text
    assert "[1:11] 他打断了会话:" in text
    assert "[1:9] 工具报错" in text


# ---------------------------------------------------------------- 同一句话不算两遍

def test_forked_copy_is_listed_once(tmp_path):
    """分叉出来的会话带着分叉前的整段:同一 uuid 只列一次,行号取前一份。"""
    a = _write(tmp_path / "a.jsonl", [_human("u1", "2026-12-12T10:06:00Z", "现在需要我干啥"),
                                      _said_by_session("u2", "2026-12-12T10:06:30Z", "回你一句", parent="u1")])
    b = _write(tmp_path / "b.jsonl", [_human("u1", "2026-12-12T10:06:00Z", "现在需要我干啥"),
                                      _said_by_session("u2", "2026-12-12T10:06:30Z", "回你一句", parent="u1"),
                                      _human("u3", "2026-12-12T10:07:00Z", "这是分叉之后才说的", parent="u2")])
    lines = _lines([a, b])
    assert sum("现在需要我干啥" in x for x in lines) == 1
    assert any(x.endswith("[1:1] 他: 现在需要我干啥") for x in lines)
    assert any("[2:3] 他: 这是分叉之后才说的" in x for x in lines)


def test_rewrite_and_rewind_are_told_apart(tmp_path):
    """挂在同一处的他的话:字差不多的是改写重发(不算说两遍),字不一样的是回退重说。"""
    f = _write(tmp_path / "t.jsonl", [
        _said_by_session("p", "2026-12-12T13:40:00Z", "上一条"),
        _human("u1", "2026-12-12T13:46:10Z", "我不是说把 skill 改成 agent，而是在问「是否应该创建 agent」", parent="p"),
        _human("u2", "2026-12-12T13:46:38Z", "我不是说把 skill 改成 agent，而是在问「是否应该创建专门的 agent」",
               parent="p"),
        _human("u3", "2026-12-12T13:50:00Z", "算了，换个问题", parent="p"),
    ])
    text = "\n".join(_lines([f]))
    assert "[1:3] 他(改写重发:和 [1:2] 是同一句话改了再发,不算说了两遍):" in text
    assert "[1:4] 他(回退重说:回到 [1:2] 发出之前那处,改说了这句):" in text
    assert "[1:2] 他: 我不是说" in text


# ---------------------------------------------------------------- 选择题、拒绝、截头与全文

def test_question_answer_wait_and_rejection(tmp_path):
    ask = {"questions": [{"question": "阶跃该不该收在最高点？", "options": [
        {"label": "改切法 (推荐)", "description": "接进阶跃"}, {"label": "先放着", "description": "下一轮再问"}]}]}
    f = _write(tmp_path / "t.jsonl", [
        _said_by_session("a1", "2026-12-11T17:03:00Z", "要问你一道题", tools=[("q1", "AskUserQuestion", ask)]),
        _result("r1", "2026-12-12T06:13:00Z", "q1", "User has answered your questions: …",
                result={"questions": ask["questions"], "answers": {"阶跃该不该收在最高点？": "改切法 (推荐)"}}),
        _said_by_session("a2", "2026-12-14T07:15:00Z", "定格", tools=[("b1", "Bash", {"command": "uv run freeze.py"})]),
        _result("r2", "2026-12-14T07:15:40Z", "b1",
                "The user doesn't want to proceed with this tool use. The tool use was rejected."),
        _said_by_session("a3", "2026-12-14T07:16:00Z", "试一下", tools=[("b2", "Bash", {"command": "ls x"})]),
        _result("r3", "2026-12-14T07:16:05Z", "b2", "Exit code 2\nls: cannot access 'x'", is_error=True),
    ])
    text = "\n".join(_lines([f]))
    assert "ls: cannot access" not in text                      # 报错缺省只列头一行
    assert "ls: cannot access 'x'" in "\n".join(_lines([f], full=(1, 5, 6)))   # --full 列全文,好照抄
    assert "[1:1] 会话·选择题: 问 1:阶跃该不该收在最高点？" in text
    assert "选项「改切法 (推荐)」:接进阶跃" in text
    assert "[1:2] 他·作答([1:1] 那道,隔 13 小时 10 分): 问 1 → 点了选项「改切法 (推荐)」" in text
    assert "他拒绝了一次工具调用(Bash:uv run freeze.py)" in text
    assert "工具报错(Bash): Exit code 2" in text
    assert text.count("(会话调了 1 次工具)") == 2


def test_session_words_are_clipped_and_full_shows_all(tmp_path):
    long = "甲" * 50 + "乙" * 50
    f = _write(tmp_path / "t.jsonl", [
        _human("u1", "2026-12-12T10:00:00Z", "说说看"),
        _said_by_session("a1", "2026-12-12T10:00:10Z", long, parent="u1",
                         tools=[("b1", "Bash", {"command": "uv run python check.py plan\n第二行"})]),
    ])
    clipped = "\n".join(_lines([f], clip=60))
    assert "甲" * 50 + "乙" * 10 + "…(共 100 字)" in clipped and "乙" * 11 not in clipped
    full = "\n".join(_lines([f], full=(1, 2, 2)))
    assert long in full and "说说看" not in full
    assert "会话调工具 Bash: uv run python check.py plan" in full


# ---------------------------------------------------------------- 已记

def test_words_already_in_the_bug_record_are_marked(tmp_path):
    rounds = tmp_path / "rounds"
    old = tb.record_said(rounds, rnd="new_step/2026-12-11-1", step="两轮之间", quotes=[UNJUDGED], machine="pc", now=T0)
    [loc] = verbatim.check_quote([MAIN], UNJUDGED).locations                # 旧条目的引文带着位置:只认那一处
    tb.put(rounds, [old["id"]], quotes=[{"kind": "words", "text": "换了字的", "locations": [loc.to_dict()]}])
    said = tb.record_said(rounds, rnd="new_step/2026-12-11-1", step="两轮之间", quotes=["现在需要我干啥"],
                          machine="pc", now=T0 + dt.timedelta(seconds=1))
    lines = _lines([MAIN], recorded=tb.read(rounds).entries)
    at = {x.split(" ")[1]: i for i, x in enumerate(lines) if x[:1].isdigit()}
    assert lines[at["[1:5]"] + 1].strip() == f"(已记 {old['id']})"
    assert lines[at["[1:2]"] + 1].strip() == f"(已记 {said['id']})"
    assert not lines[at["[1:3]"] + 1].strip().startswith("(已记")


# ---------------------------------------------------------------- 命令行

def test_cli_reads_and_reports_bad_range(tmp_path, capsys):
    rounds = tmp_path / "rounds"
    assert tr.main([str(MAIN), "--rounds-dir", str(rounds)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("对话记录:") and UNJUDGED in out
    assert not rounds.exists()                                  # 只读:连毛病记录目录都不建
    assert tr.main([str(MAIN), "--rounds-dir", str(rounds), "--full", "2:1-3"]) == 1
    assert "第几份要在 1～1 之间" in capsys.readouterr().out
    assert tr.main([str(tmp_path / "nope.jsonl"), "--rounds-dir", str(rounds)]) == 1
    assert capsys.readouterr().out.startswith("读不出")


@pytest.mark.parametrize("bad", ["1:5", "x:1-2", "1:3-2"])
def test_full_range_syntax(bad):
    with pytest.raises(ValueError):
        tr._parse_full(bad, 1)
