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

盯着的路径（`select_tests.py` 按它挑单元）从代码推出，不靠人记。照实挑：没有别的全跑兜底，一个文件被哪些
spec 用到（spec 跑起来会渲染或执行它），就都算上；推不准的地方往宽里算。
1. 每个单元都盯：本 spec 文件，以及跑法与公共配置（COMMON）。
2. e2e 侧：spec 顺着相对 import 用到的 e2e 辅助文件；这些文件（含 spec）里以字符串点名、且在仓库里（不算
   被 git 忽略的）的文件或目录：e2e 目录里的 Python 辅助脚本（`join(HERE, 'x.py')`）、夹具与脚本路径。
3. 前端，spec 的起点：spec 与它的 e2e 辅助文件找元素用到的东西，对上 src 里的文件——data-testid（组件经 `tid`
   一类属性把前缀传给子组件、子组件拼成 `${tid}-x` 的，前缀算在那个子组件上；以 `${...}` 打头的拼法本身不参与
   对照，否则什么都对得上）、选择器里的 class 与 data-* 属性、按钮名与文字、`window.__e2e*` 钩子；再加上 spec
   直接 import 的 src 模块。辅助文件里用到的算在每个 import 它的 spec 上。
4. 前端，从起点推出 spec 会渲染或执行的：
   - 起点往下顺着 import 全取：spec 在起点组件里操作，里面的子组件不论带不带条件都可能渲染；
   - 起点组件的各级父组件（到 App.vue、main.ts）一定在渲染：算它们本身与它们 import 的非组件模块，以及它们
     模板里不带 v-if 一类条件、一定渲染的子组件（逐层往下）；父组件里带条件的别的子组件（各档专用的面板、
     弹窗等）不算，spec 要用到它们会在第 3 条对上；
   - 哪个 spec 都推不到的组件，当作每个 spec 都可能渲染，每个单元都盯。
   入口不顺着 import 往下全取：App.vue 按顶栏 mode 的档和页面状态渲染整页，全取就每个单元都盯全部前端。
5. 后端：点名了 e2e 目录里的 Python 脚本（起临时后端的 annotationBackend.py、各取数脚本）的，盯 BACKEND：
   后端、引擎、全部 app、配置目录与 Python 依赖，按目录整个盯。
