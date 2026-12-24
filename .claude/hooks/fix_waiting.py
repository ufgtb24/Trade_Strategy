"""每次收到用户的话时跑(UserPromptSubmit):标注工具的毛病有改好了在等他看的、没有人在改的,递一行给会话。在客服里递全部的,不管在哪记下,
另递还没问过他修不修的、他说了修等客服安排的;在普通对话里只递它自己记下的;在标注对话里什么也不递(它只走流程,工具的事归客服)。

他打的就是 /annotation-support 时也什么都不递:那条命令自己列全,在它前面抢着叫会话去查、去交,打开客服先贴的说明就出得晚了。

只用标准库(导入 path2_web 要一秒多,他每说一句都得等),所以毛病记录怎么读、什么算断了、什么算还没问过、什么算等客服安排,照抄 path2_web/annotation/fix_window.py
模块说明里的认法:那边改了,这里一起改,tests/path2_web/test_annotation_fix_hook.py 拿两边对。同样因为要快,是哪种对话只看登记和
那一条的 by(在哪种对话里记的),不读对话记录。维修窗口自己不递。出错、超时一律什么也不打印、以 0 退出:不能因为它挡住他说话。
"""
import json
import re
import socket
import subprocess
import sys
from pathlib import Path

NAME = "维修窗口"                         # 查不到窗口现在的名字时用它(fix_window.py 的 NAME)
OPEN = "uv run python .claude/skills/annotation-fix/scripts/window.py open"
DESK = "/annotation-support"               # 他打它开客服、把毛病转给客服


def main_checkout() -> Path:
    """主目录:清单只在那里(worktree 里的 .git 是一个指回去的文件)。"""
    root = Path(__file__).resolve().parents[2]
    git = root / ".git"
    return Path(git.read_text().split("gitdir:", 1)[1].strip()).parents[2] if git.is_file() else root


def machine(main: Path) -> str:
    """这台机器的名字,同 path2_web/config.py 的 machine_name。"""
    conf = main / "configs" / "path2_web.yaml"
    named = re.search(r"^machine:[ \t]*([A-Za-z0-9_]+)", conf.read_text(encoding="utf-8"), re.M) if conf.exists() else None
    return named[1] if named and named[1] != "null" else socket.gethostname()


def alive() -> dict:
    """活着的对话 {编号: agents 的几行};没查成抛出(静默放行)。"""
    r = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True, timeout=2)
    out: dict = {}
    for x in json.loads(r.stdout):
        out.setdefault(x["sessionId"], []).append(x)
    return out


