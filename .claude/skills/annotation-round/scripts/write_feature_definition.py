"""两轮之间把用户同意的特征定义写进标注(references/between-rounds.md 第 5 步)。核对与白名单全在
path2_web/annotation/feature_write.py(模块说明写了核什么、出处怎么写),这里只是外壳。

用法:
    uv run python .claude/skills/annotation-round/scripts/write_feature_definition.py <特征> <文本文件> [--new]
        [--write --base <预览给的 base>] [--mapping <pattern>=<mapping 文件> ...] [--annotation-dir <标注副本目录>]

- <特征>:已有特征的名字或编号(w-…);带 --new 时是要新建的特征名(只在用户说过这个名字、页面上又建不出来时用)。
- <文本文件>:新定义的全文(UTF-8,末尾空行会去掉),四段写法,每条下面挂出处。
- 不带 --write 只预览:打印现在的定义、要写成的定义、改了什么、核对结果和 base,一个字不写。
- 带 --write 才写,还要带上那次预览打印的 base(给用户看的全文就是那次预览的):预览之后这个特征又被改过(页面上
  同时改了、改了名、删了)、或别处新建了同名特征,base 就对不上,不写。经 path2_web/annotation/store.py 的
  append_batch 新写一个批次文件(与网页保存同一个写入函数,先校验、不改已有文件)。核对没过、这个特征有冲突或
  未同步的修改时也不写。
- --mapping:直接给某个 pattern 的 mapping 文件(试跑用);缺省按注册表找写了这个 pattern 的 app 的 mapping。
- --annotation-dir:给重放与修的运行用,平时不带。这一次读和写的标注改成那个目录(标注副本),配置里的标注目录
  碰都不碰;相对路径按当前目录解析,目录不存在就不写,不回落到配置里那份。核对与写入的规矩和写真标注时一样。
拒写时打印「没写：<原因>」,退出码 1。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/between-rounds.md"

_CHANGE_TEXT = {"gloss": "释义改了字", "item_added": "加了", "item_removed": "删了", "item_reworded": "原地改了字",
                "source": "出处或会话加变了", "example_added": "例图加了", "example_removed": "例图删了"}


class Refused(Exception):
    """拒写:消息是原因。"""


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="把用户同意的特征定义写进标注(默认只预览)")
    ap.add_argument("feature", help="已有特征的名字或编号;带 --new 时是新特征的名字")
    ap.add_argument("text_file", help="新定义全文所在的文本文件")
    ap.add_argument("--new", action="store_true", help="新建一个用户说过名字的特征(只建名字和定义)")
    ap.add_argument("--write", action="store_true", help="真的写入;不带只预览")
    ap.add_argument("--base", help="--write 时带上预览打印的 base")
    ap.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                    help="直接给某个 pattern 的 mapping 文件(试跑用,可给几次)")
    ap.add_argument("--annotation-dir", metavar="DIR",
                    help="改读写这个标注目录(标注副本),不碰配置里的那份;给重放与修的运行用,平时不带")
    return ap


def _ledger(mapping_args: list[str]):
    """按 pattern 名给账本条件行的函数(见 feature_write.LedgerRows)。"""
    given = {}
    for arg in mapping_args:
        pattern, sep, path = arg.partition("=")
        if not sep or not pattern or not path:
            raise Refused(f"--mapping 要写成 <pattern>=<mapping 文件>：{arg!r}")
        given[pattern] = Path(path)
    registry = []

    def conditions(raw) -> list:
        return ((raw or {}).get("session") or {}).get("conditions") or []

    def rows(pattern: str):
        if pattern in given:
            try:
                raw = yaml.safe_load(given[pattern].read_text(encoding="utf-8")) or {}
            except yaml.YAMLError as e:
                raise ValueError(f"{given[pattern]} 读不出：{type(e).__name__}") from e
            return conditions(raw)
        from path2_web.annotation.revision import _find_mapping
        from path2_web.discovery import PatternRegistry
        if not registry:
            registry.append(PatternRegistry())
        found = _find_mapping(pattern, registry[0])
        return None if found is None else conditions(found[0])
    return rows


def _target(state: dict, key: str, new: bool):
    """(要改的特征或 None, 名字)。"""
    features = state["features"]
    if new:
        if any(f["name"] == key for f in features):
            raise Refused(f"已经有叫「{key}」的特征：去掉 --new，改它的定义")
        return None, key
    by_id = [f for f in features if f["id"] == key]
    found = by_id or [f for f in features if f["name"] == key]
    if not found:
        raise Refused(f"标注里没有叫「{key}」的特征（要新建一个用户说过名字的特征，加 --new）")
    if len(found) > 1:
        raise Refused(f"有几个特征都叫「{key}」：{'、'.join(f['id'] for f in found)}，改用编号")
    return found[0], found[0]["name"]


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


def _print_report(rep) -> None:
    print("== 核对 ==")
    for title, problems in (("格式", rep.format), ("每条挂了出处", rep.attached),
                            (f"新挂的出处逐字找得到（核了 {rep.checked} 条）", rep.quotes),
                            ("锁：单条不改字、编号不复用、出处常挂", rep.lock)):
        print(f"- {title}：" + ("通过" if not problems else f"没过 {len(problems)} 处"))
        for p in problems:
            print(f"    · {p}")
    for n in rep.notices:
        print(f"- 提示：{n}")


def _ledger_line(old: str, new: str, name: str) -> str:
    """写完以后在账本那一行后面接着写的话;带上条目增删,这个特征每次增删记的一笔就是它(between-rounds.md 第 5 步)。"""
    from path2_web.annotation.feature_write import item_changes
    added, removed = item_changes(old, new)
    tail = "".join([f"；加 {'、'.join(added)}" if added else "", f"；删 {'、'.join(removed)}" if removed else ""])
    return f"已写进定义（特征 {name}{tail}）"


def run(a, cfg: dict | None = None) -> None:
    """预览或写入;拒写抛 Refused。"""
    from path2_web.annotation import feature_write as FW
    from path2_web.annotation.store import BatchRejected, append_batch, read_annotations
    from path2_web.config import load_config, machine_name, with_annotation_dir
    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir is not None:
        cfg = with_annotation_dir(cfg, a.annotation_dir)     # 目录不存在 → NotADirectoryError,main 当 OSError 报
    r = read_annotations(cfg)
    state = r["state"]
    cur, name = _target(state, a.feature, a.new)
    old = (cur or {}).get("definition") or ""
    new = Path(a.text_file).read_text(encoding="utf-8").rstrip("\n")

    label = f"「{name}」（{cur['id']}）" if cur else f"「{name}」（新建）"
    print(f"== 特征{label}现在的定义 ==")
    print(old or "（空）")
    print("== 要写成 ==")
    print(new or "（空）")
    if new == old:
        print("没有变化，不写")
        return
    _print_changes(old, new)
    rep = FW.check_definition(new, old or None, state, _ledger(a.mapping), history=r["name_history"]["by_name"])
    _print_report(rep)
    base = FW.NEW_BASE if cur is None else r["revs"]["feature"][cur["id"]]
    print(f"base：{base}")
    if not rep.ok:
        raise Refused("核对没过（见上），改好草稿再预览")
    if not a.write:
        print(f"（只是预览。给用户看上面的全文；他对这一次改动同意后，加 --write --base {base} 写入）")
        return
    if a.base != base:
        raise Refused("--write 要带上给用户看的那次预览打印的 base；" + (
            "没带" if not a.base else f"预览之后这个特征又被改过（现在是 {base}，页面上同时改了？）：重新预览，"
                                    "把新的改前改后给用户看，他同意了再写"))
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
        batch = append_batch(cfg, [op])
    except BatchRejected as e:
        raise Refused(f"存储拒收：{e}") from e
    print(f"已写入批次文件 {batch}（特征 {op['id']}）；请用户刷新页面")
    print(f"账本接着写（between-rounds.md 第 5 步）：{_ledger_line(old, new, name)}")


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