"""
from __future__ import annotations

import functools
import html.parser
import os
import re
import subprocess
import sys
from typing import NamedTuple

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
    'path2_web_ui/tsconfig.json',
    'path2_web_ui/tsconfig.node.json',
    'path2_web_ui/index.html',
)
ENTRY = ('path2_web_ui/src/main.ts', 'path2_web_ui/src/components/App.vue')  # 前端入口，见模块说明第 4 条
# 临时后端执行到的：后端本身、它启动时就载入的引擎与全部 app（pattern 发现）、它读的配置（path2_web.yaml、
# 股票名称表、数据错误登记）、Python 依赖
BACKEND = ('path2_web', 'path2', 'path2_apps', 'configs', 'pyproject.toml', 'uv.lock')
SKIP_TAGS = {
    '@history-scan': '写死了一份历史扫描文件（时间戳 + 股票 + pattern），那些文件在本机已不存在，在哪里都跑不过',
    '@full-scan': '种子是整池扫描（训练段全部股票、全部 pattern），每次在自己的临时后端上现扫，很重',
}
NOT_PATHS = ('.scratch/', 'docs/')  # 注释式引用（规格、说明），不是依赖

WILD = '\0'  # 拼法里 ${...} 的占位

_BLOCK_COMMENT = re.compile(r'(^|\s)/\*.*?\*/', re.DOTALL)
_HTML_COMMENT = re.compile(r'<!--.*?-->', re.DOTALL)
_LINE_COMMENT = re.compile(r'^\s*//.*$', re.MULTILINE)
_IMPORT = re.compile(r'''(?:^\s*(?:import|export)\b[^'"`;]*?\bfrom\s*|^\s*import\s*|\bimport\(\s*)['"]([^'"]+)['"]''',
                     re.MULTILINE)
_STRING = re.compile(r"""'([^'\\\n]*)'|"([^"\\\n]*)"|`([^`\\]*)`""")
_TPL_HOLE = re.compile(r'\$\{[^}]*\}')
# 前端里定义 testid 的写法
_SRC_STATIC = re.compile(r'(?<![:\w-])data-testid="([^"]*)"')
_SRC_BOUND = re.compile(r'(?::|v-bind:)data-testid="([^"]*)"')
_SRC_TID_ATTR = re.compile(r'(?<![\w-])(:|v-bind:)?((?:\w+-)*tid)="([^"]*)"')
_SRC_TESTID_PROP = re.compile(r'''\btestid\s*:\s*(['"`])((?:(?!\1).)*)\1''')
_SRC_HOOK = re.compile(r'\.(__e2e\w*)\s*=')
_VUE_IMPORT = re.compile(r'''^\s*import\s+(\w+)\s+from\s+['"](\.[^'"]+\.vue)['"]''', re.MULTILINE)
_TAG = re.compile(r'<([A-Za-z][\w-]*)')
_STYLE_SRC = re.compile(r'<style\b[^>]*\bsrc="([^"]+)"')
# spec 里用 testid 的写法
_SPEC_GET = re.compile(r'''getByTestId\(\s*(['"`])((?:(?!\1).)*)\1''')
_SPEC_ATTR = re.compile(r'''data-testid([\^*$]?)=\\?["']([^"'\\\]]*)''')
_SPEC_HOOK = re.compile(r'\b(__e2e\w*)\b')
# 按 class、data-* 属性、按钮名与文字找元素
_SPEC_CLASS = re.compile(r'(?<![\w$./-])\.([A-Za-z_][\w-]*)')
_SPEC_DATA_ATTR = re.compile(r'\[(data-[\w-]+)')
_SPEC_TEXT_SEL = re.compile(r'text=([^\'"`]+)')
_SPEC_SELECTOR = re.compile(r'''\b(?:locator|querySelector|querySelectorAll|closest|matches|waitForSelector)\(\s*(['"`])((?:(?!\1).)*)\1''', re.DOTALL)
_SPEC_NAME = re.compile(r'''\b(?:name|hasText)\s*:\s*(?:(['"])((?:(?!\1).)+)\1|/((?:\\.|[^/\\\n])+)/)''')
# 前端里定义 class、data-* 属性的写法
_SRC_CLASS_STATIC = re.compile(r'(?<![:\w-])class="([^"]*)"')
_SRC_CLASS_BOUND = re.compile(r'(?::|v-bind:)class="([^"]*)"')
_OBJ_KEY = re.compile(r'''(?:^|[{,]\s*)(?:'([\w-]+)'|([A-Za-z_][\w-]*))\s*:''')
_SRC_DATA_ATTR = re.compile(r'(?<![\w-])(?::|v-bind:)?(data-[\w-]+)=')
_SRC_DATASET = re.compile(r'\bdataset\.([A-Za-z]\w*)')
_TEMPLATE = re.compile(r'<template>(.*)</template>', re.DOTALL)


@functools.cache
def _read(root, rel):
    """读仓库里的一个文件（相对仓库根）。"""
    with open(os.path.join(root, rel), encoding='utf-8') as fh:
        return fh.read()


@functools.cache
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


@functools.cache
def _imports(root, rel):
    """一个文件以相对路径 import 的文件（相对仓库根），含 .vue 里 `<style src>` 引进来的样式表。"""
    code = _code(root, rel)
    specs_ = [m.group(1) for m in _IMPORT.finditer(code)]
    if rel.endswith('.vue'):
        specs_ += ['./' + p if not p.startswith('.') else p for p in _STYLE_SRC.findall(code)]
    return frozenset(r for r in (_resolve_import(root, rel, sp) for sp in specs_) if r)


def _closure(root, seeds, vue_ok=None):
    """seeds 顺着 import 往下的闭包。给了 vue_ok 时，不在 seeds 里的 .vue 只进 vue_ok 里的（入口部分用它，
    见 _entry_part）。"""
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


