"""e2e 专用的后端:标注目录换成测试给的临时目录,机器名固定,扫描输出在标注目录旁的 outputs/,轮次目录(题)在标注
目录旁的 rounds/,配置只在内存里覆盖、不落盘;其余配置照 configs/path2_web.yaml(读同一份训练段副本;那里的端口不用,端口由测试给)。

e2e 会写批次文件、建扫描、删扫描、改配置,绝不能碰用户的标注目录(annotations/,两台机器同步、只增不删)和用户开着的
后端:要后端的 spec 各起一个这样的后端(e2e/annotateHelpers.ts 的 startBackend),把页面发往后端的请求都转到它这里。

    python path2_web_ui/e2e/annotationBackend.py <端口> <标注目录> <机器名> [<mapping 目录>]

由测试调起、不给人手动运行,所以从命令行取参数。标注目录必须已存在、且不在仓库的 annotations/ 下。
给了 mapping 目录时,app 的 mapping 文件改从那里读(<mapping 目录>/<app>.yaml,格式见 path2_web/mapping.py),
不读 path2_apps/<app>/mapping.yaml:compare 的 e2e 用手写的 mapping,不往 path2_apps/ 里写文件。
维修看板要问的真东西也换掉,不碰用户开着的对话和桌面,都在标注目录旁的 desk/ 里:agents.json 是开着哪些对话(没有这个文件就是一个都没开),
bin/raise-window 是把窗口调到最前的命令(没有就去不成),main/ 给了就拿它当主目录。前端端口照这一次运行的。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def main() -> None:
    import uvicorn

    from path2_web import api
    from path2_web.annotation import fix_launch, fix_window
    from path2_web.app import create_app
    from path2_web.config import annotation_dir, load_config

    port, adir, machine = int(sys.argv[1]), Path(sys.argv[2]).resolve(), sys.argv[3]
    if len(sys.argv) > 4:
        from path2_web import mapping

        mdir = Path(sys.argv[4]).resolve()
        mapping.mapping_path = lambda mod: mdir / f"{mod.__name__.split('.')[-2]}.yaml"
    real = annotation_dir(load_config()).resolve()
    if not adir.is_dir() or adir == real or real in adir.parents:
        raise SystemExit(f"标注目录不合格(必须是已存在的临时目录,不能是 {real}):{adir}")
    desk = adir.parent / "desk"
    os.environ[fix_launch.BIN_ENV] = str(desk / "bin")

    def agents() -> dict:
        out: dict = {}
        for row in json.loads(f.read_text(encoding="utf-8")) if (f := desk / "agents.json").exists() else ():
            out.setdefault(row["sessionId"], []).append(row)
        return out
    fix_window.agents = agents
    real_main = api._main_checkout
    api._main_checkout = lambda: desk / "main" if (desk / "main").is_dir() else real_main()
    # 轮次目录(题)在标注目录旁的 rounds/:测试摆题、读回都指这里,不碰主目录的 outputs/annotation_rounds
    cfg = {**load_config(), "annotation_dir": str(adir), "machine": machine, "rounds_dir": str(adir.parent / "rounds")}
    if port_of_page := os.environ.get("PATH2_E2E_FRONTEND_PORT"):
        cfg["frontend_port"] = int(port_of_page)
    app = create_app(config_override=cfg, outputs_root=str(adir.parent / "outputs"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
