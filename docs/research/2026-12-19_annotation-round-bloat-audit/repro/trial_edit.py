"""在一份临时副本上试两处代码改动,不碰正式文件。副本这样做(<C> 是 scratchpad 里的空目录):

    git archive 6086f01b path2 path2_apps path2_web tests configs pyproject.toml .claude scripts | tar -x -C <C>
    ln -s $PWD/datasets <C>/datasets
    .venv/bin/python <本文件> <C>
    cd <C> && PYTHONPATH=<C> <仓库>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/path2_web tests/path2 tests/path2_apps \
        --ignore tests/path2_web/test_annotation_ledger_legacy.py      # 再对一份没改过的副本跑同一条,比失败名单

① 删掉 ledger_legacy.py 里非测试代码到不了的函数(legacy_dead.py 给的名单);② 节点、边只能按名字传,否定边间隔写反就报。
2026-12-19 跑的结果:没改的副本 11 个失败(副本不是 git 仓库、缺别的数据),改后多 6 个,全来自 ①:5 个是测试借旧写法造样例或测旧写法,
1 个是函数删了、上面的 `# check:` 记号没跟着删。② 一个都没多。
test_annotation_ledger_legacy.py 单独跑:198 例坏 178 例;86 个测试函数里 35 个只碰删掉的、30 个既碰删掉的也碰还在用的读函数、21 个两者都不直接碰或只碰读函数。"""
import ast
import re
import subprocess
import sys
from pathlib import Path

C = Path(sys.argv[1])
out = subprocess.run([sys.executable, str(Path(__file__).with_name("legacy_dead.py"))], capture_output=True, text=True, check=True).stdout
dead = set(ast.literal_eval(next(l for l in out.splitlines() if l.startswith("到不了的:")).split(":", 1)[1].strip()))

p = C / "path2_web/annotation/ledger_legacy.py"
src = p.read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
fns = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in dead]
for n in sorted(fns, key=lambda n: -n.lineno):
    del lines[min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1:n.end_lineno]
p.write_text("".join(lines), encoding="utf-8")
print("ledger_legacy.py:", len(src.splitlines()), "→", len(lines), "行")

p = C / "path2/dag/nodes.py"
s = p.read_text(encoding="utf-8")
s = s.replace("    event_cls: Optional[type] = None\n    produced_by", "    _: KW_ONLY\n    event_cls: Optional[type] = None\n    produced_by", 1)
p.write_text(s.replace("from dataclasses import ", "from dataclasses import KW_ONLY, ", 1), encoding="utf-8")

p = C / "path2/dag/edges.py"
s = p.read_text(encoding="utf-8")
for f in ("src_selector", "dst_selector", "anchor_field", "anchor_src_field"):
    s, k = re.subn(rf"(    {f}: Optional\[str\] = field\(default=None, compare=False, hash=False)\)", r"\1, kw_only=True)", s)
    assert k == 1, f
j = s.index("    def satisfies", s.index("class NegationEdge"))
s = s[:j] + ('    def __post_init__(self) -> None:\n        super().__post_init__()\n        if self.min_gap > self.max_gap:\n'
             '            raise ValueError(f"非法 gap 区间 [{self.min_gap},{self.max_gap}]")\n\n') + s[j:]
p.write_text(s, encoding="utf-8")
