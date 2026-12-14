"""页面测试清单 `.test-suite-e2e` 与代码的同步检查（生成与检查的规则见 scripts/e2e_suite_manifest.py）。

- test_manifest_in_sync：本仓库的清单与代码同步——每个 path2_web_ui/e2e/*.spec.ts 恰好是一个单元，
  提到的路径与单元都存在，生成部分与脚本现在推出的一致。失败时照提示重跑脚本再提交。
- 其余几条在临时目录里搭一个最小的前端与 e2e 目录，核对检查本身抓得住：漏了一个 spec、多了一个新 spec、
  盯着的路径不存在（通配的至少对上一个）、登记指向不存在的单元；以及盯着的路径怎么推（testid、子组件、入口、
  后端只盯直接改变界面行为的部分）。
"""
import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location('e2e_suite_manifest', REPO / 'scripts' / 'e2e_suite_manifest.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load()


def test_manifest_in_sync():
    problems = mod.check(str(REPO))
    assert not problems, '\n'.join(problems)


# 后端一侧不盯的：引擎、app 的其余文件、其余配置、Python 依赖（见 scripts/e2e_suite_manifest.py 模块说明第 5 条）
UNWATCHED = ('path2/dag/_solve.py', 'path2_apps/app/params.yaml', 'path2_apps/app/dag_spec.py',
             'configs/security_names.csv', 'pyproject.toml', 'uv.lock')


def _watches(watch: list, rel: str) -> bool:
    """rel 的改动会不会挑中盯着 watch 的单元：照 test-suite 挑单元的口径（git glob，`*` 不跨目录；匹配路径本身
    或它下面的文件）。"""
    def rx(pat):
        return re.compile('^' + ''.join('[^/]*' if c == '*' else re.escape(c) for c in pat) + '(/.*)?$')
    return any(rx(w).match(rel) for w in watch)


def _put(root: Path, rel: str, text: str = ''):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """最小的仓库：两个 spec，a 经辅助文件起后端。App 一定渲染 Panel（传 tid 前缀）与 Bar，带条件地渲染 Other；
    Panel 带条件地渲染 Leaf、import 一个 store，Bar 引一份样式表。a 用 Panel 的 testid，b 用 Other 的。
    后端一侧：BACKEND 里的通配落成一个 app（path2_apps/app/mapping.yaml），另有不盯的引擎、app 其余文件、其余配置。"""
    for rel in mod.COMMON + mod.BACKEND:
        rel = rel.replace('*', 'app')
        _put(tmp_path, rel if '.' in Path(rel).name else rel + '/__init__.py')
    for rel in UNWATCHED:
        _put(tmp_path, rel)
    _put(tmp_path, 'path2_web_ui/src/main.ts', "import App from './components/App.vue'\n")
    _put(tmp_path, 'path2_web_ui/src/components/App.vue',
         "<template><Panel tid=\"side\" /><Bar /><div v-if=\"x\"><Other /></div></template>\n"
         "<script setup lang=\"ts\">\nimport Panel from './Panel.vue'\nimport Bar from './Bar.vue'\n"
         "import Other from './Other.vue'\nimport { keys } from './keys'\n</script>\n")
    _put(tmp_path, 'path2_web_ui/src/components/Bar.vue', '<template><nav /></template>\n<style src="./bar.css"></style>\n')
    _put(tmp_path, 'path2_web_ui/src/components/bar.css', 'nav {}\n')
    _put(tmp_path, 'path2_web_ui/src/components/keys.ts', 'export const keys = 1\n')
    _put(tmp_path, 'path2_web_ui/src/components/Panel.vue',
         "<template><div :data-testid=\"`${tid}-box`\"><Leaf v-if=\"open\" /></div></template>\n<script setup lang=\"ts\">\n"
         "import Leaf from './Leaf.vue'\nimport { s } from '../stores/s'\n</script>\n")
    _put(tmp_path, 'path2_web_ui/src/components/Leaf.vue', '<template><b data-testid="leaf" /></template>\n')
    _put(tmp_path, 'path2_web_ui/src/components/Other.vue', '<template><i data-testid="other" /></template>\n')
    _put(tmp_path, 'path2_web_ui/src/stores/s.ts', 'export const s = 1\n')
    _put(tmp_path, 'path2_web_ui/e2e/helpers.ts', "export const BACKEND = join(HERE, 'backend.py')\n")
    _put(tmp_path, 'path2_web_ui/e2e/backend.py')
    _put(tmp_path, 'path2_web_ui/e2e/a.spec.ts',
         "import { BACKEND } from './helpers'\ntest('a', async ({ page }) => { page.getByTestId('side-box') })\n")
    _put(tmp_path, 'path2_web_ui/e2e/b.spec.ts', "test('b', async ({ page }) => { page.getByTestId('other') })\n")
    _put(tmp_path, mod.MANIFEST, f'mem 4G\n{mod.BEGIN}\n{mod.END}\n')
    mod.write(str(tmp_path))
    assert mod.check(str(tmp_path)) == []
    return tmp_path


def _units(root: Path) -> dict:
    out = {}
    for line in (root / mod.MANIFEST).read_text(encoding='utf-8').splitlines():
        if line.startswith('command '):
            _key, name, watch, _cmd = line.split(None, 3)
            out[name] = watch.split(',')
    return out


def test_watch_paths_follow_refs_render_and_backend(tree: Path):
    units = _units(tree)
    a, b = units['e2e-a'], units['e2e-b']
    ui = 'path2_web_ui/src/'
    # a 用的 testid side-box 是 App 传给 Panel 的前缀拼出来的：Panel 往下全算 a 的，带条件的 Leaf 也算
    assert {ui + 'components/Panel.vue', ui + 'components/Leaf.vue', ui + 'stores/s.ts'} <= set(a)
    # b 没用 Panel，但 App 一定渲染它：Panel 本身和它的 store 算 b 的，Panel 里带条件的 Leaf 不算
    assert {ui + 'components/Panel.vue', ui + 'stores/s.ts'} <= set(b)
    assert ui + 'components/Leaf.vue' not in b
    # 入口、它 import 的非组件模块、它一定渲染的 Bar（连同 <style src> 引的样式表）每个单元都盯；
    # 带条件的 Other 只算用到它的 b
    for watch in (a, b):
        assert {ui + 'main.ts', ui + 'components/App.vue', ui + 'components/keys.ts',
                ui + 'components/Bar.vue', ui + 'components/bar.css'} <= set(watch)
    assert ui + 'components/Other.vue' in b and ui + 'components/Other.vue' not in a
    # a 经辅助文件点名了 e2e 里的 Python 脚本（起后端），盯后端里直接改变界面行为的部分：接口层、网页配置、
    # 各 app 的 mapping.yaml（新加的 app 也算）；b 没有
    assert {'path2_web_ui/e2e/helpers.ts', 'path2_web_ui/e2e/backend.py'} <= set(a)
    for rel in ('path2_web/__init__.py', 'configs/path2_web.yaml', 'path2_apps/app/mapping.yaml',
                'path2_apps/new_app/mapping.yaml'):
        assert _watches(a, rel) and not _watches(b, rel), rel
    # 引擎、app 的其余文件、其余配置、Python 依赖：改了哪个单元都不挑
    for rel in UNWATCHED:
        assert not _watches(a, rel) and not _watches(b, rel), rel


def test_check_catches_missing_unit_line(tree: Path):
    path = tree / mod.MANIFEST
    path.write_text(''.join(l for l in path.read_text(encoding='utf-8').splitlines(keepends=True)
                            if not l.startswith('command e2e-b ')), encoding='utf-8')
    problems = mod.check(str(tree))
    assert any('b.spec.ts' in p and '0 次' in p for p in problems)
    assert any('不同步' in p for p in problems)


def test_check_catches_new_spec(tree: Path):
    _put(tree, 'path2_web_ui/e2e/c.spec.ts')
    problems = mod.check(str(tree))
    assert any('c.spec.ts' in p and '0 次' in p for p in problems)
    mod.write(str(tree))
    assert mod.check(str(tree)) == []


def test_check_catches_missing_path_and_stale_known(tree: Path):
    (tree / 'path2_web_ui/src/stores/s.ts').unlink()
    with open(tree / mod.MANIFEST, 'a', encoding='utf-8') as fh:
        fh.write('known cmd:e2e-gone fail 旧的\n')
    problems = mod.check(str(tree))
    assert any('不存在：path2_web_ui/src/stores/s.ts' in p for p in problems)
    assert any('cmd:e2e-gone' in p for p in problems)


def test_check_glob_path_needs_a_match(tree: Path):
    # 通配的 mapping.yaml 对上至少一个文件就算存在；新加一个 app 的不改生成部分，一个都没有了才报
    _put(tree, 'path2_apps/other/mapping.yaml')
    assert mod.check(str(tree)) == []
    for p in tree.glob('path2_apps/*/mapping.yaml'):
        p.unlink()
    assert any('不存在：path2_apps/*/mapping.yaml' in p for p in mod.check(str(tree)))
