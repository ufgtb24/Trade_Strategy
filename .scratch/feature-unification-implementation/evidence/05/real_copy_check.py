"""票 05 在现有标注的拷贝上核数(验收「在现有标注的拷贝上(补好特征记录后),那一节比今天多出的特征和 spec 第 10 节
说的对得上」,另加改名归成一项在真原话上的核对)。

做法:
1. 把真标注目录整份拷到一个临时目录(只读拷贝;拷完断言读的是拷贝),记下输入身份:全部批次文件(文件名 + 内容
   sha256)排好后的 sha256。
2. 在拷贝上追加一批:给没接上的主动引用里的每个说法各建一条只有名字的特征记录(页面以后第一次保存要做的事,这里
   手写;同票 04 的核对第 3 步)。
3. 用 new_step 现在的 mapping 算:
   - 今天的「还没对到 node 的特征」(旧口径:样本收的框与属性里有的、加 mapping 写了的,去掉对到 node 的);
   - 新口径(feature_checks.unmapped_features);
   - 两边之差,以及新口径里每个特征的来源与处数(feature_checks.used_features,FU-V10 要数的「在原话里被复用了几处」);
   - 只在 feedback 原话、负样本原话里用到的那一组。
4. 改名核对:挑一个在 new_step 的 feedback 原话里有主动引用、盲看标记里没有的说法,在拷贝上追加一批改名(特征记录
   的名字 + 全部能改的主动引用的字,note 照存储规则重算),再用 read_annotations 截到改名之前读出旧状态,
   changes.pattern_changes 求差:应只有一项 name,places 等于换掉的处数,原话没有逐条的改动。
只写临时目录,不碰真标注;结果只写记录编号、特征名与计数,不抄原话。

运行(在本票 worktree 根目录):
    uv run python .scratch/feature-unification-implementation/evidence/05/real_copy_check.py <真标注目录> <临时目录>
输出写到同目录 real_copy_result.txt。各项判据都过时退出码 0。
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from collections import Counter
from pathlib import Path

from path2_web.annotation import revision, store
from path2_web.annotation.changes import pattern_changes
from path2_web.annotation.feature_checks import by_feature, node_list, unmapped_features, used_features
from path2_web.config import annotation_dir, load_config

PATTERN = "new_step"
OUT = Path(__file__).with_name("real_copy_result.txt")


def _identity(adir: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(x for x in adir.iterdir() if x.is_file()):
        h.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def _old_rule(state, m) -> list:
    """改之前的口径(摘要「定义」一节与轮次检查原来的算法):样本收的框里直接框的、当属性的特征,加 mapping 写了的,
    去掉 mapping 对到 node 的。"""
    samples, _ = revision._pattern_objects(state, PATTERN)
    boxes = {b["id"]: b for c in state["charts"] for b in c["boxes"]}
    used = set(m["features"])
    for s in samples.values():
        for bid in s["members"]:
            if bid in boxes:
                used |= {boxes[bid]["feature"], *boxes[bid].get("attrs", {})} - {None}
    return sorted(used - set(m["features"]))


def _rename_ops(read, old: str, new: str) -> tuple[list, int, int]:
    """改名一批:特征记录的名字,加全部能改的(用户自己挑的反馈、样本、pattern 定义)主动引用里的字;返回
    (ops, 换掉的处数(只数 new_step 的), 盲看标记里写着旧名、没换的处数)。"""
    state, revs = read["state"], read["revs"]
    fid = next(f["id"] for f in state["features"] if f["name"] == old)
    feat = next(f for f in state["features"] if f["id"] == fid)
    ops = [{"kind": "feature", "id": fid, "base": revs["feature"][fid], "value": {**feat, "name": new}}]
    swapped = blind_left = 0

    def swap(lines):
        n = sum(1 for ln in lines for e in ln["body"] if isinstance(e, dict) and e.get("atom") == old)
        out = [{**ln, "body": [{"atom": new} if isinstance(e, dict) and e.get("atom") == old else e
                               for e in ln["body"]]} for ln in lines]
        return out, n

    for c in state["charts"]:
        for key, kind in (("feedback", "feedback"), ("samples", "sample")):
            for o in c.get(key, []) or []:
                if not o.get("lines"):
                    continue
                lines, n = swap(o["lines"])
                if not n:
                    continue
                if kind == "feedback" and o.get("source") != "picked":
                    blind_left += n if o.get("pattern") == PATTERN else 0
                    continue
                swapped += n if o.get("pattern") == PATTERN else 0
                ops.append({"kind": kind, "id": o["id"], "base": revs[kind][o["id"]],
                            "value": {**o, "symbol": c["symbol"], "lines": lines, "note": store.lines_note(lines)}})
    for p in state["patterns"]:
        if "definition_lines" in p:
            lines, n = swap(p["definition_lines"])
            if n:
                swapped += n if p["name"] == PATTERN else 0
                ops.append({"kind": "pattern", "id": p["name"], "base": revs["pattern"][p["name"]],
                            "value": {**p, "definition_lines": lines, "definition": store.lines_note(lines)}})
    return ops, swapped, blind_left


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="真标注目录(只读)")
    ap.add_argument("copy", help="临时目录(会新建,不能已存在)")
    a = ap.parse_args(argv)
    src, copy = Path(a.src).resolve(), Path(a.copy).resolve()
    shutil.copytree(src, copy)
    cfg = {**load_config(), "annotation_dir": str(copy), "machine": "pc"}
    assert annotation_dir(cfg).resolve() == copy and copy != src, "读的不是拷贝"
    out = ["# 票 05 真标注拷贝核对", "", f"- 输入身份（批次文件名 + 内容 sha256 排好后的 sha256）：{_identity(copy)}",
           f"- 批次文件 {sum(1 for x in copy.iterdir() if x.is_file())} 个", ""]
    checks = []

    # 2. 补建只有名字的特征记录
    read = store.read_annotations(cfg)
    bf = by_feature(read["state"], PATTERN, history=read["name_history"]["by_name"])
    texts = [t for t, _, _ in bf.unlinked]
    seq = read["next_seq"]
    store.append_batch(cfg, [{"kind": "feature", "id": f"w-pc-{seq + i}", "base": None,
                              "value": {"id": f"w-pc-{seq + i}", "name": t}} for i, t in enumerate(texts)])
    out.append(f"## 补建\n\n- 给 {len(texts)} 个没接上的说法各建一条只有名字的特征记录：{'、'.join(texts)}\n")

    # 3. 新旧两种口径
    read = store.read_annotations(cfg)
    state, history = read["state"], read["name_history"]["by_name"]
    m = revision._find_mapping(PATTERN, revision._registry())[0]
    names = {f["id"]: f["name"] for f in state["features"]}
    old_list = _old_rule(state, m)
    new_list = list(unmapped_features(state, PATTERN, m, history=history))
    uses = used_features(state, PATTERN, m, history=history)
    added = [names.get(f, f) for f in new_list if f not in old_list]
    dropped = [names.get(f, f) for f in old_list if f not in new_list]
    out += ["## 「还没对到 node 的特征」", "",
            f"- mapping 对到 node 的：{', '.join(f'{names.get(f, f)}→{n}' for f, n in m['features'].items())}",
            f"- 今天的口径（框与属性、mapping）：{'、'.join(names.get(f, f) for f in old_list) or '没有'}",
            f"- 新口径：{'、'.join(names.get(f, f) for f in new_list) or '没有'}",
            f"- 新口径多出的：{'、'.join(added) or '没有'}；少了的：{'、'.join(dropped) or '没有'}", "",
            "## 这个 pattern 用到的特征（来源与处数）", ""]
    for fid, counts in uses.items():
        tag = "对到 node" if fid in m["features"] else ("还没对到 node" if fid in node_list(uses) else "只在 feedback / 负样本原话")
        out.append(f"- {names.get(fid, fid)}（{fid}，{tag}）：{counts}")
    elsewhere = [names.get(f, f) for f in uses if f not in node_list(uses)]
    out += ["", f"- 只在 feedback 原话、负样本原话里用到的：{len(elsewhere)} 个（{'、'.join(elsewhere)}）", ""]
    checks += [("新口径比今天多出的恰好是「稳定」「放量」", sorted(added) == sorted(["稳定", "放量"])),
               ("今天的口径里的一个都没少", not dropped),
               ("「稳定」因 positive sample 原话进", set(uses[_id(names, "稳定")]) >= {"pos"}
                and "box" not in uses[_id(names, "稳定")]),
               ("「放量」因 pattern 定义进", "pattern_definition" in uses[_id(names, "放量")]),
               ("只在 feedback 原话里用到的不在新口径里", not set(_id(names, n) for n in elsewhere) & set(new_list))]

    # 4. 改名核对
    rec = by_feature(state, PATTERN, history=history)
    marked = Counter((g.name, p.record.kind, p.record.source) for g in rec.groups for p in g.places if p.state == "marked")
    cand = sorted((n for (n, k, s), c in marked.items() if k == "feedback" and s == "picked"
                   and not any(n2 == n and s2 == "blind" for (n2, _, s2) in marked)),
                  key=lambda n: -sum(c for (n2, _, _), c in marked.items() if n2 == n))
    word = cand[0]
    ops, swapped, blind_left = _rename_ops(store.read_annotations(cfg), word, word + "（改名核对）")
    old_state = store.read_annotations(cfg)["state"]
    store.append_batch(cfg, ops)
    new_state = store.read_annotations(cfg)["state"]
    got = pattern_changes(old_state, new_state, PATTERN)
    kinds = Counter((c["kind"], c["change"]) for c in got)
    name_items = [c for c in got if c["change"] == "name"]
    out += ["## 改名归成一项", "",
            f"- 改名的说法：「{word}」→「{word}（改名核对）」，这一批 {len(ops)} 条（特征记录 1 条 + 原话所在的记录）",
            f"- new_step 里换掉的主动引用：{swapped} 处；盲看标记里写着旧名、没换的：{blind_left} 处",
            f"- 求差结果按（种类、改动）：{dict(kinds)}",
            f"- name 那一项的 places：{name_items[0]['places'] if name_items else None}", ""]
    checks += [("改名只报一项 name、没有别的改动", list(kinds) == [("feature", "name")] and kinds[("feature", "name")] == 1),
               ("places 合计等于换掉的处数", bool(name_items) and sum(name_items[0]["places"].values()) == swapped > 0)]

    out += ["## 判据"]
    ok = True
    for name, good in checks:
        out.append(f"- {'过' if good else '不过'}：{name}")
        ok &= bool(good)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0 if ok else 1


def _id(names: dict, name: str) -> str:
    return next(f for f, n in names.items() if n == name)


if __name__ == "__main__":
    sys.exit(main())
