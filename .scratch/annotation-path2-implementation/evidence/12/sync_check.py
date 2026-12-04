"""票 12（V-SYNC-1）两台机器往返核对：在 pc 和 upc 的主目录各跑一次，比两份输出。

用法：在 repo 根目录 `uv run python .scratch/annotation-path2-implementation/evidence/12/sync_check.py`
（upc 上没有这个文件时，把本文件内容原样存到任意位置再用同样的方式跑）。

只读：经 path2_web.annotation.store.read_annotations 重放标注目录，不写任何文件。
输出：
- machine：读的这台机器（两台本就不同，不参与比较）；code：当前检出的提交，两台应相同；
- files：标注目录里各机器的批次文件数，以及全部批次文件按文件名排序后「文件名、内容 sha256」整体的 sha256；
- state_sha256：重放出的状态去掉 machine 字段后，按键排序序列化再算 sha256——两台相同即「重放出的状态一致」；
- fingerprint：本机训练段副本指纹、各批记下的指纹、是否一致；
- conflicts / unsynced / violations / ignored_files：冲突、依据还没同步到的修改、合起来越界的成员框、不参与重放的文件。
"""
import hashlib
import json
import os
import subprocess

from path2_web.annotation.store import read_annotations
from path2_web.config import annotation_dir, load_config


def main():
    cfg = load_config()
    r = read_annotations(cfg)
    state = {k: v for k, v in r["state"].items() if k != "machine"}
    adir = annotation_dir(cfg)
    names = sorted(n for n in os.listdir(adir) if not n.startswith(".") and n.endswith(".json"))
    per_machine: dict = {}
    listing = hashlib.sha256()
    for n in names:
        m = n.split("-", 1)[0]
        per_machine[m] = per_machine.get(m, 0) + 1
        listing.update(f"{n}\t{hashlib.sha256((adir / n).read_bytes()).hexdigest()}\n".encode())
    out = {
        "machine": r["state"]["machine"],
        "code": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "files": {"per_machine": per_machine, "listing_sha256": listing.hexdigest()},
        "machines_through": r["machines"],
        "state_sha256": hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "fingerprint": r["fingerprint"],
        "conflicts": r["conflicts"],
        "unsynced": r["unsynced"],
        "violations": r["violations"],
        "ignored_files": r["ignored_files"],
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
