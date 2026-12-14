"""列出指定行的命中，带层级：拍=AP2 拍板层；批=FAC/FU 实施决定里非 agent 默认；默=实施决定里标 agent 默认；述=实施决定之前；16=FAC 第 16 节；*=行内带用户定字样。用法：python3 show.py ID...（不给 ID 列全部）"""
import os, subprocess, sys, json
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ROOT = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
exec(open('tiers.py', encoding='utf-8').read())
TAG = {'拍板层': '拍', '规格声明': '批', 'agent默认?': '默', '前述': '述', '第16节': '16', 'inline?': '', '否': ''}
def fmt(h):
    return f"{h['f']}:{h['ln']}{TAG[tier(h['f'], h['ln'], h['lm'])]}{'*' if h['lm'] else ''}"
ids = sys.argv[1:] or list(d)
for i in ids:
    print(i, '、'.join(fmt(h) for h in d[i]['hits']) or '无')
