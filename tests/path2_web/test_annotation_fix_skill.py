"""/annotation-fix、/annotation-support 的说明(.claude/skills/ 下各自的 SKILL.md)靠 annotation-round 的脚本干活,却不抄它们的内容:
说明和 CLAUDE.md 里写到的脚本、子命令、选项、指过去的那一节都还在。哪一样改了名,这里不过,照着改说明。
意思变了、名字没变的,这里看不出来。另核 annotation-round 的描述不会在客服里误调起它。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".claude/skills/annotation-fix/SKILL.md"
DESK = ROOT / ".claude/skills/annotation-support/SKILL.md"
DIRS = [ROOT / ".claude/skills" / s / "scripts" for s in ("annotation-round", "annotation-fix")]
_CODE = re.compile(r"`([^`]*?([\w]+)\.py\b([^`]*))`")


def _commands(text: str) -> list[tuple[str, str, str | None, list[str]]]:
    """文字里每处反引号中的脚本:(那处原文, 脚本名, 子命令或 None, 选项)。"""
    out = []
    for whole, name, rest in _CODE.findall(text):
        rest = re.sub(r'"[^"]*"|<[^>]*>', " ", rest)                       # 引号里、尖括号里的是要填的字
        words = rest.split()
        sub = words[0] if words and re.fullmatch(r"[a-z][a-z-]*", words[0]) else None
        out.append((whole, name, sub, re.findall(r"--[a-z][a-z-]*", rest)))
    return out


def _script(name: str) -> Path | None:
    return next((d / f"{name}.py" for d in DIRS if (d / f"{name}.py").is_file()), None)


def _help(script: Path, sub: str | None) -> str:
    """脚本(或它的子命令)的 --help;没有这个子命令时以非 0 退出 → 断言不过。"""
    r = subprocess.run([sys.executable, str(script), *([sub] if sub else []), "--help"], capture_output=True, text=True,
                       cwd=ROOT)
    assert r.returncode == 0, f"{script.name} {sub or ''} 跑不起来或没有这个子命令:\n{r.stderr}"
    return r.stdout


def test_only_the_user_can_start_it():
    """只有用户亲手打才调得起(会话自己、别的 skill 都不行),annotation-fix 的正文开头写明不是打命令进来的不照做。"""
    (_, desk, _), (_, fix, body) = (path.read_text(encoding="utf-8").split("---\n", 2) for path in (DESK, SKILL))
    assert yaml.safe_load(desk)["disable-model-invocation"] is yaml.safe_load(fix)["disable-model-invocation"] is True
    assert body.strip().split("\n\n")[1].startswith("不是用户打 `/annotation-fix` 进来的")


def test_what_he_says_at_the_desk_does_not_start_a_round():
    """annotation-round 的描述里,引他会说的话没有一句说的是标注工具:他在客服里正是那么说的,写了会在那边误调起它。"""
    _, head, _ = (ROOT / ".claude/skills/annotation-round/SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
    said = re.findall("「(.+?)」", yaml.safe_load(head)["description"])
    assert len(said) >= 10 and not [x for x in said if re.search("工具|skill|页面|按钮", x)], said


@pytest.mark.parametrize("path, least", [(SKILL, 6), (DESK, 6), (ROOT / "CLAUDE.md", 1)], ids=["SKILL", "DESK", "CLAUDE"])
def test_every_script_it_names_is_still_there(path, least):
    """least 是至少认出几处:认法失灵、一处都没认出时也要不过。CLAUDE.md 里只看标注的脚本(别的脚本不归这里管)。"""
    text = path.read_text(encoding="utf-8")
    seen = [c for c in _commands(text) if path in (SKILL, DESK) or "skills/annotation-round/scripts/" in c[0]]
    assert len(seen) >= least, seen
    for whole, name, sub, options in seen:
        script = _script(name)
        assert script is not None, f"{path.name} 写到的脚本没有了:{whole}"
        text_of_help = _help(script, sub)
        assert not [o for o in options if o not in text_of_help], f"选项没有了:{whole}"
    if path == SKILL:
        assert "--full" in _help(_script("transcript"), None)              # 说明里单独写的选项


def test_words_it_leans_on_are_still_there():
    """单独写的子命令、它指过去的那一节,也都还在。"""
    text = SKILL.read_text(encoding="utf-8")
    assert "`show` 看原话" in text and _help(_script("tool_bug"), "show")
    rounds = ROOT / ".claude/skills/annotation-round/SKILL.md"
    assert "「他说到标注工具」" in text and "\n## 他说到标注工具\n" in rounds.read_text(encoding="utf-8")


def test_words_the_desk_leans_on_are_still_there():
    """客服的说明里省了脚本名的选项、指过去的那一节那一句,也都还在。"""
    text = DESK.read_text(encoding="utf-8")
    for sub, option in (("said", "--fix"), ("said", "--context"), ("update", "--context"), ("update", "--summary")):
        assert option in text and option in _help(_script("tool_bug"), sub)
    section = SKILL.read_text(encoding="utf-8").split("\n## 2. ")[1].split("\n## ")[0]
    assert "annotation-fix/SKILL.md` 第 2 节查，到「要问他的只有两种」为止" in text and "\n**要问他的只有两种**" in section


def test_section_numbers_in_annotation_round_point_at_something():
    """annotation-round 各份说明里写的「[x.md](…) 第 N 节」,那份文件里有这一节(删、挪一节时最容易漏改指过来的)。"""
    folder = ROOT / ".claude/skills/annotation-round"
    refs = [(doc, m[1], m[2]) for doc in [folder / "SKILL.md", *(folder / "references").glob("*.md")]
            for m in re.finditer(r"\((?:references/)?([\w-]+\.md)\) 第 (\d+) 节", doc.read_text(encoding="utf-8"))]
    assert len(refs) >= 8, refs
    gone = [f"{doc.name}:{name} 第 {no} 节" for doc, name, no in refs
            if not re.search(rf"^## {no}[.、 ]", (folder / "references" / name).read_text(encoding="utf-8"), re.M)]
    assert not gone, gone
