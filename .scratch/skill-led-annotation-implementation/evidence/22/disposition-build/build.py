"""生成票 22 的逐条表 ../rule-disposition.md，并逐行核对：
- 改前原文（oldq）在基准提交那份文件的所写行号里找得到；
- 留下的新文字（newq）在当前工作区那份文件里逐字找得到；
- 去向不是「留」的写了理由；留的写了类别字母；判为用户定、又改了形式或删了的写了用意落点；
- 「用户定？」里引的规格行号都在这一行的 grep 命中里。
用法：在任一 worktree 里 python3 build.py（基准提交默认 76943c4e，即票 22 从调度分支切出的那一版）。"""
import os, subprocess, sys, re, json
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ROOT = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
BASE = sys.argv[1] if len(sys.argv) > 1 else '76943c4e'
exec(open('tiers.py', encoding='utf-8').read())   # d = hits.json, tier()
sys.path.insert(0, '.')
from rows import R
REF = '.claude/skills/annotation-round/references/'
FN = {'RF': 'reading-feedback.md', 'LH': 'line-heads.md', 'MB': 'market-behavior.md', 'WA': 'writing-app.md', 'CC': 'cutoff-chart.md'}
OLD = {k: subprocess.run(['git', '-C', ROOT, 'show', f'{BASE}:{REF}{v}'], capture_output=True, text=True, check=True).stdout.split('\n') for k, v in FN.items()}
NEW = {k: open(f'{ROOT}/{REF}{v}', encoding='utf-8').read() for k, v in FN.items()}
phr = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1].split('|') for l in open('phrases.tsv', encoding='utf-8')}
TAG = {'拍板层': '拍', '规格声明': '批', 'agent默认?': '默', '前述': '述', '第16节': '16', 'inline?': '', '否': ''}
def fmt(h): return f"{h['f']}:{h['ln']}{TAG[tier(h['f'], h['ln'], h['lm'])]}{'*' if h['lm'] else ''}"
errs = []
ids = [x['id'] for x in R]
if len(ids) != len(set(ids)): errs.append('编号重复')
if set(ids) != set(phr): errs.append(f'说法表与行不一致：{set(ids) ^ set(phr)}')
for x in R:
    a, _, b = x['ln'].partition('-'); a = int(a); b = int(b or a)
    if x['oldq'] not in '\n'.join(OLD[x['f']][a - 1:b]): errs.append(f"{x['id']} 改前原文不在 {FN[x['f']]}:{x['ln']}")
    if len(x['req']) > 25: errs.append(f"{x['id']} 要求超 25 字")
    if x['disp'] not in ('留', '留·改落点', '删', '随对象消失'): errs.append(f"{x['id']} 去向 {x['disp']}")
    if x['disp'] != '留' and not x['why']: errs.append(f"{x['id']} 缺理由")
    if x['disp'].startswith('留'):
        if not re.search(r'（[A-T]|（照|开头', x['loc']): errs.append(f"{x['id']} 留但没写类别")
        if not x['newq']: errs.append(f"{x['id']} 留但没有引文")
    for q in x['newq']:
        if q not in NEW[x['f']]: errs.append(f"{x['id']} 引文找不到：{q}")
    if x['disp'] != '留' and x['user'] == '—': errs.append(f"{x['id']} 改了或删了却没判用户定")
    if x['user'].startswith('是') and x['disp'] != '留' and x['intent'] == '—': errs.append(f"{x['id']} 用户定但没写用意落点")
    hits = {f"{h['f']}:{h['ln']}" for h in d[x['id']]['hits']}
    for ref in re.findall(r'(?:AP2|FAC|FU):\d+', x['user']):
        if ref not in hits: errs.append(f"{x['id']} 用户定里引的 {ref} 不在命中里")
if errs:
    print('\n'.join(errs)); sys.exit(1)
cnt = {}
for x in R: cnt[x['disp']] = cnt.get(x['disp'], 0) + 1
out = []
out.append(f"基准：旧 = `{BASE}`（票 22 从调度分支切出的那一版）；新 = 本文件所在提交的工作区。逐条表由 `disposition-build/build.py` 生成，生成时逐行核过：改前原文在所写行号、留下的新文字逐字在文件里、「用户定？」里引的规格行号都在这一行的命中里。")
out.append("")
out.append("编号沿用决策期逐条清单的编号（RF、LH、MB、WA、CC），一条里去向不同的拆成带字母后缀的几行，清单里没有的照同样记法补号。grep：每行取第 6 列的说法（`|` 分隔的几个）在三份旧规格（AP2 = `.scratch/annotation-path2/spec.md`，FAC = `.scratch/feedback-atom-concept/spec.md`，FU = `.scratch/feature-unification/spec.md`）里逐行子串查找，等价于 `grep -nF -- '<说法>' <spec>`（`disposition-build/grep_hits.py`，命中存 `hits.json`）。去向不是「留」的行，命中行都读过全行再判是不是他定的；照原样留下的行只列命中、不判。")
out.append("")
out.append("命中后缀（同票 02 的记法，`tiers.py`）：`拍` = AP2 第 1 节拍板层；`批` = FAC、FU「实施决定」里没标 agent 默认的行（两份规格开头写明这些是用户批准过的）；`默` = 实施决定里标了 agent 默认的行；`述` = 实施决定之前的陈述；`16` = FAC 第 16 节（FAC:405 写明只有四条是他批的）；`*` = 行内带「用户定」一类字样。")
out.append("")
out.append("去向：`留` = 原样留下，只补类别字母；`留·改落点` = 规矩留下，指向已删的 checklist.md、report.md、处理清单分段、改版报告、旧步号的说法换成新流程的去处；`随对象消失` = 规矩本身就是旧清单或报告的写法；`删` = 说不出防 SKILL.md「防的错」里哪一类。")
out.append("")
out.append('计数（共 %d 行）：%s。' % (len(R), '、'.join(f'{k} {v}' for k, v in cnt.items())))
out.append("")
head = '| 编号 | 改前位置 | 旧要求 | 去向 | 理由 / 改了什么 | grep 说法 | 三份旧规格命中 | 新位置与类别 | 用户定？ | 他定的用意落在哪 |\n|---|---|---|---|---|---|---|---|---|---|'
cur = None
for x in R:
    if x['f'] != cur:
        cur = x['f']; out.append(f"\n### {FN[cur]}\n"); out.append(head)
    hs = '、'.join(fmt(h) for h in d[x['id']]['hits']) or '无'
    q = '；'.join(f'「{q}」' for q in x['newq'])
    loc = x['loc'] + (f'。引文：{q}' if q else '')
    cell = lambda s: s.replace('|', '／').replace('\n', ' ')
    out.append('| ' + ' | '.join(cell(c) for c in [x['id'], f"{FN[x['f']]}:{x['ln']}", x['req'], x['disp'], x['why'] or '—', '／'.join(phr[x['id']]), hs, loc, x['user'], x['intent']]) + ' |')
open('../rule-disposition.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('ok', len(R), cnt)