def listed(main: Path, name: str) -> dict:
    """一份登记名单(fix_window.py 的 LISTS);没有、读不出的当空的。"""
    try:
        return json.loads((main / ".git/annotation-fix" / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def he_knows(e: dict) -> bool:
    """fix_window.py 的 _he_knows。"""
    return e.get("source") == "said" or "offered" in e


def unoffered(e: dict) -> bool:
    """fix_window.py 的 unoffered。"""
    if {"offered", "tickets"} & e.keys():
        return False
    return e.get("source") == "said" and "aside" in e and " " not in e["aside"] or (
        e.get("source") in ("moved_out", "counted") and "window" not in e)


def lines(main: Path, me: str) -> list:
    """递给会话的几行;没有要说的为空。"""
    entries = []
    for f in sorted((main / "outputs/annotation_rounds/_tool_bugs").glob("[!.]*.bug")):
        try:
            e = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        # 写坏的、两台同时改留下的冲突副本(里面写的编号是正本的):清单命令会报,这里跳过
        if isinstance(e, dict) and e.get("id") == f.stem and isinstance(e.get("window", {}), dict):
            entries.append(e)
    desk = me in listed(main, "desks.json")
    if not desk and any(e.get("window", {}).get("session") == me for e in entries):
        return []
    entries = [e for e in entries if e.get("status") == "recorded"]
    new = [e for e in entries if desk and unoffered(e)]
    mine = [(e, e.get("window", {})) for e in entries if not {"aside", "tickets"} & e.keys()
            and (desk or e.get("source") == "said" and e.get("session") == me and e.get("by") == "other")]
    if not mine and not new:
        return []
    here = machine(main)
    live = alive() if any(w.get("machine") == here or "to_desk" in e for e, w in mine) else {}
    desk_open = desk or any(s in live for s in listed(main, "desks.json"))
    in_round = any(f for f in main.glob("outputs/annotation_rounds/[!_.]*/*") if f.name == "opened.yaml"
                   or re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d+\.json", f.name)
                   and not any(f.with_name(f.stem + x).exists() for x in (".handback.md", ".report.md")))

    windows = listed(main, "windows.json")                # 登记过的维修窗口(fix_window.py 的 registered)

    def loose(w: dict) -> bool:
        if w and w.get("machine") != here:
            return False
        rows = live.get(w.get("session"), [])
        known = windows.get(w.get("session"))
        if rows and (known is None or "pid" in known and known["pid"] not in [r.get("pid") for r in rows]):
            return False                                  # 没登记的对话:开着就在它手上
        now = {r.get("status") for r in rows}
        return not now or not (now & {"busy", "waiting"} or w.get("waits") in ("look", "answer") or in_round and w.get("beyond"))

    def to_desk(e: dict):                                 # 转给了哪台的客服安排;没有为 None(fix_window.py 的 Board.arranging)
        return e.get("to_desk", {}).get("machine")
    broken = [e for e, w in mine if he_knows(e) and loose(w) and (to_desk(e) is None or to_desk(e) == here and not desk_open)]
    told_fix = [e for e, _ in mine if desk and to_desk(e) == here]
    look, answer = ([e for e, w in mine if w.get("waits") == k and e not in broken] for k in ("look", "answer"))
    if not (broken or look or answer or new or told_fix):
        return []
    done = subprocess.run(["git", "-C", str(main), "log", "HEAD", "--fixed-strings", "--grep=Tool-Bug:", "--format=%B"],
                          capture_output=True, text=True, timeout=2).stdout
    broken, look, answer, new, told_fix = ([e for e in es if f"Tool-Bug: {e['id']}\n" not in done] for es in (broken, look, answer, new, told_fix))
    what, out = [], []
    def seat(e: dict) -> tuple:                           # 在哪台、哪个窗口(它现在的名字;另一台的查不到)
        w = e["window"]
        return w.get("machine"), next((r["name"] for r in live.get(w.get("session"), []) if r.get("name")), NAME)
    for at, name in dict.fromkeys(map(seat, look + answer)):                             # 在另一台的,写明是哪台
        n, m = (sum(seat(e) == (at, name) for e in es) for es in (look, answer))
        parts = [f"有 {n} 处改好了，等你看图"] * bool(n) + [f"有 {m} 处要你定"] * bool(m)
        what.append(f"{'' if at == here else f'{at} 上的'}「{name}」{'，'.join(parts)}")
    if what:
        out.append(f"（自动看到的，不是用户说的）这条回话的结尾带半句：（不急：{'；'.join(what)}。）")
    if broken:
        out.append(f"（自动看到的，不是用户说的）他说过的标注工具毛病有 {len(broken)} 处没有人在改了。答完他就跑 `{OPEN} "
                   f"{' '.join(e['id'] for e in broken)}`，照打印的做，不用跟他提")
    if told_fix:
        out.append(f"（自动看到的，不是用户说的）他在别的对话里说了修、等你安排的有 {len(told_fix)} 处：{' '.join(e['id'] for e in told_fix)}。答完他就照说明"
                   f"「别的对话发来消息」查原因、分好窗口直接交（`{OPEN} <编号> --arranged`），不问他修不修")
    if new:
        out.append(f"（自动看到的，不是用户说的）还没问过他修不修的有 {len(new)} 处：{' '.join(e['id'] for e in new)}。他在聊别的：答完，末尾加一行"
                   f"「又转来 {len(new)} 件工具毛病，聊完这件我再拿给你看」（说过的不重复）；没在聊别的：照说明查原因、摆给他")
    return out


if __name__ == "__main__":
    try:
        said = json.load(sys.stdin)
        if not said.get("prompt", "").lstrip().startswith(DESK):
            print("\n".join(lines(main_checkout(), said["session_id"])), end="")
    except Exception:                            # noqa: BLE001  见模块说明:宁可不说
        pass
