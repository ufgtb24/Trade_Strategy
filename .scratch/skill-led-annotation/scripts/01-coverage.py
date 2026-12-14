"""核对附表 1 有没有漏掉的规矩：列出各 md 里没被任何一行的「在哪」范围盖住的非空行（标题行、代码块、表头分隔行不算）。只读。"""
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path('/home/yu/PycharmProjects/Trade_Strategy')
SK = ROOT / '.claude/skills/annotation-round'
HERE = Path(__file__).parent
src = (HERE / '01-rows-skill.md').read_text(encoding='utf-8')
cov = defaultdict(set)
for name, rng in re.findall(r'\{\{([^:}]+):([0-9-]+)\}\}', src):
    a, _, b = rng.partition('-')
    cov[name].update(range(int(a), int(b or a) + 1))
files = [SK / 'SKILL.md'] + sorted((SK / 'references').glob('*.md')) + sorted((ROOT / '.claude/agents').glob('annotation-*.md'))
total = 0
for p in files:
    lines = p.read_text(encoding='utf-8').splitlines()
    fence, miss = False, []
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if s.startswith('```'):
            fence = not fence
            continue
        if fence or not s or s.startswith('#') or re.fullmatch(r'\|[-| ]+\|', s) or s == '---':
            continue
        if i not in cov[p.name]:
            miss.append((i, s[:90]))
    if miss:
        print(f'== {p.name}  没盖住 {len(miss)} 行')
        for i, s in miss:
            print(f'  {i}: {s}')
        total += len(miss)
print('合计没盖住', total)
