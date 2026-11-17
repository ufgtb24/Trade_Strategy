"""把 look.py 的输出（Markdown）里「没成买点的候选」逐行翻成：这一天哪几条条件真的没过。

口径（照 look.py 表头）：普通列 ✗ = 没过；「取反:」列 ✗ = 括号里那片没过 = 整条过了，不带 ✗ 才是整条没过；
同名条件的几列「任一:」只要一列不带 ✗ 整条就过。
用法：python parse_look.py <look 输出文件，或 - 表示读标准输入> <要筛的 step 起止子串，如 'step 2025-03-11～2025-03-17'；
单根阶跃写成 'step 2025-03-14;'>
也可 import：parse(text, needle) → [(当天, {条件名: (过没过, '字段=值, …')})]，条件名去掉 'plateau.' 前缀。
"""
import sys
from collections import OrderedDict


def parse(text: str, needle: str):
    hdr = None
    rows = []
    for line in text.split('\n'):
        if line.startswith('| 事件起止 |'):
            hdr = [c.strip() for c in line.strip('|').split('|')]
            continue
        if not hdr or needle not in line or not line.startswith("| 20"):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        today = cells[1].split('today ')[-1].rstrip(']') if 'today ' in cells[1] else cells[0]
        groups = OrderedDict()
        for i in range(2, len(cells)):
            name, rule = hdr[i].split(':', 1)
            rule = rule.strip()
            x = '✗' in cells[i]
            ok = x if rule.startswith('取反:') else not x
            g = groups.setdefault(name.replace('plateau.', ''),
                                  {'any': rule.startswith('任一:'), 'oks': [], 'vals': []})
            g['oks'].append(ok)
            g['vals'].append(f"{rule.split(' ')[0].replace('取反:', '').replace('任一:', '')}={cells[i].replace(' ✗', '')}")
        rows.append((today, {n: ((any(g['oks']) if g['any'] else all(g['oks'])), ', '.join(g['vals']))
                             for n, g in groups.items()}))
    return rows


def main():
    path, needle = sys.argv[1], sys.argv[2]
    text = sys.stdin.read() if path == '-' else open(path, encoding='utf-8').read()
    for today, conds in parse(text, needle):
        fails = [f"{n}({v})" for n, (ok, v) in conds.items() if not ok]
        print(today, '|', '; '.join(fails) if fails else '全过')


if __name__ == '__main__':
    main()
