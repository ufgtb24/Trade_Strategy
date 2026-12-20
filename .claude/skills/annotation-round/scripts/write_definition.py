"""把他同意的 pattern 定义写进标注:他在答题那一块对起草题点了「好」之后写(references/between-rounds.md「写进定义」)。

用法：
    uv run python .claude/skills/annotation-round/scripts/write_definition.py <pattern> [<文本文件>]
        [--question <起草题题号> [--write]] [--transcript <对话记录> ...] [--mapping <pattern>=<mapping 文件> ...]
        [--rounds-dir <轮次目录>] [--annotation-dir <标注副本目录>]

文本文件是新定义的全文（UTF-8，末尾空行会去掉；纯文字，不写引用的标记）。不带 --question 只预览（起草时看）：打印现在的
定义、要写成的定义，和定义里用户标过的引用、退出哪几处原样带过去、哪几处落在改了的字上不再带（不再带的照认引用的规则
现认，退出的那几个字可能又被自动匹配认回去：摆题时连同这一条说清）。预览之后照 references/between-rounds.md「写进定义」
把新句、旧句、出处、会话加的字摆成起草题。

--question 是他点了「好」的那道起草题：题里要有改这个 pattern 定义的一处、他点的是「好」；定义还得是起草时那一版
（之后页面上又改过就不写，重新起草）；规则二在写入当时再核一遍（出处逐字找得到、新加改了的字他没说过的都标了会话加，
path2_web/annotation/draft.py）；同一道题里别的几处（已经照这道题写进去的除外）也都还写得了才写，免得只写进他同意的
一半。带 --question 时文本文件可以不给（取题里的全文），给了就得和它一字不差。不带 --write
只预览这些；带 --write 才写：经 path2_web/annotation/store.py 的 append_batch 新写一个批次文件（与网页保存同一个写入
函数，先校验、不改已有文件），带会话代写的标记和这道题的题号（store 模块说明「会话代写的批次」），不管开没开着一轮；
base 取读出的最后一次修改。pattern 的其它键（flags）原样保留；带引用的各行（definition_lines）照
path2_web/annotation/pattern_write.py 换到新文字上，没动到的引用、退出原样留着。只比纯文字：文字一样就是没有变化
（写过了），不写。有冲突或未同步的修改时不写，先报出来。

--transcript：核「对话 <日期>「原话」」出处用的对话记录（可给几次）；起草题摆题时用过的、这次对话的记录自动带上。
--mapping：核「账本 …」出处时直接给某个 pattern 的 mapping 文件（试跑用，可给几次；缺省按注册表找写了它的 app）。
--rounds-dir：轮次目录（试跑用；缺省是配置的 rounds_dir，与页面后端同一份）。
--annotation-dir 给重放与修的运行用,平时不带:这一次读和写的标注改成那个目录(标注副本),配置里的标注目录碰都
不碰;相对路径按当前目录解析,目录不存在就不写,不回落到配置里那份。核对与写入的规矩和写真标注时一样。

拒写时打印「没写：<原因>」（同 ledger.py 等写入脚本），文件一个字没动，以 1 退出。原因是「有冲突或还没同步到的修改」
时不要重试：请用户先在页面上把这个 pattern 的冲突处理掉（或等另一台机器的修改同步过来），再预览。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from path2_web.annotation import draft
from path2_web.annotation import questions as Q
from path2_web.annotation.pattern_write import mark_lines, rewrite
from path2_web.annotation.store import FixRunRefused, append_batch, read_annotations
from path2_web.config import load_config, rounds_dir, with_annotation_dir

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/between-rounds.md"


def main(argv=None, cfg: dict | None = None) -> int:
    """argv、cfg 缺省取命令行与项目配置(测试传临时标注目录的配置)。"""
    try:
        return _run(argv, cfg)
    finally:
        print(REREAD)   # 压缩后最近的工具输出里仍有这句指针


def _run(argv, cfg) -> int:
    ap = argparse.ArgumentParser(description="把新的 pattern 定义写进标注（默认只预览）")
    ap.add_argument("pattern")
    ap.add_argument("text_file", nargs="?", help="新定义全文所在的文本文件（带 --question 时可以不给）")
    ap.add_argument("--question", metavar="QID", help="他点了「好」的起草题题号；写只认它")
    ap.add_argument("--write", action="store_true", help="真的写入（要带 --question）；不带只预览")
    ap.add_argument("--transcript", action="append", default=[], help="核对话出处用的对话记录（可给几次）")
    ap.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                    help="核「账本 …」出处时直接给某个 pattern 的 mapping 文件（试跑用，可给几次）")
    ap.add_argument("--rounds-dir", help="轮次目录（试跑用；缺省是配置的 rounds_dir）")
    ap.add_argument("--annotation-dir", metavar="DIR",
                    help="改读写这个标注目录（标注副本），不碰配置里的那份；给重放与修的运行用，平时不带")
    a = ap.parse_args(argv)

    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir is not None:
        try:
            cfg = with_annotation_dir(cfg, a.annotation_dir)
        except NotADirectoryError as e:
            print(f"没写：{e}")
            return 1
    if a.write and a.question is None:
        print("没写：写要带起草题的题号（--question，他在答题那一块点了「好」的那道）")
        return 1
    r = read_annotations(cfg)
    found = [p for p in r["state"]["patterns"] if p["name"] == a.pattern]
    if not found:
        print(f"没写：标注里没有叫 {a.pattern!r} 的 pattern")
        return 1
    cur = found[0]
    old = cur.get("definition") or ""
    q = part = None
    if a.question is not None:
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
        try:
            q, part = Q.draft_part(rounds, a.question, r, draft.Target("pattern", a.pattern))
        except Q.Refused as e:
            print("没写：" + "；".join(e.reasons))
            return 1
        print(f"起草题 {q['id']}（关于「{q['topic']}」）：他点了「好」")
    if a.text_file is None and part is None:
        print("没写：要给新定义的文本文件，或带 --question 取起草题里的全文")
        return 1
    new = Path(a.text_file).read_text(encoding="utf-8").rstrip("\n") if a.text_file else part["definition"]
    if part is not None and new != part["definition"]:
        print("没写：文本文件和起草题里他看过的那一版不一样：写的只能是他点了「好」的那一版")
        return 1

    print("== 现在的定义 ==")
    print(old or "（空）")
    print("== 要写成 ==")
    print(new)
    if not new.strip():
        print("没写：新定义是空的")
        return 1
    if new == old:
        print("没有变化，不写" if part is None else "定义已经是起草题里那一版（写过了），不重写")
        return 0
    if part is not None:
        why = draft.stale(part, r["state"])
        if why is not None:
            print(f"没写：{why}：照现在的定义重新起草、摆一道新题，他点了「好」再写")
            return 1
        transcripts = draft.transcripts_for(q, a.transcript)
        try:
            ledger = draft.ledger_of(a.mapping)
        except draft.Refused as e:
            print("没写：" + "；".join(e.reasons))
            return 1
        problems = draft.problems(part, r["state"], history=r["name_history"]["by_name"], ledger=ledger,
                                  transcripts=transcripts)
        print("== 规则二（出处逐字找得到、他没说过的字都标了会话加）==")
        print("\n".join(f"- {p}" for p in problems) or "通过")
        if problems:
            print("没写：规则二没过（见上）：改好草稿、重新摆题")
            return 1
        others = draft.write_problems(q, part, r, ledger=ledger, transcripts=transcripts, others_only=True)
        if others:
            print("== 同一道题里的另外几处 ==")
            print("\n".join(f"- {p}" for p in others))
            print("没写：同一道题里另有写不了的（见上）：几处是他一起点的「好」，都写得了才写；照现在的定义把几处重新起草、摆一道新题")
            return 1
    done = rewrite(cur, new)
    if done.kept:
        print("== 原样带过去的引用、退出 ==")
        print("\n".join(mark_lines(done.kept)))
    if done.dropped:
        print("== 落在改了的字上、不再带的（之后照认引用的规则现认；退出的那几个字可能又被自动匹配认回去）==")
        print("\n".join(mark_lines(done.dropped)))
    if not a.write:
        print("（只是预览。" + ("核对都过了，加 --write 写入）" if part is not None else
                               "照 references/between-rounds.md「写进定义」摆成起草题，他点了「好」再带 --question 写）"))
        return 0
    pending = [c for c in r["conflicts"] if c["kind"] == "pattern" and c["id"] == a.pattern]
    pending += [u for u in r["unsynced"] if u["kind"] == "pattern" and u["id"] == a.pattern]
    if pending:
        print(f"没写：这个 pattern 有冲突或还没同步到的修改，请用户先在页面上处理：{pending}")
        return 1
    try:
        name = append_batch(cfg, [{"kind": "pattern", "id": a.pattern,
                                   "base": r["revs"]["pattern"].get(a.pattern), "value": done.value}], drafted=q["id"])
    except FixRunRefused as e:
        print(f"没写：{e}")
        return 1
    print(f"已写入批次文件 {name}（会话代写、起草题 {q['id']}）；请刷新页面")
    return 0


if __name__ == "__main__":
    sys.exit(main())
