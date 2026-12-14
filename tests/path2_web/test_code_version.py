"""round 文件里记的代码版本(path2_web/annotation/code_version.py)。全部在临时 git 仓库里测,不看本仓库干不干净。

钉住的要求:
- 记的是目录所在工作目录 HEAD 的完整提交号、目录相对仓库的路径、仓库的绝对路径;
- 没提交的文件查整个工作目录(不只这个目录):改了的、删了的、改名的新旧两个路径、新加还没跟踪的(深层目录里的
  逐个文件列出,不只列目录)都列出;干净时是空列表;
- 不在 git 仓库里时不报错:提交号与文件列表为 None,写明原因(定格照常做);
- round_code_version 给 skill 与会话侧代码各一份,会话侧代码是 path2_web 包。
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from path2_web.annotation import code_version as CV


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "skill" / "scripts").mkdir(parents=True)
    (repo / "pkg").mkdir()
    (repo / "skill" / "SKILL.md").write_text("a\n")
    (repo / "skill" / "scripts" / "x.py").write_text("x = 1\n")
    (repo / "pkg" / "m.py").write_text("m = 1\n")
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "init")
    return repo


def test_clean_directory_records_head_and_no_files(tmp_path):
    repo = _repo(tmp_path)
    got = CV.code_state(repo / "skill")
    assert got == {"repo": str(repo.resolve()), "dir": "skill", "commit": _git(repo, "rev-parse", "HEAD"), "dirty": []}
    assert re.fullmatch(r"[0-9a-f]{40}", got["commit"])


def test_uncommitted_files_in_the_whole_checkout(tmp_path):
    """改了、删了、新加没跟踪的(深层的逐个列)都算;别的目录里的改动也算(引擎、app 没提交同样让代码对不上提交)。"""
    repo = _repo(tmp_path)
    (repo / "skill" / "SKILL.md").write_text("b\n")
    (repo / "skill" / "scripts" / "x.py").unlink()
    (repo / "skill" / "new" / "deep").mkdir(parents=True)
    (repo / "skill" / "new" / "deep" / "y.py").write_text("y = 1\n")
    (repo / "pkg" / "m.py").write_text("m = 2\n")
    want = ["pkg/m.py", "skill/SKILL.md", "skill/new/deep/y.py", "skill/scripts/x.py"]
    assert CV.code_state(repo / "skill")["dirty"] == want and CV.code_state(repo / "pkg")["dirty"] == want


def test_staged_rename_lists_both_paths(tmp_path):
    repo = _repo(tmp_path)
    _git(repo, "mv", "skill/scripts/x.py", "skill/scripts/z.py")
    assert CV.code_state(repo / "skill")["dirty"] == ["skill/scripts/x.py", "skill/scripts/z.py"]


def test_not_a_git_checkout_records_none_with_reason(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    got = CV.code_state(plain)
    assert got["commit"] is None and got["dirty"] is None and got["repo"] is None and got["error"]


def test_round_code_version_has_skill_and_session_parts(tmp_path):
    repo = _repo(tmp_path)
    got = CV.round_code_version(repo / "skill")
    assert set(got) == {"skill", "session"} and got["skill"]["dir"] == "skill"
    assert Path(got["session"]["dir"]).name == "path2_web" and CV.SESSION_DIR.name == "path2_web"
