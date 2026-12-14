"""数表：读 01-rows-skill.filled.md 与 01-rows-code.md 的主表行，按「谁定的」「防什么」「摆到用户面前」归类计数，
并列出「防什么」以「没写」开头的行号。只读，打印到 stdout。"""
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent


def rows(path, pat):
    out = []
    for l in path.read_text(encoding='utf-8').splitlines():
        if re.match(pat, l):
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            out.append(cells)
    return out


skill = rows(HERE / '01-rows-skill.filled.md', r'^\| (S|RF|LH|CL|LG|BR|DG|RP|RS|PL|CC|AG|MB|WA|FA|UD)\d')
code = rows(HERE / '01-rows-code.md', r'^\| C-[A-N]\d')
report = rows(HERE / '01-rows-code.md', r'^\| R-O\d')
print('skill rows', len(skill), 'code rows', len(code), 'report rows', len(report))


def who(c):
    for k in ('用户定', '用户提出', '审查时', '会话自己加的', '分不清', '见 ', '同 '):
        if c.startswith(k):
            return k.strip()
    return '其他:' + c[:12]


def guard(c):
    if c.startswith('没写自己的理由；上位') or c.startswith('只有上位总理由'):
        return '只有上位总理由'
    if c.startswith('没写'):
        return '没写'
    if c.startswith('见 ') or c.startswith('同 '):
        return '指向别行'
    return '自己的理由'


def show(c):
    for k in ('不摆', '题', '报告', '消息', '操作', '见 ', '防摆'):
        if c.startswith(k):
            return k.strip()
    return '其他:' + c[:10]


for name, rs in (('skill', skill), ('code', code)):
    print(f'\n== {name}')
    print('谁定的', Counter(who(r[4]) for r in rs).most_common())
    print('防什么', Counter(guard(r[3]) for r in rs).most_common())
    print('摆', Counter(show(r[5]) for r in rs).most_common())
    # 混合写法：谁定的一格里同时出现用户定与分不清
    mixed = [r[0] for r in rs if '用户定' in r[4] and r[4] != '用户定']
    print('谁定的一格里提到用户定的行', [r[0] for r in rs if '用户定' in r[4] or '用户提出' in r[4]])
    print('提到审查的行', [r[0] for r in rs if '审查' in r[4]])
    print('会话自己加的', [r[0] for r in rs if '会话自己加的' in r[4]])
    print('没写的行', [r[0] for r in rs if guard(r[3]) == '没写'])
    print('摆到用户面前的行', [r[0] for r in rs if show(r[5]) in ('题', '报告', '消息', '操作')])
tot = sum(int(r[6]) for r in skill if r[6].isdigit())
print('\nskill rows char sum', tot)