@functools.cache
def _regex(pat):
    """拼法 → 正则（占位可以是任意串）。"""
    return re.compile(''.join('.*' if c == WILD else re.escape(c) for c in pat), re.DOTALL)


def _matches(a, b):
    """两个 testid 拼法能不能指同一个 testid（各自的占位可以是任意串）。"""
    return bool(_regex(a).fullmatch(b) or _regex(b).fullmatch(a))


def _strings(expr):
    """一段代码里的字符串字面量（单引号、双引号、反引号），模板里的 ${...} 换成占位。"""
    return [_pattern(next(g for g in m.groups() if g is not None)) for m in _STRING.finditer(expr)]


def _no_leading_wild(pats):
    """去掉空的和以占位打头的拼法。"""
    return {p for p in pats if p and not p.startswith(WILD)}


def _src_testids(root, rel, code):
    """一个前端文件定义的 testid 拼法，以及它经 tid 一类属性传给子组件的前缀：返回 (自己的, {子组件文件: 拼法})。
    传给子组件的前缀由子组件渲染，算子组件的；认不出是哪个子组件时算自己的。以占位打头的拼法（子组件里的
    `${tid}-x`）不收。"""
    pats = set(_SRC_STATIC.findall(code))
    for expr in _SRC_BOUND.findall(code):
        pats.update(_strings(expr))
    for _q, value in _SRC_TESTID_PROP.findall(code):
        pats.add(_pattern(value))
    children = {}
    comps = {name: _resolve_import(root, rel, spec) for name, spec in _VUE_IMPORT.findall(code)}
    for m in _SRC_TID_ATTR.finditer(code):
        bound, _name, value = m.groups()
        passed = set()
        for p in (_strings(value) if bound else [value]):
            passed.update((p, p + '-' + WILD))  # 子组件拼成 前缀 或 前缀-xxx
        tag = _TAG.findall(code, 0, m.start())
        child = comps.get(_pascal(tag[-1])) if tag else None
        if child:
            children.setdefault(child, set()).update(passed)
        else:
            pats |= passed
    return _no_leading_wild(pats), {c: _no_leading_wild(p) for c, p in children.items()}


def _pascal(tag):
    """模板里的标签名 → 组件名：lines-editor → LinesEditor。"""
    return ''.join(part[:1].upper() + part[1:] for part in tag.split('-'))


def _src_classes(code):
    """一个前端文件模板里写的 class：静态 class 的各个词，:class 表达式里的字符串和对象键。"""
    out = set()
    for value in _SRC_CLASS_STATIC.findall(code):
        out.update(value.split())
    for expr in _SRC_CLASS_BOUND.findall(code):
        for st in _strings(expr):
            out.update(st.split())
        for quoted, bare in _OBJ_KEY.findall(expr):
            out.add(quoted or bare)
    return {c for c in out if WILD not in c}


def _src_data_attrs(code):
    """一个前端文件设的 data-* 属性名（data-testid 以外）：模板里的，加上 dataset.xxxYyy 换成的 data-xxx-yyy。"""
    out = set(_SRC_DATA_ATTR.findall(code))
    out.update('data-' + re.sub(r'([A-Z])', lambda g: '-' + g.group(1).lower(), n) for n in _SRC_DATASET.findall(code))
    return out - {'data-testid'}


class _ChildTags(html.parser.HTMLParser):
    """在一个组件的模板里找子组件标签，分出一定渲染的：它自己和外层元素都没有 v-if、v-else-if、v-else。
    names：标签名（小写、去掉连字符）→ 子组件文件。v-show、v-for 不算条件（藏着也挂载、列表通常非空）。
    标签没有成对闭合时记 broken，调用方把这个组件 import 的子组件都算作一定渲染（推不准就往宽里算）。"""

    VOID = frozenset({'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track',
                      'wbr'})

    def __init__(self, names):
        super().__init__(convert_charrefs=True)
        self.names, self.stack, self.always, self.broken = names, [], set(), False

    def _visit(self, tag, attrs, opens):
        under = any(k in ('v-if', 'v-else-if', 'v-else') for k, _v in attrs) or bool(self.stack and self.stack[-1][1])
        child = self.names.get(tag.replace('-', ''))
        if child and not under:
            self.always.add(child)
        if opens and tag not in self.VOID:
            self.stack.append((tag, under))

    def handle_starttag(self, tag, attrs):
        self._visit(tag, attrs, True)

    def handle_startendtag(self, tag, attrs):
        self._visit(tag, attrs, False)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1][0] != tag:
            self.broken = True
        while self.stack:
            if self.stack.pop()[0] == tag:
                break


