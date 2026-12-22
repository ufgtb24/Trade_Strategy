"""web 测试通用 fixture。

`disable_yaml_loading` autouse:web 测试合成 fixture(POS / 缓冲扫描 fixture)与
RELAXED override 的设计期假设是基于 Params.default()(宽松值),不基于 yaml 的
V3.3 B 方案严值。把 load_params 临时替成 Params.default 保测试稳定;生产路径
yaml SSoT 热加载语义不变(由 tests/path2/apps/test_params.py::test_load_params_reads_default_yaml 覆盖)。

`_no_live_sessions` autouse:维修窗口那几处(path2_web/annotation/fix_window.py、fix_launch.py)碰不到真对话、弹不出真窗口——
跑测试的多半就是一段 Claude Code 对话,环境里带着它的编号,不去掉会读到它的真记录;查活着的对话换成一问就失败,要用的测试自己给
假的;弹窗的命令对所有测试(连同它们起的子进程)指到 /bin/false,要用的测试自己换成假的。

`data_cfg`:测试配置里网页读行情的目录那一项(view_dataset_dir,见 path2_web/api.py)。
"""
import pytest

import path2_apps.bottom_burst as _bbb
import path2_apps.bottom_burst.dag_spec as _bbb_dag
from path2_web.annotation import fix_launch, fix_window

TRAIN_END = "2025-12-31"


@pytest.fixture(autouse=True)
def _stub_load_params_to_default(monkeypatch):
    # 包 init 与 dag_spec 子模块都 export load_params(registry 注册的是 .dag_spec
    # 路径,所以 scan worker 拿到 dag_spec 而非包 init),两处都要 stub。
    monkeypatch.setattr(_bbb, "load_params", _bbb.Params.default)
    monkeypatch.setattr(_bbb_dag, "load_params", _bbb_dag.Params.default)


@pytest.fixture(autouse=True)
def _no_live_sessions(monkeypatch):
    def real():
        raise AssertionError("测试问到了真的活着的对话:先把 fix_window.agents 换成假的")
    monkeypatch.setenv(fix_launch.GHOSTTY_ENV, "/bin/false")
    monkeypatch.setattr(fix_launch, "PATIENCE", 0)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.setattr(fix_window, "agents", real)


def data_cfg(data_dir) -> dict:
    """配置里网页读行情的目录:{"view_dataset_dir": data_dir}。"""
    return {"view_dataset_dir": str(data_dir)}
