#!/usr/bin/env python3
"""只读：估算每个会话 / 子代理开局常驻的说明内容 token（中文字 1.15~1.30，其余字符 0.33~0.46，系数取自上一项研究 fit_token_coef.py）。
数据来源：最近一份主会话转录里的 instructions 与 skill_listing 附件（即模型实际收到的文本），外加按需规则文件本身的大小。
用法：python3 resident_cost.py <转录 jsonl>
"""
import json, re, sys, os, glob
cjk = re.compile(r'[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]')
def est(s):
    c = len(cjk.findall(s)); o = len(s) - c
    return c * 1.15 + o * 0.33, c * 1.30 + o * 0.46, len(s)
rows = []
for line in open(sys.argv[1], errors='replace'):
    try: o = json.loads(line)
    except Exception: continue
    if o.get('type') != 'attachment': continue
    a = o['attachment']
    if a.get('type') == 'instructions' and not any(r[0] in ('User', 'Project', 'AutoMem') for r in rows):
        for f in a['files']:
            rows.append((f['type'], f['path'].replace(os.path.expanduser('~'), '~'), *est(f.get('content', ''))))
    if a.get('type') == 'skill_listing' and not any(r[0] == 'SkillListing' for r in rows):
        rows.append(('SkillListing', '(skill 清单)', *est(a.get('content', ''))))
tot = [0, 0, 0]
for r in rows:
    print(f"{r[0]:12s} {r[1][:80]:80s} chars={r[4]:6d} tok≈{r[2]:6.0f}~{r[3]:6.0f}")
    tot = [tot[0] + r[2], tot[1] + r[3], tot[2] + r[4]]
print(f"{'合计':12s} {'':80s} chars={tot[2]:6d} tok≈{tot[0]:6.0f}~{tot[1]:6.0f}")
print('-- 按需（带 paths: 的规则）文件大小')
for p in glob.glob(os.path.expanduser('~/.claude/rules/*.md')) + glob.glob('/home/yu/PycharmProjects/Trade_Strategy/.claude/rules/*.md'):
    s = open(p).read()
    if re.match(r'---\s*\npaths:', s):
        lo, hi, n = est(s); print(f"  {p.replace(os.path.expanduser('~'), '~'):80s} chars={n:6d} tok≈{lo:5.0f}~{hi:5.0f}")