def _always_children(root, rel, code, template):
    """一个前端文件只要渲染就一定渲染的子组件。.ts 文件（如 main.ts）、模板认不清的组件，把它 import 的组件
    都算上。"""
    vue = {i for i in _imports(root, rel) if i.endswith('.vue')}
    if not rel.endswith('.vue'):
        return vue
    names = {name.lower(): _resolve_import(root, rel, spec) for name, spec in _VUE_IMPORT.findall(code)}
    parser = _ChildTags({k: v for k, v in names.items() if v})
    parser.feed(template)
    parser.close()
    if parser.broken or parser.stack:
        return vue
    return parser.always & vue


def _src_files(root):
    """src 下的前端源码（.vue 与 .ts），不含单元测试与类型声明。"""
    out = []
    for dp, dns, fns in os.walk(os.path.join(root, SRC)):
        dns[:] = sorted(d for d in dns if d not in ('node_modules', '__tests__'))
        for fn in sorted(fns):
            if fn.endswith(('.vue', '.ts')) and not fn.endswith(('.spec.ts', '.test.ts', '.d.ts')):
                out.append(os.path.relpath(os.path.join(dp, fn), root))
    return out


class Refs(NamedTuple):
    """spec 一侧找元素用到的东西：testid 拼法、window 钩子名、class、data-* 属性名、按钮名与文字。"""
    testids: frozenset
    hooks: frozenset
    classes: frozenset
    attrs: frozenset
    texts: frozenset


def _regex_literal(rx):
    """正则里最长的一段字面文字：/^Open$/ → 'Open'。"""
    parts = re.split(r'(?<!\\)[.*+?|()\[\]{}^$]', rx)
    return re.sub(r'\\(.)', r'\1', max(parts, key=len)).strip()


def _spec_refs(code):
    """一段 e2e 代码（spec 或辅助文件，注释已去掉）找元素用到的 Refs。
    - testid：getByTestId 的参数、选择器里的 [data-testid=…]（^= *= $= 在相应一侧加占位）；
    - class、data-* 属性（data-testid 以外）、text=：只从选择器参数（locator、querySelector 等的第一个参数）里取；
    - 按钮名与文字：对象里 name、hasText 的值（正则取最长的一段字面文字），至少两个字。"""
    testids = {_pattern(v) for _q, v in _SPEC_GET.findall(code)}
    for op, value in _SPEC_ATTR.findall(code):
        value = _pattern(value)
        testids.add({'^': value + WILD, '*': WILD + value + WILD, '$': WILD + value}.get(op, value))
    classes, attrs, texts = set(), set(), set()
    for _q, sel in _SPEC_SELECTOR.findall(code):
        sel = _pattern(sel)
        classes.update(_SPEC_CLASS.findall(sel))
        attrs.update(a for a in _SPEC_DATA_ATTR.findall(sel) if a != 'data-testid')
        texts.update(t.strip() for t in _SPEC_TEXT_SEL.findall(sel))
    for _q, lit, rx in _SPEC_NAME.findall(code):
        texts.add(lit if lit else _regex_literal(rx))
    return Refs(frozenset(p for p in testids if p.strip(WILD)), frozenset(_SPEC_HOOK.findall(code)),
                frozenset(classes), frozenset(attrs), frozenset(t for t in texts if len(t) >= 2 and WILD not in t))


