"""验收 1(规则一,账本副本上):重演 11-17 那次 f-pc-92 的 QBTS 05-08、05-09。
起点是主目录 outputs/annotation_rounds/new_step/2026-11-16-2.mapping-before.yaml(11-17 之前的账本,旧格式)的拷贝,
在拷贝上转成新格式;对话记录照他 11-17 发的两条消息(原字取自他的输入历史:那天的会话记录已被 cc 清掉)写成一份。
命令行照 SKILL 的写法跑 ledger.py(--mapping / --annotation-dir / --rounds-dir 都指向临时目录)。
用法:cd <worktree> && uv run python <本文件> <输出 md>
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from path2_web.annotation import ledger as L

SRC = Path("/home/yu/PycharmProjects/Trade_Strategy/outputs/annotation_rounds/new_step/2026-11-16-2.mapping-before.yaml")
OUT = Path(sys.argv[1])
CLI = ".claude/skills/annotation-round/scripts/ledger.py"
# 他 11-17 发的两条消息(输入历史里 05:15、10:02 那两条;钟点原样当 UTC 写,时区没核,这里只用来排先后)
READING_MSG = ("2026-11-17T05:15:00Z", "按当初点的阶跃来读，保持原版\n开始写决策票和实施票")
DAYS_MSG = ("2026-11-17T10:02:00Z",
            "但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答。\n"
            "而且「阶跃放量不够」是一个 setback 毛病，不是 invalidate 毛病，05-08→05-09 位于后发生的 new_plat 阶段，"
            "应该能覆盖先发生的 step 阶段的「放量不够」问题，对么？\n"
            "所以你不但越权替我回答，还没有按照现有架构的逻辑做判断，回答错了。")
DAYS = ["say", "days", "f-pc-92", "2025-05-08", "2025-05-09"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_transcript(path, said):
    rows = []
    for i, (at, text) in enumerate(said, 1):
        rows.append({"type": "user", "origin": {"kind": "human"}, "sessionId": "s-1117", "uuid": f"u-{i}",
                     "timestamp": at.replace("Z", ".000Z"), "message": {"role": "user", "content": text}})
        rows.append({"type": "assistant", "sessionId": "s-1117", "uuid": f"a-{i}", "timestamp": at.replace("Z", ".000Z"),
                     "message": {"role": "assistant", "content": [{"type": "text", "text": "（会话的回话）"}]}})
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def days_now(mp):
    s = yaml.safe_load(mp.read_text(encoding="utf-8"))["session"]
    user = {k: (v.get("value"), v.get("quote"), v.get("at")) for k, v in ((s.get("user") or {}).get("places") or {}).items()
            if k.startswith("days f-pc-92")}
    mine = ((s.get("by_session") or {}).get("days") or {}).get("f-pc-92") or {}
    return user, {d: (v.get("value"), v.get("why")) for d, v in mine.items()}


lines = ["# 规则一：在账本副本上重演 11-17 的 f-pc-92 QBTS 05-08、05-09", ""]
before = sha(SRC)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    mp = td / "mapping.yaml"
    shutil.copy(SRC, mp)
    L.write_session(mp, L.load(mp).session, replace_legacy=True)
    (td / "annotations").mkdir()
    tr = td / "1117.jsonl"
    write_transcript(tr, [READING_MSG, DAYS_MSG])
    base = ["uv", "run", "python", CLI, "new_step", "--mapping", str(mp), "--annotation-dir", str(td / "annotations"),
            "--rounds-dir", str(td / "rounds")]
    lines += [f"起点：`{SRC.name}` 的拷贝（sha256 `{before}`），转成新格式；f-pc-92 这两天起点上："
              f"{days_now(mp)}", ""]

    def run(title, args):
        b = sha(mp)
        r = subprocess.run(base + args, capture_output=True, text=True)
        lines.extend([f"## {title}", "", "```", "$ ledger.py new_step " + " ".join(a if " " not in a else repr(a) for a in args),
                      (r.stdout + r.stderr).strip(), f"(退出码 {r.returncode}；账本{'没动' if sha(mp) == b else '改了'})", "```",
                      "", f"之后 f-pc-92 这两天：他说的 {days_now(mp)[0]}；skill 判的 {days_now(mp)[1]}", ""])
        return r.returncode

    rc1 = run("1. 会话从他对读法的回答推出「还算」，要记成他说的 → 应被拒",
              [*DAYS, "--value", "upheld", "--quote", "按当初点的阶跃来读，保持原版", "--at", READING_MSG[0],
               "--transcript", str(tr)])
    rc2 = run("2. 同一推断只能记成 skill 判的",
              ["judge", "f-pc-92", "2025-05-08", "2025-05-09", "--value", "upheld",
               "--why", "从他对 f-pc-92 读法的回答推出（按当初点的阶跃来读）"])
    rc3 = run("3. 他回一条点名这两天的消息说不算 → 记成他说的，换掉 skill 那条",
              [*DAYS, "--value", "cleared", "--quote",
               "但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答。",
               "--at", DAYS_MSG[0], "--transcript", str(tr)])
    user, mine = days_now(mp)
    ok = (rc1 == 1 and rc2 == 0 and rc3 == 0 and {k: v[0] for k, v in user.items()} ==
          {"days f-pc-92 2025-05-08": "cleared", "days f-pc-92 2025-05-09": "cleared"} and not mine)
after = sha(SRC)
lines.insert(1, f"结论：{'过' if ok else '没过'}（1 被拒、2 记成 skill 判的、3 记成他说的且 skill 那两条拿掉）。"
                f"源文件读前读后 sha256 {'一样' if before == after else '不一样!'}。")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("ok" if ok and before == after else "FAIL")
