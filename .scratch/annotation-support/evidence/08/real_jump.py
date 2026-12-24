"""票 08 的真跳:在真桌面上试三样——弹出来的窗口、最小化的窗口、在别的工作区的窗口,能不能从看板跳过去。

    .venv/bin/python .scratch/annotation-support/evidence/08/real_jump.py

会抢键盘:约 15 秒里弹一个试跳用的终端窗口(和维修窗口同一种弹法,里面不是会话,只有一行字),来回跳三次,每次停一秒多,最后关掉它、回到你原来的
窗口。先倒数 5 秒。跳用的就是产品里的那段(path2_web/annotation/fix_jump.py 的 _window_of、_raise);成没成另外问一遍窗口管理器,不听它自己说。
结果打印出来,也写进同目录的 real-jump.json。

--pop-with 是换一条命令来弹(在不显示的屏幕上预先核这个脚本用),--out 是结果写到哪。
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from path2_web.annotation import fix_jump as J  # noqa: E402
from path2_web.annotation import fix_launch as L  # noqa: E402
from path2_web.annotation import raise_window as R  # noqa: E402

LOOK = 1.3          # 跳过去以后停几秒,让人看得见


class Screen:
    """自己另开一条连接问窗口管理器:谁在最前、窗口在哪个工作区、是不是最小化;把试跳的窗口摆成要试的样子。"""

    def __init__(self) -> None:
        self.x = R._load()
        self.x.XIconifyWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int]
        self.d = self.x.XOpenDisplay(None)
        if not self.d:
            raise SystemExit("连不上屏幕：在你平时用的终端里跑")
        self.root = self.x.XDefaultRootWindow(self.d)

    def atom(self, name: str) -> int:
        return self.x.XInternAtom(self.d, name.encode(), 0)

    def ask(self, window: int, name: str) -> list[int]:
        kind, form, n, more = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong()
        got = ctypes.POINTER(ctypes.c_ulong)()
        self.x.XGetWindowProperty(self.d, window, self.atom(name), 0, 4096, 0, 0, ctypes.byref(kind), ctypes.byref(form), ctypes.byref(n),
                                  ctypes.byref(more), ctypes.byref(got))
        return [got[i] for i in range(n.value)] if got else []

    def active(self) -> int:
        return next(iter(self.ask(self.root, "_NET_ACTIVE_WINDOW")), 0)

    def desktop(self) -> int:
        return next(iter(self.ask(self.root, "_NET_CURRENT_DESKTOP")), -1)

    def hidden(self, window: int) -> bool:
        return self.atom("_NET_WM_STATE_HIDDEN") in self.ask(window, "_NET_WM_STATE")

    def minimize(self, window: int) -> None:
        self.x.XIconifyWindow(self.d, window, 0)
        self.x.XSync(self.d, 0)

    def send_to(self, window: int, desktop: int) -> None:
        e = R._Event(message=R._Message(type=R.CLIENT_MESSAGE, send_event=1, display=self.d, window=window, message_type=self.atom("_NET_WM_DESKTOP"),
                                        format=32, data=(desktop, R.PAGER, 0, 0, 0)))
        self.x.XSendEvent(self.d, self.root, 0, R.TO_WM, ctypes.byref(e))
        self.x.XSync(self.d, 0)


def until(true, seconds: float = 3.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if true():
            return True
        time.sleep(0.03)
    return bool(true())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pop-with", help="弹窗用的命令,脚本的路径接在末尾;缺省同维修窗口")
    ap.add_argument("--out", default=str(Path(__file__).with_name("real-jump.json")))
    ap.add_argument("--wait", type=int, default=5, help="倒数几秒")
    a = ap.parse_args()
    os.environ.pop(L.BIN_ENV, None)                       # 这里就是要真的
    s = Screen()
    for n in range(a.wait, 0, -1):
        print(f"\r{n} 秒后开始，约 15 秒，这期间别碰键盘鼠标 ", end="", flush=True)
        time.sleep(1)
    print()
    home, results, pid = s.active(), {}, 0
    here = (os.environ.get("DISPLAY", ""), os.environ.get("XAUTHORITY", ""))
    with tempfile.TemporaryDirectory() as tmp:
        note, script = Path(tmp) / "pid", Path(tmp) / "script.sh"
        script.write_text(f'echo $$ > {shlex.quote(str(note))}\necho "试跳用的窗口，几秒后自己关掉"\nexec sleep 120\n', encoding="utf-8")
        try:
            subprocess.run([*shlex.split(a.pop_with), str(script)] if a.pop_with else L._command(REPO, str(script)), capture_output=True, timeout=10)
            if not until(lambda: note.exists() and note.read_text().strip(), 10):
                print("试跳用的窗口没弹出来")
                return 1
            pid = int(note.read_text())
            seat = J._window_of([{"pid": pid}])
            if not seat:
                print("弹出来的窗口查不到窗口号")
                return 1
            window = int(seat[0])
            until(lambda: s.active() == window)
            time.sleep(LOOK)

            def back() -> None:
                if home:
                    J._raise(str(home), *here)

            def go(name: str, set_up, ready) -> None:
                back()
                set_up()
                if not until(lambda: ready() and s.active() != window):
                    results[name] = {"ok": None, "why": "没摆成要试的样子，没试"}
                    return
                t = time.monotonic()
                said = J._raise(*seat)
                took = round((time.monotonic() - t) * 1000)
                on_top = until(lambda: s.active() == window, 0.5) and not s.hidden(window)
                same = s.ask(window, "_NET_WM_DESKTOP")[:1] == [s.desktop()]
                results[name] = {"ok": said and on_top and same, "said": said, "on_top": on_top, "same_desktop": same, "ms": took}
                time.sleep(LOOK)
            first = s.desktop()
            other = next((i for i in range(len(s.ask(s.root, "_NET_DESKTOP_NAMES")) and (s.ask(s.root, "_NET_NUMBER_OF_DESKTOPS") or [1])[0]) if i != first), None)
            go("弹出来的窗口", lambda: None, lambda: True)
            go("最小化的窗口", lambda: s.minimize(window), lambda: s.hidden(window))
            if other is None:
                results["别的工作区的窗口"] = {"ok": None, "why": "只有一个工作区，没试"}
            else:
                go("别的工作区的窗口", lambda: s.send_to(window, other), lambda: s.ask(window, "_NET_WM_DESKTOP")[:1] == [other] and s.desktop() == first)
            back()
        finally:
            if pid:
                os.kill(pid, signal.SIGTERM)
    for name, r in results.items():
        print(f"{name}：{'跳过去了' if r['ok'] else r.get('why') or '没跳过去'}{f'（{r['ms']} 毫秒）' if 'ms' in r else ''}")
    Path(a.out).write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if results and all(r["ok"] for r in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
