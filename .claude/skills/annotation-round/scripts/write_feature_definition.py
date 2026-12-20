"""把他同意的特征定义写进标注:他在答题那一块对起草题点了「好」之后写(references/between-rounds.md「写进定义」)。
核对与白名单全在 path2_web/annotation/feature_write.py 与 draft.py(模块说明写了核什么、出处怎么写),这里只是外壳。

用法:
    uv run python .claude/skills/annotation-round/scripts/write_feature_definition.py <特征> [<文本文件>] [--new]
        [--question <起草题题号> [--write]] [--transcript <对话记录> ...] [--mapping <pattern>=<mapping 文件> ...]
        [--rounds-dir <轮次目录>] [--annotation-dir <标注副本目录>]

- <特征>:已有特征的名字或编号(w-…);带 --new 时是要新建的特征名(只在用户说过这个名字、页面上又建不出来时用)。
- <文本文件>:新定义的全文(UTF-8,末尾空行会去掉),四段写法,每条下面挂出处、标出会话加的字。起草时用;带 --question
  时可以不给(取起草题里这一处的全文),给了就得和它一字不差。
- 不带 --question 只预览(起草时看):打印现在的定义、要写成的定义、改了什么、核对结果(含规则二:新挂的出处逐字找得到、
  他没说过的字都标了会话加),一个字不写。核对过了,照 references/between-rounds.md「写进定义」摆成起草题。
- --question:他点了「好」的那道起草题。核对:题里有改这个特征的一处、他点的是「好」;这个特征的定义还是起草时那一版
  (之后页面上又改过、改了名对上编号照样认、删了、或别处新建了同名特征,就不写,重新起草);规则二在写入当时再核一遍;
  同一道题里别的几处(已经照这道题写进去的除外)也都还写得了才写,免得只写进他同意的一半。
  不带 --write 只预览这些;带 --write 才写:经 path2_web/annotation/store.py 的 append_batch 新写一个批次文件,带会话
  代写的标记和这道题的题号(store 模块说明「会话代写的批次」),不管开没开着一轮。这个特征有冲突或未同步的修改时也不写。
  定义已经是题里那一版(写过了)就不重写。
- --transcript:核「对话 <日期>「原话」」出处用的对话记录(可给几次);起草题摆题时用过的、这次对话的记录自动带上。
- --mapping:直接给某个 pattern 的 mapping 文件(试跑用);缺省按注册表找写了这个 pattern 的 app 的 mapping。
- --rounds-dir:轮次目录(试跑用;缺省是配置的 rounds_dir,与页面后端同一份)。
- --annotation-dir:给重放与修的运行用,平时不带。这一次读和写的标注改成那个目录(标注副本),配置里的标注目录
  碰都不碰;相对路径按当前目录解析,目录不存在就不写,不回落到配置里那份。核对与写入的规矩和写真标注时一样。
拒写时打印「没写：<原因>」,退出码 1。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/between-rounds.md"

_CHANGE_TEXT = {"gloss": "释义改了字", "item_added": "加了", "item_removed": "删了", "item_reworded": "原地改了字",
                "source": "出处或会话加变了", "example_added": "例图加了", "example_removed": "例图删了"}


class Refused(Exception):
    """拒写:消息是原因。"""


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="把用户同意的特征定义写进标注(默认只预览)")
    ap.add_argument("feature", help="已有特征的名字或编号;带 --new 时是新特征的名字")
    ap.add_argument("text_file", nargs="?", help="新定义全文所在的文本文件(带 --question 时可以不给)")
    ap.add_argument("--new", action="store_true", help="新建一个用户说过名字的特征(只建名字和定义)")
    ap.add_argument("--question", metavar="QID", help="他点了「好」的起草题题号;写只认它")
    ap.add_argument("--write", action="store_true", help="真的写入(要带 --question);不带只预览")
    ap.add_argument("--transcript", action="append", default=[], help="核对话出处用的对话记录(可给几次)")
    ap.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是配置的 rounds_dir)")
    ap.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                    help="直接给某个 pattern 的 mapping 文件(试跑用,可给几次)")
    ap.add_argument("--annotation-dir", metavar="DIR",
                    help="改读写这个标注目录(标注副本),不碰配置里的那份;给重放与修的运行用,平时不带")
    return ap


# check: verdict
def _target(state: dict, key: str, new: bool):
    """(要改的特征或 None, 名字);认法同 path2_web/annotation/draft.py 的 resolve。"""
    from path2_web.annotation import draft
    try:
        t = draft.resolve(state, draft.FEATURE, key, new=new)
    except draft.Refused as e:
        raise Refused("；".join(e.reasons)) from None
    return next((f for f in state["features"] if f["id"] == t.feature), None), t.name


def _print_changes(old: str, new: str) -> None:
    from path2_web.annotation.feature_definition import diff_definitions, parse_definition
    print("== 改了什么 ==")
    if not parse_definition(old).structured:
        print("- 原来" + ("没有定义" if not old.strip() else "不是四段写法") + "：逐条比不了，以上面两份全文为准")
        return
    entries = [e for e in diff_definitions(old, new) if e["change"] != "definition"]
    for e in entries:
        what = _CHANGE_TEXT.get(e["change"], e["change"])
        if e["change"] in ("item_added", "example_added"):
            print(f"- {what} {e['part']}：{e['new']}")
        elif e["change"] in ("item_removed", "example_removed"):
            print(f"- {what} {e['part']}：{e['old']}")
        else:
            print(f"- {what} {e['part']}：「{e['old']}」→「{e['new']}」")
    if not entries:
        print("- 逐条比没有差别（只有空白或写法上的不同）")


def _print_report(rep, unmarked: list[str]) -> None:
    print("== 核对 ==")
    for title, problems in (("格式", rep.format), ("每条挂了出处", rep.attached),
                            (f"新挂的出处逐字找得到（核了 {rep.checked} 条）", rep.quotes),
                            ("他没说过的字都标了会话加", unmarked),
                            ("锁：单条不改字、编号不复用、出处常挂", rep.lock)):
        print(f"- {title}：" + ("通过" if not problems else f"没过 {len(problems)} 处"))
        for p in problems:
            print(f"    · {p}")
    for n in rep.notices:
        print(f"- 提示：{n}")


def _item_changes_line(state: dict, fid: str | None, old: str, new: str) -> str | None:
    """这一次增删了哪些条目,连这一次在内是这个特征会话代写里第几次增删条目(数状态里带会话代写标记、增删过条目的批次;
    between-rounds.md 第 5 节「第三次增删条目」数的就是它);没增删为 None。"""
    from path2_web.annotation.feature_write import item_changes
    added, removed = item_changes(old, new)
    if not (added or removed):
        return None
    before = sum(1 for d in state.get("drafted", ()) if d["kind"] == "feature" and d["id"] == fid
                 and any(item_changes((d["before"] or {}).get("definition"), d["after"].get("definition") or "")))
    what = "；".join(x for x in (f"加 {'、'.join(added)}" if added else "", f"删 {'、'.join(removed)}" if removed else "") if x)
    n = before + 1
    return (f"{what}；连这一次是这个特征会话代写里第 {n} 次增删条目"
            + ("：第三次起照 between-rounds.md 第 5 节回头看释义" if n >= 3 else ""))


# check: verdict
def run(a, cfg: dict | None = None) -> None:
    """预览或写入;拒写抛 Refused。"""
    from path2_web.annotation import draft
    from path2_web.annotation import feature_write as FW
    from path2_web.annotation import questions as Q
    from path2_web.annotation.store import BatchRejected, FixRunRefused, append_batch, read_annotations
    from path2_web.config import load_config, machine_name, rounds_dir, with_annotation_dir
    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir is not None:
        cfg = with_annotation_dir(cfg, a.annotation_dir)     # 目录不存在 → NotADirectoryError,main 当 OSError 报
    if a.write and a.question is None:
        raise Refused("写要带起草题的题号（--question，他在答题那一块点了「好」的那道）")
    r = read_annotations(cfg)
    state = r["state"]
    cur, name = _target(state, a.feature, a.new)
    old = (cur or {}).get("definition") or ""
    q = part = None
    if a.question is not None:
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)
        try:
            q, part = Q.draft_part(rounds, a.question, r, draft.Target("feature", name, cur and cur["id"]))
        except Q.Refused as e:
            raise Refused("；".join(e.reasons)) from None
        print(f"起草题 {q['id']}（关于「{q['topic']}」）：他点了「好」")
    if a.text_file is None and part is None:
        raise Refused("要给新定义的文本文件，或带 --question 取起草题里的全文")
    new = Path(a.text_file).read_text(encoding="utf-8").rstrip("\n") if a.text_file else part["definition"]
    if part is not None and new != part["definition"]:
        raise Refused("文本文件和起草题里他看过的那一版不一样：写的只能是他点了「好」的那一版")

    label = f"「{name}」（{cur['id']}）" if cur else f"「{name}」（新建）"
    print(f"== 特征{label}现在的定义 ==")
    print(old or "（空）")
    print("== 要写成 ==")
    print(new or "（空）")
    if new == old:
        print("没有变化，不写" if part is None else "定义已经是起草题里那一版（写过了），不重写")
        return
    if part is not None:
        why = draft.stale(part, state)
        if why is not None:
            raise Refused(f"{why}：照现在的定义重新起草、摆一道新题，他点了「好」再写")
    _print_changes(old, new)
    try:
        ledger = draft.ledger_of(a.mapping)
    except draft.Refused as e:
        raise Refused("；".join(e.reasons)) from None
    transcripts = draft.transcripts_for(q, a.transcript)
    rep = FW.check_definition(new, old or None, state, ledger, history=r["name_history"]["by_name"],
                              transcripts=transcripts)
    _print_report(rep, draft.unmarked_entries(old, new))
    if not rep.ok or draft.unmarked_entries(old, new):
        raise Refused("核对没过（见上），改好草稿再预览")
    items = _item_changes_line(state, cur and cur["id"], old, new)
    if items:
        print(f"== 增删条目 ==\n{items}")
    if part is not None:
        others = draft.write_problems(q, part, r, ledger=ledger, transcripts=transcripts, others_only=True)
        if others:
            print("== 同一道题里的另外几处 ==")
            print("\n".join(f"- {p}" for p in others))
            raise Refused("同一道题里另有写不了的（见上）：几处是他一起点的「好」，都写得了才写；照现在的定义把几处重新起草、摆一道新题")
    if not a.write:
        print("（只是预览。" + ("核对都过了，加 --write 写入）" if part is not None else
                               "核对过了就照 references/between-rounds.md「写进定义」摆成起草题，他点了「好」再带 --question 写）"))
        return
    base = FW.NEW_BASE if cur is None else r["revs"]["feature"][cur["id"]]
    if cur is not None:
        pending = [c for c in r["conflicts"] if c["kind"] == "feature" and c["id"] == cur["id"]]
        pending += [u for u in r["unsynced"] if u["kind"] == "feature" and u["id"] == cur["id"]]
        if pending:
            raise Refused(f"这个特征有冲突或还没同步到的修改：{pending}")
        op = {"kind": "feature", "id": cur["id"], "base": base,
              "value": {**cur, "definition": new}}       # 自动匹配开关、定义里的退出原样带着(feature_write 白名单)
    else:
        oid = f"w-{machine_name(cfg)}-{r['next_seq']}"
        op = {"kind": "feature", "id": oid, "base": None, "value": {"id": oid, "name": name, "definition": new}}
    problems = FW.check_ops(state, [op])
    if problems:
        raise Refused("；".join(problems))
    try:
        batch = append_batch(cfg, [op], drafted=q["id"])
    except BatchRejected as e:
        raise Refused(f"存储拒收：{e}") from e
    except FixRunRefused as e:
        raise Refused(str(e)) from e
    print(f"已写入批次文件 {batch}（特征 {op['id']}，会话代写、起草题 {q['id']}）；请用户刷新页面")


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 缺省读 configs/path2_web.yaml(测试传临时标注目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    try:
        run(a, cfg)
        code = 0
    except Refused as e:
        print(f"没写：{e}")
        code = 1
    except OSError as e:               # 文本文件、mapping 文件读不出;标注目录(或 --annotation-dir 给的)不存在
        print(f"没写：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
