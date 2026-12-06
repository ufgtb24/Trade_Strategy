"""票 08 试读(FU-V1、FU-V7)的准备:在真标注的拷贝上补建只有名字的特征记录,渲染给试读子代理读的摘要。

做法:
1. 把真标注目录整份拷到一个临时目录(只读拷贝;拷完断言读的是拷贝、不是 annotations 软链指向的真目录),记下输入
   身份:全部批次文件(文件名 + 内容 sha256)排好后的 sha256。
2. 在拷贝上追加一批:给「没接上的主动引用」那一栏里的每个说法各建一条只有名字的特征记录(页面以后第一次保存要做
   的事,这里手写,同票 04 的 real_copy_check.py 第 3 步)。
3. 照摘要的读法(read_annotations 的 state 与 name_history.by_name)渲染摘要「按特征分组」一节
   (revision._digest_features,只凭 state,状态写「没比」),写到临时目录下的 digest.md——试读子代理只读它和 skill。
4. 重数:主动引用几处(按记录种类)、各特征组的自动匹配几处(按记录种类),写进 trial_counts.txt(只写编号、特征名
   与计数,不抄原话)。

运行(在本票 worktree 根目录):
    uv run python .scratch/feature-unification-implementation/evidence/08/trial_setup.py <真标注目录> <临时目录>
摘要写到 <临时目录>/digest.md(含用户原话,不入库);计数写到本目录 trial_counts.txt。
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
OUT = Path(__file__).with_name("trial_counts.txt")


def _identity(adir: Path) -> str:
    """标注目录的输入身份:全部批次文件(文件名 + 内容 sha256)排好后的 sha256(同票 04)。"""
    h = hashlib.sha256()
    for p in sorted(x for x in adir.iterdir() if x.is_file()):
        h.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="真标注目录(只读)")
    ap.add_argument("work", help="临时目录(会新建,不能已存在);拷贝在 <work>/annotations")
    a = ap.parse_args(argv)
    src, work = Path(a.src).resolve(), Path(a.work).resolve()
    copy = work / "annotations"
    shutil.copytree(src, copy)
    cfg = {**load_config(), "annotation_dir": str(copy), "machine": "pc"}
    assert annotation_dir(cfg).resolve() == copy and copy != src, "读的不是拷贝"
    out = ["# 票 08 试读的准备", "", f"- 输入身份（批次文件名 + 内容 sha256 排好后的 sha256）：{_identity(copy)}",
           f"- 批次文件 {sum(1 for x in copy.iterdir() if x.is_file())} 个"]

    read = store.read_annotations(cfg)
    bf = by_feature(read["state"], PATTERN, history=read["name_history"]["by_name"])
    texts = [t for t, _, _ in bf.unlinked]
    seq = read["next_seq"]
    store.append_batch(cfg, [{"kind": "feature", "id": f"w-pc-{seq + i}", "base": None,
                              "value": {"id": f"w-pc-{seq + i}", "name": t}} for i, t in enumerate(texts)])
    out.append(f"- 补建只有名字的特征 {len(texts)} 条：" + "、".join(texts))

    read = store.read_annotations(cfg)
    state, by_name = read["state"], read["name_history"]["by_name"]
    bf = by_feature(state, PATTERN, history=by_name)
    assert not bf.unlinked, "补建之后还有没接上的主动引用"
    marked, auto = Counter(), Counter()
    for g in bf.groups:
        for p in g.places:
            (auto if p.state == "auto_matched" else marked)[p.record.kind] += 1
    out.append(f"- 主动引用按记录种类：{dict(sorted(marked.items()))}，共 {sum(marked.values())} 处")
    out.append(f"- 自动匹配按记录种类：{dict(sorted(auto.items()))}")
    for g in bf.groups:
        for p in g.places:
            if p.record.kind in ("feedback", "sample", "pattern_definition"):
                out.append(f"  - {p.record.kind} {p.record.rid} 第 {p.line} 行第 {p.n} 处 → {g.name}"
                           f"（{'自动匹配' if p.state == 'auto_matched' else '主动引用'}）")
    digest = "\n".join(revision._digest_features(state, PATTERN, set(), history=by_name))
    (work / "digest.md").write_text(digest + "\n", encoding="utf-8")
    out.append(f"- 摘要「按特征分组」一节：{len(digest.splitlines())} 行，写到临时目录 digest.md（含原话，不入库）")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
