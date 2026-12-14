"""会话代写 pattern 定义时保留引用(path2_web/annotation/pattern_write.py)与它的命令行(annotation-round 的
scripts/write_definition.py)。全部在临时标注目录上写。

钉住的要求(.scratch/feature-unification/spec.md 第 11 节 R18、agent 默认 D23):
- pattern 定义带引用时,代写只改其中一句:别处的主动引用、退出原样在(同一行里没改的那半句上的也在),写进去存储
  不拒收,读回来认引用的规则照样认出它们;
- 落在改了的字上的标记不带,预览里逐处列出(退出丢了那几个字会被自动匹配认回去,用户看全文时看不出);一处都不剩
  时不带 definition_lines;重复的行按次序配;
- 比两版定义只比纯文字:文字没变就是没有变化、不写;只多了一处引用的,「上一轮以来的变化」不报成定义的字改了;
- 写只认他点了「好」的起草题(--question),写的那一批带会话代写的标记(起草题与规则二另见 test_annotation_draft.py)。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path

import pytest

from path2_web.annotation import changes, store
from path2_web.annotation.mentions import mentions
from path2_web.annotation.pattern_write import mark_lines, rewrite
from tests.path2_web import draft_helpers as H

@pytest.fixture(autouse=True)
def _no_session(monkeypatch):
    """不读跑测试那个 Claude Code 会话的对话记录(写定义脚本缺省会带上它)。"""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)


_SCRIPT = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/write_definition.py"
_spec = importlib.util.spec_from_file_location("annotation_round_write_definition", _SCRIPT)
script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(script)

TEXT = "右侧在企稳后站上新平台。大涨幅，放量\n新平台缩量"
LINES = [{"body": ["右侧在", {"atom": "企稳"}, "后站上新平台。大涨幅，", {"exit": "放量"}]},
         {"body": [{"atom": "新平台"}, "缩量"]}]
FLAGS = [{"feature": "w-pc-2", "mapping_row": 3}]
VALUE = {"name": "p", "definition": TEXT, "definition_lines": LINES, "flags": FLAGS}


def _words(lines):
    return [(e.get("atom") and "atom", e.get("atom") or e.get("exit")) for line in lines for e in line["body"]
            if isinstance(e, dict)]


def test_untouched_marks_are_carried_and_touched_ones_dropped():
    """同一行里改了别的半句,这一行的标记照样带过去;改了标记本身的字(企稳→稳住)那一处不带;别的键原样。"""
    r = rewrite(VALUE, "右侧在企稳后站上新平台。大涨幅明显，放量\n新平台缩量")
    assert r.value["definition_lines"] == [
        {"body": ["右侧在", {"atom": "企稳"}, "后站上新平台。大涨幅明显，", {"exit": "放量"}]}, LINES[1]]
    assert r.dropped == () and len(r.kept) == 3 and r.value["flags"] == FLAGS
    r = rewrite(VALUE, "右侧在稳住后站上新平台。大涨幅，放量\n新平台缩量")
    assert _words(r.value["definition_lines"]) == [(None, "放量"), ("atom", "新平台")]
    assert mark_lines(r.dropped) == ["第 1 行「企稳」（主动引用）"]


def test_lines_added_deleted_and_repeated():
    """前面加一行,标记跟着挪;整行删掉的标记不带;重复的行按次序配(不按字查表配到别的那一行);一处都不剩时不带
    definition_lines。"""
    r = rewrite(VALUE, "先说一句\n" + TEXT)
    assert r.value["definition_lines"] == [{"body": ["先说一句"]}, *LINES] and r.dropped == ()
    r = rewrite(VALUE, "新平台缩量\n新平台缩量")
    assert r.value["definition_lines"] == [LINES[1], {"body": ["新平台缩量"]}]
    assert mark_lines(r.dropped) == ["第 1 行「企稳」（主动引用）", "第 1 行「放量」（退出）"]
    r = rewrite(VALUE, "全换了")
    assert "definition_lines" not in r.value and r.value["definition"] == "全换了" and len(r.dropped) == 3
    r = rewrite({"name": "p", "definition": "旧"}, "新")
    assert r.value == {"name": "p", "definition": "新"} and r.kept == r.dropped == ()


def _cfg(tmp_path) -> dict:
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "feature", "id": "w-pc-1", "base": None, "value": {"id": "w-pc-1", "name": "企稳"}},
                             {"kind": "feature", "id": "w-pc-2", "base": None, "value": {"id": "w-pc-2", "name": "放量"}},
                             {"kind": "pattern", "id": "p", "base": None, "value": VALUE}])
    return cfg


def _run(cfg, *argv) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = script.main(list(argv), cfg=cfg)
    return code, buf.getvalue()


def _pattern(cfg):
    return next(p for p in store.read_annotations(cfg)["state"]["patterns"] if p["name"] == "p")


def _approved(cfg, tmp_path, text: str, said: str = "新平台明显缩量") -> list[str]:
    """这一处起草成题(出处是他在对话里说的 said)、他点了「好」:返回写的时候要带的参数。"""
    rounds = tmp_path / "rounds"
    talk = H.transcript(tmp_path / "talk.jsonl", [("2026-12-14", said)])
    qid = H.approved(cfg, rounds, "pattern", "p", text, sources=[f"对话 2026-12-14「{said}」"], transcripts=[talk])
    return ["--question", qid, "--rounds-dir", str(rounds), "--write"]


def test_cli_rewrites_one_sentence_and_keeps_the_rest(tmp_path):
    """命令行:改第 2 行那一句,预览列出带过去的几处、一个文件都不写;--write 之后存储收下,第 1 行的主动引用「企稳」、
    退出的「放量」原样在,认引用照样认出「企稳」、不认退出的「放量」;只是多出几个字以外,纯文字逐字是新写的。"""
    cfg = _cfg(tmp_path)
    new = tmp_path / "def.txt"
    new.write_text("右侧在企稳后站上新平台。大涨幅，放量\n新平台明显缩量\n", encoding="utf-8")
    before = sorted(Path(cfg["annotation_dir"]).iterdir())
    code, out = _run(cfg, "p", str(new))
    assert code == 0 and "== 原样带过去的引用、退出 ==" in out and "第 1 行「企稳」（主动引用）" in out
    assert "第 2 行「新平台」（主动引用）" in out and "只是预览" in out
    assert sorted(Path(cfg["annotation_dir"]).iterdir()) == before
    code, out = _run(cfg, "p", str(new), *_approved(cfg, tmp_path, new.read_text(encoding="utf-8")))
    assert code == 0 and "已写入批次文件" in out and "会话代写" in out, out
    p = _pattern(cfg)
    assert p["definition"] == "右侧在企稳后站上新平台。大涨幅，放量\n新平台明显缩量" and p["flags"] == FLAGS
    assert p["definition_lines"][0] == LINES[0]
    m = store.text_marks("pattern", p)
    feats = store.read_annotations(cfg)["state"]["features"]
    got = [(x.text, x.state) for x in mentions(m["body"], "pattern_definition", feats, exits=m["exits"])]
    assert got == [("企稳", "marked"), ("放量", "exited"), ("新平台", "marked")]


def test_cli_dropped_marks_listed_and_same_text_is_no_change(tmp_path):
    """改掉标记所在的字:预览单列不再带的那几处(退出丢了要说清);纯文字和现在一样时就是没有变化、不写——标记不算定义的字。"""
    cfg = _cfg(tmp_path)
    new = tmp_path / "def.txt"
    new.write_text("右侧在企稳后站上新平台。大涨幅\n新平台缩量", encoding="utf-8")
    code, out = _run(cfg, "p", str(new))
    assert code == 0 and "落在改了的字上、不再带的" in out and "第 1 行「放量」（退出）" in out
    args = _approved(cfg, tmp_path, new.read_text(encoding="utf-8"))
    code, out = _run(cfg, "p", str(new), *args)
    assert code == 0 and _pattern(cfg)["definition_lines"][0] == {"body": ["右侧在", {"atom": "企稳"}, "后站上新平台。大涨幅"]}
    same = tmp_path / "same.txt"
    same.write_text("右侧在企稳后站上新平台。大涨幅\n新平台缩量", encoding="utf-8")
    files = sorted(Path(cfg["annotation_dir"]).iterdir())
    code, out = _run(cfg, "p", str(same))
    assert code == 0 and "没有变化，不写" in out
    code, out = _run(cfg, "p", str(same), *args)
    assert code == 0 and "写过了" in out and sorted(Path(cfg["annotation_dir"]).iterdir()) == files


def test_cli_refusals_say_not_written(tmp_path):
    """拒写同别的写入脚本:打印「没写：<原因>」、以 1 退出,一个文件都不写。"""
    cfg = _cfg(tmp_path)
    empty = tmp_path / "empty.txt"
    empty.write_text("\n", encoding="utf-8")
    files = sorted(Path(cfg["annotation_dir"]).iterdir())
    code, out = _run(cfg, "p", str(empty), "--write")
    assert code == 1 and "没写：写要带起草题的题号" in out
    code, out = _run(cfg, "nope", str(empty))
    assert code == 1 and "没写：标注里没有叫 'nope' 的 pattern" in out
    code, out = _run(cfg, "p", str(empty))
    assert code == 1 and "没写：新定义是空的" in out
    assert sorted(Path(cfg["annotation_dir"]).iterdir()) == files


def _listing(cfg) -> dict:
    return {f.name: f.stat().st_size for f in Path(cfg["annotation_dir"]).iterdir()}


def _decoy(tmp_path) -> dict:
    """配置里那份标注(当它是真标注):只有别的 pattern,读了它就找不到 p。"""
    adir = tmp_path / "decoy"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "pattern", "id": "q", "base": None, "value": {"name": "q", "definition": "别的"}}])
    return cfg


def test_cli_annotation_dir_reads_and_writes_only_there(tmp_path):
    """--annotation-dir(重放与修的运行用):这一次读和写都走给的那份,配置里那份一个文件不动;核对照旧。"""
    copy = _cfg(tmp_path)
    decoy = _decoy(tmp_path)
    before, copy_before = _listing(decoy), _listing(copy)
    new = tmp_path / "def.txt"
    new.write_text("右侧在企稳后站上新平台。大涨幅，放量\n新平台明显缩量\n", encoding="utf-8")
    args = _approved(copy, tmp_path, new.read_text(encoding="utf-8"))
    copy_before = _listing(copy)
    code, out = _run(decoy, "p", str(new), "--annotation-dir", copy["annotation_dir"], *args)
    assert code == 0 and "已写入批次文件" in out, out
    assert len(set(_listing(copy)) - set(copy_before)) == 1 and _listing(decoy) == before
    assert _pattern(copy)["definition"] == "右侧在企稳后站上新平台。大涨幅，放量\n新平台明显缩量"
    code, out = _run(decoy, "p", str(new), "--annotation-dir", str(tmp_path / "nope"), *args)
    assert code == 1 and "没写：改指的标注目录不存在" in out and _listing(decoy) == before


@pytest.mark.parametrize("marked", [True, False])
def test_comparing_two_versions_does_not_read_a_new_mention_as_changed_words(marked):
    """比两版定义:只多了一处主动引用(纯文字一样),「上一轮以来的变化」不报 definition 改了,只报引用的增删。"""
    old = {"patterns": [{"name": "p", "definition": TEXT}], "charts": [], "features": []}
    new = {"patterns": [VALUE if marked else {"name": "p", "definition": TEXT}], "charts": [], "features": []}
    items = changes.pattern_changes(old, new, "p")
    assert not any(c.get("change") == "definition" for c in items)
    assert bool(items) is marked
