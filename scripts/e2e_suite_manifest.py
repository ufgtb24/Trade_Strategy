#!/usr/bin/env python3
"""页面测试（e2e）清单 `.test-suite-e2e`：生成它的单元，核对它与代码是否同步。只用标准库。

用法：在仓库根目录运行 `python3 scripts/e2e_suite_manifest.py`，按现在的代码重写清单里「生成开始」到
「生成结束」两行之间的部分；其余部分（解释器、内存上限、已知失败等）手写，原样保留。
同步检查在 `tests/test_e2e_suite_manifest.py`，进 `.test-suite` 全量：它调本模块的 `check()`，清单与这里
推出的不一致就失败，提示重跑本脚本。清单格式见 `~/.claude/skills/test-suite/SKILL.md`。

生成的部分：
- `path2_web_ui/e2e/` 下每个 `*.spec.ts` 一个命令单元 `cmd:e2e-<文件名去掉 .spec.ts>`，命令是
  `sh path2_web_ui/e2e/runSpec.sh <文件名>`；外加一行 `weight`（没测过核数时这个单元按几个核计）。
- 打了 `@history-scan` / `@full-scan` 标签的文件不进单元：默认的 `playwright test` 不跑它们（为什么见
  `path2_web_ui/playwright.config.ts`），各写一行以 `# 不跑 ` 开头的注释和原因。文件里只要有一处打了这两个
  标签就整个文件算不跑；去掉标签后重跑本脚本，它就挪成单元。

盯着的路径（`select_tests.py` 按它挑单元）从代码推出，不靠人记。挑得偏窄：漏挑的由整批收尾的全跑兜底。
1. 每个单元都盯：本 spec 文件，以及跑法、公共配置与前端入口（COMMON）。
2. e2e 侧：spec 顺着相对 import 用到的 e2e 辅助文件；这些文件（含 spec）里以字符串点名、且存在的文件或
   目录：e2e 目录里的 Python 辅助脚本（`join(HERE, 'x.py')`）、仓库里的夹具与脚本路径。
3. 前端：spec 与它的 e2e 辅助文件里用到的 data-testid，对上 src 里定义它的文件；用到的 `window.__e2e*`
   钩子，对上挂钩子的文件；spec 直接 import 的 src 模块。再从这些文件顺着 import 往下取闭包。
   - 组件经 `tid` 一类属性把前缀传给子组件、子组件拼成 `${tid}-x` 的，前缀算在传它的父组件上（父组件的
     闭包里有子组件）；以 `${...}` 打头的拼法本身不参与对照，否则什么都对得上。
   - `App.vue`、`main.ts` 是入口，放在 COMMON 里、不取闭包，否则每个单元都盯全部前端。
4. 后端：点名了 e2e 目录里的 Python 脚本（起临时后端的 annotationBackend.py、各取数脚本）的，盯 BACKEND。
"""
from __future__ import annotations

import functools
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = '.test-suite-e2e'
UI = 'path2_web_ui'
E2E = 'path2_web_ui/e2e'
SRC = 'path2_web_ui/src'
RUNNER = 'path2_web_ui/e2e/runSpec.sh'
BEGIN = '# ---- 生成开始：scripts/e2e_suite_manifest.py 从代码推出，别手改 ----'
END = '# ---- 生成结束 ----'
SKIP_PREFIX = '# 不跑 '
UNIT_PREFIX = 'e2e-'
WEIGHT = 2  # 单个 spec 文件跑时平均约用 2 个核（Chrome 渲染 + 临时后端 + 开发服务转译，2026-12-11 实测）
COMMON = (
    RUNNER,
    'path2_web_ui/playwright.config.ts',
    'path2_web_ui/e2e/ports.ts',
    'path2_web_ui/e2e/globalTeardown.ts',
    'path2_web_ui/package.json',
    'path2_web_ui/package-lock.json',
    'path2_web_ui/vite.config.ts',
    'path2_web_ui/index.html',
)
ENTRY = ('path2_web_ui/src/main.ts', 'path2_web_ui/src/components/App.vue')  # 前端入口：每个单元都从它们取闭包
BACKEND = ('path2_web', 'configs/path2_web.yaml')
SKIP_TAGS = {
    '@history-scan': '写死了一份历史扫描文件（时间戳 + 股票 + pattern），那些文件在本机已不存在，在哪里都跑不过',
    '@full-scan': '种子是整池扫描（训练段全部股票、全部 pattern），每次在自己的临时后端上现扫，很重',
}
NOT_PATHS = ('.scratch/', 'docs/')  # 注释式引用（规格、说明），不是依赖

