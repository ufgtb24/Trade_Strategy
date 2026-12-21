"""平时开着的那套网页怎么起(scripts/path2/run_path2_web.py、path2_web/main.py):前端关热更新,后端只盯代码目录。

只看拼出来的命令、变量与目录,不起服务:run_path2_web.main() 会先关掉占着配置端口的进程,那正是用户开着的网页。
"""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import path2_web.main as backend

REPO = Path(__file__).resolve().parents[2]
UI = REPO / "path2_web_ui"


def _script():
    spec = importlib.util.spec_from_file_location("_run_path2_web", REPO / "scripts" / "path2" / "run_path2_web.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_everyday_front_end_has_hot_reload_off():
    """命令写明用 vite.config.ts,环境里带上关热更新的变量;vite.config.ts 认这个变量。"""
    cmd, env = _script()._frontend(5999, 8999)
    assert cmd[cmd.index("--config") + 1] == "vite.config.ts" and cmd[cmd.index("--port") + 1] == "5999"
    assert env == {"VITE_API_BASE": "http://localhost:8999", "PATH2_WEB_NO_HMR": "1"}
    assert "hmr: process.env.PATH2_WEB_NO_HMR ? false : undefined" in (UI / "vite.config.ts").read_text(encoding="utf-8")


def test_page_tests_and_the_screenshot_tool_keep_hot_reload():
    """页面测试与截图工具各起各的前端,不设这个变量。"""
    out = subprocess.run(["git", "grep", "-l", "PATH2_WEB_NO_HMR"], cwd=REPO, capture_output=True, text=True).stdout.split()
    assert not [f for f in out if f.startswith("path2_web_ui/") and f != "path2_web_ui/vite.config.ts"], out


def test_the_backend_watches_only_the_code_directories():
    """后端盯的目录都在,不含仓库根,也不含放代码副本的 .claude。"""
    dirs = [Path(d) for d in backend._RELOAD_DIRS]
    assert [d.relative_to(REPO).as_posix() for d in dirs] == ["path2", "path2_apps", "path2_web"]
    assert all(d.is_dir() for d in dirs)
