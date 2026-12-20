"""把对话记录按用户的每次发言切成小段,供「边看边诊断」按序读(只读对话记录,输出写到给定目录)。

用法:uv run python split_segments.py 输出目录 对话记录.jsonl
每段一个文件:用户这句话之前的会话内容(会话的话全文、工具调用只计数)+ 他这句话。
毛病记录传空(不标「已记」),免得提前知道哪句话后来被记成毛病。
只打印段数与每段的时刻、字数,不打印内容。
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from path2_web.annotation import verbatim  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "transcript", ROOT / ".claude/skills/annotation-round/scripts/transcript.py")
T = importlib.util.module_from_spec(spec)
sys.modules["transcript"] = T
spec.loader.exec_module(T)


def main() -> None:
    out, src = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    reader = T._Reader(verbatim, [], 10 ** 9, None)
    items = []
    words = T._his_words(src, verbatim)
    for no, e in T._load(src):
        at = T._time(e.get("timestamp"))
        spot = T.Spot(f"[{no}]", at, (at.timestamp() if at else float("inf"), 1, no))
        items.extend(reader._items(e, spot, words.get(no, [])))
    items.sort(key=lambda it: it.order)
    segs, cur = [], []
    for it in items:
        cur.append(it)
        if it.who.startswith("他"):
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    for i, seg in enumerate(segs, 1):
        last = seg[-1]
        at = last.at.strftime("%m-%d_%H%M") if last.at else "none"
        text = "\n".join(T._render([src], seg, 10 ** 9, None)[3:])
        (out / f"{i:03d}_{at}.txt").write_text(text + "\n", encoding="utf-8")
        print(f"{i:03d} {at} {last.where} {len(text)}字")


if __name__ == "__main__":
    main()