class Frontend:
    """前端各文件能被 spec 对上的东西，与组件之间一定渲染的关系。

    testids：文件 → 它渲染的 testid 拼法；hooks：window 钩子名 → 挂它的文件；classes、attrs：文件 → 它写的 class、
    data-* 属性名；templates：组件 → 模板原文；always：文件 → 它只要渲染就一定渲染的子组件（见 _always_children）。"""

    def __init__(self, root):
        self.testids, self.hooks, self.classes, self.attrs, self.templates, self.always = {}, {}, {}, {}, {}, {}
        for rel in _src_files(root):
            code = _code(root, rel)
            self.classes[rel] = _src_classes(code)
            self.attrs[rel] = _src_data_attrs(code)
            tpl = _TEMPLATE.search(code) if rel.endswith('.vue') else None
            self.templates[rel] = tpl.group(1) if tpl else ''
            self.always[rel] = _always_children(root, rel, code, self.templates[rel])
            own, children = _src_testids(root, rel, code)
            self.testids.setdefault(rel, set()).update(own)
            for child, pats in children.items():
                self.testids.setdefault(child, set()).update(pats)
            for hook in _SRC_HOOK.findall(code):
                self.hooks.setdefault(hook, set()).add(rel)

    def matching(self, refs):
        """与 refs 对得上的文件：testid 拼法对得上、挂着用到的钩子、写了用到的 class 或 data-* 属性、模板里有用到的
        按钮名或文字（前后不能紧挨着字母数字）。"""
        out = {rel for rel, pats in self.testids.items() if any(_matches(s, p) for s in refs.testids for p in pats)}
        for hook in refs.hooks:
            out |= self.hooks.get(hook, set())
        out |= {rel for rel, cs in self.classes.items() if cs & refs.classes}
        out |= {rel for rel, a in self.attrs.items() if a & refs.attrs}
        pats = [re.compile(r'(?<!\w)' + re.escape(t) + r'(?!\w)') for t in refs.texts]
        out |= {rel for rel, tpl in self.templates.items() if tpl and any(p.search(tpl) for p in pats)}
        return out


def _named_paths(root, rel, code):
    """代码里以字符串点名、且在仓库里的文件或目录（相对仓库根）。裸文件名按所在目录找（join(HERE, 'x.py')）；
    带斜杠的按仓库根或前端目录找。"""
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


@functools.cache
def _listed(root):
    """git 管着或可以加进去的文件（不含被忽略的）与它们的各级目录：(文件, 目录)；不在 git 里时 None。"""
    r = subprocess.run(['git', '-C', root, 'ls-files', '-co', '--exclude-standard', '-z'],
                       capture_output=True, text=True, check=False)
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
    files, dirs = listed
    return (rel in files or rel in dirs) and os.path.exists(os.path.join(root, rel))


def specs(root):
    """e2e 目录下的 spec 文件名，排好序。"""
    d = os.path.join(root, E2E)
    return sorted(f for f in os.listdir(d) if f.endswith('.spec.ts') and os.path.isfile(os.path.join(d, f)))


def skip_tag(root, spec):
    """文件打了默认不跑的标签时返回那个标签，否则 None。"""
    code = _code(root, f'{E2E}/{spec}')
    for tag in SKIP_TAGS:
        if re.search(r"""\btag\s*:\s*\[?[^\]\n)]*['"]""" + re.escape(tag) + r"""['"]""", code):
            return tag
    return None


def _e2e_side(root, rel):
    """spec 与它顺着相对 import 用到的 e2e 辅助文件。"""
    return {r for r in _closure(root, [rel]) if r.startswith(E2E + '/')}


def _src_seeds(root, rel, frontend):
    """一个 spec 在前端的起点：它与它的 e2e 辅助文件找元素用到的东西（Refs）对上的文件，以及直接 import 的
    src 模块。"""
    seeds, refs = set(), Refs(*(frozenset() for _ in Refs._fields))
    for r in _e2e_side(root, rel):
        code = _code(root, r)
        seeds |= {i for i in _imports(root, r) if i.startswith(SRC + '/')}
        refs = Refs(*(a | b for a, b in zip(refs, _spec_refs(code))))
    return seeds | frontend.matching(refs)


