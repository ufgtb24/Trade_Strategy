"""把各工作稿的表填进研究文件的占位注释。只写研究文件这一处。"""
from pathlib import Path

HERE = Path(__file__).parent
RES = HERE.parent / 'research' / '01-what-each-rule-guards.md'

skill = (HERE / '01-rows-skill.filled.md').read_text(encoding='utf-8')
skill = skill[skill.index('| 编号 |'):]                       # 去掉工作稿开头两段
skill = skill.replace('\n## ', '\n### ')

code = (HERE / '01-rows-code.md').read_text(encoding='utf-8')
a, o, end = code.index('## A.'), code.index('## O.'), code.index('## 计数与拿不准的')
coderows = code[a:o].replace('\n## ', '\n### ')
coderows = '### ' + coderows[3:]
report = code[o:end]
report = report[report.index('\n') + 1:]                         # 去掉 O 节标题，正文留着

derived = (HERE / '01-rows-derived.md').read_text(encoding='utf-8')
derived = derived[derived.index('先交代'):]

piles = (HERE / '01-piles.md').read_text(encoding='utf-8')

text = RES.read_text(encoding='utf-8')
for k, v in (('<!-- PILES -->', piles.strip()), ('<!-- DERIVED -->', derived.strip()),
             ('<!-- SKILLROWS -->', skill.strip()), ('<!-- CODEROWS -->', coderows.strip()),
             ('<!-- REPORTROWS -->', report.strip())):
    assert text.count(k) == 1, k
    text = text.replace(k, v)
RES.write_text(text + '\n', encoding='utf-8')
print(len(text), 'chars;', text.count('\n'), 'lines')
