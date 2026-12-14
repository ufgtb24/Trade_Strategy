"""两轮之间把用户认可的 pattern 定义写进标注（references/between-rounds.md 第 4 步）。

用法：
    uv run python .claude/skills/annotation-round/scripts/write_definition.py <pattern> <文本文件> [--write]
        [--annotation-dir <标注副本目录>]

文本文件是新定义的全文（UTF-8，末尾空行会去掉；纯文字，不写引用的标记）。不带 --write 只打印现在的定义、
要写成的定义，和定义里用户标过的引用、退出哪几处原样带过去、哪几处落在改了的字上不再带（不再带的照认引用的规则
现认，退出的那几个字可能又被自动匹配认回去：给用户看改前改后全文时连同这一条说清）；带 --write 才写：经
path2_web/annotation/store.py 的 append_batch 新写一个批次文件（与网页保存同一个写入函数，先校验、不改已有
文件），base 取读出的最后一次修改。pattern 的其它键（flags）原样保留；带引用的各行（definition_lines）照
path2_web/annotation/pattern_write.py 换到新文字上，没动到的引用、退出原样留着。只比纯文字：文字一样就是没有
变化，不写。有冲突或未同步的修改时不写，先报出来。

--annotation-dir 给重放与修的运行用,平时不带:这一次读和写的标注改成那个目录(标注副本),配置里的标注目录碰都
不碰;相对路径按当前目录解析,目录不存在就不写,不回落到配置里那份。核对与写入的规矩和写真标注时一样。

拒写时打印「没写：<原因>」（同 ledger.py 等写入脚本），文件一个字没动，以 1 退出。原因是「有冲突或还没同步到的修改」
时不要重试：请用户先在页面上把这个 pattern 的冲突处理掉（或等另一台机器的修改同步过来），再预览。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from path2_web.annotation.pattern_write import mark_lines, rewrite
from path2_web.annotation.store import append_batch, read_annotations
from path2_web.config import load_config, with_annotation_dir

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
    ap.add_argument("text_file")
    ap.add_argument("--write", action="store_true", help="真的写入；不带只预览")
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
    r = read_annotations(cfg)
    found = [p for p in r["state"]["patterns"] if p["name"] == a.pattern]
    if not found:
        print(f"没写：标注里没有叫 {a.pattern!r} 的 pattern")
        return 1
    cur = found[0]
    old = cur.get("definition") or ""
    new = Path(a.text_file).read_text(encoding="utf-8").rstrip("\n")

    print("== 现在的定义 ==")
    print(old or "（空）")
    print("== 要写成 ==")
    print(new)
    if not new.strip():
        print("没写：新定义是空的")
        return 1
    if new == old:
        print("没有变化，不写")
        return 0
    done = rewrite(cur, new)
    if done.kept:
        print("== 原样带过去的引用、退出 ==")
        print("\n".join(mark_lines(done.kept)))
    if done.dropped:
        print("== 落在改了的字上、不再带的（之后照认引用的规则现认；退出的那几个字可能又被自动匹配认回去）==")
        print("\n".join(mark_lines(done.dropped)))
    if not a.write:
        print("（只是预览；确认后加 --write 写入）")
        return 0
    pending = [c for c in r["conflicts"] if c["kind"] == "pattern" and c["id"] == a.pattern]
    pending += [u for u in r["unsynced"] if u["kind"] == "pattern" and u["id"] == a.pattern]
    if pending:
        print(f"没写：这个 pattern 有冲突或还没同步到的修改，请用户先在页面上处理：{pending}")
        return 1
    name = append_batch(cfg, [{"kind": "pattern", "id": a.pattern,
                               "base": r["revs"]["pattern"].get(a.pattern), "value": done.value}])
    print(f"已写入批次文件 {name}；请刷新页面")
    return 0


if __name__ == "__main__":
    sys.exit(main())
