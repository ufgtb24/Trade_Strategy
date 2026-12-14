"""07 票：只读核对「旧轮次改之前的 app 代码能不能从 git 找回」。

对每个改过 path2_apps/new_step/ 的提交（加上当前 HEAD），只用 `git ls-tree` / `git show` 读对象、不检出，
照 path2_web/app_version.py 的取法算 app_ver（包目录下递归的全部 .py，排除 __pycache__，加 params.yaml；
按相对路径排序，依次喂「路径长度、路径、内容长度、内容」进 sha256，取前 16 位），再和四个 round 文件里存的
app_ver 比。另算工作区现状一份（读磁盘文件）作对照。

用法：python3 -I 07-app-ver-by-commit.py <仓库根>
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

PKG = "path2_apps/new_step"
ROUNDS = ["2026-11-16-1", "2026-11-16-2", "2026-11-19-1", "2026-12-11-1"]


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout


def ver_from_entries(entries: list[tuple[str, bytes]]) -> str:
    h = hashlib.sha256()
    for rel, data in sorted(entries):
        name = rel.encode("utf-8")
        h.update(len(name).to_bytes(8, "big"))
        h.update(name)
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()[:16]


def ver_at(root: Path, commit: str) -> str | None:
    listing = git(root, "ls-tree", "-r", "--name-only", commit, "--", PKG).decode().split()
    files = [p for p in listing if (p.endswith(".py") and "__pycache__" not in p.split("/")) or p == f"{PKG}/params.yaml"]
    if not files:
        return None
    return ver_from_entries([(p[len(PKG) + 1:], git(root, "show", f"{commit}:{p}")) for p in files])


def ver_worktree(root: Path) -> str:
    pkg = root / PKG
    files = [p for p in pkg.rglob("*.py") if "__pycache__" not in p.relative_to(pkg).parts]
    if (pkg / "params.yaml").is_file():
        files.append(pkg / "params.yaml")
    return ver_from_entries([(p.relative_to(pkg).as_posix(), p.read_bytes()) for p in files])


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    stored = {}
    for r in ROUNDS:
        d = json.loads((root / "outputs/annotation_rounds/new_step" / f"{r}.json").read_text())
        stored[d["app_ver"]] = r
    commits = git(root, "log", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M", "--", PKG).decode().splitlines()
    print("提交 时间 app_ver 对上的轮次 | 提交说明(截 60 字)")
    for line in commits:
        h, date, time, subject = (line.split(" ", 3) + [""])[:4]
        v = ver_at(root, h)
        print(f"{h} {date} {time} {v} {stored.get(v, '-')} | {subject[:60]}")
    w = ver_worktree(root)
    print(f"工作区现状 {w} {stored.get(w, '-')}")
    print()
    print("round 文件里存的 app_ver：")
    for v, r in stored.items():
        print(f"  {r} {v}")


if __name__ == "__main__":
    main()
