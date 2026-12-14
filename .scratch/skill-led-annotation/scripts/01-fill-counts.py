"""把 01-rows-skill.md 里的 {{文件:起-止}} 换成那几行去掉空白后的字数，写到 01-rows-skill.filled.md。只读源文件。"""
import re
from pathlib import Path

ROOT = Path('/home/yu/PycharmProjects/Trade_Strategy')
SK = ROOT / '.claude/skills/annotation-round'
HERE = Path(__file__).parent


def locate(name):
    for p in (SK / name, SK / 'references' / name, ROOT / '.claude/agents' / name):
        if p.is_file():
            return p
    raise FileNotFoundError(name)


def count(m):
    name, rng = m.group(1), m.group(2)
    a, _, b = rng.partition('-')
    a, b = int(a), int(b or a)
    lines = locate(name).read_text(encoding='utf-8').splitlines()[a - 1:b]
    return str(sum(len(re.sub(r'\s', '', l)) for l in lines))


src = (HERE / '01-rows-skill.md').read_text(encoding='utf-8')
out = re.sub(r'\{\{([^:}]+):([0-9-]+)\}\}', count, src)
(HERE / '01-rows-skill.filled.md').write_text(out, encoding='utf-8')
rows = [l for l in out.splitlines() if re.match(r'^\| [A-Z]{2}\d', l) or re.match(r'^\| S\d', l)]
print('rows', len(rows), 'leftover placeholders', out.count('{{'))
tot = sum(int(l.rstrip(' |').rsplit('|', 1)[1]) for l in rows)
print('sum chars', tot)
