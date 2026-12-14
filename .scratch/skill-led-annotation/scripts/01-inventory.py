"""票 01 的清单：只读，按纯文本扫文件，不 import 项目模块。

输出（打印到 stdout，调用方重定向到 01-inventory.txt）：
1. 每份 md（SKILL.md、references/*.md、两个 agent 定义）的各节：起止行号、字数（去空白后的字符数）。
   SKILL.md 的红线逐条单列。
2. 全部含「用户定」的行（md 与 py）。
3. 代码里的核对与拒写：按固定前缀 grep 的行（scripts/ 与 path2_web/annotation/）。
基准：HEAD（运行时的工作区）。
"""
import re
import sys
from pathlib import Path

ROOT = Path('/home/yu/PycharmProjects/Trade_Strategy')
SK = ROOT / '.claude/skills/annotation-round'
MDS = [SK / 'SKILL.md'] + sorted((SK / 'references').glob('*.md')) + [
    ROOT / '.claude/agents/annotation-fact-check.md',
    ROOT / '.claude/agents/annotation-unjudged-days.md',
]


def nchar(lines):
    return sum(len(re.sub(r'\s', '', l)) for l in lines)


def sections(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    heads = [(i, l) for i, l in enumerate(lines) if re.match(r'^#{1,4} ', l)]
    out = []
    for k, (i, l) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out.append((i + 1, j, l.strip(), nchar(lines[i:j])))
    return lines, out


print('## 1. md 各节（起行-止行  字数  标题）')
total = 0
for p in MDS:
    lines, secs = sections(p)
    t = nchar(lines)
    total += t
    print(f'\n== {p.relative_to(ROOT)}  全文 {t} 字')
    for a, b, h, n in secs:
        print(f'{a:4d}-{b:4d}  {n:6d}  {h}')
    if p.name == 'SKILL.md':
        # 红线逐条
        for i, l in enumerate(lines):
            m = re.match(r'^(\d+)\. \*\*(.+?)\*\*', l)
            if m and 22 <= i + 1 <= 34:
                print(f'      红线 {m.group(1)} 行 {i+1}  {nchar([l])} 字  {m.group(2)}')
print(f'\n全部 md 合计 {total} 字')

print('\n## 2. 含「用户定」的行')
for p in MDS + sorted((SK / 'scripts').glob('*.py')) + sorted((ROOT / 'path2_web/annotation').glob('*.py')):
    for i, l in enumerate(p.read_text(encoding='utf-8').splitlines()):
        if '用户定' in l or '用户选' in l or '用户说' in l:
            s = l.strip()
            # 只截出含关键词的那一小段
            k = max(s.find('用户定'), s.find('用户选'), s.find('用户说'))
            print(f'{p.relative_to(ROOT)}:{i+1}: …{s[max(0,k-90):k+40]}…')

print('\n## 3. 代码里的核对与拒写（固定前缀）')
PAT = re.compile(r"(没通过|没写[：:]|读不出[：:]|定格没做成|结论[：:]|照 SKILL 红线|\bK[1-9]\b|停下告诉用户|问用户[：:]|先修|拦)")
for p in sorted((SK / 'scripts').glob('*.py')) + sorted((ROOT / 'path2_web/annotation').glob('*.py')):
    hits = [(i + 1, l.strip()) for i, l in enumerate(p.read_text(encoding='utf-8').splitlines()) if PAT.search(l)]
    print(f'\n== {p.relative_to(ROOT)}  命中 {len(hits)} 行')
    for i, s in hits:
        print(f'{i:5d}: {s[:150]}')
