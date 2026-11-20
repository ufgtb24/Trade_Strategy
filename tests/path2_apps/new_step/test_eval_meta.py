"""eval_meta 协议:end_node 手声明 + head_buffer 从 Params 推导(参数改动自动传导);默认 yaml 可读。"""
from dataclasses import fields, replace

import pytest
import yaml

from path2_apps.new_step import eval_meta
from path2_apps.new_step.params import DEFAULT_YAML_PATH, Params, PlateauParams


def test_default_meta():
    """默认参数:end_node = plateau.today(plateau 容器 today 槽的当天);
    head_buffer = max_days + max_step_bars + max(old_window + 1, overhead_window)
    = 40 + 30 + max(15 + 1, 60)(前高从阶跃起点往前看 overhead_window 根)。"""
    assert eval_meta() == {"end_node": "plateau.today", "head_buffer_trading_days": 130}


@pytest.mark.parametrize("field, value, expect", [
    ("max_days", 10, 10 + 30 + 60),
    ("max_days", 50, 50 + 30 + 60),
    ("max_step_bars", 4, 40 + 4 + 60),
    ("old_window", 30, 40 + 30 + 60),            # 前高窗口仍更长,由它定
    ("old_window", 70, 40 + 30 + 70 + 1),        # 旧平台回看更长,由它定
    ("overhead_window", 90, 40 + 30 + 90),
    ("overhead_window", 10, 40 + 30 + 15 + 1),   # 前高窗口短,由旧平台回看定
])
def test_head_buffer_tracks_params(field, value, expect):
    """改任一回看相关的构造参数 → head_buffer 跟着动(推导而非手写常量)。"""
    p = Params.default()
    p = replace(p, plateau=replace(p.plateau, **{field: value}))
    meta = eval_meta(p)
    assert meta["head_buffer_trading_days"] == expect
    assert meta["end_node"] == "plateau.today"


def test_default_yaml_loads():
    """默认 params.yaml 经 from_yaml 读入不报错,且 plateau section 写全了 24 个值。"""
    p = Params.from_yaml(DEFAULT_YAML_PATH)
    assert isinstance(p.plateau, PlateauParams)
    raw = yaml.safe_load(DEFAULT_YAML_PATH.read_text(encoding="utf-8"))
    assert set(raw) == {"plateau", "edges"}
    assert set(raw["plateau"]) == {f.name for f in fields(PlateauParams)}
    assert len(raw["plateau"]) == 25
    assert not raw["edges"]
