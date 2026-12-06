"""票 01:把结论文件各表「在哪」一列里的引用逐个对回源文件(只读)。
- 「`路径:行号` `名字`」「`:行号` `名字`」:那一行(±1 行)要含这个名字;
- 只有行号的:那一行要存在;
- 路径要存在。
在仓库根目录运行: python3 .scratch/feature-unification/scripts/01-check-cites.py
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / ".scratch/feature-unification/research/01-atom-vs-feature-keys-inventory.md"
UI, ANN, SKILL = "path2_web_ui/src/", "path2_web/annotation/", ".claude/skills/annotation-round/"
BASES = {"PA": [UI], "PF": [UI], "B": [ANN], "S": ["", UI, ANN], "C": [""], "R": [SKILL]}
PREFIX = {"skill:": SKILL + "scripts/", "ann:": ANN}
TOKEN = re.compile(r"`([^`]+)`")
PATH_LINE = re.compile(r"^((?:skill:|ann:)?[\w./<>\-]+\.(?:py|ts|vue|md|yaml)):(\d+)$")
ONLY_LINE = re.compile(r"^:(\d+)$")
ONLY_PATH = re.compile(r"^((?:skill:|ann:)?[\w./\-]+\.(?:py|ts|vue|md|yaml))$")
NAME = re.compile(r"^[A-Za-z_][\w.]*(\([\w]*\))?$")


def resolve(raw: str, bases: list[str]) -> Path | None:
    for pre, real in PREFIX.items():
        if raw.startswith(pre):
            p = ROOT / (real + raw[len(pre):])
            return p if p.is_file() else None
    for b in bases:
        p = ROOT / (b + raw)
        if p.is_file():
            return p
    return None


def main() -> None:
    ok = bad = bare = 0
    cache: dict[Path, list[str]] = {}
    for row in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ((PA|PF|B|S|C|R)-\d+) \|([^|]*)\|", row)
        if not m:
            continue
        rid, tab, cell = m.group(1), m.group(2), m.group(3)
        cur: Path | None = None
        toks = TOKEN.findall(cell)
        for i, tok in enumerate(toks):
            pl, ol, op = PATH_LINE.match(tok), ONLY_LINE.match(tok), ONLY_PATH.match(tok)
            if op:
                cur = resolve(op.group(1), BASES[tab])
                if cur is None:
                    bad += 1
                    print(f"{rid}: 找不到文件 {tok}")
                continue
            if pl:
                cur = resolve(pl.group(1), BASES[tab])
                if cur is None:
                    bad += 1
                    print(f"{rid}: 找不到文件 {tok}")
                    continue
                n = int(pl.group(2))
            elif ol:
                n = int(ol.group(1))
                if cur is None:
                    bad += 1
                    print(f"{rid}: {tok} 前面没有文件")
                    continue
            else:
                continue
            lines = cache.setdefault(cur, cur.read_text(encoding="utf-8").splitlines())
            if not 1 <= n <= len(lines):
                bad += 1
                print(f"{rid}: {cur.relative_to(ROOT)}:{n} 超出文件行数 {len(lines)}")
                continue
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            # 紧跟着的反引号是名字(不是另一个行号或路径)时核名字
            if NAME.match(nxt) and f"`{tok}` `{nxt}`" in cell:
                name = nxt.split("(")[0].split(".")[-1]
                near = "\n".join(lines[max(0, n - 2):n + 1])
                if name in near:
                    ok += 1
                else:
                    bad += 1
                    print(f"{rid}: {cur.relative_to(ROOT)}:{n} 那一行没有 {nxt!r}: {lines[n - 1].strip()[:90]}")
            else:
                bare += 1
    print(f"带名字、对上的 {ok} 处;只有行号、行存在的 {bare} 处;对不上的 {bad} 处")


if __name__ == "__main__":
    main()
