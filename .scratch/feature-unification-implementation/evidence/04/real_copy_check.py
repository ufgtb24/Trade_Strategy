"""票 04 在现有标注的拷贝上跑「按特征分组」(验收「在现有标注的拷贝上跑」一条)。

做法:
1. 把真标注目录整份拷到一个临时目录(只读拷贝;拷完断言读的是拷贝、不是 annotations 软链指向的真目录),记下输入
   身份:全部批次文件(文件名 + 内容 sha256)排好后的 sha256。
2. 照摘要的读法(read_annotations 的 state 与 name_history.by_name)跑 feature_checks.by_feature 和摘要里这一节的
   渲染(revision._digest_features,只凭 state,状态写「没比」),重数:
   - 没接上的主动引用(过渡状态下就是「还没有特征记录」的那一栏):几个说法、几处、按记录种类各几处;
   - 每个特征组里的自动匹配:按记录种类各几处;feedback 原话、pattern 定义里的是否都进了各自特征的组、标成自动
     匹配;
   - 派发的定义写到它自己的几处一处都不出现;
   - 两种对不上各列出哪几处(只写编号)。
3. 在拷贝上追加一批:给第 2 步那一栏里的每个说法各建一条只有名字的特征记录(页面以后第一次保存要做的事,这里
   手写),重跑:那一栏应为空,各处进了各自特征的组;再重数同上各项。
只写临时目录,不碰真标注;结果只写记录编号、说法与特征的名字(spec 第 13 节已列出这 9 个说法)和计数,不抄原话。

运行(在本票 worktree 根目录):
    uv run python .scratch/feature-unification-implementation/evidence/04/real_copy_check.py <真标注目录> <临时目录>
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
from path2_web.annotation.feature_checks import by_feature
from path2_web.config import annotation_dir, load_config

PATTERN = "new_step"
OUT = Path(__file__).with_name("real_copy_result.txt")


def _identity(adir: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(x for x in adir.iterdir() if x.is_file()):
        h.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def _count(cfg, out: list, title: str):
    read = store.read_annotations(cfg)
    state, by_name = read["state"], read["name_history"]["by_name"]
    bf = by_feature(state, PATTERN, history=by_name)
    out.append(f"## {title}")
    out.append(f"- 特征 {len(state['features'])} 条；名字历史 by_name {len(by_name)} 个名字")
    total = sum(len(ps) for _, _, ps in bf.unlinked)
    out.append(f"- 没接上的主动引用：{len(bf.unlinked)} 个说法、{total} 处；按记录种类 "
               + str(dict(Counter((p.record.kind, p.record.source) for _, _, ps in bf.unlinked for p in ps))))
    for text, fids, ps in bf.unlinked:
        out.append(f"  - 「{text}」：{len(ps)} 处；名字历史里指向 {list(fids)}")
    auto = Counter()
    marked = Counter()
    for g in bf.groups:
        for p in g.places:
            (auto if p.state == "auto_matched" else marked)[(g.name, p.record.kind)] += 1
    out.append(f"- 特征组 {len(bf.groups)} 个")
    out.append("- 自动匹配按（特征、记录种类）：" + str(dict(sorted(auto.items()))))
    out.append("- 主动引用按（特征、记录种类）：" + str(dict(sorted(marked.items()))))
    own = [(g.name, p.record.rid) for g in bf.groups for p in g.places
           if p.record.kind == "feature_definition" and p.record.rid in g.fids]
    out.append(f"- 特征定义写到它自己而出现的：{len(own)} 处")
    out.append("- 第一种对不上（正样本原话说到、框里没有）：" + str([(u.sample.rid, u.group.fids) for u in bf.unboxed]))
    out.append("- 第二种对不上（原话引用了 X、X 的定义把这天列为不算）："
               + str([(e.place.record.rid, e.fid, e.example.symbol, e.example.start, e.checked) for e in bf.excluded_days]))
    text = "\n".join(revision._digest_features(state, PATTERN, set(), history=by_name))
    out.append(f"- 渲染：{len(text.splitlines())} 行，节头 {text.splitlines()[0]!r}")
    return state, bf, auto, own


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="真标注目录(只读)")
    ap.add_argument("copy", help="临时目录(会新建,不能已存在)")
    a = ap.parse_args(argv)
    src, copy = Path(a.src).resolve(), Path(a.copy).resolve()
    shutil.copytree(src, copy)
    cfg = {**load_config(), "annotation_dir": str(copy), "machine": "pc"}
    assert annotation_dir(cfg).resolve() == copy and copy != src, "读的不是拷贝"
    out = ["# 票 04 真标注拷贝核对", "", f"- 输入身份（批次文件名 + 内容 sha256 排好后的 sha256）：{_identity(copy)}",
           f"- 批次文件 {sum(1 for x in copy.iterdir() if x.is_file())} 个", ""]
    ok = True

    state, bf, auto, own = _count(cfg, out, "补建之前（过渡状态）")
    total = sum(len(ps) for _, _, ps in bf.unlinked)
    fb_auto = sum(n for (name, kind), n in auto.items() if kind == "feedback")
    pd_auto = sum(n for (name, kind), n in auto.items() if kind == "pattern_definition")
    checks = [("没接上的一栏 9 个说法、36 处", (len(bf.unlinked), total) == (9, 36)),
              ("没接上的全是主动引用", all(p.state == "marked" for _, _, ps in bf.unlinked for p in ps)),
              ("feedback 原话里的自动匹配 8 处（派发 7、底部平稳 1）",
               fb_auto == 8 and auto[("派发", "feedback")] == 7 and auto[("底部平稳", "feedback")] == 1),
              ("pattern 定义里的自动匹配 2 处", pd_auto == 2),
              ("派发的定义写到自己的不出现", not own),
              ("第二种对不上：派发 3 处", sorted(e.place.record.rid for e in bf.excluded_days)
               == ["f-pc-101", "f-pc-104", "f-pc-94"])]
    texts = [t for t, _, _ in bf.unlinked]

    seq = store.read_annotations(cfg)["next_seq"]
    ops = [{"kind": "feature", "id": f"w-pc-{seq + i}", "base": None, "value": {"id": f"w-pc-{seq + i}", "name": t}}
           for i, t in enumerate(texts)]
    store.append_batch(cfg, ops)
    out.append("")
    state2, bf2, auto2, own2 = _count(cfg, out, "给这些说法各补一条只有名字的特征记录之后")
    moved = sum(1 for g in bf2.groups for p in g.places if p.state == "marked" and g.name in texts)
    said = [u.sample.rid for u in bf2.unboxed]
    checks += [("补建后没接上的一栏空了", not bf2.unlinked),
               ("36 处主动引用进了各自特征的组", moved == 36),
               ("feedback 原话里原来的 8 处自动匹配照旧", auto2[("派发", "feedback")] == 7 and auto2[("底部平稳", "feedback")] == 1),
               ("派发的定义写到自己的照旧不出现", not own2),
               ("第一种对不上列出两个说到稳定的正样本", sorted(said) == ["s-pc-105", "s-pc-47"])]
    out += ["", "## 判据"]
    for name, good in checks:
        out.append(f"- {'过' if good else '不过'}：{name}")
        ok &= good
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
