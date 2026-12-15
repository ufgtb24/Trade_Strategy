"""一次性:用本票代码写出 deferred 旁注、挪出去与第二次(deferral)的毛病、提前结束的整轮毛病,拷到 OUT 供基线代码读。"""
import os, shutil
from pathlib import Path
from tests.path2_web.test_annotation_move_out import (CHART, MO, PROBLEM, P, _buys, _end, _freeze, _move, _rounds, _sample,
                                                      _save, _setup, env, store)  # noqa: F401
from tests.path2_web.test_annotation_move_out import test_the_place_comes_back_next_round_and_a_second_move_becomes_a_question as t2


def test_make(env):
    t2(env)                                  # 挪出去一次、下一轮第二次 → deferral 那条
    out = Path(os.environ["OUT"])
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(_rounds(env), out)
