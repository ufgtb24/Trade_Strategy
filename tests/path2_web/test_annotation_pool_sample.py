"""抽没标过的买点(.claude/skills/annotation-round/scripts/pool_sample.py):命令行入口、打印、写出的抽样文件。

app、全池扫描与买点核对用假的,不读行情;标注写在临时目录。钉住的要求:
- 这一版已经抽过的不重抽,照原样打印;旧抽样文件里他答过的「是 / 不是 / 看不准」(连同附的原话、没加引号读成真假值的)
  照样列出,没答的不写;
- 新抽:避开标过的和以前抽过的股票,每只至多一天,核对不是买点日的换下一个;写出的文件不带回答的键;
- 只有切法记录的股票也算标过;还没有 app 的 pattern 不抽。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from path2_web.annotation import store

VER = "0123456789abcdef"


def _script():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "pool_sample.py"
    spec = importlib.util.spec_from_file_location("_ars_pool_sample", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def cli(tmp_path, monkeypatch):
    """脚本模块,加一个运行它的 run(*参数) → 打印的各行。app 是假的:版本指纹 VER,基准 node bo。"""
    monkeypatch.chdir(tmp_path)                       # main 会换到仓库根;测完由它换回来
    mod = _script()
    app = SimpleNamespace(__name__="x.app.dag_spec")
    monkeypatch.setattr("path2_web.annotation.revision._registry", lambda: None)
    monkeypatch.setattr("path2_web.annotation.revision._find_mapping",
                        lambda pattern, reg: ({"app": "fake", "reference": "bo"}, app) if pattern == "p" else None)
    monkeypatch.setattr("path2_web.app_version.app_ver", lambda m: VER)

    def run(capsys, *args):
        assert mod.main(["p", "--rounds-dir", str(tmp_path / "rounds"), *args]) == 0
        out = capsys.readouterr().out.rstrip("\n").split("\n")
        assert out[-1] == mod.REREAD
        return out[:-1]
    return SimpleNamespace(mod=mod, run=run, pool=tmp_path / "rounds" / "p" / "pool")


def test_old_file_is_printed_with_his_answers(cli, capsys):
    cli.pool.mkdir(parents=True)
    f = cli.pool / f"2026-11-18-{VER}.yaml"
    f.write_text(f"""pattern: p
app: fake
app_ver: {VER}
scan: {{stocks: 9, errors: 1, buy_stocks: 4, buy_days: 8}}
excluded: {{annotated: 2, sampled_before: 0}}
samples:
- {{symbol: AAA, date: '2025-01-02', link: LA, answer: 'no', note: null}}
- {{symbol: BBB, date: '2025-01-03', link: LB, answer: 'yes', note: 这种就是}}
- {{symbol: CCC, date: '2025-01-06', link: LC, answer: unsure, note: null}}
- {{symbol: DDD, date: '2025-01-07', link: LD, answer: yes, note: null}}
- {{symbol: EEE, date: '2025-01-08', link: LE, answer: no, note: null}}
- {{symbol: FFF, date: '2025-01-09', link: LF, answer: null, note: null}}
- {{symbol: GGG, date: '2025-01-10', link: LG}}
""", encoding="utf-8")
    data = f.read_bytes()
    out = cli.run(capsys)
    assert out[0] == f"# 这一版已经抽过,不重抽: {f}"
    assert "全池 9 只(读不出 1 只)" in out[1] and "买点日 8 个" in out[1] and "避开有标注的 2 只" in out[1]
    assert out[2:] == ["1. AAA 2025-01-02  不是  LA", "2. BBB 2025-01-03  是（这种就是）  LB", "3. CCC 2025-01-06  看不准  LC",
                       "4. DDD 2025-01-07  是  LD", "5. EEE 2025-01-08  不是  LE", "6. FFF 2025-01-09  LF",
                       "7. GGG 2025-01-10  LG"]
    assert f.read_bytes() == data and list(cli.pool.iterdir()) == [f]


def test_new_sample_skips_marked_and_sampled_stocks_and_is_kept(cli, capsys, monkeypatch):
    cli.pool.mkdir(parents=True)
    (cli.pool / "2026-11-01-fedcba9876543210.yaml").write_text(
        "app_ver: fedcba9876543210\nsamples: [{symbol: OLD, date: '2025-01-02', link: L, answer: 'no', note: null}]\n",
        encoding="utf-8")
    days = {"AAA": ["2025-01-02", "2025-01-03"], "BBB": ["2025-01-06"], "BAD": ["2025-01-07"], "OLD": ["2025-01-02"],
            "MARKED": ["2025-01-02"]}
    monkeypatch.setattr("path2_web.eval_runner._resolve_meta", lambda *a: ("bo", 20))
    monkeypatch.setattr("path2_web.eval_runner._eval_core", lambda **kw: {
        "results": [{"symbol": s, "sample_dates": d} for s, d in days.items()], "meta": {"scanned": 9, "errors": 1}})
    monkeypatch.setattr(cli.mod, "_annotated_symbols", lambda cfg, pattern: {"MARKED"})
    monkeypatch.setattr(cli.mod, "_is_buy_day", lambda mod, cfg, s, d, ref: s != "BAD")
    out = cli.run(capsys)
    (f,) = cli.pool.glob(f"*-{VER}.yaml")
    doc = yaml.safe_load(f.read_text(encoding="utf-8"))
    assert sorted(x["symbol"] for x in doc["samples"]) == ["AAA", "BBB"]                # 每只至多一天
    assert all(set(x) == {"symbol", "date", "link"} and x["date"] in days[x["symbol"]] for x in doc["samples"])
    assert doc["app"] == "fake" and doc["excluded"] == {"annotated": 1, "sampled_before": 1}
    assert doc["scan"]["buy_stocks"] == 5 and doc["scan"]["buy_days"] == 6 and doc["scan"]["stocks"] == 9
    assert out[0] == f"# 新抽: {f}" and len(out) == 4
    monkeypatch.setattr("path2_web.eval_runner._eval_core", lambda **kw: pytest.fail("重抽了"))
    assert cli.run(capsys, "--n", "1")[1:] == out[1:]                                  # 再跑就是续上
    assert len(list(cli.pool.iterdir())) == 2


def test_pattern_without_an_app_is_not_sampled(cli, tmp_path):
    with pytest.raises(SystemExit, match="还没有 app"):
        cli.mod.main(["q", "--rounds-dir", str(tmp_path / "rounds")])


def test_pool_sample_counts_cut_only_stocks_as_annotated(tmp_path):
    """抽看没标过的买点时,有这个 pattern 的切法记录的股票算标过(原子反馈 spec 第 3 节):只有切法记录、没有样本和
    反馈的也不抽;别的 pattern 的切法记录不算。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}

    def cut(oid, symbol, pattern):
        return {"kind": "annotated_cut", "id": oid, "base": None,
                "value": {"id": oid, "symbol": symbol, "pattern": pattern, "app_id": "bo_only",
                          "app_ver": "0123456789abcdef", "node": "bo", "seen": [["2025-01-02", "2025-01-03"]],
                          "end": "2025-01-06"}}
    store.append_batch(cfg, [cut("c-pc-1", "AAA", "p"), cut("c-pc-2", "BBB", "q"),
                             {"kind": "sample", "id": "s-pc-3", "base": None,
                              "value": {"id": "s-pc-3", "symbol": "CCC", "date": "2025-01-02", "pattern": "p",
                                        "judgment": "pos", "members": []}}])
    assert _script()._annotated_symbols(cfg, "p") == {"AAA", "CCC"}
