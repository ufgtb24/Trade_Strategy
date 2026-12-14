"""按「防的错」归堆：每一条「防什么」有出处的行归进一堆（一行一堆），核对没有漏、没有重。
「防什么」以「没写」开头或只指向别行的，单列成「没写」一堆，不按理解塞进别的堆。只读，打印 Markdown。"""
import re
from pathlib import Path

HERE = Path(__file__).parent
PILES = {
    'A': ('改之前的对照丢了，或新旧两版混着读', 'S08 S09 S10 S53 S59 BR01 C-F2 C-F3 C-F4 C-F25 C-G1 C-G2 C-G3 C-G7 C-G8 C-G12'),
    'B': ('用户说过的话、留给下一轮的题或变坏的结论悄悄没了，页面和报告却像处理过', 'S19 S52 RF00 RF01 RF02 RF03 CL06 CL33 CL76 CL79 LG04 RP05 RP07 RP10 C-B5 C-B12 C-D8 C-D9 C-E3 C-L1'),
    'C': ('会话把自己的读法、翻译或判断记成用户的，或替用户做了决定', 'S35 RF13 CL07 CL08 CL13 CL36 CL39 CL41 CL55 CL65 CL66 CL67 CL68 CL69 CL80 LG07 LG15 BR08 BR26 RP01 PL01 UD03 C-B14 C-H5 C-H8'),
    'D': ('交给用户的事实、数或例子错了、过时了，他照着错的前提做选择', 'S30 S41 S49 RF14 CL34 CL40 CL82 CL83 RP12 RS05 RS06 RS07 CC01 AG03 AG09 FA01 FA02 FA03 FA04 UD01 C-A3 C-D11 C-D20 C-M3 C-M7 C-M9'),
    'E': ('读错用户的意思（读反、读错段、换了对象、按碰巧对上的词读）', 'RF05 RF07 LH01 CL81 LG08 LG09 BR09 DG02 WA11 WA12 WA13 C-B17 C-L2'),
    'E2': ('特征定义和引它的条件、app 的量脱节（定义一改条件找不到，app 的尺子和用户的裁决分家）', 'MB00 MB10 C-L4'),
    'F': ('白占用户的时间或让他的标注白做（重复问、问答不上的题、问没用的题）', 'S24 RF15 RF17 LH04 CL18 CL24 CL61 CL63 LG14 RP04 C-B3 C-I2'),
    'G': ('该让用户看见的他看不见，或没看见就被要求表态', 'S38 RF11 CL51 RP06 RP09 RS02 C-F17 C-F18'),
    'H': ('用了当天之后才知道的信息', 'MB01 WA09'),
    'I': ('app 只贴着用户标过的那几只股票改，改完验不到', 'S23 BR03 PL04 WA02 C-I3'),
    'J': ('把暂时利空写成出局，回不来的写法没有用户的话撑着', 'CL26 CL28 CL29 CL32 CL43 CL60 BR04 WA28 C-B1 C-B10 C-H14'),
    'K': ('切错了段却在下游打补丁，或改切法和别的改动混在一轮', 'CL20 CL23 CL31 S56 BR06 C-B18 C-D18'),
    'L': ('为让结果好看去拧门槛', 'S14 MB12'),
    'M': ('app 声明写法不报错却悄悄错，或页面用不了', 'CL38 WA01 WA08 WA15 WA17 WA18 WA19 WA20 WA21 WA22 WA23 WA24 WA25 WA26 C-C3'),
    'N': ('内部词、编号漏到用户面前', 'S62 RP11 WA04 C-D15 C-N1'),
    'O': ('账本、标注或用户没提交的改动被写坏、覆盖，或记录之间对不上', 'S15 S26 LG03 LG13 LG19 AG10 WA16 C-D1 C-H0 C-H4 C-H10 C-H11 C-H13 C-H15 C-H21'),
    'P': ('会话自己放行，或压缩后凭印象做事', 'S07 S31 S32 CL78 AG06 C-A1 C-A2 C-B6 C-B22 C-D6'),
    'Q': ('代写定义时把会话的话写成用户的，或弄丢用户在定义里标过的东西', 'BR10 BR11 BR12 BR17 BR18 BR20 BR23 BR24 C-J3 C-K2 C-K5 C-K8'),
    'T': ('检查本身拦错，或流程卡住、打转', 'C-A7 C-A10 C-B24 C-E5 C-G11 C-M5 C-M6 C-M10'),
    'R': ('不是防错：标出流程走到哪、或交代工具怎么用', 'S06 S50 CL01 LH17 AG02 WA10 C-A6 C-A11 C-D21 C-D23 C-F16'),
}


def rows(path, pat):
    out = {}
    for l in (HERE / path).read_text(encoding='utf-8').splitlines():
        if re.match(pat, l):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            out[c[0]] = c
    return out


allr = {**rows('01-rows-skill.filled.md', r'^\| (S|RF|LH|CL|LG|BR|DG|RP|RS|PL|CC|AG|MB|WA|FA|UD)\d'),
        **rows('01-rows-code.md', r'^\| C-[A-N]\d')}


def kind(c):
    g = c[3]
    if g.startswith('没写自己的理由；上位') or g.startswith('只有上位总理由'):
        return '上位'
    if g.startswith('没写'):
        return '没写'
    if g.startswith('见 ') or g.startswith('同 '):
        return '指向'
    return '自己'


PARENT_PILE = {'RF': 'B', 'MB': 'E2', 'WA': 'M', 'FA': 'D', 'UD': 'D', 'C-B': 'B', 'C-C': 'B', 'C-D': 'B', 'C-E': 'B',
               'C-F': 'B', 'C-G': 'O', 'C-H': 'O', 'C-K': 'Q', 'C-L': 'E2', 'C-M': 'D'}


def parent_pile(i):
    return PARENT_PILE.get(i[:3]) or PARENT_PILE.get(i[:2])


own = [k for k, c in allr.items() if kind(c) == '自己']
up = [k for k, c in allr.items() if kind(c) == '上位']
assigned = {}
for p, (_, ids) in PILES.items():
    for i in ids.split():
        if i not in allr:
            print('未知编号', p, i)
        if i in assigned:
            print('重复', i, assigned[i], p)
        assigned[i] = p
miss = [k for k in own if k not in assigned]
extra = [k for k in assigned if k not in own]
print('有自己理由的行', len(own), '已归堆', len(assigned), '漏', miss, '归了不该归的', extra)
upmap = {}
for k in up:
    pp = parent_pile(k)
    if pp is None:
        print('上位没对到堆', k)
    upmap.setdefault(pp, []).append(k)
nos = [k for k, c in allr.items() if kind(c) == '没写']
ptr = [k for k, c in allr.items() if kind(c) == '指向']
print('上位', len(up), '没写', len(nos), '指向', len(ptr))
md = ['| 堆 | 防的错 | 有自己理由的行数 | 哪几条 | 只有上位总理由、随上位那条归到这堆的 |', '|---|---|---|---|---|']
for p, (name, ids) in PILES.items():
    u = upmap.get(p, [])
    md.append(f'| {p} | {name} | {len(ids.split())} | {"、".join(ids.split())} | '
              + (f'{len(u)} 行：{"、".join(u)}' if u else '—') + ' |')
(HERE / '01-piles.md').write_text('\n'.join(md) + '\n\n没写（' + str(len(nos)) + ' 行）：' + '、'.join(nos)
                                  + '\n\n只指向别行（' + str(len(ptr)) + ' 行）：' + '、'.join(ptr) + '\n', encoding='utf-8')
