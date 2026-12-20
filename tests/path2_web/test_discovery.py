from path2_web.discovery import PatternRegistry


def test_discovers_bottom_burst():
    reg = PatternRegistry()
    assert "bottom_burst" in reg.ids()
    mod = reg.get("bottom_burst")
    assert hasattr(mod, "PATTERN_DAG")
    assert hasattr(mod, "analyze")
    # module_path 供子进程 import
    assert reg.module_path("bottom_burst") == "path2_apps.bottom_burst.dag_spec"


def test_unknown_pattern_returns_none():
    reg = PatternRegistry()
    assert reg.get("does_not_exist") is None


def test_refresh_idempotent():
    reg = PatternRegistry()
    before = set(reg.ids())
    reg.refresh()
    assert set(reg.ids()) == before


def test_broken_package_skipped(tmp_path, monkeypatch):
    # 在一个临时 apps 包里放一个 import 即抛错的 dag_spec → 记录 error、不崩
    import sys, importlib
    pkg = tmp_path / "fake_apps_broken"
    (pkg / "good" ).mkdir(parents=True)
    (pkg / "bad").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "good" / "__init__.py").write_text("")
    (pkg / "bad" / "__init__.py").write_text("")
    (pkg / "good" / "dag_spec.py").write_text(
        "class _S:\n    pattern_id='good_pat'\nPATTERN_DAG=_S()\n"
        "def eval_meta(): return {'end_node': 'bo', 'head_buffer_trading_days': 20}\n"
    )
    (pkg / "bad" / "dag_spec.py").write_text("raise RuntimeError('boom')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    reg = PatternRegistry(apps_pkg="fake_apps_broken")
    assert "good_pat" in reg.ids()
    assert "bad" in reg.errors()        # 残缺包记录错误、跳过


def test_same_pattern_id_twice_is_reported(tmp_path, monkeypatch, caplog):
    """两个目录写了同一个 pattern_id:照旧只有一个生效,被盖掉的那个目录说得出来。"""
    import importlib
    pkg = tmp_path / "fake_apps_twice"
    for d in ("a_first", "b_second"):
        (pkg / d).mkdir(parents=True)
        (pkg / d / "__init__.py").write_text("")
        (pkg / d / "dag_spec.py").write_text(
            "class _S:\n    pattern_id='same'\nPATTERN_DAG=_S()\n"
            "def eval_meta(): return {'end_node': 'bo', 'head_buffer_trading_days': 20}\n")
    (pkg / "__init__.py").write_text("")
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    reg = PatternRegistry(apps_pkg="fake_apps_twice")
    assert reg.ids() == ["same"] and reg.module_path("same") == "fake_apps_twice.b_second.dag_spec"
    assert set(reg.errors()) == {"a_first"} and "b_second" in reg.errors()["a_first"]
    assert any("b_second" in r.message for r in caplog.records)


def test_silent_declaration_mistakes_are_told_once_at_backend_start(tmp_path, monkeypatch, caplog):
    """目录名和 pattern_id 不同、默认值和 yaml 不一样:不拦、发现时不说,后端启动时逐个 app 说一次;查不了也照样启动。"""
    import importlib
    import path2_web.app as app_mod
    pkg = tmp_path / "fake_apps_notes"
    head = ("def eval_meta(params=None): return {'end_node': 'bo', 'head_buffer_trading_days': 20}\n"
            "class _S:\n    pattern_id='%s'\nPATTERN_DAG=_S()\n")
    params = ("class Params:\n    def __init__(self, n): self.n = n\n    def to_dict(self): return {'bo': {'n': self.n}}\n"
              "    @classmethod\n    def default(cls): return cls(1)\ndef load_params(): return Params(%d)\n")
    for d, text in {"fine": head % "fine" + params % 1, "other_dir": head % "named" + params % 2,
                    "broken": head % "broken" + params % 1 + "Params.to_dict = None\n"}.items():
        (pkg / d).mkdir(parents=True)
        (pkg / d / "__init__.py").write_text("")
        (pkg / d / "dag_spec.py").write_text(text)
    (pkg / "__init__.py").write_text("")
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    reg = PatternRegistry(apps_pkg="fake_apps_notes")
    assert reg.ids() == ["broken", "fine", "named"] and not reg.errors() and not caplog.records
    assert set(reg.notes()) == {"broken", "named"}
    assert "other_dir" in reg.notes()["named"][0] and "bo.n(1 / 2)" in reg.notes()["named"][1]
    monkeypatch.setattr(app_mod, "PatternRegistry", lambda: reg)
    app_mod.create_app(config_override={})
    assert [r.message.split("'")[1] for r in caplog.records] == ["broken", "named"]
