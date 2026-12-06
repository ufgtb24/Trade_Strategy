"""FU-V6 新存的东西两台机器都读得了(票 02 的存储一级验证)。

做法:用新版存储(本分支的 path2_web/annotation/store.py)在临时标注目录里写批次,再用本票开工前那个提交的整个
path2_web 包(git archive 取出,另起一个 Python 进程、PYTHONPATH 指向它)去读同一个目录,看旧版读出了什么。

验的几条(spec .scratch/feature-unification/spec.md 的 FU-V6「怎么判」):
1. 没用新东西(特征、pattern 定义、带原子的 lines、旧写法 note、盲看标记照常写)时,新版写出的批次旧版读得出,
   读出的 state 与新版逐键(连键的先后)相同;
2. 新东西逐样各一个目录(同一份底子上只多一批、只多一样),新版读得出、旧版整个目录报 AnnotationFileError:
   行里的退出(feedback、sample、pattern 定义各一)、文字之外的退出(特征定义、盲看标记、旧写法 note 各一)、
   自动匹配开关、pattern 定义里的引用(原子);分开放是为了不让「至少一样被拒」盖住某一样被旧版悄悄收下;
3. 用了之后(新版):退掉的那一处在下一批改了旁边的字之后仍然退着;现有 pattern 定义的纯文字一字不变;盲看标记
   加上退出后原话一个字不变。
旧版代码确实是旧的:断言子进程里 store 模块的 __file__ 在取出的旧树下,并记下提交号。

运行(在本票 worktree 根目录):uv run python .scratch/feature-unification-implementation/evidence/02/fu_v6_check.py
输出写到同目录 fu_v6_result.txt;全部通过退出码 0,否则 1。只写临时目录,不碰真标注。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

OLD_READER = r"""
import json, sys
from path2_web.annotation import store
out = {"store_file": store.__file__}
try:
    r = store.read_annotations({"annotation_dir": sys.argv[1], "machine": "pc"})
    out.update(ok=True, state=r["state"], violations=r["violations"])
except Exception as e:
    out.update(ok=False, error_type=type(e).__name__, message=str(e))
