"""/annotation-fix 的说明(.claude/skills/annotation-fix/SKILL.md)靠 annotation-round 的脚本干活,却不抄它们的内容:
说明和 CLAUDE.md 里写到的脚本、子命令、选项、毛病状态、参考文件的节号都还在。哪一样改了名,这里不过,照着改说明。
意思变了、名字没变的,这里看不出来。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from path2_web.annotation import tool_bugs

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".claude/skills/annotation-fix/SKILL.md"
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
    """只有用户亲手打才调得起(会话自己、别的 skill 都不行),正文开头写明不是打命令进来的不照做。"""
    _, head, body = SKILL.read_text(encoding="utf-8").split("---\n", 2)
    assert yaml.safe_load(head)["disable-model-invocation"] is True
    assert body.strip().split("\n\n")[1].startswith("不是用户打 `/annotation-fix` 进来的")


@pytest.mark.parametrize("path, least", [(SKILL, 7), (ROOT / "CLAUDE.md", 1)], ids=["SKILL", "CLAUDE"])
def test_every_script_it_names_is_still_there(path, least):
    """least 是至少认出几处:认法失灵、一处都没认出时也要不过。CLAUDE.md 里只看标注的脚本(别的脚本不归这里管)。"""
    text = path.read_text(encoding="utf-8")
    seen = [c for c in _commands(text) if path == SKILL or "skills/annotation-round/scripts/" in c[0]]
    assert len(seen) >= least, seen
    for whole, name, sub, options in seen:
        script = _script(name)
        assert script is not None, f"{path.name} 写到的脚本没有了:{whole}"
        text_of_help = _help(script, sub)
        assert not [o for o in options if o not in text_of_help], f"选项没有了:{whole}"
    if path == SKILL:
        assert "--full" in _help(_script("transcript"), None)              # 说明里单独写的选项


def test_statuses_and_references_it_names_are_still_there():
    text = SKILL.read_text(encoding="utf-8")
    for status in re.findall(r"--status (\w+)", text) + ["unfounded"]:
        assert status in tool_bugs.STATUSES and f"{status}" in text
    for ref, no in re.findall(r"`(\.claude/[^`]+\.md)` 第 (\d+) 节", text):
        assert re.search(rf"^## {no}\. ", (ROOT / ref).read_text(encoding="utf-8"), re.M), (ref, no)