WILD = '\0'  # 拼法里 ${...} 的占位

_BLOCK_COMMENT = re.compile(r'(^|\s)/\*.*?\*/', re.S)
_HTML_COMMENT = re.compile(r'<!--.*?-->', re.S)
_LINE_COMMENT = re.compile(r'^\s*//.*$', re.M)
_IMPORT = re.compile(r'''(?:^\s*(?:import|export)\b[^'"`;]*?\bfrom\s*|^\s*import\s*|\bimport\(\s*)['"]([^'"]+)['"]''',
                     re.M)
_STRING = re.compile(r"""'([^'\\\n]*)'|"([^"\\\n]*)"|`([^`\\]*)`""")
_TPL_HOLE = re.compile(r'\$\{[^}]*\}')
# 前端里定义 testid 的写法
_SRC_STATIC = re.compile(r'(?<![:\w-])data-testid="([^"]*)"')
_SRC_BOUND = re.compile(r'(?::|v-bind:)data-testid="([^"]*)"')
_SRC_TID_ATTR = re.compile(r'(?<![\w-])(:|v-bind:)?((?:\w+-)*tid)="([^"]*)"')
_SRC_TESTID_PROP = re.compile(r'''\btestid\s*:\s*(['"`])((?:(?!\1).)*)\1''')
_SRC_SET_ATTR = re.compile(r'''setAttribute\(\s*['"]data-testid['"]\s*,\s*(['"`])((?:(?!\1).)*)\1''')
_SRC_HOOK = re.compile(r'\.(__e2e\w*)\s*=')
_VUE_IMPORT = re.compile(r'''^\s*import\s+(\w+)\s+from\s+['"](\.[^'"]+\.vue)['"]''', re.M)
_TAG = re.compile(r'<([A-Za-z][\w-]*)')
# spec 里用 testid 的写法
_SPEC_GET = re.compile(r'''getByTestId\(\s*(['"`])((?:(?!\1).)*)\1''')
_SPEC_ATTR = re.compile(r'''data-testid([\^*$]?)=\\?["']([^"'\\\]]*)''')
_SPEC_HOOK = re.compile(r'\b(__e2e\w*)\b')


@functools.lru_cache(maxsize=None)
def _read(root, rel):
    with open(os.path.join(root, rel), encoding='utf-8') as fh:
        return fh.read()


@functools.lru_cache(maxsize=None)
def _code(root, rel):
    """去掉注释后的源码：块注释、整行的 // 注释、HTML 注释（.vue 的模板里）。"""
    text = _BLOCK_COMMENT.sub(r'\1', _read(root, rel))
    text = _HTML_COMMENT.sub('', text)
    return _LINE_COMMENT.sub('', text)


def _is_file(root, rel):
    return os.path.isfile(os.path.join(root, rel))


def _resolve_import(root, from_rel, spec):
    """相对 import 落到的文件（相对仓库根），不是相对 import 或找不到时 None。"""
    spec = spec.split('?', 1)[0]
    if not spec.startswith('.'):
        return None
    base = os.path.normpath(os.path.join(os.path.dirname(from_rel), spec))
    for cand in (base, base + '.ts', base + '.vue', base + '.js', base + '/index.ts'):
        if _is_file(root, cand):
            return cand
    return None


@functools.lru_cache(maxsize=None)
def _imports(root, rel):
    out = set()
    for m in _IMPORT.finditer(_code(root, rel)):
        r = _resolve_import(root, rel, m.group(1))
        if r:
            out.add(r)
    return frozenset(out)


