"""会拦人的检查都标明了自己是哪一种(spec §5.7、D26),规则总量照 D25 数(.claude/skills/annotation-fix/scripts/rules.py)。

第一条测试管以后新加的检查:工具代码里按规则找得出来的检查(raise 拒绝类异常、往结果的 problems 里加、名字带
problem 的函数)每个都要在 def 上一行写 `# check: form | verdict | none — 为什么`。新加了没标,这条测试不过;怎么标
见 rules.py 的模块说明。
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("annotation_fix_rules", ROOT / ".claude/skills/annotation-fix/scripts/rules.py")
rules = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rules
_spec.loader.exec_module(rules)


def test_every_blocking_check_is_marked():
    checks = rules.all_checks(rules.Source(ROOT))
    assert checks, "一道检查都没找到:找检查的规则或工具代码的位置变了"
    unmarked = [f"{c.path}:{c.start} {c.name}" for c in checks if c.kind is None]
    assert not unmarked, ("这几道会拦人的检查没标分类,在 def(或第一个装饰器)上一行写 `# check: form`(管给他看的东西"
                          "长什么样)或 `# check: verdict`(管记下什么、判成什么;拿不准就标它),不是规矩的写 "
                          "`# check: none — 为什么`:\n" + "\n".join(unmarked))
    no_reason = [f"{c.path}:{c.start} {c.name}" for c in checks if c.kind == "none" and not c.note]
    assert not no_reason, "标 none 的要写为什么:\n" + "\n".join(no_reason)


def test_marks_sit_on_functions():
    """标记行下面紧跟着 def 或装饰器;落空的标记(函数挪走了、标记留下)也要清掉,不然数错。"""
    stray = []
    for path in rules.tool_files(rules.Source(ROOT)):
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        for i, ln in enumerate(lines):
            if rules.MARK_RE.match(ln):
                nxt = lines[i + 1].lstrip() if i + 1 < len(lines) else ""
                if not nxt.startswith(("def ", "async def ", "@")):
                    stray.append(f"{path}:{i + 1}")
    assert not stray, "这几行标记下面不是函数:\n" + "\n".join(stray)


def test_rules_stay_under_the_limit():
    """规则总量有上限,谁改都算:后台修的每条由 compare 管,平时的会话改规则由这条管。怎么办写在提示里。"""
    over = rules.over_limit(rules.count(rules.Source(ROOT)))
    assert over is None, over


def test_over_limit_says_what_to_do(monkeypatch):
    c = rules.Count(chars=90, form=5, verdict=5, none=3, unmarked=[], files=[])
    monkeypatch.setattr(rules, "LIMIT", 100)
    assert rules.over_limit(c) is None                      # 正好到上限不算超;标 none 的不算进总量
    monkeypatch.setattr(rules, "LIMIT", 99)
    text = rules.over_limit(c)
    assert "超过上限 99 共 1" in text and "用户同意" in text and "/slim-rules" in text


def test_find_checks_by_rule_and_by_mark():
    text = '''
class Refused(Exception):
    pass


def plain(x):
    return x


# check: verdict
def gate(x):
    if not x:
        raise Refused("不行")


def _shape_problems(v):
    return []


def outer(out):
    def inner():
        raise Refused("里面的不算 outer 的")
    out.problems.append("x")


# check: form
def predicate(text):
    return []
'''
    got = {c.name: (c.kind, c.found) for c in rules.find_checks(text, "m.py")}
    assert got == {"gate": ("verdict", True), "_shape_problems": (None, True), "outer": (None, True),
                   "outer.inner": (None, True), "predicate": ("form", False)}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "r"
    (repo / ".claude/skills/annotation-round/references").mkdir(parents=True)
    (repo / ".claude/agents").mkdir(parents=True)
    (repo / "path2_web/annotation").mkdir(parents=True)
    (repo / ".claude/skills/annotation-round/SKILL.md").write_text("派 annotation-helper 核。\n一条 规矩。\n", encoding="utf-8")
    (repo / ".claude/skills/annotation-round/references/a.md").write_text("说明 甲\n说明 乙\n说明 丙\n", encoding="utf-8")
    (repo / ".claude/agents/annotation-helper.md").write_text("代理\n", encoding="utf-8")
    (repo / ".claude/agents/annotation-other.md").write_text("不算的代理\n", encoding="utf-8")
    (repo / "path2_web/annotation/m.py").write_text(
        "# check: verdict\ndef gate(x):\n    if not x:\n        raise Refused('不行')\n\n\n"
        "# check: form\ndef shape_problems(t):\n    return []\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    return repo


def test_count_compare_and_touched(tmp_path):
    """数:skill 文字(SKILL.md、references、名字出现过的代理)去掉空白的字数 + 标了 form / verdict 的检查道数。
    §5.7 放的例子:加一道检查、删掉三处说明 → 总量减少;拦的例子:SKILL.md 净加一段 → 净增。改动碰到的检查列出种类。"""
    repo = _repo(tmp_path)
    base = _git(repo, "rev-parse", "HEAD")
    c = rules.count(rules.Source(repo, base))
    assert c.chars == len("派annotation-helper核。一条规矩。") + len("说明甲说明乙说明丙") + len("代理")
    assert (c.form, c.verdict, c.checks) == (1, 1, 2) and c.total == c.chars + 2
    # 加一道检查,同时删掉三处说明
    (repo / ".claude/skills/annotation-round/references/a.md").write_text("", encoding="utf-8")
    m = repo / "path2_web/annotation/m.py"
    m.write_text(m.read_text(encoding="utf-8") + "\n\n# check: form\ndef words_problems(t):\n    return []\n",
                 encoding="utf-8")
    after = rules.count(rules.Source(repo))
    assert after.checks == 3 and after.total < c.total
    # 在 SKILL.md 里净加一段
    s = repo / ".claude/skills/annotation-round/SKILL.md"
    s.write_text(s.read_text(encoding="utf-8") + "遇到某种特殊情况时这样那样做。\n", encoding="utf-8")
    (repo / ".claude/skills/annotation-round/references/a.md").write_text("说明 甲\n说明 乙\n说明 丙\n", encoding="utf-8")
    m.write_text(m.read_text(encoding="utf-8").replace("raise Refused('不行')", "raise Refused('还是不行')"),
                 encoding="utf-8")
    assert rules.count(rules.Source(repo)).total > c.total
    hits = {(h.name, h.kind) for h in rules.touched(repo, base)}
    assert hits == {("gate", "verdict"), ("words_problems", "form")}


def test_unmarked_new_check_fails_the_count(tmp_path):
    repo = _repo(tmp_path)
    m = repo / "path2_web/annotation/m.py"
    m.write_text(m.read_text(encoding="utf-8") + "\n\ndef other_problems(t):\n    return []\n", encoding="utf-8")
    c = rules.count(rules.Source(repo))
    assert c.unmarked and "other_problems" in c.unmarked[0]


def test_touched_reports_a_changed_mark_as_before(tmp_path):
    """改已有检查的标记就是改它受哪种待遇:verdict 改标 form(或 none)照修之前的 verdict 报、写明标记改了;
    修之前没标、这次补上的不算改了。"""
    repo = _repo(tmp_path)
    base = _git(repo, "rev-parse", "HEAD")
    m = repo / "path2_web/annotation/m.py"
    m.write_text(m.read_text(encoding="utf-8").replace("# check: verdict\ndef gate", "# check: form\ndef gate"),
                 encoding="utf-8")
    [h] = rules.touched(repo, base)
    assert (h.name, h.kind, h.note) == ("gate", "verdict", "标记改了:verdict→form")
    m.write_text(m.read_text(encoding="utf-8").replace("# check: form\ndef gate", "# check: none — 不是规矩\ndef gate"),
                 encoding="utf-8")
    [h] = rules.touched(repo, base)
    assert (h.kind, h.note) == ("verdict", "标记改了:verdict→none")
    # 修之前没标的,补上标记照修之后的报
    m.write_text(m.read_text(encoding="utf-8").replace("# check: none — 不是规矩\ndef gate", "# check: verdict\ndef gate")
                 + "\n\ndef other_problems(t):\n    return []\n", encoding="utf-8")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "没标的检查")
    base2 = _git(repo, "rev-parse", "HEAD")
    m.write_text(m.read_text(encoding="utf-8").replace("\ndef other_problems", "\n# check: form\ndef other_problems"),
                 encoding="utf-8")
    [h] = rules.touched(repo, base2)
    assert (h.name, h.kind, h.note) == ("other_problems", "form", "")
