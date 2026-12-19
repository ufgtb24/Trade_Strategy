"""修的模块的几样机械活(annotation-fix skill):开工时认清在哪、修完把最新的工作分支合进来、推到远端。

    uv run python .claude/skills/annotation-fix/scripts/fix.py start --rounds-dir <轮次目录> --run <编号>
    uv run python .claude/skills/annotation-fix/scripts/fix.py sync  --rounds-dir <轮次目录> --run <编号>
    uv run python .claude/skills/annotation-fix/scripts/fix.py push  --rounds-dir <轮次目录> --run <编号>

都在修的 worktree 里跑(当前目录所在的仓库);<编号> 是修的运行编号,运行记录(path2_web/annotation/fix_run.py)在
<轮次目录>/_tool_bugs/fix_runs/<编号>.json,修的分支与工作分支从它读。

start:核对环境里有修的运行的标记、当前检出的是修的分支(不是就以 1 退出:不在修的运行里);从远端取修的分支(另一台机器推过的),远端比本机新就合进来(合不进照本机的走,
  打印一句);没修完的条目在修的分支上还挂着没合进工作分支的旧提交的(上次合并脚本合不进他的工作分支、记成修不了的
  那几条),在修的分支上 git revert 撤掉、打印出来(重修从干净的地方起,免得新旧两个提交下次一起被挑出来);打印修之前
  的提交(这一次的起点)、工作分支、交给找毛病代理的 round 文件(轮次目录里最近交还的那一轮,主目录的绝对路径;一轮都
  没交还过的打印「无」)、没修完的条目数。
sync:把工作分支合进修的分支(交出去之前合进最新的改动再验,spec §5.5)。合进来了新提交的打印「要重验」;合不进的,
  把修的分支上还没合进工作分支的修改提交照先后一条接一条地往工作分支上试合,合不上的在修的分支上 git revert 撤掉、毛病记录
  记成修不了(说明写合进哪个分支时冲突)、打印出来,再合一次;还合不进就放弃这次合并、以 1 退出(这一批这次不交)。
push:把修的分支推到远端 origin(不开 PR);推不上打印原因、以 1 退出(下一次运行再推)。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from path2_web.annotation import fix_run, round_step, tool_bugs, tool_fixes
from path2_web.annotation.store import FIX_RUN_ENV

PUSH_TIMEOUT = 120


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    """在 repo 里跑一条 git(不弹凭据输入);check 为真时出错就带 git 的原话退出。"""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 出错:{r.stderr.strip()}")
    return r


def record(rounds: Path, run_id: str) -> dict:
    """这次修的运行的运行记录;base 只留工作分支名(记录里写的是「分支 提交号」)。"""
    p = tool_bugs.bug_dir(rounds) / fix_run.RUNS_DIR / f"{run_id}.json"
    if not p.is_file():
        raise SystemExit(f"找不到运行记录 {p}:--rounds-dir 与 --run 照给你的话里写的抄")
    rec = json.loads(p.read_text(encoding="utf-8"))
    rec["base"] = str(rec.get("base") or "").split(" ", 1)[0]
    return rec


def latest_handed_back(rounds: Path) -> Path | None:
    """轮次目录里最近交还的那一轮(各 pattern 一起比,按 round 文件名的日期与序号)。"""
    done = [f for d in round_step._pattern_dirs(Path(rounds), None)
            for f in round_step.round_paths(rounds, d.name) if round_step.closing(f) is not None]
    return max(done, key=round_step._round_key, default=None)


def start(repo: Path, rounds: Path, run_id: str) -> list[str]:
    """开工(模块说明 start):返回要打印的几行;不在修的分支上就以 SystemExit 退出。"""
    rec = record(rounds, run_id)
    branch, base = rec["branch"], rec["base"]
    here = tool_bugs.checked_out_branch(repo)
    if here != branch:
        raise SystemExit(f"当前检出的是 {here},不是修的分支 {branch}:不在修的 worktree 里,不修")
    out = []
    if _git(repo, "remote", "get-url", tool_fixes.REMOTE, check=False).returncode == 0:
        f = _git(repo, "fetch", "--quiet", tool_fixes.REMOTE,
                 f"+refs/heads/{branch}:refs/remotes/{tool_fixes.REMOTE}/{branch}", check=False)
        remote = f"{tool_fixes.REMOTE}/{branch}"
        if f.returncode != 0 and "couldn't find remote ref" not in f.stderr:
            out.append(f"从远端取修的分支没取到,照本机的走:{f.stderr.strip()[:200]}")
        elif f.returncode == 0 and _git(repo, "merge-base", "--is-ancestor", remote, "HEAD", check=False).returncode:
            m = _git(repo, "merge", "--no-edit", remote, check=False)
            if m.returncode != 0:
                _git(repo, "merge", "--abort", check=False)
                out.append(f"远端的修的分支比本机新、合不进来,照本机的走:{m.stdout.strip()[-200:]}")
            else:
                out.append("远端的修的分支比本机新,已合进来")
    R = latest_handed_back(rounds)
    entries = tool_bugs.open_entries(tool_bugs.read(rounds).entries)
    out += stale(repo, branch, base, {e["id"] for e in entries})
    out += [f"修之前的提交:{_git(repo, 'rev-parse', 'HEAD').stdout.strip()}",
            f"修的分支:{branch};工作分支:{base}",
            f"交给找毛病代理的 round 文件:{R.resolve() if R else '无(一轮都没交还过)'}",
            f"没修完的条目:{len(entries)} 条(他说的在前,tool_bug.py list --open 看)"]
    return out


def stale(repo: Path, branch: str, base: str, open_ids: set) -> list[str]:
    """没修完的条目(open_ids)在修的分支上还挂着、没合进 base 的修改提交,新的先撤(git revert);返回打印的几行。"""
    out = []
    for sha, ids in reversed(tool_fixes.pending_fixes(repo, [branch], head=base)):
        if open_ids & set(ids):
            _git(repo, "revert", "--no-edit", sha)
            out.append(f"撤掉旧提交 {sha[:12]}({'、'.join(ids)} 没修完,重修从干净的地方起)")
    return out


def conflicting(repo: Path, branch: str, base: str) -> list[tuple[str, list[str]]]:
    """修的分支上还没合进 base 的修改提交里,合不进 base 的 [(提交号, 毛病编号)],旧的在前。照合并脚本的先后
    (tool_fixes.apply)一条接一条地试,试合的结果攒在临时提交上、不动任何分支:后一条常接在前一条后面,单独拿去和 base
    试会冲突,那不算合不进。合不上的跳过,接在它后面的也就合不上、一起报。"""
    cur, out = base, []
    for sha, ids in tool_fixes.pending_fixes(repo, [branch], head=base):
        r = _git(repo, "merge-tree", "--write-tree", f"--merge-base={sha}^", cur, sha, check=False)
        if r.returncode == 1:
            out.append((sha, ids))
            continue
        if r.returncode != 0:                  # 不是冲突,是 git 自己出错:不能当成合不进去撤它
            raise SystemExit(f"试合 {sha[:12]} 出错:{r.stderr.strip()}")
        cur = _git(repo, "commit-tree", r.stdout.split()[0], "-p", cur, "-m", f"试合 {sha[:12]}").stdout.strip()
    return out


def sync(repo: Path, rounds: Path, run_id: str, machine: str) -> tuple[int, list[str]]:
    """把工作分支合进修的分支(模块说明 sync):返回(退出码, 要打印的几行)。"""
    rec = record(rounds, run_id)
    branch, base = rec["branch"], rec["base"]
    before = _git(repo, "rev-parse", "HEAD").stdout.strip()
    m = _git(repo, "merge", "--no-edit", base, check=False)
    if m.returncode == 0:
        new = _git(repo, "rev-list", "--count", f"{before}..HEAD").stdout.strip()
        return 0, ([f"工作分支 {base} 合进来了({new} 个新提交):要重验(全量测试、重放)"] if new != "0"
                   else [f"工作分支 {base} 没有新的,不用重验"])
    _git(repo, "merge", "--abort", check=False)
    out = []
    for sha, ids in reversed(conflicting(repo, branch, base)):
        _git(repo, "revert", "--no-edit", sha)
        for bid in ids:
            tool_bugs.update(rounds, bid, machine=machine, status=tool_bugs.UNFIXABLE,
                             note=f"合进工作分支 {base} 时冲突,已在修的分支上撤掉(提交 {sha[:12]})",
                             summary="这处修改和你后来的改动冲突,这次没合进来,下次重修")
            out.append(f"合不进的:{bid}(提交 {sha[:12]} 已撤掉,记成修不了)")
    mid = _git(repo, "rev-parse", "HEAD").stdout.strip()
    m = _git(repo, "merge", "--no-edit", base, check=False)
    if m.returncode != 0:
        _git(repo, "merge", "--abort", check=False)
        return 1, out + [f"撤掉冲突的修改后还是合不进工作分支 {base}:这一批这次不交,{m.stdout.strip()[-300:]}"]
    new = _git(repo, "rev-list", "--count", f"{mid}..HEAD").stdout.strip()
    return 0, out + [f"工作分支 {base} 合进来了({new} 个新提交):要重验(全量测试、重放)"]


def push(repo: Path, rounds: Path, run_id: str) -> tuple[int, str]:
    """把修的分支推到远端(模块说明 push):返回(退出码, 一句结果)。"""
    branch = record(rounds, run_id)["branch"]
    try:
        r = subprocess.run(["git", "-C", str(repo), "push", "--quiet", tool_fixes.REMOTE, f"{branch}:{branch}"],
                           capture_output=True, text=True, timeout=PUSH_TIMEOUT,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        return 1, f"推修的分支超时({PUSH_TIMEOUT} 秒),下一次运行再推"
    if r.returncode != 0:
        return 1, f"推修的分支没推上,下一次运行再推:{r.stderr.strip()[-300:]}"
    return 0, f"修的分支 {branch} 已推到 {tool_fixes.REMOTE}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="修的模块:开工、合进最新的工作分支、推到远端")
    ap.add_argument("cmd", choices=("start", "sync", "push"))
    ap.add_argument("--rounds-dir", required=True, help="给你的话里写的轮次目录")
    ap.add_argument("--run", required=True, help="修的运行编号")
    a = ap.parse_args(argv)
    repo = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    rounds = Path(a.rounds_dir)
    if a.cmd == "start":
        if not os.environ.get(FIX_RUN_ENV):
            print("不在修的运行里(环境里没有修的运行的标记):不修")
            return 1
        print("\n".join(start(repo, rounds, a.run)))
        return 0
    if a.cmd == "sync":
        from path2_web.config import load_config, machine_name
        code, lines = sync(repo, rounds, a.run, machine_name(load_config()))
        print("\n".join(lines))
        return code
    code, line = push(repo, rounds, a.run)
    print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