def _closure(root, seeds, vue_ok=None):
    """seeds 顺着 import 往下的闭包。给了 vue_ok 时，不在 seeds 里的 .vue 只进 vue_ok 里的：一个组件 import 了
    子组件，不等于用到它的 spec 碰得到子组件（KlineChart.vue 就 import 了反馈面板、定义面板一串）。"""
    seen, stack = set(), list(seeds)
    while stack:
        rel = stack.pop()
        if rel in seen:
            continue
        seen.add(rel)
        stack.extend(i for i in _imports(root, rel) if vue_ok is None or not i.endswith('.vue') or i in vue_ok)
    return seen


def _pattern(text):
    """拼法（模板字面量）→ 用 WILD 占位的串：`a-${x}` → 'a-\\0'。"""
    return _TPL_HOLE.sub(WILD, text)


@functools.lru_cache(maxsize=None)
def _regex(pat):
    return re.compile(''.join('.*' if c == WILD else re.escape(c) for c in pat), re.S)


def _matches(a, b):
    """两个 testid 拼法能不能指同一个 testid（各自的占位可以是任意串）。"""
    return bool(_regex(a).fullmatch(b) or _regex(b).fullmatch(a))


def _strings(expr):
    return [_pattern(next(g for g in m.groups() if g is not None)) for m in _STRING.finditer(expr)]


def _kept(pats):
    return {p for p in pats if p and not p.startswith(WILD)}


def _src_testids(root, rel, code):
    """一个前端文件定义的 testid 拼法，以及它经 tid 一类属性传给子组件的前缀：返回 (自己的, {子组件文件: 拼法})。
    以占位打头的拼法（子组件里的 `${tid}-x`）不收。"""
    pats = set(_SRC_STATIC.findall(code))
    for expr in _SRC_BOUND.findall(code):
        pats.update(_strings(expr))
    for _q, value in _SRC_TESTID_PROP.findall(code) + _SRC_SET_ATTR.findall(code):
        pats.add(_pattern(value))
    children = {}
    comps = {name: _resolve_import(root, rel, spec) for name, spec in _VUE_IMPORT.findall(code)}
    for m in _SRC_TID_ATTR.finditer(code):
        bound, _name, value = m.groups()
        passed = set()
        for p in (_strings(value) if bound else [value]):
            passed.update((p, p + '-' + WILD))  # 子组件拼成 前缀 或 前缀-xxx
        pats |= passed
        tag = _TAG.findall(code, 0, m.start())
        child = comps.get(_pascal(tag[-1])) if tag else None
        if child:
            children.setdefault(child, set()).update(passed)
    return _kept(pats), {c: _kept(p) for c, p in children.items()}


def _pascal(tag):
    return ''.join(part[:1].upper() + part[1:] for part in tag.split('-'))


def _spec_testids(code):
    pats = {_pattern(v) for _q, v in _SPEC_GET.findall(code)}
    for op, value in _SPEC_ATTR.findall(code):
        value = _pattern(value)
        pats.add({'^': value + WILD, '*': WILD + value + WILD, '$': WILD + value}.get(op, value))
    return {p for p in pats if p.strip(WILD)}


def _src_files(root):
    out = []
    for dp, dns, fns in os.walk(os.path.join(root, SRC)):
        dns[:] = sorted(d for d in dns if d not in ('node_modules', '__tests__'))
        for fn in sorted(fns):
            if fn.endswith(('.vue', '.ts')) and not fn.endswith(('.spec.ts', '.test.ts', '.d.ts')):
                out.append(os.path.relpath(os.path.join(dp, fn), root))
    return out


class Frontend:
    """前端各文件定义的 testid 拼法与挂的 window 钩子。"""

    def __init__(self, root):
        self.testids, self.hooks = {}, {}
        for rel in _src_files(root):
            code = _code(root, rel)
            own, children = _src_testids(root, rel, code)
            self.testids.setdefault(rel, set()).update(own)
            for child, pats in children.items():
                self.testids.setdefault(child, set()).update(pats)
            for hook in _SRC_HOOK.findall(code):
                self.hooks.setdefault(hook, set()).add(rel)

    def defining(self, spec_pats):
        return {rel for rel, pats in self.testids.items() if any(_matches(s, p) for s in spec_pats for p in pats)}


