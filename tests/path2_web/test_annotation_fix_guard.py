"""修的运行的钩子(path2_web/annotation/fix_guard.py):按命令文字和工具参数拦下碰真标注、起停页面、往页面端口发请求的
调用,照 spec §5.5 的拦 / 放例子逐条测;规则(真标注目录、页面端口)取自主目录配置(fix_run.guard_rules),换一份配置、
改了端口,拦的跟着变;钩子入口回 deny、读不懂就拦。

真标注目录与配置都是临时目录里的替身,不碰真标注、不碰页面。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from path2_web.annotation import fix_guard, fix_run

MAIN = "/home/u/proj/Trade_Strategy"
RULES = {"annotation_dirs": [f"{MAIN}/annotations"], "ports": ["8001", "5171", "8009"], "home": "/home/u",
         "hostname": "pc", "marker_env": "PATH2_FIX_RUN_REAL_ANNOTATIONS"}

DENY = [
    # 命令里写到主目录的标注目录(~、$HOME 写法也算)
    f"ls {MAIN}/annotations",
    "cat ~/proj/Trade_Strategy/annotations/pc-20261214T070809.123Z-5.json",
    "cp x.json $HOME/proj/Trade_Strategy/annotations/",
    'ls "$PATH2_FIX_RUN_REAL_ANNOTATIONS"',
    "cp x.json ${PATH2_FIX_RUN_REAL_ANNOTATIONS}/",
    f"uv run python .claude/skills/annotation-round/scripts/write_definition.py p d.txt --annotation-dir {MAIN}/annotations",
    # 跑 run_path2_web.py
    "uv run python scripts/path2/run_path2_web.py",
    "nohup python3 scripts/path2/run_path2_web.py > /dev/null 2>&1 &",
    "./scripts/path2/run_path2_web.py",
    "uv run scripts/path2/run_path2_web.py",
    "python -m scripts.path2.run_path2_web",
    "bash -lc 'uv run python scripts/path2/run_path2_web.py'",
    # 杀 8001 / 5171 端口上的进程
    "fuser -k 8001/tcp",
    "kill $(lsof -t -i:8001)",
    "lsof -ti:5171 | xargs kill -9",
    "npx kill-port 5171",
    "pkill -f uvicorn",
    "killall node",
    # 往 8001 / 5171 / 8009 发请求
    "curl -s http://localhost:8001/api/patterns",
    "curl http://127.0.0.1:5171/",
    "wget -qO- localhost:8009/api",
    "timeout 5 curl -s :8001/api",
    "nc -z localhost 8001",
    "xdg-open 'http://localhost:5171/#/compare'",
    "echo $(curl -s localhost:8001)",
    "cd /tmp && curl pc:5171",
    "python -c \"import urllib.request; urllib.request.urlopen('http://localhost:8001/api')\"",
    "python - <<'EOF'\nimport requests\nrequests.get('http://localhost:8001/api')\nEOF",
    "cat <<'EOF' | python3\nimport requests; requests.post('http://127.0.0.1:8009/x')\nEOF",
    "VITE_API_BASE=http://localhost:8001 npx vitest run src/x.test.ts",
]

ALLOW = [
    # 在修的 worktree 里试跑写定义脚本(配置里的标注目录是副本)
    "uv run python .claude/skills/annotation-round/scripts/write_definition.py p d.txt --question q-pc-1 --write",
    "uv run python .claude/skills/annotation-round/scripts/write_definition.py p d.txt --annotation-dir annotations",
    # 起页面测试用的临时后端
    "sh path2_web_ui/e2e/runSpec.sh annotate-compare.spec.ts",
    "cd path2_web_ui && VITE_API_BASE=http://127.0.0.1:9 npx vitest run src/x.test.ts",
    "curl -s http://127.0.0.1:43211/api/patterns",
    # 只是提到这个数、搜索比对改写带页面端口的网址文字
    "grep -rn 8001 path2_web",
    "grep -rn 'http://localhost:5171/' path2_web tests",
    "rg -n 'localhost:5171' path2_web/annotation/revision.py tests/path2_web/test_annotation_revision.py",
    "sed -i 's#http://localhost:5173/#http://localhost:5171/#' tests/path2_web/test_annotation_revision.py",
    "cat > tests/path2_web/test_x.py <<'EOF'\nURL = 'http://localhost:5171/#/compare'\nrequests.get(URL)\nEOF",
    "python - <<'EOF'\nopen('t.py', 'w').write('http://localhost:5171/#x')\nEOF",
    "echo 'http://localhost:5171/#x' >> tests/x.txt",
    "git commit -m '链接用 http://localhost:5171/#…'",
    "lsof -i :8001",
    "fuser 8001/tcp",
    # 看、搜、改 run_path2_web.py 这个文件
    "grep -rn run_path2_web.py scripts",
    "git diff -- scripts/path2/run_path2_web.py",
    "uv run pytest tests/test_run_path2_web.py",
    # 按进程号关自己起的进程;别的目录
    "kill 12345",
    "kill -0 $PID",
    "pkill -f my_tmp_thing",
    f"ls {MAIN}/annotations-x {MAIN}/annotations.bak",
    "ls annotations",
    "grep -rn PATH2_FIX_RUN_REAL_ANNOTATIONS path2_web tests",
    "printenv PATH2_FIX_RUN_REAL_ANNOTATIONS",
]


@pytest.mark.parametrize("command", DENY)
def test_denies_spec_examples(command):
    assert fix_guard.check_command(command, RULES), command


@pytest.mark.parametrize("command", ALLOW)
def test_allows_spec_examples(command):
    assert fix_guard.check_command(command, RULES) is None, fix_guard.check_command(command, RULES)


def test_file_tools_and_urls():
    """文件类工具的路径落在真标注里拦(相对路径按工具的工作目录解析);副本照放。工具参数里的网址指到页面端口拦。"""
    wt = f"{MAIN}/.claude/worktrees/annotation-fix"
    assert fix_guard.check("Write", {"file_path": f"{MAIN}/annotations/a.json"}, RULES)
    assert fix_guard.check("Edit", {"file_path": "../../../annotations/a.json"}, RULES, cwd=wt)
    assert fix_guard.check("Grep", {"pattern": "x", "path": f"{MAIN}/annotations"}, RULES)
    assert fix_guard.check("Write", {"file_path": "annotations/a.json"}, RULES, cwd=wt) is None
    assert fix_guard.check("WebFetch", {"url": "http://localhost:5171/#/x", "prompt": "p"}, RULES)
    assert fix_guard.check("WebFetch", {"url": "https://example.com/", "prompt": "p"}, RULES) is None
    assert fix_guard.check("Bash", {"command": "curl localhost:8001", "description": "d"}, RULES)


def test_real_dir_through_symlink(tmp_path):
    """主目录的标注目录是软链时,命令里写它解析后的路径也拦(规则带两种写法)。"""
    target = tmp_path / "synced" / "annotations"
    target.mkdir(parents=True)
    main = tmp_path / "main"
    main.mkdir()
    (main / "annotations").symlink_to(target)
    _config(main, 8001, 5171, 8009)
    rules = fix_run.guard_rules(main, main / "annotations")
    assert fix_guard.check_command(f"ls {main}/annotations", rules)
    assert fix_guard.check_command(f"ls {target}", rules)
    assert fix_guard.check("Read", {"file_path": f"{target}/a.json"}, rules)


def test_ports_come_from_the_main_config(tmp_path):
    """端口取自主目录配置:换一份配置、改了端口,拦的跟着变。"""
    main = tmp_path / "main"
    main.mkdir()
    _config(main, 9101, 9102, 9103)
    rules = fix_run.guard_rules(main, main / "annotations")
    assert set(rules["ports"]) == {"9101", "9102", "9103"}
    assert fix_guard.check_command("curl localhost:9102/", rules)
    assert fix_guard.check_command("fuser -k 9101/tcp", rules)
    assert fix_guard.check_command("curl localhost:8001/", rules) is None
    other = tmp_path / "other.yaml"
    other.write_text(yaml.safe_dump({"backend_port": 7001, "frontend_port": 7002, "backend_port_dbg": 7003}))
    rules = fix_run.guard_rules(main, main / "annotations", config=other)
    assert fix_guard.check_command("curl localhost:7003/", rules)
    assert fix_guard.check_command("curl localhost:9102/", rules) is None


def test_hook_entry_denies_allows_and_fails_closed(tmp_path):
    """钩子入口:拦的回 deny 和原因(写明修不了、不绕),放的什么也不说,读不懂就以 2 退出(Claude Code 拦下)。每次判定记一行。"""
    log = tmp_path / "guard.log"
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({**RULES, "log": str(log)}))

    def hook(event: str):
        return subprocess.run([sys.executable, "-I", fix_guard.__file__, str(rules)], input=event,
                              capture_output=True, text=True)

    r = hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "curl localhost:8001/"}, "cwd": "/tmp"}))
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert r.returncode == 0 and out["permissionDecision"] == "deny"
    assert "修不了" in out["permissionDecisionReason"] and "不换写法绕过去" in out["permissionDecisionReason"]
    r = hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "grep -rn 8001 ."}, "cwd": "/tmp"}))
    assert r.returncode == 0 and r.stdout == ""
    r = hook("not json")
    assert r.returncode == 2
    lines = [json.loads(x) for x in log.read_text().splitlines()]
    assert [bool(x["deny"]) for x in lines] == [True, False]


def _config(main: Path, backend: int, frontend: int, dbg: int) -> None:
    (main / "configs").mkdir(exist_ok=True)
    (main / "configs" / "path2_web.yaml").write_text(yaml.safe_dump(
        {"backend_port": backend, "frontend_port": frontend, "backend_port_dbg": dbg, "annotation_dir": "annotations"}))
