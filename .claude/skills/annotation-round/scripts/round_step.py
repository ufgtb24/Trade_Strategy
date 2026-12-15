"""记下一轮走到哪一步(会话侧命令):页头「下一步」一格和开头判断都照它记的认。存在哪、怎么认第几步见
path2_web/annotation/round_step.py 的模块说明;这里只是外壳。

    P=.claude/skills/annotation-round/scripts/round_step.py
    uv run python $P asked <R>       # 出题完:题都摆上页面、开轮那条消息发出 → 第 3 步 答题(该他)
    uv run python $P answered <R>    # 答题完:他说「答完了」或「先改吧」 → 第 4 步 改版中
    uv run python $P revised <R>     # 改版完:app 改完、账记完,接下来是交还前的检查与交还(仍是第 4 步)
    uv run python $P show <P>        # 这个 pattern 现在第几步(只读)

定格就是开轮(round 文件在 = 第 2 步 出题中),交还前的检查带 --text 存下交还那几句就是交还(回到第 1 步):这两处
不用这条命令记。<R> 是本轮的 round 文件。

记下打印「记下：…」,已经记到这一步打印「已经记过：…」,都以 0 退出;不记(round 文件不在、已交还、往回记等)打印
「没记：」加每条原因,以 1 退出,什么也不写。show 另有 --rounds-dir(轮次目录,试跑用;缺省是本仓库的
outputs/annotation_rounds)。末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"
_NAMES = {1: "看图,该他", 2: "出题中,该你", 3: "答题,该他", 4: "改版中,该你"}


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="记下一轮走到哪一步")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for step, what in (("asked", "出题完:题都摆上页面、开轮那条消息发出"),
                       ("answered", "答题完:他说「答完了」或「先改吧」"),
                       ("revised", "改版完:app 改完、账记完")):
        p = sub.add_parser(step, help=what)
        p.add_argument("round", help="本轮的 round 文件 outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json")
    p = sub.add_parser("show", help="这个 pattern 现在第几步(只读)")
    p.add_argument("pattern", help="标注里的 pattern 名")
    p.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
    return ap


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    from path2_web.annotation import round_step as S
    from path2_web.config import load_config, machine_name, rounds_dir
    try:
        cfg = load_config()
        if a.cmd == "show":
            st = S.status(Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg), a.pattern)
            where = f"{st.round}," if st.round else ""
            print(f"{a.pattern}:{where}第 {st.step} 步,共 {S.TOTAL} 步({_NAMES[st.step]};步记录 {st.last or '还没记过'})")
            for p in st.problems:
                print(f"- 注意:{p}")
            return 0
        R = Path(a.round)
        entry = S.record(R, a.cmd, machine=machine_name(cfg))
        step = S.STEP_OF[a.cmd]
        print(f"{'记下' if entry else '已经记过'}：{R.stem} {a.cmd},第 {step} 步,共 {S.TOTAL} 步({_NAMES[step]})")
        return 0
    except S.Refused as e:
        print("没记：")
        for r in e.reasons:
            print(f"- {r}")
        return 1
    finally:
        print(REREAD)


if __name__ == "__main__":
    raise SystemExit(main())
