"""round 文件里记的代码版本:定格时 annotation-round 的 skill 目录与会话侧代码(path2_web 包)各自所在的提交,
以及它们所在工作目录里没提交的文件。

记它是为了知道一轮是哪一版代码跑出来的、取得回那份代码。光有仓库 HEAD 不够:工作区里没提交的改动也跑进去了;
两部分也可能不在同一个 checkout(worktree 里跑的脚本可能导入了主目录那份 path2_web),所以按各自所在的位置分别取。

记法(revision.start_round 写进 round 文件的 code_version 键;这个键可能没有,round 文件的格式标记不管它):
    {"skill": 部分, "session": 部分}
    部分 = {"repo": 所在 git 工作目录的绝对路径, "dir": 这个目录相对 repo 的路径,
           "commit": 那个工作目录 HEAD 的完整提交号,
           "dirty": [那个工作目录里全部没提交的文件(改了的、删了的、改名的新旧两个路径、新加还没跟踪的),
                     相对 repo,排好序]}
    dirty 为空 = 那个工作目录是干净的,按 commit 取出的代码就是当时跑的代码。取不到(不在 git 仓库里、没装 git)时
    repo、commit、dirty 为 None,error 写原因;定格照常做,不因为记不下版本而失败。
commit 记 HEAD,不记「最后改动这个目录的提交」:目录外的依赖(path2 引擎、path2_apps、配置)也要能按它取回。
dirty 查整个工作目录,不只这个目录:引擎、app、配置没提交的改动同样让当时跑的代码和提交对不上。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

SESSION_DIR = Path(__file__).resolve().parents[1]    # path2_web 包:会话侧代码
_TIMEOUT = 60


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True,
                          timeout=_TIMEOUT).stdout


def _dirty(porcelain_z: str) -> list[str]:
    """git status --porcelain=v1 -z 的输出 → 文件列表。改名、复制的那一项后面多跟一段原路径,两个都列。"""
    fields = porcelain_z.split("\0")
    out, i = set(), 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        out.add(entry[3:])
        if entry[0] in "RC" and i < len(fields):
            out.add(fields[i])
            i += 1
    return sorted(out)


def code_state(path) -> dict:
    """path 这个目录所在的提交与它所在工作目录里没提交的文件(格式见模块说明的「部分」)。"""
    p = Path(path).resolve()
    try:
        top = Path(_git(p, "rev-parse", "--show-toplevel").strip()).resolve()
        commit = _git(p, "rev-parse", "HEAD").strip()
        rel = p.relative_to(top).as_posix()
        status = _git(top, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        stderr = getattr(e, "stderr", None)
        why = stderr.strip() if isinstance(stderr, str) and stderr.strip() else str(e)
        return {"repo": None, "dir": str(p), "commit": None, "dirty": None, "error": f"{type(e).__name__}: {why}"}
    return {"repo": str(top), "dir": rel, "commit": commit, "dirty": _dirty(status)}


def round_code_version(skill_dir) -> dict:
    """round 文件的 code_version 键:skill 目录(调用方给,定格脚本传自己所在的 skill 目录)与会话侧代码各一份。"""
    return {"skill": code_state(skill_dir), "session": code_state(SESSION_DIR)}
