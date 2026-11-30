"""盲看记录装原话编辑器:存储收一次、再改就拒(原子反馈 spec 第 5 节「盲看记录……lines,创建后和 answer、note 一样
不能改、不能删」;第 8 节「本 spec 只保证编辑器组件和存储能接上」)。

例子 tests/path2_web/fixtures/blind_lines_editor_v1.json 的两个值由前端真装编辑器写出(前端那一半在
path2_web_ui/tests/components.lines-editor-blind.spec.ts,核编辑器写出的与例子逐键相同);这里把 create 写进临时
标注目录,经存储的保存路径通过、重放原样,再把 change 写上去整批被拒(blind_immutable),一个文件都不多写。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from path2_web.annotation import store

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "blind_lines_editor_v1.json").read_text(encoding="utf-8"))


def _hashes(adir: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in adir.iterdir()}


def test_editor_written_blind_mark_saves_once_and_its_change_is_rejected(tmp_path):
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": FIXTURE["machine"]}
    create = FIXTURE["create"]
    store.append_batch(cfg, [create])
    read = store.read_annotations(cfg)
    [chart] = read["state"]["charts"]
    value = {k: v for k, v in create["value"].items() if k != "symbol"}
    assert chart["symbol"] == create["value"]["symbol"] and chart["feedback"] == [value]
    assert read["violations"] == []

    change = {**FIXTURE["change"], "base": read["revs"]["feedback"][create["id"]]}
    before = _hashes(adir)
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, [change])
    assert [(r["code"], r.get("feedback")) for r in e.value.reasons] == [("blind_immutable", create["id"])]
    assert _hashes(adir) == before
