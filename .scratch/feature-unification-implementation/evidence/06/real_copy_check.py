"""票 06 在现有标注与处理清单的拷贝上核数(D27 重数;K1 与升级分组换成按引用、按特征之后一处不丢)。

做法:
1. D27 重数:把各轮目录里的处理清单(outputs/annotation_rounds/<P>/*.plan.md)拷到临时目录,记下每份的 sha256;原样
   搜 `atom:`、`atom-group:`、`escalate:atom` 各几处;再用改过的 plan_marks.read_plan 逐份解析(升级认「答题那一轮」
   时会读它们,读不出就静默跳过那一轮):不许有「认不出的编号」。早期两轮的清单没有出局清单块,改动之前的
   plan_marks 同样解析不过,与本票无关:改动之前的 plan_marks(git show 分叉点那一版,载进临时目录)同三份拷贝再解析
   一遍,逐份对照。账本(path2_apps/*/mapping.yaml 的会话段)里按原子写的 `atom:`、`atom-group:`、「出自原子」也数一遍。
2. 把真标注目录整份拷到临时目录(只读拷贝;断言读的是拷贝),记下输入身份(全部批次文件名 + 内容 sha256 排好后的
   sha256)。在拷贝上照这一轮会用的读法(read_annotations 的 state 与 name_history.by_name)算:
   - 原来按原子的分组(从各行原话里的 {atom} 现算,同已删的 heads.line_atoms):每个 `atom:<字>` 组里的各处
     (反馈编号, 行号);
   - 现在的分组 heads.group_places:补建之前(9 个说法还没有特征记录)原来在原子组里的每一处都还在某一组里——那一行
     没有接上特征的引用就按行成组,另有接上了特征的引用(自动匹配的派发)就在那个特征的组里;
   - K1 要的去处(round_checks._sentence_needs):各处引用按状态、接没接上计数;没接上的只能逐处写 mention:。
3. 在拷贝上追加一批:给没接上的每个说法各建一条只有名字的特征记录(页面以后第一次保存要做的事,这里手写),重算:
   原来 `atom:<字>` 组里的每一处,现在都在名字是这个字的特征的组里;自动匹配的处(派发、底部平稳)也进了各自的特征组;
   K1 要的去处里每处引用都能用 feature-group: 一次覆盖。
只写临时目录,不碰真标注、不碰真清单;结果只写编号、说法与特征名(spec 第 13 节已列出)和计数,不抄原话。

运行(在本票 worktree 根目录):
    uv run python .scratch/feature-unification-implementation/evidence/06/real_copy_check.py \\
        <真标注目录> <各轮目录的上一级(outputs/annotation_rounds)> <临时目录>
输出写到同目录 real_copy_result.txt。各项判据都过时退出码 0。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from path2_web.annotation import heads, plan_marks, revision, round_checks, store

PATTERN = "new_step"
BASE = "c29fe63"          # 本票分支与调度分支的分叉点(改动之前的 plan_marks 取这一版)
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).with_name("real_copy_result.txt")
OLD_FORMS = ("atom:", "atom-group:", "escalate:atom")


def _sha(p: Path) -> str:
    """一个文件内容的 sha256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _identity(adir: Path) -> str:
    """标注目录的输入身份:全部批次文件名 + 内容 sha256 排好后再取 sha256。"""
    h = hashlib.sha256()
    for p in sorted(x for x in adir.iterdir() if x.is_file()):
        h.update(p.name.encode() + b"\0" + _sha(p).encode() + b"\n")
    return h.hexdigest()


