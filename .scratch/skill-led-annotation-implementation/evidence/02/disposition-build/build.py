import os, subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ROOT = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
import json, re, subprocess, collections, sys
sys.path.insert(0, '.')
from rows import R

W = ROOT
SK = W + '/.claude/skills/annotation-round/'
FILES = {'S': SK + 'SKILL.md', 'RS': SK + 'references/resume.md', 'DG': SK + 'references/digest.md',
         'BR': SK + 'references/between-rounds.md', 'RF': SK + 'references/reading-feedback.md',
         'LH': SK + 'references/line-heads.md', 'WA': SK + 'references/writing-app.md',
         'MB': SK + 'references/market-behavior.md', 'CC': SK + 'references/cutoff-chart.md', 'RM': SK + 'README.md', 'LG': SK + 'references/ledger.md'}
TXT = {k: open(v, encoding='utf-8').read() for k, v in FILES.items()}
FN = {'S':'SKILL.md','RS':'resume.md','DG':'digest.md','BR':'between-rounds.md','RF':'reading-feedback.md','LH':'line-heads.md','WA':'writing-app.md','MB':'market-behavior.md','CC':'cutoff-chart.md','RM':'README.md','LG':'ledger.md'}
OUT = W + '/.scratch/skill-led-annotation-implementation/evidence/02/rule-disposition.md'

exec(open('tiers.py', encoding='utf-8').read())  # 提供 d(hits), L, tier()
phr = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1].split('|') for l in open('phrases.tsv', encoding='utf-8')}

# ---- 断言 ----
exp = [f'S{i:02d}' for i in range(1, 63)] + [f'CL{i:02d}' for i in range(1, 85)] + [f'BR{i:02d}' for i in range(0, 27)] \
    + [f'DG{i:02d}' for i in range(1, 7)] + [f'RP{i:02d}' for i in range(1, 13)] + [f'RS{i:02d}' for i in range(1, 10)] + [f'PL{i:02d}' for i in range(1, 5)]
ids = [x['id'] for x in R]
assert ids == exp, (len(ids), len(exp), [i for i in exp if i not in ids], [i for i in ids if ids.count(i) > 1])
assert len(exp) == 204
assert set(phr) == set(exp)
errs = []
for x in R:
    if len(x['req']) > 25: errs.append(f"{x['id']} req {len(x['req'])}")
    disp = x['disp']
    if not (disp in ('留', '随对象消失', '删') or re.fullmatch(r'归票 \d\d', disp)): errs.append(f"{x['id']} disp {disp}")
    if disp != '留' and not x['why']: errs.append(f"{x['id']} 缺去向理由")
    if disp == '留' and not re.search(r'（(?:照留，)?[A-T]', x['loc']): errs.append(f"{x['id']} 留但没写类别")
    if x['user'].startswith('是') and not x['intent']: errs.append(f"{x['id']} 用户定但第 8 列空")
    if x['gap'] and not x['user'].startswith('是'): errs.append(f"{x['id']} 缺口但不是用户定")
    for k, q in x['quotes']:
        if q not in TXT[k]: errs.append(f"{x['id']} 引文找不到 {k}:{q}")
for x in R:
    if x['user'].startswith('是') and x['disp'] in ('删','随对象消失') and not x['gap'] and not x['quotes'] and '票 09 原文' not in x['intent']:
        errs.append(f"{x['id']} 删/随且用户定但没有新文字引文")
assert not errs, '\n'.join(errs)

head = subprocess.check_output(['git', '-C', W, 'rev-parse', 'HEAD'], text=True).strip()
cnt = collections.Counter('归票' if x['disp'].startswith('归票') else x['disp'] for x in R)
assert sum(cnt.values()) == 204

def hits_cell(rid):
    out = []
    for h in d[rid]['hits']:
        t = tier(h['f'], h['ln'], h['lm'])
        mark = {'拍板层': '拍', '规格声明': '批', '前述': '述', '第16节': '16'}.get(t, '')
        if h['lm']: mark += '*'
        out.append(f"{h['f']}:{h['ln']}{mark}")
    return '、'.join(out) if out else '无'

def esc(s):
    return s.replace('|', '／').replace('\n', ' ')

blocks = [('### SKILL.md（S01～S62）', 'S'), ('### references/checklist.md（CL01～CL84）', 'CL'),
          ('### references/between-rounds.md（BR00～BR26）', 'BR'), ('### references/digest.md（DG）与 report.md（RP）', 'DGRP'),
          ('### references/resume.md（RS）与 pool.md（PL）', 'RSPL')]
def blk(rid):
    p = re.match(r'[A-Z]+', rid).group(0)
    return {'S': 'S', 'CL': 'CL', 'BR': 'BR', 'DG': 'DGRP', 'RP': 'DGRP', 'RS': 'RSPL', 'PL': 'RSPL'}[p]

