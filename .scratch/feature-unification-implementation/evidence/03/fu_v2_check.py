"""FU-V2 被并掉的名字事后查得到它并进了谁(票 03 当场验),以及现有标注的 golden 重放除名字历史外逐键不变。

做法:
1. 起真的临时后端(path2_web_ui/e2e/annotationBackend.py,临时标注目录、机器名固定),经 HTTP 的保存路由照约定的
   形状手拼批次写进去,再经读路由读出 name_history。合并照和票 16 约定的那一批:删掉被并的特征,框和属性改指留下
   的那个,写着被并那个名字的主动引用换成留下那个的名字。验的几种:
   A. FU-V2 的例子:建一个特征、在三处反馈的原话里标它(没有框)、改名(三处引用的字一起换)、再并进另一个特征;
      列得出「以前叫过什么、并进了谁」,和实际做的一致;
   B. 连着并两次(一次按引用、一次按框)跟到最后那一个;拆回之后不再列成并进了谁;
   C. 被并的特征没有框、主动引用只在盲看标记里(改不了,那一批里没有字可换):认不认得出,照实记;
   D. 合并的那台机器当时一处引用都看不到(另一台标的还没同步来):两个后端各用一个目录,手动同步,照实记;
   E. 一个名字先后被两个特征叫过,历史里两个都列得出;
   F. 被并掉的特征的名字后来被另一个特征叫过、又改掉:写着它的残留引用说不准指谁,这个名字不进 by_name。
2. golden:把真标注目录拷到临时目录(只读拷贝),用本票开工前那个提交的整个 path2_web 包(git archive 取出,另起
   Python 进程)和本分支的代码各读一遍,除 name_history 外逐键(连键的先后)相同。输入的身份记成全部批次文件
   (文件名 + 内容 sha256)排好后的 sha256;真标注里的内容不写进结果,只写计数。

运行(在本票 worktree 根目录):uv run python .scratch/feature-unification-implementation/evidence/03/fu_v2_check.py
输出写到同目录 fu_v2_result.txt;各项的实际结果都写进去。A、B、E、F 与 golden 全过、C 与 D 照实记下时退出码 0。
只写临时目录,不碰真标注。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OLD_COMMIT = "a25caf52c313386682bb255b96fa31d0a27ad241"      # 本票开工时 annotation-path2 的提交(票 03 认领)
OLD_READER = r"""
import json, sys
from path2_web.annotation import store
r = store.read_annotations({"annotation_dir": sys.argv[1], "machine": "pc"})
print(json.dumps({"store_file": store.__file__, "read": r}, ensure_ascii=False))
"""


class Backend:
    """一个临时后端进程:标注目录 adir、机器名 machine,经 HTTP 读写。"""

    def __init__(self, adir: Path, machine: str, log: Path):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.log = log.open("w")
        self.proc = subprocess.Popen([sys.executable, str(ROOT / "path2_web_ui/e2e/annotationBackend.py"),
                                      str(self.port), str(adir), machine], cwd=ROOT, stdout=self.log,
                                     stderr=subprocess.STDOUT)
        deadline = time.time() + 90
        while True:
            try:
                self.get()
                return
            except (urllib.error.URLError, ConnectionError):
                if self.proc.poll() is not None or time.time() > deadline:
                    raise RuntimeError(f"临时后端没起来,见 {log}")
                time.sleep(0.5)

    def get(self) -> dict:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/annotations", timeout=10) as r:
            return json.load(r)

    def post(self, ops: list[dict]) -> dict:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/annotations/batch",
                                     data=json.dumps({"ops": ops}).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"保存被拒: {e.read().decode()}") from None

    def close(self) -> None:
        self.proc.terminate()
        self.proc.wait(timeout=20)
        self.log.close()


def feature(oid, name, base=None):
    return {"kind": "feature", "id": oid, "base": base, "value": None if name is None else {"id": oid, "name": name}}


def box(oid, fid, base=None):
    return {"kind": "box", "id": oid, "base": base,
            "value": {"id": oid, "symbol": "AAPL", "feature": fid, "start": "2024-03-01", "end": "2024-03-05"}}


REF = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}
DAYS = ("2024-03-08", "2024-03-11", "2024-03-12")


def mentions(name, ids, revs=None):
    """三处反馈(picked),每处原话「回踩之后」后面一个写着 name 的原子。revs 给了就是改写(base 取它)。"""
    out = []
    for fid, day in zip(ids, DAYS):
        out.append({"kind": "feedback", "id": fid, "base": (revs or {}).get(fid),
                    "value": {"id": fid, "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step",
                              "app_ver": "0123456789abcdef", "start": day, "end": day, "target": "point",
                              "source": "picked", "note": f"回踩之后{name}", "reference": REF,
                              "lines": [{"body": ["回踩之后", {"atom": name}]}]}})
    return out


def blind(fid, name):
    """一条盲看标记(source random),原话里一个写着 name 的原子。"""
    return {"kind": "feedback", "id": fid, "base": None,
            "value": {"id": fid, "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step",
                      "app_ver": "0123456789abcdef", "start": "2024-04-02", "end": "2024-04-02", "target": "point",
                      "source": "random", "answer": "neg", "note": f"看着像{name}",
                      "lines": [{"body": ["看着像", {"atom": name}]}]}}


def main() -> int:
    out_path = Path(__file__).with_name("fu_v2_result.txt")
    lines_out: list[str] = []
    failed: list[str] = []

    def log(msg: str) -> None:
        lines_out.append(msg)
        print(msg)

    def check(cond: bool, what: str) -> None:
        log(f"  [{'过' if cond else '不过'}] {what}")
        if not cond:
            failed.append(what)

    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "path2_web", "path2_web_ui/e2e"],
                           capture_output=True, text=True).stdout.strip()
    log(f"代码:本分支 HEAD {head}(path2_web、e2e 后端{'有' if dirty else '无'}未提交改动);旧版 {OLD_COMMIT}")

    with tempfile.TemporaryDirectory(prefix="fu_v2_") as tmp:
        tmp = Path(tmp)

        def fresh(name: str) -> Path:
            d = tmp / name / "annotations"
            d.mkdir(parents=True)
            return d

        # ------------------------------------------------ A
        log("\nA. 建「企稳」、在三处反馈的原话里标它(没有框)、改名「稳住」、再并进「平台」")
        be = Backend(fresh("a"), "pc", tmp / "a.log")
        try:
            ids = ("f-pc-3", "f-pc-4", "f-pc-5")
            be.post([feature("w-pc-1", "企稳"), feature("w-pc-2", "平台"), *mentions("企稳", ids)])
            r = be.get()
            r = be.post([feature("w-pc-1", "稳住", r["revs"]["feature"]["w-pc-1"]),
                         *mentions("稳住", ids, r["revs"]["feedback"])])
            log(f"  改名之后 name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            r = be.post([feature("w-pc-1", None, r["revs"]["feature"]["w-pc-1"]),
                         *mentions("平台", ids, r["revs"]["feedback"])])
            r = be.get()
            log(f"  合并之后 name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            log(f"  合并之后 merges = {json.dumps(r['merges'], ensure_ascii=False)}")
            check(r["name_history"]["features"] == [
                {"id": "w-pc-1", "former_names": ["企稳", "稳住"], "deleted": True, "survivor": "w-pc-2"}],
                "列得出 w-pc-1 以前叫过「企稳」「稳住」、并进了 w-pc-2(平台)")
            check(r["name_history"]["by_name"] == {}, "被并掉的名字不进 by_name(残留引用显示成没接上)")
        finally:
            be.close()

        # ------------------------------------------------ B
        log("\nB. 「放量」按引用并进「量大」,「量大」再按框并进「持续放量」;再依次拆回")
        be = Backend(fresh("b"), "pc", tmp / "b.log")
        try:
            ids = ("f-pc-3", "f-pc-4", "f-pc-5")
            be.post([feature("w-pc-1", "放量"), feature("w-pc-2", "量大"), feature("w-pc-6", "持续放量"),
                     box("b-pc-7", "w-pc-2"), *mentions("放量", ids)])
            r = be.get()
            a_rev = r["revs"]["feature"]["w-pc-1"]
            r = be.post([feature("w-pc-1", None, a_rev), *mentions("量大", ids, r["revs"]["feedback"])])
            b_rev = r["revs"]["feature"]["w-pc-2"]
            r = be.post([box("b-pc-7", "w-pc-6", r["revs"]["box"]["b-pc-7"]), feature("w-pc-2", None, b_rev),
                         *mentions("持续放量", ids, r["revs"]["feedback"])])
            log(f"  并两次之后 features = {json.dumps(r['name_history']['features'], ensure_ascii=False)}")
            check([e.get("survivor") for e in r["name_history"]["features"]] == ["w-pc-6", "w-pc-6"],
                  "两个被并掉的都跟到最后那一个 w-pc-6(持续放量)")
            r = be.post([feature("w-pc-2", "量大", b_rev), box("b-pc-7", "w-pc-2", r["revs"]["box"]["b-pc-7"]),
                         *mentions("量大", ids, r["revs"]["feedback"])])
            log(f"  拆回「量大」之后 features = {json.dumps(r['name_history']['features'], ensure_ascii=False)}")
            check(r["name_history"]["features"] == [
                {"id": "w-pc-1", "former_names": ["放量"], "deleted": True, "survivor": "w-pc-2"}],
                "拆回「量大」后它不再列成被并掉的,「放量」跟到 w-pc-2")
            r = be.post([feature("w-pc-1", "放量", a_rev), *mentions("放量", ids, r["revs"]["feedback"])])
            log(f"  拆回「放量」之后 name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            check(r["name_history"] == {"features": [], "by_name": {}}, "都拆回后不再列成并进了谁")
        finally:
            be.close()

        # ------------------------------------------------ C
        log("\nC. 被并的「企稳」没有框、主动引用只在盲看标记里;并进「平台」(那一批只有一条删除)")
        be = Backend(fresh("c"), "pc", tmp / "c.log")
        try:
            be.post([feature("w-pc-1", "企稳"), feature("w-pc-2", "平台"), blind("f-pc-3", "企稳")])
            r = be.get()
            r = be.post([feature("w-pc-1", None, r["revs"]["feature"]["w-pc-1"])])
            got = r["name_history"]["features"]
            log(f"  实际结果 features = {json.dumps(got, ensure_ascii=False)}")
            log(f"  认出并进了谁:{'是' if got and 'survivor' in got[0] else '否'}(照实记)")
            c_recognized = bool(got and "survivor" in got[0])
        finally:
            be.close()

        # ------------------------------------------------ D
        log("\nD. upc 在三处原话里标了「企稳」,还没同步到 pc 时 pc 把「企稳」并进「平台」")
        pc_dir, upc_dir = fresh("d_pc"), fresh("d_upc")

        def sync() -> None:
            for src, dst in ((pc_dir, upc_dir), (upc_dir, pc_dir)):
                for p in src.iterdir():
                    if not (dst / p.name).exists():
                        shutil.copy2(p, dst / p.name)

        pc = Backend(pc_dir, "pc", tmp / "d_pc.log")
        upc = Backend(upc_dir, "upc", tmp / "d_upc.log")
        try:
            pc.post([feature("w-pc-1", "企稳"), feature("w-pc-2", "平台")])
            sync()
            upc.post(mentions("企稳", ("f-upc-3", "f-upc-4", "f-upc-5")))
            r = pc.get()
            pc.post([feature("w-pc-1", None, r["revs"]["feature"]["w-pc-1"])])
            sync()
            got_pc, got_upc = pc.get()["name_history"], upc.get()["name_history"]
            log(f"  同步后 pc 读出 {json.dumps(got_pc, ensure_ascii=False)}")
            log(f"  同步后 upc 读出 {json.dumps(got_upc, ensure_ascii=False)}")
            check(got_pc == got_upc, "两台读出同一份名字历史")
            d_recognized = bool(got_pc["features"] and "survivor" in got_pc["features"][0])
            log(f"  认出并进了谁:{'是' if d_recognized else '否'}(照实记)")
        finally:
            pc.close()
            upc.close()

        # ------------------------------------------------ E
        log("\nE. 「稳定」先给 A、A 改名「企稳」后又给 B,B 再改名「平稳」")
        be = Backend(fresh("e"), "pc", tmp / "e.log")
        try:
            be.post([feature("w-pc-1", "稳定")])
            r = be.get()
            r = be.post([feature("w-pc-1", "企稳", r["revs"]["feature"]["w-pc-1"]), feature("w-pc-2", "稳定")])
            log(f"  B 还叫「稳定」时 name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            r = be.post([feature("w-pc-2", "平稳", r["revs"]["feature"]["w-pc-2"])])
            log(f"  B 改名之后 name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            check(r["name_history"]["by_name"].get("稳定") == ["w-pc-1", "w-pc-2"], "「稳定」的历史里两个特征都列得出")
        finally:
            be.close()

        # ------------------------------------------------ F
        log("\nF. A「稳定」被盲看标记引用、按框并进「平台」;之后 B 起名「稳定」又改名「平稳」")
        be = Backend(fresh("f"), "pc", tmp / "f.log")
        try:
            be.post([feature("w-pc-1", "稳定"), feature("w-pc-2", "平台"), box("b-pc-3", "w-pc-1"),
                     blind("f-pc-4", "稳定")])
            r = be.get()
            be.post([box("b-pc-3", "w-pc-2", r["revs"]["box"]["b-pc-3"]),
                     feature("w-pc-1", None, r["revs"]["feature"]["w-pc-1"])])
            r = be.post([feature("w-pc-5", "稳定")])
            r = be.post([feature("w-pc-5", "平稳", r["revs"]["feature"]["w-pc-5"])])
            log(f"  name_history = {json.dumps(r['name_history'], ensure_ascii=False)}")
            check("稳定" not in r["name_history"]["by_name"], "「稳定」不进 by_name(不会只剩 B、认给 B)")
        finally:
            be.close()

        # ------------------------------------------------ golden
        log("\ngolden:真标注的一份拷贝,旧版与本分支各读一遍,除 name_history 外逐键相同")
        sys.path.insert(0, str(ROOT))
        from path2_web.config import annotation_dir, load_config

        real = annotation_dir(load_config()).resolve()
        copy = tmp / "golden" / "annotations"
        shutil.copytree(real, copy)
        batch_files = sorted(p for p in copy.iterdir() if p.suffix == ".json")
        n_files = len(batch_files)
        digest = hashlib.sha256("".join(f"{p.name}\t{hashlib.sha256(p.read_bytes()).hexdigest()}\n"
                                        for p in batch_files).encode()).hexdigest()
        old_tree = tmp / "old_tree"
        old_tree.mkdir()
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", OLD_COMMIT, "path2_web"], capture_output=True,
                                 check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(old_tree)], input=archive, check=True)

        def read_with(tree: Path) -> dict:
            env = {**os.environ, "PYTHONPATH": str(tree)}
            p = subprocess.run([sys.executable, "-c", OLD_READER, str(copy)], cwd=tree, env=env, capture_output=True,
                               text=True, check=True)
            return json.loads(p.stdout)

        old, new = read_with(old_tree), read_with(ROOT)
        log(f"  拷贝了 {n_files} 个批次文件,输入身份 sha256 {digest};旧版读的是 {Path(old['store_file']).relative_to(tmp)}")
        nh = new["read"].pop("name_history")
        check(Path(old["store_file"]).is_relative_to(old_tree) and Path(new["store_file"]).is_relative_to(ROOT),
              "两边读的确实是旧树与本分支的代码")
        check(list(old["read"]) == list(new["read"]) and old["read"] == new["read"],
              "除 name_history 外逐键(连键的先后)相同")
        log(f"  真标注的 name_history:{len(nh['features'])} 个特征有名字历史,by_name {len(nh['by_name'])} 个旧名")

    log("\n结论:")
    log(f"  A、B、E、F 与 golden:{'全过' if not failed else '有不过的:' + '；'.join(failed)}")
    log(f"  C(盲看标记里的引用):{'认得出' if c_recognized else '认不出'};D(合并的机器看不到引用):"
        f"{'认得出' if d_recognized else '认不出'}")
    log("  FU-V2:" + ("过" if c_recognized and d_recognized and not failed else
                     "不过(合并那一半有认不出的情形;改名那一半与认得出的合并照常)"))
    out_path.write_text("\n".join(lines_out) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
