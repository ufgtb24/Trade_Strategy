"""数规则总量、认会拦人的检查(spec §5.7;D25 怎样数,D26 检查分两种)。修的模块每修一条,修前修后各数一次。

    uv run python .claude/skills/annotation-fix/scripts/rules.py count [--rev <提交>]
    uv run python .claude/skills/annotation-fix/scripts/rules.py compare <修之前的提交> [--rev <修之后>]
    uv run python .claude/skills/annotation-fix/scripts/rules.py touched <修之前的提交> [--rev <修之后>]

--rev 不给就数当前工作目录(含没提交的改动);给了按那个提交里的文件内容数(git show,不导入、不检出),所以修之前
的提交也数得了。只用标准库。

规则总量(D25)
-------------
总量 = skill 文字的字数 + 会拦人的检查道数。
- skill 文字:annotation-round 的 SKILL.md、references/ 下的说明,和它派的代理定义(.claude/agents/ 下名字在这些文字里
  出现过的那几份)。字数 = 去掉空白后的字符数。
- 会拦人的检查:标着 form 或 verdict 的函数各算一道(下一节);标 none 的不算。
修之后的总量比修之前大,就是净增(compare 报「净增」,以 1 退出)。

上限(LIMIT)
-----------
compare 只管后台修的每一条;平时的会话改规则也会往上加,所以总量另有一个上限,谁改都算:超过了 count 以 1 退出,全量里的
tests/path2_web/test_annotation_check_kinds.py 不过,提示里写明怎么办(over_limit)。上限是一批整理做完时的总量、不留余量,
要加一句就先删并一句;提高它要用户同意。

检查分两种(D26)与标记
----------------------
每道会拦人的检查在代码里标明它管什么:在函数的 def(有装饰器的在第一个装饰器)上一行写一行注释——
    # check: form        管「给他看的东西长什么样」:有没有内部词、该有的几块在不在、格式、长短
    # check: verdict     管「记下什么、判成什么」:算不算改好、哪句是他说的哪句是 skill 判的、哪句盖掉哪句、
                         交给他的事实对不对、账本与标注里存什么
    # check: none — <为什么>   这个函数会拒、会报问题,但不是规矩(如 git 命令失败)
拿不准的标 verdict:标错成 form,修的运行就会自动放宽它,正是要防的。管 form 的,修的模块可以自动改、放宽(放宽要
重放证明过去拦下的照样拦下);管 verdict 的,改它拦什么一律改成问他,只修它自己的崩溃与读错格式(annotation-fix skill)。

哪些函数算会拦人的检查(找它们不看标记,所以没标的找得出来):工具代码(TOOL_GLOBS,去掉 EXCLUDE)里的函数,
它自己的函数体(不算里面再定义的函数)里
- raise 了拒绝类的异常(REFUSALS:Refused、SecondTime、LedgerError、BatchRejected、FixRunRefused、Stop),或
- 往某个结果的 problems 里加东西(`x.problems += …`、`x.problems.append(…)`、`.extend(…)`),或
- 名字里带 problem(各项检查的写法:`_xxx_problems` 返回问题清单)。
有的检查是被别处的检查调用的判断函数(如查内部词的 internal_words.find),它自己不拒、找不出来:这种照样标上,标了
就算一道。tests/path2_web/test_annotation_check_kinds.py 核找得出来的每个都带标记;新加的检查不标,那个测试不过。

touched:修之前、修之后两份代码的差异碰到了哪几道检查(改动的行落在函数的行范围里;删掉的按修之前的范围认,新加的
按修之后的),各是哪种。给修的模块与独立审查看「动没动到判成什么那种检查」。修之前就有的检查,种类按修之前的标记
报;标记改了的(改标记就是改它受哪种待遇)另写「标记改了:旧→新」,种类取两者里待遇更严的;修之前没标、这次补上
的不算改了。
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
    ".claude/skills/annotation-round/scripts/replay.py": "重放是修的模块自验用的工具,它的拒绝不拦会话、也不拦他",
}
SKILL_DIR = ".claude/skills/annotation-round"
AGENTS_DIR = ".claude/agents"
REFUSALS = ("Refused", "SecondTime", "LedgerError", "BatchRejected", "FixRunRefused", "Stop")
KINDS = ("form", "verdict", "none")
LIMIT = 62186     # 规则总量的上限(模块说明「上限」),在用户 2026-12-19 点头整理后的数上只调低过:调低随时可以;要高过它,哪怕十几个字,先问他
MARK_RE = re.compile(r"^\s*#\s*check:\s*(form|verdict|none)\b(.*)$")


@dataclass
class Check:
    """一道检查:path 相对仓库根;name 是函数名(类里的写成 类.函数);start、end 是行号范围(含装饰器与标记那一行);
    kind 是标记(form / verdict / none),没标为 None;found 为真表示按规则找得出来(不是只靠标记认的)。"""
    path: str
    name: str
    start: int
    end: int
    kind: Optional[str]
    found: bool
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
    """一份代码:rev 为 None 时是工作目录现在的样子(含没提交的改动、没跟踪的新文件),否则是那个提交。"""

    def __init__(self, root: Path, rev: Optional[str] = None):
        self.root, self.rev = root, rev
        if rev is not None:
            r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", f"{rev}^{{commit}}"],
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
        return [Check(path, f"<读不懂:{e.msg}>", e.lineno or 1, e.lineno or 1, None, True)]
    lines = text.splitlines()
    out = []

    def visit(body, prefix: str):
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                top = min([node.lineno] + [d.lineno for d in node.decorator_list])
                m = MARK_RE.match(lines[top - 2]) if top >= 2 else None
                found = is_check(node)
                if found or m:
                    out.append(Check(path, prefix + node.name, top - (1 if m else 0), node.end_lineno,
                                     m.group(1) if m else None, found, (m.group(2).strip(" —-:") if m else "")))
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


# ───────────────────────── 改动碰到哪几道 ─────────────────────────
_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _hunks(root: Path, base: str, rev: Optional[str], path: str) -> tuple[list, list]:
    """git diff 的改动行:(修之前删掉 / 改掉的行号, 修之后加上的行号)。"""
    args = ["git", "-C", str(root), "diff", "--unified=0", base] + ([rev] if rev else []) + ["--", path]
    out = subprocess.run(args, capture_output=True, text=True).stdout
    old, new = [], []
    for ln in out.splitlines():
        m = _HUNK.match(ln)
        if m:
            a, na, b, nb = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
            old += range(a, a + na)     # 只加行时 na 为 0:加进函数里的行由修之后的范围认
            new += range(b, b + nb)
    return old, new


def touched(root: Path, base: str, rev: Optional[str] = None) -> list[Check]:
    """修之前(base)到修之后(rev,缺省工作目录)的改动碰到的检查;同一道只列一次。修之前就有的按修之前的标记报,标记
    改了的另写一句、种类取待遇更严的(STRICT);修之后才有的按修之后的。"""
    before, after = Source(root, base), Source(root, rev)
    changed = subprocess.run(["git", "-C", str(root), "diff", "--name-only", before.rev] + ([after.rev] if rev else []),
                             capture_output=True, text=True).stdout.splitlines()
    if rev is None:
        changed += subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard"],
                                  capture_output=True, text=True).stdout.splitlines()
    tools = set(tool_files(before)) | set(tool_files(after))
    hit: dict = {}
    for path in sorted(set(changed) & tools):
        old_lines, new_lines = _hunks(root, before.rev, after.rev if rev else None, path)
        t_old, t_new = before.read(path), after.read(path)
        new_checks = find_checks(t_new, path) if t_new is not None else []
        if t_new is not None and t_old is None:
            new_lines = list(range(1, len(t_new.splitlines()) + 1))
        for c in new_checks:
            if any(c.start <= n <= c.end for n in new_lines):
                hit[(path, c.name)] = c
        if t_old is not None:
            kinds_now = {c.name: c for c in new_checks}
            for c in find_checks(t_old, path):
                now = kinds_now.get(c.name)
                if (path, c.name) in hit:
                    hit[(path, c.name)] = _as_before(c, now)
                elif any(c.start <= n <= c.end for n in old_lines):
                    hit[(path, c.name)] = _as_before(c, now) if now is not None else Check(
                        c.path, c.name, c.start, c.end, c.kind, c.found, "修之后没有了")
    return list(hit.values())


STRICT = {"none": 0, "form": 1, None: 2, "verdict": 3}     # 待遇从松到严:没标的当拿不准,仅次于 verdict


def _as_before(old: Check, now: Check) -> Check:
    """修之前就有的检查:行范围用修之后的,种类按修之前的标记;标记改了的写明、种类取待遇更严的。修之前没标的
    (补标记)不算改了,照修之后的报。"""
    if old.kind is None or old.kind == now.kind:
        return now
    kind = max(old.kind, now.kind, key=lambda k: STRICT[k])
    return Check(now.path, now.name, now.start, now.end, kind, now.found or old.found,
                 f"标记改了:{old.kind or '没标'}→{now.kind or '没标'}")


# ───────────────────────── 命令行 ─────────────────────────
def _line(c: Count) -> str:
    return (f"规则总量 {c.total} = skill 文字 {c.chars} 字 + 会拦人的检查 {c.checks} 道"
            f"(长什么样 {c.form}、判成什么 {c.verdict};不算的 {c.none})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="数规则总量、认会拦人的检查")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("count", "compare", "touched"):
        p = sub.add_parser(name)
        if name != "count":
            p.add_argument("base", help="修之前的提交")
        p.add_argument("--rev", help="数这个提交(缺省当前工作目录,含没提交的改动)")
    a = ap.parse_args(argv)
    root = repo_root(Path.cwd())
    if a.cmd == "count":
        c = count(Source(root, a.rev))
        over = over_limit(c)
        print(_line(c) + ("" if over else f";上限 {LIMIT},还能加 {LIMIT - c.total}"))
        if over:
            print(over)
        for u in c.unmarked:
            print(f"没标分类的检查:{u}")
        return 1 if c.unmarked or over else 0
    if a.cmd == "compare":
        x, y = count(Source(root, a.base)), count(Source(root, a.rev))
        grew = y.total > x.total
        print(f"修之前:{_line(x)}")
        print(f"修之后:{_line(y)}")
        print(f"{'净增' if grew else '不增'}:总量 {y.total - x.total:+d}(字 {y.chars - x.chars:+d},"
              f"检查 {y.checks - x.checks:+d} 道)")
        for u in y.unmarked:
            print(f"没标分类的检查:{u}")
        return 1 if grew or y.unmarked else 0
    hits = touched(root, a.base, a.rev)
    if not hits:
        print("改动没碰到会拦人的检查")
    for h in hits:
        print(f"{h.path}:{h.start} {h.name}:{h.kind or '没标'}" + (f"({h.note})" if h.note else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
