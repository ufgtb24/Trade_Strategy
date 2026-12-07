"""票 19：核对现行文档里指到 path2/GLOSSARY.md:行号、path2_web/GLOSSARY.md:行号 的各处落在哪个词条上。

每处输出一行：OK = 正落在词头行；IN = 落在某个词条的正文行（括号里是词头所在行）；BAD = 落在空行或文件外。
「落在词头上」只说明指到了一个词条，是不是旁边写的那个词，要对照输出里的上下文看。
在仓库根目录运行：python3 .scratch/feature-unification-implementation/evidence/19/glossary_refs.py <文件…>
"""
import re
import sys

GLOSSARIES = {path: open(path, encoding='utf-8').read().split('\n')
              for path in ['path2/GLOSSARY.md', 'path2_web/GLOSSARY.md']}
REF = re.compile(r'(path2_web/GLOSSARY\.md|(?<![_\w])path2/GLOSSARY\.md):(\d+)')
HEADWORD = re.compile(r'\*\*([^*]+)\*\*[：:]')


def entry_at(glossary: str, line_no: int):
    """line_no 所在词条的 (词头行号, 词头)；落在空行或文件外为 None。词条 = 词头行起、到下一个空行为止。"""
    lines = GLOSSARIES[glossary]
    if not 1 <= line_no <= len(lines) or not lines[line_no - 1].strip():
        return None
    k = line_no
    while k >= 1 and lines[k - 1].strip():
        m = HEADWORD.match(lines[k - 1])
        if m:
            return k, m.group(1)
        k -= 1
    return None


def main(paths: list[str]) -> None:
    """逐个文件、逐处引用打印核对结果。"""
    for path in paths:
        for i, line in enumerate(open(path, encoding='utf-8').read().split('\n'), 1):
            for m in REF.finditer(line):
                glossary, line_no = m.group(1), int(m.group(2))
                found = entry_at(glossary, line_no)
                if found is None:
                    tag, head = 'BAD', '-'
                elif found[0] == line_no:
                    tag, head = 'OK ', found[1]
                else:
                    tag, head = 'IN ', f'{found[1]} (head@{found[0]})'
                print(f'{tag} {path}:{i} -> {glossary}:{line_no} = {head} || {line[max(0, m.start() - 50):m.start()]}')


if __name__ == '__main__':
    main(sys.argv[1:])
