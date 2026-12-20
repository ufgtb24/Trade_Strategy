"""pattern 发现:扫 path2_apps/*/ 找含 PATTERN_DAG + eval_meta 的包,建 {pattern_id: module} 注册表。

新 app 必须:
1. 模块级常量 PATTERN_DAG
2. callable analyze(df, params=None)
3. callable eval_meta(params=None) -> {"end_node": str, "head_buffer_trading_days": int}

任一缺失 / 报错 → 跳过 + log warning,/patterns 不返回。
两个目录写了同一个 pattern_id → 后扫到的生效,被盖掉的目录记进 errors() + log warning,不拦。
声明里写错不报错的另两样(参数默认值和 yaml 不一样、目录名和 pattern_id 不同)见 notes(),也不拦:网页后端启动时
(app.create_app)逐个 app 打印一次,标注改完 app 的自查(annotation/round_checks.self_check)对那一个 app 打印;发现时不打,
会话侧每条命令都重新发现一遍,每条都说一遍别的 app 的事没有用。
"""
from __future__ import annotations

import importlib
import logging
import pkgutil
import sys
from typing import Mapping

log = logging.getLogger(__name__)


def _validate_eval_meta(mod, name: str) -> str | None:
    """检查 mod 满足 eval_meta 协议;返回错误说明 str(None=OK)。"""
    fn = getattr(mod, "eval_meta", None)
    if not callable(fn):
        return "missing callable eval_meta()"
    load_params = getattr(mod, "load_params", None)
    try:
        meta = fn(load_params()) if callable(load_params) else fn()
    except Exception as e:           # noqa: BLE001
        return f"eval_meta() raised: {type(e).__name__}: {e}"
    if not isinstance(meta, dict):
        return f"eval_meta() returned non-dict: {type(meta).__name__}"
    if "end_node" not in meta or not isinstance(meta["end_node"], str):
        return "eval_meta() missing or non-str 'end_node'"
    if ("head_buffer_trading_days" not in meta
            or not isinstance(meta["head_buffer_trading_days"], int)):
        return "eval_meta() missing or non-int 'head_buffer_trading_days'"
    return None


def _flat(params: Mapping, prefix: str = "") -> dict:
    out = {}
    for k, v in params.items():
        out.update(_flat(v, f"{prefix}{k}.") if isinstance(v, Mapping) else {prefix + str(k): v})
    return out


def declaration_notes(mod, app_dir: str) -> list[str]:
    """app 声明里写错不报错的两样,照实说、不拦(为别的用途留着两套值的 app 也有):
    - 参数默认值(Params.default():PATTERN_DAG、不带参数的 analyze、测试用它)和 params.yaml(load_params():网页、定格、
      看图脚本用它)不一样:测试测的不是用户看到的那一版;
    - 目录名和 pattern_id 不是同一个词:网页、mapping、各命令都按 pattern_id 认 app。"""
    out = []
    pid = mod.PATTERN_DAG.pattern_id
    if pid != app_dir:
        out.append(f"目录名 {app_dir} 和 pattern_id {pid} 不是同一个词:各命令按后者认 app,改成一样")
    params, load = getattr(mod, "Params", None), getattr(mod, "load_params", None)
    if hasattr(params, "default") and callable(load):
        code, file = _flat(params.default().to_dict()), _flat(load().to_dict())
        diff = [f"{k}({code.get(k)!r} / {file.get(k)!r})" for k in {**code, **file} if code.get(k) != file.get(k)]
        if diff:
            out.append("params.py 的默认值和 params.yaml 不一样(默认值 / yaml):" + "、".join(diff)
                       + ";测试用前者、网页用后者,改成一致")
    return out


def _discover(apps_pkg: str):
    """返回 (modules: {pattern_id: module}, errors: {sub_pkg_name: err_str})。"""
    modules, errors, dirs = {}, {}, {}
    try:
        pkg = importlib.import_module(apps_pkg)
    except Exception as e:
        return modules, {apps_pkg: f"{type(e).__name__}: {e}"}
    for m in pkgutil.iter_modules(pkg.__path__):
        if not m.ispkg:
            continue
        try:
            mod = importlib.import_module(f"{apps_pkg}.{m.name}.dag_spec")
            dag = getattr(mod, "PATTERN_DAG", None)
            if dag is None:
                continue
            err = _validate_eval_meta(mod, m.name)
            if err:
                errors[m.name] = f"eval_meta gate: {err}"
                log.warning("pattern %r skipped: %s", m.name, err)
                continue
            if dag.pattern_id in dirs:
                was = dirs[dag.pattern_id]
                errors[was] = f"pattern_id {dag.pattern_id!r} 和目录 {m.name} 的撞名,被它盖掉:改掉其中一个"
                log.warning("pattern %r skipped: %s", was, errors[was])
            modules[dag.pattern_id], dirs[dag.pattern_id] = mod, m.name
        except Exception as e:
            errors[m.name] = f"{type(e).__name__}: {e}"
    return modules, errors


class PatternRegistry:
    """缓存含 PATTERN_DAG + 合规 eval_meta 的 app 模块。
    refresh 重扫;invalidate 弹某 pattern 子模块缓存。"""

    def __init__(self, apps_pkg: str = "path2_apps"):
        self.apps_pkg = apps_pkg
        self._modules: dict = {}
        self._errors: dict = {}
        self.refresh()

    def refresh(self) -> None:
        importlib.invalidate_caches()
        self._modules, self._errors = _discover(self.apps_pkg)

    def ids(self) -> list:
        return sorted(self._modules)

    def errors(self) -> dict:
        return dict(self._errors)

    def notes(self) -> dict:
        """{pattern_id: [声明里写错不报错的各样]}(declaration_notes),没有的不列。"""
        out = {}
        for pid, mod in self._modules.items():
            try:
                said = declaration_notes(mod, mod.__name__.split(".")[-2])
            except Exception as e:           # noqa: BLE001  只是提醒,查不了也不能让后端起不来
                said = [f"声明查不了: {type(e).__name__}: {e}"]
            if said:
                out[pid] = said
        return out

    def get(self, pattern_id: str):
        return self._modules.get(pattern_id)

    def module_path(self, pattern_id: str):
        mod = self._modules.get(pattern_id)
        return mod.__name__ if mod else None

    def invalidate(self, pattern_id: str) -> None:
        mod = self._modules.get(pattern_id)
        if mod is None:
            return
        app_prefix = mod.__name__.rsplit(".", 1)[0]
        for name in [n for n in sys.modules if n == app_prefix or n.startswith(app_prefix + ".")]:
            sys.modules.pop(name, None)
        self.refresh()
