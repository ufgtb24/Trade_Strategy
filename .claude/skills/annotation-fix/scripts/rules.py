"""数规则总量、认会拦人的检查(spec §5.7;D25 怎样数,D26 检查分两种)。

    uv run python .claude/skills/annotation-fix/scripts/rules.py count [--rev <提交>]

--rev 不给就数当前工作目录(含没提交的改动);给了按那个提交里的文件内容数(git show,不导入、不检出)。
只用标准库。

规则总量(D25)
-------------
总量 = skill 文字的字数 + 会拦人的检查道数。
- skill 文字:annotation-round 的 SKILL.md、references/ 下的说明,和它派的代理定义(.claude/agents/ 下名字在这些文字里
  出现过的那几份)。字数 = 去掉空白后的字符数。
- 会拦人的检查:标着 form 或 verdict 的函数各算一道(下一节);标 none 的不算。

上限(LIMIT)
-----------
总量有一个上限,谁改都算:超过了 count 以 1 退出,合不进来,
tests/path2_web/test_annotation_check_kinds.py 也不过,提示里写明怎么办(over_limit)。上限是一批整理做完时的总量、不留余量,
要加一句就先删并一句;提高它要用户同意。

检查分两种(D26)与标记
----------------------
每道会拦人的检查在代码里标明它管什么:在函数的 def(有装饰器的在第一个装饰器)上一行写一行注释——
    # check: form        管「给他看的东西长什么样」:有没有内部词、该有的几块在不在、格式、长短
    # check: verdict     管「记下什么、判成什么」:算不算改好、哪句是他说的哪句是 skill 判的、哪句盖掉哪句、
                         交给他的事实对不对、账本与标注里存什么
    # check: none — <为什么>   这个函数会拒、会报问题,但不是规矩(如 git 命令失败)
拿不准的标 verdict。管 form 的可以改、放宽(放宽要重放证明过去拦下的照样拦下);管 verdict 的,改它拦什么要先问他,只有它
自己的崩溃与读错格式可以直接修。

哪些函数算会拦人的检查(找它们不看标记,所以没标的找得出来):工具代码(TOOL_GLOBS,去掉 EXCLUDE)里的函数,
它自己的函数体(不算里面再定义的函数)里
- raise 了拒绝类的异常(REFUSALS:Refused、SecondTime、LedgerError、BatchRejected),或
- 往某个结果的 problems 里加东西(`x.problems += …`、`x.problems.append(…)`、`.extend(…)`),或
- 名字里带 problem(各项检查的写法:`_xxx_problems` 返回问题清单)。
有的检查是被别处的检查调用的判断函数(如查内部词的 internal_words.find),它自己不拒、找不出来:这种照样标上,标了
就算一道。tests/path2_web/test_annotation_check_kinds.py 核找得出来的每个都带标记;新加的检查不标,那个测试不过。
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

TOOL_GLOBS = ("path2_web/annotation/*.py", "path2_web/*.py", ".claude/skills/annotation-round/scripts/*.py")
EXCLUDE = {
    ".claude/skills/annotation-round/scripts/replay.py": "重放是修工具时自验用的,它的拒绝不拦会话、也不拦他",
}
SKILL_DIR = ".claude/skills/annotation-round"
AGENTS_DIR = ".claude/agents"
REFUSALS = ("Refused", "SecondTime", "LedgerError", "BatchRejected")
KINDS = ("form", "verdict", "none")
LIMIT = 62122     # 规则总量的上限(模块说明「上限」),在用户 2026-12-19 点头整理后的数上只调低过:调低随时可以;要高过它,哪怕十几个字,先问他
MARK_RE = re.compile(r"^\s*#\s*check:\s*(form|verdict|none)\b(.*)$")


@dataclass
class Check:
    """一道检查:path 相对仓库根;name 是函数名(类里的写成 类.函数);start 是行号(标记那一行;没标的是 def 或
    第一个装饰器);kind 是标记(form / verdict / none),没标为 None;note 是标记后面写的为什么。"""
    path: str
    name: str
    start: int
    kind: Optional[str]
    note: str = ""


@dataclass
class Count:
    chars: int
    form: int
    verdict: int
    none: int
    unmarked: list
    files: list

    @property
    def checks(self) -> int:
        return self.form + self.verdict

    @property
    def total(self) -> int:
        return self.chars + self.checks


# ───────────────────────── 读文件(工作目录或某个提交) ─────────────────────────
def repo_root(start: Path) -> Path:
    out = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"不在 git 仓库里:{start}")
    return Path(out.stdout.strip())


class Source:
    """一份代码:rev 为 None 时是工作目录现在的样子(含没提交的改动、没跟踪的新文件),否则是那个提交(或 git 的 tree)。"""

    def __init__(self, root: Path, rev: Optional[str] = None):
        self.root, self.rev = root, rev
        if rev is not None:
            r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", f"{rev}^{{tree}}"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit(f"认不出提交 {rev}")
            self.rev = r.stdout.strip()

    def paths(self, pattern: str) -> list[str]:
        """匹配 pattern(相对仓库根,* 不跨目录)的文件。"""
        if self.rev is None:
            return sorted(str(p.relative_to(self.root)) for p in self.root.glob(pattern) if p.is_file())
        out = subprocess.run(["git", "-C", str(self.root), "ls-tree", "-r", "--name-only", self.rev],
                             capture_output=True, text=True, check=True).stdout.splitlines()
        return sorted(p for p in out if fnmatch.fnmatch(p, pattern) and "/" not in p[len(pattern.rsplit("/", 1)[0]) + 1:])

    def read(self, path: str) -> Optional[str]:
        if self.rev is None:
            p = self.root / path
            return p.read_text(encoding="utf-8") if p.is_file() else None
        r = subprocess.run(["git", "-C", str(self.root), "show", f"{self.rev}:{path}"], capture_output=True)
        return r.stdout.decode("utf-8") if r.returncode == 0 else None


def tool_files(src: Source) -> list[str]:
    return [p for g in TOOL_GLOBS for p in src.paths(g) if p not in EXCLUDE]


def skill_files(src: Source) -> list[str]:
    """skill 文字:SKILL.md、references/*.md,加名字在它们里面出现过的代理定义。"""
    texts = [f"{SKILL_DIR}/SKILL.md", *src.paths(f"{SKILL_DIR}/references/*.md")]
    body = "\n".join(src.read(p) or "" for p in texts)
    agents = [p for p in src.paths(f"{AGENTS_DIR}/*.md") if Path(p).stem in body]
    return [p for p in texts + agents if src.read(p) is not None]


def chars(text: str) -> int:
    return len(re.sub(r"\s", "", text))


# ───────────────────────── 找检查 ─────────────────────────
def _own_nodes(fn):
    """函数自己的函数体里的节点(不进里面再定义的函数、类、lambda)。"""
    stack = list(fn.body)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            continue
        yield n
        stack.extend(ast.iter_child_nodes(n))


def _exc_name(node) -> Optional[str]:
    c = node.func if isinstance(node, ast.Call) else node
    return c.attr if isinstance(c, ast.Attribute) else getattr(c, "id", None)


def _adds_problems(n) -> bool:
    if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Attribute) and n.target.attr == "problems":
        return True
    return (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("append", "extend")
            and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == "problems")


def is_check(fn) -> bool:
    """按规则找得出来的检查(模块说明)。"""
    if "problem" in fn.name:
        return True
    for n in _own_nodes(fn):
        if isinstance(n, ast.Raise) and n.exc is not None and _exc_name(n.exc) in REFUSALS:
            return True
        if _adds_problems(n):
            return True
    return False


def find_checks(text: str, path: str) -> list[Check]:
    """一个文件里的检查:找得出来的,加标了记号的(两者的并)。读不懂的文件整个报成一条没标的,免得漏数。"""
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        return [Check(path, f"<读不懂:{e.msg}>", e.lineno or 1, None)]
    lines = text.splitlines()
    out = []

    def visit(body, prefix: str):
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                top = min([node.lineno] + [d.lineno for d in node.decorator_list])
                m = MARK_RE.match(lines[top - 2]) if top >= 2 else None
                if m or is_check(node):
                    out.append(Check(path, prefix + node.name, top - (1 if m else 0),
                                     m.group(1) if m else None, m.group(2).strip(" —-:") if m else ""))
                visit(node.body, f"{prefix}{node.name}.")

    visit(tree.body, "")
    return out


def all_checks(src: Source) -> list[Check]:
    out = []
    for p in tool_files(src):
        text = src.read(p)
        if text is not None:
            out += find_checks(text, p)
    return out


def count(src: Source) -> Count:
    """src 那份代码的规则总量(模块说明「规则总量」):skill 文字字数,各种标记的检查道数,没标的检查。"""
    checks = all_checks(src)
    files = skill_files(src)
    return Count(chars=sum(chars(src.read(p) or "") for p in files),
                 form=sum(c.kind == "form" for c in checks), verdict=sum(c.kind == "verdict" for c in checks),
                 none=sum(c.kind == "none" for c in checks),
                 unmarked=[f"{c.path}:{c.start} {c.name}" for c in checks if c.kind is None], files=files)


def over_limit(c: Count) -> Optional[str]:
    """总量超过上限时,给改规则的会话看的一段:超了多少、怎么办;没超为 None。"""
    if c.total <= LIMIT:
        return None
    return (f"annotation-round 的规则总量 {c.total},超过上限 {LIMIT} 共 {c.total - LIMIT}(字数加会拦人的检查道数)。照次序:\n"
            "1. 这次加的能不能改成命令当场打印的提醒或检查:能就改,文字删掉。\n"
            "2. 删、并意思重复或过时的旧文字,把多出来的抵掉。\n"
            "3. 抵不掉:这次先不加,把要加的原文、差多少字告诉用户(做实施票的写进完成记录、报给调度)。通盘整理是单独一件事,"
            "请他打 `/slim-rules`;整理完把 LIMIT 调低到新的总量。\n"
            "提高 LIMIT 要用户同意:先告诉他要加的是什么、为什么抵不掉,他同意了再改。")


# ───────────────────────── 命令行 ─────────────────────────
def _line(c: Count) -> str:
    return (f"规则总量 {c.total} = skill 文字 {c.chars} 字 + 会拦人的检查 {c.checks} 道"
            f"(长什么样 {c.form}、判成什么 {c.verdict};不算的 {c.none})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="数规则总量、认会拦人的检查")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("count")
    p.add_argument("--rev", help="数这个提交(缺省当前工作目录,含没提交的改动)")
    a = ap.parse_args(argv)
    c = count(Source(repo_root(Path.cwd()), a.rev))
    over = over_limit(c)
    print(_line(c) + ("" if over else f";上限 {LIMIT},还能加 {LIMIT - c.total}"))
    if over:
        print(over)
    for u in c.unmarked:
        print(f"没标分类的检查:{u}")
    return 1 if c.unmarked or over else 0


if __name__ == "__main__":
    raise SystemExit(main())
