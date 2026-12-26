"""给页面测试造维修看板的数据(e2e/annotationBackend.py 读的 desk/ 与 rounds/):几件毛病各停在不同的一步,连同它们归的窗口、当主目录用的临时仓库。

    python path2_web_ui/e2e/repairRecords.py <后端目录> <哪一套> <开着的对话,JSON>

哪一套:pick 只有「维修窗口」里一件等他选改法;picks 再加「维修窗口 2」里一件等他选改法;look 一件等他看图、一件等他选改法;board 四组都有(照用户点过头的那张图);rest 是那张图
上没有的各种;none 清空。每次先清掉
上一套。开着的对话是 `claude agents --json` 那样的几行,进程号由测试给。由测试调起、不给人手动运行。
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from path2_web.annotation import fix_window as F  # noqa: E402
from path2_web.annotation import tool_bugs as tb  # noqa: E402

ONE, TWO, DESK, TALK, GONE = (f"{i}0000000-aaaa-bbbb-cccc-000000000000" for i in range(1, 6))
MACHINE = "e2e"
NOW = dt.datetime.now(dt.timezone.utc)
SHOWN = """CBUS 上 1-30 往后拨一格，停在 1-31；那天不开盘，图上的线画在前一个交易日。
http://127.0.0.1:5190/e2e/1.png

存下的也是 1-31：
  start: 2023-01-31"""      # 图由测试拦下来给,不碰真的发图服务


def main() -> None:
    root, which, rows = Path(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3])
    rounds, desk, repo = root / "rounds", root / "desk", root / "desk/main"
    for d in (tb.bug_dir(rounds), rounds / "W底"):
        shutil.rmtree(d, ignore_errors=True)
    if not repo.is_dir():
        repo.mkdir(parents=True)
        for args in (["init", "-q", "-b", "work"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        for s in (ONE, TWO, GONE):
            F.register(repo, s, "测试")
        F.register(repo, DESK, "测试", kind=tb.DESK)
    (desk / "agents.json").write_text(json.dumps(rows), encoding="utf-8")

    def noted(text: str, *, quote: str = "", ago: dt.timedelta = dt.timedelta(), **kw) -> str:
        return tb.record_said(rounds, rnd="W底/2026-12-14-1", step="第 3 步", quotes=[quote or text], summary=text, machine=MACHINE,
                              now=NOW - ago, **kw)["id"]

    def given(bug: str, session: str, mins: float | None = None, **more) -> None:
        since = {"since": tb._iso(NOW - dt.timedelta(minutes=mins))} if mins is not None else {}
        tb.put(rounds, [bug], window={"session": session, "machine": MACHINE, "at": tb._iso(NOW), **since, **more})

    def big(text: str) -> None:
        folder = repo / ".scratch/x-implementation"
        tb.put(rounds, [noted(text)], tickets={"dir": str(folder.relative_to(repo)), "machine": MACHINE})
        (folder / "issues").mkdir(parents=True, exist_ok=True)
        for i in range(5):
            (folder / f"issues/0{i}-x.md").write_text(f"Status: ready-for-agent\nProgress: {'done' if i < 2 else 'not-started'}\n", encoding="utf-8")
    if which == "none":
        return
    if which == "rest":
        given(noted("存过了 save 还能点"), TWO)
        given(noted("框的结束日改了，图上还是旧的"), TALK)
        given(noted("撤销以后 note 没有跟着回来"), GONE)
        (repo / ".scratch/x-implementation/questions").mkdir(parents=True, exist_ok=True)
        (repo / ".scratch/x-implementation/questions/Q01-x.md").write_text("Status: open\n", encoding="utf-8")
        big("标注要能两台电脑一起做")
        given(noted("题面里的日期点不开"), ONE)
        given(noted("feature 改名以后旧的还列着"), ONE)
        tb.put(rounds, [noted("symbol 输入框不认小写")], window={"session": "far", "machine": "upc", "at": tb._iso(NOW)})
        noted("逐天题的顺序和图上不一样", ago=dt.timedelta(days=1), aside=True, by=tb.MARKING)
        tb.put_aside(rounds, noted("样本能不能按形状排"), "在走 wayfinder")
        return
    if which in ("pick", "picks"):
        given(noted("框和样本怎么连"), ONE, 5.5, waits=tb.ANSWER)
        if which == "picks":
            given(noted("逐天题按同一条反馈并成一道"), TWO, 3.5, waits=tb.ANSWER)
        return
    look = noted("日期拨到哪天就停在哪天，不再变回前一个交易日", quote="CBUS 这张，1-30 之后是 2-01，我拨动不到 1-31")
    given(look, ONE, 12.5, waits=tb.LOOK)
    tb.put(rounds, [look], shown=SHOWN)
    given(noted("逐天题按同一条反馈并成一道", ago=dt.timedelta(days=1)), TWO, 3.5, waits=tb.ANSWER)
    if which == "look":
        return
    given(noted("答题时的 note 换成和写反馈一样的原话框"), ONE, 8.5)
    given(noted("features 页加一个新建入口"), ONE)
    given(noted("反馈面板没有改动时 save 是灰的"), TWO, 20, waits=tb.OK)
    given(noted("题面按股票分条", ago=dt.timedelta(days=3)), TWO, 26 * 60, waits=tb.OK, beyond=True)
    noted("题干先说「这两条」，后面才列出是哪两条", ago=dt.timedelta(days=2), aside=True, offered=True)
    tb.record_moved_out(rounds, rnd="W底/2026-12-14-1", step="第 4 步", place="q-pc-3", reason="交还前的检查把先拿掉的条件当成后改的", errors=["x"],
                        machine=MACHINE)
    big("反馈改成说一句、会话填好、看图点头才存")
    done = noted("点了 save 以后按钮变灰")
    tb.put(rounds, [done], shown="存好了，save 就是灰的；再改一个字又点得了。\nhttp://127.0.0.1:9/gone/1.png")
    tb.update(rounds, done, machine=MACHINE, status=tb.FIXED)
    (rounds / "W底").mkdir(exist_ok=True)
    (rounds / "W底/2026-12-14-1.json").write_text(json.dumps({"format": "path2_web.revision_round/2", "pattern": "W底"}), encoding="utf-8")


if __name__ == "__main__":
    main()
