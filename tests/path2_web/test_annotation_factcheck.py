"""摆题、贴说明之前的事实核对闸(path2_web/annotation/factcheck.py),连同它接在写的那几处(questions.place、
remarks.write)和命令行(questions.py、remarks.py 的 --hold / --from / post,factcheck.py show)。

只用合成数据:轮次目录在临时目录,核对结果在测试里现写(真流程里是核对员写的),不读真实标注、不读行情。

钉住的要求(spec §3.3:事实核对核要摆的题与说明,核不过的那道不摆):
- 指纹:改题排第几、哪一轮摆的不变;改别的任何一个字就变;
- 闸:没有核对结果拒;结果不在这个 pattern 的核对目录里拒;结果里没有这一份(改过之后)拒;核对报了错、撑不住、
  口径没写清的拒并逐处列出,目录里没交上来的那几份报了问题的同样拒(不能只交说对的那份);核对员写走了样(节里一句
  结论都没有、顶格行认不出)拒,没交上来的写走了样的不管;只有核过、对的、核不了、要猜的放行;
- 摆题:该不该买的题与选择题没结果不摆;报了问题的不摆、一个文件也不写;照核对改了、重核之后摆得下;逐天题、
  起草题、修工具转成的题不核;
- 贴说明:「读成 X」与其余说明没结果不写;挪出去的旁注不核;
- 命令行:不带 --hold 的拒;--hold 写稿、打印指纹;--from 照稿摆,核对报了问题的拒,改过稿之后旧结果不算;
  说明的稿走 post;题的稿不能当说明贴;show 打印节首那一行。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from path2_web.annotation import factcheck as FC
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA
from tests.path2_web.factcheck_helpers import vouch
from tests.path2_web.test_annotation_remarks import _draft, _facts

P = "new_step"
BUY = {"type": "buy", "symbol": "AAPL", "date": "2024-03-08", "unannotated": False, "text": "这天阶跃放量不够"}


def _result(rounds: Path, *sections: tuple, name="2026-12-15-事实核对.md") -> Path:
    """在核对目录里写一份核对结果:sections 是 (指纹, [各行结论])。"""
    folder = FC.folder(rounds, P)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    body = ["# 事实核对", ""]
    for s, lines in sections:
        body += ["## 稿", FC.mark(s), *lines, ""]
    path.write_text("\n".join(body) + "\n", encoding="utf-8")
    return path


def test_stamp_ignores_rank_and_round_only():
    s = FC.stamp("question", P, BUY)
    assert FC.stamp("question", P, {**BUY, "rank": 3, "round": "2026-12-15-1"}) == s
    assert FC.stamp("question", P, {**BUY, "text": "这天阶跃放量不够。"}) != s
    assert FC.stamp("remark", P, BUY) != s and FC.stamp("question", "bb", BUY) != s
    assert len(s) == 10


def test_gate_refuses_until_a_clean_result_of_this_very_content(tmp_path):
    where = FC.folder(tmp_path, P)
    s = FC.stamp("question", P, BUY)
    assert "还没有事实核对结果" in FC.gate("question", P, BUY, None, where=where)[0]
    outside = tmp_path / "别处.md"
    outside.write_text(FC.mark(s) + "\n- 核过、对的：都对\n", encoding="utf-8")
    assert "不在" in FC.gate("question", P, BUY, [outside], where=where)[0]
    other = _result(tmp_path, (FC.stamp("question", P, {**BUY, "date": "2024-03-07"}), ["- 核过、对的：都对"]))
    assert "核对结果里没有这一份" in FC.gate("question", P, BUY, [other], where=where)[0]
    garbled = _result(tmp_path, (s, ["这道题我看了，没问题"]), name="garbled.md")
    assert "一行认得出的结论都没有" in FC.gate("question", P, BUY, [garbled], where=where)[0]
    odd = _result(tmp_path, (s, ["- 核过、对的：日期对", "- 大致对：放量"]), name="odd.md")
    assert "认不出的行" in FC.gate("question", P, BUY, [odd], where=where)[0]
    ok = _result(tmp_path, (s, ["- 核过、对的：日期对", "- 核不了：前一段没有行情",
                                "- 要猜的：「这样的」——会读成这一天，也可能是这一段"]), name="ok.md")
    assert FC.gate("question", P, BUY, [ok], where=where) == []        # 写走了样的那两份没交:重派的路,不拦;措辞(要猜的)也不拦
    assert FC.gate("question", P, {**BUY, "rank": 2}, [ok], where=where) == []      # 改排第几不用重核
    bad = _result(tmp_path, (s, ["- 核过、对的：日期对", "- 错：那天不是阶跃，是平台", "  看图：look.py 那一天",
                                 "- 口径没写清：放量按哪段比", "- 核不了：前一段没有行情"]), name="bad.md")
    why = FC.gate("question", P, BUY, [bad], where=where)
    assert len(why) == 2 and "「- 错：那天不是阶跃，是平台」" in why[0] and "口径没写清" in why[1]
    assert FC.gate("question", P, BUY, [ok, bad], where=where)                         # 有一份报了问题就拒
    why = FC.gate("question", P, BUY, [ok], where=where)                               # 只交说对的那份也拒
    assert len(why) == 2 and all("另一份核对结果 bad.md" in x and "不能只交说对的那份" in x for x in why)


def test_place_refuses_without_or_with_a_failing_check_and_places_after_fix(tmp_path):
    """验收:没有核对结果拒摆;核对报了问题的那道不摆(一个文件也不写);照核对改了、重核之后摆得下。"""
    with pytest.raises(Q.Refused, match="还没有事实核对结果"):
        Q.place(tmp_path, P, BUY, machine="pc")
    bad = _result(tmp_path, (FC.stamp("question", P, BUY), ["- 错：2024-03-08 不是买点日，app 买在 03-11"]))
    with pytest.raises(Q.Refused, match="报了问题") as e:
        Q.place(tmp_path, P, BUY, machine="pc", factcheck=[bad])
    assert "03-11" in e.value.reasons[0]
    assert not Q.question_dir(tmp_path, P).exists()
    fixed = {**BUY, "date": "2024-03-11"}
    with pytest.raises(Q.Refused, match="核对结果里没有这一份"):          # 改了之后旧结果不算,要重核
        Q.place(tmp_path, P, fixed, machine="pc", factcheck=[bad])
    ok = _result(tmp_path, (FC.stamp("question", P, fixed), ["- 核过、对的：03-11 是买点日"]), name="recheck.md")
    made = Q.place(tmp_path, P, fixed, machine="pc", factcheck=[bad, ok])
    assert made["date"] == "2024-03-11" and len(Q.read(tmp_path, P).questions) == 1


def test_choice_questions_need_it_and_day_draft_fix_do_not(tmp_path):
    choice = {"type": "reading", "topic": "t", "text": "前高按哪段看？", "options": ["甲", "乙"], "recommendation": "a"}
    with pytest.raises(Q.Refused, match="还没有事实核对结果"):
        Q.place(tmp_path, P, choice, machine="pc")
    assert Q.place(tmp_path, P, choice, machine="pc", factcheck=vouch(tmp_path, P, choice))["type"] == "reading"
    assert set(Q.FACTCHECKED) == {"buy", *Q.CHOICE_TYPES} - {"fix"}
    assert {"day", "draft", "fix"}.isdisjoint(Q.FACTCHECKED)


def test_remarks_need_it_and_deferred_does_not(tmp_path):
    f = _facts()
    with pytest.raises(RA.Refused, match="还没有事实核对结果"):
        RA.write(tmp_path, P, _draft(read="按阶跃冲高时看"), f, machine="pc")
    remark = {"round": "2026-12-14-1", "kind": "remark", "text": "两种对不上", "question": "q-pc-1"}
    bad = _result(tmp_path, (FC.stamp("remark", P, remark), ["- 撑不住：这张图看不出两种对不上"]))
    with pytest.raises(RA.Refused, match="报了问题"):
        RA.write(tmp_path, P, remark, f, machine="pc", factcheck=[bad])
    assert not RA.remark_dir(tmp_path, P).exists()
    assert RA.FACTCHECKED == (RA.READ_AS, RA.REMARK)


# ───────────────────────── 命令行 ─────────────────────────

def _script(name: str):
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_ars_fc_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_hold_check_fix_and_place(tmp_path, capsys):
    """命令行一过:不带 --hold 拒;--hold 写稿、打印指纹;show 给核对员看节首那一行;核对报了错 → --from 拒;照它改了
    重写稿(指纹变了)→ 旧结果不算;重核之后摆得下。"""
    cli, show = _script("questions"), _script("factcheck")
    rounds = tmp_path / "rounds"
    q = ["place", P, "--symbol", "AAPL", "--date", "2024-03-08", "--text", "这天阶跃放量不够", "--rounds-dir", str(rounds)]
    assert cli.main(q) == 1
    assert "没摆：该不该买的题与选择题摆之前要过事实核对" in capsys.readouterr().out
    hold = FC.folder(rounds, P) / "稿-1.json"
    assert cli.main([*q, "--hold", str(hold)]) == 0
    s = FC.read_hold(hold).stamp
    assert f"指纹 {s}" in capsys.readouterr().out and not Q.question_dir(rounds, P).exists()
    assert show.main(["show", str(hold), str(tmp_path / "没有.json")]) == 1
    out = capsys.readouterr().out
    assert out.startswith("## 稿-1\n" + FC.mark(s)) and "symbol: AAPL" in out and "读不了：稿不存在" in out
    bad = _result(rounds, (s, ["- 错：那天 app 不买"]))
    place = ["place", P, "--from", str(hold), "--rounds-dir", str(rounds)]
    assert cli.main([*place, "--factcheck", str(bad)]) == 1
    assert "没摆：" in capsys.readouterr().out and not Q.question_dir(rounds, P).exists()
    assert cli.main([*q[:5], "2024-03-11", *q[6:], "--hold", str(hold)]) == 0           # 照核对改了日期,重写稿
    capsys.readouterr()
    assert cli.main([*place, "--factcheck", str(bad)]) == 1
    assert "核对结果里没有这一份" in capsys.readouterr().out
    ok = _result(rounds, (FC.read_hold(hold).stamp, ["- 核过、对的：03-11 在买"]), name="recheck.md")
    assert cli.main([*place, "--factcheck", str(bad), "--factcheck", str(ok)]) == 0
    assert "摆好了：" in capsys.readouterr().out and len(Q.read(rounds, P).questions) == 1


def test_cli_remark_hold_and_post(tmp_path, capsys):
    """说明:不带 --hold 拒;--hold 写稿;post 照核过的稿贴;题的稿不能当说明贴。"""
    cli = _script("remarks")
    adir, rounds = tmp_path / "annotations", tmp_path / "rounds"
    adir.mkdir()
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text("pattern: new_step\n", encoding="utf-8")
    common = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir), "--mapping", str(mapping)]
    remark = ["remark", P, *common, "--round", "2026-12-14-1", "--chart", "AAPL", "2024-03-08", "--text", "辅证没够线"]
    assert cli.main(remark) == 1
    assert "没写：会话写的说明贴之前要过事实核对" in capsys.readouterr().out
    hold = tmp_path / "稿.json"
    assert cli.main([*remark, "--hold", str(hold)]) == 0
    h = FC.read_hold(hold)
    assert h.kind == "remark" and f"指纹 {h.stamp}" in capsys.readouterr().out
    post = ["post", P, "--from", str(hold), *common]
    assert cli.main(post) == 1 and "还没有事实核对结果" in capsys.readouterr().out
    ok = _result(rounds, (h.stamp, ["- 核过、对的：AAPL 那天辅证确实没够线"]))
    assert cli.main([*post, "--factcheck", str(ok)]) == 0
    assert "写好了：x-" in capsys.readouterr().out and len(RA.read(rounds, P).remarks) == 1
    qhold = tmp_path / "题.json"
    FC.write_hold(qhold, "question", P, BUY)
    assert cli.main(["post", P, "--from", str(qhold), *common, "--factcheck", str(ok)]) == 1
    assert "不是 new_step 的说明" in capsys.readouterr().out


def test_hold_file_shape(tmp_path):
    """稿是 {schema, kind, pattern, content};读不出、字段不对的报「不是一份稿」。"""
    h = FC.write_hold(tmp_path / "a.json", "question", P, BUY)
    assert json.loads((tmp_path / "a.json").read_text(encoding="utf-8")) == {
        "schema": 1, "kind": "question", "pattern": P, "content": BUY}
    assert FC.read_hold(tmp_path / "a.json") == h
    (tmp_path / "b.json").write_text('{"kind": "x"}', encoding="utf-8")
    with pytest.raises(FC.Refused, match="不是一份稿"):
        FC.read_hold(tmp_path / "b.json")
    with pytest.raises(FC.Refused, match="种类只认"):
        FC.write_hold(tmp_path / "c.json", "note", P, BUY)