def _rendered(root, frontend, comps):
    """已知在渲染的组件 comps 连同它们一定渲染的子组件（逐层往下），这些组件本身与它们 import 的非组件模块。"""
    seen, stack = set(), list(comps)
    while stack:
        c = stack.pop()
        if c not in seen:
            seen.add(c)
            stack.extend(frontend.always.get(c, ()))
    return _closure(root, seen, vue_ok=frozenset())


def _reached(root, frontend, seeds):
    """一个 spec 可能执行到的前端文件：起点往下全取（起点里的子组件可能渲染）；起点组件的各级父组件也在渲染，
    连同它们一定渲染的子组件（见 _rendered），父组件里带条件的别的子组件不算。入口文件即使是起点也不往下全取，
    否则每个单元都盯全部前端。"""
    seeds = set(seeds) - set(ENTRY)
    importers = _importers(root)
    ancestors, stack = set(), [s for s in seeds if s.endswith('.vue')]
    while stack:
        for parent in importers.get(stack.pop(), ()):
            if parent not in ancestors:
                ancestors.add(parent)
                stack.append(parent)
    return _closure(root, seeds) | _rendered(root, frontend, ancestors | set(ENTRY))


@functools.cache
def _importers(root):
    """前端文件 → import 它的前端文件。"""
    out = {}
    for rel in _src_files(root):
        for dep in _imports(root, rel):
            out.setdefault(dep, set()).add(rel)
    return out


def _entry_part(root, reached_any):
    """每个单元都盯的部分：哪个 spec 都到不了的组件（reached_any 之外的），当作每个 spec 都可能渲染，连同它们往下
    的非组件模块与同样没人到的组件。入口与它一定渲染的部分已在每个 spec 的 _reached 里。"""
    nobody = {f for f in _src_files(root) if f.endswith('.vue')} - reached_any
    return _closure(root, nobody, vue_ok=nobody)


def watched(root, spec, reached, entry_part):
    """一个 spec 文件的单元盯着的路径（spec 自己排第一，其余排序）。reached：它的 _reached；entry_part：每个单元
    都盯的部分（见 _entry_part）。"""
    rel = f'{E2E}/{spec}'
    paths = set(entry_part) | reached
    for r in _e2e_side(root, rel):
        paths.add(r)
        paths |= _named_paths(root, r, _code(root, r))
    if any(p.startswith(E2E + '/') and p.endswith('.py') for p in paths):
        paths.update(BACKEND)
    paths.update(COMMON)
    paths.discard(rel)
    return [rel] + sorted(paths)


def unit_name(spec):
    """spec 文件名 → 单元名：feedback.spec.ts → e2e-feedback（清单里写作 cmd:e2e-feedback）。"""
    return UNIT_PREFIX + spec[:-len('.spec.ts')]


def generate(root):
    """清单里生成部分的全文（含首尾两行标记）。"""
    for cached in (_read, _code, _imports, _listed, _importers):  # 每次生成都按磁盘上的现状重读
        cached.cache_clear()
    frontend = Frontend(root)
    tags = {spec: skip_tag(root, spec) for spec in specs(root)}
    run_specs = [spec for spec, tag in tags.items() if not tag]
    reached = {spec: _reached(root, frontend, _src_seeds(root, f'{E2E}/{spec}', frontend)) for spec in run_specs}
    entry_part = _entry_part(root, set().union(*reached.values()))
    lines = [BEGIN,
             '# 每个 spec 文件一个单元：command <名字> <盯着的路径，逗号分隔> <命令>；weight 是没测过核数时按几个核计']
    for spec in run_specs:
        name = unit_name(spec)
        lines.append(f'command {name} {",".join(watched(root, spec, reached[spec], entry_part))} sh {RUNNER} {spec}')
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


def write(root):
    """按 generate 重写清单的生成部分，其余原样保留。"""
    path = os.path.join(root, MANIFEST)
    with open(path, encoding='utf-8') as fh:
        before, _old, after = _split(fh.read())
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(before + generate(root) + after)


def check(root):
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
    """重写本仓库清单的生成部分，再核对一遍；有不同步的地方就打印出来，返回 1。"""
    write(ROOT)
    problems = check(ROOT)
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