lines = []
lines.append(f'基准：旧 = `5f115b5d`；新 = 写表时分支 `impl/02-new-skeleton` 的 HEAD `{head}`（读的是工作区文件，写表前 `git status` 干净）。')
lines.append('grep：每个编号取第 5 列的说法（1～5 个；去向不是「留」的 0 命中行都换成规格里的说法补查过，仍 0 命中的写「无」），在三份旧规格里逐行做子串查找，等价于 `grep -nF -- \'<说法>\' <spec>`；命中行整行用正则扫「用户定 / 认 / 选 / 决定 / 批准 / 点头 / 过目 / X-XX 定」一类字样，带字样的行、落在拍板层或实施决定里的行、前后两行带字样的行都整行读过再判；其余命中行（AP2 第 2 节以后、FAC 与 FU 实施决定之外、整行和前后两行都没有字样）按规则判「否」，没有逐行读全文。')
lines.append(f"去向计数（共 204 行）：留 {cnt['留']}、归票 {cnt['归票']}、随对象消失 {cnt['随对象消失']}、删 {cnt['删']}；其中「缺口」{sum(1 for x in R if x['gap'])} 行（合成 2 处，见文末），「用户定？」判为「是」{sum(1 for x in R if x['user'].startswith('是'))} 行、「拿不准」{sum(1 for x in R if x['user'].startswith('拿不准'))} 行。")
lines.append('')
lines.append('读表：')
lines.append('')
lines.append('- 第 6 列命中后缀：`拍` = AP2 第 1 节「拍板层」（AP2 开头写明「同日用户看完第 1 节后批准」「第 2 节起是 cc 的落法」）；`批` = FAC、FU「实施决定」一节里没标 agent 默认的行（两份规格开头写明「实施决定里没标 agent 默认的都是用户批准过的规则」）；`述` = FAC、FU 实施决定之前的问题陈述、方案、用户故事（开头那句没覆盖它们，只作旁证）；`16` = FAC 第 16 节（FAC:405 写明用户只批了票 Answer 四条，其余是会话补的做法）；`*` = 行内带「用户定」一类字样。没有 `拍`、`批`、`*` 的行不算用户定。第 6 列是这几个说法命中的全部行，不等于每行都在讲这条规矩；讲的是不是同一条，看第 7 列。')
lines.append('- 「用户定？」逐句判：一行里有好几个日期时，只认紧跟在这一句后面的那个；AP2 6.13 节标题的「用户定」是排期（先于第二段实施），6.14 节标题的是「定方向，见 1.12」，都不当成逐条用户定；「用户同意」「用户定过的」这类正文不算标记。研究表（`research/01-what-each-rule-guards.md`「谁定的」「补查」）与采用表（`research/spec-adoption.md` 第二节）认出的用户决定作下限，规格里查不到也记「是」并写来源。')
lines.append('- 新文字的类别字母照新 SKILL.md 文末「防的错」；照留的五份说明（reading-feedback、line-heads、market-behavior、writing-app、cutoff-chart）按 SKILL.md「读法规则」「改 app」里指向它们的那一条记类别。第 3 列写去向和理由，第 4 列只在留时写落点，别的去向在这里写已有的部分（「部分已在」「相近」）。')
lines.append('- 「引文：」后面的新文字是逐字摘的（用户定或拿不准的行放第 8 列，其余放第 4 列），生成脚本在 HEAD 的文件里逐个查到过；两列别处「」里的多是节名或带省略的转述。新文字里有的规矩写在照留的说明或旧 ledger.md 里，引文就指那份文件。')
lines.append('')
hdr = '| 编号 | 旧要求（≤25 字） | 去向 | 新文字位置与类别（留时） | grep 说法 | 三份旧规格命中 | 用户定？ | 用户定的用意落在哪 / 缺口 |'
sep = '|---|---|---|---|---|---|---|---|'
for title, key in blocks:
    lines.append(title)
    lines.append('')
    lines.append(hdr); lines.append(sep)
    for x in R:
        if blk(x['id']) != key: continue
        disp = x['disp'] if x['disp'] == '留' else f"{x['disp']}：{x['why']}"
        intent = x['intent'] or '—'
        if x['gap']: intent = '**缺口**：' + intent
        loc = x['loc'] or '—'
        if x['quotes']:
            qs = '引文：' + '；'.join(f"{FN[k]}「{q}」" for k, q in x['quotes'])
            if x['user'].startswith(('是', '拿不准')): intent = intent + '。' + qs
            else: loc = loc + '。' + qs
        cells = [x['id'], x['req'], disp, loc, '／'.join(phr[x['id']]), hits_cell(x['id']), x['user'], intent]
        lines.append('| ' + ' | '.join(esc(c) for c in cells) + ' |')
    lines.append('')

tail=open('tail.md', encoding='utf-8').read().rstrip('\n')
for m in set(re.findall(r'\{\{(AP2|FAC|FU):(\d+)\}\}', tail)):
    tail=tail.replace('{{%s:%s}}'%m, L[m[0]][int(m[1])-1].strip())
assert '{{' not in tail
lines.append(tail)
open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('written', OUT, dict(cnt))
