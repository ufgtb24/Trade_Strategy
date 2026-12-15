"""e2e 专用:摆一道要过事实核对的题、贴一条要过事实核对的说明。真流程里会话带 --hold 写成稿、派核对员照稿核、核过再
--from 摆或 post 贴(annotation-round 的 references/agents.md);页面测试不派核对员,这里替它写一份「核过、对的」的
核对结果,三步连着走完。

    python path2_web_ui/e2e/factchecked.py questions.py place <pattern> <摆题参数…> --rounds-dir <临时轮次目录>
    python path2_web_ui/e2e/factchecked.py remarks.py write|remark <pattern> <参数…> --rounds-dir <临时轮次目录>
                                           [--annotation-dir <…>] [--mapping <…>]

由测试调起、不给人手动运行,所以从命令行取参数。打印的与直接摆、直接写时一样(多一行「稿写好了」);任一步没成以那一步
的退出码退出。稿与核对结果都写进临时轮次目录的 <pattern>/factcheck/。只给临时轮次目录用。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
SCRIPTS = REPO / ".claude" / "skills" / "annotation-round" / "scripts"
_COMMON = ("--annotation-dir", "--mapping", "--apps-pkg")     # post 也要带的试跑参数


def _value(argv: list, flag: str):
    return argv[argv.index(flag) + 1] if flag in argv else None


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    helpers = _load("_e2e_factcheck_helpers", REPO / "tests" / "path2_web" / "factcheck_helpers.py")
    script, argv = sys.argv[1], sys.argv[2:]
    rounds = _value(argv, "--rounds-dir")
    if rounds is None:
        print("要给 --rounds-dir(临时轮次目录)")
        return 2
    mod = _load(f"_e2e_{Path(script).stem}", SCRIPTS / script)
    tmp = Path(rounds) / argv[1] / "factcheck"          # 稿和核对结果放一处(同 skill 的约定)
    tmp.mkdir(parents=True, exist_ok=True)
    if script == "questions.py":
        return helpers.cli_place(mod.main, argv, Path(rounds), tmp)
    common = [x for flag in _COMMON if (v := _value(argv, flag)) is not None for x in (flag, v)]
    return helpers.cli_post(mod.main, argv, Path(rounds), tmp, common=common)


if __name__ == "__main__":
    raise SystemExit(main())