print(json.dumps(out, ensure_ascii=False))
"""


def main() -> int:
    old_commit = "989dd0272b7adb2379d1eb5634838bf3eab498ef"   # 票 02 认领时调度分支的提交(store.py 与 56b7dcf 相同)
    root = Path(__file__).resolve().parents[4]
    out_path = Path(__file__).with_name("fu_v6_result.txt")
    sys.path.insert(0, str(root))
    from path2_web.annotation import store

    lines: list[str] = []
    failures: list[str] = []

    def log(msg: str) -> None:
        lines.append(msg)
        print(msg)

    def check(cond: bool, what: str) -> None:
        log(("通过 " if cond else "失败 ") + what)
        if not cond:
            failures.append(what)

    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    log(f"新版:本分支 {head}(工作区改动见 git status)")
    log(f"旧版:{old_commit} 的 path2_web 包")

    with tempfile.TemporaryDirectory(prefix="fu_v6_") as tmp:
        tmp = Path(tmp)
        old_tree = tmp / "old"
        old_tree.mkdir()
        archive = subprocess.run(["git", "-C", str(root), "archive", old_commit, "path2_web"], capture_output=True,
                                 check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(old_tree)], input=archive, check=True)

        def old_read(adir: Path) -> dict:
            env = {**os.environ, "PYTHONPATH": str(old_tree)}
            p = subprocess.run([sys.executable, "-c", OLD_READER, str(adir)], cwd=old_tree, env=env,
                               capture_output=True, text=True)
            if p.returncode != 0:
                raise RuntimeError(p.stderr)
            got = json.loads(p.stdout)
            assert Path(got["store_file"]).resolve().is_relative_to(old_tree.resolve()), got["store_file"]
            return got

        def new_read(adir: Path) -> dict:
            return store.read_annotations({"annotation_dir": str(adir), "machine": "pc"})

        def cfg(adir: Path) -> dict:
            return {"annotation_dir": str(adir), "machine": "pc"}

        step = {"node": "step", "seen": [["2024-02-26", "2024-02-27"]], "ver": "0123456789abcdef",
                "ref": ["2024-02-26", "2024-02-27"], "seen_from": "hit"}
        ref = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}

        def fb(oid, day, *, source="picked", **extra):
            v = {"id": oid, "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step", "app_ver": "0123456789abcdef",
                 "start": day, "end": day, "target": "point", "source": source}
            if source == "picked":
                v["reference"] = ref
            return {**v, **extra}

        def op(kind, oid, value, base=None):
            return {"kind": kind, "id": oid, "base": base, "value": value}

        fb_lines = [{"body": ["持续放量，", {"atom": "派发"}, "不明显"], "nodes": [step]}]
        blind_lines = [{"body": ["看着像", {"atom": "持续阴跌"}]}]
        definition = "右侧在企稳后站上新平台\n大涨幅，放量"
        feature_def = "释义：放量之后企稳\n都要有：\n1. 持续放量"
        base_ops = [
            op("feature", "w-pc-1", {"id": "w-pc-1", "name": "放量", "definition": feature_def}),
            op("pattern", "new_step", {"name": "new_step", "definition": definition}),
            op("feedback", "f-pc-2", fb("f-pc-2", "2024-03-08", note=store.lines_note(fb_lines), nodes=["step"],
                                         lines=fb_lines)),
            op("sample", "s-pc-3", {"id": "s-pc-3", "symbol": "AAPL", "date": "2024-03-12", "pattern": "new_step",
                                    "judgment": "pos", "members": [], "note": "底部放量",
                                    "lines": [{"body": ["底部放量"]}]}),
            op("feedback", "f-pc-4", fb("f-pc-4", "2024-04-02", source="random", answer="neg",
                                         note=store.lines_note(blind_lines), lines=blind_lines)),
            op("feedback", "f-pc-5", fb("f-pc-5", "2024-03-11", note="放量后放量\n不该买")),
        ]

        def fresh(name: str) -> Path:
            adir = tmp / name
            adir.mkdir()
            store.append_batch(cfg(adir), base_ops)
            return adir

        # 1. 没用新东西
        plain = fresh("plain")
        new, old = new_read(plain), old_read(plain)
        log(f"旧版 store 模块:{old['store_file']}")
        check(old["ok"], "没用新东西:旧版读得出")
        check(old.get("ok") and json.dumps(old["state"], ensure_ascii=False)
              == json.dumps(new["state"], ensure_ascii=False) and old["violations"] == new["violations"],
              "没用新东西:旧版读出的 state 与新版逐键(连键的先后)相同")
        raw = "".join(p.read_text(encoding="utf-8") for p in sorted(plain.iterdir()))
        check(not any(f'"{k}"' in raw for k in ("auto_match", "definition_exits", "definition_lines", "note_exits",
                                               "exit", "prior", "line_nth")),
              "没用新东西:批次文件里没有任何新键、新元素")

        # 2. 新东西逐样各一个目录
        def revs(adir):
            return new_read(adir)["revs"]

        def value_of(adir, kind, oid):
            st = new_read(adir)["state"]
            if kind == "feature":
                return next(f for f in st["features"] if f["id"] == oid)
            if kind == "pattern":
                return next(p for p in st["patterns"] if p["name"] == oid)
            key = {"feedback": "feedback", "sample": "samples"}[kind]
            rec = next(r for c in st["charts"] for r in c.get(key, []) if r["id"] == oid)
            return {**rec, "symbol": "AAPL"}

        def edit(adir, kind, oid, **change):
            v = {**value_of(adir, kind, oid), **change}
            store.append_batch(cfg(adir), [op(kind, oid, v, revs(adir)[kind][oid])])

        pat_exit_lines = [{"body": ["右侧在企稳后站上新平台"]}, {"body": ["大涨幅，", {"exit": "放量"}]}]
        pat_atom_lines = [{"body": ["右侧在企稳后", {"atom": "站上新平台"}]}, {"body": ["大涨幅，放量"]}]
        fb_exit_lines = [{"body": ["持续", {"exit": "放量"}, "，", {"atom": "派发"}, "不明显"], "nodes": [step]}]
        cases = {
            "行里的退出:feedback": lambda a: edit(a, "feedback", "f-pc-2", lines=fb_exit_lines),
            "行里的退出:sample": lambda a: edit(a, "sample", "s-pc-3", lines=[{"body": ["底部", {"exit": "放量"}]}]),
            "行里的退出:pattern 定义": lambda a: edit(a, "pattern", "new_step", definition_lines=pat_exit_lines),
            "文字之外的退出:特征定义": lambda a: edit(a, "feature", "w-pc-1", definition_exits=[
                {"line": "1. 持续放量", "line_nth": 0, "text": "放量", "nth": 0}]),
            "文字之外的退出:盲看标记": lambda a: edit(a, "feedback", "f-pc-4", note_exits=[
                {"line": "看着像持续阴跌", "line_nth": 0, "text": "持续阴跌", "nth": 0}]),
            "文字之外的退出:旧写法 note": lambda a: edit(a, "feedback", "f-pc-5", note_exits=[
                {"line": "放量后放量", "line_nth": 0, "text": "放量", "nth": 1}]),
            "自动匹配开关": lambda a: edit(a, "feature", "w-pc-1", auto_match=False),
            "pattern 定义里的引用(原子)": lambda a: edit(a, "pattern", "new_step", definition_lines=pat_atom_lines),
        }
        for i, (what, write) in enumerate(cases.items(), start=1):
            adir = fresh(f"case{i}")
            write(adir)
            new_ok = True
            try:
                new_read(adir)
            except Exception as e:      # noqa: BLE001 —— 证据里照实记下
                new_ok = False
                log(f"  新版读出错:{e}")
            old = old_read(adir)
            check(new_ok, f"{what}:新版读得出")
            check(not old["ok"] and old["error_type"] == "AnnotationFileError",
                  f"{what}:旧版整个目录报错({old.get('error_type')}:{(old.get('message') or '')[:160]})")

        # 3. 用了之后:随字移动、纯文字不变、盲看标记原话不变
        adir = fresh("after")
        edit(adir, "feedback", "f-pc-2", lines=fb_exit_lines, note="持续放量，派发不明显")
        moved = [{"body": ["这几天一直持续", {"exit": "放量"}, "了，", {"atom": "派发"}], "nodes": [step]}]
        edit(adir, "feedback", "f-pc-2", lines=moved, note=store.lines_note(moved))
        m = store.text_marks("feedback", value_of(adir, "feedback", "f-pc-2"))
        check([m["text"][s:e] for s, e in m["exits"]] == ["放量"] and m["exits"] == [(7, 9)],
              f"改了旁边的字之后仍然退着(现在的字「{m['text']}」,退出 {m['exits']})")
        edit(adir, "pattern", "new_step", definition_lines=pat_atom_lines)
        check(value_of(adir, "pattern", "new_step")["definition"] == definition,
              "加了 pattern 定义里的引用之后,纯文字那一份一字不变")
        before = value_of(adir, "feedback", "f-pc-4")
        edit(adir, "feedback", "f-pc-4", note_exits=[{"line": "看着像持续阴跌", "line_nth": 0, "text": "持续阴跌", "nth": 0}])
        after = value_of(adir, "feedback", "f-pc-4")
        check({k: v for k, v in after.items() if k != "note_exits"} == before and after["note"] == before["note"]
              and after["lines"] == before["lines"], "盲看标记加上退出后,原话一个字不变")
        check(new_read(adir)["violations"] == [], "用了之后新版读出没有违规")

    log("结论:" + ("FU-V6 通过" if not failures else f"FU-V6 不过:{failures}"))
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