def _named_paths(root, rel, code):
    """代码里以字符串点名、且存在的文件或目录（相对仓库根）。裸文件名按所在目录找（join(HERE, 'x.py')）。"""
    out = set()
    for s in _strings(code):
        if WILD in s or s.startswith(('/', '.')) or not re.fullmatch(r'[\w./-]+', s):
            continue
        if '/' in s:
            cands = (s, os.path.join(UI, s))
        elif re.search(r'\.\w+$', s):
            cands = (os.path.join(os.path.dirname(rel), s),)
        else:
            continue
        for c in cands:
            c = os.path.normpath(c)
            if _in_repo(root, c) and not c.startswith(NOT_PATHS):
                out.add(c)
                break
    return out


@functools.lru_cache(maxsize=None)
def _listed(root):
    """git 管着或可以加进去的文件（不含被忽略的）及它们的各级目录；不在 git 里时 None。"""
    r = subprocess.run(['git', '-C', root, 'ls-files', '-co', '--exclude-standard', '-z'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    files = {f for f in r.stdout.split('\0') if f}
    dirs = {os.path.dirname(f) for f in files}
    for d in list(dirs):
        while d:
            d = os.path.dirname(d)
            dirs.add(d)
    return frozenset(files), frozenset(dirs)


def _in_repo(root, rel):
    """仓库里的文件或目录。被忽略的（共用数据的软链 datasets/ 等）不算：各 worktree 有没有它不一定，
    算进来清单就随机器变。"""
    listed = _listed(root)
    if listed is None:
        return os.path.exists(os.path.join(root, rel))
    return (rel in listed[0] or rel in listed[1]) and os.path.exists(os.path.join(root, rel))


def specs(root=ROOT):
    d = os.path.join(root, E2E)
    return sorted(f for f in os.listdir(d) if f.endswith('.spec.ts') and os.path.isfile(os.path.join(d, f)))


def skip_tag(root, spec):
    """文件打了默认不跑的标签时返回那个标签，否则 None。"""
    code = _code(root, f'{E2E}/{spec}')
    for tag in SKIP_TAGS:
        if re.search(r'''\btag\s*:\s*\[?[^\]\n)]*['"]''' + re.escape(tag) + r"""['"]""", code):
            return tag
    return None


def _src_seeds(root, rel, frontend):
    """一个 spec 在前端的起点：它与它的 e2e 辅助文件用到的 testid、钩子对上的文件，以及直接 import 的 src 模块。"""
    seeds, spec_pats, hooks = set(), set(), set()
    for r in _e2e_side(root, rel):
        code = _code(root, r)
        spec_pats |= _spec_testids(code)
        hooks.update(_SPEC_HOOK.findall(code))
        seeds |= {i for i in _imports(root, r) if i.startswith(SRC + '/')}
    seeds |= frontend.defining(spec_pats)
    for h in hooks:
        seeds |= frontend.hooks.get(h, set())
    return seeds


def _e2e_side(root, rel):
    return {r for r in _closure(root, [rel]) if r.startswith(E2E + '/')}


def watched(root, spec, frontend, vue_ok):
    """一个 spec 文件的单元盯着的路径（spec 自己排第一，其余排序）。vue_ok：没被任何 spec 直接用到的组件，
    顺着 import 进得去（见 generate）。"""
    rel = f'{E2E}/{spec}'
    paths = set()
    for r in _e2e_side(root, rel):
        paths.add(r)
        paths |= _named_paths(root, r, _code(root, r))
    paths |= _closure(root, _src_seeds(root, rel, frontend) | set(ENTRY), vue_ok)
    if any(p.startswith(E2E + '/') and p.endswith('.py') for p in paths):
        paths.update(BACKEND)
    paths.update(COMMON)
    paths.discard(rel)
    return [rel] + sorted(paths)


def _unaddressed(root, run, frontend):
    """没有一个 spec 直接用到（testid、钩子、import）的组件：它们由用到其父组件的 spec 兜着。"""
    direct = set(ENTRY)
    for spec in run:
        direct |= _src_seeds(root, f'{E2E}/{spec}', frontend)
    return {f for f in _src_files(root) if f.endswith('.vue')} - direct


def unit_name(spec):
    return UNIT_PREFIX + spec[:-len('.spec.ts')]


def generate(root=ROOT):
    """清单里生成部分的全文（含首尾两行标记）。"""
    for cached in (_read, _code, _imports, _listed):  # 每次生成都按磁盘上的现状重读
        cached.cache_clear()
    frontend = Frontend(root)
    tags = {spec: skip_tag(root, spec) for spec in specs(root)}
    run = [spec for spec, tag in tags.items() if not tag]
    vue_ok = _unaddressed(root, run, frontend)
    lines = [BEGIN,
             '# 每个 spec 文件一个单元：command <名字> <盯着的路径，逗号分隔> <命令>；weight 是没测过核数时按几个核计']
    for spec in run:
        name = unit_name(spec)
        lines.append(f'command {name} {",".join(watched(root, spec, frontend, vue_ok))} sh {RUNNER} {spec}')
        lines.append(f'weight cmd:{name} {WEIGHT}')
    skipped = [f'{SKIP_PREFIX}{E2E}/{spec}：{tag}，{SKIP_TAGS[tag]}' for spec, tag in tags.items() if tag]
    if skipped:
        lines.append('# 默认不跑的（打了标签，默认的 playwright test 不跑）；去掉标签后重跑本脚本即挪成单元')
        lines += skipped
    lines.append(END)
    return '\n'.join(lines) + '\n'


def _split(text):
    """清单全文 → (生成部分之前, 生成部分, 之后)；标记不是各恰好一行时抛 ValueError。"""
    lines = text.splitlines(keepends=True)
    b = [i for i, l in enumerate(lines) if l.rstrip('\n') == BEGIN]
    e = [i for i, l in enumerate(lines) if l.rstrip('\n') == END]
    if len(b) != 1 or len(e) != 1 or b[0] > e[0]:
        raise ValueError(f'{MANIFEST} 里「生成开始」「生成结束」两行标记应各恰好一行、开始在前')
    return ''.join(lines[:b[0]]), ''.join(lines[b[0]:e[0] + 1]), ''.join(lines[e[0] + 1:])


def write(root=ROOT):
    path = os.path.join(root, MANIFEST)
    with open(path, encoding='utf-8') as fh:
        before, _old, after = _split(fh.read())
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(before + generate(root) + after)


def check(root=ROOT):
    """清单与代码不同步的地方，一条一句；空列表即同步。"""
    path = os.path.join(root, MANIFEST)
    if not os.path.exists(path):
        return [f'没有 {MANIFEST}']
    with open(path, encoding='utf-8') as fh:
        text = fh.read()
    try:
        _before, block, _after = _split(text)
    except ValueError as e:
        return [str(e)]
    problems = []
    if block != generate(root):
        problems.append(f'{MANIFEST} 的生成部分与代码不同步：在仓库根目录运行 python3 scripts/e2e_suite_manifest.py 重写后提交')
    units, count = set(), {}
    for line in text.splitlines():
        if line.startswith('command '):
            _key, name, watch, cmd = line.split(None, 3)
            units.add(name)
            for p in watch.split(','):
                if not os.path.exists(os.path.join(root, p)):
                    problems.append(f'单元 {name} 盯着的路径不存在：{p}')
            refs = re.findall(r'[\w.-]+\.spec\.ts', cmd)
        elif line.startswith(SKIP_PREFIX):
            refs = [os.path.basename(p) for p in re.findall(r'[\w./-]+\.spec\.ts', line)][:1]
        else:
            continue
        for spec in refs:
            count[spec] = count.get(spec, 0) + 1
    existing = set(specs(root))
    for spec in sorted(existing | set(count)):
        n = count.get(spec, 0)
        if spec not in existing:
            problems.append(f'{MANIFEST} 提到的 spec 不存在：{spec}')
        elif n != 1:
            problems.append(f'{E2E}/{spec} 在 {MANIFEST} 里出现 {n} 次（单元或「不跑」注释），应恰好 1 次')
    for line in text.splitlines():
        if line.startswith('#'):
            continue
        for name in re.findall(r'(?<!\S)cmd:(\S+)', line):
            if name not in units:
                problems.append(f'{MANIFEST} 提到的单元不存在：cmd:{name}（{line.split()[0]} 一行）')
    return problems


def main():
    write(ROOT)
    problems = check(ROOT)
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
