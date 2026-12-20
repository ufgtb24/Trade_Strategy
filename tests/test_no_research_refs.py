"""实施产出不引用研究目录的检查（规矩见 docs/agents/plans.md「计划必须自包含」：研究目录实施完成后随时可能被删，
代码、测试、注释、skill 与文档只承载结论本身，不指向它）。

扫受 git 管理的代码、测试、脚本、配置与 `.claude/`（SCOPE），出现研究目录的路径就失败并列出位置。
路径分段拼写（如 `REPO / "docs" / "research"`）也算。不扫的：
- `docs/`、`.scratch/`、`.scratch-archive/`：研究、规格、票本身，允许互相引用；
- 根目录的 Markdown（CLAUDE.md 等）：写的是这条规矩本身；
- `BreakoutStrategy/`：前身流水线，日常不动；
- ALLOWED 里逐个列出的文件（各带理由）。

有命中时：删掉指向，保留结论；结论离了那份研究就看不懂的，把必要的一句结论写进注释代替指向。
"""
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

SCOPE = ('path2', 'path2_apps', 'path2_web', 'path2_web_ui', 'tests', 'scripts', 'configs', '.claude')

ALLOWED = {
    # 规则的触发路径（frontmatter 的 paths:）：做研究时读研究目录就加载这条规则，不是引用研究成果
    '.claude/rules/feature-candidates-capture.md',
    # 本检查自己：说明里要写出它查的是哪个目录
    'tests/test_no_research_refs.py',
}

# docs 与 research 之间只隔路径分隔、引号、逗号、加号、空白：docs/research、"docs" / "research"、'docs', 'research'
NEEDLE = re.compile(r'docs[\s"\'/,+\\]*research')


def _tracked() -> list[str]:
    out = subprocess.run(['git', 'ls-files', '-z', '--', *SCOPE], cwd=REPO, capture_output=True, check=True).stdout
    return [p for p in out.decode().split('\0') if p]


def _hits(rel: str) -> list[str]:
    p = REPO / rel
    if p.is_symlink() or not p.is_file():
        return []
    data = p.read_bytes()
    if b'\0' in data:          # 二进制（图片、pkl）
        return []
    text = data.decode('utf-8', errors='replace')
    return [f'{rel}:{i}: {line.strip()[:160]}'
            for i, line in enumerate(text.splitlines(), 1) if NEEDLE.search(line)]


def test_needle_catches_spellings():
    for s in ('见 docs/research/x.md', 'REPO / "docs" / "research" / "a.png"', "join('docs', 'research')",
              'docs\\research'):
        assert NEEDLE.search(s), s
    for s in ('docs/superpowers/specs/x.md', 'docs and research', 'research_docs'):
        assert not NEEDLE.search(s), s


def test_no_research_refs():
    files = _tracked()
    assert len(files) > 100, f'git ls-files 只列出 {len(files)} 个文件，范围不对'
    hits = [h for f in files if f not in ALLOWED for h in _hits(f)]
    assert not hits, ('这些地方引用了研究目录：删掉指向，保留结论（结论离了那份研究看不懂的，'
                      '把必要的一句结论写进注释）。规矩见 docs/agents/plans.md「计划必须自包含」\n' + '\n'.join(hits))
