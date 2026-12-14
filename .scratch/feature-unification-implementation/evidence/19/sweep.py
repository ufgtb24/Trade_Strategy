"""票 19 的扫除核对：列出验收范围里还剩的「原子」「被点名」和界面上的 atom。

范围（票 19 Acceptance criteria 第 1 条）：页面源码里的固定文字与悬停（bi(...) 的字、模板里的可见文字）、
.claude/skills/annotation-round/ 全目录、三份现行文档（.scratch/annotation-path2/spec.md、
.scratch/annotation-path2/manual.md、.scratch/feedback-atom-concept/spec.md）。另列后端发出去的字符串
（非 docstring 的字符串常量），供对照。代码注释、docstring、内部标识符不在范围内，不列。

在仓库根目录运行：python3 .scratch/feature-unification-implementation/evidence/19/sweep.py
"""
import ast
import glob
import re

DOCS = ['.scratch/annotation-path2/spec.md', '.scratch/annotation-path2/manual.md',
        '.scratch/feedback-atom-concept/spec.md']
WORDS = ('原子', '被点名')


def ctx(line: str, i: int, w: int = 36) -> str:
    return line[max(0, i - w):i + w].replace('\n', ' ')


def text_files():
    files = DOCS + sorted(glob.glob('.claude/skills/annotation-round/**/*', recursive=True))
    for p in files:
        if not p.endswith(('.md', '.py', '.yaml', '.txt')):
            continue
        for n, line in enumerate(open(p, encoding='utf-8').read().split('\n'), 1):
            for w in WORDS:
                for m in re.finditer(w, line):
                    yield p, n, w, ctx(line, m.start())


def ui_strings():
    for p in sorted(glob.glob('path2_web_ui/src/**/*.vue', recursive=True)
                    + glob.glob('path2_web_ui/src/**/*.ts', recursive=True)):
        s = open(p, encoding='utf-8').read()
        for m in re.finditer(r'\bbi\(', s):
            depth, j = 0, m.end() - 1
            while j < len(s):
                if s[j] == '(':
                    depth += 1
                elif s[j] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            call = s[m.start():j + 1]
            if re.search(r'原子|\batoms?\b', call):
                yield p, s[:m.start()].count('\n') + 1, 'bi', call[:120].replace('\n', ' ')
        t = re.search(r'<template>(.*)</template>', s, re.S) if p.endswith('.vue') else None
        if t:
            for mm in re.finditer(r'>([^<>]*)<', t.group(1)):
                if re.search(r'原子|\batoms?\b', mm.group(1)):
                    yield p, s[:t.start(1) + mm.start()].count('\n') + 1, 'text', mm.group(1).strip()[:120]


def backend_strings():
    for p in sorted(glob.glob('path2_web/**/*.py', recursive=True)):
        tree = ast.parse(open(p, encoding='utf-8').read())
        docs = set()
        for n in ast.walk(tree):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body \
                    and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], 'value', None), ast.Constant):
                docs.add(id(n.body[0].value))
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs \
                    and any(w in n.value for w in WORDS):
                yield p, n.lineno, 'str', n.value[:120]


if __name__ == '__main__':
    print('## 页面源码（悬停 bi() 与模板可见文字）')
    for row in ui_strings():
        print(*row, sep=' | ')
    print('## skill 与三份文档')
    for row in text_files():
        print(*row, sep=' | ')
    print('## 后端发出去的字符串（对照）')
    for row in backend_strings():
        print(*row, sep=' | ')