def _base_plan_marks(tmp: Path):
    """改动之前的 plan_marks(分叉点那一版)载成一个模块,只用来对照解析结果。"""
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:path2_web/annotation/plan_marks.py"],
                         check=True, capture_output=True, text=True).stdout
    path = tmp / "plan_marks_base.py"
    path.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("plan_marks_base", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod           # dataclass 要从 sys.modules 找到这个模块
    spec.loader.exec_module(mod)
    return mod


def _parse(mod, path: Path) -> str:
    """用 mod 的 read_plan 解析一份清单:「解析通过」或「解析不过:<各条问题>」。"""
    try:
        mod.read_plan(path)
        return "解析通过"
    except mod.PlanMarkError as e:
        return f"解析不过:{e.problems}"


def _plans(rounds: Path, tmp: Path, out: list) -> bool:
    """D27 重数:各轮处理清单拷进临时目录,数旧编号、用改过的 plan_marks 解析,再和改动之前那一版的解析逐份对照。
    判据:旧编号 0 处,且改过的解析不报「认不出的编号」、和改动之前的解析结论逐份相同。"""
    out.append("## D27 重数:处理清单里按原子写的旧编号")
    ok = True
    dst = tmp / "plans"
    dst.mkdir()
    files = sorted(rounds.glob("*/*.plan.md"))
    base = _base_plan_marks(tmp)
    for f in files:
        copy = dst / f"{f.parent.name}__{f.name}"
        shutil.copyfile(f, copy)
        text = copy.read_text(encoding="utf-8")
        counts = {k: text.count(k) for k in OLD_FORMS}
        parsed, before = _parse(plan_marks, copy), _parse(base, copy)
        # 判据只看编号:别的毛病(早期清单没有出局清单块)改动之前同样有,与本票无关
        ok = ok and "认不出的编号" not in parsed and parsed == before and not any(counts.values())
        out.append(f"- {f.parent.name}/{f.name} sha256 {_sha(copy)}:{counts};{parsed};"
                   f"改动之前的 plan_marks:{'同上' if parsed == before else before}")
    total = sum(f.read_text(encoding="utf-8").count(k) for f in files for k in ("atom:", "atom-group:"))
    out.append(f"- 共 {len(files)} 份;atom: 与 atom-group: 合计 {total} 处(escalate:atom 含在 atom: 里)")
    out.append("")
    return ok


def _ledgers(out: list) -> bool:
    """D27 重数的账本一半:各 app 的 mapping.yaml(会话账本在里面)里按原子写的旧写法几处。判据:0 处。"""
    out.append("## D27 重数:账本里按原子写的旧写法")
    ok = True
    for f in sorted(ROOT.glob("path2_apps/*/mapping.yaml")):
        text = f.read_text(encoding="utf-8")
        counts = {k: text.count(k) for k in (*OLD_FORMS, "出自原子")}
        ok = ok and not any(counts.values())
        out.append(f"- {f.relative_to(ROOT)} sha256 {_sha(f)}:{counts}")
    out.append("")
    return ok


def _atom_groups(picked: dict) -> dict:
    """原来按原子的分组:{原子的字: {(反馈编号, 行号)}}(各行原话里的 {atom},退出的不算)。"""
    groups: dict = {}
    for fid, fb in picked.items():
        for k, line in enumerate(fb.get("lines") or (), 1):
            m = store.body_marks(line.get("body") or [])
            for s, e in m["atoms"]:
                groups.setdefault(m["text"][s:e], set()).add((fid, k))
    return groups


def _now_groups(picked: dict, features, history) -> dict:
    """现在的分组(heads.group_places):{组名: {(反馈编号, 行号)}}。"""
    return {name: {(fid, k) for fid, k, _ in places} for name, places in heads.group_places(picked, features, history)}


def _count(cfg, out: list, title: str, before: bool) -> tuple[bool, list, list]:
    """在拷贝上算一遍:原来按原子的各组在现在的分组里落在哪(before:补建之前,判据是一处不丢;否则判据是都在同名特征
    的组里),以及 K1 要的去处。返回 (判据过没过, 引用那几项去处, 要逐句核的记录里的各处引用)。"""
    read = store.read_annotations(cfg)
    state, history = read["state"], read["name_history"]["by_name"]
    samples, fbs = revision._pattern_objects(state, PATTERN)
    picked = {i: f for i, f in fbs.items() if f["source"] == "picked"}
    features = state["features"]
    names = {f["name"]: f["id"] for f in features}
    old, now = _atom_groups(picked), _now_groups(picked, features, history)
    ok = True
    out.append(f"## {title}")
    out.append(f"- 特征 {len(features)} 条;用户自己挑的反馈 {len(picked)} 条")
    out.append(f"- 原来按原子的组 {len(old)} 个、{sum(len(v) for v in old.values())} 处(反馈 × 行)")
    for word, places in sorted(old.items()):
        if before:
            homes = {name for name, ps in now.items() for p in places if p in ps}
            lost = [p for p in places if not any(p in ps for ps in now.values())]
            ok = ok and not lost
            by_line = sorted(h for h in homes if not h.startswith("w-"))
            other = sorted(h for h in homes if h.startswith("w-"))
            out.append(f"  - 「{word}」 {len(places)} 处 → 现在落在 {len(by_line)} 个按行成组的组"
                       + (f"、同一行别的特征的组 {other}(那一行另有接上了特征的引用)" if other else "")
                       + f";丢了 {len(lost)} 处")
        else:
            fid = names.get(word)
            missing = sorted(places - now.get(fid, set())) if fid else sorted(places)
            ok = ok and fid is not None and not missing
            out.append(f"  - 「{word}」 {len(places)} 处 → 特征组 {fid}:{len(places) - len(missing)} 处在组里,"
                       f"不在的 {len(missing)} 处")
    feat_groups = {n: len(v) for n, v in now.items() if n.startswith("w-")}
    out.append(f"- 现在的特征组 {len(feat_groups)} 个:"
               + "、".join(f"{n}({next(f['name'] for f in features if f['id'] == n)})× {c}"
                          for n, c in sorted(feat_groups.items())))
    sentences = round_checks._sentence_records(samples, fbs)
    places = round_checks.places_by_record({**samples, **fbs}, features, history)
    needs = round_checks._sentence_needs(sentences, places)
    mention_needs = [n for n in needs if n.tokens[0].startswith("mention:")]
    kinds = Counter()
    for rid in sentences:
        for p in places.get(rid, ()):
            kinds[(p.state, "接上" if p.fids else "没接上")] += 1
    grouped = sum(1 for n in mention_needs if len(n.tokens) > 1)
    out.append(f"- K1 要的去处:{len(needs)} 项,其中引用 {len(mention_needs)} 处(按状态、接没接上:{dict(kinds)});"
               f"能用 feature-group: 一次覆盖的 {grouped} 处,只能逐处写 mention: 的 {len(mention_needs) - grouped} 处")
    out.append("")
    return ok, mention_needs, [p for rid in sentences for p in places.get(rid, ())]


def main() -> int:
    """跑全部核数(见模块说明),结果写进 real_copy_result.txt;判据都过时返回 0。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("real_dir")
    ap.add_argument("rounds_dir")
    ap.add_argument("tmp_dir")
    a = ap.parse_args()
    real, rounds, tmp = Path(a.real_dir).resolve(), Path(a.rounds_dir).resolve(), Path(a.tmp_dir)
    tmp.mkdir(parents=True, exist_ok=False)
    out = ["# 票 06 真标注与真清单拷贝上的核数", ""]
    ok = _plans(rounds, tmp, out)
    ok = _ledgers(out) and ok

    copy = tmp / "annotations"
    shutil.copytree(real, copy)
    assert copy.resolve() != real and not copy.is_symlink()
    out += [f"- 标注拷贝的输入身份 sha256 {_identity(copy)}(文件 {sum(1 for x in copy.iterdir() if x.is_file())} 个)",
            ""]
    cfg = {"annotation_dir": str(copy), "machine": "pc"}

    good, needs, places = _count(cfg, out, "补建之前(9 个说法还没有特征记录)", before=True)
    ok = ok and good and not any(p.fids for p in places if p.state == "marked")
    read = store.read_annotations(cfg)
    words = sorted({p.text for p in places if not p.fids})
    taken = {f["name"] for f in read["state"]["features"]}
    ops = [{"kind": "feature", "id": f"w-pc-{9000 + i}", "base": None, "value": {"id": f"w-pc-{9000 + i}", "name": w}}
           for i, w in enumerate(words) if w not in taken]
    store.append_batch(cfg, ops)
    out.append(f"补建:{len(ops)} 条只有名字的特征记录({'、'.join(w for w in words)})")
    out.append("")
    good, needs, _ = _count(cfg, out, "补建之后", before=False)
    ok = ok and good and all(len(n.tokens) > 1 for n in needs)
    out.append(f"结论:{'全部判据通过' if ok else '有判据没过'}")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
