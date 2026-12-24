"""把一个终端窗口调到最前(X11):`python raise_window.py <窗口号>`,环境里的 DISPLAY、XAUTHORITY 指是哪块屏幕。

向根窗口发 _NET_ACTIVE_WINDOW(EWMH),由窗口管理器去做:最小化的会还原。在别的工作区的,先发 _NET_CURRENT_DESKTOP 切过去:只发前一条,mutter 不切工作区,
窗口还是看不见。发完等它真成了最前的窗口才算成,以 0 退出;
窗口已经不在、窗口管理器没照做、连不上屏幕,以 1 退出,不打印什么。

单独一个进程跑(fix_jump.py 起它):Xlib 碰到出错的缺省做法是结束整个进程,不能让它带走网页的后端。只用标准库和系统自带的 libX11。
"""
from __future__ import annotations

import ctypes
import sys
import time

WAIT = 1.0                                  # 发完等它到最前最多几秒(待验证)
CARDINAL, WINDOW, CLIENT_MESSAGE = 6, 33, 33    # XA_CARDINAL、XA_WINDOW;ClientMessage 的事件号
TO_WM = (1 << 19) | (1 << 20)               # SubstructureNotifyMask | SubstructureRedirectMask:窗口管理器收得到
PAGER = 2                                   # 是用户点名要的,不是程序自己要抢:不会只在任务栏里闪一下
EVERY_DESKTOP = 0xFFFFFFFF                  # 窗口在每个工作区都显示时,它的工作区号是这个


class _Message(ctypes.Structure):
    """Xlib 的 XClientMessageEvent。"""
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int), ("display", ctypes.c_void_p),
                ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong), ("format", ctypes.c_int), ("data", ctypes.c_long * 5)]


class _Event(ctypes.Union):
    """Xlib 的 XEvent:照它的大小垫满。"""
    _fields_ = [("message", _Message), ("pad", ctypes.c_long * 24)]


def _load() -> ctypes.CDLL:
    """libX11,用到的几个函数写好参数类型:不写的话 64 位的指针会被截掉一半。"""
    x = ctypes.CDLL("libX11.so.6")
    x.XOpenDisplay.restype, x.XOpenDisplay.argtypes = ctypes.c_void_p, [ctypes.c_char_p]
    x.XDefaultRootWindow.restype, x.XDefaultRootWindow.argtypes = ctypes.c_ulong, [ctypes.c_void_p]
    x.XInternAtom.restype, x.XInternAtom.argtypes = ctypes.c_ulong, [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p]
    x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x.XFree.argtypes = [ctypes.c_void_p]
    x.XGetWindowProperty.argtypes = [
        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long, ctypes.c_int, ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong))]
    return x


def raise_window(window: int) -> bool:
    """把它调到最前;真到了最前为真。"""
    x = _load()
    screen = x.XOpenDisplay(None)
    if not screen:
        return False
    root = x.XDefaultRootWindow(screen)

    def ask(name: bytes, of: int = root, kind_of: int = WINDOW) -> list[int]:
        """一个窗口(缺省是根窗口)上这一项列着的数。"""
        kind, form, n, more = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong()
        got = ctypes.POINTER(ctypes.c_ulong)()
        x.XGetWindowProperty(screen, of, x.XInternAtom(screen, name, 0), 0, 4096, 0, kind_of, ctypes.byref(kind), ctypes.byref(form),
                             ctypes.byref(n), ctypes.byref(more), ctypes.byref(got))
        found = [got[i] for i in range(n.value)]
        if got:
            x.XFree(got)
        return found

    def tell(name: bytes, about: int, *data: int) -> None:
        """请窗口管理器做一件事。"""
        e = _Event(message=_Message(type=CLIENT_MESSAGE, send_event=1, display=screen, window=about,
                                    message_type=x.XInternAtom(screen, name, 0), format=32, data=data))
        x.XSendEvent(screen, root, 0, TO_WM, ctypes.byref(e))
    if window not in ask(b"_NET_CLIENT_LIST"):
        return False
    active, desktop = b"_NET_ACTIVE_WINDOW", ask(b"_NET_WM_DESKTOP", window, CARDINAL)
    if desktop and desktop[0] != EVERY_DESKTOP and desktop != ask(b"_NET_CURRENT_DESKTOP", kind_of=CARDINAL):
        tell(b"_NET_CURRENT_DESKTOP", root, desktop[0])
    tell(active, window, PAGER)
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        x.XSync(screen, 0)
        if ask(active) == [window]:
            return True
        time.sleep(0.02)
    return False


if __name__ == "__main__":
    sys.exit(0 if raise_window(int(sys.argv[1])) else 1)
