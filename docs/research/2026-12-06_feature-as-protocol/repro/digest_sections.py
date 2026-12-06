"""一次性:量会话每轮读的输入摘要(round_digest)各节有多长,两份:

A. new_step 最近一轮(2026-11-19-1)的真摘要:那时还没有一行一行的写法,反映「旧写法」的一轮。
B. 拿现在的标注模拟「下一轮开头」的摘要:在 scratchpad 里照 freeze 的第一半(revision.start_round,只写 round
   文件)用现在的 app 跑一遍,再出摘要。为了让遗留题、升级两节照常算,把三轮旧的 round 文件、报告、定格前的
   mapping 原样复制到同一个 scratchpad 目录;新一轮定格前的 mapping 用 app 现在的 mapping.yaml 复制。

只读:不写 annotations/、outputs/、path2_apps/;唯一写的是 scratchpad 目录。
用法:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/digest_sections.py <scratchpad 目录>
"""
import re
import shutil
import sys
from pathlib import Path

from path2_web.annotation.revision import round_digest, start_round

REPO = Path(__file__).resolve().parents[4]
ROUNDS = REPO / "outputs/annotation_rounds/new_step"
MAPPING = REPO / "path2_apps/new_step/mapping.yaml"


def sections(text: str) -> list[tuple[str, int]]:
    """按「## 」切节,返回 [(节名, 字数)];开头那段记作「(开头)」。字数 = len(str),含 Markdown 记号。"""
    out, name, buf = [], "(开头)", []
    for line in text.splitlines(keepends=True):
        m = re.match(r"^## (.+)$", line)
        if m:
            out.append((name, sum(len(x) for x in buf)))
            name, buf = m.group(1).strip(), []
        buf.append(line)
    out.append((name, sum(len(x) for x in buf)))
    return out


def report(title: str, text: str) -> None:
    secs = sections(text)
    total = sum(n for _, n in secs)
    print(f"== {title}:共 {total} 字 ==")
    for name, n in secs:
        print(f"  {n:7d}  {n / total * 100:5.1f}%  {name}")
    print()


def main() -> None:
    scratch = Path(sys.argv[1])
    a = round_digest("new_step", ROUNDS / "2026-11-19-1.json")
    report("A. 2026-11-19-1 真摘要", a)

    sim = scratch / "sim_rounds"
    sim.mkdir(parents=True, exist_ok=True)
    for stem in ("2026-11-16-1", "2026-11-16-2", "2026-11-19-1"):
        for suf in (".json", ".report.md", ".mapping-before.yaml", ".plan.md"):
            src = ROUNDS / f"{stem}{suf}"
            if src.exists() and not (sim / src.name).exists():
                shutil.copy2(src, sim / src.name)
    new = sim / "2026-12-06-1.json"
    if not new.exists():
        start_round("new_step", new)
    before = sim / "2026-12-06-1.mapping-before.yaml"
    if not before.exists():
        shutil.copy2(MAPPING, before)
    b = round_digest("new_step", new)
    report("B. 用现在的标注模拟下一轮开头的摘要", b)
    (scratch / "digest_A.md").write_text(a, encoding="utf-8")
    (scratch / "digest_B.md").write_text(b, encoding="utf-8")


if __name__ == "__main__":
    main()
